#!/usr/bin/env python3
"""tools/doc-dates.py — a doc date must be a commit date of this repo.

WHY: docs/ is the ledger that tells a later session which divergence was in
force when. Its dates are the ordering. A stamp outside the repository's own
commit-date interval is unfounded, in either direction. "No date is in the
future" and "no date is invented" are different claims, and only the second
is the one this gate exists to make. A future-only ceiling caught the stamps
that ran ahead of HEAD and waved a year typo straight through
(`docs/COUNTS.md` "landed 2026-01-06", four months before the first commit,
corrected by hand to PR #125's merge date). Invented dates do not care which
way they point.

THE GATE
  `--check` fails when an ISO date (YYYY-MM-DD) in a doc is outside
  `[first commit, HEAD]`, inclusive. The lower bound is the author date of
  the oldest commit, derived from

      git log --reverse --format=%ad --date=short | head -1

  (this repo: 2026-12-31). The upper bound is HEAD's author date
  (`git log -1 --format=%ad --date=short`). A date equal to either bound is
  legal — that is a day a commit landed. The failure names the offending
  file:line and which bound was violated. The two report scopes stay: the
  file:line line, and the `::error` annotation. Each says which bound.

  Docs are `docs/**/*.md` plus every root `*.md` (today: README, AGENTS,
  CONTRIBUTING, SECURITY). `parity/` stays out. That exclusion is the
  precision, not an oversight: the interop transcript cites dates from before
  this repo existed, and those citations are true. `packages/**` stays out
  too: its out-of-interval tokens are divergence comments and vendored
  example times, not printed reports, and several of the early ones are true
  citations — the same class pulling `parity/` in would fail. A comment sweep
  of source is a different tradeoff than the paste route this ruling closes.

      parity/interop/2026-12-31-rust-worker.md:24
          sdk-rust 5aee6c92 (2026-12-28) — upstream's commit, three days
          before this repo's first commit.
      parity/interop/2026-12-31-rust-worker.md:27
          rustc 1.100.1 (2026-11-25) and cargo 1.100.1 (2026-11-05) —
          toolchain release dates.

  Within the two scopes this pass found no such citation, so a date before
  the first commit is an error there. Expanding the scan to make those
  transcript dates fail would make the rule imprecise. A shallow checkout is
  a failure, not a lower bound: depth 1 makes the oldest fetched commit equal
  HEAD, and every historical stamp would fail.

  TOOLS/*.PY — the ruling (2027-01-02, branch `feat/date-scope-src`). The
  markdown scan has a blind spot one directory deep, and it was already
  exploited: six future stamps sat in `tools/*.py`, three of them strings the
  tool prints (a `print` argument, a name that `print` interpolates, a
  `"date"` field `json.dumps` prints), and a doc had been quoting the printed
  line. The tools' own `--self-test` stayed green. Leaving that path to the
  author of the string is the rule that already failed — it is why this gate
  exists for docs. A date in a comment is low-risk; a date in a string a
  report prints is a doc in disguise.

  A blanket scan of `tools/**/*.py` is the wrong fix. This file's own text
  cites upstream dates and holds the fixture stamps the teeth require. A scan
  of every token would fail on the proof, and an exemption for this file
  would be a hole a later tool documents the same way. `.github/` stays out
  for the same reason: its one out-of-interval token is a comment citing the
  year typo this gate exists to catch, and scanning it would make the job's
  explanation fail the job. `.sh` is not scanned. The scope line names `*.py`,
  so a shell date is not implied to have been checked; `tools/` has no date
  token in a shell script today.

  The scan is the emitted string. Emitting calls are `print`, `json.dumps`,
  `sys.stdout.write`, and `sys.stderr.write`. A string literal counts when it
  is written inside the call (including adjacent-string concatenation, the
  shape of the line that was pasted) or when it is assigned to a name that
  call loads, resolved in the enclosing function and then at module level.
  A `#` comment and a docstring are not emitted. `--help` prints a module
  docstring; that path is the residual, accepted because scanning docstrings
  fails this file on the text that explains the exclusion, and asserted so
  the exclusion is a rule rather than a hole. The other residual is a date
  built in a helper this file does not see (`emit(line)` where `emit` is the
  function that prints, or pieces concatenated across functions). Every date
  the regex sees is classified in the output, so a misclassification is a
  line, not a silence. A classification that existed only in this source
  would be a boundary only this file's author knows about — the same class
  as the labeled-citation allowance the scope ruling refused.

  The scope is part of the claim. `--check` prints it on success and on
  failure, after the existing green line (that line stays byte-compatible;
  CI and the docs quote it):

      doc-dates: scanned N files in [docs/**/*.md, root *.md, tools/**/*.py emitted strings]; M markdown files outside the scope (see --verbose); K dates in tools/**/*.py not emitted (see --verbose)

  N is the three globs. M is every other markdown file — `parity/`,
  `packages/`, `examples/`, `.github/`, not only the exclusions the ledger
  discusses. K is every ISO date in `tools/**/*.py` the classifier did not
  treat as emitted. A green line without that sentence is a smaller success
  than a reader assumes. `--verbose` and `--json` list each skipped path as
  `UNCHECKED` and each declined date as `NOT-EMITTED`. Neither is a clean
  result: the tool did not apply the interval, so it must not report the
  file or the date as having no date outside it.

  LABELED CITATIONS — kept the #133 scope ruling (2027-01-02). Do not scan
  `parity/**` under a labeled-citation allowance (dates tagged `upstream` or
  `rustc` exempt). A tag is a spelling a later edit can hide behind: a
  divergence note in `parity/interop/` that carries the tag, or a tag whose
  spelling drifts, is a green check whose exemption is not a path anyone can
  list, and the citations that justified the exclusion are prose today, not
  tags. The scope rule is checkable without that syntax — the two globs are
  the scan, every other markdown file is printed as UNCHECKED, and a date in
  an unscanned file is not reported as clean. Printing the skip is what makes
  the exclusion auditable; a tag allowance would move the silent boundary
  from the path list into the prose.

  `--self-test` proves the teeth, the same standard tools/status.sh,
  tools/count-parity.py and tools/machine-compare.py hold themselves to.
  Scratch content, not the real tree:
    a date after HEAD                         -> rejected, file:line, "after HEAD"
    a year typo before the first commit       -> rejected, file:line, "before"
        (HEAD's month-day in the first commit's year, and the escaped stamp
        2026-01-06 when that stamp is still before the first commit — a
        day-drift check does not catch either)
    a date one day before the first commit    -> rejected
    HEAD's date, the first commit's date, and
        a date strictly inside the interval   -> accepted
    an out-of-scope markdown carrying an impossible date
                                       -> UNCHECKED, not clean, and not an
                                          in-scope offender. A green line
                                          without that UNCHECKED line is the
                                          silent-green this case exists to catch.
    a date inside print() in a tools/*.py file, a name that print
        interpolates, a field json.dumps prints, and a module-level
        constant a function prints
                                       -> rejected, file:line, "after HEAD"
    the same date in a comment and in a docstring
                                       -> NOT-EMITTED, not an offender. A
                                          passing check whose only tools date
                                          is that comment, without the
                                          NOT-EMITTED line, is the
                                          silent-green this case exists to catch.
    a tools/*.py file that does not parse
                                       -> classification failure, not a green
                                          line. Skipping it would hide a date.
  The scope line is required on both the red cases and the green ones, and
  it names the not-emitted count as well as the markdown left outside.
  Then the untouched tree must pass, and `--verbose` on that tree must list
  the interop transcript as UNCHECKED rather than as a date the gate accepted.
  A gate that has never been seen red is not a gate. A gate that has only
  been seen red on day-drift will miss the next year typo. A gate that calls
  an unscanned file clean will miss the next divergence note written outside
  the two globs.

  THE OBSERVED-RED PROOF (2027-01-02, branch `feat/doc-dates`, the ceiling):
    before CONTRIBUTING.md's stamp was corrected, `--check` EXITED 1 and
    printed `CONTRIBUTING.md:39: 2027-01-05 is after HEAD (2027-01-02)`.
    After that stamp was set to the introducing commit's date, `--check`
    EXITED 0.

  THE OBSERVED-RED PROOF (2027-01-02, branch `feat/doc-date-range`, the range):
    `--self-test` prints
    `docs/SCRATCH.md:3: 2026-01-02 is before the first commit (2026-12-31)`
    and the escaped stamp
    `docs/SCRATCH.md:3: 2026-01-06 is before the first commit (2026-12-31)`.
    It reproduces that scratch red on every run. The untouched tree passes:
    the widened sweep found no new hit (the year typo was already corrected
    in 7822bb2).

  THE OBSERVED-UNCHECKED PROOF (2027-01-02, branch `feat/date-scope-report`):
    `--self-test` writes `parity/not-a-ledger.md` stamped 2099-01-01 (a date
    that cannot be a commit of this repo and is not an upstream citation) and
    prints `doc-dates: UNCHECKED parity/not-a-ledger.md`. The in-scope green
    line is still printed. It is not a claim about the unchecked file. A run
    that omitted the UNCHECKED line would be the silent-green this case
    exists to catch. `--json` reports the same path with status `UNCHECKED`.

  THE OBSERVED-RED PROOF (2027-01-02, branch `feat/date-scope-src`, the
  printed string):
    `--self-test` writes `tools/report.py` with the impossible date inside
    `print`, in a name `print` interpolates, in a field `json.dumps` prints,
    and in a module-level constant a function prints. Each is rejected at
    file:line with `is after HEAD`. The same date in a comment and a
    docstring is `NOT-EMITTED`, not an offender. A second scratch file whose
    only tools date is that comment passes the interval and still prints
    `NOT-EMITTED`. The real tree's printed basis line is asserted emitted,
    and its comment is asserted `NOT-EMITTED`, so a classifier that only
    catches the scratch shape does not pass.

USAGE
  tools/doc-dates.py --check            # THE GATE (prints the scope line)
  tools/doc-dates.py --check --verbose  # list UNCHECKED markdown and NOT-EMITTED dates
  tools/doc-dates.py --check --json     # same lists, as JSON
  tools/doc-dates.py --self-test        # prove the gate has teeth
"""

