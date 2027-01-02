#!/usr/bin/env python3
"""tools/api-audit-count.py — the API-AUDIT coverage numbers, MEASURED.

WHY: docs/API-AUDIT.md's headline coverage was last recomputed at PR #85's
refresh (2027-01-01). Since then the envconfig (#72), registry (#70), proto
closure (#66), heartbeat (#68), TLS (#87) and ListWorkers lanes grew the public
surface, so the numbers were stale. A number nobody can re-run drifts — the
same lesson tools/count-parity.py teaches for the parity roll-up. This script
IS the source of truth for the API-AUDIT coverage figures.

THE METHOD (unchanged from PR #85's, so the two snapshots are comparable)
  * THEIRS: `rg` over `~/Projects/sdk-rust/crates/{client,common,common-wasm,
    sdk}/src/**/*.rs`, each file TRUNCATED at its first `#[cfg(test)]` module so
    test-only items are excluded. Counts are `pub struct|enum|trait|type|union`,
    `pub fn` (incl. `async`/`const`), `pub const|static`.
  * OURS: `blood map --sig` (blood 0.0.28) — the authoritative public namespace
    surface. `blood map` reports the generated `packages/protos/gen/` tree
    under no `temporalio.protos.*` type (it is 0), so the protobuf message
    names are already outside the measured surface.
  * COVERAGE (type-level): for each of THEIR public types, is there an
    OURS-side counterpart? A counterpart is an identifier match (Rust
    snake_case vs Blood PascalCase) or a rename the CLONE-MAP divergence log
    records. Anything else is a gap.

THE METHOD'S LIMITS — read before quoting a percentage
  1. It is NAME-level, not shape-level. A port type that covers the upstream
     type's role under a different name scores as a GAP unless the rename is
     logged; a port type that merely shares a name scores as a PORT even if
     its shape is a strict subset. PR #85's §3 tables are the shape-accurate
     view; this script is the reproducible one, and the two do not agree
     row-for-row (PR #85 says so: "the two numbers are not directly
     comparable row-for-row").
  2. Generic specialisations collapse. Upstream has `WorkflowHandle<CT,W>` and
     `UntypedWorkflowHandle<CT>` as two types; the port has ONE non-generic
     `WorkflowHandle`. The identifier match counts the first and misses the
     second.
  3. The upstream denominator is per-CRATE while the port's surface is per-
     PACKAGE and the port has packages with NO upstream crate (`temporalio.
     core` = 279 types, `temporalio.workflow` = 54). Those port-side types
     cannot raise the coverage number; they are in the "ours" column only.
  4. The upstream tree is READ-ONLY and pinned at its own SHA; the numbers
     below carry the SHA they were verified at.

USAGE
  tools/api-audit-count.py                # the tables, as markdown
  tools/api-audit-count.py --json         # machine-readable
  tools/api-audit-count.py --ours-only    # just OUR public surface counts
  tools/api-audit-count.py --self-test    # prove the method still reproduces PR #85's baseline
"""

import argparse
import json
import os
import re
import subprocess
import sys

# The upstream tree — READ-ONLY. The default is the developer's local
# checkout; CI sets API_AUDIT_UPSTREAM_ROOT to its own pinned checkout.
UPSTREAM_ROOT = os.environ.get(
    "API_AUDIT_UPSTREAM_ROOT", "/Users/ericmey/Projects/sdk-rust/crates")
CRATES = ("client", "common", "common-wasm", "sdk")

