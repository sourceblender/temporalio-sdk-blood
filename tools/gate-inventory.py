#!/usr/bin/env python3
"""tools/gate-inventory.py — every tools/ gate flag is a CI step, MEASURED.

WHY: a check that is never run is a guess that happens to be true until it
isn't. PR #136 shipped tools/leg-inventory.py with a working --check and no
CI job. Two landings later the doc was stale and nothing went red. Before
that, the gate list in the docs had drifted from CI's actual jobs. Both are
the same hole one level up: we had gates, and no mechanical answer to "are
they wired?"

THE RULE
  Every tools/*.py and tools/*.sh that exposes --check must have a CI step
  that runs --check, and likewise --self-test. An exemption is a named entry
  in EXEMPT below, with a reason string, printed in the output — the same
  convention tools/count-parity.py uses for EXCLUDED_TABLES. A reader sees
  the exemption; they do not infer it.

DETECTION
  The documented usage block, not a guess at the implementation. A usage
  block is the USAGE heading, a usage() body, or the header's invocation
  lines (a line that names tools/<this file>). Flags are whole tokens on
  those invocation lines. --check-targets is not --check.

  A file with no such block, or a USAGE heading with no invocation line
  naming the file, is a CLASSIFICATION FAILURE. It is not skipped, and it
  is not a clean row: an unclassifiable tool is the case that hides the hole.

  A --check or --self-test that argparse (add_argument) or a shell option
  arm declares, and the usage block does not, is not skipped either. It is
  required, and printed as a note. A usage-only reader would miss it; that
  miss is the hole.

WHAT THIS CANNOT SEE
  A flag built dynamically (add_argument of a non-literal, a shell flag
  forwarded through "$@", a getopts loop) is invisible unless the usage
  block lists it. A flag that appears only as a variable in the workflow
  run body is invisible. Scripts outside tools/*.{py,sh} are out of scope
  and printed as such, not classified. A prose mention of a flag outside
  the usage block is not a declaration.

STATES
  wired (check + self-test)   both flags declared, both run by CI
  wired (check only)          only --check declared, and CI runs it
  partial (self-test only)    only --self-test declared, and CI runs it
  no gate flags               classifiable, and neither flag is declared
  NOT WIRED                   a declared flag has no CI step (unless EXEMPT)
  CLASSIFICATION FAILURE      the usage block cannot be classified

  partial is the designed shape of a tool whose gate IS --self-test. It is
  not a half-wired tool. A tool that declares both and CI runs only one is
  NOT WIRED.

USAGE
  tools/gate-inventory.py              # the table (exits 1 on a failure)
  tools/gate-inventory.py --check      # THE GATE
  tools/gate-inventory.py --self-test  # prove the gate has teeth
"""

import argparse
import ast
import os
import re
import sys
import tempfile
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)

# Named exemptions from the wiring rule. The VALUE is the reason, printed
# with the row, so a reader sees the exemption rather than inferring it.
# Same convention as count-parity.py's EXCLUDED_TABLES. An entry for a tool
# that is not in tools/, or for a tool CI already wires, is a stale
# exemption and fails --check.
EXEMPT = {}

GATE_FLAGS = ("--check", "--self-test")
FLAG_RE = re.compile(r"(?<![\w-])(--[A-Za-z0-9][A-Za-z0-9-]*)")
# A script counts only in command position: the start of a command, or the
# argument of python/sh/bash. A prose mention ("what tools/generate.sh
# produces") is not an invocation, and neither is a path whose directory
# happens to be named tools/.
CMD_SCRIPT_RE = re.compile(
    r"(?:(?:^|[;&|(`])\s*|(?:^|\s)(?:python3|python|sh|bash|exec)\s+)"
    r"([\w./-]+\.(?:py|sh))\b")
NEAR_CHECK_RE = re.compile(r"(?<![\w-])(--check-[A-Za-z0-9-]+)")


class Failure(Exception):
    def __init__(self, kind, detail):
        self.kind = kind
        self.detail = detail
        Exception.__init__(self, detail)


def _bare(line):
    """Drop one leading comment marker and surrounding whitespace."""
    s = line.strip()
    if s.startswith("#"):
        s = s[1:].strip()
    return s


def _usage_heading(line):
    bare = _bare(line)
    return bare == "USAGE"