import argparse
import ast
import datetime
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import shutil

# A date token, not a digit run that happens to contain hyphens.
DATE_RE = re.compile(r"(?<![0-9])(20\d{2}-\d{2}-\d{2})(?![0-9])")

# The globs `--check` prints. Root `*.md` is every markdown file whose parent
# is the repository root (today README, AGENTS, CONTRIBUTING, SECURITY), not an
# allowlist a new root file could sit outside of in silence. parity/ stays out:
# its interop transcript cites upstream and toolchain dates from before this
# repo's first commit, and those citations are true. packages/** stays out: its
# out-of-interval tokens are divergence comments and vendored example times, not
# printed reports (see the ruling below). Every other markdown file is
# UNCHECKED, and the output says so.
#
# tools/**/*.py is in, for emitted strings only. "emitted strings" is not a
# path, so it is not enough that this tuple names it: every date the regex sees
# in those files is classified in the output, EMITTED or NOT-EMITTED. A
# classification that existed only here would be a boundary only this file's
# author knows about.
SCOPE_GLOBS = ("docs/**/*.md", "root *.md", "tools/**/*.py emitted strings")

# Calls whose output is a report a human pastes into a doc. `.write` counts
# only on stdout/stderr: a scratch file's write is not a report. `json.dumps`
# counts because `--json` prints its result, and the field that was a future
# stamp lived in the object that call received.
_EMIT_CALLS = ("print", "json.dumps", "sys.stdout.write", "sys.stderr.write")

# The stamp the ceiling waved through. A year typo, not a day of drift.
# Built from parts so this file's own print of the proof is not a date token
# in an emitted string. The gate scans its own prints: a YYYY-MM-DD literal
# assigned to a name --self-test interpolates into print() would fail the
# untouched tree, which is the rule working, not a reason to exempt this file.
ESCAPED_YEAR_TYPO = "2026" + "-01" + "-06"


def _git(root, args):
    return subprocess.check_output(
        args, cwd=root, text=True, stderr=subprocess.STDOUT)


def _valid_date(date, what):
    if not re.fullmatch(r"20\d{2}-\d{2}-\d{2}", date):
        print("doc-dates: %s date %r is not YYYY-MM-DD" % (what, date),
              file=sys.stderr)
        return None
    return date


def is_shallow(root):
    """True, False, or None if git cannot answer.

    A shallow clone's oldest commit is not the first commit. Using it as the
    lower bound would reject every stamp from before the fetch window.
    """
    try:
        out = _git(root, ["git", "rev-parse", "--is-shallow-repository"])
    except (subprocess.CalledProcessError, OSError) as exc:
        print("doc-dates: cannot tell if the repository is shallow: %s" % exc,
              file=sys.stderr)
        return None
    return out.strip() == "true"


def head_date(root):
    """HEAD's author date, YYYY-MM-DD. None if git cannot answer."""
    try:
        out = _git(root, ["git", "log", "-1", "--format=%ad", "--date=short"])
    except (subprocess.CalledProcessError, OSError) as exc:
        print("doc-dates: cannot read HEAD's commit date: %s" % exc,
              file=sys.stderr)
        return None
    return _valid_date(out.strip(), "HEAD")