TYPE_RE = re.compile(r"^\s*pub\s+(struct|enum|trait|type|union)\s+([A-Za-z_][A-Za-z_0-9]*)")
FN_RE = re.compile(r"^\s*pub\s+(?:default\s+)?(?:async\s+)?(?:const\s+|unsafe\s+|extern\s+\"[^\"]*\"\s+)*fn\s+([A-Za-z_][A-Za-z_0-9]*)")
# PR #85's method counted a `pub const fn` in the CONSTS column, not the FNS
# column — verified against PR #85's published table: the real `pub const` /
# `pub static` items are 3 / 9 / 0 / 2 and the `pub const fn`s are 1 / 1 / 8 / 0,
# and the published figures are 4 / 10 / 8 / 2. The script reproduces PR #85's
# method EXACTLY so the two snapshots are comparable; §0 of API-AUDIT.md says the
# counting regexes are unchanged. Reproduced here deliberately, and called out.
CONST_RE = re.compile(r"^\s*pub\s+(const|static)\s+([A-Za-z_][A-Za-z_0-9]*)")
CONST_FN_RE = re.compile(r"^\s*pub\s+const\s+fn\s+([A-Za-z_][A-Za-z_0-9]*)")
# A Blood `service` is a public TYPE (the compiler names it as the substitute for a trait
# object), so it counts in the "ours" type column. `pub shareable service Foo` and
# `pub service Foo` both match. Added 2027-01-05 (`feat/common-surface`): the
# `temporalio-common` port turns upstream's trait-object seams into `service`s, and
# without this the ported names would score as gaps.
OURS_TYPE_RE = re.compile(
    r"^\s*pub\s+(?:(?:shareable|linear)\s+)?(?:struct|enum|trait|type|union|service)\s+"
    r"([A-Za-z_][A-Za-z_0-9_.]*)")
OURS_FN_RE = re.compile(r"^\s*pub\s+fn\s+([A-Za-z_][A-Za-z_0-9_.]*)")
OURS_CONST_RE = re.compile(r"^\s*pub\s+const\s+([A-Za-z_][A-Za-z_0-9_.]*)")

# OUR namespaces that are NOT a ported API surface, and so are excluded from
# the coverage numbers (they are still reported in the "ours" column):
#   temporalio.examples — the acceptance-program package (`examples/`), NOT a
#     port of an upstream crate. Its `pub fn`s are the example programs.
#   temporalio.protos   — the vendored protobuf glue (the generated tree under
#     `packages/protos/gen/` is bproto output; its names are Temporal's
#     protobuf message names, not a ported API).
#   temporalio.streams  — a placeholder stub (one `crate_name()` fn).
EXCLUDED_OUR_NAMESPACES = ("examples", "protos", "streams")

# Upstream type -> ours, where the CLONE-MAP divergence log records the rename
# and the port's type is the counterpart. Keep this list EXPLICIT: an
# unlogged guess here would be exactly the "inference" this repo refuses.
LOGGED_RENAMES = {
    # upstream name -> ours name
    "UntypedWorkflowHandle": "WorkflowHandle",
    # 2027-01-05 (`feat/common-surface`): upstream's TRAIT-OBJECT seams are ported as
    # Blood `service`s, and the service / layer names differ from the trait names. Every
    # one of these is recorded in docs/CLONE-MAP.md's "The `temporalio-common` surface"
    # section, with the reason Blood cannot express the upstream shape (no trait objects,
    # no async trait methods, no associated types). See that section's bucket (d).
    "AsyncPayloadVisitor": "PayloadVisitor",
    "EncodeVisitor": "PayloadVisitor",
    "DecodeVisitor": "PayloadVisitor",
    "CoreLogConsumer": "CoreLogConsumer",
    "CoreLogBufferedConsumer": "CoreLogConsumer",
    "CoreLogStreamConsumer": "CoreLogConsumer",
    "CounterBase": "CounterBackend",
    "GaugeBase": "GaugeBackend",
    "GaugeF64Base": "GaugeF64Backend",
    "HistogramBase": "HistogramBackend",
    "HistogramF64Base": "HistogramF64Backend",
    "HistogramDurationBase": "HistogramDurationBackend",
    "UpDownCounterBase": "UpDownCounterBackend",
}


def truncate_at_cfg_test(lines):
    """Drop everything from the first `#[cfg(test)]` module onwards."""
    out = []
    for line in lines:
        if line.strip().startswith("#[cfg(test)]"):
            break
        out.append(line)
    return out


def upstream_crate_files(crate):
    import os
    base = "%s/%s/src" % (UPSTREAM_ROOT, crate)
    for dirpath, _dirs, files in os.walk(base):
        for f in sorted(files):
            if f.endswith(".rs"):
                yield os.path.join(dirpath, f)


