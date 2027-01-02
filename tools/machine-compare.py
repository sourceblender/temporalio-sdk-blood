#!/usr/bin/env python3
"""tools/machine-compare.py — our transition tables vs upstream's `fsm!` legs.

WHY: docs/MACHINE-INV.md claims the 15 ported tables match upstream "leg for
leg, in both directions". That claim needs to be MECHANICAL, not asserted —
the same lesson tools/count-parity.py and tools/api-audit-count.py teach. It
was last verified on 2027-01-01 (PR #82), and the INTEG-TAIL (#103),
cancel-lang-surface (#102) and live-ratelimit (#101) lanes have landed since,
so the tables moved.

  * THEIRS: the `fsm! { … }` blocks in upstream's
    `crates/sdk-core/src/worker/workflow/machines/*_state_machine.rs`. The
    event name is normalised the way MACHINE-INV.md §2 describes it: upstream
    writes `Schedule, on_schedule` or
    `ActivityTaskCompleted(ActivityTaskCompletedEventAttributes), shared
    on_activity_task_completed`; the port writes the bare event name. So the
    event is the text before the first `(` or `,`.
  * OURS: the `pub const *_TRANSITIONS` literals in
    `packages/core/machines.blood`, parsed as
    `covered_transition("<from>", "<to>", "<event>")` — note the ARGUMENT
    ORDER: from, to, event.

  The upstream legs are parsed with a PAREN-BALANCED scanner, not a regex:
  upstream's legs nest parentheses inside the event's payload type
  (`ActivityTaskScheduled(ActTaskScheduledData)`), and a `[^)]*` pattern
  silently drops those legs. That mistake under-counts upstream and makes a
  correct port look like it has extra rows.

VERDICTS
  exact    the two sets are equal in both directions
  extra    we have rows upstream does not
  missing  upstream has legs we do not

THE GATE
  `--check` is the GATE, and it has TEETH. It fails when a table's verdict is
  not `exact` and the divergence is NOT documented in MACHINE-INV.md's §3 — so
  the 4 port-only `ACTIVITY` rows pass *because they are logged*, and an
  undocumented new row fails. It also fails when a documented divergence no
  longer applies (the document is stale).

  A report-only check stops nothing: this repo learned that when `blood
  build` was broken on `main` for 76 landings because no CI job built a
  binary. Every gate in this repo is required to have an observed-red proof.

  THE OBSERVED-RED PROOF (2027-01-01, branch `feat/submission-doc`):
    commit 48ad757 "scratch: an UNDOCUMENTED extra row in the PATCH table"
      -> `machine-compare.py --check` EXITED 1, naming the offending row
         (`PATCH: extra (6 ours vs 5 upstream)`).
    the revert of that commit
      -> `machine-compare.py --check` EXITED 0.
  Both are on the branch, so the proof is auditable rather than asserted.
  `--self-test` reproduces the same thing in a scratch copy, on every run.

USAGE
  tools/machine-compare.py                     # the per-table table (the report)
  tools/machine-compare.py --json              # machine-readable
  tools/machine-compare.py --table ACTIVITY    # one table's extra/missing rows
  tools/machine-compare.py --check             # THE GATE — fail on an undocumented gap
  tools/machine-compare.py --upstream-dir DIR  # point at a different checkout
"""

import argparse
import glob
import json
import os
import re
import sys

UPSTREAM_MACHINES = "crates/sdk-core/src/worker/workflow/machines"
OUR_MACHINES = "packages/core/machines.blood"

# Our table name -> upstream machine file stem.
TABLE_TO_UPSTREAM = {
    "ACTIVITY": "activity",
    "CANCEL_EXTERNAL": "cancel_external",
    "CANCEL_WORKFLOW": "cancel_workflow",
    "CHILD_WORKFLOW": "child_workflow",
    "COMPLETE_WF": "complete_workflow",
    "CONTINUE_AS_NEW": "continue_as_new_workflow",
    "FAIL_WF": "fail_workflow",
    "LA": "local_activity",
    "MODIFY_WORKFLOW_PROPERTIES": "modify_workflow_properties",
    "PATCH": "patch",
    "SIGNAL_EXTERNAL": "signal_external",
    "TIMER": "timer",
    "UPDATE": "update",
    "UPSERT_SEARCH_ATTRS": "upsert_search_attributes",
    "WF_TASK": "workflow_task",
}