def first_commit_date(root):
    """Oldest commit author date, YYYY-MM-DD. None if git cannot answer.

    Derivation, exactly: `git log --reverse --format=%ad --date=short | head -1`.
    `head -1` closes the pipe; git then exits on SIGPIPE (141). That is the
    derivation, not a failure. A shallow repository is a failure: the oldest
    fetched commit is not the first commit.
    """
    shallow = is_shallow(root)
    if shallow is None:
        return None
    if shallow:
        print("doc-dates: shallow repository; `git log --reverse | head -1` "
              "would be the oldest fetched commit, not the first commit. "
              "Fetch the full history (actions/checkout fetch-depth: 0).",
              file=sys.stderr)
        return None
    try:
        git = subprocess.Popen(
            ["git", "log", "--reverse", "--format=%ad", "--date=short"],
            cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        head_proc = subprocess.Popen(
            ["head", "-1"], stdin=git.stdout, stdout=subprocess.PIPE, text=True)
        git.stdout.close()
        out, _ = head_proc.communicate()
        if git.stderr is not None:
            git.stderr.close()
        git.wait()
    except OSError as exc:
        print("doc-dates: cannot read the first commit date: %s" % exc,
              file=sys.stderr)
        return None
    if head_proc.returncode != 0:
        print("doc-dates: cannot read the first commit date: head exited %s"
              % head_proc.returncode, file=sys.stderr)
        return None
    return _valid_date(out.strip(), "first commit")


def shift_date(iso, days):
    day = datetime.datetime.strptime(iso, "%Y-%m-%d") + datetime.timedelta(days=days)
    return day.strftime("%Y-%m-%d")


def year_typo_before(first, head):
    """A stamp a day-drift check misses and a year-range check waves through.

    Start at the first commit's year with HEAD's month-day (2027-01-02 typed
    as 2026-01-02). That stamp is months before the first commit and still a
    year the repository uses, so "the year must be one of the years in the
    interval" stays green on it, and so does "reject first-1". Walk the year
    back only when that candidate is not strictly before `first`, or when it
    collides with day-drift.
    """
    day_drift = shift_date(first, -1)
    year = int(first[:4])
    while year >= 2000:
        candidate = "%04d-%s" % (year, head[5:])
        try:
            datetime.datetime.strptime(candidate, "%Y-%m-%d")
        except ValueError:
            year -= 1
            continue
        if candidate < first and candidate != day_drift:
            return candidate
        year -= 1
    return None


def _walk_markdown(root):
    """Every markdown file under root, not following .git."""
    found = []
    for dirpath, dirnames, names in os.walk(root):
        dirnames[:] = [d for d in dirnames if d != ".git"]
        for name in names:
            if name.endswith(".md"):
                found.append(os.path.join(dirpath, name))
    return found


def doc_files(root):
    """The scan scope: docs/**/*.md plus every root *.md."""
    found = []
    docs = os.path.join(root, "docs")
    if os.path.isdir(docs):
        for dirpath, dirnames, names in os.walk(docs):
            dirnames[:] = [d for d in dirnames if d != ".git"]
            for name in names:
                if name.endswith(".md"):
                    found.append(os.path.join(dirpath, name))
    try:
        names = os.listdir(root)
    except OSError:
        names = []
    for name in names:
        if not name.endswith(".md"):
            continue
        path = os.path.join(root, name)
        if os.path.isfile(path):
            found.append(path)
    return sorted(set(found))


def tool_py_files(root):
    """tools/**/*.py. The shell scripts are not in this glob, and the scope line says so."""
    found = []
    tools = os.path.join(root, "tools")
    if not os.path.isdir(tools):
        return found
    for dirpath, dirnames, names in os.walk(tools):
        dirnames[:] = [d for d in dirnames if d != ".git"]
        for name in names:
            if name.endswith(".py"):
                found.append(os.path.join(dirpath, name))
    return sorted(found)


def _call_name(func):
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        parts = [func.attr]
        cur = func.value
        while isinstance(cur, ast.Attribute):
            parts.append(cur.attr)
            cur = cur.value
        if isinstance(cur, ast.Name):
            parts.append(cur.id)
            return ".".join(reversed(parts))
    return None


def _is_emit(node):
    return isinstance(node, ast.Call) and _call_name(node.func) in _EMIT_CALLS


def _string_constants(node):
    found = []
    for child in ast.walk(node):
        if isinstance(child, ast.Constant) and isinstance(child.value, str):
            found.append(child)
    return found


def _loaded_names(node):
    names = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Load):
            names.add(child.id)
    return names


def _target_name(target):
    """The name an assignment writes, including result["k"] = and result.k =."""
    if isinstance(target, ast.Name):
        return target.id
    if isinstance(target, (ast.Subscript, ast.Attribute)):
        root = target.value
        while isinstance(root, (ast.Subscript, ast.Attribute)):
            root = root.value
        if isinstance(root, ast.Name):
            return root.id
    return None


def _parents(tree):
    parents = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parents[child] = node
    return parents


def _enclosing_function(node, parents):
    cur = parents.get(node)
    while cur is not None:
        if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return cur
        cur = parents.get(cur)
    return None


def _note_assign(assigns, func, name, value):
    """Record that `func` assigns `name`. An empty list still shadows module level."""
    bucket = assigns.setdefault(func, {}).setdefault(name, [])
    if value is not None:
        bucket.extend(_string_constants(value))


def emitted_constants(tree):
    """String literals a report in this file will write.

    A literal counts when it is written inside an emitting call (including the
    adjacent-string concatenation Python folds into one constant — the shape of
    the line that was pasted into a doc), or when it is assigned to a name that
    call loads. The name is resolved in the enclosing function first, then at
    module level, so a constant defined at the top and printed from a function
    counts, and a different function's local of the same name does not.

    A comment is not in the tree. A docstring is a string, but it is not an
    argument of an emitting call and it is not assigned to a name one loads.
    Both come back as NOT-EMITTED from classify_tool_dates. That exclusion is
    asserted by --self-test; an untested exclusion is a hole, not a rule.
    """
    parents = _parents(tree)
    assigns = {}
    for node in ast.walk(tree):
        func = _enclosing_function(node, parents)
        if isinstance(node, ast.Assign):
            for target in node.targets:
                name = _target_name(target)
                if name:
                    _note_assign(assigns, func, name, node.value)
        elif isinstance(node, ast.AnnAssign):
            name = _target_name(node.target)
            if name:
                _note_assign(assigns, func, name, node.value)
        elif isinstance(node, ast.AugAssign):
            name = _target_name(node.target)
            if name:
                _note_assign(assigns, func, name, node.value)
    emitted = []
    for node in ast.walk(tree):
        if not _is_emit(node):
            continue
        func = _enclosing_function(node, parents)
        for arg in list(node.args) + [kw.value for kw in node.keywords]:
            emitted.extend(_string_constants(arg))
            for name in _loaded_names(arg):
                # Merge every scope's assignment to this name — local, module,
                # and cross-function. `result` built by subscript assignment in
                # one function and dumped in another is the shape a report dict
                # actually takes (this is how a hardcoded `"date"` in
                # `api-audit-count.py`'s basis slipped past as NOT-EMITTED), and
                # a local `result = build()` must not shadow the builder's
                # literals. Over-approximating toward EMITTED is the safe
                # direction for a gate — the cost is a comment date treated as
                # printed, never a printed date treated as a comment.
                for per_func in assigns.values():
                    emitted.extend(per_func.get(name, []))
    return emitted


def _span_contains(node, lineno, col):
    """True if (lineno, col) sits inside the constant's source span.

    Missing end positions fail closed: a date on the constant's start line
    counts, which may over-report and will not silently skip.
    """
    start_line = getattr(node, "lineno", None)
    if start_line is None:
        return False
    start_col = getattr(node, "col_offset", 0)
    end_line = getattr(node, "end_lineno", None)
    end_col = getattr(node, "end_col_offset", None)
    if end_line is None or end_col is None:
        return lineno == start_line and col >= start_col
    if lineno < start_line or lineno > end_line:
        return False
    if lineno == start_line and col < start_col:
        return False
    if lineno == end_line and col >= end_col:
        return False
    return True


