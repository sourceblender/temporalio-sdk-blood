# Ledger audit — the overstatement sweep

**Run 2027-01-01 on `main` @ `15099f5` (PR #82 — the `modify_workflow_properties` machine),
rebased onto `feat/ledger-audit`, Blood 0.0.28.**

> **Base note.** The sweep first ran on `main` @ `7fb4557` and was re-derived twice as main
> moved under it: PR #81 (`8d05f05`, the event-groups lane) and PR #82 (`15099f5`, the
> `modify_workflow_properties` machine). **Every number below reflects the rebased base.**
>
> - **Unchanged by PR #81/#82** (re-verified): the RPC count (28), the public surface
>   (80 struct / 28 enum / 364 fn), the 341 parity rows carrying an "ours" cell and the
>   **0** unresolved names.
> - **Changed by PR #81/#82**: the **machine tables** — 14 → **15** tables, 167 → **169**
>   rows (the 15th, `MODIFY_WORKFLOW_PROPERTIES_TRANSITIONS`, landed in PR #82 and matches
>   upstream's 2 legs exactly) — and the **test counts** (976 → **991** offline, 1021 →
>   **1037** declared; live 1011 → **1032**).
> - The sibling core lane **updated `README.md`'s status table** to "991 offline / 1032
>   live / 1037 declared" in PR #82, so the README's **test counts now match**; its
>   **machine row still carries the `rg -c` artefact** — it says "**170** coverage rows"
>   where the true count is **169** (see §6c).

This is a **verification pass**, not a rewrite. It exists because a stale overstatement
(`docs/CLONE-MAP.md:4146` claiming the Nexus machines are "LANDED", while
`docs/CLONE-MAP.md:3326` says "deferred (no Nexus machine)") sat in the oracle we use to
make scope decisions. The PR #80 correction entry (`:5415`) named it but left the prose in
place. That is one instance; this document asks **how many others there are**, and answers
with a verdict and a citation per claim.

**Rules this pass followed.**

- **No code was changed.** No status was invented. Where a claim could not be checked
  mechanically it is marked *unverifiable*, not *contradicted*.
- **Append-only.** Corrections to `docs/CLONE-MAP.md` are **new dated entries** at the end
  of the file, pointing back at the line they correct — the pattern PR #80 used. Existing
  prose was not rewritten.
- **Every verdict cites a `file:line`** that proves or disproves it.

---

## 1. Headline

| | count |
|---|---:|
| **claim sites** — distinct lines in `docs/CLONE-MAP.md` + `docs/API-AUDIT.md` that assert a completion state (`LANDED` / `DONE` / "ported in full" / "no blocker" / "all by name" / "the N ported" / "is complete" / `GONE` / "fully covered") | **45** |
| — of which in `docs/CLONE-MAP.md` | 40 |
| — of which in `docs/API-AUDIT.md` | 5 |
| **confirmed** | **34** |
| **contradicted** | **9** |
| **unverifiable** | **2** |

Of the 9 contradicted claims, **3 are substantive** (a reader would draw a wrong conclusion
about what exists) and **6 are stale numbers** (the underlying work is real; the figure or
the wording drifted).

> **Counting rule.** One *claim site* = one line. A line matching two patterns is one
> claim, not two; a table row is one claim. The vocabulary and the reproduction are in §5.
> The 45 sites break down as: `LANDED` 21 · "the N ported" 11 · "all by name" 6 · `DONE` 5 ·
> "ported in full" 3 · "is complete" 3 · `GONE` 2. **Zero** sites matched "no blocker",
> "fully ported" or "fully covered" — that vocabulary does not appear in either doc.
>
> **Self-reference note.** Two of the 45 sites are **this lane's own correction entries**
> (they quote the claim they correct). They are excluded from the verdict split — a
> correction cannot contradict itself — so the 34 / 9 / 2 split is over the **43** sites that
> predate this pass.

| class | count | effect on a scope decision |
|---|---:|---|
| substantive contradiction — the claim says something exists (or is done) that does not | **3** | **misleads** — this is the class that caused the Nexus mis-scoping |
| stale number / stale heading — the work exists, the count or wording is behind | 6 | noise, but breaks the "re-derive it yourself" trust |
| confirmed | 86 | — |

---

## 2. The contradicted claims

### C1 — `docs/CLONE-MAP.md:4973`: the ContinueAsNew machine is "NOT in `origin/main`"

**Claim.** The deferred ledger says:

> `core_tests/workflow_tasks.rs::continue_as_new_preserves_some_values` | the ContinueAsNew machine
> is on the Lane 8 branch (`c537734`), **NOT in `origin/main`** — the port's workflow machines
> still answer "Workflow command not yet supported by the M5b-2a-2 machines" for
> `ContinueAsNewWorkflowExecution`

**Verdict: CONTRADICTED (substantive — the stated blocker is false).**

**Evidence.**

```sh
git merge-base --is-ancestor c537734 origin/main && echo "IS in origin/main"
# -> IS in origin/main
git log --oneline -S 'CONTINUE_AS_NEW_TRANSITIONS' -- packages/core/machines.blood
# -> c537734 core: M6 Lane 8 stage 3 — the ContinueAsNew machine + its dispatch arms
rg -n 'pub const CONTINUE_AS_NEW_TRANSITIONS' packages/core/machines.blood
# -> 593:pub const CONTINUE_AS_NEW_TRANSITIONS: std.Vec<CoveredTransition> = [
rg -n 'fn augment_continue_as_new_with_current_values' packages/core/workflow_machines.blood
# -> 542: ) -> coresdk.workflow_commands.ContinueAsNewWorkflowExecution {
```

The machine, its dispatch arms and the `augment_continue_as_new_with_current_values` helper
are all in `origin/main`. The ledger names a blocker that was removed by a merge.

**What is still true.** The upstream leg `continue_as_new_preserves_some_values`
(`crates/sdk-core/src/core_tests/workflow_tasks.rs:3474`) is **not ported** — no test of
that name exists in our tree (`rg -n 'continue_as_new_preserves_some_values' --glob '*.blood'`
→ empty). So the row's *verdict* (deferred) is right; its *reason* is wrong.

**Why it matters.** A reader who reads only the blocker column concludes the machine must
still be ported. It does not; what is missing is a **test leg** (the memo / search-attributes
/ retry-policy preservation assertions on the ContinueAsNew command), not the machine.

**Work that is actually missing + owner.** Port the leg
`continue_as_new_preserves_some_values` — assert that a ContinueAsNew command carries the
run's memo, search attributes and retry policy. **Owner: the core lane** (it owns
`packages/core`); it is a test-only slice, no production change. The `augment_…` seam it
needs is already there (`workflow_machines.blood:535-560`).

---

### C2 — `docs/CLONE-MAP.md:4146`: "the CORE side is LANDED … **the nexus machines**"

**Claim.**

> | **6 — nexus + event groups (context side)** | … (the CORE side is LANDED: L0-j event
> groups, **the nexus machines**, Lane 6) | …

**Verdict: CONTRADICTED (substantive) — already flagged by PR #80, prose not fixed.**

**Evidence.**

```sh
ls packages/core/ | rg -i nexus        # -> (empty)
rg -n 'NEXUS_.*_TRANSITIONS|NexusMachine' --glob '*.blood' .   # -> only doc hits
ls packages/core/ | rg -i 'nexus'       # -> (empty)
```

There is no Nexus machine, no Nexus table, no `packages/core/nexus*.blood`. The **event-groups**
half of that claim *is* landed (`packages/core/event_groups.blood` + `event_groups_tests.blood`).