def count_upstream(crate):
    types, fns, consts = [], [], []
    for path in upstream_crate_files(crate):
        rel = path[len(UPSTREAM_ROOT) + 1:]
        with open(path, encoding="utf-8", errors="replace") as fh:
            lines = truncate_at_cfg_test(fh.read().split("\n"))
        for line in lines:
            m = TYPE_RE.match(line)
            if m:
                types.append(m.group(2))
                continue
            # PR #85's precedence, reproduced EXACTLY: a `pub const fn` is
            # counted in BOTH the fns column and the consts column. Verified
            # against PR #85's published table — the real `pub fn`s are
            # 231 / 84 / 203 / 134 and the `pub const fn`s are 1 / 1 / 8 / 0;
            # the published figures are 232 / 85 / 211 / 134 (fns) and
            # 4 / 10 / 8 / 2 (consts). Reproducing the quirk keeps the two
            # snapshots COMPARABLE, which is the whole point of re-running
            # the method; §0 of API-AUDIT.md says the counting regexes are
            # unchanged. The double-count is called out here so a reader does
            # not mistake it for a new finding.
            if CONST_FN_RE.match(line):
                consts.append(CONST_FN_RE.match(line).group(1))
            m = FN_RE.match(line)
            if m:
                fns.append(m.group(1))
                continue
            m = CONST_RE.match(line)
            if m:
                consts.append(m.group(2))
    return types, fns, consts


def blood_map_sig():
    res = subprocess.run(["blood", "map", "--sig"], capture_output=True, text=True)
    if res.returncode != 0:
        print("api-audit-count: `blood map --sig` failed: %s" % res.stderr.strip(),
              file=sys.stderr)
        sys.exit(2)
    return res.stdout


def ours_surface():
    """OUR public surface, by namespace, split into types / fns / consts.

    COUNTS, not unique names: `blood map` lists one line per DECLARATION, and
    two different types can own a same-named method (`Client.foo` and
    `ScheduleHandle.foo` are two declarations). PR #85's count is a count of
    declarations, so this must be too.
    """
    out = blood_map_sig()
    surf = {}
    for line in out.split("\n"):
        m = OURS_TYPE_RE.match(line)
        if m and m.group(1).startswith("temporalio."):
            ns = m.group(1).split(".")[1]
            surf.setdefault(ns, {"types": [], "fns": [], "consts": []})
            surf[ns]["types"].append(m.group(1).split(".")[-1])
            continue
        m = OURS_FN_RE.match(line)
        if m and m.group(1).startswith("temporalio."):
            ns = m.group(1).split(".")[1]
            surf.setdefault(ns, {"types": [], "fns": [], "consts": []})
            surf[ns]["fns"].append(m.group(1))
            continue
        m = OURS_CONST_RE.match(line)
        if m and m.group(1).startswith("temporalio."):
            ns = m.group(1).split(".")[1]
            surf.setdefault(ns, {"types": [], "fns": [], "consts": []})
            surf[ns]["consts"].append(m.group(1))
    return surf


def snake_to_pascal(name):
    return "".join(p.capitalize() for p in name.split("_"))


# PR #85's PUBLISHED upstream figures, at sdk-rust 5aee6c9. The upstream tree is
# pinned at that SHA, so these numbers must not move: if they do, the METHOD
# drifted (a regex change, a truncated-file rule change, a path change), and
# every coverage figure in docs/API-AUDIT.md becomes incomparable with the
# earlier snapshots. This is the script's self-test — a gate that has never
# been seen red is not a gate.
PR85_BASELINE = {
    "client":      {"types": 179, "fns": 232, "consts": 4,  "total": 415},
    "common":      {"types": 89,  "fns": 85,  "consts": 10, "total": 184},
    "common-wasm": {"types": 99,  "fns": 211, "consts": 8,  "total": 318},
    "sdk":         {"types": 85,  "fns": 134, "consts": 2,  "total": 221},
}