# The two upstream files that are NOT ported. `cancel_nexus_op` is commented
# out of upstream's own build (`machines/mod.rs:7`), so it is not a machine
# upstream ships; `nexus_operation` is the phased-Nexus decision.
NOT_PORTED = ("nexus_operation", "cancel_nexus_op")


def normalise_event(event):
    """The bare event name: the text before the first `(` or `,`."""
    return event.split("(")[0].split(",")[0].strip()


def fsm_block(src):
    """The body of the `fsm! { … }` block, brace-balanced."""
    m = re.search(r"fsm!\s*\{", src)
    if not m:
        return None
    i = src.index("{", m.start())
    depth = 0
    j = i
    while j < len(src):
        if src[j] == "{":
            depth += 1
        elif src[j] == "}":
            depth -= 1
            if depth == 0:
                break
        j += 1
    return re.sub(r"//[^\n]*", "", src[i + 1:j])


def upstream_legs(src):
    """The `State --(event) --> State;` legs of an `fsm!` block.

    PAREN-BALANCED: the event may carry a payload type with nested
    parentheses (`ActivityTaskScheduled(ActTaskScheduledData)`) and may span
    several lines. A `[^)]*` regex drops those legs.
    """
    body = fsm_block(src)
    if body is None:
        return []
    legs = []
    i = 0
    n = len(body)
    while i < n:
        m = re.compile(r"(\w+)\s*--\s*\(").search(body, i)
        if not m:
            break
        from_state = m.group(1)
        # scan to the matching close paren of the event
        depth = 0
        j = m.end() - 1
        while j < n:
            if body[j] == "(":
                depth += 1
            elif body[j] == ")":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        event = body[m.end():j]
        m2 = re.compile(r"\s*(?:shared\s+)?-->\s*(\w+)\s*;").search(body, j + 1)
        if not m2:
            break
        to_state = m2.group(1)
        legs.append((from_state, normalise_event(event), to_state))
        i = m2.end()
    return legs


def read_upstream(machines_dir):
    """{machine stem: set of (from, event, to)} for every upstream machine.

    `machines_dir` is the `machines/` directory itself (upstream's
    `crates/sdk-core/src/worker/workflow/machines`), not the checkout root.
    """
    out = {}
    for path in sorted(glob.glob(os.path.join(machines_dir, "*_state_machine.rs"))):
        stem = os.path.basename(path)[: -len("_state_machine.rs")]
        out[stem] = set(upstream_legs(open(path, encoding="utf-8").read()))
    return out


def default_upstream_dir():
    """The upstream `machines/` directory, from `SDK_RUST_ROOT` or the default."""
    root = os.environ.get("SDK_RUST_ROOT",
                          os.path.expanduser("~/Projects/sdk-rust"))
    return os.path.join(root, UPSTREAM_MACHINES)


def read_ours(path=OUR_MACHINES):
    """{table name: list of (from, event, to)} for every table in the tree."""
    lines = open(path, encoding="utf-8").read().split("\n")
    tables = {}
    cur = None
    i = 0
    while i < len(lines):
        m = re.match(r"pub const ([A-Z_]+)_TRANSITIONS", lines[i])
        if m:
            cur = m.group(1)
            tables[cur] = []
            i += 1
            continue
        if cur:
            if lines[i].strip().startswith("covered_transition("):
                buf, j = lines[i], i
                while buf.count("(") > buf.count(")") and j + 1 < len(lines):
                    j += 1
                    buf += "\n" + lines[j]
                r = re.search(r'covered_transition\(\s*"(.*?)",\s*"(.*?)",\s*"(.*?)"',
                              buf, re.S)
                if r:
                    # the ARGUMENT ORDER is (from, to, event)
                    tables[cur].append((r.group(1), r.group(3), r.group(2)))
                i = j + 1
                continue
            if "];" in lines[i]:
                cur = None
        i += 1
    return tables


