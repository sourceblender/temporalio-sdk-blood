#!/usr/bin/env python3
"""tools/doc-dates.py — no doc date runs ahead of HEAD.

WHY: docs/ is the ledger that tells a later session which divergence was in
force when. Its dates are the ordering. Lanes stamped entries ahead of every
commit in the history (HEAD's author date is the latest commit date the
repository has), so the ordering was fictional: a reader could not tell which
stamp was in force when. A date later than HEAD is that fiction. This gate
refuses it.

THE GATE
  `--check` fails when an ISO date (YYYY-MM-DD) in a doc is later than HEAD's
  author date (`git log -1 --format=%ad --date=short`). A date equal to HEAD
  is legal — that is the day the commit landed. A past date is legal. The
  failure names the offending file:line.

  Docs are `docs/**/*.md` plus the root markdown (README, AGENTS,
  CONTRIBUTING, SECURITY). Packages and tools are not the ledger; this gate
  does not scan them.

  `--self-test` proves the teeth, the same standard tools/status.sh,
  tools/count-parity.py and tools/machine-compare.py hold themselves to.
  Scratch content, not the real tree:
    a date after HEAD  -> rejected, and the message names file:line
    the same content dated HEAD -> accepted
    a past date        -> accepted
  Then the untouched tree must pass. A gate that has never been seen red is
  not a gate.

  THE OBSERVED-RED PROOF (2027-01-02, branch `feat/doc-dates`):
    before CONTRIBUTING.md's stamp was corrected, `--check` EXITED 1 and
    printed `CONTRIBUTING.md:39: 2027-01-05 is after HEAD (2027-01-02)`.
    After that stamp was set to the introducing commit's date, `--check`
    EXITED 0. `--self-test` printed
    `docs/SCRATCH.md:3: 2027-01-03 is after HEAD (2027-01-02)` and accepted
    the same content at HEAD's date and a past date. It reproduces that
    scratch red on every run.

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
ROOT_DOCS = ("README.md", "AGENTS.md", "CONTRIBUTING.md", "SECURITY.md")


def head_date(root):
    """HEAD's author date, YYYY-MM-DD. None if git cannot answer."""
    try:
        out = subprocess.check_output(
            ["git", "log", "-1", "--format=%ad", "--date=short"],
            cwd=root, text=True, stderr=subprocess.STDOUT)
    except (subprocess.CalledProcessError, OSError) as exc:
        print("doc-dates: cannot read HEAD's commit date: %s" % exc,
              file=sys.stderr)
        return None
    date = out.strip()
    if not re.fullmatch(r"20\d{2}-\d{2}-\d{2}", date):
        print("doc-dates: HEAD date %r is not YYYY-MM-DD" % date,
              file=sys.stderr)
        return None
    return date


def shift_date(iso, days):
    day = datetime.datetime.strptime(iso, "%Y-%m-%d") + datetime.timedelta(days=days)
    return day.strftime("%Y-%m-%d")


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


def scan(root, head):
    """ISO dates strictly after `head`, as (relpath, line, date)."""
    offenders = []
    for path in doc_files(root):
        rel = os.path.relpath(path, root)
        with open(path, encoding="utf-8", errors="replace") as fh:
            for lineno, line in enumerate(fh, 1):
                for match in DATE_RE.finditer(line):
                    date = match.group(1)
                    if date > head:
                        offenders.append((rel, lineno, date))
    return offenders


def format_offenders(offenders, head):
    lines = []
    for rel, lineno, date in offenders:
        lines.append("%s:%d: %s is after HEAD (%s)" % (rel, lineno, date, head))
    return lines


def check_tree(root, head):
    """The gate. Returns (rc, lines). rc is 0 when no doc date exceeds head."""
    offenders = scan(root, head)
    if not offenders:
        return 0, ["doc-dates: no doc date is after HEAD (%s)" % head]
    lines = format_offenders(offenders, head)
    lines.append("doc-dates: %d date(s) after HEAD (%s)" % (len(offenders), head))
    lines.append("::error title=doc date is after HEAD::"
                 "A doc date later than the HEAD commit has no ordering. "
                 "Stamp from `git log -1 --format=%ad --date=short`, not from memory.")
    return 1, lines


def emit(rc, lines):
    stream = sys.stdout if rc == 0 else sys.stderr
    for line in lines:
        print(line, file=stream)
    return rc


def self_test(root):
    """Prove `--check` rejects a future date and accepts HEAD's date and a past one."""
    head = head_date(root)
    if head is None:
        return 2
    future = shift_date(head, 1)
    past = shift_date(head, -1)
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
            return check_tree(tmp, head)

        rc, lines = run(future)
        named = "docs/SCRATCH.md:3: %s is after HEAD (%s)" % (future, head)
        if rc == 0 or named not in lines:
            print("self-test: FAILED — scratch content dated after HEAD was not "
                  "rejected at file:line (rc=%s, %s)" % (rc, lines),
                  file=sys.stderr)
            fail = 1
        else:
            print("self-test: scratch content dated after HEAD is rejected (%s)"
                  % named)

        rc, lines = run(head)
        if rc != 0:
            print("self-test: FAILED — the same content dated HEAD did not pass "
                  "(%s)" % lines, file=sys.stderr)
            fail = 1
        else:
            print("self-test: the same content dated HEAD is accepted")

        rc, lines = run(past)
        if rc != 0:
            print("self-test: FAILED — a past date did not pass (%s)" % lines,
                  file=sys.stderr)
            fail = 1
        else:
            print("self-test: a past date is accepted")

        rc, lines = check_tree(root, head)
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
    print("self-test: the check rejects a future date and accepts HEAD's date "
          "and a past date")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true",
                    help="fail if a doc date is after HEAD's commit date")
    ap.add_argument("--self-test", action="store_true",
                    help="prove the --check gate has teeth")
    ap.add_argument("--root", default=".",
                    help="repository root (default: the current directory)")
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)

    if args.self_test:
        return self_test(root)

    head = head_date(root)
    if head is None:
        return 2
    return emit(*check_tree(root, head))


if __name__ == "__main__":
    sys.exit(main())