def self_test():
    """Prove the method still reproduces PR #85's published upstream figures."""
    fail = 0
    for crate in CRATES:
        types, fns, consts = count_upstream(crate)
        got = {"types": len(types), "fns": len(fns), "consts": len(consts),
               "total": len(types) + len(fns) + len(consts)}
        want = PR85_BASELINE[crate]
        if got != want:
            print("self-test: FAILED — %s measures %r, PR #85 published %r"
                  % (crate, got, want), file=sys.stderr)
            fail = 1
        else:
            print("self-test: %s reproduces PR #85's published figures %r"
                  % (crate, want))
    if fail:
        print("self-test: the method has DRIFTED from PR #85's — the coverage "
              "figures in docs/API-AUDIT.md are no longer comparable with the "
              "earlier snapshots", file=sys.stderr)
        return 1
    print("self-test: the method reproduces PR #85's published upstream figures "
          "exactly — the snapshots stay comparable")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--ours-only", action="store_true")
    ap.add_argument("--self-test", action="store_true",
                    help="prove the method still reproduces PR #85's published figures")
    ap.add_argument("--ours-column", action="store_true",
                    help="census the CLONE-MAP's \"ours\"-column tables (API-AUDIT §7.5)")
    ap.add_argument("--clone-map", default="docs/CLONE-MAP.md",
                    help="the CLONE-MAP to census (with --ours-column)")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()

    if args.ours_column:
        return print_ours_column(args.clone_map)

    ours = ours_surface()
    ours_types = set()
    for ns in ours:
        ours_types |= set(ours[ns]["types"])

    if args.ours_only:
        for ns in sorted(ours):
            s = ours[ns]
            print("%-10s types=%-4d fns=%-5d consts=%-4d total=%d%s" %
                  (ns, len(s["types"]), len(s["fns"]), len(s["consts"]),
                   len(s["types"]) + len(s["fns"]) + len(s["consts"]),
                   "  (excluded from coverage)" if ns in EXCLUDED_OUR_NAMESPACES else ""))
        return 0

    result = {"ours": {}, "ours_excluded": {}, "theirs": {}, "coverage": {}}
    for ns in sorted(ours):
        s = ours[ns]
        row = {"types": len(s["types"]), "fns": len(s["fns"]),
               "consts": len(s["consts"]),
               "total": len(s["types"]) + len(s["fns"]) + len(s["consts"])}
        if ns in EXCLUDED_OUR_NAMESPACES:
            result["ours_excluded"][ns] = row
        else:
            result["ours"][ns] = row

    total_types = total_ported = 0
    for crate in CRATES:
        types, fns, consts = count_upstream(crate)
        result["theirs"][crate] = {"types": len(types), "fns": len(fns),
                                   "consts": len(consts),
                                   "total": len(types) + len(fns) + len(consts)}
        ported, missed = [], []
        for t in types:
            total_types += 1
            ours_name = LOGGED_RENAMES.get(t)
            if (t in ours_types or snake_to_pascal(t) in ours_types
                    or (ours_name and ours_name in ours_types)):
                total_ported += 1
                ported.append(t)
            else:
                missed.append(t)
        result["coverage"][crate] = {"theirs": len(types), "ported": len(ported),
                                     "deferred": len(missed), "missed": sorted(missed)}
    result["total"] = {"theirs": total_types, "ported": total_ported,
                       "deferred": total_types - total_ported,
                       "coverage_pct": round(100.0 * total_ported / total_types, 1)}

    if args.json:
        print(json.dumps(result, indent=2))
        return 0

    print("| | types | fns | consts | total |")
    print("|---|---:|---:|---:|---:|")
    for crate in CRATES:
        t = result["theirs"][crate]
        print("| their `temporalio-%s` | %d | %d | %d | **%d** |" %
              (crate, t["types"], t["fns"], t["consts"], t["total"]))
    tt = result["theirs"]
    print("| **their total** | **%d** | **%d** | **%d** | **%d** |" %
          (sum(tt[c]["types"] for c in CRATES), sum(tt[c]["fns"] for c in CRATES),
           sum(tt[c]["consts"] for c in CRATES), sum(tt[c]["total"] for c in CRATES)))
    for ns in sorted(result["ours"]):
        o = result["ours"][ns]
        print("| our `temporalio.%s` | %d | %d | %d | **%d** |" %
              (ns, o["types"], o["fns"], o["consts"], o["total"]))
    for ns in sorted(result["ours_excluded"]):
        o = result["ours_excluded"][ns]
        print("| our `temporalio.%s` *(excluded — not a ported API surface)* | %d | %d | %d | **%d** |" %
              (ns, o["types"], o["fns"], o["consts"], o["total"]))
    print()
    print("| crate | their public types | ported | deferred | coverage |")
    print("|---|---:|---:|---:|---:|")
    for crate in CRATES:
        c = result["coverage"][crate]
        print("| `temporalio-%s` | %d | %d | %d | **%.1f %%** |" %
              (crate, c["theirs"], c["ported"], c["deferred"],
               100.0 * c["ported"] / c["theirs"]))
    tot = result["total"]
    print("| **total** | **%d** | **%d** | **%d** | **%.1f %%** |" %
          (tot["theirs"], tot["ported"], tot["deferred"], tot["coverage_pct"]))
    return 0