def _region_from_heading(lines):
    for i, line in enumerate(lines):
        if _usage_heading(line):
            start = i + 1
            end = start
            while end < len(lines):
                bare = lines[end].strip()
                if bare in ("", '"""', "'''"):
                    break
                end += 1
            return start, end
    return None


def _region_from_usage_fn(lines):
    for i, line in enumerate(lines):
        if re.match(r"^usage\(\)\s*\{", line) or re.match(r"^\s*usage\(\)\s*\{", line):
            end = i + 1
            while end < len(lines) and not re.match(r"^\}", lines[end]):
                end += 1
            return i, end
    return None


def _header_end(lines):
    """Index just past the leading comment block (shebang allowed)."""
    end = 0
    for i, line in enumerate(lines):
        s = line.strip()
        if i == 0 and s.startswith("#!"):
            end = i + 1
            continue
        if s == "" or s.startswith("#"):
            end = i + 1
            continue
        break
    return end


def _invocation_lines(lines, start, end, basename):
    """Lines in [start, end) that name this tool, plus a flag continuation."""
    needle = "tools/" + basename
    selected = []
    i = start
    while i < end:
        raw = lines[i].replace("`", "")
        if needle in raw:
            selected.append(lines[i])
            j = i + 1
            while j < end:
                nxt = _bare(lines[j])
                if nxt.startswith("--"):
                    selected.append(lines[j])
                    j += 1
                    continue
                break
            i = j
            continue
        i += 1
    return selected


def classify_usage(text, basename):
    """Return (flags, near_misses, note_bits) or raise Failure.

    flags is the set of GATE_FLAGS declared by the usage block.
    near_misses is the set of --check-* tokens (not --check).
    """
    lines = text.splitlines()
    region = _region_from_heading(lines)
    source = "USAGE heading"
    if region is None:
        region = _region_from_usage_fn(lines)
        source = "usage() body"
    if region is None:
        end = _header_end(lines)
        if any("tools/" + basename in lines[i].replace("`", "") for i in range(end)):
            region = (0, end)
            source = "header invocation list"
    if region is None:
        raise Failure(
            "CLASSIFICATION FAILURE",
            "tools/%s: no usage block (no USAGE heading, no usage() body, "
            "no header invocation line naming the tool)" % basename)
    start, end = region
    inv = _invocation_lines(lines, start, end, basename)
    if not inv:
        raise Failure(
            "CLASSIFICATION FAILURE",
            "tools/%s: %s has no invocation line naming the tool, so the "
            "block cannot be classified" % (basename, source))
    flags = set()
    near = set()
    for line in inv:
        for tok in FLAG_RE.findall(line):
            if tok in GATE_FLAGS:
                flags.add(tok)
        for tok in NEAR_CHECK_RE.findall(line):
            near.add(tok)
    return flags, near, source


def implementation_flags(text, basename):
    """Gate flags the implementation declares. Empty if we cannot read them.

    A dynamic add_argument is not a classification failure: the usage block
    is the method, and this scan only adds flags the usage block omitted.
    """
    found = set()
    if basename.endswith(".py"):
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return found
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else None
            if name != "add_argument" or not node.args:
                continue
            arg0 = node.args[0]
            if isinstance(arg0, ast.Constant) and isinstance(arg0.value, str):
                if arg0.value in GATE_FLAGS:
                    found.add(arg0.value)
        return found
    for line in text.splitlines():
        code = line.split("#", 1)[0]
        for flag in GATE_FLAGS:
            if re.search(r"(?<![\w-])" + re.escape(flag) + r"(?![\w-])\s*\)", code):
                found.add(flag)
            elif re.search(r"""[=\s]["']""" + re.escape(flag) + r"""["']""", code):
                found.add(flag)
    return found


def _strip_heredocs(body):
    """Drop heredoc bodies so a quoted tools/ path is not an invocation."""
    out = []
    lines = body.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        m = re.search(r"<<-?\s*['\"]?(\w+)['\"]?", line)
        out.append(line)
        if m and "<<" in line:
            term = m.group(1)
            i += 1
            while i < len(lines) and lines[i].strip() != term:
                i += 1
        i += 1
    return "\n".join(out)


