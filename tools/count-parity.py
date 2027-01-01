#!/usr/bin/env python3
"""tools/count-parity.py — the parity-row roll-up, MEASURED.

WHY: docs/COUNTS.md is a roll-up of every parity table in docs/CLONE-MAP.md.
It was hand-tallied and it went stale — a lane that added a table had to
remember to re-tally, and the previous roll-up's 40-table population never
counted 5 of the 45 status tables already in the tree. A number nobody can
re-run drifts, so this script IS the source of truth going forward. Same lesson
as tools/status.sh (PR #89) taught the README's Status block. Not wired into
CI yet (a follow-up can copy the README status job).

HOW A ROW IS COUNTED
  * a *status table* is a markdown table whose header row contains a `status`
    column; the row's verdict is that cell, normalized:
      - leading `**` / `✓` / backticks / bullets are stripped;
      - the verdict is the first verdict word (`matched` / `different` /
        `deferred`) at the front of the cell, with an optional `already` /
        `still` / `not yet` / `now` qualifier in front — so `already matched
        (stage 1, …)` counts as MATCHED;
      - `ported` / `already-had` / `already ported` name a PORT SURFACE, not a
        verdict, and do not count;
      - a cell whose prose explains an EXCLUSION (`not this slice (rate
        limiter, not heartbeats)`) is UNCLASSIFIED, not a verdict;
      - a row whose cell count does not match the header is malformed; the
        verdict is read from the LAST cell and the malformation is REPORTED.
  * three tables have a `status` column but are NOT test tables; they are
    excluded by name (see EXCLUDED_TABLES) and reported.

SCOPES: two, exactly as COUNTS.md has always kept them (PR #85 documented why
both are legitimate; they are not merged) —
  contemporaneous  every status table except the reconstructed Lane 1 one
  inclusive        contemporaneous + the reconstructed Lane 1 table

USAGE
  tools/count-parity.py                    # the roll-up, as a markdown table
  tools/count-parity.py --totals           # just the two scope totals
  tools/count-parity.py --json             # machine-readable
  tools/count-parity.py --check            # fail if COUNTS.md disagrees
  tools/count-parity.py --self-test        # prove the --check gate has teeth
  tools/count-parity.py --clone-map PATH   # count a different CLONE-MAP
"""

import argparse
import json
import re
import sys

VERDICTS = ("matched", "different", "deferred")

# Tables that have a `status` column but are not parity tables. The KEY is the
# lower-cased header signature; the VALUE says why, so a reader can check it.
EXCLUDED_TABLES = {
    "name|status": "L0-k history-fixture builder helpers — a surface inventory",
    "rpc|status|proxier tag": "client RPC widening — an RPC surface",
    "field|status": "Lane 8 stage 5 builder fields — a field inventory",
}


def strip_markup(cell):
    """Reduce a status cell to its verdict word, or None.

    The order matters. `already matched (stage 1, …)` IS a verdict — the leg was
    matched by an earlier stage and the row says so — so the verdict is looked
    for FIRST, on the whole cell. Only then are the `already …` prefixes that
    carry no verdict of their own (`already-had`, `already ported`) stripped,
    because those name a PORT SURFACE, not a verdict.
    """
    s = cell.strip().replace("**", "").replace("✓", "").replace("`", "").strip()
    s = re.sub(r"^[•\-*]\s*", "", s)
    low = s.lower()
    for qual in ("already ", "still ", "not yet ", "now "):
        if low.startswith(qual):
            for v in VERDICTS:
                if low[len(qual):].startswith(v):
                    return v
            break
    for v in VERDICTS:
        if low.startswith(v):
            return v
    for pref in ("already-had", "already had", "already ported", "already"):
        if low.startswith(pref):
            rest = s[len(pref):].strip(" —:-")
            if not rest:
                return None
            for v in VERDICTS:
                if rest.lower().startswith(v):
                    return v
            return None
    return None


def split_cells(row):
    """Split a markdown table row into cells.

    A row is `| a | b | c |`; we strip the leading/trailing pipe and split on
    `|`. That OVER-counts a cell whose prose contains a literal `|` — which
    happens in this document (the stage-2c `notes` cell contains
    `should_poll_routines |= update_accepted`). GitHub's markdown parser has
    the same problem, so the row is genuinely broken; we count the row's
    verdict anyway (it is the LAST cell) and REPORT the malformation rather
    than dropping the row.
    """
    s = row.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def find_tables(text):
    """Yield (start_line, end_line, header_cells, rows) for every markdown table."""
    lines = text.split("\n")
    out = []
    i = 0
    while i < len(lines):
        if not lines[i].startswith("|"):
            i += 1
            continue
        j = i
        while j < len(lines) and lines[j].startswith("|"):
            j += 1
        block = lines[i:j]
        hdr = split_cells(block[0])
        sep = len(block) > 1 and re.match(r"^\|[\s:\-|]+\|?$", block[1].strip()) is not None
        out.append((i + 1, j, hdr, block[2:] if sep else block[1:]))
        i = j
    return out


