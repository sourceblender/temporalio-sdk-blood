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

USAGE
  tools/machine-compare.py                     # the per-table table
  tools/machine-compare.py --json              # machine-readable
  tools/machine-compare.py --table ACTIVITY    # one table's extra/missing rows
  tools/machine-compare.py --upstream-root DIR # point at a different checkout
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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--table", help="show one table's extra/missing rows")
    ap.add_argument("--upstream-dir",
                    help="upstream's machines/ dir (default: $SDK_RUST_ROOT or "
                         "~/Projects/sdk-rust)")
    args = ap.parse_args(argv)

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