def compare(upstream_dir=None, our_path=OUR_MACHINES):
    up = read_upstream(upstream_dir if upstream_dir else default_upstream_dir())
    ours = read_ours(our_path)
    rows = []
    for table in sorted(ours):
        stem = TABLE_TO_UPSTREAM.get(table)
        theirs = up.get(stem, set()) if stem else set()
        mine = set(ours[table])
        if mine == theirs:
            verdict = "exact"
        elif mine > theirs:
            verdict = "extra"
        elif theirs > mine:
            verdict = "missing"
        else:
            verdict = "different"
        rows.append({"table": table, "upstream": stem, "ours": len(mine),
                     "theirs": len(theirs), "verdict": verdict,
                     "extra": sorted(mine - theirs), "missing": sorted(theirs - mine)})
    live_upstream = sum(len(up[s]) for s in up if s not in NOT_PORTED)
    return {"tables": rows,
            "ours_tables": len(ours),
            "ours_rows": sum(len(v) for v in ours.values()),
            "upstream_live_machines": len([s for s in up if s not in NOT_PORTED]),
            "upstream_live_legs": live_upstream,
            "not_ported": {s: len(up[s]) for s in NOT_PORTED if s in up}}


def documented_divergences(machine_inv="docs/MACHINE-INV.md"):
    """The tables MACHINE-INV.md documents as a port-only / gap table.

    WHY: a table whose verdict is not `exact` is only acceptable if the
    divergence is DOCUMENTED. Without that, the comparison is a report and a
    report stops nothing — the lesson this repo learned the hard way when
    `blood build` was broken on `main` for 76 landings because no CI job
    built a binary.

    A table counts as documented when MACHINE-INV.md has a `###` subsection
    under §3 ("The gap rows") whose HEADING names the table (or its upstream
    machine). That is the document's own "this table is not leg for leg, and
    here is why" list — so the check and the document agree by construction,
    and adding a table to §3 is the way to make a new divergence legal.

    A table that is NOT documented is a gate failure: the comparison found
    something the document does not admit to.
    """
    import re as _re

    with open(machine_inv, encoding="utf-8") as fh:
        lines = fh.read().split("\n")

    # §3's subsections only — §1/§2/§4/§5/§6 are the inventory, the
    # reproduction and the caveats, not the divergence list.
    in_section3 = False
    documented = {}
    for line in lines:
        if line.startswith("## "):
            in_section3 = line.startswith("## 3.")
            continue
        if not in_section3 or not line.startswith("### "):
            continue
        heading = line.lstrip("#").strip()
        # the table may be named by its own name or by its upstream machine
        for table, stem in TABLE_TO_UPSTREAM.items():
            if table in heading or (stem and stem.replace("_", " ") in heading.lower()):
                documented[table] = heading
    return documented


def check(machine_inv="docs/MACHINE-INV.md", upstream_dir=None):
    """Fail when a table's verdict is not `exact` and the divergence is undocumented."""
    return check_paths(OUR_MACHINES, machine_inv,
                       upstream_dir or default_upstream_dir())