def heading_for(lines, line_no):
    """The nearest markdown heading at or above `line_no` (1-based)."""
    for idx in range(min(line_no, len(lines)) - 1, -1, -1):
        if lines[idx].startswith("##"):
            return lines[idx].lstrip("#").strip()
    return "(document root)"


def canonical(t):
    """The one-line form the doc publishes for a scope's totals."""
    return "%d tables, %d rows, %d matched, %d different, %d deferred, %d unclassified" % (
        t["tables"], t["rows"], t["matched"], t["different"], t["deferred"],
        t["unclassified"])


def measure(path):
    """Walk the CLONE-MAP and return the measurement."""
    with open(path) as fh:
        text = fh.read()
    lines = text.split("\n")

    results = []       # per-table records
    excluded = []      # (heading, header, why)
    unclassified = []  # (heading, line, raw cell, why)

    for (start, end, hdr, rows) in find_tables(text):
        if "status" not in hdr:
            continue
        sig = "|".join(h.lower() for h in hdr)
        if sig in EXCLUDED_TABLES:
            excluded.append((heading_for(lines, start), sig, EXCLUDED_TABLES[sig]))
            continue

        idx = hdr.index("status")
        heading = heading_for(lines, start)
        counts = {"matched": 0, "different": 0, "deferred": 0, "unclassified": 0}
        for n, row in enumerate(rows):
            cells = split_cells(row)
            line_no = start + 2 + n
            if len(cells) == len(hdr):
                cell = cells[idx]
            else:
                # A literal `|` inside a cell (more cells) or a missing cell
                # (fewer). The verdict is still the LAST cell.
                cell = cells[-1] if cells else ""
                why = ("row has %d cells, header has %d — the verdict was read "
                       "from the last cell" % (len(cells), len(hdr)))
                unclassified.append((heading, line_no, row.strip()[:120], why))
            v = strip_markup(cell)
            if v is None:
                low = cell.lower()
                if low.startswith("not ") or "not this slice" in low:
                    why = "exclusion note, not a verdict"
                elif cell.strip() == "":
                    why = "empty status cell"
                else:
                    why = "prose cell with no verdict word"
                unclassified.append((heading, line_no, cell[:120], why))
                counts["unclassified"] += 1
                continue
            counts[v] += 1
        results.append({"heading": heading, "start": start, "header": hdr,
                        "rows": len(rows), **counts})

    def total(rows):
        t = {"tables": len(rows), "rows": 0, "matched": 0, "different": 0,
             "deferred": 0, "unclassified": 0}
        for r in rows:
            t["rows"] += r["rows"]
            for k in ("matched", "different", "deferred", "unclassified"):
                t[k] += r[k]
        return t

    # The reconstructed Lane 1 table is reported on its own line and is never
    # folded into the contemporaneous body (PR #85).
    recon = [r for r in results if "RECONSTRUCTED" in r["heading"]]
    contemp = [r for r in results if r not in recon]
    return {"clone_map": path, "contemporaneous": total(contemp),
            "inclusive": total(results), "tables": results,
            "excluded_tables": excluded, "unclassified_rows": unclassified}


def check_counts(counts_path, contemp, inclusive):
    """Fail if COUNTS.md's stated totals disagree with the measurement.

    The match is WHOLE-STRING: the doc must carry the canonical form verbatim.
    A loose "the number 99 appears somewhere" test would pass on a doc that
    says 399, which is exactly the drift this gate exists to catch.
    """
    try:
        with open(counts_path) as fh:
            doc = fh.read()
    except OSError as exc:
        print("count-parity: cannot read %s: %s" % (counts_path, exc), file=sys.stderr)
        return 2

    failures = []
    for (label, t) in (("contemporaneous", contemp), ("inclusive", inclusive)):
        want = canonical(t)
        if want not in doc:
            failures.append((label, want))

    if failures:
        print("count-parity: %s's stated totals disagree with the measurement"
              % counts_path, file=sys.stderr)
        for (label, want) in failures:
            print("  %s: expected a line carrying exactly `%s`" % (label, want),
                  file=sys.stderr)
        print("::error title=docs/COUNTS.md parity totals are stale::"
              "Re-run 'tools/count-parity.py' and update docs/COUNTS.md's totals.",
              file=sys.stderr)
        return 1

    print("count-parity: %s's totals match the measurement "
          "(%d tables / %d rows inclusive; %d tables / %d rows contemporaneous)"
          % (counts_path, inclusive["tables"], inclusive["rows"],
             contemp["tables"], contemp["rows"]))
    return 0