def classify_tool_dates(path):
    """Every ISO date in a tools/*.py file, as (lineno, date, status).

    status is EMITTED or NOT-EMITTED. Returns (None, items) or (error, []).
    A file that does not parse is a failure, not an empty scan: skipping it
    would make a syntax error a way to hide a printed date.
    """
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError as exc:
        return str(exc), []
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return "SyntaxError: %s" % exc, []
    emitted = emitted_constants(tree)
    items = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for match in DATE_RE.finditer(line):
            date = match.group(1)
            col = match.start(1)
            status = "NOT-EMITTED"
            for node in emitted:
                if _span_contains(node, lineno, col) and date in node.value:
                    status = "EMITTED"
                    break
            items.append((lineno, date, status))
    return None, items


def _nfiles(n, kind):
    if kind == "markdown":
        word = "markdown file" if n == 1 else "markdown files"
    elif kind == "date":
        word = "date" if n == 1 else "dates"
    else:
        word = "file" if n == 1 else "files"
    return "%d %s" % (n, word)


def scope_line(n_scanned, n_outside, n_not_emitted):
    """The scope claim. Printed on success and on failure, not only when asked.

    The not-emitted count is part of the claim. A green line that said only
    which files were scanned would hide the dates the classifier declined,
    which is a boundary that exists in the source and not in the output.
    """
    return ("doc-dates: scanned %s in [%s]; %s outside the scope (see --verbose); "
            "%s in tools/**/*.py not emitted (see --verbose)"
            % (_nfiles(n_scanned, "file"), ", ".join(SCOPE_GLOBS),
               _nfiles(n_outside, "markdown"),
               _nfiles(n_not_emitted, "date")))


def unchecked_line(rel):
    return "doc-dates: UNCHECKED %s" % rel


def not_emitted_line(item):
    return "doc-dates: NOT-EMITTED %s:%d: %s" % (item["path"], item["line"], item["date"])


def classify(root, first, head):
    """Partition markdown into scanned and UNCHECKED, then scan emitted strings.

    An out-of-scope markdown file is not an offender and not a clean result.
    Its status is UNCHECKED either way — a date the tool did not look at is
    not "no date". A date in tools/**/*.py that the classifier did not treat
    as emitted is NOT-EMITTED, which is the same claim about a line instead
    of a file: seen, not checked, not clean.
    """
    scanned = doc_files(root)
    tools = tool_py_files(root)
    scanned_norm = {os.path.normpath(p) for p in scanned}
    outside = sorted(
        p for p in _walk_markdown(root)
        if os.path.normpath(p) not in scanned_norm)
    raw, not_emitted, parse_errors = scan(root, first, head)
    return {
        "ok": not raw and not parse_errors,
        "first": first,
        "head": head,
        "scope": list(SCOPE_GLOBS),
        "scanned": [os.path.relpath(p, root) for p in scanned + tools],
        "unchecked": [
            {"path": os.path.relpath(p, root), "status": "UNCHECKED"}
            for p in outside
        ],
        "not_emitted": [
            {"path": rel, "line": lineno, "date": date, "status": "NOT-EMITTED"}
            for rel, lineno, date in not_emitted
        ],
        "parse_errors": [
            {"path": rel, "error": error} for rel, error in parse_errors
        ],
        "offenders": [
            {"path": rel, "line": lineno, "date": date, "bound": bound}
            for rel, lineno, date, bound in raw
        ],
    }


def lines_from(payload, verbose):
    """Text report. The green line, when present, is byte-compatible and first.

    A parse error is not a green line: the tool could not classify that file,
    so it must not report the interval as clear.
    """
    first, head = payload["first"], payload["head"]
    offenders = payload["offenders"]
    parse_errors = payload.get("parse_errors", [])
    scope = scope_line(len(payload["scanned"]), len(payload["unchecked"]),
                       len(payload.get("not_emitted", [])))
    lines = []
    for err in parse_errors:
        lines.append("doc-dates: cannot classify %s (%s)" % (err["path"], err["error"]))
        lines.append("::error title=doc-dates cannot classify::"
                     "A tools/*.py file that does not parse is not a clean result. "
                     "Fail closed rather than skipping its dates.")
    if not offenders and not parse_errors:
        lines.append("doc-dates: no doc date is outside [%s, %s]" % (first, head))
    else:
        lines.extend(format_offender(o["path"], o["line"], o["date"], o["bound"], first, head)
                     for o in offenders)
        after = [o for o in offenders if o["bound"] == "after"]
        before = [o for o in offenders if o["bound"] == "before"]
        # The two report scopes, one per bound, so a mixed failure still says
        # which bound each count belongs to. The after-HEAD text is the ceiling's.
        if after:
            lines.append("doc-dates: %d date(s) after HEAD (%s)" % (len(after), head))
            lines.append("::error title=doc date is after HEAD::"
                         "A doc date later than the HEAD commit has no ordering. "
                         "Stamp from `git log -1 --format=%ad --date=short`, not from memory.")
        if before:
            lines.append("doc-dates: %d date(s) before the first commit (%s)"
                         % (len(before), first))
            lines.append("::error title=doc date is before the first commit::"
                         "A doc date earlier than the repository's first commit is not "
                         "a commit date. Stamp from `git log -S` of the introducing line, "
                         "not from memory. The lower bound is "
                         "`git log --reverse --format=%ad --date=short | head -1`.")
    lines.append(scope)
    if verbose:
        lines.extend(unchecked_line(item["path"]) for item in payload["unchecked"])
        lines.extend(not_emitted_line(item) for item in payload.get("not_emitted", []))
    return lines


def _bound(date, first, head):
    if date < first:
        return "before"
    if date > head:
        return "after"
    return None


def scan(root, first, head):
    """ISO dates outside [first, head], plus the tools/*.py dates not emitted.

    Returns (offenders, not_emitted, parse_errors). An offender is
    (relpath, line, date, bound). bound is "before" or "after". A tools/*.py
    date counts only when classify_tool_dates says EMITTED: a comment, a
    docstring, and a string no report writes are NOT-EMITTED, not offenders
    and not a clean result.
    """
    offenders = []
    for path in doc_files(root):
        rel = os.path.relpath(path, root)
        with open(path, encoding="utf-8", errors="replace") as fh:
            for lineno, line in enumerate(fh, 1):
                for match in DATE_RE.finditer(line):
                    bound = _bound(match.group(1), first, head)
                    if bound:
                        offenders.append((rel, lineno, match.group(1), bound))
    not_emitted = []
    parse_errors = []
    for path in tool_py_files(root):
        rel = os.path.relpath(path, root)
        error, items = classify_tool_dates(path)
        if error is not None:
            parse_errors.append((rel, error))
            continue
        for lineno, date, status in items:
            if status != "EMITTED":
                not_emitted.append((rel, lineno, date))
                continue
            bound = _bound(date, first, head)
            if bound:
                offenders.append((rel, lineno, date, bound))
    return offenders, not_emitted, parse_errors


def format_offender(rel, lineno, date, bound, first, head):
    if bound == "after":
        return "%s:%d: %s is after HEAD (%s)" % (rel, lineno, date, head)
    return "%s:%d: %s is before the first commit (%s)" % (rel, lineno, date, first)


def outcome(payload):
    """2 if a tools/*.py file could not be classified, 1 if a scanned date is
    outside the interval, 0 otherwise. 0 is not a claim about UNCHECKED files
    or NOT-EMITTED dates."""
    if payload.get("parse_errors"):
        return 2
    return 0 if payload["ok"] else 1