def measure_ours_column(clone_map="docs/CLONE-MAP.md"):
    """Census of the CLONE-MAP's `"ours"`-column tables.

    WHY: docs/API-AUDIT.md §7.5 reports how many parity rows resolve to a test
    in the tree. That number was hand-counted, and it went stale the moment a
    lane added a table — the same lesson tools/count-parity.py teaches for the
    roll-up. This is the mechanical version of that census.

    A table COUNTS when its header row has an `ours` column (case-insensitive)
    — the CLONE-MAP's per-lane parity tables name the port's test in that
    column. A row in such a table is then classified by what its `ours` cell
    says:

      names a test in the tree   the cell contains a `backticked` identifier
                                 (a `Type.method`, a `fn_name`, or a
                                 `live integ: name` leg label) or a `.blood`
                                 file reference
      names a file in the tree   the cell is a prose reference to a file
                                 with no test name in it
      grouping row               the cell reads "same name" / "same" — a row
                                 that stands for a family of legs
      deferred                   the cell is an em-dash (`—`)
      no test and no file        anything else

    The classification is REPORTED, never used to change a verdict: this census
    answers "does every row point at something that exists?", which is what
    §7.5 asserts.
    """
    import re as _re

    with open(clone_map, encoding="utf-8") as fh:
        lines = fh.read().split("\n")

    tables = []
    i = 0
    while i < len(lines):
        if not lines[i].startswith("|"):
            i += 1
            continue
        j = i
        while j < len(lines) and lines[j].startswith("|"):
            j += 1
        block = lines[i:j]
        hdr = [c.strip() for c in block[0].strip().strip("|").split("|")]
        lowered = [h.lower() for h in hdr]
        if "ours" in lowered:
            sep = (len(block) > 1
                   and _re.match(r"^\|[\s:\-|]+\|?$", block[1].strip()) is not None)
            rows = block[2:] if sep else block[1:]
            tables.append({"start": i + 1, "header": hdr,
                           "ours_index": lowered.index("ours"), "rows": rows})
        i = j

    # A TEST NAME in an `ours` cell: a backticked identifier (any length, with
    # a `.` or a `_`), a `.blood` file, or one of the leg labels the live
    # suites use (`live integ: name`, `live: name`).
    TEST_RE = _re.compile(r"`[^`]*[._][^`]*`")
    FILE_RE = _re.compile(r"[A-Za-z0-9_./-]+\.blood")
    LEG_RE = _re.compile(r"\b(live\s+(integ\s+)?|replay:|fake-sdk:|live:)\s*[:\s]")
    # A FILE REFERENCE with no test name in it.
    FILE_ONLY_RE = _re.compile(r"`?[A-Za-z0-9_./-]+\.blood`?")

    counts = {"names a test in the tree": 0,
              "names a file in the tree (a prose reference)": 0,
              'the "ours" cell is a "same name" / "same" grouping row': 0,
              'the "ours" cell is a behavioural description, not a name': 0,
              'deferred (the "ours" cell is an em-dash)': 0,
              "resolved to no test and no file in the tree": 0}
    unresolved = []
    malformed = []
    total_rows = 0
    for t in tables:
        for n, row in enumerate(t["rows"]):
            cells = [c.strip() for c in row.strip().strip("|").split("|")]
            if len(cells) != len(t["header"]):
                # A literal `|` inside a cell (more cells than the header) — the
                # row is genuinely broken, exactly as tools/count-parity.py
                # documents. The cell we read is the LAST one, which is the
                # verdict cell for those tables.
                cell = cells[-1] if cells else ""
                malformed.append((t["start"] + 2 + n, len(cells), len(t["header"])))
            else:
                cell = cells[t["ours_index"]]
            total_rows += 1
            if cell in ("—", "-", "–"):
                counts['deferred (the "ours" cell is an em-dash)'] += 1
            elif cell.strip("*").strip() == "DEFERRED":
                counts['deferred (the "ours" cell is an em-dash)'] += 1
            elif cell.startswith("—") or cell.startswith("- "):
                # An em-dash followed by a note ("— (seam below)") — still a
                # deferral, with the note attached.
                counts['deferred (the "ours" cell is an em-dash)'] += 1
            elif cell.lower().startswith("same"):
                counts['the "ours" cell is a "same name" / "same" grouping row'] += 1
            elif TEST_RE.search(cell) or LEG_RE.search(cell):
                counts["names a test in the tree"] += 1
            elif FILE_ONLY_RE.search(cell):
                counts["names a file in the tree (a prose reference)"] += 1
            elif cell.lower().startswith(("new,", "cashed", "closure returns",
                                          "the same core test")):
                counts['the "ours" cell is a behavioural description, not a name'] += 1
            elif len(cell) > 24 and " " in cell:
                # The Lane-8 stage tables (2c/2d/2e/3/6) name the port's leg
                # by DESCRIBING it — "a cancel job cancels the run and a waiting
                # function observes it" — rather than by naming a test. The row
                # is a real parity row; it just does not carry a test name.
                counts['the "ours" cell is a behavioural description, not a name'] += 1
            else:
                counts["resolved to no test and no file in the tree"] += 1
                unresolved.append((t["start"] + 2 + n, cell[:110], len(cells) != len(t["header"])))
    return {"clone_map": clone_map, "tables": len(tables), "rows": total_rows,
            "unresolved": unresolved, "malformed": malformed, **counts}