def self_test(args):
    """Prove the `--check` gate has teeth.

    A check that never fails proves nothing — the standard `tools/status.sh`
    and `tools/count-parity.py` hold themselves to. This breaks ONE thing at a
    time in a SCRATCH COPY of the tree and asserts the check REJECTS each,
    then asserts the untouched tree PASSES.

    The three cases:
      (a) an UNDOCUMENTED extra row in a table   -> must be REJECTED
      (b) the same row, DOCUMENTED in the scratch -> must be ACCEPTED
      (c) a documented divergence that no longer applies -> must be REJECTED
          (the document is stale)
    """
    import shutil
    import tempfile

    machines = args.upstream_dir or default_upstream_dir()
    tmp = tempfile.mkdtemp(prefix="machine-compare-selftest.")
    try:
        scratch_tree = os.path.join(tmp, "machines.blood")
        scratch_doc = os.path.join(tmp, "MACHINE-INV.md")
        shutil.copyfile(OUR_MACHINES, scratch_tree)
        shutil.copyfile(args.machine_inv, scratch_doc)
        orig_tree = open(OUR_MACHINES, encoding="utf-8").read()
        orig_doc = open(args.machine_inv, encoding="utf-8").read()

        def rejects(tree_text, doc_text, label):
            with open(scratch_tree, "w", encoding="utf-8") as fh:
                fh.write(tree_text)
            with open(scratch_doc, "w", encoding="utf-8") as fh:
                fh.write(doc_text)
            rc = check_paths(scratch_tree, scratch_doc, machines)
            if rc == 0:
                print("self-test: FAILED — %s PASSED the check, but it must fail"
                      % label, file=sys.stderr)
                return 1
            print("self-test: %s is rejected" % label)
            return 0

        def accepts(tree_text, doc_text, label):
            with open(scratch_tree, "w", encoding="utf-8") as fh:
                fh.write(tree_text)
            with open(scratch_doc, "w", encoding="utf-8") as fh:
                fh.write(doc_text)
            rc = check_paths(scratch_tree, scratch_doc, machines)
            if rc != 0:
                print("self-test: FAILED — %s did not pass the check" % label,
                      file=sys.stderr)
                return 1
            print("self-test: %s is accepted" % label)
            return 0

        # The scratch row: one extra transition in the PATCH table that upstream
        # does not have. It is anchored on a line that exists in every tree.
        anchor = '    covered_transition("Notified", "MarkerCommandRecorded", "MarkerRecorded"),\n'
        if anchor not in orig_tree:
            print("self-test: FAILED — the PATCH anchor line is gone from %s"
                  % OUR_MACHINES, file=sys.stderr)
            return 1
        extra_row = '    covered_transition("Notified", "MarkerCommandRecorded", "UndocumentedScratchRow"),\n'
        broken_tree = orig_tree.replace(anchor, anchor + extra_row, 1)

        # The scratch doc entry: a §3 subsection naming the PATCH table.
        doc_anchor = "### 3b. `nexus_operation` — phased-nexus, deferred"
        if doc_anchor not in orig_doc:
            print("self-test: FAILED — the §3 anchor heading is gone from %s"
                  % args.machine_inv, file=sys.stderr)
            return 1
        doc_entry = ("### 3zz. `PATCH` — SCRATCH (a self-test entry)\n\n"
                     + doc_anchor)
        doc_with_entry = orig_doc.replace(doc_anchor, doc_entry, 1)

        fail = 0
        fail |= rejects(broken_tree, orig_doc,
                        "an UNDOCUMENTED extra row in the PATCH table")
        fail |= accepts(broken_tree, doc_with_entry,
                        "the same extra row once DOCUMENTED")
        # (c) a documented divergence that no longer applies: TIMER matches
        # upstream exactly, but the scratch doc calls it a divergence.
        stale_entry = ("### 3zz. `TIMER` — SCRATCH (a stale entry)\n\n"
                       + doc_anchor)
        fail |= rejects(orig_tree, orig_doc.replace(doc_anchor, stale_entry, 1),
                        "a DOCUMENTED divergence that no longer applies")
        fail |= accepts(orig_tree, orig_doc,
                        "the untouched tree")

        if fail:
            print("self-test: FAILED — the check does not have teeth", file=sys.stderr)
            return 1
        print("self-test: the check rejects every wrong table and accepts the right one")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def check_paths(our_path, machine_inv, upstream_dir):
    """`check`, against explicit paths (the self-test needs scratch copies)."""
    m = compare(upstream_dir, our_path)
    documented = documented_divergences(machine_inv)

    failures = []
    for r in m["tables"]:
        if r["verdict"] == "exact" or r["table"] in documented:
            continue
        failures.append(r)

    stale = []
    for table, heading in sorted(documented.items()):
        row = next((r for r in m["tables"] if r["table"] == table), None)
        if row is None:
            stale.append((table, heading, "the table is gone from the tree"))
        elif row["verdict"] == "exact":
            stale.append((table, heading,
                          "the table now matches upstream exactly — the divergence "
                          "entry is stale"))

    if failures:
        print("machine-compare: a table does not match upstream and the "
              "divergence is NOT documented", file=sys.stderr)
        for r in failures:
            print("  %s: %s (%d ours vs %d upstream)"
                  % (r["table"], r["verdict"], r["ours"], r["theirs"]),
                  file=sys.stderr)
            for t in r["extra"]:
                print("    ours only:  {} --({})--> {}".format(*t), file=sys.stderr)
            for t in r["missing"]:
                print("    missing:    {} --({})--> {}".format(*t), file=sys.stderr)
        print("  Document it in %s's §3 (a `###` subsection naming the table), "
              "or fix the table." % machine_inv, file=sys.stderr)
        print("::error title=An undocumented machine-table divergence::"
              "tools/machine-compare.py --check found a transition table that "
              "does not match upstream's fsm legs and that "
              "docs/MACHINE-INV.md does not document. Document the divergence "
              "in MACHINE-INV.md's section 3, or fix the table.",
              file=sys.stderr)
    if stale:
        print("machine-compare: a documented divergence no longer applies",
              file=sys.stderr)
        for (table, heading, why) in stale:
            print("  %s — %s (%s)" % (table, heading, why), file=sys.stderr)
        print("::error title=Stale machine-inventory divergence::"
              "docs/MACHINE-INV.md documents a machine-table divergence that no "
              "longer exists. Remove or update the entry.", file=sys.stderr)

    if failures or stale:
        return 1

    n_documented = len([r for r in m["tables"]
                        if r["verdict"] != "exact" and r["table"] in documented])
    print("machine-compare: every table matches upstream exactly, except the %d "
          "documented in %s's §3 (%s)" %
          (n_documented, machine_inv,
           ", ".join(sorted(documented)) if documented else "none"))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--table", help="show one table's extra/missing rows")
    ap.add_argument("--check", action="store_true",
                    help="fail when a table's verdict is not 'exact' and the "
                         "divergence is not documented in MACHINE-INV.md's §3")
    ap.add_argument("--self-test", action="store_true",
                    help="prove the --check gate has teeth")
    ap.add_argument("--machine-inv", default="docs/MACHINE-INV.md",
                    help="the MACHINE-INV.md that documents the divergences "
                         "(with --check)")
    ap.add_argument("--upstream-dir",
                    help="upstream's machines/ dir (default: $SDK_RUST_ROOT or "
                         "~/Projects/sdk-rust)")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test(args)

    if args.check:
        return check(args.machine_inv, args.upstream_dir)

    m = compare(args.upstream_dir)

    if args.table:
        for r in m["tables"]:
            if r["table"] == args.table:
                print("| | %s |" % r["table"])
                print("|---|---|")
                print("| ours | %d |" % r["ours"])
                print("| theirs | %d |" % r["theirs"])
                print("| verdict | **%s** |" % r["verdict"])
                if r["extra"]:
                    print()
                    print("### Rows we have that upstream does not")
                    print()
                    for t in r["extra"]:
                        # the `--(` needs escaping: `%` starts a format spec
                        print("- `{} --({})--> {}`".format(*t))
                if r["missing"]:
                    print()
                    print("### Upstream legs we do not have")
                    print()
                    for t in r["missing"]:
                        print("- `{} --({})--> {}`".format(*t))
                return 0
        print("no such table: %s" % args.table, file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(m, indent=2))
        return 0

    print("| our table | our rows | upstream legs | verdict |")
    print("|---|---:|---:|---|")
    for r in m["tables"]:
        print("| `%s` | %d | %d | **%s** |" %
              (r["table"], r["ours"], r["theirs"], r["verdict"]))
    print()
    print("| | count |")
    print("|---|---:|")
    print("| our tables | **%d** |" % m["ours_tables"])
    print("| our rows | **%d** |" % m["ours_rows"])
    print("| upstream live machines | **%d** |" % m["upstream_live_machines"])
    print("| upstream live legs | **%d** |" % m["upstream_live_legs"])
    for stem, n in sorted(m["not_ported"].items()):
        print("| not ported: `%s` | %d legs |" % (stem, n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