def self_test(args, contemp, inclusive):
    """Prove the --check gate has teeth.

    A check that never fails proves nothing. This breaks exactly ONE number at
    a time in a scratch copy of the doc and asserts the check REJECTS each one,
    then asserts the untouched doc PASSES — the standard `tools/status.sh
    --self-test` holds itself to. It reuses this run's measurement, so it
    costs no extra work.
    """
    import os
    import shutil
    import tempfile

    try:
        with open(args.counts) as fh:
            original = fh.read()
    except OSError as exc:
        print("count-parity: cannot read %s: %s" % (args.counts, exc), file=sys.stderr)
        return 2

    tmp = tempfile.mkdtemp(prefix="count-parity-selftest.")
    try:
        scratch = os.path.join(tmp, "COUNTS.md")
        with open(scratch, "w") as fh:
            fh.write(original)

        def rejects(text):
            """True when the check REJECTS `text` (i.e. the doc is wrong)."""
            with open(scratch, "w") as fh:
                fh.write(text)
            # The check always runs against the CORRECT measurement: a doc that
            # disagrees with the tree MUST be rejected.
            return check_counts(scratch, contemp, inclusive) != 0

        fail = 0
        if rejects(original):
            print("self-test: FAILED — the untouched doc does not pass the check")
            fail = 1
        else:
            print("self-test: the untouched doc passes the check")

        for (label, t) in (("contemporaneous", contemp), ("inclusive", inclusive)):
            for field in ("tables", "rows", "matched", "different", "deferred",
                          "unclassified"):
                value = t[field]
                want = canonical(t)
                mutated = want.replace("%d " % value, "%d " % (value + 1), 1)
                broken = original.replace(want, mutated, 1)
                if mutated == want or broken == original:
                    print("self-test: FAILED — could not mutate the '%s' %s"
                          % (label, field))
                    fail = 1
                    continue
                if not rejects(broken):
                    print("self-test: FAILED — a doc with a wrong '%s' %s PASSED "
                          "the check" % (label, field))
                    fail = 1
                else:
                    print("self-test: a doc with a wrong '%s' %s is rejected"
                          % (label, field))

        if fail != 0:
            print("self-test: failed — the check does not have teeth", file=sys.stderr)
            return 1
        print("self-test: the check rejects every wrong number and accepts the right one")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--clone-map", default="docs/CLONE-MAP.md")
    ap.add_argument("--counts", default="docs/COUNTS.md",
                    help="the COUNTS.md to check against (with --check)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--totals", action="store_true",
                    help="print only the two scope totals, one per line")
    ap.add_argument("--check", action="store_true",
                    help="fail if COUNTS.md's stated totals disagree")
    ap.add_argument("--self-test", action="store_true",
                    help="prove the --check gate has teeth")
    args = ap.parse_args(argv)

    try:
        m = measure(args.clone_map)
    except OSError as exc:
        print("count-parity: cannot read %s: %s" % (args.clone_map, exc), file=sys.stderr)
        return 2

    contemp, inclusive = m["contemporaneous"], m["inclusive"]

    if args.json:
        print(json.dumps(m, indent=2))
        return 0

    if args.totals:
        for label, t in (("contemporaneous", contemp), ("inclusive", inclusive)):
            print("%s: %s" % (label, canonical(t)))
        return 0

    if args.check:
        return check_counts(args.counts, contemp, inclusive)

    if args.self_test:
        return self_test(args, contemp, inclusive)

    print("## Parity roll-up — measured from %s" % args.clone_map)
    print()
    print("| lane (CLONE-MAP heading) | rows | matched | different | deferred | unclassified |")
    print("|---|---:|---:|---:|---:|---:|")
    for r in m["tables"]:
        print("| %s | %d | %d | %d | %d | %d |" % (
            r["heading"], r["rows"], r["matched"], r["different"], r["deferred"],
            r["unclassified"]))
    print()
    print("| scope | tables | rows | matched | different | deferred | unclassified |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for label, t in (("contemporaneous", contemp), ("inclusive", inclusive)):
        print("| **%s** | %d | %d | %d | %d | %d | %d |" % (
            label, t["tables"], t["rows"], t["matched"], t["different"],
            t["deferred"], t["unclassified"]))
    print()
    if m["excluded_tables"]:
        print("### Excluded tables (not parity tables)")
        print()
        for (heading, sig, why) in m["excluded_tables"]:
            print("- `%s` — %s" % (heading, why))
        print()
    if m["unclassified_rows"]:
        print("### Unclassified rows (reported, never dropped)")
        print()
        for (heading, line_no, cell, why) in m["unclassified_rows"]:
            print("- %s:%d — %s" % (heading, line_no, why))
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