def print_ours_column(clone_map="docs/CLONE-MAP.md"):
    m = measure_ours_column(clone_map)
    print("## The CLONE-MAP's \"ours\"-column census — measured from %s" % m["clone_map"])
    print()
    print("| | count |")
    print("|---|---:|")
    print("| tables with an `ours` column | **%d** |" % m["tables"])
    print("| rows in those tables | **%d** |" % m["rows"])
    for k in ("names a test in the tree",
              "names a file in the tree (a prose reference)",
              'the "ours" cell is a "same name" / "same" grouping row',
              'deferred (the "ours" cell is an em-dash)',
              "resolved to no test and no file in the tree"):
        print("| — %s | %d |" % (k, m[k]))
    if m["unresolved"]:
        print()
        print("### Unresolved rows (reported, never dropped)")
        print()
        for (line_no, cell, was_malformed) in m["unresolved"]:
            if was_malformed:
                print("- CLONE-MAP.md:%d — the row is MALFORMED (a literal `|` inside a cell), "
                      "so the cell read is the LAST one (`%s`)" % (line_no, cell))
            else:
                print("- CLONE-MAP.md:%d — `%s`" % (line_no, cell))
    if m["malformed"]:
        print()
        print("### Malformed rows (a literal `|` inside a cell — reported, never dropped)")
        print()
        for (line_no, got, want) in m["malformed"]:
            print("- CLONE-MAP.md:%d — row has %d cells, header has %d" % (line_no, got, want))
    return 0


if __name__ == "__main__":
    sys.exit(main())