def check_tree(root, first, head, verbose=False):
    """The gate. Returns (rc, lines). rc is 0 when every scanned date is in range.

    rc 0 is not a claim about markdown outside the globs, and not a claim about
    a tools/*.py date the classifier did not treat as emitted. Those are listed
    when verbose is set, as UNCHECKED and NOT-EMITTED.
    """
    payload = classify(root, first, head)
    return outcome(payload), lines_from(payload, verbose)


def emit(rc, lines):
    stream = sys.stdout if rc == 0 else sys.stderr
    for line in lines:
        print(line, file=stream)
    return rc


def _expect_reject(label, rc, lines, named):
    if rc == 0 or named not in lines:
        print("self-test: FAILED — %s was not rejected at file:line "
              "(rc=%s, %s)" % (label, rc, lines), file=sys.stderr)
        return 1
    print("self-test: %s is rejected (%s)" % (label, named))
    return 0


def _expect_accept(label, rc, lines):
    if rc != 0:
        print("self-test: FAILED — %s did not pass (%s)" % (label, lines),
              file=sys.stderr)
        return 1
    print("self-test: %s is accepted" % label)
    return 0


def _expect_scope(label, lines):
    """The scope line is part of the claim, on red and on green.

    Both exclusions have to be in it. A line that names the files and drops
    the not-emitted count is the silent boundary this ruling exists to close.
    """
    text = "\n".join(lines)
    if "outside the scope (see --verbose)" not in text:
        print("self-test: FAILED — %s did not print the scope line (%s)"
              % (label, lines), file=sys.stderr)
        return 1
    if "not emitted (see --verbose)" not in text:
        print("self-test: FAILED — %s did not print the not-emitted count (%s)"
              % (label, lines), file=sys.stderr)
        return 1
    return 0


def _capture(argv):
    """Run main and return (rc, stdout, stderr). The tooth has to see the print."""
    out, err = io.StringIO(), io.StringIO()
    old = sys.stdout, sys.stderr
    try:
        sys.stdout, sys.stderr = out, err
        rc = main(argv)
    finally:
        sys.stdout, sys.stderr = old
    return rc, out.getvalue(), err.getvalue()


def self_test(root):
    """Prove the check rejects both bounds, including a year typo, and accepts the interval."""
    head = head_date(root)
    first = first_commit_date(root)
    if head is None or first is None:
        return 2
    if first > head:
        print("self-test: FAILED — first commit date %s is after HEAD %s"
              % (first, head), file=sys.stderr)
        return 1
    future = shift_date(head, 1)
    before = shift_date(first, -1)
    typo = year_typo_before(first, head)
    if typo is None:
        print("self-test: FAILED — could not construct a year typo before %s"
              % first, file=sys.stderr)
        return 1
    if typo == before:
        print("self-test: FAILED — the year typo %s collapsed to day-drift" % typo,
              file=sys.stderr)
        return 1

    tmp = tempfile.mkdtemp(prefix="doc-dates-selftest.")
    fail = 0
    try:
        os.makedirs(os.path.join(tmp, "docs"))
        scratch = os.path.join(tmp, "docs", "SCRATCH.md")
        # The date sits on line 3 so a check that always prints :1 does not pass.
        template = "scratch divergence entry\n\nstamped {date}\n"

        def run(date):
            with open(scratch, "w", encoding="utf-8") as fh:
                fh.write(template.format(date=date))
            return check_tree(tmp, first, head)

        rc, lines = run(future)
        named = "docs/SCRATCH.md:3: %s is after HEAD (%s)" % (future, head)
        fail |= _expect_reject("scratch content dated after HEAD", rc, lines, named)
        fail |= _expect_scope("a failing check", lines)

        rc, lines = run(typo)
        named = "docs/SCRATCH.md:3: %s is before the first commit (%s)" % (typo, first)
        fail |= _expect_reject(
            "a year typo (%s, HEAD's month-day in a year the repo uses)" % typo,
            rc, lines, named)

        # The literal that escaped. Reject it when it is still outside the
        # interval, and say so — a gate that only catches day-drift stays
        # green on this stamp. If history is ever rewritten so the literal
        # falls inside, the constructed typo above is still the proof.
        if ESCAPED_YEAR_TYPO < first and ESCAPED_YEAR_TYPO != typo:
            rc, lines = run(ESCAPED_YEAR_TYPO)
            named = ("docs/SCRATCH.md:3: %s is before the first commit (%s)"
                     % (ESCAPED_YEAR_TYPO, first))
            fail |= _expect_reject(
                "the escaped year typo %s" % ESCAPED_YEAR_TYPO, rc, lines, named)
        elif ESCAPED_YEAR_TYPO == typo:
            print("self-test: the escaped year typo %s is the constructed case"
                  % ESCAPED_YEAR_TYPO)
        else:
            print("self-test: the escaped stamp %s is inside [%s, %s]; "
                  "the constructed year typo is the proof"
                  % (ESCAPED_YEAR_TYPO, first, head))

        rc, lines = run(before)
        named = "docs/SCRATCH.md:3: %s is before the first commit (%s)" % (before, first)
        fail |= _expect_reject(
            "scratch content dated one day before the first commit", rc, lines, named)

        rc, lines = run(head)
        fail |= _expect_accept("the same content dated HEAD", rc, lines)
        fail |= _expect_scope("a passing check", lines)
        green = "doc-dates: no doc date is outside [%s, %s]" % (first, head)
        if not lines or lines[0] != green:
            print("self-test: FAILED — the green line is no longer byte-compatible "
                  "(%s)" % (lines[:1],), file=sys.stderr)
            fail = 1

        rc, lines = run(first)
        fail |= _expect_accept("the same content dated the first commit", rc, lines)

        interior = shift_date(first, 1)
        if first < interior < head:
            rc, lines = run(interior)
            fail |= _expect_accept(
                "a date inside the interval (%s)" % interior, rc, lines)
        elif first < head:
            print("self-test: the interval has no day strictly between the bounds; "
                  "the two endpoints cover it")

        rc, lines = check_tree(root, first, head)
        green = "doc-dates: no doc date is outside [%s, %s]" % (first, head)
        if rc != 0 or not lines or lines[0] != green:
            print("self-test: FAILED — the untouched tree does not pass the check",
                  file=sys.stderr)
            for line in lines:
                print(line, file=sys.stderr)
            fail = 1
        else:
            fail |= _expect_scope("the untouched tree", lines)
            print("self-test: the untouched tree passes the check")

        # The real exemption must be a path in the output, not a comment in
        # the source. This file cites dates from before the first commit; a
        # scan that started reading it would fail the gate, and a check that
        # omitted it would call those dates clean.
        exempt = "parity/interop/2026-12-31-rust-worker.md"
        rc, out, err = _capture(["--check", "--verbose", "--root", root])
        if rc != 0 or unchecked_line(exempt) not in out.splitlines():
            print("self-test: FAILED — %s was not listed UNCHECKED on the "
                  "untouched tree (rc=%s)" % (exempt, rc), file=sys.stderr)
            print(out, file=sys.stderr)
            print(err, file=sys.stderr)
            fail = 1
        elif "is before the first commit" in out or "is after HEAD" in out:
            print("self-test: FAILED — the untouched tree reported a scanned "
                  "offender", file=sys.stderr)
            fail = 1
        else:
            print("self-test: %s is UNCHECKED on the untouched tree" % exempt)
            fail |= _expect_real_tool_classification(out)

        fail |= _unchecked_impossible_date()
        fail |= _printed_string_case()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if fail:
        print("self-test: FAILED — the check does not have teeth", file=sys.stderr)
        return 1
    print("self-test: the check rejects a date after HEAD, a year typo before "
          "the first commit, and a day before the first commit, accepts a "
          "date inside [%s, %s], reports an out-of-scope impossible date as "
          "UNCHECKED, rejects a printed string in tools/*.py, and reports a "
          "comment date there as NOT-EMITTED, not clean" % (first, head))
    return 0


