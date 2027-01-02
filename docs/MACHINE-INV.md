# Machine inventory — upstream state machines ↔ ours

**Counted 2027-01-01 on `main` @ `15099f5` (PR #82 — the `modify_workflow_properties`
machine), rebased onto `feat/ledger-audit`, Blood 0.0.28. · **Re-measured 2027-01-01 at
`f2c81bf`** by `tools/machine-compare.py`. · **Re-verified 2027-01-01 at `dc9b017`** —
the figures are unchanged: 15 tables, 173 rows, 14 tables exact, `ACTIVITY` with its 4
documented port-only rows.**

> **Base note.** This inventory was first derived on `main` @ `7fb4557` and re-derived
> twice as main moved under it: PR #81 (`8d05f05`, the event-groups lane) and PR #82
> (`15099f5`, the `modify_workflow_properties` machine).

> **The 2027-01-01 re-measurement — one table is NO LONGER "leg for leg".** The
> INTEG-TAIL (#103), cancel-lang-surface (#102) and live-ratelimit (#101) lanes landed
> since 2027-01-01, and the cancel-lang-surface lane added **four port-only rows** to the
> `ACTIVITY` table (see §3c). So the accurate statement is:
>
> * **14 of the 15 tables match upstream leg for leg, in both directions.**
> * **1 table (`ACTIVITY`) has 4 port-only rows** — a *deliberate, dated divergence*,
>   logged in the CLONE-MAP §"The cancel lang surface — integ-sweep finding (4) closed"
>   (2027-01-02) and marked `PORT DIVERGENCE` in
>   `packages/core/activity_machine.blood` itself.
>
> The comparison is now a **tool**: `python3 tools/machine-compare.py` re-derives every
> verdict below. That tool parses upstream's `fsm!` legs with a **paren-balanced** scanner
> — upstream's legs nest parentheses inside the event's payload type
> (`ActivityTaskScheduled(ActTaskScheduledData)`), and a `[^)]*` regex silently drops
> those legs, which makes a correct port look like it has extra rows. The 2027-01-01
> numbers below were produced with a parser that **under-counted upstream**; they are kept
> as dated snapshots.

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

So the live upstream surface is **16 machines / 169 transitions**; the full written set is
**17 files / 214 transitions** (which is the number `docs/core-evaluation.md:158` quotes).

> **Correction (2027-01-01, `tools/machine-compare.py`).** This section said
> *"16 machines / **212** transitions"*. **169 is the correct live figure.** The 214
> written legs break down as **169 live + 43 `nexus_operation` + 2 `cancel_nexus_op`**;
> the 2027-01-01 text subtracted only the commented-out file (2) and forgot the Nexus
> machine (43), so it counted the Nexus legs as live. **16 live machines** is right
> (15 ported + 1 Nexus deferred). The written set — 17 files / 214 legs — was right.

## 2. The mapping — 17 upstream files → our tables

Our side: **15 tables / 173 rows** today (re-measured 2027-01-01 at `f2c81bf`, re-verified
2027-01-01 at `dc9b017`; it was **169** at the 2027-01-01 snapshot).

| # | upstream file (`machines/`) | upstream machine | upstream legs | our table (`pub const …_TRANSITIONS` in `packages/core/machines.blood`) | our rows | status |
|---:|---|---|---:|---|---:|---|
| 1 | `activity_state_machine.rs` | `ActivityMachine` | 29 | `ACTIVITY_TRANSITIONS` (`:638`) | **33** | **ported + 4 port-only rows** — see §3c |
| 2 | `cancel_external_state_machine.rs` | `CancelExternalMachine` | 5 | `CANCEL_EXTERNAL_TRANSITIONS` (`:689`) | 5 | **ported — exact** |
| 3 | `cancel_nexus_op_state_machine.rs` | `CancelNexusOpMachine` | 2 | — | — | **N/A — commented out upstream** (`mod.rs:7`); the cancel path lives inside `NexusOperationMachine` (its `Cancel` event / `Started::on_issue_cancel`) |
| 4 | `cancel_workflow_state_machine.rs` | `CancelWorkflowMachine` | 3 | `CANCEL_WORKFLOW_TRANSITIONS` (`:601`) | 3 | **ported — exact** |
| 5 | `child_workflow_state_machine.rs` | `ChildWorkflowMachine` | 52 | `CHILD_WORKFLOW_TRANSITIONS` (`:703`) | 52 | **ported — exact** |
| 6 | `complete_workflow_state_machine.rs` | `CompleteWorkflowMachine` | 3 | `COMPLETE_WF_TRANSITIONS` (`:585`) | 3 | **ported — exact** |
| 7 | `continue_as_new_workflow_state_machine.rs` | `ContinueAsNewWorkflowMachine` | 3 | `CONTINUE_AS_NEW_TRANSITIONS` (`:611`) | 3 | **ported — exact** |
| 8 | `fail_workflow_state_machine.rs` | `FailWorkflowMachine` | 3 | `FAIL_WF_TRANSITIONS` (`:592`) | 3 | **ported — exact** |
| 9 | `local_activity_state_machine.rs` | `LocalActivityMachine` | 19 | `LA_TRANSITIONS` (`:793`) | 19 | **ported — exact** |
| 10 | `modify_workflow_properties_state_machine.rs` | `ModifyWorkflowPropertiesMachine` | 2 | `MODIFY_WORKFLOW_PROPERTIES_TRANSITIONS` (`:781`) | 2 | **ported — exact** (landed by PR #82, `15099f5`) |
| 11 | `nexus_operation_state_machine.rs` | `NexusOperationMachine` | 43 | — | — | **MISSING — phased-nexus** (deferred by decision; sized in `docs/NEXUS-SCOPE.md`) |
| 12 | `patch_state_machine.rs` | `PatchMachine` | 5 | `PATCH_TRANSITIONS` (`:763`) | 5 | **ported — exact** |
| 13 | `signal_external_state_machine.rs` | `SignalExternalMachine` | 10 | `SIGNAL_EXTERNAL_TRANSITIONS` (`:673`) | 10 | **ported — exact** |
| 14 | `timer_state_machine.rs` | `TimerMachine` | 11 | `TIMER_TRANSITIONS` (`:620`) | 11 | **ported — exact** |
| 15 | `update_state_machine.rs` | `UpdateMachine` | 15 | `UPDATE_TRANSITIONS` (`:845`) | 15 | **ported — exact** |
| 16 | `upsert_search_attributes_state_machine.rs` | `UpsertSearchAttributesMachine` | 2 | `UPSERT_SEARCH_ATTRS_TRANSITIONS` (`:773`) | 2 | **ported — exact** |
| 17 | `workflow_task_state_machine.rs` | `WorkflowTaskMachine` | 7 | `WF_TASK_TRANSITIONS` (`:574`) | 7 | **ported — exact** |

### Totals

| | upstream | ours |
|---|---:|---:|
| files in the machines dir (`*_state_machine.rs`) | 17 | **15** tables in `packages/core/machines.blood` |
| LIVE (compiled into upstream's build) | 16 | **15** |
| transitions / coverage rows | 214 written · **169** live | **173** (169 ported + 4 port-only — §3c) |
| missing | — | **1** live machine: `nexus_operation` (43 legs, deferred — see §3b) |

### "exact" means exact

`ported — exact` is not a vibe: for each of the 15 tables the parser compares the
`(from_state, event, to_state)` triple of every upstream `fsm!` leg against every
`covered_transition("…", "…", "…")` row in our table, after normalising the upstream event
name (upstream writes `ActivityTaskCompleted(ActivityTaskCompletedEventAttributes), shared
on_activity_task_completed`; ours writes the bare event name `ActivityTaskCompleted`).

**14 of the 15 tables match leg for leg, in both directions** — no upstream leg is
missing, no row of ours is extra. **The 15th (`ACTIVITY`) has 4 port-only rows**, which
are a deliberate divergence, not an error: see §3c.

Upstream event names carry a payload type and an optional handler; ours carry the bare
event name. That normalisation is the only concession in the comparison.

**The reproduction is now a tool**, not a paragraph of prose — and the tool's `--check`
is a **GATE**, not a report:

```sh
python3 tools/machine-compare.py                    # the per-table verdicts (the report)
python3 tools/machine-compare.py --table ACTIVITY   # one table's extra/missing rows
python3 tools/machine-compare.py --check            # THE GATE — fail on an undocumented gap
python3 tools/machine-compare.py --self-test        # prove the gate has teeth
```

**What the gate enforces.** `--check` fails when a table's verdict is not `exact` and the
divergence is **not documented in this document's §3** — so §3c's 4 port-only `ACTIVITY`
rows pass *because they are logged*, and an undocumented new row **fails the build**. It
also fails when a documented divergence no longer applies (this document is stale).

**The documented-divergence list is §3 itself.** A table counts as documented when §3 has
a `###` subsection whose heading names it — so adding a `###` subsection here naming a
table is how a new divergence is made legal, and the check and this document agree by
construction.

**Why it has teeth.** `--self-test` proves it in a scratch copy of the tree: an
**undocumented** extra row in the `PATCH` table is **rejected**; the same row once
**documented** is **accepted**; a documented divergence that no longer applies is
**rejected**; the untouched tree is **accepted**. A report-only check stops nothing — this
repo learned that when `blood build` was broken on `main` for 76 landings because no CI
job built a binary.

It parses upstream's `fsm!` legs with a **paren-balanced** scanner — upstream's legs nest
parentheses inside the event's payload type (`ActivityTaskScheduled(ActTaskScheduledData)`),
and a `[^)]*` regex drops those legs, which makes a correct port look like it has extra
rows. The 2027-01-01 numbers in this document were produced with a parser that
under-counted upstream; they are kept as dated snapshots.

## 3. The gap rows (one missing, one recently landed)

### 3a. `modify_workflow_properties` — ported (PR #82)

- Upstream: `modify_workflow_properties_state_machine.rs` (102 LOC) — 2 legs
  (`Created --(CommandScheduled)--> CommandIssued`, `CommandIssued --(CommandRecorded)--> Done`).
- Ours: `MODIFY_WORKFLOW_PROPERTIES_TRANSITIONS` at `packages/core/machines.blood:781` — 2 rows,
  matching upstream's 2 legs exactly.
- **Status when this inventory was first written:** the table did not exist and was marked
  *in flight, PR pending* on the `feat/modify-workflow-properties` branch. **PR #82
  (`15099f5`) has since landed it**, so the row is now **ported — exact** and the "15th
  table" is counted in the totals above. This row is kept in the document rather than
  deleted because the *history* matters: an earlier draft of this file said 14 tables /
  167 rows, and a reader comparing against the tree needs to know which is current.

### 3c. `ACTIVITY` — 4 port-only rows (a deliberate divergence, PR #102)

**The `ACTIVITY` table is the one table that is NOT "leg for leg".** It has **33** rows
against upstream's **29** legs. The 4 extra rows are **port-only**, added by the
cancel-lang-surface lane (PR #102, `feat/cancel-lang-surface`, 2027-01-02):

| our extra row | why |
|---|---|
| `ScheduleCommandCreated --(Cancel)--> ScheduledActivityCancelCommandCreated` | upstream's `(ScheduleCommandCreated, .Cancel)` **collapses** — `on_canceled` sets `cancelled_before_sent`, the schedule command is dropped, and lang resolves `Cancelled(None)`. The port's immediate-cancel divergence (an already-cancelled token must cancel the activity at *schedule* time, with its own details) needs the activity to RUN, so the port emits the `RequestCancelActivityTask` at `(SCC, .Cancel)` with a **predicted** event id and moves to `ScheduledActivityCancelCommandCreated` |
| `ScheduleCommandCreated --(CommandRequestCancelActivityTask)--> ScheduleCommandCreated` | the command self-loops so `wm_prepare_commands` can send it alongside the same completion's `ScheduleActivityTask` |
| `ScheduledActivityCancelCommandCreated --(CommandScheduleActivityTask)--> ScheduledActivityCancelCommandCreated` | the port-only arm that absorbs the **same completion's** schedule command — upstream never enters this state before the schedule command is sent |
| `ScheduledActivityCancelCommandCreated --(ActivityTaskScheduled)--> ScheduledActivityCancelCommandCreated` | the port-only arm that absorbs the `ActivityTaskScheduled` confirmation event, which corrects the predicted event id |

**Why upstream does not need the prediction:** its canceller waits on the activity's
`started` permit, so `scheduled_event_id` is real by the time the cancel is emitted. The
port's canceller records the cancel **before** the first task the worker polls, so the
event id must be predicted — and this dev server creates no WFT on a lone
`ScheduleActivityTask` and rejects `RespondActivityTaskCanceled` until cancel-requested,
so deferring the emit to the `ActivityTaskScheduled` event *circles*.

**Where it is logged:** the CLONE-MAP §"The cancel lang surface — integ-sweep finding (4)
closed" (2027-01-02) — under "The immediate `RequestCancelActivityTask` + predicted
`ScheduledEventId` + two port-only arms" — and in the source itself, where each arm
carries a `PORT DIVERGENCE (dated, docs/CLONE-MAP.md)` comment.

**The honest summary:** our `ACTIVITY` table is a **superset** of upstream's, and the 4
extra rows are the price of the immediate-cancel divergence. The *other* 29 rows still
match upstream leg for leg.

### 3b. `nexus_operation` — phased-nexus, deferred

- Upstream: `nexus_operation_state_machine.rs` (877 LOC) — 43 legs.
- Ours: **no Nexus machine at all.** `ls packages/core/ | rg -i nexus` is empty; there is
  no `NEXUS_*_TRANSITIONS` table and no `packages/core/nexus*` file.
- This is a **decision**, not an oversight: `docs/NEXUS-SCOPE.md` sizes the port and
  `docs/CLONE-MAP.md:3418` records the deferral ("deferred (no Nexus machine; Lane 6 /
  L0-f)"); the scope decision itself is `docs/CLONE-MAP.md` §"Scope decision — Nexus is
  PHASED for the submission". *(The pointer was `:5415`; re-pointed by audit #5 on
  2027-01-02 — `:5415` now holds an unrelated row.)*
- **Owner:** the Nexus core slice (Lane 6) — not this lane, not the ledger audit.
- `cancel_nexus_op` (row 3) is **not** a second missing machine: upstream does not compile
  it either. The Nexus cancel path is a `Cancel` event inside `NexusOperationMachine`.

## 4. Reproduction

> **The canonical reproduction is now `python3 tools/machine-compare.py`** (2027-01-01).
> It re-derives the table count, the row count, the upstream leg counts and the per-table
> verdict in one command, and it is the *only* number in this document that should be
> quoted without reading the caveat below. The commands in §4a–§4d are kept because they
> show the *method*, and because the caveat in §4a — the `rg -c` off-by-one — is the
> trap the README documents.

### 4a. Our table count and row count

```sh
# the tables
rg -c 'pub const [A-Z_]+_TRANSITIONS' packages/core/machines.blood
#   -> 15

# the rows  (NOTE: read the caveat below before quoting a number)
rg -c 'covered_transition\(' packages/core/machines.blood
#   -> 174
```

**The `174` is wrong; the true row count is 173.** `rg -c` counts *lines that match*, and
`packages/core/machines.blood:569` is the **helper definition** itself:

```
569:pub fn covered_transition(move from: str, move to: str, move event: str) -> CoveredTransition {
```

so 174 = 173 rows + 1 definition. The multi-line calls (the LA table's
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
#   -> tables 15 rows 173

# (b) subtract the one definition line
rg -c 'covered_transition\(' packages/core/machines.blood   # 174
rg -c '^\s+covered_transition\(' packages/core/machines.blood  # 173
#   173 call sites + 1 definition = 174 matching lines = 173 rows
```

*(The 2027-01-01 snapshot of this section said `170` / `169` / `163`; the numbers moved
because the **ACTIVITY** table grew by 4 rows (§3c) — the cancel-lang-surface lane (PR
#102). The `rg` caveat itself is unchanged: the loose pattern always matched the
definition, and the anchored one never did.)*

### 4b. Per-table row counts (the table in §2)

```
WF_TASK                     7 rows
COMPLETE_WF                 3 rows
FAIL_WF                     3 rows
CANCEL_WORKFLOW             3 rows
CONTINUE_AS_NEW             3 rows
TIMER                      11 rows
ACTIVITY                   33 rows   (29 ported + 4 port-only — §3c)
SIGNAL_EXTERNAL            10 rows
CANCEL_EXTERNAL             5 rows
CHILD_WORKFLOW             52 rows
PATCH                       5 rows
UPSERT_SEARCH_ATTRS         2 rows
MODIFY_WORKFLOW_PROPERTIES  2 rows
LA                         19 rows
UPDATE                     15 rows
TOTAL                      15 tables  173 rows
```

**Re-derive:** `python3 tools/machine-compare.py --json | python3 -c "import json,sys;
print(json.load(sys.stdin)['tables'])"` — or the inline parser in §4a.

*(The 2027-01-01 snapshot read `ACTIVITY 29 rows` and `TOTAL 169`; the line ranges in that
snapshot were also stale and are dropped rather than re-derived.)*

### 4c. Upstream legs per machine

The canonical reproduction is the tool:

```sh
python3 tools/machine-compare.py --json
```

It parses upstream's `fsm!` legs with a **paren-balanced** scanner. The `re.findall` form
in the 2027-01-01 snapshot of this section used `(\w+)\s*--\((.*?)\)\s*...` — a
**non-greedy** `.*?` that stops at the FIRST `)`, so a leg whose event carries a payload
type (`ActivityTaskScheduled(ActTaskScheduledData)`) is mis-parsed. That is why the
snapshot's per-machine counts are kept below as dated history and the tool is now the
authority.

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
                                                   214  (169 live: 214 - 43 nexus_operation - 2 cancel_nexus_op)
```

### 4d. The side-by-side leg comparison (the "exact" verdicts)

Same parser, but comparing the normalised `(from, event, to)` triples against our table
rows. Verdict `EXACT` means the two sets are equal in both directions.

**Re-derived 2027-01-01 with `tools/machine-compare.py`:**

| our table | our rows | upstream legs | verdict |
|---|---:|---:|---|
| `ACTIVITY` | 33 | 29 | **extra** (4 port-only rows — §3c) |
| `CANCEL_EXTERNAL` | 5 | 5 | exact |
| `CANCEL_WORKFLOW` | 3 | 3 | exact |
| `CHILD_WORKFLOW` | 52 | 52 | exact |
| `COMPLETE_WF` | 3 | 3 | exact |
| `CONTINUE_AS_NEW` | 3 | 3 | exact |
| `FAIL_WF` | 3 | 3 | exact |
| `LA` | 19 | 19 | exact |
| `MODIFY_WORKFLOW_PROPERTIES` | 2 | 2 | exact |
| `PATCH` | 5 | 5 | exact |
| `SIGNAL_EXTERNAL` | 10 | 10 | exact |
| `TIMER` | 11 | 11 | exact |
| `UPDATE` | 15 | 15 | exact |
| `UPSERT_SEARCH_ATTRS` | 2 | 2 | exact |
| `WF_TASK` | 7 | 7 | exact |

**14 of 15 EXACT; 1 with 4 port-only rows.**

*(The 2027-01-01 snapshot read `ACTIVITY 29 / 29 EXACT` and `TOTAL 169` for all 15 — it
excluded the port-only rows because they did not exist then; the cancel-lang-surface lane
(PR #102) added them.)*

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

`packages/core/machines_tests.blood` holds one coverage driver per table — **15**
`observed.push(covered_transition(...))` call sites (`:55`, `:70`, `:85`, `:100`, `:373`,
`:480`, `:812`, `:1298`, `:1533`, `:1765`, `:2291`, `:2535`, `:2692`, `:2891`, `:3036`), each
paired with a `*_machine_transition_coverage` test (e.g.
`continue_as_new_workflow_machine_transition_coverage` at `:274`).

These are **coverage** tests — they assert that each row of the table is reachable, not
that each upstream leg behaves identically. Behaviour parity lives in the machine
implementation files (`packages/core/*_machine.blood`) and the CLONE-MAP parity tables.

## 6. What this document does *not* claim

- It does **not** claim the machines are behaviourally identical. It claims the
  **transition tables** match leg for leg — and where they do not (the `ACTIVITY` table's
  4 port-only rows, §3c), it says so and says why.
- It does **not** count the upstream `transition_coverage.rs` harness or
  `workflow_machines.rs` (the orchestrator that drives the machines) — those are not
  `*_state_machine.rs` files.
- It does **not** claim the Nexus machine will be 43 rows when it lands. The upstream leg
  count is 43; the shape of our ported table is the porting lane's call.
- It does **not** count the `cancel_nexus_op` machine as live — upstream comments it out
  of its own build (`machines/mod.rs:7`). It is a machine upstream has *written and
  parked*.
- It does **not** claim the upstream live leg count is 212. **It is 169** (214 written,
  minus the 43 `nexus_operation` legs and the 2 `cancel_nexus_op` legs); the 2027-01-01
> figure of 212 counted the Nexus legs as live and was corrected on 2027-01-01.
