#!/usr/bin/env python3
"""tools/count-parity.py — the parity-row roll-up, MEASURED.

WHY: docs/COUNTS.md is a roll-up of every parity table in docs/CLONE-MAP.md.
It was hand-tallied and it went stale — a lane that added a table had to
remember to re-tally, and the previous roll-up's 40-table population never
counted 5 of the 45 status tables already in the tree. A number nobody can
re-run drifts, so this script IS the source of truth going forward. Same lesson
as tools/status.sh (PR #89) taught the README's Status block. Wired into CI
as the `parity` job (`.github/workflows/ci.yml`).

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
  * a table whose header carries a unit word (`their leg` / `their test` /
    `leg` / `upstream name`) but no `status` column is NOT counted. A blocker
    inventory is not a verdict table, and folding it in would change the
    denominator silently — the failure a silent skip was already hiding.
    It is reported instead: the table count, and how many rows would be added
    if the tables were counted. That number is the decision; the listing is
    the investigation.

HOW A TABLE'S UNIT IS CLASSIFIED
  Rows of different tables do not measure the same thing. For ~110 PRs each
  row was one upstream test leg. PR #117 added a table whose rows are public
  API type names (`| upstream name | status |`), all `deferred`. Counting those
  as legs made `deferred` read 42 where 21 are legs and 21 are names — a
  category error, not a new deferral. The unit is read from the header, not
  from the prose of the rows:

    * NAME — a header cell is `upstream name`, or that phrase plus a space or
      a parenthetical (`upstream name (…)`).
    * LEG — a header cell is `their leg`, `their test`, or `leg`, or that
      phrase plus a space or a parenthetical (`their leg (…)`). A leading `#`
      is an index, not a unit; if another cell carries a leg (or name) word,
      that word wins.
    * AMBIGUOUS — the header has a `#` index column and no unit word. Default
      to `leg`, and LIST the table. Do not bucket it silently.
    * NEITHER — no unit word and no index column. Unit `unclassified`. LIST
      the table. Do NOT count its rows as legs.

  The aggregate scope lines stay the sum of every counted status table (legs
  + names + unclassified-unit), so the two lines CI and the docs already quote
  stay byte-compatible. The per-unit lines are additional, and `--check`
  requires them: a doc whose unit sub-counts are wrong but whose SUM matches
  the aggregate is rejected. That is the failure PR #117 would have hidden.

SCOPES: two, exactly as COUNTS.md has always kept them (PR #85 documented why
both are legitimate; they are not merged) —
  contemporaneous  every status table except the reconstructed Lane 1 one
  inclusive        contemporaneous + the reconstructed Lane 1 table

USAGE
  tools/count-parity.py                    # the roll-up, as a markdown table
  tools/count-parity.py --totals           # the two scope totals, then per-unit lines
  tools/count-parity.py --json             # machine-readable (each table has `unit`)
  tools/count-parity.py --verbose          # every row, with its unit and verdict
  tools/count-parity.py --check            # fail if COUNTS.md disagrees, including
                                           # the status-less unit exception count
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

# Internal unit key → the label `--totals` prints. Plural, matching the
# prose ("legs" / "names"). `unclassified` is the unit of a header that
# matched neither pattern; the label says so, so it is not confused with a
# verdict-unclassified *row*.
UNIT_LABELS = (
    ("leg", "legs"),
    ("name", "names"),
    ("unclassified", "unclassified-unit"),
)

# A unit word, then end / space / parenthetical. `leg` must not match
# `legacy`; `their leg` must not match `their legacy`.
_LEG_WORDS = ("their leg", "their test", "leg")
_NAME_WORDS = ("upstream name",)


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


def header_cell_key(cell):
    """A header cell, lower-cased, markup stripped, for unit matching."""
    s = cell.strip().lower().replace("**", "").replace("`", "").replace("✓", "")
    return re.sub(r"^[•\-*]\s*", "", s).strip()


def _word_cell(cell, word):
    """True when `cell` is `word`, or `word` plus a space or a parenthetical."""
    return cell == word or cell.startswith(word + " ") or cell.startswith(word + "(")


def has_unit_header(hdr):
    """True when a header cell is a unit word, with or without a qualifier.

    This is the inclusion signal for a table the status-column rule skips.
    A bare `#` is an index, not a unit word, and is not in this set — those
    tables are not parity tables waiting to be counted.
    """
    cells = [header_cell_key(c) for c in hdr]
    return any(_word_cell(c, w) for c in cells for w in (_NAME_WORDS + _LEG_WORDS))


def statusless_line(tables):
    """The one line `--totals` prints for unit tables with no `status` column.

    The row count is how many rows would join the denominator if the tables
    were counted. They are not counted.
    """
    rows = sum(t["rows"] for t in tables)
    return ("status-less unit tables (not counted): %d (%d rows would be added)"
            % (len(tables), rows))


def statusless_detail(t):
    """One per-table line. The row count is on the line, not in a follow-up."""
    return "  %s — `| %s |` (%s; %d rows, not counted)" % (
        t["heading"], header_shown(t["header"]), t["unit"], t["rows"])


def classify_unit(hdr):
    """Return (unit, note) for a status table's header.

    unit is `leg`, `name`, or `unclassified`. note is empty on a clean match,
    and a reason when the table was defaulted or matched neither pattern.
    """
    cells = [header_cell_key(c) for c in hdr]
    if any(_word_cell(c, w) for c in cells for w in _NAME_WORDS):
        return "name", ""
    if any(_word_cell(c, w) for c in cells for w in _LEG_WORDS):
        return "leg", ""
    if any(c == "#" for c in cells):
        return "leg", "ambiguous: index column and no unit word; defaulted to leg"
    shown = " | ".join(cells)
    return "unclassified", "header matched neither unit pattern: `%s`" % shown


def canonical(t):
    """The one-line form the doc publishes for a scope's totals."""
    return "%d tables, %d rows, %d matched, %d different, %d deferred, %d unclassified" % (
        t["tables"], t["rows"], t["matched"], t["different"], t["deferred"],
        t["unclassified"])