def _logical_lines(body):
    body = _strip_heredocs(body)
    raw = body.splitlines()
    logical = []
    buf = ""
    for line in raw:
        if buf:
            buf += " " + line.strip()
        else:
            buf = line
        if buf.rstrip().endswith("\\"):
            buf = buf.rstrip()[:-1]
            continue
        logical.append(buf)
        buf = ""
    if buf:
        logical.append(buf)
    cleaned = []
    for line in logical:
        if line.strip().startswith("#"):
            continue
        # Drop an unquoted trailing comment. Good enough for this workflow:
        # a flag lives in the command, not after the comment.
        code = re.split(r"\s+#", line, maxsplit=1)[0]
        if code.strip():
            cleaned.append(code)
    return cleaned


def parse_workflow(text):
    """Return (steps, error).

    steps is a list of (job, step_name, run_body). error is a string when
    the file looks like a workflow and this parser extracted nothing from it.
    """
    lines = text.splitlines()
    in_jobs = False
    job = None
    step = None
    steps = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("jobs:"):
            in_jobs = True
            i += 1
            continue
        if in_jobs and line and not line.startswith(" ") and not line.startswith("#"):
            in_jobs = False
        if in_jobs:
            mjob = re.match(r"^  ([A-Za-z0-9_-]+):\s*(?:#.*)?$", line)
            if mjob:
                job = mjob.group(1)
                i += 1
                continue
            mstep = re.match(r"^      - name:\s*(.+?)\s*$", line)
            if mstep:
                step = mstep.group(1).strip()
                i += 1
                continue
            mrun = re.match(r"^        run:\s*(.*)$", line)
            if mrun:
                rest = mrun.group(1).strip()
                if rest.startswith("|") or rest.startswith(">"):
                    i += 1
                    body_lines = []
                    min_indent = None
                    while i < len(lines):
                        nxt = lines[i]
                        if nxt.strip() == "":
                            body_lines.append("")
                            i += 1
                            continue
                        indent = len(nxt) - len(nxt.lstrip(" "))
                        if min_indent is None:
                            min_indent = indent
                        if indent < min_indent:
                            break
                        body_lines.append(nxt[min_indent:])
                        i += 1
                    while body_lines and body_lines[-1] == "":
                        body_lines.pop()
                    steps.append((job, step, "\n".join(body_lines)))
                    continue
                steps.append((job, step, rest))
        i += 1
    if re.search(r"(?m)^[ \t]*run:", text) and not steps:
        return [], "CI PARSE FAILURE: the workflow has run: steps and none were parsed"
    return steps, None


def scan_runs(steps):
    """Return (by_tool, missing, other_scripts).

    by_tool[name] = set of gate flags seen on commands that invoke it.
    missing = list of (job, step, name) for a tools/ name with no file.
    other_scripts = sorted paths invoked that are not tools/<file>.
    """
    by_tool = {}
    missing_cmds = []
    others = set()
    for job, step, body in steps:
        for line in _logical_lines(body):
            flags = set(tok for tok in FLAG_RE.findall(line) if tok in GATE_FLAGS)
            for path in CMD_SCRIPT_RE.findall(line):
                tool = re.match(r"^tools/([^/]+\.(?:py|sh))$", path)
                if tool:
                    name = tool.group(1)
                    by_tool.setdefault(name, set()).update(flags)
                    missing_cmds.append((job, step, name, line.strip()))
                else:
                    others.add(path)
    return by_tool, missing_cmds, others


def list_tools(root):
    directory = os.path.join(root, "tools")
    if not os.path.isdir(directory):
        return []
    found = []
    for name in sorted(os.listdir(directory)):
        if name.startswith("."):
            continue
        if not (name.endswith(".py") or name.endswith(".sh")):
            continue
        path = os.path.join(directory, name)
        if os.path.isfile(path):
            found.append(name)
    return found


def _state(declared, ran, exempt_reason):
    missing = [flag for flag in GATE_FLAGS if flag in declared and flag not in ran]
    if not declared:
        return "no gate flags", []
    if missing:
        if exempt_reason:
            return "exempt (%s)" % ", ".join(missing), missing
        return "NOT WIRED", missing
    if "--check" in declared and "--self-test" in declared:
        return "wired (check + self-test)", []
    if "--self-test" in declared:
        return "partial (self-test only)", []
    return "wired (check only)", []