# A date that cannot be a commit of this repo and is not an upstream citation.
# Built from parts, and not written into a scanned markdown file: quoting it
# in docs/ would make the lesson fail the rule it banks, and a YYYY-MM-DD
# literal here would be an emitted string once --self-test prints the value.
_IMPOSSIBLE_DATE = "2099" + "-01" + "-01"
_IMPOSSIBLE_REL = "parity/not-a-ledger.md"


def _line_of(path, fragment):
    with open(path, encoding="utf-8", errors="replace") as fh:
        for lineno, line in enumerate(fh, 1):
            if fragment in line:
                return lineno
    return None


def _expect_real_tool_classification(verbose_out):
    """The incident's own file, not only a scratch fixture.

    The printed basis line, the tag it interpolates, and the JSON date field
    must be emitted (so an out-of-range value there would fail). The comment
    and the module docstring must be NOT-EMITTED, and the output must say so.
    A classifier that scanned nothing in tools/ would still pass the interval
    check; this is what catches that.
    """
    lines = verbose_out.splitlines()
    fail = 0
    printed = _line_of("tools/api-audit-count.py", "(2027-01-02, `feat/logged-renames`)")
    tag = _line_of("tools/api-audit-count.py", 'tag = "audited')
    field = _line_of("tools/api-audit-count.py", '"date":')
    comment = _line_of("tools/api-audit-count.py", "AUDITED_RENAMES carries")
    for label, lineno in (("printed basis line", printed),
                          ("printed tag", tag),
                          ("json date field", field)):
        if lineno is None:
            print("self-test: FAILED — could not find the %s in tools/api-audit-count.py"
                  % label, file=sys.stderr)
            fail = 1
            continue
        listed = "doc-dates: NOT-EMITTED tools/api-audit-count.py:%d:" % lineno
        if any(line.startswith(listed) for line in lines):
            print("self-test: FAILED — the %s was classified NOT-EMITTED (%s)"
                  % (label, listed), file=sys.stderr)
            fail = 1
        else:
            print("self-test: the %s is emitted, not NOT-EMITTED" % label)
    if comment is None:
        print("self-test: FAILED — could not find the tools/*.py comment date",
              file=sys.stderr)
        fail = 1
    else:
        listed = "doc-dates: NOT-EMITTED tools/api-audit-count.py:%d:" % comment
        if not any(line.startswith(listed) for line in lines):
            print("self-test: FAILED — the comment date was not reported "
                  "NOT-EMITTED (%s)" % listed, file=sys.stderr)
            fail = 1
        else:
            print("self-test: the comment date is NOT-EMITTED, not clean (%s)" % listed)
    # The docstring cites a date that cannot be a commit of this repo. If the
    # classifier started treating docstrings as reports, the untouched tree
    # would have failed above; this pins the line the output must show.
    if not any(line.startswith("doc-dates: NOT-EMITTED tools/doc-dates.py:")
               and _IMPOSSIBLE_DATE in line for line in lines):
        print("self-test: FAILED — the docstring fixture date was not reported "
              "NOT-EMITTED", file=sys.stderr)
        fail = 1
    else:
        print("self-test: the docstring fixture date is NOT-EMITTED, not clean")
    if not any(line.startswith("doc-dates: NOT-EMITTED tools/machine-compare.py:")
               for line in lines):
        print("self-test: FAILED — tools/machine-compare.py's docstring date "
              "was not reported NOT-EMITTED", file=sys.stderr)
        fail = 1
    return fail


def _scratch_repo(cli):
    env = os.environ.copy()
    env["GIT_AUTHOR_DATE"] = "2027-01-02T12:00:00+00:00"
    env["GIT_COMMITTER_DATE"] = "2027-01-02T12:00:00+00:00"
    subprocess.check_call(["git", "init", "-q"], cwd=cli)
    subprocess.check_call(
        ["git", "config", "user.email", "doc-dates@example.com"], cwd=cli)
    subprocess.check_call(["git", "config", "user.name", "doc-dates"], cwd=cli)
    subprocess.check_call(
        ["git", "commit", "-q", "--allow-empty", "-m", "scratch"],
        cwd=cli, env=env)


