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

  Docs are the two existing scopes: `docs/**/*.md` plus every root `*.md`
  (today: README, AGENTS, CONTRIBUTING, SECURITY). Packages and tools are not
  the ledger; this gate does not scan them. Neither does `parity/`. That
  exclusion is the precision, not an oversight: the interop transcript cites
  dates from before this repo existed, and those citations are true.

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

  The scope is part of the claim. `--check` prints it on success and on
  failure, after the existing green line (that line stays byte-compatible;
  CI and the docs quote it):

      doc-dates: scanned N files in [docs/**/*.md, root *.md]; M markdown files outside the scope (see --verbose)

  N is the two globs. M is every other markdown file — `parity/`,
  `packages/`, `examples/`, `.github/`, not only the two exclusions the
  ledger discusses. A green line without that sentence is a smaller success
  than a reader assumes. `--verbose` and `--json` list each skipped path as
  `UNCHECKED`. That is not a clean result: the tool did not look, so it must
  not report the file as having no date outside the interval.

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
  The scope line is required on both the red cases and the green ones.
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

USAGE
  tools/doc-dates.py --check            # THE GATE (prints the scope line)
  tools/doc-dates.py --check --verbose  # list UNCHECKED markdown by path
  tools/doc-dates.py --check --json     # same list, as JSON
  tools/doc-dates.py --self-test        # prove the gate has teeth
"""

import argparse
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

# The two globs `--check` prints. Root `*.md` is every markdown file whose
# parent is the repository root (today README, AGENTS, CONTRIBUTING, SECURITY),
# not an allowlist a new root file could sit outside of in silence. Packages
# stay out: their comments are not the divergence ledger this gate exists to
# order. parity/ stays out too: its interop transcript cites upstream and
# toolchain dates from before this repo's first commit, and those citations
# are true. Every other markdown file is UNCHECKED, and the output says so.
SCOPE_GLOBS = ("docs/**/*.md", "root *.md")

# The stamp the ceiling waved through. A year typo, not a day of drift.
ESCAPED_YEAR_TYPO = "2026-01-06"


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


def _nfiles(n, kind):
    if kind == "markdown":
        word = "markdown file" if n == 1 else "markdown files"
    else:
        word = "file" if n == 1 else "files"
    return "%d %s" % (n, word)


def scope_line(n_scanned, n_outside):
    """The scope claim. Printed on success and on failure, not only when asked."""
    return ("doc-dates: scanned %s in [%s]; %s outside the scope (see --verbose)"
            % (_nfiles(n_scanned, "file"), ", ".join(SCOPE_GLOBS),
               _nfiles(n_outside, "markdown")))


def unchecked_line(rel):
    return "doc-dates: UNCHECKED %s" % rel


def classify(root, first, head):
    """Partition markdown into scanned and UNCHECKED, then scan only the first.

    An out-of-scope file is not an offender and not a clean result. Its status
    is UNCHECKED either way — a date the tool did not look at is not "no date".
    """
    scanned = doc_files(root)
    scanned_norm = {os.path.normpath(p) for p in scanned}
    outside = sorted(
        p for p in _walk_markdown(root)
        if os.path.normpath(p) not in scanned_norm)
    raw = scan(root, first, head)
    return {
        "ok": not raw,
        "first": first,
        "head": head,
        "scope": list(SCOPE_GLOBS),
        "scanned": [os.path.relpath(p, root) for p in scanned],
        "unchecked": [
            {"path": os.path.relpath(p, root), "status": "UNCHECKED"}
            for p in outside
        ],
        "offenders": [
            {"path": rel, "line": lineno, "date": date, "bound": bound}
            for rel, lineno, date, bound in raw
        ],
    }


def lines_from(payload, verbose):
    """Text report. The green line, when present, is byte-compatible and first."""
    first, head = payload["first"], payload["head"]
    offenders = payload["offenders"]
    scope = scope_line(len(payload["scanned"]), len(payload["unchecked"]))
    if not offenders:
        lines = ["doc-dates: no doc date is outside [%s, %s]" % (first, head), scope]
    else:
        lines = [format_offender(o["path"], o["line"], o["date"], o["bound"], first, head)
                 for o in offenders]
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
    return lines


def scan(root, first, head):
    """ISO dates outside [first, head], as (relpath, line, date, bound).

    bound is "before" or "after", so the error text can say which bound.
    """
    offenders = []
    for path in doc_files(root):
        rel = os.path.relpath(path, root)
        with open(path, encoding="utf-8", errors="replace") as fh:
            for lineno, line in enumerate(fh, 1):
                for match in DATE_RE.finditer(line):
                    date = match.group(1)
                    if date < first:
                        offenders.append((rel, lineno, date, "before"))
                    elif date > head:
                        offenders.append((rel, lineno, date, "after"))
    return offenders


def format_offender(rel, lineno, date, bound, first, head):
    if bound == "after":
        return "%s:%d: %s is after HEAD (%s)" % (rel, lineno, date, head)
    return "%s:%d: %s is before the first commit (%s)" % (rel, lineno, date, first)


def check_tree(root, first, head, verbose=False):
    """The gate. Returns (rc, lines). rc is 0 when every scanned doc date is in range.

    rc 0 is not a claim about markdown outside the two globs. Those paths are
    listed when verbose is set, each as UNCHECKED.
    """
    payload = classify(root, first, head)
    return (0 if payload["ok"] else 1), lines_from(payload, verbose)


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
    """The scope line is part of the claim, on red and on green."""
    if not any("outside the scope (see --verbose)" in line for line in lines):
        print("self-test: FAILED — %s did not print the scope line (%s)"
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

        fail |= _unchecked_impossible_date()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if fail:
        print("self-test: FAILED — the check does not have teeth", file=sys.stderr)
        return 1
    print("self-test: the check rejects a date after HEAD, a year typo before "
          "the first commit, and a day before the first commit, accepts a "
          "date inside [%s, %s], and reports an out-of-scope impossible date "
          "as UNCHECKED, not clean" % (first, head))
    return 0


# A date that cannot be a commit of this repo and is not an upstream citation.
# Built here, not written into a scanned markdown file: quoting it in docs/
# would make the lesson fail the rule it banks.
_IMPOSSIBLE_DATE = "2099-01-01"
_IMPOSSIBLE_REL = "parity/not-a-ledger.md"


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
    rc = 0 if payload["ok"] else 1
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