def evaluate(root):
    """Return (rc, report). rc is 0 only when the rule holds."""
    problems = []
    rows = []
    notes = []
    tools = list_tools(root)
    ci_file = os.path.join(root, ".github", "workflows", "ci.yml")
    if not os.path.isfile(ci_file):
        problems.append(("CI PARSE FAILURE", "%s is not there" % ci_file))
        steps = []
    else:
        try:
            text = open(ci_file, encoding="utf-8").read()
        except OSError as exc:
            problems.append(("CI PARSE FAILURE", "cannot read %s: %s" % (ci_file, exc)))
            steps = []
            text = ""
        else:
            steps, err = parse_workflow(text)
            if err:
                problems.append(("CI PARSE FAILURE", err))
    by_tool, invocations, others = scan_runs(steps)

    present = set(tools)
    missing = []
    seen_missing = set()
    for job, step, name, _line in invocations:
        if name in present or name in seen_missing:
            continue
        seen_missing.add(name)
        where = "%s / %s" % (job or "?", step or "?")
        missing.append((name, where))
        problems.append((
            "MISSING TOOL",
            "CI job %s invokes tools/%s and that file is not in tools/" % (where, name)))

    other_missing = []
    for path in sorted(others):
        if not os.path.isfile(os.path.join(root, path)):
            other_missing.append(path)
            problems.append((
                "MISSING TOOL",
                "CI invokes %s and that file is not in the tree" % path))

    exempt_stale = []
    for name in sorted(EXEMPT):
        if name not in present:
            exempt_stale.append(name)
            problems.append((
                "STALE EXEMPTION",
                "EXEMPT names tools/%s and that file is not in tools/" % name))

    for name in tools:
        path = os.path.join(root, "tools", name)
        try:
            text = open(path, encoding="utf-8").read()
        except (OSError, UnicodeError) as exc:
            problems.append((
                "CLASSIFICATION FAILURE",
                "tools/%s: cannot read the tool (%s)" % (name, exc)))
            rows.append((name, "?", "?", "CLASSIFICATION FAILURE"))
            continue
        try:
            declared, near, _source = classify_usage(text, name)
        except Failure as exc:
            problems.append((exc.kind, exc.detail))
            rows.append((name, "?", "?", "CLASSIFICATION FAILURE"))
            continue
        impl = implementation_flags(text, name)
        omitted = sorted(impl - declared)
        for flag in omitted:
            notes.append(
                "tools/%s: %s is declared by the implementation, not the usage block"
                % (name, flag))
            declared.add(flag)
        for flag in sorted(near):
            notes.append(
                "tools/%s: %s is not --check, so it is not a gate flag here"
                % (name, flag))
        ran = set(by_tool.get(name, set()))
        reason = EXEMPT.get(name)
        state, missing_flags = _state(declared, ran, reason)
        if state == "NOT WIRED":
            problems.append((
                "NOT WIRED",
                "tools/%s exposes %s and no CI step runs %s"
                % (name, " and ".join(missing_flags), " or ".join(missing_flags))))
        elif state.startswith("exempt"):
            notes.append("tools/%s: EXEMPT — %s" % (name, reason))
        elif reason and not missing_flags:
            problems.append((
                "STALE EXEMPTION",
                "EXEMPT names tools/%s but CI already runs every declared gate flag (%s)"
                % (name, reason)))
        declares = " ".join(flag for flag in GATE_FLAGS if flag in declared) or "(none)"
        runs = " ".join(flag for flag in GATE_FLAGS if flag in ran) or "(none)"
        if not declared and name in by_tool:
            runs = "(invoked, no gate flag)"
        rows.append((name, declares, runs, state))

    rc = 1 if problems else 0
    report = _format(root, tools, rows, notes, missing, others, other_missing, problems, rc)
    return rc, report


