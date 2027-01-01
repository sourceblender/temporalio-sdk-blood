# Machine inventory — upstream state machines ↔ ours

**Counted 2027-01-01 on `main` @ `8d05f05` (PR #81 — the rebased `feat/ledger-audit`
base), Blood 0.0.28.**

Upstream reference: `~/Projects/sdk-rust/crates/sdk-core/src/worker/workflow/machines/`
(read-only; **never edited**). Ours: `packages/core/machines.blood` — the single file that
holds every `pub const *_TRANSITIONS` coverage table.

This document is a **mechanical** inventory. Every row count below was produced by parsing
the upstream `fsm! { … }` blocks and by parsing our `pub const *_TRANSITIONS` literals; the
reproduction commands are in §4. It exists because the ledger in `docs/CLONE-MAP.md` had a
stale overstatement about the Nexus machines (see `docs/LEDGER-AUDIT.md`), and a reviewer
needs a count they can re-derive rather than a number they have to trust.

---

## 1. Upstream's machine set

`machines/mod.rs` declares the modules. **17 files** match `*_state_machine.rs`; **16 are
LIVE** and one is commented out of the build:

```rust
// crates/sdk-core/src/worker/workflow/machines/mod.rs:5-7
// This machine is kept commented out until cancelling externally started nexus operations is
// supported
// mod cancel_nexus_op_state_machine;
```

That file (`cancel_nexus_op_state_machine.rs`, 119 LOC, 2 legs) is **not compiled** by
upstream — it is not "a machine upstream has and we don't"; it is a machine upstream has
*written and parked*. `docs/NEXUS-SCOPE.md` §3d reaches the same conclusion.

So the live upstream surface is **16 machines / 212 transitions**; the full written set is
**17 files / 214 transitions** (which is the number `docs/core-evaluation.md:158` quotes).

## 2. The mapping — 17 upstream files → our tables

Our side: **14 tables / 167 rows** today. The 15th table
(`MODIFY_WORKFLOW_PROPERTIES_TRANSITIONS`) is **in flight** — see §3.

| # | upstream file (`machines/`) | upstream machine | upstream legs | our table (`pub const …_TRANSITIONS` in `packages/core/machines.blood`) | our rows | status |
|---:|---|---|---:|---|---:|---|
| 1 | `activity_state_machine.rs` | `ActivityMachine` | 29 | `ACTIVITY_TRANSITIONS` (`:620`) | 29 | **ported — exact** |
| 2 | `cancel_external_state_machine.rs` | `CancelExternalMachine` | 5 | `CANCEL_EXTERNAL_TRANSITIONS` (`:671`) | 5 | **ported — exact** |
| 3 | `cancel_nexus_op_state_machine.rs` | `CancelNexusOpMachine` | 2 | — | — | **N/A — commented out upstream** (`mod.rs:7`); the cancel path lives inside `NexusOperationMachine` (its `Cancel` event / `Started::on_issue_cancel`) |
| 4 | `cancel_workflow_state_machine.rs` | `CancelWorkflowMachine` | 3 | `CANCEL_WORKFLOW_TRANSITIONS` (`:583`) | 3 | **ported — exact** |
| 5 | `child_workflow_state_machine.rs` | `ChildWorkflowMachine` | 52 | `CHILD_WORKFLOW_TRANSITIONS` (`:685`) | 52 | **ported — exact** |
| 6 | `complete_workflow_state_machine.rs` | `CompleteWorkflowMachine` | 3 | `COMPLETE_WF_TRANSITIONS` (`:567`) | 3 | **ported — exact** |
| 7 | `continue_as_new_workflow_state_machine.rs` | `ContinueAsNewWorkflowMachine` | 3 | `CONTINUE_AS_NEW_TRANSITIONS` (`:593`) | 3 | **ported — exact** |
| 8 | `fail_workflow_state_machine.rs` | `FailWorkflowMachine` | 3 | `FAIL_WF_TRANSITIONS` (`:574`) | 3 | **ported — exact** |
| 9 | `local_activity_state_machine.rs` | `LocalActivityMachine` | 19 | `LA_TRANSITIONS` (`:767`) | 19 | **ported — exact** |
| 10 | `modify_workflow_properties_state_machine.rs` | `ModifyWorkflowPropertiesMachine` | 2 | `MODIFY_WORKFLOW_PROPERTIES_TRANSITIONS` | — | **MISSING from `main` — in flight, PR pending** (§3) |
| 11 | `nexus_operation_state_machine.rs` | `NexusOperationMachine` | 43 | — | — | **MISSING — phased-nexus** (deferred by decision; sized in `docs/NEXUS-SCOPE.md`) |
| 12 | `patch_state_machine.rs` | `PatchMachine` | 5 | `PATCH_TRANSITIONS` (`:745`) | 5 | **ported — exact** |
| 13 | `signal_external_state_machine.rs` | `SignalExternalMachine` | 10 | `SIGNAL_EXTERNAL_TRANSITIONS` (`:655`) | 10 | **ported — exact** |
| 14 | `timer_state_machine.rs` | `TimerMachine` | 11 | `TIMER_TRANSITIONS` (`:602`) | 11 | **ported — exact** |
| 15 | `update_state_machine.rs` | `UpdateMachine` | 15 | `UPDATE_TRANSITIONS` (`:819`) | 15 | **ported — exact** |
| 16 | `upsert_search_attributes_state_machine.rs` | `UpsertSearchAttributesMachine` | 2 | `UPSERT_SEARCH_ATTRS_TRANSITIONS` (`:755`) | 2 | **ported — exact** |
| 17 | `workflow_task_state_machine.rs` | `WorkflowTaskMachine` | 7 | `WF_TASK_TRANSITIONS` (`:556`) | 7 | **ported — exact** |