def _printed_string_case():
    """The migration route that bit us, and the exclusion that must not be silent.

    Goes through main(), not a private helper the CLI could forget to call.
    A date written inside print(), a name that print interpolates, a field
    json.dumps prints, and a module-level constant a function prints are
    offenders at file:line. A comment and a docstring carrying the same date
    are NOT-EMITTED, and a run whose only tools date is that comment is not a
    green line with the exclusion missing.
    """
    fail = 0
    caught = tempfile.mkdtemp(prefix="doc-dates-selftest-printed.")
    quiet = tempfile.mkdtemp(prefix="doc-dates-selftest-comment.")
    try:
        _scratch_repo(caught)
        head = head_date(caught)
        first = first_commit_date(caught)
        if head is None or first is None or not (first <= head < _IMPOSSIBLE_DATE):
            print("self-test: FAILED — the printed-string fixture has no usable "
                  "commit date", file=sys.stderr)
            return 1
        os.makedirs(os.path.join(caught, "tools"))
        report = os.path.join(caught, "tools", "report.py")
        # The date sits off line 1 so a check that always prints :1 does not pass.
        report_text = "\n".join([
            '"""docstring stamped %s' % _IMPOSSIBLE_DATE,
            '"""',
            "# comment stamped %s" % _IMPOSSIBLE_DATE,
            'MODULE_STAMP = "%s"' % _IMPOSSIBLE_DATE,
            "",
            "def report():",
            '    print("basis (%s, `feat/printed`):")' % _IMPOSSIBLE_DATE,
            '    tag = "audited %s"' % _IMPOSSIBLE_DATE,
            '    print("- row %s" % tag)',
            '    payload = {"date": "%s", "branch": "feat/printed"}' % _IMPOSSIBLE_DATE,
            "    import json",
            "    print(json.dumps(payload))",
            '    print("module %s" % MODULE_STAMP)',
            "",
            "def build():",
            "    result = {}",
            '    result["basis"] = {"date": "%s"}' % _IMPOSSIBLE_DATE,
            "    return result",
            "",
            "def emit():",
            "    import json",
            "    result = build()",
            "    print(json.dumps(result))",
            "",
        ])
        with open(report, "w", encoding="utf-8") as fh:
            fh.write(report_text)
        lines = report_text.splitlines()

        def lineno(fragment):
            for i, line in enumerate(lines, 1):
                if fragment in line:
                    return i
            return None

        expected = [
            ("printed string", 'print("basis (%s' % _IMPOSSIBLE_DATE),
            ("interpolated tag", 'tag = "audited %s"' % _IMPOSSIBLE_DATE),
            ("json date field", '"date": "%s"' % _IMPOSSIBLE_DATE),
            ("json date field built in another function",
             '    result["basis"] = {"date": "%s"}' % _IMPOSSIBLE_DATE),
            ("module constant a function prints", 'MODULE_STAMP = "%s"' % _IMPOSSIBLE_DATE),
        ]
        rc, out, err = _capture(["--check", "--verbose", "--root", caught])
        text = (out + "\n" + err).splitlines()
        if rc == 0:
            print("self-test: FAILED — a printed string dated %s was accepted"
                  % _IMPOSSIBLE_DATE, file=sys.stderr)
            print(out, file=sys.stderr)
            print(err, file=sys.stderr)
            fail = 1
        else:
            for label, fragment in expected:
                n = lineno(fragment)
                named = "tools/report.py:%d: %s is after HEAD (%s)" % (
                    n, _IMPOSSIBLE_DATE, head)
                if named not in err.splitlines():
                    print("self-test: FAILED — %s was not rejected at file:line "
                          "(%s)" % (label, named), file=sys.stderr)
                    print(err, file=sys.stderr)
                    fail = 1
                else:
                    print("self-test: a %s dated %s is rejected (%s)"
                          % (label, _IMPOSSIBLE_DATE, named))
            for fragment, label in (
                    ("# comment stamped", "comment"),
                    ('"""docstring stamped', "docstring")):
                n = lineno(fragment)
                offender = "tools/report.py:%d: %s is after HEAD" % (n, _IMPOSSIBLE_DATE)
                listed = not_emitted_line({
                    "path": "tools/report.py", "line": n, "date": _IMPOSSIBLE_DATE})
                if offender in err or offender in out:
                    print("self-test: FAILED — the %s date was scanned as an "
                          "offender, not left NOT-EMITTED" % label, file=sys.stderr)
                    fail = 1
                elif listed not in text:
                    print("self-test: FAILED — the %s date was not reported "
                          "NOT-EMITTED (%s)" % (label, listed), file=sys.stderr)
                    fail = 1
                else:
                    print("self-test: a %s date in tools/*.py is NOT-EMITTED, "
                          "not an offender (%s)" % (label, listed))
            fail |= _expect_scope("the printed-string failure", text)
        rc, out, err = _capture(["--check", "--json", "--root", caught])
        if rc == 0:
            print("self-test: FAILED — --json accepted a printed string dated %s"
                  % _IMPOSSIBLE_DATE, file=sys.stderr)
            fail = 1
        else:
            try:
                payload = json.loads(out)
            except ValueError as exc:
                print("self-test: FAILED — --json did not print JSON (%s)" % exc,
                      file=sys.stderr)
                return 1
            offenders = {o.get("line"): o for o in payload.get("offenders", [])
                         if o.get("path") == "tools/report.py"}
            skipped = {item.get("line"): item for item in payload.get("not_emitted", [])
                       if item.get("path") == "tools/report.py"}
            printed_line = lineno('print("basis (%s' % _IMPOSSIBLE_DATE)
            comment_line = lineno("# comment stamped")
            printed = offenders.get(printed_line)
            comment = skipped.get(comment_line)
            if not printed or printed.get("bound") != "after":
                print("self-test: FAILED — --json did not report the printed "
                      "string as an offender (%s)" % payload.get("offenders"),
                      file=sys.stderr)
                fail = 1
            elif comment is None or comment.get("status") != "NOT-EMITTED":
                print("self-test: FAILED — --json did not report the comment "
                      "as NOT-EMITTED (%s)" % payload.get("not_emitted"),
                      file=sys.stderr)
                fail = 1
            elif comment.get("status") == "clean":
                print("self-test: FAILED — --json called the comment clean",
                      file=sys.stderr)
                fail = 1
            else:
                print("self-test: --json reports the printed string as an "
                      "offender and the comment as NOT-EMITTED, not clean")

        # The exclusion on a tree whose only tools date is a comment. rc 0 with
        # only the green line would be the silent-green this case exists to catch.
        _scratch_repo(quiet)
        os.makedirs(os.path.join(quiet, "docs"))
        os.makedirs(os.path.join(quiet, "tools"))
        qhead = head_date(quiet)
        with open(os.path.join(quiet, "docs", "SCRATCH.md"), "w", encoding="utf-8") as fh:
            fh.write("scratch divergence entry\n\nstamped %s\n" % qhead)
        quiet_py = "\n".join([
            "# comment stamped %s" % _IMPOSSIBLE_DATE,
            '"""docstring stamped %s' % _IMPOSSIBLE_DATE,
            '"""',
            "def report():",
            '    print("stamped %s")' % qhead,
            "",
        ])
        with open(os.path.join(quiet, "tools", "quiet.py"), "w", encoding="utf-8") as fh:
            fh.write(quiet_py)
        qlines = quiet_py.splitlines()
        qcomment = next(i for i, line in enumerate(qlines, 1) if line.startswith("# comment"))
        listed = not_emitted_line({
            "path": "tools/quiet.py", "line": qcomment, "date": _IMPOSSIBLE_DATE})
        rc, out, err = _capture(["--check", "--verbose", "--root", quiet])
        green = "doc-dates: no doc date is outside [%s, %s]" % (
            first_commit_date(quiet), qhead)
        if rc != 0 or listed not in out.splitlines() or green not in out.splitlines():
            print("self-test: FAILED — a tools/*.py comment dated %s was not "
                  "reported NOT-EMITTED on a passing check (rc=%s)"
                  % (_IMPOSSIBLE_DATE, rc), file=sys.stderr)
            print(out, file=sys.stderr)
            print(err, file=sys.stderr)
            fail = 1
        elif _IMPOSSIBLE_DATE + " is after HEAD" in (out + err):
            print("self-test: FAILED — the comment date was scanned as an offender",
                  file=sys.stderr)
            fail = 1
        elif out.strip() == green:
            print("self-test: FAILED — the comment date went silent-green",
                  file=sys.stderr)
            fail = 1
        else:
            fail |= _expect_scope("the comment-only passing check", out.splitlines())
            if fail == 0:
                print("self-test: a tools/*.py comment dated %s is NOT-EMITTED "
                      "on a passing check, not clean (%s)" % (_IMPOSSIBLE_DATE, listed))

        # A file that does not parse is not a clean result, even if the only
        # date in it looks like a printed string. Skipping it would hide the date.
        broken = tempfile.mkdtemp(prefix="doc-dates-selftest-parse.")
        try:
            _scratch_repo(broken)
            os.makedirs(os.path.join(broken, "tools"))
            with open(os.path.join(broken, "tools", "broken.py"), "w", encoding="utf-8") as fh:
                fh.write('print("stamped %s"\n' % _IMPOSSIBLE_DATE)
            rc, out, err = _capture(["--check", "--root", broken])
            if rc == 0 or "cannot classify tools/broken.py" not in err:
                print("self-test: FAILED — an unparseable tools/*.py was not "
                      "a classification failure (rc=%s)" % rc, file=sys.stderr)
                print(out, file=sys.stderr)
                print(err, file=sys.stderr)
                fail = 1
            elif "no doc date is outside" in out or "no doc date is outside" in err:
                print("self-test: FAILED — an unparseable tools/*.py still "
                      "printed the green line", file=sys.stderr)
                fail = 1
            else:
                print("self-test: an unparseable tools/*.py is a classification "
                      "failure, not a clean result")
        finally:
            shutil.rmtree(broken, ignore_errors=True)
    except (subprocess.CalledProcessError, OSError) as exc:
        print("self-test: FAILED — could not build the printed-string fixture (%s)"
              % exc, file=sys.stderr)
        return 1
    finally:
        shutil.rmtree(caught, ignore_errors=True)
        shutil.rmtree(quiet, ignore_errors=True)
    return fail