def _format(root, tools, rows, notes, missing, others, other_missing, problems, rc):
    del root
    lines = []
    lines.append("gate-inventory: detection: documented usage block "
                 "(USAGE heading, usage() body, or header invocation lines)")
    lines.append("gate-inventory: a gate flag the implementation declares and the "
                 "usage block omits is still required, and printed as a note")
    lines.append("gate-inventory: scope: tools/*.py tools/*.sh (%d files) against "
                 ".github/workflows/ci.yml run bodies" % len(tools))
    if EXEMPT:
        lines.append("gate-inventory: exceptions:")
        for name in sorted(EXEMPT):
            lines.append("  tools/%s: %s" % (name, EXEMPT[name]))
    else:
        lines.append("gate-inventory: exceptions: (none)")
    if others:
        shown = ", ".join(sorted(others))
        lines.append("gate-inventory: out of scope (invoked, not classified): %s" % shown)
    else:
        lines.append("gate-inventory: out of scope (invoked, not classified): (none)")
    lines.append("")
    header = ("tool", "declares", "ci runs", "state")
    width = [len(h) for h in header]
    rendered = [header]
    for name, declares, runs, state in rows:
        rendered.append(("tools/" + name, declares, runs, state))
    for row in rendered:
        for i, cell in enumerate(row):
            width[i] = max(width[i], len(cell))
    def fmt(row):
        return "  ".join(cell.ljust(width[i]) for i, cell in enumerate(row))
    lines.append(fmt(rendered[0]))
    lines.append(fmt(tuple("-" * width[i] for i in range(4))))
    for row in rendered[1:]:
        lines.append(fmt(row))
    lines.append("")
    if notes:
        lines.append("gate-inventory: notes:")
        for note in notes:
            lines.append("  " + note)
    else:
        lines.append("gate-inventory: notes: (none)")
    if missing:
        lines.append("gate-inventory: CI invokes a tools/ file that is not there:")
        for name, where in missing:
            lines.append("  tools/%s (%s)" % (name, where))
    else:
        lines.append("gate-inventory: CI invokes a tools/ file that is not there: (none)")
    if other_missing:
        lines.append("gate-inventory: CI invokes a script that is not in the tree:")
        for path in other_missing:
            lines.append("  " + path)
    lines.append("")
    if problems:
        for kind, detail in problems:
            lines.append("gate-inventory: %s: %s" % (kind, detail))
            lines.append("::error title=%s::%s" % (kind, detail))
        lines.append("gate-inventory: FAILED")
    else:
        lines.append("gate-inventory: ok")
    return "\n".join(lines) + "\n"


def _write(path, content):
    directory = os.path.dirname(path)
    if directory and not os.path.isdir(directory):
        os.makedirs(directory)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)


def _scratch_ci(steps):
    body = ["name: CI", "jobs:", "  scratch:", "    name: scratch",
            "    runs-on: ubuntu-latest", "    steps:"]
    if not steps:
        body.append("      - name: nothing")
        body.append("        run: echo scratch")
    for name, run in steps:
        body.append("      - name: %s" % name)
        body.append("        run: %s" % run)
    return "\n".join(body) + "\n"


ORPHAN = textwrap.dedent("""\
    #!/usr/bin/env python3
    \"\"\"tools/orphan.py — a scratch gate.

    USAGE
      tools/orphan.py --check      # the gate
    \"\"\"
    import argparse

    def main():
        ap = argparse.ArgumentParser()
        ap.add_argument("--check", action="store_true")
        ap.parse_args()

    if __name__ == "__main__":
        main()
    """)

MURKY = textwrap.dedent("""\
    #!/usr/bin/env python3
    \"\"\"tools/murky.py — a tool whose usage block cannot be classified.

    USAGE
      flags are whatever the operator feels like today
    \"\"\"
    """)

SELF_ONLY = textwrap.dedent("""\
    #!/usr/bin/env python3
    \"\"\"tools/selfonly.py — declares --self-test and nothing runs it.

    USAGE
      tools/selfonly.py --self-test   # the teeth
    \"\"\"
    """)


def _case(label, root_setup, accept):
    """Run one scratch case. accept(rc, report) -> error string or None."""
    tmp = tempfile.mkdtemp(prefix="gate-inventory-")
    try:
        root_setup(tmp)
        rc, report = evaluate(tmp)
    finally:
        # Scratch lives under the system temp dir, never the repo root.
        for dirpath, _dirs, files in os.walk(tmp, topdown=False):
            for name in files:
                os.remove(os.path.join(dirpath, name))
            os.rmdir(dirpath)
    err = accept(rc, report)
    if err:
        print("self-test: FAILED — %s: %s" % (label, err), file=sys.stderr)
        sys.stderr.write(report)
        return 1
    print("self-test: %s" % label)
    return 0