def empty_counts():
    return {"tables": 0, "rows": 0, "matched": 0, "different": 0,
            "deferred": 0, "unclassified": 0}


def unit_line(scope, label, t):
    """One per-unit total line. The label is the plural the docs quote."""
    return "%s (%s): %s" % (scope, label, canonical(t))


def scope_unit_lines(scope, by_unit_scope):
    return [unit_line(scope, label, by_unit_scope[key]) for key, label in UNIT_LABELS]


def header_shown(hdr):
    return " | ".join(h.strip() for h in hdr)


def measure(path):
    """Walk the CLONE-MAP and return the measurement."""
    with open(path) as fh:
        text = fh.read()
    lines = text.split("\n")

    results = []       # per-table records
    excluded = []      # (heading, header, why)
    unclassified = []  # (heading, line, raw cell, why)
    unclassified_unit = []  # tables whose header matched neither pattern
    ambiguous_unit = []     # `#` with no unit word; counted as legs, listed
    statusless_unit = []    # unit header, no status column; reported, not counted

    for (start, end, hdr, rows) in find_tables(text):
        if "status" not in hdr:
            # The skip used to be silent. A unit header with no status column
            # is the table a lane writes when it is inventorying blockers, and
            # it is also the table a lane writes when it loses the status
            # column. Report it. Do not count it: recounting an inventory is
            # a different silent denominator change.
            if has_unit_header(hdr):
                unit, _note = classify_unit(hdr)
                statusless_unit.append({
                    "heading": heading_for(lines, start),
                    "start": start,
                    "header": hdr,
                    "unit": unit,
                    "rows": len(rows),
                })
            continue
        sig = "|".join(header_cell_key(h) for h in hdr)
        if sig in EXCLUDED_TABLES:
            excluded.append((heading_for(lines, start), sig, EXCLUDED_TABLES[sig]))
            continue

        idx = hdr.index("status")
        heading = heading_for(lines, start)
        unit, unit_note = classify_unit(hdr)
        counts = {"matched": 0, "different": 0, "deferred": 0, "unclassified": 0}
        details = []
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
                details.append({"line": line_no, "verdict": "unclassified",
                                "row": row.strip()})
                continue
            counts[v] += 1
            details.append({"line": line_no, "verdict": v, "row": row.strip()})
        rec = {"heading": heading, "start": start, "header": hdr,
               "unit": unit, "unit_note": unit_note,
               "rows": len(rows), "rows_detail": details, **counts}
        results.append(rec)
        listed = {"heading": heading, "start": start, "header": hdr,
                  "why": unit_note}
        if unit == "unclassified":
            unclassified_unit.append(listed)
        elif unit_note:
            ambiguous_unit.append(listed)

    def total(rows):
        t = empty_counts()
        t["tables"] = len(rows)
        for r in rows:
            t["rows"] += r["rows"]
            for k in ("matched", "different", "deferred", "unclassified"):
                t[k] += r[k]
        return t

    def by_unit(rows):
        buckets = {"leg": [], "name": [], "unclassified": []}
        for r in rows:
            buckets[r["unit"]].append(r)
        return {k: total(v) for k, v in buckets.items()}

    # The reconstructed Lane 1 table is reported on its own line and is never
    # folded into the contemporaneous body (PR #85).
    recon = [r for r in results if "RECONSTRUCTED" in r["heading"]]
    contemp = [r for r in results if r not in recon]
    return {"clone_map": path, "contemporaneous": total(contemp),
            "inclusive": total(results),
            "by_unit": {"contemporaneous": by_unit(contemp),
                        "inclusive": by_unit(results)},
            "tables": results,
            "excluded_tables": excluded, "unclassified_rows": unclassified,
            "unclassified_unit_tables": unclassified_unit,
            "ambiguous_unit_tables": ambiguous_unit,
            "statusless_unit_tables": statusless_unit,
            "statusless_unit_line": statusless_line(statusless_unit)}