**Already recorded.** `docs/CLONE-MAP.md:5415` (PR #80) already carries a dated correction
for this exact line, and `docs/NEXUS-SCOPE.md:661` repeats it. **The prose at `:4146` was
never edited**, so the contradiction is still visible to anyone reading the table.

**Work that is actually missing + owner.** The Nexus machine (43 upstream legs) plus the
Nexus worker task + the RPC plumbing — sized as a **5-lane / 2,650–4,200 LOC** core slice in
`docs/NEXUS-SCOPE.md` §4. **Owner: the Nexus core slice (Lane 6)**, not this lane.

**Cross-doc drift found alongside it.** `docs/NEXUS-SCOPE.md:12` (the executive summary)
still says the core Nexus surface is "**2 machines**", while `docs/NEXUS-SCOPE.md:95-98`
("Budget one machine, not two") and `:506` (the W2 work item, one machine) say **one**.
`docs/NEXUS-SCOPE.md` is another lane's file — **not edited here**, flagged for its owner.

---

### C3 — `docs/API-AUDIT.md:585`: the core engine "is ported in full"

**Claim.** In the §5.3 coverage table, the "Worker-side baseline" row's note says:

> the lang slice; the `temporalio-core` engine — which upstream is a *separate* crate — **is
> ported in full** but is not in this crate's denominator

**Verdict: CONTRADICTED (substantive).**

**Evidence.** Upstream's `crates/sdk-core/src/` contains surfaces with no counterpart in
`packages/core/`:

| upstream | ours | evidence |
|---|---|---|
| `worker/workflow/machines/nexus_operation_state_machine.rs` (877 LOC, 43 legs) | none | `ls packages/core/ \| rg -i nexus` → empty |
| `worker/nexus.rs` | none | no `packages/core/nexus.blood` |
| `worker/tuner/resource_based.rs` | `SlotSupplierOptions.ResourceBased` fails `ResourceBasedNotImplemented` | `packages/core/tuner.blood:17`; `README.md:133` |
| `ephemeral_server/mod.rs` | none | `rg -l 'ephemeral' packages/core/ packages/sdk/` → only `packages/sdk/sdk.blood` |
| `worker/workflow/machines/modify_workflow_properties_state_machine.rs` | **ported** (PR #82) | `packages/core/machines.blood:781` `MODIFY_WORKFLOW_PROPERTIES_TRANSITIONS` — *was* missing when this claim was first checked; **PR #82 landed it while the sweep was in flight** |

Our own `README.md:132-133` ("No Nexus: no Nexus machine…", "Resource-based slot supplier is
not implemented") and `docs/CLONE-MAP.md` say the opposite of "ported in full".

**Work that is actually missing + owner.** Everything in the table above: the Nexus slice
(Lane 6), the resource-based slot supplier (a `sysinfo`-shaped gap — `blood pkg search
sysinfo` is empty), and the ephemeral server. (`modify_workflow_properties` was on that
list when the claim was checked; **PR #82 landed it while this sweep was in flight**, so it
is no longer missing.) **Owners: Lane 6 for Nexus; the resource-based supplier and the
ephemeral server have no owner recorded — flagging that as a gap in the ledger itself.**

---

### C4 — `docs/API-AUDIT.md:98,103,105`: "27 ported RPCs" (the tree says 28)

**Claim.** §3.1's RPC table says `WorkflowService | 123 | 27` and `total | 241 | 27
(11.2 %; 22.0 % of WorkflowService)`, and the prose says "The 27 ported RPCs are the list in
`…::crst_ported_rpc_names`" — then lists **28** names.

**Verdict: CONTRADICTED (stale number — the work is real, the count is one behind).**

**Evidence.**

```sh
git grep -h -o 'rpc: "[A-Za-z0-9]\+"' -- 'packages/client/*.blood' ':!*_tests.blood' | sort -u | wc -l
# -> 28
rg -n 'assert ported.len\(\) == ' packages/client/client_rpc_surface_tests.blood
# -> 179:            assert ported.len() == 28u64
```

The **code** asserts 28 (`client_rpc_surface_tests.blood:179`) and the doc's own name list
has 28 entries. `docs/API-AUDIT.md:1000` (§7.8 item 5) already recomputed it — "So the
numbers are **28 ported RPCs** (not 12, and not 27), out of **243**" — and states "§3.1's
cell is edited to carry these." **It was not edited.** §3.1 still reads 27 / 11.2 % / 22.0 %.

Correct values: **28 of 241** = **11.6 %** overall; **28 of 123** WorkflowService = **22.8 %**.
All 28 are `WorkflowService` RPCs (verified name-by-name against
`packages/protos/protos/api_upstream/temporal/api/workflowservice/v1/service.proto`).

**Also stale — the proto total.** §7.8 item 5's reproduction command
(`grep -h -c "rpc "` over the service protos) returns **243** because `grep -c` counts
*lines*, and `testsrv_upstream/…/service.proto` has 4 **comment** lines containing the text
`"rpc "`. The real declaration count is **239** (123 + 95 + 15 + 6) plus 2 `HealthService`
RPCs = **241**, which is what §3.1's own table says. So **241 is right and 243 is wrong** —
the correction entry points the wrong way.

**Work that is actually missing + owner.** None in code — the 28th RPC
(`RecordWorkerHeartbeat`) is implemented and asserted. **This is a docs-only fix in
`docs/API-AUDIT.md`, which is a sibling lane's file — not edited here**, flagged for its
owner.

---

### C5 — `docs/API-AUDIT.md:568`: "our client has 322 `pub fn`" (the tree says 364)
**Verdict: CONTRADICTED (stale number).**

**Evidence.** `blood map --sig` (the method §0 names as authoritative) →
**364** `pub fn temporalio.client.*`.

**Work missing:** none. Docs-only.

---

### C6 — `docs/API-AUDIT.md:567`: "65 `pub struct` + 24 `pub enum` (89 total)" (the tree says 80 + 28 = 108)

**Verdict: CONTRADICTED (stale number).**

**Evidence.**

```sh
blood map --sig | rg -c 'pub struct temporalio\.client'   # -> 80
blood map --sig | rg -c 'pub enum temporalio\.client'     # -> 28
```

**Work missing:** none. Docs-only.

---

### C7 — `docs/API-AUDIT.md:52-53`: the public-item counts 425 / 208 (the tree says 472 / 193)

**Claim.** §0.1's "what the refresh changed" table gives "our `temporalio.client` public
items | 216 | **425**" and "our `temporalio.common` public items | 85 | **208**", both dated
`a37658e` (2027-01-01).

**Verdict: CONTRADICTED as a *current* number, but the row is explicitly a dated snapshot —
so this is drift-of-record, not a false claim.** Flagged because §0 calls `blood map --sig`
"the authoritative public namespace surface", and a reader will take the table as current.

**Evidence.** `blood map --sig | rg -c 'pub (struct|enum|fn) temporalio\.client'` → **472**;
`… temporalio\.common` → **193**.

**Work missing:** none. Docs-only.

---

### C8 — `docs/COUNTS.md:89` (the 30-table total row): "339 rows — 270 matched, 55 different"

**Claim.** COUNTS.md's status-table block has a 31-row body and a total row that says
"**Total (30 tables, 339 rows)** | **270** | **55** | **13** | **1**".

**Verdict: CONTRADICTED (the table's own cells do not sum to its total row — an internal
arithmetic contradiction).**

**Evidence.** Summing the 31 data rows of that table: **378 rows / 308 matched / 57
different / 13 deferred**. The total row says **339 / 270 / 55 / 13 / 1**. The difference is
exactly the **40-row reconstructed Lane 1 table** (38 matched + 2 different) that the prose
at `docs/COUNTS.md:19-21` says is *"counted on its own line and in its own total so it never
contaminates the contemporaneous total"* — but its row **is** in the 30-table body, so it
**does** contaminate the sum.

**Work missing:** none in code. The totals are wrong; the underlying rows are real.
**Docs-only, and `docs/COUNTS.md` is a sibling lane's file — not edited here.**

---

### C9 — `docs/CLONE-MAP.md:2757`: "### Parity — the 55 ported tests" (the table has 63 rows)

**Verdict: CONTRADICTED (stale heading count — the work is real).**

**Evidence.** The table under that heading has **63** rows numbered 1–59 **plus** rows
`41a`–`41d` (one upstream test split into four legs). All 63 carry a verdict
(48 matched + 15 different). The heading was accurate at commit `6d89862` ("55 client-crate
unit tests", which added rows to 55) and was never updated when later lanes appended rows
56–59 and the `41a`–`41d` split.

**Work missing:** none. Docs-only. (Note: `docs/COUNTS.md` counts this table as
"M6 Lane 5 client unit tests | 48 | 15 | 0 | 0" — 63 rows, which **agrees** with the table
and disagrees with the heading. The heading is the odd one out.)

---

## 3. The confirmed claims (34)

The sweep is only useful if it also says what is **true**, so a reader knows the sweep
ran. Grouped by what was checked:

| claim | location | verdict | evidence |
|---|---|---|---|
| the 4 Lane 7 replay legs are LANDED (`rd_gold_histories`, `RdFanoutWorkflow`, `history_feeder_streams_until_dropped`, `WM_DISABLE_WORKFLOW_TASK_CHUNKING`) | `CLONE-MAP.md:2587,2588,2590,2595` | **confirmed ×4** | `packages/core/replay_tests.blood:1637,483,2274`; `packages/core/workflow_machines.blood:655` |
| the 5 gap-fixes-4 `LANDED` rows | `CLONE-MAP.md:4975,4980,4985,4988,4993` | **confirmed ×5** | `packages/core/gap_wft_limits_tests.blood`, `gap_cache_cap_tests.blood`, `gap_hung_rpc_tests.blood`, `eager_activities_tests.blood`, `gap_wft_heartbeat_tests.blood` — all present, with the named seams (`GrpcCaller.Parked` at `test_help.blood:1131`) |
| the `LANDED partial` query-eviction row | `CLONE-MAP.md:4984` | **confirmed** | `packages/core/core_tests_query_stream.blood` present; the note's own caveats (cache 0, shutdown flag) are stated as caveats, not claims |
| `mock-streaming` legacy-query + buffered-query rows | `CLONE-MAP.md:4981,4983` | **confirmed ×2** | `packages/core/core_tests_query_stream.blood` |
| the `StartHeartbeatTimeout` LA-heartbeat row | `CLONE-MAP.md:4996` | **confirmed** | `packages/core/local_activities.blood:31-33`; `packages/core/activity_heartbeat.blood` |
| the "core's query path is LANDED" | `CLONE-MAP.md:4139` | **confirmed** | `packages/core/workflows.blood:525` `has_non_legacy_query_response`; the query-response path at `:1852-1890` (the doc's `worker_client.query_responses` is a *field*, `worker_client.blood:261` — a naming imprecision, not a missing thing) |
| the "core's update machine is LANDED" | `CLONE-MAP.md:4140` | **confirmed** | `packages/core/machines.blood:819` `UPDATE_TRANSITIONS`; `packages/core/update_machine.blood` |
| the "core's patch machine + lookahead are LANDED" | `CLONE-MAP.md:4142` | **confirmed** | `packages/core/machines.blood:745` `PATCH_TRANSITIONS`; `packages/core/patch_machine.blood` |
| the "core machines are LANDED: the external-resolve machines + `child_workflow_machine`" | `CLONE-MAP.md:4143` | **confirmed** | `packages/core/machines.blood:655,671,685`; `packages/core/child_workflow_machine.blood` |
| the "core's cancellation machinery is LANDED" (the timer cancel path) | `CLONE-MAP.md:4141` | **confirmed** | `packages/core/timer_machine.blood` + `packages/core/machines.blood:602` `TIMER_TRANSITIONS` |
| "**No parity row claims a test that never landed.**" | `API-AUDIT.md:797` | **confirmed** | re-ran the check: **341** parity rows carry an "ours" cell, 10 are deferred (dash), **0** reference a name that is not declared in the tree |
| "all 15 of their methods present" on `WorkflowHandle` | `API-AUDIT.md:300` | **confirmed** | upstream `crates/client/src/workflow_handle.rs` impl@440 (`run_id`) + impl@600 (`cancel`, `client`, `describe`, `fetch_history`, `get_result`, `info`, `new`, `terminate`) — **all present**; ours has 16 (adds `signal`, `query`, `start_update`, `execute_update`, `get_update_handle`, `get_result_raw`, `fetch_history_for_run`) |
| "**all 15 of their methods present**" → `WorkflowExecutionDescription` 17 accessors | `API-AUDIT.md:304` | **confirmed** | `packages/client/workflow_status.blood` + `workflow_handle.blood` carry `id`, `run_id`, `workflow_type`, `status`, `start_time`, `execution_time`, `close_time`, `task_queue`, `history_length`, `memo`, `parent_id`, `parent_run_id`, `search_attributes`, `static_summary`, `static_details`, `raw`, `into_raw` + the port's `memo_view` |
| "`payload_limits.rs` is the one module ported in full, 4/4" | `API-AUDIT.md:552` | **confirmed** | `packages/common/` payload-limit surface present; the "one module" qualifier is honest |
| "`PollerBehavior` and `PollScaler` are ported in full" | `CLONE-MAP.md:253` | **confirmed** | `packages/core/pollers.blood:130` (`PollerBehavior`), the `PollScaler` variants, and the two named tables as tests (`packages/core/pollers_tests.blood:445,512`) |
| "the gold/fanout/chunking/history_info family is DONE at the core level" | `CLONE-MAP.md:3178` | **confirmed** | same four legs as row 1 above |
| "the 12 `replay.rs` legs stay deferred, but their named blocker is GONE" | `CLONE-MAP.md:4117` | **confirmed** | the blocker named (the fake-sdk harness + timer lang support) landed in stage 4/5 (`packages/sdk/fake_sdk.blood`); the 12 legs are still not ported, which the row states |
| "the timer blocker is GONE" | `CLONE-MAP.md:4144` | **confirmed** | `packages/sdk/timer_tests.blood` present |
| "timers DONE in stage 1" | `CLONE-MAP.md:4156` | **confirmed** | `packages/sdk/timer_tests.blood`; the lang timer surface is in `packages/sdk/workflows.blood` |
| "`TimerResult` DONE in stage 1" | `CLONE-MAP.md:4162` | **confirmed** | `packages/sdk/workflows.blood` carries the `TimerResult` variants |
| "the `operation_id`→`operation_token` rename is DONE" | `CLONE-MAP.md:325` | **confirmed** | `packages/common/failure.blood:680` `NexusOperationFailureError.operation_token`; the field is `operation_token` throughout (`packages/common/failure_tests.blood:173,334`) |
| "the DataConverter seam landed" / "**DONE 2027-01-01**" | `CLONE-MAP.md:298`, `API-AUDIT.md:628` | **confirmed ×2** | `packages/common/data_converter.blood` present |
| "the surface-hardening fixes are being landed" / "log is complete" | `CLONE-MAP.md:290` | **confirmed** | the §"Surface hardening landed" section's items are present (`get_result_raw` / `get_result_json` on `WorkflowHandle`, `memo_view` on `WorkflowExecutionDescription`) |
| "an activation that carries neither is completed with ZERO commands" | `CLONE-MAP.md:3958`, `API-AUDIT.md:689` | **confirmed ×2** | `packages/core/live_job_helpers.blood` — the eight `live_find_*` helpers + `live_job_summary` + `LIVE_JOB_POLL_BUDGET` are all there |
| "Proven by SIX CONSECUTIVE full `TEMPORAL_LIVE=1 blood test packages/core` runs with 0 failures" | `API-AUDIT.md:691` | **confirmed — re-run today** | ran it **six times** just now: `picked=515 executed=397 passed=515 failed=0 skipped=0` every time |
| the `envconfig` landing | `CLONE-MAP.md:85` | **confirmed** | `packages/client/envconfig.blood` (18 `pub fn`) |
| "the DataConverter seam landed" | `CLONE-MAP.md:298` | **confirmed** | `packages/common/data_converter.blood` |
| "the core's `WorkerOptionsBuilder` builder surface" rows | `CLONE-MAP.md:4329-4341` | **confirmed** | `packages/core/tuner.blood`, `packages/sdk/worker.blood:75,178` (`graceful_shutdown_period`), `packages/core/abstractions.blood:100` (`ResourceBased`) |
| the 9 "formerly-unmarked" tables' 73 rows | `COUNTS.md:157-170` | **confirmed** | each of the 9 tables now carries a `status` column; the 73 rows are 59 matched / 13 different / 1 deferred, matching the table |
| COUNTS.md §7.3's per-lane roll-up | `API-AUDIT.md:721-736` | **confirmed** | every lane's `matched + different + deferred-in-table` equals its `parity items`, and the totals are 208 / 155 / 45 / 8 / 80 — internally consistent |
| COUNTS.md's "40 tables, 452 rows — 367 matched · 70 different · 14 deferred · 1 unclassified" | `COUNTS.md:174` | **confirmed as a sum of the 40 named tables** | the 40 table rows sum to **451** (367 + 70 + 14); +1 unclassified = **452**. The headline is right; it is the **30-table sub-total** inside the same doc that is wrong (C8) |
| "17 machines … **214 transitions**" | `core-evaluation.md:158` | **confirmed** | parsing the 17 upstream `fsm!` blocks gives **214** legs (212 live, 2 in the commented-out `cancel_nexus_op`) |
| the 8 "the N ported" headings that match their table | `CLONE-MAP.md:2175,2325,2570,2657,2923,3101,3233,3433` | **confirmed ×8** | 21/21, 16/16, 8/8, 11/11, 25/25, 8/8, 17/17, 10/10 — every heading's count equals its table's row count (the 9th, `:2757`, is C9) |
| "the `child_and_nexus` child half is **LANDED (stage 3)** — the child tokens/cancels" | `CLONE-MAP.md:5165` | **confirmed** | upstream's leg is `child_and_nexus_tokens_remain_active_after_start` (`crates/workflow/src/workflow_context.rs:4494`); ours carries `ChildWorkflowOptions.cancellation_token` (`packages/sdk/workflows.blood:301-302`, with the `.None`-inherits-the-root comment) and tests the cancel path (`packages/sdk/command_surface_tests.blood:445` "an already-cancelled token cancels the child and signal commands at once"). The upstream leg has **no same-named port**, so the claim rests on the surface + the neighbouring cancel leg, not on a name match. |
| the CLONE-MAP's own machine inventory | — | **confirmed** | see `docs/MACHINE-INV.md`: 15 of our 15 tables match upstream leg for leg in both directions |

*(The table lists the distinct claim families with their multiplicities; the full 45-site
list is reproducible from the grep in §5.)*

## 4. The two unverifiable claims

| claim | location | why it cannot be settled mechanically |
|---|---|---|
| "the 20 `SkipOutstanding` legs … all 20 legs are in the tree" | `API-AUDIT.md:790-796` | the row is a **grouping row** ("same names"), not a list of 20 names. The 20 upstream names are in `crates/sdk-core/src/core_tests/workflow_tasks.rs`; the port's names are `wt_*_cancellation_*` / `wt_*_timeout` / `wt_*_repro`. Mapping the 20 to the port's names needs a lane owner's eye, not a grep. `docs/API-AUDIT.md` §7.8 item 1 leaves this open. |
| "the reconstructed Lane 1 table — 40 rows over 38 upstream tests" | `API-AUDIT.md:847`, `COUNTS.md:174` | the table was **reconstructed** from the merge's commits and the CLONE-MAP prose, not from a fresh upstream diff. `docs/COUNTS.md` says so explicitly. Its verdicts are inherited, not re-derived — unverifiable by construction. |

---

## 5. The sweep, reproducibly

```sh
# the claim vocabulary
rg -n -i '\bLANDED\b|\bDONE\b|no blocker|fully ported|ported in full|all by name|the [0-9]+ ported|is complete|\bGONE\b' \
   docs/CLONE-MAP.md docs/API-AUDIT.md

# the machine inventory (docs/MACHINE-INV.md §4)
rg -c 'pub const [A-Z_]+_TRANSITIONS' packages/core/machines.blood     # -> 15
rg -c 'covered_transition\(' packages/core/machines.blood              # -> 170  (169 rows + 1 fn definition)

# the RPC surface
git grep -h -o 'rpc: "[A-Za-z0-9]\+"' -- 'packages/client/*.blood' ':!*_tests.blood' | sort -u | wc -l   # -> 28

# the public surface (API-AUDIT §0's own method)
blood map --sig | rg -c 'pub struct temporalio\.client'   # -> 80
blood map --sig | rg -c 'pub enum temporalio\.client'     # -> 28
blood map --sig | rg -c 'pub fn temporalio\.client'       # -> 364

# the suite
blood test                       # -> picked=1037 executed=748 passed=991 skipped=46
TEMPORAL_LIVE=1 blood test       # -> picked=1037 executed=736 passed=1032 skipped=5
```

---

## 6. Cross-doc consistency — the headline numbers, doc by doc

Every number below was re-derived on `main` @ `15099f5` (the rebased base). **Drift is
flagged, not fixed** —
`README.md`, `docs/COUNTS.md`, `docs/POLISH.md` and `docs/NEXUS-SCOPE.md` are other lanes'
files, and this lane's remit is docs it owns plus append-only corrections.

### 6a. Test counts

| doc | number asserted | reproduces? | command | drift |
|---|---|---|---|---|
| `README.md:20` | offline: **991 passed**, 46 skipped, 0 failed (**1037 declared**) | **YES** (as of PR #82) | `blood test` → `picked=1037 executed=748 passed=991 skipped=46` | none — PR #82 re-measured the README's own numbers |
| `README.md:21` | live: **1032 passed**, 5 skipped, 0 failed | **YES** (as of PR #82) | `TEMPORAL_LIVE=1 blood test` → `passed=1032 skipped=5` | none |
| `docs/COUNTS.md:308` | 880 passed, 44 skipped, **924** executed | **NO** | `blood test` → 991 / 46 / 1037 | **+111 passed, +2 skipped, +113 declarations.** The doc says this figure is "the `51d0245` figure" — it is a dated snapshot, and it says so. |
| `docs/COUNTS.md:426` | "924 declarations" at HEAD | **NO** | `git grep -c '^test "' -- '*.blood'` → **1037** | **+113.** Same "at HEAD" framing problem — the block was written when HEAD *was* `51d0245`. |
| `docs/COUNTS.md:391` | "48 `std.test.skip` call sites … 44 skipped tests" | **NO** | `rg -c 'std.test.skip' --glob '*.blood'` → **50 sites** | **+2 sites** (the skips are 46 today). |
| `docs/CLONE-MAP.md:5000` | "880 pass offline, up from 858 at `c77fd7b`" | **NO** | 991 today | dated snapshot, self-labelled. |
| `docs/API-AUDIT.md:60` | offline tests 758 → **761** | **NO** | 991 today | dated snapshot, self-labelled (`a37658e`). |

### 6b. RPC counts

| doc | number asserted | reproduces? | command | drift |
|---|---|---|---|---|
| `README.md:22` | **28** of 123 `WorkflowService` | **YES** | `git grep -h -o 'rpc: …' … \| sort -u \| wc -l` → 28 | none |
| `docs/API-AUDIT.md:98,103` | **27** of 123 (11.2 % / 22.0 %) | **NO** | 28 (11.6 % / 22.8 %) | **+1** — see C4 |
| `docs/API-AUDIT.md:55` | ported RPCs **27 / 241** | **NO** | 28 / 241 | **+1** — see C4 |
| `docs/API-AUDIT.md:569,591` | gRPC RPCs 241 → **27** (11.2 %) | **NO** | 28 (11.6 %) | **+1** — see C4 |
| `docs/API-AUDIT.md:1000` | the upstream total is **243** | **NO** | real declarations **239** + 2 health = **241**; `grep -c "rpc "` says 243 only because 4 comment lines in the testservice proto contain the text | the correction points at the wrong number |
| `docs/API-AUDIT.md:76,80` | their total **1138** (+246) | **YES** (upstream) | — | none |

### 6c. Machine counts

| doc | number asserted | reproduces? | command | drift |
|---|---|---|---|---|
| `README.md:23` | **15** tables · **170** coverage rows | **tables YES, rows NO** | `rg -c 'pub const …_TRANSITIONS'` → 15; the true row count is **169** | **+1** — `rg -c` counts the `pub fn covered_transition` definition at `machines.blood:569`. PR #82 re-measured this row and kept the artefact. |
| `README.md:36` | "the 14 task machines" | **NO** | 15 tables | **+1** — the row was not updated by PR #82, which added the 15th table |
| `docs/core-evaluation.md:158` | 17 machines, **214 transitions** | **YES** | upstream `fsm!` leg count → 214 (212 live) | none |
| `docs/NEXUS-SCOPE.md:12` | core Nexus surface = **2 machines** | **NO** | `:95-98` and `:506` of the same doc say **one** | **+1** — doc-internal contradiction |
| `docs/CLONE-MAP.md:4146` | "the nexus machines" are LANDED | **NO** | no Nexus machine exists | see C2 |
| `docs/MACHINE-INV.md` (this lane) | 15 tables / 169 rows, 1 missing (Nexus) | **YES** | §4 of that doc | none |

### 6d. Parity row totals

| doc | number asserted | reproduces? | command | drift |
|---|---|---|---|---|
| `docs/COUNTS.md:89` | 30 tables, **339 rows** — 270 / 55 / 13 / 1 | **NO** | the 31 body rows sum to **378 / 308 / 57 / 13** | **+39 rows / +38 matched / +2 different** — the reconstructed Lane 1 table is inside the "30" (see C8) |
| `docs/COUNTS.md:174` | 40 tables, **452 rows** — 367 / 70 / 14 / 1 | **YES** | the 40 named tables sum to 451; +1 unclassified = 452 | none |
| `docs/COUNTS.md:157-170` | the 9 formerly-unmarked tables: 73 rows — 59 / 13 / 1 | **YES** | each table's rows carry a verdict | none |
| `docs/API-AUDIT.md:700` | 248 raw rows → 208 distinct, 40 removed | **partly** | the 40 removed are Lane 5's 63 rows + Lane 5b's 25 = 88 raw for 50 items (38 removed) + 2 genuine repeats — the stated split (leg-splitting vs same-item) holds | the *arithmetic* of the split is not re-derivable from the doc alone |
| `docs/API-AUDIT.md:721-736` | per-lane roll-up: 208 items — 155 / 45 / 8 / 80 | **YES** | every lane's `m + d + dt` equals its item count | none |
| `docs/API-AUDIT.md:787-789` | 246 parity rows checked, 245 resolved, 10 deferred, 1 unmatched | **NO** | re-running the check over today's tables: **341** rows with an "ours" cell, 10 deferred, **0** unresolved | **+95 rows**; the "1 unmatched" is now 0 — the doc itself says these counts "are NOT recomputed" |
| `docs/CLONE-MAP.md:2757` | "the 55 ported tests" | **NO** | the table has 63 rows | **+8** (see C9) |

### 6e. PR counts

| doc | number asserted | reproduces? | command | drift |
|---|---|---|---|---|
| `docs/COUNTS.md:447-449` | `ecfcc1b` → **67**; `51d0245` → **70**; `9536927` → **72** merged | **YES (historical)** | `gh pr list --state all` at those commits | none — these are per-tree figures, correctly labelled |
| `docs/COUNTS.md:457` | "73 PRs, 72 merged, 1 closed-unmerged" | **NO (as a current count)** | `gh pr list --state all --limit 100 --json number,state,mergedAt` → **80 PRs, 79 merged, 1 closed (#16)** | **+7 PRs** — the *structure* (exactly one unmerged, #16) still holds; only the total is behind |
| `docs/API-AUDIT.md:854` | "71 PRs, 70 merged" | **NO (as a current count)** | same as above | **+9** — same shape |
| `docs/CLONE-MAP.md:4988` | "PR #70, `d15798b`" | **YES** | `git log --oneline` finds `d15798b` | none |

### 6f. The one class of drift that is *not* drift

Three numbers in `docs/API-AUDIT.md` are **explicitly dated snapshots** (§0.1 "What the
refresh changed" — "2027-01-01 (`a37658e`)"), and `docs/COUNTS.md:316` says outright that
the 880/44/924 figures "are the `51d0245` figure" while the older 858/43/901 numbers are
"left in place". **Those are not overstatements** — they are a deliberate practice of
keeping history. They are listed here only so a reader knows which numbers are anchored to
a commit and which are meant to be current.

The drift that matters is the drift in numbers that read as **current**: the README's
status table (its own `how` column does not reproduce its own numbers), `docs/API-AUDIT.md`
§3.1's RPC table (contradicted by §7.8 of the same document), `docs/COUNTS.md`'s 30-table
sub-total (contradicted by its own rows), and the `docs/CLONE-MAP.md:2757` heading.

---

## 7. Correction entries added to `docs/CLONE-MAP.md`

Appended at the end of the file, dated 2027-01-01, in the PR #80 pattern (a new dated
entry that points at the line it corrects; no existing prose was rewritten). The entry for
**C2** is *not* duplicated — PR #80 already carries it at `:5415`, and this pass adds the
missing *scope* note (the machine is 43 upstream legs and it is a 5-lane core slice) and the
pointer to `docs/MACHINE-INV.md`.

See the tail of `docs/CLONE-MAP.md` for the entry itself.

---

## 8. What this pass did **not** do

- **No code was touched.** No status was flipped. No parity row was re-marked.
- **No sibling-lane file was edited** — `README.md`, `docs/COUNTS.md`, `docs/POLISH.md` and
  `docs/NEXUS-SCOPE.md` are off-limits to this lane. Their drift is **flagged here with the
  exact command**, so their owners can fix it in one step.
- **No claim was re-derived from a fresh upstream diff** where the doc itself says the
  verdict was inherited (the reconstructed Lane 1 table, the 9 formerly-unmarked tables).
  Those stay *unverifiable*, as they were.
- **The Nexus size was not re-estimated.** `docs/NEXUS-SCOPE.md` owns that; this pass only
  recorded that its executive summary contradicts its own §1a.

---

## 9. Absence claims must be searched by scenario, not by our strings (2027-01-01)

The counterpart-harvest lane swept the docs for claims of **absence** ("no upstream", "no
counterpart", "port-only", "no dedicated test"). **Three of the ones it examined were FALSE** — all
three failed the same way: the search used the **port's own strings** (the API name, the result
value, the test name) instead of the **scenario** (the observable, the state transition, the RPC,
the assertion). A null from a *string* search is not evidence of absence; only a null from a
*scenario* search is.

1. **fake-sdk row 26** (PR #96) — "there is NO upstream leg at all". FAIL `rg "parent saw child says hi" ~/Projects/sdk-rust` (no hits — the port's own result value). PASS `rg -n 'start_child_workflow|started\.result' …/workflow_tests/child_workflows.rs` → `child_workflow_happy_path` @88.
2. **stage 1 row 3, `workflow_time()`** — "(no dedicated test)". FAIL `rg -n 'fn workflow_time' ~/Projects/sdk-rust` → only the *definitions* (`workflow_context.rs:551,1852,2561`), no test. PASS `rg -n 'activation\.timestamp' …/sdk-core/{src/core_tests,tests}` → `core_tests/workers.rs:118,191` (the port has both: `core_tests_workers.blood:954,1068`) and `local_activities.rs:3106,3132,3160` (**not ported — a fresh gap**).
3. **L0-j `local_activity_marker_records_activation_index`** — "not one of their names". FAIL `rg 'local_activity_marker_records_activation_index' ~/Projects/sdk-rust` (no hits — the PORT's test name). PASS `rg -n 'activation_index' …/sdk-core/src` → `managed_run.rs::each_local_activity_marker_records_its_position` @3275 (already deferred at `CLONE-MAP.md:2622`).

**The rule.** Before filing an absence claim, run **≥1 search in the upstream's own vocabulary**
(their type names, event types, field names, test names) and record the query next to the claim. A
search by OUR strings yields a hypothesis, not a finding; **a `null` is only credible if the query
is visible.** To re-enumerate the claims (a one-liner beats a script — the vocabulary drifts):
```sh
rg -n -i -e 'no upstream' -e 'no counterpart' -e 'port-only' -e 'no dedicated' -e 'not in their suite' \
   -e 'upstream has no' -e 'no such test' -e 'does not exist upstream' -e 'their suite lacks' docs/
```

---

## 9a. Resolving a CLONE-MAP conflict: union is for prose, dedupe is for table rows (2027-01-02)

**The drift flag, banked from the gatekeeper's discovery at the #114 merge.** When two lanes
touch the same CLONE-MAP section, git hands back a conflict and the tempting resolution is
**union** — take both sides. **Union is correct for prose and wrong for table rows.** A
markdown table's rows are *counted*: `tools/count-parity.py` reads every body row of every
status table and tallies its verdict. Unioning two versions of the same table therefore
**duplicates the rows**, and a duplicated row is counted twice — so the roll-up inflates
without any human adding a test.

At the #114 gate this produced a **phantom +4 rows** (615 against a real 611) before
`tools/count-parity.py --totals` exposed it. The fix was a separate commit
(`52103de` — "Dedupe the ledger rows my union merge duplicated; re-measure (611 rows,
21 deferred — the +4 was my merge artifact)").

**The rule.**

- **Union resolves append-only prose.** Two lanes each adding a dated divergence entry, a
  paragraph, a bullet — both belong; take both.
- **Dedupe by key resolves table rows.** A table row is identified by its **key** (the
  upstream leg's name, usually the first cell). Two versions of the same key are **one row**,
  and the *later* verdict is the one that counts — because the later lane re-read the ledger
  and knows more. Take the row with the newer verdict and the newer "blocked on" text; drop
  the duplicate. **Never keep both.**
- **Re-measure `--totals` after ANY conflict inside a table.** The conflict marker is not the
  signal; the *count* is. `python3 tools/count-parity.py --totals` before and after is the
  whole check, and it takes a second.

**Why this belongs next to §9.** §9's rule is "a null is only credible if the query is
visible" — a conflict resolution is the same class of silent edit. A union merge is a
**null-shaped edit**: it produces no conflict marker, no warning, no test failure — it just
adds rows to a table that a tool counts. The one thing that catches it is a tool, and the
tool has to be *run*. **A count that a tool owns can still drift if the tool is not re-run
after a merge** — which is the same failure as a hand-tallied number, wearing a gate's
clothes.

---

## 9b. A roll-up is only as honest as its unit (2027-01-02)

**The drift flag, banked from PR #117.** `tools/count-parity.py` counted every
status table's rows as if they measured the same thing. For ~110 PRs they did:
each row was one upstream test leg. PR #117 added a table whose 21 rows are
public API type names (`| upstream name | status |`, CLONE-MAP §"The ledger —
every remaining name (21 of 89)" — `CoreMeter`, `CustomMetricAttributes`, …),
every cell `deferred — …`. Legitimate bookkeeping. The roll-up then read
**42 deferred** where 21 are legs and 21 are names, and the row total grew by
21 (**632 = 611 leg rows + 21 name rows**) without any behavior being newly
deferred.

The document already said rows are sums of rows, not unique upstream tests.
That caveat covers a leg cited twice. It does not cover a **mixed unit**. A
reviewer who asks why `deferred` doubled deserves a number, not a paragraph.

**The rule.** A roll-up is only as honest as its unit.

- Classify each table by its header, not by assuming every row is a leg.
  `their leg` / `their test` / `leg` (and a `#` index plus one of those) are
  legs. `upstream name` is names. A header that matches neither pattern is
  listed and not counted as legs. A bare `#` with no unit word defaults to
  leg and is listed, not silently bucketed.
- Report both units. The two aggregate lines stay, so a quoted total does not
  silently change meaning; the per-unit lines are what the number actually is.
- The gate has to fail when the sub-counts are wrong even though their sum is
  right. That is the exact failure a mixed-unit table hides, and it is the
  failure a sum-only check cannot see.
- Do not "fix" the ledger to make the roll-up neat. PR #117's rows are fine.
  The roll-up was the problem.

`tools/count-parity.py --totals` prints the split; `--check` requires the
per-unit lines; `--self-test` proves the sum-preserving swap goes red.


---

## 10. The absence-claim sweep, classified (2027-01-01)

**The population.** The one-liner above returns **59 hits** in the docs at this commit
(`CLONE-MAP.md` 16 · `API-AUDIT.md` 21 · `COUNTS.md` 13 · `LEDGER-AUDIT.md` 7 · `MACHINE-INV.md` 1 ·
`POLISH.md` 1). **They are not 59 claims.** Filtering out the *definitional* hits (the status
vocabulary at `API-AUDIT.md:67`; the phrase "no upstream counterpart" at `POLISH.md:34` used as an
instruction, not a claim), the *restatements* of a claim already corrected in §9, and the *port-side*
phrases ("not ported", "no production counterpart", "has no lang-side oracle leg" — those are **our**
gaps, and a port gap is never evidence about upstream), leaves **9 distinct absence claims about
upstream**. They classify as:

| # | the claim | location | verdict | the search that settles it |
|---|---|---|---|---|
| 1 | "there is NO upstream leg at all" (stage 3 fake-sdk row 26) | `COUNTS.md:1189`, `CLONE-MAP.md:4774` → **re-pointed, see note** | **FALSE** (already fixed by PR #96) | `rg -n 'start_child_workflow\|started\.result' …/child_workflows.rs` → `child_workflow_happy_path` @88 |
| 2 | "`workflow_context.rs`'s `workflow_time()` API (no dedicated test)" | `CLONE-MAP.md:4239` → **re-pointed, see note** | **FALSE** — fixed 2027-01-02 | `rg -n 'activation\.timestamp' …/sdk-core/{src/core_tests,tests}` → `core_tests/workers.rs:118,191` + `local_activities.rs:3106,3132,3160` |
| 3 | "`local_activity_marker_records_activation_index` … not one of their names" (a port-only test) | `CLONE-MAP.md:3419`, `API-AUDIT.md:1699` → **re-pointed, see note** | **FALSE** — fixed 2027-01-02 | `rg -n 'activation_index' …/sdk-core/src` → `managed_run.rs::each_local_activity_marker_records_its_position` @3275 |
| 4 | "The stage-6 context/options API (no dedicated legs — exercised by the above)" | `CLONE-MAP.md:5705` → **re-pointed, see note** | **FALSE** — fixed 2027-01-01 | `rg -n 'upsert_memo_with_options\|patched_with_options' …/event_groups.rs` → `event_groups_cancel_external_upsert_and_patch_commands` @1222 |
| 5 | "the CORE machine family is matched in `packages/core/event_groups_tests.blood`" (the remaining `event_groups.rs` legs) | `CLONE-MAP.md:5651` → **re-pointed, see note** | **FALSE** — fixed 2027-01-01; it contradicted the M3 note **in the same section** | `rg -n '^test "' packages/core/event_groups_tests.blood` → 5 declarations, none of them the SDK integ labels/scopes/aggregation/codec legs |
| 6 | "the lane brief named `crates/sdk-core/src/core_tests/local_activity.rs` … **That file does not exist upstream.**" | `CLONE-MAP.md:3868` → **re-pointed, see note** | **CONFIRMED** | `ls ~/Projects/sdk-rust/crates/sdk-core/src/core_tests/` → `local_activity_workflow_task.rs` + `local_activity_eviction.rs`; `find … -name 'local_activity*.rs'` → no `local_activity.rs`. A **file-path** claim, so the scenario rule does not apply — and it holds. |
| 7 | "**Added (no counterpart):** `max_incoming_grpc_bytes`, `max_outgoing_grpc_bytes`, `queue_max_messages`, `queue_max_bytes`, `allow_private_ips`" | `API-AUDIT.md:817`, `:984` → **re-pointed, see note** | **CONFIRMED** | `rg -n 'max_incoming_grpc_bytes\|max_outgoing_grpc_bytes\|queue_max_messages\|queue_max_bytes\|allow_private_ips' ~/Projects/sdk-rust/crates` → **no hits**. These are the port's *own* additions; upstream genuinely has no counterpart. |
| 8 | "`WorkflowStartOptions.memo: Option<Vec<MemoField>>` + `MemoField` … new type with no upstream counterpart" | `API-AUDIT.md:984` → **re-pointed, see note** | **CONFIRMED** | `rg -n 'struct MemoField' ~/Projects/sdk-rust/crates` → no hits; upstream has `MemoValue`/`MemoValues` (`common-wasm/src/memo.rs:112,138`) and `WorkflowStartOptions.memo: Option<MemoValues>` (`client/src/options_structs.rs:556`) — which the row already says. |
| 9 | "Upstream's `crates/sdk-core/src/` carries surfaces with no counterpart in our `packages/core/`" (the Nexus machine, `worker/nexus.rs`, `resource_based.rs`, `ephemeral_server/`) | `API-AUDIT.md:1187-1194`, `LEDGER-AUDIT.md:164` → **re-pointed, see note** | **CONFIRMED** | `ls` each of the four upstream paths → all four exist; the port has none (`ls packages/core/ \| rg -i nexus` → empty). The Nexus half is a **scope** decision (`docs/NEXUS-SCOPE.md`), not an oversight. |

> **The "location" column was re-pointed on 2027-01-02 (audit #5).** Every line number in
> it was stale — the CLONE-MAP and the API-AUDIT have grown since 2027-01-02, so the
> pointers no longer named the lines they were written for. The **verdicts do not move**
> (all nine were re-checked at `13aecb6` and every one still holds); only the pointers
> are restated, each re-derived by searching the cited phrase with `rg -n`. The lesson
> is the one this document already teaches: **a `file:line` pointer is a snapshot of a
> moving file.** A claim whose *location* is the evidence needs the location re-derived
> at the same moment the claim is verified — otherwise the pointer rots silently and
> the claim reads as unverified.

**No verdict moved, so no number moved.** Claims 2, 3, 4 and 5 are **annotation** corrections: the
rows they annotate keep their verdicts (`matched` / `different` / `different`). The **port-only
category is empty** — it had one member (claim 3) and that member was a false absence. The counts
are therefore unchanged from `origin/main` (53 tables / 515 rows contemporaneous; 54 / 555
inclusive), and `docs/COUNTS.md`'s canonical lines are untouched.

**Two NEW gaps the sweep found** (neither is a missing work item the docs disclosed):

- `crates/sdk-core/tests/integ_tests/workflow_tests/local_activities.rs::legacy_query_must_not_execute_local_activity`
  @3026 (4 rstest cases) — asserts the activation's timestamp is the **history's** last-event time
  and that it survives a legacy-query activation. **Ported nowhere, in no deferred list.** Named in
  `CLONE-MAP.md`'s stage-1 divergences (2027-01-01).
  **RESOLVED 2027-01-02** — the leg has **landed**:
  `packages/core/legacy_query_la_tests.blood:189` `test "legacy_query_must_not_execute_local_activity"`
  (the leg by name); the parity row is `matched` (`CLONE-MAP.md` §"The integ-sweep tail").
  *Re-verified by audit #5 on 2027-01-02 at `13aecb6` — the "Ported nowhere" line above was
  a stale absence claim.*
- `crates/sdk-core/tests/integ_tests/workflow_tests/event_groups.rs::event_groups_cancel_external_upsert_and_patch_commands`
  @1222 — the one upstream leg that exercises the whole stage-6 context/options surface. Named as
  the follow-up in `CLONE-MAP.md`'s stage-6 section (2027-01-01).
  **STILL A GAP** — re-verified by audit #5 on 2027-01-02 at `13aecb6`: no port-side test
  carries that name (`rg -n 'event_groups_cancel_external_upsert_and_patch_commands' packages/`
  → no hits).

**UNDECIDABLE from the docs alone — one item.** `API-AUDIT.md:619` ("ours has
`NexusOperationFailureError.operation_id`, upstream has `operation_token()` … upstream has no
`operation_id`"). The **absence half** is confirmed (`rg -n 'operation_id\|operation_token'
~/Projects/sdk-rust/crates/common-wasm/src/error.rs` → the struct `NexusOperationFailureError`
@1032 has only `failure` + `cause`; `operation_token()` @1103 reads it out of the *retained proto*),
but the **row itself is stale**: the port's `NexusOperationFailureError` (`packages/common/failure.blood:107`)
has a `detail` field and an `operation_token()` **method** (:680) — it has no `operation_id` field
at all. The row describes a pre-rename state (the rename landed; `LEDGER-AUDIT.md` §3 confirms it).
This is a **stale row**, not an absence error, and it belongs to the API-AUDIT's owner, not to this
lane — flagged here, **not edited**.


---

## 11. Audit 2027-01-02 — the six-landings drift (`main` @ `13aecb6`, re-measured at `bc1b8b8`)

**Run 2027-01-02 on `origin/main` @ `13aecb6`, branch `feat/audit-5`, Blood 0.0.28.
Re-measured the same day at `bc1b8b8` after #113 and #114 landed** (see §11.8).

The four prior audits (PRs #84 / #92 / #94 / #96) corrected 9 contradicted claims, 4 false
absence claims and 7 stale blockers. Since #106 the repo took **six** landings —
#107 (the sticky-cache-miss leg fix), #109 (`feat/wft-order` — the `workflow_failure_errors`
**set**), #110 (`feat/client-rpc-surface` — the RPC widening), #111 (`feat/live-load` — the
three-denominator RPC framing), #112 (`feat/worker-restart` — the `failed_completion` convert
arm) and the intervening merges — several of which changed exactly what the docs describe.
**Docs written against a tree that moved are the failure mode this fleet keeps hitting, so
this pass re-derived every checkable claim in the submission-facing docs against the current
tree.**

**Base note.** The tree moved under the previous audit too: PR #106's finding was that the
machine inventory asserted "all 15 tables match leg for leg" when four port-only ACTIVITY
rows had landed under it unnoticed. That finding is **still logged and still true** — but it
is now the *documented* state (`docs/MACHINE-INV.md` §3c names the 4 rows), and
`tools/machine-compare.py --check` now fails the build if they are ever unlogged. **No
machine-table drift in this pass.**

### 11.1 Headline

| | count |
|---|---:|
| **claims checked** — every figure and every existence assertion in `README.md`'s prose, `docs/SUBMISSION.md`, `docs/COUNTS.md`, `docs/API-AUDIT.md`, plus the absence claims and `file:line` citations in `docs/CLONE-MAP.md`, `docs/NEXUS-SCOPE.md`, `docs/MACHINE-INV.md`, `docs/LEDGER-AUDIT.md` and `docs/POLISH.md` | **163** |
| — **numbers** (a figure with a tool or a stated command behind it) | **58** |
| — **existence / absence** (a claim that something is present, absent or deferred) | **75** |
| — **citations** (a `file.rs:NNN` or `CLONE-MAP.md:NNN` pointer) | **30** |
| **contradicted — fixed** | **24** |
| **false absences — fixed** | **11** |
| **stale citations — re-pointed** | **30** |
| **confirmed — no change** | **109** |

### 11.2 The numbers that were contradicted (before → after)

Every "after" below is produced by a tool or a stated command; the command is named in the
doc next to the figure.

| | before | after | the command |
|---|---:|---:|---|
| offline passes | 1039 | **1067** | `blood test` → `picked=1163 passed=1067 skipped=96 failed=0` |
| offline skips | 93 | **96** | same |
| declared | 1132 | **1163** | `blood test --list` |
| live passes | 1123 | **1154** | `TEMPORAL_LIVE=1 blood test` → `passed=1154 skipped=9 failed=0` |
| live-gated legs | 92 | **95** | the `skip cases=1: set TEMPORAL_LIVE=1` families |
| parity `different` / `deferred` (contemporaneous) | 87 / 34 | **92 / 29** | `tools/count-parity.py --totals` |
| parity `different` / `deferred` (inclusive) | 89 / 34 | **94 / 29** | same |
| COUNTS.md's two-scope table split | 90 / 31 and 92 / 31 | **92 / 29** and **94 / 29** | same — the canonical lines were current, so `--check` never saw the table drift |
| deferred rows in total (SUBMISSION §4.2) | 34 | **29** | `tools/count-parity.py --json`'s per-table `deferred` count |
| the INTEG-TAIL ledger's share of the deferred | 15 | **10** | same |
| grouping rows (the "ours" cell reads "same name") | 143 | **124** | `count-parity.py`'s own table population, "ours" = the cell before `status` |
| behavioural-description rows | 41 | **40** | same |
| type coverage | 30.1 % | **30.3 %** | `tools/api-audit-count.py` (137 of 452) |
| `temporalio-sdk` coverage | 29.4 % (25/85) | **30.6 %** (26/85) | same |
| our `temporalio.client` | 112 / 383 / 18 / 513 | **113 / 392 / 18 / 523** | same (`blood map --sig`) |
| our `temporalio.core` | 281 / 890 / 51 / 1222 | **282 / 892 / 51 / 1225** | same |
| our `temporalio.workflow` | 54 / 86 / 0 / 140 | **54 / 89 / 0 / 143** | same |
| upstream's `telemetry` tree | 49 | **61** | the tool's own upstream regexes (61 in `common`, 4 in `sdk`) |
| PRs opened / merged | 105 / 104 | **112 / 111** | `gh pr list --state all --limit 300 --json number,state,mergedAt --jq 'length'` |
| the SUBMISSION state header's SHA | `dc9b017` | **`13aecb6`** | — |

**Verified and NOT touched** (so the claim stands): the machine inventory (15 tables / 173
rows / 169 upstream live legs / 14 of 15 exact with `ACTIVITY`'s 4 port-only rows), the RPC
surface (37 of 241; the 123 / 28 / 54 denominators; the 86-row §0.5 ledger), the lint
baseline (3), the client live subset (23 picked / 19 passed / 4 skipped), the
`cancel_nexus_op_state_machine.rs` "commented out of upstream's build" claim, and the
`~70` experimental surface.

### 11.3 The false absences (the claim said absent; the symbol is in the tree)

Each was checked by searching the tree for the **symbol the claim names** — not for the
port's own strings, per §9's rule.

| # | the claim | where | what is actually true |
|---|---|---|---|
| 1 | "the CORE side is LANDED: L0-j event groups, **the nexus machines**" | `CLONE-MAP.md:4334` | **No Nexus machine exists** in `packages/core/` — no `NEXUS_*_TRANSITIONS`, no `packages/core/nexus*`; `machine-compare` reports `nexus_operation` as 43 unported legs. **This is the claim that already caused one mis-scoping episode (§C3).** |
| 2 | "`skip_client_worker_set_check` is not ported" | `CLONE-MAP.md:2607` | **Ported** (`packages/core/worker.blood:418`) and honoured — `skip_client_worker_set_check_admits_the_second_worker` (`packages/client/worker_registry_tests.blood:138`) |
| 3 | "the client-side worker registry is not ported" | `CLONE-MAP.md:2973` | **Ported** by #105 (`packages/client/worker_registry.blood`, 32 tests) |
| 4 | "eager activities (not ported)" | `CLONE-MAP.md:2753-2754` | **Both legs ported by name** (`packages/core/eager_activities_tests.blood:79` and `:113`) |
| 5 | "`ListNamespaces` and `DescribeNamespace` are not ported" | `CLONE-MAP.md:3587` | `ListNamespaces` **is** ported (`packages/client/namespace_rpc.blood:32`); `DescribeNamespace` still has no *public* wrapper — the row now says so precisely |
| 6 | "the `SignalWithStartWorkflowExecution` RPC is not ported" | `CLONE-MAP.md:2878`, `:2923` | **Ported** (`packages/client/signal_with_start.blood:70`). What is missing is the **leg**, not the RPC |
| 7 | "`legacy_query_must_not_execute_local_activity` **NOT PORTED** … a fresh gap" | `CLONE-MAP.md:4243`, `COUNTS.md:373`, `LEDGER-AUDIT.md:545` | **Landed** (`packages/core/legacy_query_la_tests.blood:189`); the parity row is `matched` |
| 8 | "`each_local_activity_marker_records_its_position` … tracked as **deferred** at CLONE-MAP:2622" | `CLONE-MAP.md:3419` (+ API-AUDIT, COUNTS) | **Landed** (`packages/core/gap_la_marker_tests.blood:145`) — and `:2622` no longer holds that row at all |
| 9 | "the `workflow_failure_errors` **config keys are absent** / the bool is a **stand-in** / the sets are **deferred**" | `CLONE-MAP.md:691`, `:1196`, `:3164`, `:4524` | **The sets landed** (#109) on core `WorkerConfig`, `WorkflowsState`, the SDK worker and the replayer, with the `failed_completion` convert arm (#112). The bool is a **compatibility alias** |
| 10 | "**typed workflows are not ported**: `packages/workflow/workflow.blood` is still a placeholder" | `POLISH.md:96` | `packages/workflow` **landed** — 3,784 LOC across 8 files; `workflow.blood` is a 29-line crate-name stub, one of eight. What is still deferred is the macro-derived registration half |
| 11 | "`Memo`, `MemoValue`, `MemoValues` … **absent**" | `API-AUDIT.md:894` | `Memo` **is** ported (`packages/common/data_converter.blood:333`) with the `memo_view` accessor; only `MemoValue` / `MemoValues` (the typed write side) are absent |

**Also corrected as stale existence claims:** `README.md:46` ("the 93 offline skips … 92 live
legs" → 96 / 95), `API-AUDIT.md:906` ("23 of 85 … until `packages/workflow` lands" → 26 of 85,
and it landed), and `API-AUDIT.md:983` (the `operation_id` / `operation_token` row, flagged
stale in §10 on 2027-01-02 and never edited — the port has `operation_token()` already).

**Verified as correctly stated, and NOT touched:** the `worker_heartbeat_sticky_cache_miss`
story — all **9** occurrences say "fixed (PR #107)"; none says "flaky" or "under
investigation", and the still-flaky `worker_heartbeat_failure_metrics` is kept distinct. The
multi-worker registry wording (only the *production shuffle order* is deferred). The
three-tier RPC framing — **no** "reachable 28" leftovers anywhere. The `sysinfo` gap is
correctly framed as a *Blood* gap with its `blood pkg search sysinfo` check recorded.

### 11.4 The stale citations

**A `file:line` pointer is a snapshot of a moving file.** 30 pointers no longer named what
they were written for; the claims do not move, only the pointers.

- **Upstream paths that no longer exist** (the worst kind — a reader cannot follow them at
  all): `crates/workflow-future/src/model.rs:197-231` → `crates/workflow/src/runtime/model.rs`
  (line numbers exact), and `crates/sdk-core/src/worker/workflow/instance.rs:868-876` →
  `crates/workflow/src/runtime/instance.rs` (the fold exact at 868-876, but `raw_details()`
  is at **872**, not 876 — a real off-by-four).
- **A private method called a leg**: "upstream's *leg* for that behaviour is
  `local_activity_no_timer_retry` @1583" — it is `fn local_activity_no_timer_retry(`, a
  private method with no `#[test]` above it. Row 10 of the same table already described it
  correctly; the prose now matches.
- **CLONE-MAP pointers that no longer name their row**: `:4309`→`:4334`, `:2622`→`:3418`,
  `:4754`→`:5088`, `:4934`→`:5377`, `:2352`→`:2428`, `:1162`→`:1745`, `:4075`→`:4225`,
  `:4990`→`:5434`, `:4991`→`:5435`, `:3388`→`:3532`, `:3389`→`:3533`, `:3367`→`:3511`,
  `:2833`/`:2959`→`:2921`/`:3047`, `:4146`→`:4334`, `:5415`→`:3418`.
- **LEDGER-AUDIT §10's own "location" column**: all nine rows pointed at lines that had
  moved (four of the CLONE-MAP ones now hold unrelated content). Re-pointed; the nine
  **verdicts** do not move — every one was re-checked and still holds.
- **NEXUS-SCOPE §5a's "where" column**: all ten CLONE-MAP pointers were stale (four were
  blank). Re-pointed; the blocker column does not move.

**40 further citations were checked line by line against `~/Projects/sdk-rust` and are
exact** — `worker/mod.rs:412`, `:1884`, `:321`, `:1656`; `workflow/mod.rs:1657`;
`managed_run.rs:254`, `:698`, `:709`, `:1193`, `:1298`; `workflow_machines.rs:1198`, `:1291`;
`workflow_stream.rs:315`, `:549`; `workflow_context.rs:551`, `:1583`, `:1996`, `:3184`;
`heartbeat.rs:310`; `client.rs:527`; `retry.rs`; `nexus.rs:274`; `grpc.rs:1939`, `:1986`;
`machines/mod.rs:5-7`; `error.rs:1032`; `workflow_handle.rs:1605`; `plugin_tests.rs:606`;
`workflow_replayer_tests.rs:150`; `workflow_tasks.rs:3474`; `workflow_future.rs:575`;
`lib.rs:104`; plus the two API-AUDIT citations (`client.rs:527`, `error.rs:1032`).

### 11.5 What this pass did **not** do

- **No code was changed.** Every edit is in `docs/` or `README.md`.
- **No verdict was invented.** Where a claim could not be checked mechanically it is marked
  *unverified*, not *contradicted*.
- **The dated snapshots were kept.** Where a document's convention is to keep the old
  reading visible (API-AUDIT's §0.1 column table, §7.1's per-lane tables), the old column
  stays and the new one is added beside it.
- **One claim is outside this lane**: `packages/core/replay.blood:45` carries the same stale
  "`skip_client_worker_set_check` is not ported" comment as §11.3's finding 2. It is a
  **source file**, owned by a sibling lane — **recorded here, not edited**.

### 11.6 The gate this pass exposed

`tools/count-parity.py --check` matches the doc's two canonical lines **whole-string**. That
is the right gate — but it means a *secondary* restatement of the same figures (COUNTS.md's
two-scope table; SUBMISSION §1.3's copy of the block) can drift **without failing the
build**, exactly as §11.2's `COUNTS.md` row did. The same holds for `tools/status.sh
--check`, which reads README's **generated** block but not README's **prose** under it (the
"93 offline skips" line). **A gate that reads one canonical copy does not police its
restatements.** The lesson is the one §9 states for absence claims, applied to numbers:
**a figure that is restated in prose needs the restatement checked too, or it rots
silently.**

### 11.7 The rule this pass adds

**Re-derive the claim and its location at the same moment.** A `file:line` pointer is
evidence, and evidence expires when the file moves. §9's rule was "search by scenario, not
by our strings"; this pass's rule is the same discipline applied to pointers: **when a claim
is re-verified, re-derive the pointer in the same pass and write down the search that
settles it.** A pointer that has not been re-derived since the target moved is not
evidence — it is decoration.

### 11.8 The second pass — the tree moved again (`bc1b8b8`)

**Re-measured 2027-01-02 at `bc1b8b8`, after #113 (the deferred triage) and #114 (the
`buffer_wft_if_outstanding_work` lane) landed.** The first pass's figures were already
dated to their SHA — the `verified at <SHA>` convention did its job and made the staleness
*legible* rather than silent — but a submission artifact should quote the current commit,
so the whole set was re-derived and refreshed.

| | at `13aecb6` | at `bc1b8b8` | what moved |
|---|---:|---:|---|
| offline passes | 1067 | **1074** | +7 tests: #113's 2 new legs + #114's live leg and neighbours |
| offline skips | 96 | **97** | one more live-gated leg (96 live-gated now) |
| declared | 1163 | **1171** | |
| live passes | 1154 | **1162** | |
| parity `matched` (inclusive) | 486 | **488** | the 2 genuinely new rows |
| parity `different` (inclusive) | 94 | **100** | +6 reclassified |
| parity `deferred` (inclusive) | 29 | **21** | −8 reclassified (**not** eight gaps closed) |
| our `temporalio.core` | 282 / 892 / 51 / 1225 | **283 / 896 / 51 / 1230** | the WFT-buffer lane's `tb_buffer` / `tb_take_next` |
| type coverage | 30.3 % (137/452) | **30.3 % (137/452)** | unchanged — implementations, not new mapped names |
| ported RPCs | 37 of 241 | **37 of 241** | unchanged |
| machines | 15 / 173 | **15 / 173** | unchanged |
| PRs opened / merged | 112 / 111 | **114 / 113** | |

**The `deferred` fall is reclassification, and the docs now say so in one clause.** #113
moved **seven** rows from `deferred` to a verdict the coverage already had — each of its
commits says *"Restated `different`. No new test."* — and #114 flipped
`queries_handled_before_next_wft` `deferred → different` with the WFT-buffer lane's live
leg. **`matched` moved only 486 → 488**, because the two *new* rows are #113's two new legs.
So `deferred` fell 29 → 21 **because eight ledgers were re-read**, not because eight porting
gaps closed. §1.3 (SUBMISSION), §4.2 (SUBMISSION) and §"The headline" (COUNTS.md) each
carry that clause.

**Also refreshed:** the API-AUDIT's §7.1 per-lane table gained a `bc1b8b8` column and
§0.1's snapshot table gained one (the trend line is the table's value, so the history
columns stay); SUBMISSION's §1.1 / §1.3 / §1.5 / §1.6 / §2 / §4.1 / §4.2 / §5.1; README's
prose skip count (96 → **97**); COUNTS.md's headline note.

**What was already current at `bc1b8b8`** (main had regenerated them, so they were left
alone): README's **generated** Status block, COUNTS.md's two canonical lines and its
two-scope table, and the machine inventory.

### 11.9 The rule this second pass adds

**A merge is an edit, and it must be measured like one.** §11.7 said a claim and its
location must be re-derived together. This pass adds the merge-time case: **a conflict
resolved by union inside a parity table duplicates rows and inflates the count** — a
**phantom +4** at the #114 gate, caught only because `count-parity --totals` was run
afterwards. §9a has the rule in full: **union for prose, dedupe by key for table rows, and
re-measure `--totals` after any conflict inside a table.** The generalisation: **a
conflict marker is not a signal — the count is.** The tool that owns the number has to be
re-run after the merge, or the number drifts wearing the gate's clothes.

### 11.10 The third artifact this week — measure at the merge, not at the draft (2027-01-02)

**Banked from the upstream-PR lane.** Three artifacts drafted this week had their tool
figures go stale between drafting and landing: this audit's §11.8 pass (measured at
`bc1b8b8`, superseded twice), `docs/COUNTS.md`'s headline (regenerated at each merge by
its owner, so it never went stale — the *prose restatements* of it did), and the
upstream PR cover letter `docs/UPSTREAM-PR.md` (measured at `a37cff1`, superseded by #120
and #121 within the hour). Each was correct when written and wrong when merged, and the
failure is invisible to every gate in the repo — `count-parity --check` reads
`docs/COUNTS.md`'s canonical lines, `status.sh --check` reads README's **generated**
block, and neither reads the prose that restates the same figures. §11.6 named this
("a gate that reads one canonical copy does not police its restatements"); this is the
third instance, and it is the instance that makes the rule cheap.

**The rule.**

- **Measure at the merge, not at the draft.** Any document quoting tool-derived figures
  must be re-run against the tip **in the same commit that lands it**. A draft measured
  against `origin/main` is a draft measured against a tree that is about to move.
- **Re-run the tool; do not re-edit the number.** The whole point of the tools is that
  the figure is reproducible — a hand-edited figure is exactly the thing the tools
  exist to replace. Every refresh in this pass was produced by re-running
  `tools/status.sh --print`, `tools/count-parity.py --totals`,
  `tools/api-audit-count.py` and `tools/machine-compare.py` at the new tip, not by
  transcribing the previous document with the digits changed.
- **Say which landing moved what.** A refresh that only carries the new numbers loses
  the distinction §1.3 exists to protect: a landing that adds a **test** and a landing
  that **restates a verdict** move the same counters in opposite directions. #120
  (`cancel_during_timer`) moved **no** test and **no** verdict — a body rewrite that kept
  its verdict; #121 (+1 test) moved **two** verdicts. Quoting the totals alone would
  read both as "work landed".

This is §9's rule in its third form. §9: *a null is only credible if the query is
visible.* §9a: *a conflict marker is not a signal — the count is.* §11.9: *the tool that
owns the number has to be re-run after the merge.* Here: **a figure that is re-stated in
prose has to be re-measured against the tree it will ship with — and the measurement, not
the edit, is the deliverable.**

### 11.11 A count is only trustworthy if its derivation is printed next to it (2027-01-02)

**Banked from the upstream-PR cover letter, on the sentence that §11.10's own rule had just
made.** The cover letter's deferred list carried the sentence *"The 17 rows are 14 table lines
below; one row names two upstream legs."* **Three numbers, and the sentence reconciled two of
them and got the third wrong**: 14 lines with **one** doubling is 15, not 17, while the
tool's 17 rows name **18** upstream legs. The reader found it in a minute by counting the
table.

**The rule.** **A count is only trustworthy if the derivation is printed next to it.** Any
figure that is a *summary over a presentation* — rows shown as lines, legs named per row,
cases folded into a table — carries its own arithmetic, and that arithmetic has to be written
down where the reader can check it. The sentence that survives is not "the 17 rows are 14
lines"; it is the measured mapping: **17 ledger rows, 14 table lines (3 of them grouping two
rows that share one blocker), 18 upstream leg names (one row naming two legs).** A reader
can now re-derive all three in one minute — and if a future edit breaks one of them, the
sentence breaks with it. Note what "share one blocker" had to mean precisely: two of the
three grouped pairs carry a byte-identical blocker cell, and the third carries the **same
blocker with a different trailing note** — so the grouping claim is about the blocker, not
about the whole cell, and it has to be worded that way.

**Why this is the same family.** §11.10 says *measure at the merge, not at the draft*; this
says the weaker thing that makes §11.10 checkable. A measurement whose derivation is not
printed is indistinguishable from a measurement that was asserted — which is the whole
failure this audit exists to catch, and the failure mode is **arithmetically impossible
prose**: a sentence that states three counts and quietly fits none of them. The check is
mechanical and it costs a minute: count the lines, count the names, and see whether the
sentence's arithmetic closes. **If it does not close, the sentence is wrong, not the
table** — and the fix is to re-derive from the tool, which is what
`python3 tools/count-parity.py --verbose` is for. (Here the table was right and the sentence
was wrong: all 18 leg names matched the ledger's 18 exactly, with none missing and none
invented.)

### 11.12 An inclusion rule that isn't in the output is a denominator nobody audits (2027-01-02)

**Banked from the parity-blind lane, at the #124 gate.** `tools/count-parity.py`
counted a markdown table as a parity table only when a header cell was literally
`status`, and the skip was silent: not counted, not listed, not reported. PR #124
landed `core_tests/queries.rs::build_id_set_properly_on_query_on_first_task` as a
passing offline test under upstream's exact leg name, and the roll-up moved
**zero rows** — the row lives in `### Still deferred — with the CURRENT blocker`,
headed `| their leg | current blocker (…) |`. No `status` column, so invisible.
The direction of the error is the conservative one (under-booking, not inflation),
which is why nothing went red. It is the same class as PR #117's mixed-unit
problem: **a roll-up whose inclusion rule is invisible to its own output.**

**The rule.** **An inclusion rule that isn't in the output is a denominator
nobody audits.**

- A skip that is not printed cannot be reviewed. The conservative direction
  (under-count) is not a reason to leave it silent — it is the reason a landed
  leg can sit in the tree and never move the headline.
- Do not "fix" the skip by starting to count the skipped tables. A blocker
  inventory is not a verdict table. Folding it in would change the denominator
  silently, which is the failure the report exists to replace with a different
  failure.
- Report the skip, and put the count in the output the gate already reads.
  The line says how many tables, and how many rows would be added if they were
  counted, so the decision is one number. `--check` requires that line the way
  it already requires the per-unit lines: a lane that adds such a table and
  does not acknowledge it goes red, even though the aggregate did not move.

At the tip where the line was first required, the measurement was **17 tables,
161 rows, not counted.** The classification of those 17 — inventory or lost
column — is a reading of the rows, not a property of the counter.

### 11.13 A ledger whose timestamps run ahead of its own commits has no ordering (2027-01-02)

**Banked from the doc-date sweep.** CLONE-MAP's stated purpose is that every
intentional difference gets a dated entry, so a later session can tell a port
bug from a chosen difference. At the tip where this was written, every commit
in the history was dated 2026-12-31, 2027-01-01, or 2027-01-02 — and docs/
still carried stamps three and four days later, including gatekeeper refresh
notes. Lanes had drifted 3–4 days forward twice, copying each other's stamps.
A date that has not happened yet is not an order: you cannot tell which
divergence was in force when, which is the entire use of the dates. It is also
the kind of thing a reviewer finds in one `git log` comparison, in the artifact
whose whole claim is verifiability.

**The rule.** **A ledger whose timestamps run ahead of its own commits has no
ordering, and ordering is what the dates are for.**

- Stamp from `date`, or from `git log -1 --format=%ad --date=short` of the
  commit that introduced the line. Never from memory.
- A brief's date is not evidence of the date. A brief quotes a date at a lane;
  the lane then stamps it. That is how the drift copied itself.
- If the introducing commit cannot be determined, write `date unverifiable`.
  An honest unknown beats a confident fiction — the same rule this audit
  already applies to verdicts. This pass had to use that marker zero times;
  the merges were still datable.
- `tools/doc-dates.py --check` refuses a doc date later than HEAD and names
  the file:line. `--self-test` is the teeth (scratch content after HEAD goes
  red; the same content at HEAD's date, and a past date, go green). CI job
  `doc-dates`.

This is §9's rule in its date form. §9: *a null is only credible if the query
is visible.* §11.11: *a count is only trustworthy if its derivation is printed
next to it.* Here: **a date is only an ordering if it is a commit's date.**

### 11.14 A bound in one direction is not a validity rule (2027-01-02)

**Banked from widening the doc-date gate from a ceiling to a range.** §11.13's
gate refused a stamp later than HEAD. It caught the future stamps — the PR
counted ~190 of them on the days after HEAD (01-03 through 01-06), and the
sweep moved 220 date tokens on 197 lines (`e023a3f`) — and **0 invented ones**,
because invented dates don't care which way they point. At the merge the
gatekeeper found `docs/COUNTS.md` claiming a table landed on 6 January of the
previous year: a year typo, four months in the past, which a future-only rule
waves straight through. Corrected by hand to 2027-01-02, PR #125's merge
`e5a750b` (`7822bb2`). "No date is in the future" and "no date is invented" are
different claims, and only the second is the one the ledger needs. The bad
token is not repeated here: this file is in the scan, and quoting it would
make the lesson fail the rule it banks.

**The rule.** **A bound in one direction is not a validity rule.** A stamp
outside the repository's own commit-date interval `[first commit, HEAD]` is
unfounded in either direction.

- Lower bound: `git log --reverse --format=%ad --date=short | head -1` (this
  repo: 2026-12-31). Upper bound: HEAD's author date. Both inclusive.
- `tools/doc-dates.py --check` names `file:line` and which bound was violated
  (`is after HEAD` / `is before the first commit`), in both report scopes (the
  file:line line and the `::error` annotation). `--self-test` rejects a date
  after HEAD, a day before the first commit, and a year typo of HEAD's
  month-day written in the first commit's year — a year the repository uses,
  so a year-range check waves it through, and months from the bound, so a
  day-drift check does too. It also rejects the escaped January-6 stamp. A
  date inside the interval is accepted. CI job `doc-dates`; the checkout is
  full history (`fetch-depth: 0`), because a shallow clone's oldest commit is
  not the first commit and the tool fails closed rather than using it.
- This pass's sweep of the widened rule found **0** new hits. The year typo
  was already corrected. Nothing else in the two scan scopes sits outside the
  interval.

**What is not an error, and why the rule stays precise.** The gate's two scopes
are `docs/**/*.md` and the root markdown. Outside them, legitimate pre-history
dates exist, and they are not errors:

- `parity/interop/2026-12-31-rust-worker.md:24` cites sdk-rust `5aee6c92`,
  three days before this repo's first commit.
- The same file, line 27, cites the rustc and cargo release dates from the
  November before the repo existed.

Those are upstream and toolchain dates, not ledger stamps. Pulling `parity/`
into the scan to "catch" them would make a true citation fail, which is a
softer class this tree does not need inside the ledger. Within the two scopes
this pass found no pre-history citation, so a date before the first commit is
an error there.

This is §11.13 with the missing direction. §11.13: *a ledger whose timestamps
run ahead of its own commits has no ordering.* Here: **a bound in one direction
is not a validity rule.**

### 11.15 A gate's scope is part of its claim (2027-01-02)

**A gate's scope is part of its claim — a check that doesn't say what it skipped is reporting a smaller success than the one readers assume.**

`tools/doc-dates.py --check` prints the files it scanned and the count it left outside that scope; `--verbose` and `--json` list those paths as `UNCHECKED`. A date in an unscanned file is not a clean result. What the scan includes after the tools/ blind spot, and what it declines inside `tools/**/*.py`, is §11.16.

### 11.16 A gate's output is the claim (2027-01-02)

**A gate's output is the claim; a scope that exists only in the source is a boundary that only the source's author knows about.**

**Banked from the tools/ blind spot.** §11.15 printed the markdown the scan skipped and left `packages/**` and `parity/**` out. A later gate found six future stamps in `tools/*.py` that `--check` did not see. Three of them were strings the tool prints — a `print` argument, a name that `print` interpolates, and a `"date"` field `json.dumps` prints — and a doc had been quoting the printed line. The tools' own `--self-test` stayed green. A comment date is not that route. A printed line is a doc in disguise.

Scanning every token in `tools/**/*.py` is the wrong fix. `tools/doc-dates.py` cites upstream dates and holds the fixture stamps the teeth require; a blanket scan fails on the proof, and an exemption for that file is a hole a later tool documents the same way. `.github/workflows/ci.yml` has the year-typo citation in a comment; scanning it would make the job's explanation fail the job. `packages/**` is the other direction: this pass counted **39** date tokens outside the interval in **17** files (divergence comments dated after HEAD, plus vendored proto examples and a replay history whose event times predate the repo). Not mass-edited. Those are source comments and fixture times, not printed reports, and several of the early ones are true citations — the same class §11.14 refused to fail by pulling `parity/` in. A comment sweep of source is a different tradeoff than the paste route.

**The rule.** The scan is the emitted string in `tools/**/*.py`, and the output says which dates were seen and not emitted. `--check` prints `scanned N files in [docs/**/*.md, root *.md, tools/**/*.py emitted strings]` and the count of dates classified `NOT-EMITTED`. `--verbose` and `--json` list each. A date the classifier declined is not a clean result. `--self-test` rejects a printed string at file:line (the direct `print`, the interpolated name, the `json.dumps` field, and a module-level constant a function prints) and asserts a comment and a docstring carrying the same date are `NOT-EMITTED`, including on a passing check — an untested exclusion is a hole, not a rule.

The cost. The follow is one file, one hop into the names an emitting call loads. A date built in a helper the scanner does not see is not caught. `--help` prints a module docstring, and that path is `NOT-EMITTED` on purpose, because scanning docstrings fails the gate on the text that explains the exclusion. `.sh` is not in the glob the scope line prints.

This pass's sweep of the widened rule found **0** offenders in emitted strings. The six stamps had already been normalized to the merge dates of the branches they name (`5031158`). Nothing in the scanned scopes sits outside the interval.

This is §11.15 with the boundary moved out of the source. §11.15: *a gate's scope is part of its claim.* Here: **a gate's output is the claim; a scope that exists only in the source is a boundary that only the source's author knows about.**

### 11.17 A gate's existence is not its enforcement (2027-01-02)

**A gate's existence is not its enforcement — the check that nobody runs is how a correct tool quietly stops being true.**

**Banked from the leg-inventory hole, one level up.** PR #136 shipped `tools/leg-inventory.py` with a working `--check` and no CI job running it. Two landings later `docs/LEG-INVENTORY.md` still said 682 booked rows while the tree measured 709, and nothing went red. #139 wired the job by hand. Before that, #131 found the gate list in the docs had drifted from CI's actual jobs — six written down while seven existed. Both are the same hole: a check never run is a guess that happens to be true until it isn't.

**The rule.** Every tool in `tools/` that exposes `--check` must have a CI step that runs `--check`, and likewise `--self-test`. `tools/gate-inventory.py --check` is that rule, and the job runs it, so the inventory finds itself. An exemption is a named entry with a reason string in the tool, printed in the output — the same convention as `count-parity.py`'s `EXCLUDED_TABLES`. A tool whose usage block cannot be classified is a classification failure, not a clean row: an unclassifiable tool is the case that hides the hole. A CI step that names a tool that does not exist fails the same way.

This is §11.6 with the missing direction. §11.6: *a gate that reads one canonical copy does not police its restatements.* Here: **a gate that exists in the tree and not in CI does not police anything.**

### 11.18 A self-test with no check proves the method, not the docs (2027-01-02)

**A tool with a self-test and no check proves its method is sound and its docs are not.**

**Banked from `tools/api-audit-count.py`.** The tool's `--self-test` reproduced PR #85's published upstream figures and the rename ledger's teeth, and CI ran that step. Nothing compared the tool's current measurement with the coverage figures the docs quote. Those figures live in `docs/API-AUDIT.md`'s per-crate table and were restated by hand in `docs/SUBMISSION.md` and `docs/UPSTREAM-PR.md`. They agreed because a gatekeeper re-derived them at a merge. This is the same shape as `leg-inventory --check` going red on main two landings after it shipped (#136 → #139): a measurement moves, the document doesn't, and no gate notices. The difference is one level down. #136 had a check nobody ran. This tool had no check at all — the self-test proved the *method* still matches the pinned baseline, which is exactly the claim that stays true while the docs go stale.

**The rule.** A measurement tool's self-test is the teeth of its check, not a substitute for one. The check compares a canonical block, whole-string, against a fresh measurement, and names file:line with expected against found. One home for that block (`docs/API-AUDIT.md`). A second verbatim copy is not a second gate: `count-parity --self-test` mutates one occurrence, so the surviving copy keeps a presence check green.

This is §11.17 with the missing tool. §11.17: *a gate's existence is not its enforcement.* Here: *a tool with a self-test and no check proves its method is sound and its docs are not.*

### 11.19 A gate that inherits its environment inherits its claims (2027-01-02)

**A gate that inherits its environment inherits its claims — the measurement is only the measurement you asked for.**

**Banked from PR #142 (`70f9352`).** `tools/status.sh` measures the offline suite by running
`blood test`, and the live suite by running it again with `TEMPORAL_LIVE=1`. The offline
measurement did **not** clear the variable — it merely relied on the caller's environment not
exporting it. **CI's `live-client` job does export it** (`env: TEMPORAL_LIVE: "1"`), so on that
runner the "offline" measurement ran the *live* legs too: **1303 passed / 9 skipped** where the
README's offline row says **1212 / 100**. The derived-live identity downstream broke, and the
gate — correctly, given what it measured — demanded that the README's **offline** row carry the
**live** figures. **The README was right and the gate was wrong**, and `main` was red for two
merges over it.

The defect is not "the README was wrong". It is that **a gate's measurement is only the
measurement it asked for**, and nothing in the script said the offline run assumed a clean
environment. A gate that inherits its environment inherits its claims: the offline row's claim
was "this is the suite that runs without a server", and in an environment that *had* a server
flag, that claim was false — but the gate reported it as though it had been measured.

**The rule.** **A gate that inherits its environment inherits its claims.** A measurement whose
scope depends on an ambient variable must CLEAR that variable, not assume it. `tools/status.sh`
now runs the offline measurement under `env -u TEMPORAL_LIVE`, and its `--self-test` grew a
case for exactly this: a scratch package with one plain test and one live-gated test, measured
with `TEMPORAL_LIVE=1` exported, must still **skip** the gated test on the offline path and
**execute** it on the live path. The test asserts the skip count is 1 — so a leak that produced
2 passes is caught — and separately asserts the live-shaped run passes 2, so the scratch gate is
known to be keyed to the variable at all (a skip that never would have passed proves nothing).

Note what this cost: the gate was *more* correct in the CI environment than on a laptop. The
laptop run had a clean environment, so the bug was invisible there and visible only in the one
place the gate was supposed to be strongest.

This is §11.15 with the boundary moved into the environment. §11.15: *a gate's scope is part of
its claim.* Here: **the ambient environment is part of the gate's scope, and a scope the gate
does not set is a scope the gate does not know.**

### 11.20 A gate that cannot start is a gate that always passes (2027-01-02)

**A gate that cannot start is a gate that always passes — a job that dies before its first assertion has enforced nothing.**

**Banked from PR #143 (`a397abc`).** `tools/api-audit-count.py --self-test` calls
`blood map --sig` — the port's own public namespace surface, and the *measurement* half of the
API audit. The `api-audit` CI job claimed it needed **no toolchain**: the job's own comment said
the measurement was "stdlib-only Python 3 over .rs files". That was true of the *upstream* half
and false of the *ours* half. The runner had no `blood`, so the job **died in
`FileNotFoundError` before either flag ran** — `--self-test` and the new `--check` alike.

The shape of the failure is what makes it a rule and not a bug report. A job that dies at
step zero reports **red**, so the failure was visible — but it was visible as a *crash*, not as a
*verdict*, and nothing in the job's own description told a reader that the gate had never
executed. Worse, the mental model it invites is exactly backwards: **a gate that cannot start
looks, from a distance, like a gate that always passes.** Both produce no assertion failure. One
produces it accidentally; the other produces it by construction — and the second is a gate whose
teeth are the *absence* of a failure.

**The rule.** **A gate that cannot start is a gate that always passes.** A job's first step must
be the thing the gate is about; a gate that depends on a toolchain, a server, or a checkout must
**install/provide it explicitly** rather than inherit the runner's default. The `api-audit` job
now installs the pinned Blood toolchain (`tools/ci-setup.sh blood`) and runs `blood pkg fetch`
before either flag — and the job's comment says why, in the same words: *"Without the toolchain
the job dies in FileNotFoundError before either gate runs — that is how main's api-audit job was
red."* A gate that documents its own crash mode is a gate whose absence of red is readable.

The generalisation: **the difference between "the gate passed" and "the gate never ran" must be
visible in the job's own output.** Here it is made visible by *installing the dependency*, so the
question "did it run?" has the answer "yes, or the install step failed first". The alternative —
a job that tolerates a missing tool — is §11.17's failure one level down: an enforcement that
cannot start is not an enforcement.

This is §11.18 with the missing precondition. §11.18: *a tool with a self-test and no check
proves the method, not the docs.* Here: **a check with no precondition proves nothing at all.**

### 11.21 A heuristic that finds the neighbour is not a heuristic that finds the leg (2027-01-02)

**A heuristic that finds the neighbour is not a heuristic that finds the leg — a band that converts at 0 % is not a weaker signal, it is a different question.**

**Banked from the scenario adjudication (`feat/leg-adjudication`, `d54d7d6`).** §13's
`leg-inventory.py` closed the *name* half of §115 mechanically and left the *scenario* half
estimate-bound: the tool bands every unlanded fn by its best **word overlap** against the port's
test names (≥70 % TOP / 50–70 % strong / 34–50 % weak / <34 %), and the bands were a guess at
where the unlanded legs lived. The adjudication tested the guess against reality, ruling each
fn on **both** sides — the upstream test body in the read-only sdk-rust and the port's test.

The measured conversion rates are the finding, and they are quoted from
`python3 tools/leg-inventory.py --json`, not from arithmetic:

| band | adjudicated | matched | different | partial | not-landed | full-landing | booked |
|---|---:|---:|---:|---:|---:|---:|---:|
| ≥70 % TOP | 83 | 12 | 17 | 25 | 29 | **34.9 %** | 65.1 % |
| 50–70 % (28-fn sample) | 28 | 0 | 0 | 13 | 15 | **0 %** | 46.4 % |

"full-landing" = (matched + different) / adjudicated. **The ≥70 % band converted 34.9 %; the
50–70 % band converted 0 %** — and **not one** of its 28 adjudicated fns was even *partially*
wrong in the port's favour: 13 partials, 15 not-landed, zero landed. The reason is named in the
ledger: in 11 of the 13 mid-band partials, the carrying test cites a **different** upstream
oracle. **The overlap found the NEIGHBOUR, not the leg.** Two upstream fns that share vocabulary
with a port test whose *subject* is different will overlap; below ~70 % the vocabulary is no
longer evidence about the subject at all.

**The rule.** **A heuristic that finds the neighbour is not a heuristic that finds the leg.** A
band that converts at **0 %** is not a weaker version of the band above it — it is measuring
something else, and continuing to run it is the mistake. The 50–70 % band (209 fns at the tool's
post-booking measurement) needs a **different method** — a read of the upstream test's *oracle*
and the port's, side by side — not more of the same overlap heuristic. And the consequence for
the headline is the important half: **G = 855 is an UPPER bound on the unlanded set, not a
floor**, because the mid band has not been adjudicated. The 34.9 % TOP-band conversion is what
makes the number *smaller*; the 0 % mid-band conversion is what says it cannot yet be called
*honest*.

**Why this is the same family.** §11.10 says *measure at the merge, not at the draft*; §11.11
says *a count is only trustworthy if its derivation is printed next to it*. This adds the third
step: **a count that is the output of an untested assumption is a guess with a decimal point.**
The band counts (≥70 % TOP 29 / 50–70 % 209 / 34–50 % 173 / <34 % 444, of which 238 of the 855
carry a ≥50 % candidate) are printed by the tool next to the conversion rates, so a reader can
see exactly how much of the residue the heuristic has actually ruled on — **111 of the 238**
≥50 %-candidate fns — and how much is still guesswork. The number that survives this pass is
not "855 unlanded legs". It is "**855 is an upper bound; 111 fns have been adjudicated and
their bands convert at 34.9 % and 0 %**".

This is §11.12 with the rule applied to a measurement rather than a table. §11.12: *an inclusion
rule that isn't in the output is a denominator nobody audits.* Here: **a banding rule whose
conversion rate is never measured is a denominator nobody audits — it is a denominator with an
unstated error bar.**
### 11.22 A stamp in a report dict is a doc date in costume (2027-01-02)

**A literal date inside a tool's report payload should be derived from history, not typed.**

**Banked from `tools/api-audit-count.py:635`.** #143 added a `"basis"` field to the tool's
`--json` output carrying `"date": "2027-01-02"` next to the branch that audited the rename map.
The value was true — it is `feat/logged-renames`' merge date, derived at #128 — but it was
*typed*, and `doc-dates`' emitted-string classifier **classified it `NOT-EMITTED`**: the literal
sat in a dict subscript-assigned inside `measure()` and `json.dumps`-loaded inside `main()`, and
the classifier resolved assigned names only within the emitting function's scope. The gate's own
self-test caught it — the case that asserts the real tree's json date field is EMITTED went red
on `main`, which is the strongest possible evidence that the blind spot is real: **the tool that
prints a report date had the date the last gate missed, and only the self-test's live-tree
assertion noticed.**

**The rule.** Two halves. (1) *Derive, don't type:* the fix is `_branch_merge_date()`, the same
`git log --merges --grep=<branch> --format=%ad --date=short` method #133 normalized the docs
with — a derived stamp cannot rot, and `None` (history can't say) is honest where a stale
literal is a lie. (2) *When a classifier must approximate, approximate toward the flag:* the
name-resolution now merges every scope's assignment to a loaded name, so a report dict built in
one function and dumped in another counts as EMITTED. The cost of over-approximating is a
comment date treated as printed; the cost of under-approximating is a printed date treated as a
comment — and the second one is the incident class this family keeps re-meeting.

---

## 12. Audit 2027-01-02 — the 21 legs the roll-up never counted (`feat/unbooked-legs`)

**The §11.12 rule, run to its conclusion.** §11.12 said: *an inclusion rule that isn't in the
output is a denominator nobody audits*, and the fix was to REPORT the status-less tables. PR
#127 landed that report (`tools/count-parity.py --totals` prints the 19 status-less unit tables
and the 167 rows they would add if they were counted). **Nothing read the report against the
ledger** — so the report existed and the omission was still invisible.

**What the report showed, when it was read against the ledger.** **21 distinct upstream legs are
named as blocked or unportable in the status-less tables and appear in NO counted row.** The
roll-up's "17 deferred leg rows" was therefore accurate about what it measured and **smaller than
the honest denominator** — and the flattering direction is the one a reviewer checks. This is
§11.12's own failure mode, one layer up: the rule was *implemented* but not *applied*.

### The two rules this pass adds

**Rule 1 — A denominator is only honest if the search for its own omissions is MECHANICAL.**

A report that a human has to remember to read is not a mechanism. The mechanical form is a
**cross-check between two independent inventories**: every leg named in a blocker table must
appear in a counted row, or the blocker table must be listed as an exemption with a reason. The
tool's report (19 tables / 167 rows) is the input to that cross-check; the cross-check itself is
a reading, and it must be re-run whenever the status-less set changes.

The concrete shape, applied here:

1. **Enumerate** the status-less tables (the tool's report: 19 tables, 167 rows).
2. **Extract** every upstream leg NAME those tables name as blocked or unportable.
3. **Dedupe by upstream function name**, not by path spelling — the same leg appears as
   `core_tests/queries.rs::x` and `crates/sdk-core/src/core_tests/queries.rs::x`.
4. **Adjudicate each** by the §9 rule (**search by scenario, not by our strings**), against the
   port AND against the READ-ONLY reference (`~/Projects/sdk-rust`, with a `file:line` for every
   claim of absence).
5. **Book** each — a booking, not a landing (PR #117's rule: no new test). The booking is a
   COUNTED row with a verdict, so the omission can never be invisible again.

**Rule 2 — The conservative direction is not a reason to skip the search.** §11.12 said the
under-count direction is why nothing went red. The 21 unbooked legs are the same: the roll-up
under-stated the work, so no gate complained. Under-booking is a defect with the same weight as
inflation, because the reader who trusts the denominator is misled in BOTH directions — and the
one this repo shipped under-stated by 21 legs (17 deferred claimed, 29 real).

### What the cross-check found

| | count |
|---|---:|
| upstream legs named as blocked/unportable in the status-less tables | **21** |
| — distinct after dedupe by upstream function name | **16** core/queries + **6** macro |
| — **landed under another name** (already carried by the port; booked `matched` / `different`) | **10** |
| — **genuinely blocked** (booked `deferred`, each naming its blocking symbol) | **6** core/queries |
| — **macro-crate legs** (booked `deferred`, language-forced) | **6** |
| — **stale** (the leg does not exist upstream / a duplicate of a booked row) | **0** |

**One path correction.** `replay_persisted_update_completion` was booked under
`core_tests/workflow_tasks.rs`; upstream it is a **HELPER** at
`crates/sdk-core/src/core_tests/updates.rs:569`, not a `workflow_tasks.rs` test
(`rg -n "replay_persisted_update_completion" crates/` → `updates.rs` only). The verdict is
`different` (the port pins the update half; their patch half is a production gap). The row is
**not stale** — the leg's observable IS ported — but the citation was, and a stale citation in a
row that now moves a headline is worth fixing at the same time.

### The macro-leg symmetry (Job 2)

The roll-up counted **80 deferred *names*** (two `| upstream name | status |` tables) and left
**6 unportable *legs*** in a non-counted table. **If a name deferral belongs in the roll-up, a leg
deferral does too** — these six are upstream TEST legs, the same unit as the counted leg rows.

The ruling: **BOOK them as `deferred` leg rows.** The reason they are deferred is NOT "no macro" —
it is that each pins a **compile-time** observable (a `trybuild` compile-fail expectation, or a
macro-time validation), which is not a runtime behavior at all. That distinction matters: a
leg whose *mechanism* is a proc-macro but whose *observable* is a runtime behavior would be
`different` (the port has a different mechanism for the same behavior), and a leg whose
observable is a compile diagnostic can only ever be `deferred`.

### The arithmetic

- Inclusive: **63 → 66 tables**, **746 → 768 rows**; leg rows **620 → 642**; `matched`
  **494 → 502**; `different` **107 → 109**; deferred legs **17 → 29**; deferred names **80**
  (unchanged).
- Contemporaneous: **63 → 65 tables**, **706 → 728 rows**; leg rows **580 → 602**; `matched`
  **456 → 464**; `different` **105 → 107**; deferred legs **17 → 29**.
- **The status-less exception line does NOT move** (19 tables / 167 rows). The fix was a
  **booking**, not a recount — §11.12's "do not fix the skip by counting the skipped tables"
  still holds, because a blocker inventory is not a verdict table.
- **No test was added.** The offline suite is unchanged at **1193**; `blood lint` stays **3**.

### The new sentence (Job 3)

> **29 legs are booked as deferred, each naming its blocking symbol; 0 more upstream legs are
> known-unlanded and were never booked — here they are.**

The second clause is now true because the 21 were booked. It was false before, and the sentence
was written to make it checkable: a reader can now ask "what is known-unlanded and not booked?"
and the answer is nothing, because the report that found it has been consumed.

**Never let the count silently grow because someone finally looked.** The count moved **17 → 29**
in this pass — and it moved because 12 legs that were ALREADY named as blocked became COUNTED
rows, not because 12 new gaps were found. A reader must be able to tell those two apart, which
is why the arithmetic above names the split (10 bookings + 12 deferrals, 22 rows) rather than
just the total.

## 13. Audit 2027-01-02 — the denominator, measured (`feat/leg-inventory`)

**A denominator you never measured is how a 40 %-done port reads as 95 % done.** §12 fixed the
roll-up's completeness claim *within its own unit* (642 leg rows). It never asked whether 642 was
the right unit. The upstream SDK declares **1,675 test fns** — more than twice the ledger's
booked rows — and the 1,174-fn difference had never been classified. Every prior audit found the
difference is not what it looks like (46 of 105 "missing" client NAMES were false absences; 10 of
21 "blocked" LEGS already landed), so the prior going in was: most of the difference is not
unported behavior. This inventory proved it, mechanically.

### The ruler

`tools/leg-inventory.py` — the measurement, not a hand count (§11.11). It extracts every
attribute line from the read-only `~/Projects/sdk-rust` checkout (the standing rg pattern's dead
`#rstest` alternative had been silently EXCLUDING all 241 rstest families), joins against the
booked names `tools/count-parity.py`'s own table population (so the two tools can never disagree
about what a row is), and classifies every declared fn into exactly one of five buckets with a
cited reason. `declared = i + ii + iii + iv + v` closes per crate — the tool says by how much and
why when it does not. Its canonical block lives in [docs/LEG-INVENTORY.md](LEG-INVENTORY.md) and
is gated by `--check`; its self-test is the join's teeth (a scratch ledger where a booked name is
renamed must go red — a join that cannot fail measures nothing).

### The five buckets

| bucket | n | what it is |
|---|---:|---|
| (i) booked-and-landed | 472 | a matched/different row names it — the ledger's own successes, re-confirmed |
| (ii) false absences | 160 | landed-but-unbooked: the §115 search found them; THIS inventory booked them |
| (iii) inapplicable | 102 | module rules — release tooling, C bridge, fingerprint crate, proc-macro machinery |
| (iv) duplicate/gated | 18 | secondary-harness variants (cloud/manual/heavy/global-metric) |
| (v) genuinely unlanded | 923 | incl. 29 booked-as-deferred, 1 false-name-hit ruling, 893 the measured tail |

The scope sentence at all four sites is now the measured one: **1,675 declared · 632 booked
(472 + 160) · 102 inapplicable · 18 duplicate/gated · 923 genuinely unlanded.**

### The false-absence rate — and why it is LOWER than the prior audits'

160 of the pre-inventory 1,174 residue = **13.6 %**. The NAMES ledger's rate was 44 % (46/105);
the LEGS "blocked" rate was 48 % (10/21). The leg denominator's is lower because the legs'
booking rule (name the port test) was already decent — **the NAMES ledger was where absences
lied**. A rate that drops when you measure the right denominator is the measurement working, not
the problem shrinking.

### The bookings, and the two repairs

40 new leg rows (25 `matched` + 4 `different` + 11 cluster `deferred`) in CLONE-MAP §"Parity —
the leg-inventory bookings" and §"The leg-inventory deferred bookings" — inclusive leg rows
**642 → 682**, deferred legs **29 → 40**. Two rulings are worth banking:

- **A false name hit is ruled, not searched.** `workflow_execution.rs::setters_update_raw_proto`
  shares its name with `retry_policy.rs::setters_update_raw_proto`; the port carries exactly one
  such test and it exercises RetryPolicy's setters. The name search alone would book the
  workflow-execution fn as landed. `FALSE_NAME_HITS` in the tool is the ruling's home; the
  self-test pins it. A name is a candidate, never a verdict.
- **A grouped row books only what the port carries.** "The N tests ported by name" is a family
  claim; the guarded booking books exactly the fns whose names the port carries (and not as a
  skip stub), so a family row can neither over-book a rename nor under-book a partial landing.

### The arithmetic

- Inclusive: **66 → 68 tables**, **768 → 808 rows**; leg rows **642 → 682**; `matched`
  **502 → 528**; `different` **109 → 113**; deferred legs **29 → 40**; the `per_worker_ratelimit`
  row REPAIRED `unclassified → matched` (the leg HAD landed in the rate-limiter slice; the row
  now cites it) — unclassified **2 → 1**.
- Contemporaneous: **65 → 67 tables**, **728 → 768 rows**; leg rows **602 → 642**; deferred legs
  **29 → 40**; unclassified **2 → 1**.
- **No test was added.** `packages/` is frozen on this branch — a bucket-(v) item needing code is
  `deferred — <symbol>`, not a port. The offline suite is unchanged at **1193**; `blood lint`
  stays **3**; build **6/6**.

### The bound that is NOT yet closed

The name search is the MECHANICAL half of §115. The tool's `--json` reports, for every (v) fn,
its best word-overlap against the port's test names: **301 of 923 carry a ≥50 % candidate** — the
scenario search continues, and until that adjudication lands, **G = 923 is an UPPER bound on open
behavior**, not a floor. The two scenario clusters adjudicated here (failure_converter →
`failure_tests.blood`, payload_visitor → `payload_visitor_tests.blood`, both `different`) are
what that adjudication looks like; 28 port `*_tests.blood` files still carry zero CLONE-MAP
mentions and are the search space for the next slice.

**Never confuse a booked row with a measured denominator.** §12's sentence ("0 more upstream legs
are known-unlanded and were never booked") was true about the 642 and blind to the 1,675. The fix
is not a better sentence; it is a ruler in CI — the inventory's `--check` fails when the canonical
block disagrees with a fresh measurement, so the denominator can no longer drift silently under a
claim of completeness.

### Later (2027-01-02, `feat/leg-adjudication`) — the bound this section left open

**This section's numbers are the `feat/leg-inventory` readings and are kept as the dated
snapshot they are.** The scenario adjudication that followed moved every one of them: **G = 923 →
855**, the false-absence bucket **160 → 229** (the rate **13.6 % → 20.2 %** of the residue), and
the band structure this section called "estimate-bound" was **tested and found to convert at
34.9 % in the ≥70 % band and 0 % in the 50–70 % band** — see **§11.21**, which is where the
adjudication's finding is banked, and [docs/LEG-INVENTORY.md](LEG-INVENTORY.md) for the
canonical block.

**Two things this section's closing paragraph got right, and one it could not know.** Right:
**G = 923 was an UPPER bound on open behavior, not a floor** — and 855 is one too, for the same
reason plus a stronger one (§11.21: the mid band's heuristic converted at 0 %). Right: the
denominator is a ruler in CI, and the ruler caught its own document going stale. The third thing
it could not know is which **direction** the heuristic errs in — that took 111 adjudicated fns
to learn, and it is the reason §11.21's rule exists.

## 14. Audit 2027-01-02 — the 61 deferred names (`feat/name-audit`)

**Conversion rate: 0 / 61 verdicts flipped (0 %).** One stale blocker corrected. Twelve
flip attempts rejected. Coverage held at **254 / 452 = 56.2 %**. The name unit held at
**58 matched / 7 different / 61 deferred**. No code. `SearchAttributeValue` was not a
name-table row and was not touched (the search-attributes lane owns that surface).

Measured at `7d885da` (`date`: 2027-01-02). The 61 are the `deferred` rows of the three
`| upstream name | status |` tables, joined to `tools/api-audit-count.py --json`'s missed
lists: common's 21 missed are the 21-name ledger; client's 44 missed are those 40
ledger-`deferred` rows plus the 4 standing `different` partials (`ListActivitiesStream`,
`ListSchedulesStream`, `PayloadLimitsClient`, `WorkflowUpdateWithStartOptions`), which
this pass did not re-open.

### The 61

**Common (21), all stayed `deferred`.** `CoreMeter`, `CoreOtelMeter`,
`CorePrometheusMeter`, `CoreTelemetry`, `CustomMetricAttributes`, `MetricAttributable`,
`MetricCallBufferer`, `MetricEvent`, `BufferAttributes`, `BufferInstrumentRef`,
`LazyBufferInstrument`, `LazyRef`, `CounterImpl`, `GaugeImpl`, `HistogramDurationImpl`,
`UpDownCounterImpl`, `LazyBoundMetric`, `PayloadVisitable`, `PayloadFieldCollectable`,
`StateMachine`, `StartedPromServer`.

**Client (40).** Stayed `deferred`: `ActivityExecutionInfoLike`, `ActivityIdentifier`,
`ArchivalState`, `AsyncActivityError`, `AsyncActivityHandle`, `CancelNexusOperationInput`,
`ClientConfigExtension`, `ClientConfigExtensionError`, `ClientConfigExtensionRequest`,
`ClientInterceptor`, `ClientKeepAliveOptions`, `ClientNewError`, `ClientPlugin`,
`CompleteAsyncActivityInput`, `CountNexusOperationsInput`, `DescribeNexusOperationInput`,
`DnsLoadBalancingOptions`, `ErasedClientPlugin`, `FailAsyncActivityInput`, `HasArgs`,
`HeartbeatAsyncActivityInput`, `HttpConnectProxyOptions`, `ListNexusOperationsPageInput`,
`ListNexusOperationsPageOutput`, `Next`, `NexusRequestIdAlreadyUsed`, `PluginApplyError`,
`PluginError`, `PluginTarget`, `PollNexusOperationInput`, `PollNexusOperationOutput`,
`ReportAsyncActivityCancellationInput`, `Sealed`, `SharedReplaceableClient`,
`StartNexusOperationInput`, `StartNexusOperationOutput`, `TemporalClientValue`,
`TerminateNexusOperationInput`, `WorkerPluginData`. **Stale blocker, verdict unchanged:**
`RegisterNamespaceOptions`.

### The stale blocker

`RegisterNamespaceOptions` cited "all 15 OperatorService RPCs are absent, so a namespace
cannot be registered." `RegisterNamespace` is a **WorkflowService** RPC
(`crates/protos/.../workflowservice/v1/service.proto:37`). The generated
`WorkflowServiceClient.register_namespace`
(`packages/protos/gen/temporal/api/workflowservice/v1/service.grpc.blood:1746`) exists and
is excluded from the measured surface. `packages/client` still has no wrapper and no
options struct — their struct is `crates/client/src/options_structs.rs:913`; the sibling
that IS wrapped is `Client.list_namespaces` (`packages/client/namespace_rpc.blood:24`).
OperatorService remains 0/15 and is a different service. The same wrong service was cited
for `DeprecateNamespace`, `DescribeNamespace`, `UpdateNamespace`, and `GetSearchAttributes`
in docs/API-AUDIT.md §0.5; those rows were corrected in the same pass. None of them is a
name-table flip. `GetSearchAttributes` is not `SearchAttributeValue`.

### Rejected flips (a rejected flip is the finding)

Each was tried against the #128 rule (do not book `matched` for a subset; a trait whose
shape is not expressible stays `deferred` — the `ActivityExecutionInfoLike` precedent)
and rejected.

| candidate | their symbol | our lookalike | why rejected |
|---|---|---|---|
| `PayloadVisitable` / `PayloadFieldCollectable` | `payload_visitor.rs:44` `visit_payloads_mut`; `:81` `collect_payload_fields` | `encode_payloads` / `visit_fields` (`payload_visitor.blood:145`, `:223`) | free functions do not walk a message. The ported-families cell that lists these names is the overclaim |
| `CoreTelemetry` | `telemetry.rs:51` `fetch_buffered_logs` | `CoreLogBuffer.drain` (`log_export.blood:56`) | a different upstream type, already credited under its own name |
| `CoreMeter` | `metrics.rs:110` (`new_attributes`, `counter`, `histogram`) | `NoOpCoreMeter` (`metric_instruments.blood:471`); `TemporalMeter` (`:427`) | `NoOpCoreMeter` is its own ported name; `TemporalMeter` has no factory methods |
| `TemporalClientValue` | `interceptors.rs:83` (`as_any`) | `temporalio.common.RawValue` | encoded payloads, not an `Any` box. The erased shape is the type |
| `CompleteAsyncActivityInput` (and the three sibling inputs) | `interceptors.rs:1144` | `Client.respond_activity_task_completed` (`activity_task_token_rpc.blood:25`) | the wrapper takes a proto request, not an identifier plus an erased result. The file header still says the handle is not ported |
| `ActivityIdentifier` | `async_activity_handle.rs:68` | `activity_resource_id` (`activity_rpc.blood:74`) | a routing key, not the `{ TaskToken, ByIdWorkflow, ByIdStandalone }` dispatch |
| `ArchivalState` | `options_structs.rs:889` | `temporal.api.enums.v1.ArchivalState` (gen, excluded) | no `temporalio.client.ArchivalState`, no `to_proto`. The `WorkflowExecutionStatus` contrast holds |
| `CounterImpl` (and the three sibling `*Impl` aliases) | `metrics.rs:449` | `Counter` | `Counter` is a different already-credited name; the `OnceLock` cache is still deferred (`metric_instruments.blood:21`) |
| `StateMachine` | `fsm_trait.rs:10` (six associated types) | `MachineError` / `TransitionResult` (`fsm.blood:35`, `:73`); core `Machines.handle_event` | the data types are already acknowledged as ported; the trait is not. Core's dispatch is `TemporalStateMachine`, a different upstream type |
| `ClientKeepAliveOptions` | `options_structs.rs:374` (HTTP/2 ping interval + timeout) | `http.Reader.can_keep_alive`, `http.SseWriter.keepalive` | HTTP/1 reuse and an SSE comment, not the ping pair. No `grpc` keep-alive symbol |
| `DnsLoadBalancingOptions` | `options_structs.rs:392` `resolution_interval` | `http.DnsLookup` | a one-shot `HostLookup` layer, not a re-resolve timer |
| `StartedPromServer` | `prometheus_server.rs:15` (`AbortHandle`) | `std.tasks.CancelSource` | cooperative cancel, not an abort handle. No such struct in the port |

Also re-verified and left `deferred`, blockers spelled as the rows say: the 11 Nexus
names (no Nexus client; docs/NEXUS-SCOPE.md still phases it), the plugin / `Any` /
trait-object cluster (`ClientInterceptor`, `ClientPlugin`, `HasArgs`, `Next`, `Sealed`,
`WorkerPluginData`, `ErasedClientPlugin`, `PluginError`, `PluginApplyError`,
`PluginTarget`, `ClientConfigExtension*`, `ClientNewError`, `ActivityExecutionInfoLike`),
`HttpConnectProxyOptions` (`http.H2Socket.connect` is `(url, policy, roots, config,
deadline)` — no proxy parameter), `SharedReplaceableClient` (`Client` at
`client.blood:15` is a plain value; no generation counter), and `AsyncActivityHandle`
(`activity_task_token_rpc.blood:19` still says the handle is not ported).
`packages/sdk/workflow_replayer.blood:129` `WorkerPlugin` is the replayer plugin, not
`ClientPlugin` — the row's distinction holds.

### The rule this pass adds

**A deferral that names the wrong service is a ledger bug even when the name is still
absent.** "OperatorService is 0/15" was true and irrelevant: `RegisterNamespace` is not
on that service. The check is the proto path, not the absence of some other service.
A similarly-named std symbol (`can_keep_alive`, `DnsLookup`, `CancelSource`) is not the
upstream member either — the members are the contract, and a name collision is how a
false flip gets booked.