def self_test():
    failed = 0
    rc, report = evaluate(REPO)
    if rc != 0 or "gate-inventory: ok" not in report:
        print("self-test: FAILED — the untouched tree does not pass", file=sys.stderr)
        sys.stderr.write(report)
        failed += 1
    elif "tools/gate-inventory.py" not in report or "wired (check + self-test)" not in report:
        print("self-test: FAILED — the inventory did not find itself wired",
              file=sys.stderr)
        sys.stderr.write(report)
        failed += 1
    elif "exceptions: (none)" not in report:
        print("self-test: FAILED — the exemption list was not printed",
              file=sys.stderr)
        failed += 1
    else:
        print("self-test: the untouched tree passes, and the inventory finds itself wired")

    def unwired(tmp):
        _write(os.path.join(tmp, "tools", "orphan.py"), ORPHAN)
        _write(os.path.join(tmp, ".github", "workflows", "ci.yml"), _scratch_ci([]))

    def accept_unwired(rc, report):
        if rc == 0 or "NOT WIRED" not in report or "tools/orphan.py" not in report:
            return "an unwired --check was not rejected"
        if "gate-inventory: ok" in report:
            return "an unwired --check still printed ok"
        return None

    failed += _case(
        "a scratch tool declaring --check with no CI step is NOT WIRED",
        unwired, accept_unwired)

    def wired(tmp):
        _write(os.path.join(tmp, "tools", "orphan.py"), ORPHAN)
        _write(os.path.join(tmp, ".github", "workflows", "ci.yml"),
               _scratch_ci([("Run the check", "python3 tools/orphan.py --check")]))

    def accept_wired(rc, report):
        if rc != 0 or "gate-inventory: ok" not in report:
            return "the same tool with a CI step was not green"
        if "NOT WIRED" in report or "CLASSIFICATION FAILURE" in report:
            return "the wired tool was still reported red"
        if "wired (check only)" not in report:
            return "the wired tool was not reported wired (check only)"
        return None

    failed += _case(
        "the same tool with a CI step is green",
        wired, accept_wired)

    def murky(tmp):
        _write(os.path.join(tmp, "tools", "murky.py"), MURKY)
        _write(os.path.join(tmp, ".github", "workflows", "ci.yml"), _scratch_ci([]))

    def accept_murky(rc, report):
        if rc == 0 or "CLASSIFICATION FAILURE" not in report or "murky.py" not in report:
            return "an unclassifiable usage block was not a classification failure"
        if "gate-inventory: ok" in report:
            return "an unclassifiable usage block was a clean result"
        return None

    failed += _case(
        "a tool whose usage block cannot be classified is a classification failure, not a clean result",
        murky, accept_murky)

    def ghost(tmp):
        _write(os.path.join(tmp, ".github", "workflows", "ci.yml"),
               _scratch_ci([("Missing", "python3 tools/ghost.py --check")]))
        os.makedirs(os.path.join(tmp, "tools"))

    def accept_ghost(rc, report):
        if rc == 0 or "ghost.py" not in report or "MISSING TOOL" not in report:
            return "a CI step naming a nonexistent tool was not rejected"
        if "gate-inventory: ok" in report:
            return "a missing tool was a clean result"
        return None

    failed += _case(
        "a CI step naming a nonexistent tool is red",
        ghost, accept_ghost)

    def self_unwired(tmp):
        _write(os.path.join(tmp, "tools", "selfonly.py"), SELF_ONLY)
        _write(os.path.join(tmp, ".github", "workflows", "ci.yml"), _scratch_ci([]))

    def accept_self(rc, report):
        if rc == 0 or "NOT WIRED" not in report or "selfonly.py" not in report:
            return "an unwired --self-test was not rejected"
        if "--self-test" not in report:
            return "the rejection did not name --self-test"
        return None

    failed += _case(
        "a scratch tool declaring --self-test with no CI step is NOT WIRED",
        self_unwired, accept_self)

    if failed:
        print("self-test: FAILED — %d case(s) did not hold" % failed, file=sys.stderr)
        return 1
    print("self-test: the check rejects an unwired flag, an unclassifiable usage "
          "block, and a missing tool, and accepts the wired tool")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true",
                    help="fail if a declared --check or --self-test has no CI step")
    ap.add_argument("--self-test", action="store_true",
                    help="prove the --check gate has teeth")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    rc, report = evaluate(REPO)
    sys.stdout.write(report)
    return rc


if __name__ == "__main__":
    sys.exit(main())
