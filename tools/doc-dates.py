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

  Docs are the two existing scopes: `docs/**/*.md` plus the root markdown
  (README, AGENTS, CONTRIBUTING, SECURITY). Packages and tools are not the
  ledger; this gate does not scan them. Neither does `parity/`. That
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
  Then the untouched tree must pass. A gate that has never been seen red is
  not a gate. A gate that has only been seen red on day-drift will miss the
  next year typo.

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

USAGE
  tools/doc-dates.py --check       # THE GATE
  tools/doc-dates.py --self-test   # prove the gate has teeth
"""

import argparse
import datetime
import os
import re
import subprocess
import sys
import tempfile
import shutil

# A date token, not a digit run that happens to contain hyphens.
DATE_RE = re.compile(r"(?<![0-9])(20\d{2}-\d{2}-\d{2})(?![0-9])")

# Root markdown that is part of the same ledger as docs/. Packages stay out:
# their comments are not the divergence ledger this gate exists to order.
# parity/ stays out too: its interop transcript cites upstream and toolchain
# dates from before this repo's first commit, and those citations are true.
ROOT_DOCS = ("README.md", "AGENTS.md", "CONTRIBUTING.md", "SECURITY.md")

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


def doc_files(root):
    found = []
    docs = os.path.join(root, "docs")
    if os.path.isdir(docs):
        for dirpath, dirnames, names in os.walk(docs):
            dirnames[:] = [d for d in dirnames if d != ".git"]
            for name in names:
                if name.endswith(".md"):
                    found.append(os.path.join(dirpath, name))
    for name in ROOT_DOCS:
        path = os.path.join(root, name)
        if os.path.isfile(path):
            found.append(path)
    return sorted(found)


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


def check_tree(root, first, head):
    """The gate. Returns (rc, lines). rc is 0 when every doc date is in range."""
    offenders = scan(root, first, head)
    if not offenders:
        return 0, ["doc-dates: no doc date is outside [%s, %s]" % (first, head)]
    after = [o for o in offenders if o[3] == "after"]
    before = [o for o in offenders if o[3] == "before"]
    lines = [format_offender(rel, lineno, date, bound, first, head)
             for rel, lineno, date, bound in offenders]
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
    return 1, lines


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
        if rc != 0:
            print("self-test: FAILED — the untouched tree does not pass the check",
                  file=sys.stderr)
            for line in lines:
                print(line, file=sys.stderr)
            fail = 1
        else:
            print("self-test: the untouched tree passes the check")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if fail:
        print("self-test: FAILED — the check does not have teeth", file=sys.stderr)
        return 1
    print("self-test: the check rejects a date after HEAD, a year typo before "
          "the first commit, and a day before the first commit, and accepts a "
          "date inside [%s, %s]" % (first, head))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true",
                    help="fail if a doc date is outside [first commit, HEAD]")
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
    return emit(*check_tree(root, first, head))


if __name__ == "__main__":
    sys.exit(main())