def _unchecked_impossible_date():
    """An out-of-scope markdown with an impossible date is UNCHECKED, not clean.

    Goes through main(), not a private helper the CLI could forget to call.
    rc 0 with only the green line is the silent-green this case exists to catch.
    rc 1 would mean the exclusion started scanning the file. Neither is UNCHECKED.
    """
    cli = tempfile.mkdtemp(prefix="doc-dates-selftest-cli.")
    fail = 0
    try:
        os.makedirs(os.path.join(cli, "docs"))
        os.makedirs(os.path.join(cli, "parity"))
        env = os.environ.copy()
        env["GIT_AUTHOR_DATE"] = "2027-01-02T12:00:00+00:00"
        env["GIT_COMMITTER_DATE"] = "2027-01-02T12:00:00+00:00"
        subprocess.check_call(["git", "init", "-q"], cwd=cli)
        subprocess.check_call(
            ["git", "config", "user.email", "doc-dates@example.com"], cwd=cli)
        subprocess.check_call(["git", "config", "user.name", "doc-dates"], cwd=cli)
        subprocess.check_call(
            ["git", "commit", "-q", "--allow-empty", "-m", "scratch"],
            cwd=cli, env=env)
        scratch_head = head_date(cli)
        scratch_first = first_commit_date(cli)
        if scratch_head is None or scratch_first is None:
            print("self-test: FAILED — the scratch repository has no commit date",
                  file=sys.stderr)
            return 1
        if not (scratch_first <= scratch_head < _IMPOSSIBLE_DATE):
            print("self-test: FAILED — the impossible date %s is not outside "
                  "[%s, %s]" % (_IMPOSSIBLE_DATE, scratch_first, scratch_head),
                  file=sys.stderr)
            return 1
        with open(os.path.join(cli, "docs", "SCRATCH.md"), "w", encoding="utf-8") as fh:
            fh.write("scratch divergence entry\n\nstamped %s\n" % scratch_head)
        with open(os.path.join(cli, _IMPOSSIBLE_REL), "w", encoding="utf-8") as fh:
            fh.write("not a ledger\n\nstamped %s\n" % _IMPOSSIBLE_DATE)

        named = unchecked_line(_IMPOSSIBLE_REL)
        rc, out, err = _capture(["--check", "--verbose", "--root", cli])
        text = out + err
        green = "doc-dates: no doc date is outside [%s, %s]" % (
            scratch_first, scratch_head)
        offender = "%s is after HEAD" % _IMPOSSIBLE_DATE
        if rc != 0 or named not in out.splitlines() or green not in out.splitlines():
            print("self-test: FAILED — an out-of-scope markdown dated %s was "
                  "not reported UNCHECKED (rc=%s)" % (_IMPOSSIBLE_DATE, rc),
                  file=sys.stderr)
            print(text, file=sys.stderr)
            fail = 1
        elif offender in text or _IMPOSSIBLE_REL + ":" in text:
            print("self-test: FAILED — %s was scanned as an offender, not left "
                  "UNCHECKED" % _IMPOSSIBLE_REL, file=sys.stderr)
            fail = 1
        elif out.strip() == green:
            print("self-test: FAILED — %s went silent-green" % _IMPOSSIBLE_REL,
                  file=sys.stderr)
            fail = 1
        elif not any("outside the scope (see --verbose)" in line
                     for line in out.splitlines()):
            print("self-test: FAILED — the unchecked case did not print the "
                  "scope line", file=sys.stderr)
            fail = 1
        elif not any("not emitted (see --verbose)" in line
                     for line in out.splitlines()):
            print("self-test: FAILED — the unchecked case did not print the "
                  "not-emitted count", file=sys.stderr)
            fail = 1
        else:
            print("self-test: an out-of-scope markdown dated %s is UNCHECKED, "
                  "not clean (%s)" % (_IMPOSSIBLE_DATE, named))

        rc, out, err = _capture(["--check", "--json", "--root", cli])
        if rc != 0:
            print("self-test: FAILED — --json rejected an unchecked date "
                  "(rc=%s, %s)" % (rc, err), file=sys.stderr)
            return 1
        try:
            payload = json.loads(out)
        except ValueError as exc:
            print("self-test: FAILED — --json did not print JSON (%s)" % exc,
                  file=sys.stderr)
            return 1
        item = next((x for x in payload.get("unchecked", [])
                     if x.get("path") == _IMPOSSIBLE_REL), None)
        offenders = [o for o in payload.get("offenders", [])
                     if o.get("path") == _IMPOSSIBLE_REL]
        if item is None or item.get("status") != "UNCHECKED" or offenders:
            print("self-test: FAILED — --json did not report %s as UNCHECKED "
                  "(%s)" % (_IMPOSSIBLE_REL, payload), file=sys.stderr)
            fail = 1
        elif item.get("status") == "clean":
            print("self-test: FAILED — --json called %s clean" % _IMPOSSIBLE_REL,
                  file=sys.stderr)
            fail = 1
        else:
            print("self-test: --json reports %s as UNCHECKED, not clean"
                  % _IMPOSSIBLE_REL)
    except (subprocess.CalledProcessError, OSError) as exc:
        print("self-test: FAILED — could not build the unchecked fixture (%s)"
              % exc, file=sys.stderr)
        return 1
    finally:
        shutil.rmtree(cli, ignore_errors=True)
    return fail


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true",
                    help="fail if a scanned doc date is outside [first commit, HEAD]")
    ap.add_argument("--verbose", action="store_true",
                    help="list markdown files outside the scan scope, each UNCHECKED")
    ap.add_argument("--json", action="store_true",
                    help="print the check as JSON, including UNCHECKED paths")
    ap.add_argument("--self-test", action="store_true",
                    help="prove the --check gate has teeth")
    ap.add_argument("--root", default=".",
                    help="repository root (default: the current directory)")
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)

    if args.self_test:
        return self_test(root)

    head = head_date(root)
    first = first_commit_date(root)
    if head is None or first is None:
        return 2
    if first > head:
        print("doc-dates: first commit date %s is after HEAD %s" % (first, head),
              file=sys.stderr)
        return 2
    # self-test calls this same classify/lines_from path, including via main().
    payload = classify(root, first, head)
    rc = outcome(payload)
    if args.json:
        shown = dict(payload)
        shown["summary"] = (
            "doc-dates: no doc date is outside [%s, %s]" % (first, head)
            if payload["ok"] else None)
        shown["lines"] = lines_from(payload, verbose=True)
        print(json.dumps(shown, indent=2))
        return rc
    return emit(rc, lines_from(payload, args.verbose))


if __name__ == "__main__":
    sys.exit(main())