def json_ready(m):
    """The measurement without per-row detail (verbose-only)."""
    out = dict(m)
    tables = []
    for r in m["tables"]:
        t = dict(r)
        t.pop("rows_detail", None)
        tables.append(t)
    out["tables"] = tables
    return out


def check_counts(counts_path, contemp, inclusive, by_unit, statusless_unit):
    """Fail if COUNTS.md's stated totals disagree with the measurement.

    The match is WHOLE-STRING: the doc must carry the canonical form verbatim.
    A loose "the number 99 appears somewhere" test would pass on a doc that
    says 399, which is exactly the drift this gate exists to catch.

    The two aggregate lines are necessary but not sufficient. A doc whose
    per-unit lines are wrong while their SUM still matches the aggregate is
    the failure PR #117 hid (21 leg deferrals + 21 name deferrals, reported
    as 42 legs). Those lines are required too, as the full labeled line, so
    a historical mention of the same digits does not satisfy the gate.

    The status-less unit line is required the same way. Adding a
    `| their leg | current blocker |` table does not move the aggregate —
    the row is not counted — so a sum-only check stays green while the
    skip grows. The exception count is the thing that moves, and the doc
    has to acknowledge it.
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
    for scope in ("contemporaneous", "inclusive"):
        for line in scope_unit_lines(scope, by_unit[scope]):
            if line not in doc:
                failures.append((scope + " unit", line))
    sl_line = statusless_line(statusless_unit)
    if sl_line not in doc:
        failures.append(("status-less unit", sl_line))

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


def _print_unit_exceptions(m):
    """List tables the classifier did not silently bucket."""
    unc = m["unclassified_unit_tables"]
    amb = m["ambiguous_unit_tables"]
    print("unclassified-unit tables: %d" % len(unc))
    for t in unc:
        print("  %s — `| %s |` (not counted as legs)" % (
            t["heading"], header_shown(t["header"])))
    print("ambiguous-unit tables (defaulted to leg): %d" % len(amb))
    for t in amb:
        print("  %s — `| %s |`" % (t["heading"], header_shown(t["header"])))
    sl = m["statusless_unit_tables"]
    print(statusless_line(sl))
    for t in sl:
        print(statusless_detail(t))


def self_test(args, measurement):
    """Prove the --check gate has teeth.

    A check that never fails proves nothing. This breaks exactly ONE number at
    a time in a scratch copy of the doc and asserts the check REJECTS each one,
    then asserts the untouched doc PASSES — the standard `tools/status.sh
    --self-test` holds itself to. It also proves the failure PR #117 hid: unit
    sub-counts wrong while their SUM is right must go red. And it measures a
    scratch doc whose headers are the real shapes, so a classifier that
    buckets a name table as legs, or a header it does not recognize as legs,
    fails here rather than in a review.
    """
    import os
    import shutil
    import tempfile

    contemp = measurement["contemporaneous"]
    inclusive = measurement["inclusive"]
    by_unit = measurement["by_unit"]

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

        real_sl = measurement["statusless_unit_tables"]

        def rejects(text, c=contemp, i=inclusive, u=by_unit, sl=None):
            """True when the check REJECTS `text` (i.e. the doc is wrong)."""
            if sl is None:
                sl = real_sl
            with open(scratch, "w") as fh:
                fh.write(text)
            # The check always runs against the CORRECT measurement: a doc that
            # disagrees with the tree MUST be rejected.
            return check_counts(scratch, c, i, u, sl) != 0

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

        # The PR #117 failure: move one deferred from names to legs. The
        # aggregate line still says the same total. The check must go red.
        for scope, agg in (("contemporaneous", contemp), ("inclusive", inclusive)):
            legs = dict(by_unit[scope]["leg"])
            names = dict(by_unit[scope]["name"])
            legs_line = unit_line(scope, "legs", by_unit[scope]["leg"])
            names_line = unit_line(scope, "names", by_unit[scope]["name"])
            if names["deferred"] < 1 or legs_line not in original or names_line not in original:
                print("self-test: FAILED — cannot build the sum-preserving "
                      "%s swap (names deferred=%d)" % (scope, names["deferred"]))
                fail = 1
                continue
            legs["deferred"] += 1
            names["deferred"] -= 1
            if legs["deferred"] + names["deferred"] != agg["deferred"]:
                print("self-test: FAILED — %s swap did not preserve the sum"
                      % scope)
                fail = 1
                continue
            broken = original.replace(legs_line, unit_line(scope, "legs", legs), 1)
            broken = broken.replace(names_line, unit_line(scope, "names", names), 1)
            if canonical(agg) not in broken or broken == original:
                print("self-test: FAILED — the %s sum-preserving swap disturbed "
                      "the aggregate line" % scope)
                fail = 1
                continue
            if not rejects(broken):
                print("self-test: FAILED — %s unit sub-counts wrong but their "
                      "sum right PASSED the check" % scope)
                fail = 1
            else:
                print("self-test: a doc whose %s unit sub-counts are wrong but "
                      "their sum is right is rejected" % scope)

        # A doc that keeps the two aggregate lines and drops the unit lines
        # must also fail — otherwise the new lines are decoration.
        stripped = original
        missing = False
        for scope in ("contemporaneous", "inclusive"):
            for line in scope_unit_lines(scope, by_unit[scope]):
                if line not in stripped:
                    print("self-test: FAILED — unit line missing from the doc: %s"
                          % line)
                    fail = 1
                    missing = True
                    continue
                stripped = stripped.replace(line + "\n", "", 1)
        if not missing and not rejects(stripped):
            print("self-test: FAILED — a doc missing the unit lines PASSED")
            fail = 1
        elif not missing:
            print("self-test: a doc missing the unit lines is rejected")

        # The status-less exception count is part of the gate. A lane that
        # adds `| their leg | current blocker |` does not move the aggregate
        # (the row is not counted), so only this line can go red.
        sl_line = statusless_line(real_sl)
        if sl_line not in original:
            print("self-test: FAILED — status-less line missing from the doc: %s"
                  % sl_line)
            fail = 1
        else:
            dropped = original.replace(sl_line + "\n", "", 1)
            if dropped == original or not rejects(dropped):
                print("self-test: FAILED — a doc missing the status-less "
                      "exception line PASSED")
                fail = 1
            else:
                print("self-test: a doc missing the status-less exception "
                      "line is rejected")
            n_tables = len(real_sl)
            n_rows = sum(t["rows"] for t in real_sl)
            for (label, src, dst) in (
                    ("table count", ": %d (" % n_tables, ": %d (" % (n_tables + 1)),
                    ("row count", "(%d rows" % n_rows, "(%d rows" % (n_rows + 1))):
                mutated = sl_line.replace(src, dst, 1)
                broken = original.replace(sl_line, mutated, 1)
                if mutated == sl_line or broken == original or not rejects(broken):
                    print("self-test: FAILED — a doc with a wrong status-less "
                          "%s PASSED" % label)
                    fail = 1
                else:
                    print("self-test: a doc with a wrong status-less %s is "
                          "rejected" % label)
            added = list(real_sl) + [{
                "heading": "Added by a lane",
                "start": 1,
                "header": ["their leg", "current blocker"],
                "unit": "leg",
                "rows": 1,
            }]
            # The aggregate lines are untouched. The counted totals are the
            # real measurement's. Only the exception count moved.
            if not rejects(original, sl=added):
                print("self-test: FAILED — a lane that adds a status-less "
                      "unit table without acknowledging it PASSED, and the "
                      "aggregate did not move")
                fail = 1
            else:
                print("self-test: a lane that adds a status-less unit table "
                      "without acknowledging it is rejected, even though the "
                      "totals did not move")
            acked = original.replace(sl_line, statusless_line(added), 1)
            if acked == original or rejects(acked, sl=added):
                print("self-test: FAILED — acknowledging the added status-less "
                      "table did not pass")
                fail = 1
            else:
                print("self-test: a doc that acknowledges the added "
                      "status-less table passes, and the totals stay put")

        if not _self_test_scratch(tmp):
            fail = 1
        if not _self_test_synthetic_swap(tmp):
            fail = 1

        if fail != 0:
            print("self-test: failed — the check does not have teeth", file=sys.stderr)
            return 1
        print("self-test: the check rejects every wrong number and accepts the right one")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _self_test_scratch(tmp):
    """A scratch doc with the real header shapes, measured directly.

    One leg-level table and one name-level table must come back as different
    units. A header that matches no known pattern must be unclassified, not
    folded into legs. The other shapes in the tree (`their test`, `#` plus
    `their test`, bare `leg`, a qualified `their leg (…)`) must be legs, and
    a bare `#` with no unit word must default to leg AND be listed.
    """
    import os

    doc = """# scratch