### Totals

| | upstream | ours |
|---|---:|---:|
| files in the machines dir (`*_state_machine.rs`) | 17 | 14 tables in `packages/core/machines.blood` |
| LIVE (compiled into upstream's build) | 16 | 14 |
| transitions / coverage rows | 214 written · 212 live | **167** |
| missing | — | 2 live machines: `nexus_operation` (43 legs, deferred) + `modify_workflow_properties` (2 legs, in flight) |

### "exact" means exact

`ported — exact` is not a vibe: for each of the 14 tables the parser compares the
`(from_state, event, to_state)` triple of every upstream `fsm!` leg against every
`covered_transition("…", "…", "…")` row in our table, after normalising the upstream event
name (upstream writes `ActivityTaskCompleted(ActivityTaskCompletedEventAttributes), shared
on_activity_task_completed`; ours writes the bare event name `ActivityTaskCompleted`). The
14 tables match **leg for leg, in both directions** — no upstream leg is missing, no row of
ours is extra.

Upstream event names carry a payload type and an optional handler; ours carry the bare
event name. That normalisation is the only concession in the comparison.

## 3. The two missing rows

### 3a. `modify_workflow_properties` — in flight, PR pending

- Upstream: `modify_workflow_properties_state_machine.rs` (102 LOC) — 2 legs
  (`Created --(CommandScheduled)--> CommandIssued`, `CommandIssued --(CommandRecorded)--> Done`).
- Ours: **not on `main`**. `rg -n 'MODIFY_WORKFLOW_PROPERTIES|modify_workflow_properties' --glob '*.blood'`
  returns nothing in `packages/`.
- The branch `feat/modify-workflow-properties` exists (`git branch -a`), but
  `git log --oneline origin/main..feat/modify-workflow-properties` is **empty** and the
  sibling worktree `…/temporal-grok-mwp` still shows **14 tables** and no
  `MODIFY_WORKFLOW_PROPERTIES_TRANSITIONS`. So the table is genuinely **in flight**, not
  landed. **Do not count it as 15 until it merges** — this row is deliberately left
  uncomputed rather than guessed.
- **Owner:** the sibling core lane on `feat/modify-workflow-properties`.

### 3b. `nexus_operation` — phased-nexus, deferred

- Upstream: `nexus_operation_state_machine.rs` (877 LOC) — 43 legs.
- Ours: **no Nexus machine at all.** `ls packages/core/ | rg -i nexus` is empty; there is
  no `NEXUS_*_TRANSITIONS` table and no `packages/core/nexus*` file.
- This is a **decision**, not an oversight: `docs/NEXUS-SCOPE.md` sizes the port and
  `docs/CLONE-MAP.md:5415` records the deferral.
- **Owner:** the Nexus core slice (Lane 6) — not this lane, not the ledger audit.
- `cancel_nexus_op` (row 3) is **not** a second missing machine: upstream does not compile
  it either. The Nexus cancel path is a `Cancel` event inside `NexusOperationMachine`.

## 4. Reproduction

### 4a. Our table count and row count

```sh
# the tables
rg -c 'pub const [A-Z_]+_TRANSITIONS' packages/core/machines.blood
#   -> 14

# the rows  (NOTE: read the caveat below before quoting a number)
rg -c 'covered_transition\(' packages/core/machines.blood
#   -> 168
```

**The `168` is wrong; the true row count is 167.** `rg -c` counts *lines that match*, and
`packages/core/machines.blood:551` is the **helper definition** itself:

```
551:pub fn covered_transition(move from: str, move to: str, move event: str) -> CoveredTransition {
```

so 168 = 167 rows + 1 definition. The 6 multi-line calls (the LA table's
`covered_transition(` split across four lines) are each counted once by `rg -c`, so they do
not inflate the number — but the definition line does.

To get the true count, exclude the definition (any of these):

```sh
# (a) count only the table literals — the definition is not inside a table
python3 - <<'EOF'
import re
lines = open("packages/core/machines.blood").read().split("\n")
tables, cur, i = {}, None, 0
while i < len(lines):
    m = re.match(r"pub const ([A-Z_]+)_TRANSITIONS", lines[i])
    if m: cur = m.group(1); tables[cur] = []; i += 1; continue
    if cur:
        if lines[i].strip().startswith("covered_transition("):
            buf, j = lines[i], i
            while buf.count("(") > buf.count(")") and j + 1 < len(lines):
                j += 1; buf += "\n" + lines[j]
            mm = re.search(r'covered_transition\(\s*"(.*?)",\s*"(.*?)",\s*"(.*?)"', buf, re.S)
            if mm: tables[cur].append((mm.group(1), mm.group(3), mm.group(2)))
            i = j + 1; continue
        if "];" in lines[i]: cur = None
    i += 1
for k, v in tables.items(): print(f"{k:24} {len(v):4}")
print("tables", len(tables), "rows", sum(len(v) for v in tables.values()))
EOF
#   -> tables 14 rows 167

# (b) subtract the one definition line
rg -c 'covered_transition\(' packages/core/machines.blood   # 168
rg -c '^\s+covered_transition\(' packages/core/machines.blood  # 161 single-line calls
#   161 single-line + 6 multi-line calls + 1 definition = 168 matching lines = 167 rows
```

### 4b. Per-table row counts (the table in §2)

```
WF_TASK                     7 rows   lines 557-563
COMPLETE_WF                 3 rows   lines 568-570
FAIL_WF                     3 rows   lines 575-577
CANCEL_WORKFLOW             3 rows   lines 584-586
CONTINUE_AS_NEW             3 rows   lines 594-596
TIMER                      11 rows   lines 603-613
ACTIVITY                   29 rows   lines 621-649
SIGNAL_EXTERNAL            10 rows   lines 656-665
CANCEL_EXTERNAL             5 rows   lines 672-676
CHILD_WORKFLOW             52 rows   lines 686-737
PATCH                       5 rows   lines 746-750
UPSERT_SEARCH_ATTRS         2 rows   lines 756-757
LA                         19 rows   lines 768-810
UPDATE                     15 rows   lines 820-834
TOTAL                      14 tables  167 rows
```

### 4c. Upstream legs per machine

Count the `-->` arrows inside each `fsm! { … }` block:

```sh
python3 - <<'EOF'
import re, os, glob
d = os.path.expanduser("~/Projects/sdk-rust/crates/sdk-core/src/worker/workflow/machines/")
for f in sorted(glob.glob(d + "*_state_machine.rs")):
    src = open(f).read()
    m = re.search(r"fsm!\s*\{", src)
    if not m: print(os.path.basename(f), "NO FSM BLOCK"); continue
    i = src.index("{", m.start()); depth = 0; j = i
    while j < len(src):
        if src[j] == "{": depth += 1
        elif src[j] == "}":
            depth -= 1
            if depth == 0: break
        j += 1
    body = re.sub(r"//[^\n]*", "", src[i+1:j])
    legs = re.findall(r"(\w+)\s*--\((.*?)\)\s*(?:shared\s+)?-->\s*(\w+)\s*;", body, re.S)
    print(f"{os.path.basename(f):44} {len(legs):3}")
EOF
```

Output (17 files, 214 legs; `cancel_nexus_op` is the commented-out one):

```
activity_state_machine.rs                         29
cancel_external_state_machine.rs                  5
cancel_nexus_op_state_machine.rs                   2   (commented out at mod.rs:7)
cancel_workflow_state_machine.rs                   3
child_workflow_state_machine.rs                   52
complete_workflow_state_machine.rs                3
continue_as_new_workflow_state_machine.rs          3
fail_workflow_state_machine.rs                     3
local_activity_state_machine.rs                   19
modify_workflow_properties_state_machine.rs        2
nexus_operation_state_machine.rs                 43
patch_state_machine.rs                             5
signal_external_state_machine.rs                  10
timer_state_machine.rs                            11
update_state_machine.rs                           15
upsert_search_attributes_state_machine.rs          2
workflow_task_state_machine.rs                     7
                                                   ---
                                                   214  (212 live)
```

### 4d. The side-by-side leg comparison (the "exact" verdicts)

Same parser, but comparing the normalised `(from, event, to)` triples against our table
rows. Verdict `EXACT` means the two sets are equal in both directions.

```
activity_state_machine.rs                       29    29  EXACT
cancel_external_state_machine.rs                 5     5  EXACT
cancel_workflow_state_machine.rs                 3     3  EXACT
child_workflow_state_machine.rs                 52    52  EXACT
complete_workflow_state_machine.rs               3     3  EXACT
continue_as_new_workflow_state_machine.rs        3     3  EXACT
fail_workflow_state_machine.rs                   3     3  EXACT
local_activity_state_machine.rs                 19    19  EXACT
patch_state_machine.rs                           5     5  EXACT
signal_external_state_machine.rs                10    10  EXACT
timer_state_machine.rs                          11    11  EXACT
update_state_machine.rs                         15    15  EXACT
upsert_search_attributes_state_machine.rs         2     2  EXACT
workflow_task_state_machine.rs                   7     7  EXACT
```

### 4e. The upstream `mod.rs` citation

```sh
sed -n '1,12p' ~/Projects/sdk-rust/crates/sdk-core/src/worker/workflow/machines/mod.rs
```

```
 1: mod workflow_machines;
 2:
 3: mod activity_state_machine;
 4: mod cancel_external_state_machine;
 5: // This machine is kept commented out until cancelling externally started nexus operations is
 6: // supported
 7: // mod cancel_nexus_op_state_machine;
 8: mod cancel_workflow_state_machine;
 9: mod child_workflow_state_machine;
10: mod complete_workflow_state_machine;
11: mod continue_as_new_workflow_state_machine;
12: mod fail_workflow_state_machine;
```

## 5. The coverage tests that exercise the tables

`packages/core/machines_tests.blood` holds one coverage driver per table — 14
`observed.push(covered_transition(...))` call sites (`:55`, `:70`, `:85`, `:100`, `:373`,
`:480`, `:812`, `:1298`, `:1533`, `:1765`, `:2291`, `:2535`, `:2761`, `:2906`), each paired
with a `*_machine_transition_coverage` test (e.g.
`continue_as_new_workflow_machine_transition_coverage` at `:274`).

These are **coverage** tests — they assert that each row of the table is reachable, not
that each upstream leg behaves identically. Behaviour parity lives in the machine
implementation files (`packages/core/*_machine.blood`) and the CLONE-MAP parity tables.

## 6. What this document does *not* claim

- It does **not** claim the machines are behaviourally identical. It claims the
  **transition tables** match leg for leg.
- It does **not** count the upstream `transition_coverage.rs` harness or
  `workflow_machines.rs` (the orchestrator that drives the machines) — those are not
  `*_state_machine.rs` files.
- It does **not** claim the Nexus machine will be 43 rows when it lands. The upstream leg
  count is 43; the shape of our ported table is the porting lane's call.