## Leg their-leg
| their leg | status |
|---|---|
| alpha | matched |

## Leg their-test
| their test | the port | status |
|---|---|---|
| beta | different |

## Leg numbered
| # | their test | ours | status |
|---|---|---|---|
| 1 | gamma | g | deferred |

## Leg bare-leg
| leg | their oracle | status |
|---|---|---|
| delta | matched |

## Leg qualified
| their leg (`cancel_wf.rs`) | ours | status |
|---|---|---|
| epsilon | matched |

## Name ledger
| upstream name | status |
|---|---|
| `CoreMeter` | deferred — blocked on otel |
| `CustomMetricAttributes` | deferred — n/a: trait object |

## Neither
| widget | status |
|---|---|
| thing | matched |

## Ambiguous index
| # | notes | status |
|---|---|---|
| 1 | prose | matched |

## Excluded surface
| name | status |
|---|---|
| add_cancelled | ported |

## Status-less inventory
| their leg | current blocker |
|---|---|
| alpha | matched — looks like a verdict |
"""
    path = os.path.join(tmp, "CLONE-MAP.md")
    with open(path, "w") as fh:
        fh.write(doc)
    m = measure(path)
    bu = m["by_unit"]["inclusive"]
    fail = 0

    def expect(cond, msg):
        nonlocal fail
        if cond:
            print("self-test: " + msg)
        else:
            print("self-test: FAILED — " + msg)
            fail = 1

    legs = [t for t in m["tables"] if t["unit"] == "leg"]
    names = [t for t in m["tables"] if t["unit"] == "name"]
    neither = [t for t in m["tables"] if t["unit"] == "unclassified"]
    expect(len(names) == 1 and names[0]["rows"] == 2 and names[0]["deferred"] == 2,
           "the name-level table is reported as names, not legs")
    expect(bu["name"]["tables"] == 1 and bu["name"]["rows"] == 2
           and bu["name"]["deferred"] == 2 and bu["name"]["matched"] == 0,
           "name totals are the name table alone")
    expect(bu["leg"]["deferred"] == 1 and bu["name"]["deferred"] == 2
           and bu["leg"]["deferred"] != bu["name"]["deferred"],
           "leg and name sub-counts are reported separately")
    expect(len(neither) == 1 and neither[0]["heading"] == "Neither"
           and neither[0]["rows"] == 1,
           "a header matching no known pattern is unclassified, not a leg")
    expect(bu["unclassified"]["tables"] == 1 and bu["unclassified"]["rows"] == 1
           and bu["unclassified"]["matched"] == 1,
           "the unmatched table's row is not counted as a leg")
    expect(all(t["heading"] != "Neither" for t in legs),
           "the unmatched table is absent from the leg bucket")
    # 5 explicit leg tables + the ambiguous `#` default = 6 leg tables, 6 rows.
    expect(bu["leg"]["tables"] == 6 and bu["leg"]["rows"] == 6
           and bu["leg"]["matched"] == 4 and bu["leg"]["different"] == 1
           and bu["leg"]["deferred"] == 1,
           "their leg / their test / # + their test / leg / qualified their leg "
           "count as legs, and the ambiguous # defaults to leg")
    amb_heads = [t["heading"] for t in m["ambiguous_unit_tables"]]
    expect(amb_heads == ["Ambiguous index"],
           "the ambiguous # table is listed, not silently bucketed")
    unc_heads = [t["heading"] for t in m["unclassified_unit_tables"]]
    expect(unc_heads == ["Neither"],
           "the unmatched header is listed in the tool's unclassified-unit output")
    numbered = [t for t in m["tables"] if t["heading"] == "Leg numbered"]
    expect(len(numbered) == 1 and numbered[0]["unit"] == "leg"
           and numbered[0]["unit_note"] == "",
           "a # table whose later column is `their test` is a leg, not ambiguous")
    expect(len(m["excluded_tables"]) == 1
           and m["excluded_tables"][0][1] == "name|status",
           "the excluded `name | status` surface is not a name-unit parity table")
    # Aggregate still includes the unclassified-unit row; legs do not.
    expect(m["inclusive"]["rows"] == 9 and bu["leg"]["rows"] + bu["name"]["rows"] == 8,
           "the aggregate counts the unmatched table; the leg total does not")
    # A unit header with no status column, even one whose cell says `matched`,
    # is not a verdict. Counting it would be the silent denominator change the
    # report exists to prevent.
    sl = m["statusless_unit_tables"]
    expect(len(sl) == 1 and sl[0]["heading"] == "Status-less inventory"
           and sl[0]["unit"] == "leg" and sl[0]["rows"] == 1
           and sl[0]["header"] == ["their leg", "current blocker"],
           "a `| their leg | current blocker |` table is listed, not counted")
    expect(statusless_line(sl) ==
           "status-less unit tables (not counted): 1 (1 rows would be added)",
           "the exception line says how many rows would be added")
    expect(m["inclusive"]["matched"] == 5 and m["inclusive"]["rows"] == 9,
           "a matched-looking cell in a status-less table does not move the totals")
    expect(all(t["heading"] != "Status-less inventory" for t in m["tables"]),
           "the status-less table is absent from the counted set")
    if fail:
        return False
    print("self-test: scratch doc reports legs and names separately, and an "
          "unknown header as unclassified")
    return True


def _self_test_synthetic_swap(tmp):
    """The check itself, on numbers that are not the tree's.

    Proves the gate goes red when the two unit sub-counts are wrong even
    though their SUM is right, independent of whatever the CLONE-MAP currently
    measures. A correct synthetic doc must pass.
    """
    import os

    leg = {"tables": 1, "rows": 2, "matched": 1, "different": 0,
           "deferred": 1, "unclassified": 0}
    name = {"tables": 1, "rows": 3, "matched": 0, "different": 0,
            "deferred": 3, "unclassified": 0}
    unc = empty_counts()
    agg = empty_counts()
    for part in (leg, name, unc):
        for k in agg:
            agg[k] += part[k]
    units = {"leg": leg, "name": name, "unclassified": unc}
    by_unit = {"contemporaneous": units, "inclusive": units}

    def render(leg_t, name_t):
        u = {"leg": leg_t, "name": name_t, "unclassified": unc}
        lines = []
        for scope in ("contemporaneous", "inclusive"):
            lines.append("%s: %s" % (scope, canonical(agg)))
        for scope in ("contemporaneous", "inclusive"):
            lines.extend(scope_unit_lines(scope, u))
        lines.append(statusless_line([]))
        return "\n".join(lines) + "\n"

    path = os.path.join(tmp, "synthetic-COUNTS.md")
    good = render(leg, name)
    with open(path, "w") as fh:
        fh.write(good)
    if check_counts(path, agg, agg, by_unit, []) != 0:
        print("self-test: FAILED — the synthetic doc with the right unit "
              "split does not pass")
        return False

    # Independent of the tree: a doc whose totals are right but which does
    # not acknowledge a status-less unit table must go red. The aggregate
    # line is the same string either way — that is the point.
    added = [{"heading": "Added by a lane", "start": 1,
              "header": ["their leg", "current blocker"],
              "unit": "leg", "rows": 1}]
    if check_counts(path, agg, agg, by_unit, added) == 0:
        print("self-test: FAILED — synthetic doc that does not acknowledge "
              "an added status-less table PASSED")
        return False
    acked = good.replace(statusless_line([]), statusless_line(added), 1)
    with open(path, "w") as fh:
        fh.write(acked)
    if canonical(agg) not in acked or check_counts(path, agg, agg, by_unit, added) != 0:
        print("self-test: FAILED — acknowledging the synthetic status-less "
              "table did not pass")
        return False
    print("self-test: synthetic check goes red when a status-less unit table "
          "is added and the doc does not acknowledge it")

    swapped_leg = dict(leg)
    swapped_name = dict(name)
    swapped_leg["deferred"] += 1
    swapped_name["deferred"] -= 1
    # Sum of deferred is still agg["deferred"]; the aggregate line is untouched.
    bad = render(swapped_leg, swapped_name)
    if canonical(agg) not in bad:
        print("self-test: FAILED — synthetic swap lost the aggregate line")
        return False
    with open(path, "w") as fh:
        fh.write(bad)
    if check_counts(path, agg, agg, by_unit, []) == 0:
        print("self-test: FAILED — synthetic unit sub-counts wrong but their "
              "sum right PASSED the check")
        return False
    print("self-test: synthetic check goes red when unit sub-counts are wrong "
          "and their sum is right")
    return True


def format_verbose(m):
    """One line per row, with the table's unit on the row."""
    out = ["## Rows — unit per row, from %s" % m["clone_map"], ""]
    for r in m["tables"]:
        note = (" (%s)" % r["unit_note"]) if r.get("unit_note") else ""
        out.append("### %s  [unit: %s]%s" % (r["heading"], r["unit"], note))
        for d in r.get("rows_detail", []):
            out.append("L%d  unit=%s  verdict=%s  %s" % (
                d["line"], r["unit"], d["verdict"], d["row"]))
        out.append("")
    if (m["unclassified_unit_tables"] or m["ambiguous_unit_tables"]
            or m["statusless_unit_tables"]):
        out.append("### Unit exceptions")
        out.append("")
    for t in m["unclassified_unit_tables"]:
        out.append("- unclassified-unit: %s — `| %s |` (not counted as legs)" % (
            t["heading"], header_shown(t["header"])))
    for t in m["ambiguous_unit_tables"]:
        out.append("- ambiguous (defaulted to leg): %s — `| %s |`" % (
            t["heading"], header_shown(t["header"])))
    if m["statusless_unit_tables"]:
        out.append("- " + statusless_line(m["statusless_unit_tables"]))
    for t in m["statusless_unit_tables"]:
        out.append("- status-less unit (not counted): %s — `| %s |` "
                   "(%s; %d rows would be added)" % (
                       t["heading"], header_shown(t["header"]), t["unit"],
                       t["rows"]))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--clone-map", default="docs/CLONE-MAP.md")
    ap.add_argument("--counts", default="docs/COUNTS.md",
                    help="the COUNTS.md to check against (with --check)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--totals", action="store_true",
                    help="print the two scope totals, then the per-unit lines")
    ap.add_argument("--verbose", action="store_true",
                    help="print every row with its unit and verdict")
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
    by_unit = m["by_unit"]

    if args.json:
        print(json.dumps(json_ready(m), indent=2))
        return 0

    if args.totals:
        # The first two lines are the historical form, byte-compatible.
        # Per-unit lines follow; they are what makes a mixed-unit table visible.
        for label, t in (("contemporaneous", contemp), ("inclusive", inclusive)):
            print("%s: %s" % (label, canonical(t)))
        for scope in ("contemporaneous", "inclusive"):
            for line in scope_unit_lines(scope, by_unit[scope]):
                print(line)
        _print_unit_exceptions(m)
        return 0

    if args.check:
        return check_counts(args.counts, contemp, inclusive, by_unit,
                            m["statusless_unit_tables"])

    if args.self_test:
        return self_test(args, m)

    if args.verbose:
        print(format_verbose(m))
        return 0

    print("## Parity roll-up — measured from %s" % args.clone_map)
    print()
    print("| lane (CLONE-MAP heading) | unit | rows | matched | different | deferred | unclassified |")
    print("|---|---|---:|---:|---:|---:|---:|")
    for r in m["tables"]:
        print("| %s | %s | %d | %d | %d | %d | %d |" % (
            r["heading"], r["unit"], r["rows"], r["matched"], r["different"],
            r["deferred"], r["unclassified"]))
    print()
    print("| scope | unit | tables | rows | matched | different | deferred | unclassified |")
    print("|---|---|---:|---:|---:|---:|---:|---:|")
    for label, t in (("contemporaneous", contemp), ("inclusive", inclusive)):
        print("| **%s** | all | %d | %d | %d | %d | %d | %d |" % (
            label, t["tables"], t["rows"], t["matched"], t["different"],
            t["deferred"], t["unclassified"]))
        for key, ulabel in UNIT_LABELS:
            u = by_unit[label][key]
            print("| %s | %s | %d | %d | %d | %d | %d | %d |" % (
                label, ulabel, u["tables"], u["rows"], u["matched"],
                u["different"], u["deferred"], u["unclassified"]))
    print()
    if m["excluded_tables"]:
        print("### Excluded tables (not parity tables)")
        print()
        for (heading, sig, why) in m["excluded_tables"]:
            print("- `%s` — %s" % (heading, why))
        print()
    print("### Unclassified-unit tables (header matched neither pattern; not counted as legs)")
    print()
    if m["unclassified_unit_tables"]:
        for t in m["unclassified_unit_tables"]:
            print("- %s — `| %s |`" % (t["heading"], header_shown(t["header"])))
    else:
        print("(none)")
    print()
    print("### Ambiguous tables (defaulted to leg)")
    print()
    if m["ambiguous_unit_tables"]:
        for t in m["ambiguous_unit_tables"]:
            print("- %s — `| %s |`" % (t["heading"], header_shown(t["header"])))
    else:
        print("(none)")
    print()
    print("### Status-less unit tables (unit header, no `status` column; not counted)")
    print()
    print(statusless_line(m["statusless_unit_tables"]))
    print()
    if m["statusless_unit_tables"]:
        for t in m["statusless_unit_tables"]:
            print("- %s" % statusless_detail(t).strip())
    else:
        print("(none)")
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
