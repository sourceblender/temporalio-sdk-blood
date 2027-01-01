# Parity roll-up

Counted 2027-01-01 from [CLONE-MAP.md](CLONE-MAP.md) at `ecfcc1b`, plus the
lint/README commits on `feat/m7-docs`. Rows were not edited to make the totals
add up. Where a later sprint flipped a row and left the earlier cell alone,
both facts are kept.

**M7 bookkeeping pass (2027-01-01, `main` @ `51d0245`).** This document was
re-checked against the tree at `51d0245` and five inconsistencies were closed
or explained. What changed and what did not:

- The 30 contemporaneous status tables and their 339 rows are **unchanged** — the
  totals below still say `ecfcc1b`, and they still do.
- **One table was added**: the M6 Lane 1 parity table, **reconstructed** on
  2027-01-01 from the PR #31 commits and the CLONE-MAP sections the lane's work
  landed in. It is counted on its own line and in its own total so it never
  contaminates the contemporaneous total.
- The 73 unmarked rows are now **categorized** by *why* they are unmarked, and
  **all 73 carry a `status` cell** in the CLONE-MAP: 59 matched · 13 different ·
  1 deferred. The rows whose marking rests on an inference rather than on the
  CLONE-MAP's own explicit statement are listed in an appendix that asks the
  lane owner, rather than guessed.
- The `~378` vs `386` plan discrepancy is **explained**: the §5 table's column
  sums to 386, the total cell says 378, and the 8-test gap is **lane 4**
  (the table's `~54` vs the subsection's `~46`, where 46 excludes the
  `worker/mod.rs` 8). It was internal to the plan's first commit `d106654` —
  not double-counting, not drift between sprints.
- The PR #16 closed-unmerged fact is **verified** against `gh`, and the merge
  count is restated for `51d0245`.
- The `841 offline` sentence is **explained** — it was a declaration count at
  an earlier commit, not a pass count.

See each section for the detail. The original numbers were not rewritten.

**Drift pass (2027-01-01, `bb24de2`, branch `feat/drift-fixes`).** The
[ledger-audit](../docs/LEDGER-AUDIT.md) (§2 C8, §6a, §6e) flagged four numbers in this
document that read as current but were not. All four were re-derived and fixed here; no
code changed.

- **The status-table total row** (§"Status tables") said **339 rows / 270 / 55 / 13 / 1**
  while the 31 visible body rows summed to **379 / 308 / 57 / 13 / 1** — an internal
  arithmetic contradiction. Both figures were legitimate at their own scope, and the
  document already drew that distinction: the **339** is the **contemporaneous** total
  (the 30 tables that existed at `ecfcc1b`), the **379** is the **inclusive** total (those
  30 plus the reconstructed Lane 1 table). The reconstructed row sat *inside* the 30-row
  body, so the body did not sum to the total. It now has **its own block below the
  total**, and each total sums the rows above it. The two scopes are labelled inline
  and in a table of their own.
- **"924 declarations at HEAD"** (§"Suite arithmetic") → **1037** at `bb24de2`, with
  `blood test` giving **991 passed / 46 skipped / 0 failed**. The `51d0245` figures are
  kept as the dated snapshot they are.
- **"48 `std.test.skip` call sites"** → **50** (the skips are 46 today).
- **"73 PRs, 72 merged, 1 closed-unmerged"** → **84 PRs, 83 merged, 1 closed-unmerged
  (#16)** at `bb24de2`. The *structure* is unchanged. A note now records the **`gh`
  paging trap** — the naive `gh pr list --state merged --json number --jq length`
  returns **30**, not 83, because `--jq length` counts the *page*, not the result set.

## How a row was counted

A **status table** is a CLONE-MAP markdown table whose last cell is
`matched`, `different`, or `deferred` (a leading `**` or `already ` is
stripped; `matched — note` counts as matched). Two rows in those tables are
**unclassified**: they explain an exclusion (`not this slice`, `not
sticky-specific`) and are not a verdict.

Not folded into that total:

- File-mapping tables (`file | their source`).
- `name | status` rows whose status is `ported` (L0-k builder helpers, 9) and
  the RPC-widening table whose status is `ported` (6 RPCs, already in the
  README's 28).
- The Lane 8 stage 5 **builder field** table (`landed` / `landed subset` /
  `deferred`). It is a field inventory, not a test table. 5 landed (one of
  them `landed subset` — build-id only), 6 deferred.
- Tables headed "Parity" that have **no status cell** (notes column, or no
  status column at all). Listed under "Unmarked parity tables". Calling them
  matched would be smoothing.

Deferred **ledgers** (`their leg | blocked on`) are a third list. A cell that
a later sprint rewrote to `closed` / `LANDED` is a flip, not a current
deferral. A cell a later sprint contradicted without editing is a stale cell.
Neither is added on top of the status-table total.

## Status tables

| lane (CLONE-MAP heading) | matched | different | deferred | unclassified |
|---|---:|---:|---:|---:|
| M5b-2a-1 patch + upsert machines | 5 | 0 | 0 | 0 |
| M5b-2a-2 local-activity machine | 6 | 0 | 1 | 0 |
| M5b-2b update protocol | 9 | 0 | 0 | 0 |
| M5b-2b M2 queries | 7 | 0 | 0 | 0 |
| M5b-2b M3 paging carry-over | 1 | 0 | 0 | 0 |
| M5b-2b M4 live update + query | 2 | 0 | 0 | 0 |
| M5b-2b update handle | 4 | 1 | 0 | 0 |
| M6 L0-a mock poll harness | 3 | 0 | 0 | 0 |
| Cancel-workflow command machine | 4 | 0 | 0 | 0 |
| M6 L0-g activity heartbeat machinery | 13 | 0 | 0 | 1 |
| Payload limits | 6 | 0 | 0 | 0 |
| M6 L2 worker-lifecycle | 15 | 1 | 0 | 0 |
| M6 L0-c sticky queues | 3 | 2 | 3 | 0 |
| M6 Lane 1 GAP-3/4/5 | 7 | 0 | 0 | 0 |
| M6 Lane 4 activity-task core_tests | 10 | 1 | 0 | 0 |
| M6 Lane 5 client unit tests | 48 | 15 | 0 | 0 |
| M6 Lane 5b client unit tests | 9 | 16 | 0 | 0 |
| M6 Lane 3b update-protocol core_tests | 16 | 1 | 0 | 0 |
| M6 L0-j event groups | 7 | 2 | 1 | 0 |
| M6 L0-d tuner | 4 | 2 | 3 | 0 |
| M6 Lane 5c live integ | 4 | 6 | 0 | 0 |
| Schedules client surface | 34 | 7 | 2 | 0 |
| M6 Lane 3 local-activity core_tests | 17 | 0 | 0 | 0 |
| M6 Lane 8 live feature matrix | 5 | 0 | 0 | 0 |
| Poll rate limiter | 6 | 0 | 0 | 0 |
| Gap fixes 3 — dropped-completion metadata | 3 | 0 | 0 | 0 |
| Gap fixes 3 — failing-completion seam | 1 | 0 | 0 | 0 |
| Lane 8 stage 4 replay.rs | 12 | 0 | 1 | 0 |
| Lane 8 stage 5 interceptor tests | 7 | 0 | 0 | 0 |
| Worker heartbeat | 2 | 1 | 2 | 0 |
| **Total — the 30 CONTEMPORANEOUS tables** | **270** | **55** | **13** | **1** |
| *(30 tables · 339 rows — the sum of the 30 rows above)* | | | | |

**Plus the reconstructed Lane 1 table** — 1 more table, 40 more rows:

| lane (CLONE-MAP heading) | matched | different | deferred | unclassified |
|---|---:|---:|---:|---:|
| M6 Lane 1 — worker-driven core_tests (RECONSTRUCTED 2027-01-01) | 38 | 2 | 0 | 0 |

**Total — all 31 tables (contemporaneous + reconstructed): 379 rows — 308 matched ·
57 different · 13 deferred · 1 unclassified.**

**Why there are two totals, and which is which.** The two numbers are **both correct
at their own scope**, and neither is a smoothing of the other:

| scope | tables | rows | matched | different | deferred | unclassified |
|---|---:|---:|---:|---:|---:|---:|
| **contemporaneous** — the 30 tables that existed at `ecfcc1b` | 30 | **339** | **270** | **55** | **13** | **1** |
| **inclusive** — those 30 plus the reconstructed Lane 1 table | 31 | **379** | **308** | **57** | **13** | **1** |

The reconstructed Lane 1 table was **added on 2027-01-01** by the M7 bookkeeping pass
(reconstructed from PR #31's own commits + the CLONE-MAP sections the lane's work landed
in). It is **not contemporaneous** — it did not exist when the 339 rows were counted —
so it is kept in its own block, with its own line, and the 30 contemporaneous rows sum
to the contemporaneous total. The difference between the two totals is exactly that
one table: **+40 rows (38 matched + 2 different)**.

*(Re-derived 2027-01-01 at `bb24de2`: the 30 body rows sum to 339 / 270 / 55 / 13 / 1
and the 31 rows sum to 379 / 308 / 57 / 13 / 1 — so the two totals above are the two
scopes' own sums, and each is arithmetically exact. Before this pass the reconstructed
row sat INSIDE the 30-row body, so summing the visible body gave 379 while the total
row said 339 — an internal contradiction, not two scopes. The row has been moved out
of the body so each total row sums the rows above it.)*

**The L0-c row's verdict changed on 2027-01-01** (docs/API-AUDIT.md §7.8 item 2): the
`wft_poller.rs` timeout / shutdown / poll-error row's status cell was a prose note
("not sticky-specific; the existing poller tests cover the same stream behavior"),
so it counted as **unlabeled**. It now carries the verdict **different** — the three
behaviors are covered by named port tests, but upstream's `new_wft_poller` stream
wrapper is not ported. That moves one row from `unclassified` to `different`; the
matched / deferred counts are unchanged. The one remaining `unclassified` row is
L0-g's `per_worker_ratelimit` ("not this slice (rate limiter, not heartbeats)") — an
exclusion note, not a verdict, and not a row to mark.

### The 9 formerly-unmarked tables (marked 2027-01-01, M7 bookkeeping)

These 9 tables were **not** in the 30. On 2027-01-01 each was given a `status`
column in the CLONE-MAP and folded in. They are listed separately so the
contemporaneous total above is never disturbed.

| lane (CLONE-MAP heading) | matched | different | deferred | unclassified |
|---|---:|---:|---:|---:|
| M6 L0-b run cache | 20 | 1 | 0 | 0 |
| M6 L0-i replay worker | 6 | 2 | 0 | 0 |
| M6 Lane 7 WorkflowReplayer | 7 | 1 | 0 | 0 |
| Lane 8 stage 1 timer lang | 4 | 2 | 0 | 0 |
| Lane 8 stage 2a+2b signals + queries | 7 | 1 | 1 | 0 |
| Lane 8 stage 2c updates | 5 | 0 | 0 | 0 |
| Lane 8 stage 2d cancellation | 3 | 6 | 0 | 0 |
| Lane 8 stage 2e patches | 5 | 0 | 0 | 0 |
| Lane 8 stage 2c replay + live | 2 | 0 | 0 | 0 |
| **Total (9 tables, 73 rows)** | **59** | **13** | **1** | **0** |

**Everything the roll-up knows, at `51d0245` + the M7 submission-prep pass: 40 tables,
452 rows — 367 matched · 70 different · 14 deferred · 1 unclassified.**
367 + 70 + 14 + 1 = 452. This is
still a sum of rows, not of unique upstream tests (the same caveat as the
339-row total), and it now includes the 40 reconstruction rows, which are marked
as such in the table above.

270 + 54 + 13 + 2 = 339. This is a sum of rows, not of unique upstream tests.
The same name appears in more than one table (live legs re-cite machine-level
ports; stage 4's `replay_using_wf_function` row is `already matched` from
stage 1 and is inside the 12, not a new port).

Schedules' own sentence ("41 / 43 by name. 34 matched, 7 different, 2
deferred") matches its table: 34 + 7 = 41 named ports, plus 2 deferred rows
with no port name.

Lane 4's heading says "the 11 ported legs". The table has 11 rows (10 matched
+ 1 different). "Ported" there includes the different row.

## Unmarked parity tables — RESOLVED 2027-01-01 (M7 bookkeeping)

These sections call the table parity and port by name, but the last cell was not
a verdict. **All 9 tables now carry a `status` column** (added 2027-01-01 in the
CLONE-MAP). **73 rows: 59 matched · 13 different · 1 deferred · 0 unmarked.**

**Why they were unmarked — two distinct causes, and they need different fixes:**

| cause | tables | rows | the fix |
|---|---:|---:|---|
| **No status column at all** — the table's last column is metadata (`rstest cases` / `cases`) | 2 | 29 | a `status` column was added; the verdict came from the section's own heading ("the N ported legs … all by name") plus the section's divergence entries |
| **A status column, but the last cell is prose** — the table has a `notes` column whose cell describes the leg instead of naming a verdict | 7 | 44 | a `status` column was added; the verdict came from the row's own note (a note that says *matched shape*, *the divergence*, *deferred-with-name* …) or from a dated divergence entry that names that exact leg |

| section | rows | unmarked because | marked |
|---|---:|---|---|
| M6 L0-b run cache | 21 | no status column (last col = `rstest cases`) | 20 matched, 1 different |
| M6 L0-i replay worker | 8 | no status column (last col = `cases`) | 6 matched, 2 different |
| M6 Lane 7 WorkflowReplayer | 8 | prose `notes` column | 7 matched, 1 different |
| Lane 8 stage 1 timer lang | 6 | prose `notes` column | 4 matched, 2 different |
| Lane 8 stage 2a+2b signals + queries | 9 | prose `notes` column | 7 matched, 1 different, 1 deferred |
| Lane 8 stage 2c updates | 5 | prose `notes` column | 5 matched |
| Lane 8 stage 2d cancellation | 9 | prose `notes` column | 3 matched, 6 different |
| Lane 8 stage 2e patches | 5 | prose `notes` column | 5 matched |
| Lane 8 stage 2c replay + live | 2 | prose `notes` column | 2 matched |
| **Total** | **73** | | **59 matched · 13 different · 1 deferred** |

**The 13 `different` rows and why** — each one is a divergence the CLONE-MAP
already records; none is a gap:

| row | the divergence the CLONE-MAP records |
|---|---|
| L0-b row 7 `lots_of_workflows` | "runs at `max_cached_workflows = 10` (not their 0) with one sequential loop replacing their five fan-out pollers — the 0-mode auto-eviction (first divergence) makes their exact shape unrepresentable; the churn it proves is the same" |
| L0-i row 5 `replay_matches_live_activations` | "compares job names + resolution identity, not full proto equality — the proto structs carry no `Eq`" |
| L0-i row 8 `local_activity_queued_before_eviction_runs_only_for_rebuilt_run` | the `force_new_wft` divergence — the port's normal report path reduces their `due_to_heartbeat_timeout \|\| (can_report_eviction && outstanding_las)` rule |
| Lane 7 row 2 `workflow_replayer_replays_incomplete_workflow` | "their `waiting` query → the history-polling sync stand-in" |
| stage 1 row 2 `core_tests/workflow_tasks.rs::single_timer` | "their core leg HAND-PLAYS the commands; ours drives the real fn through `drive_activation_for`" — a different assertion strategy, the same observable |
| stage 1 row 4 `workflow_context.rs`'s `random()` | "the random stream is `std.rand`, not their PCG … their `random<T>` is generic over the sealed `WorkflowRandomValue` trait; this slice reduces it to `u64` draws" |
| stage 2a+2b row 6 `non_legacy_query_should_see_state_after_workflow_advances` | "the persisted state is the SIGNAL DELIVERY RECORD … the counter DERIVED from the delivery record" |
| stage 2d rows 1, 5, 6, 7, 8, 9 | the cancellation divergences: "the token propagates by PULL, not PUSH"; "the cancellation termination is a workflow FAILURE" (a `WorkflowYield.Failed` carries the reason message); "the weak-upgrade / dropped-child callback has no analogue"; "the parent's cancellation reaches the child on read, not by callback"; "the explicit `TimerOptions.cancellation_token` REPLACES the root inheritance" |

**The 1 `deferred` row**: stage 2a+2b row 7 — the replayer legs' `waiting`
query. Its own note says "the core replay historator injects no queries into its
poll responses (a CORE gap — deferred-with-name), so the leg rides
`drive_activation_for` directly". The CLONE-MAP's own divergence entry repeats it:
"the `waiting`-query leg rides the executor, not the replay worker".

**Rows whose status was NOT guessed.** Every row in these 9 tables carries a
verdict, but the verdict for the `matched` rows is *inherited from the section's
own text* (the heading's "all by name" / "the N ported legs", or the row's own
note), not re-derived from a fresh upstream diff — the same discipline the
reconstructed Lane 1 table follows. The rows where the section text is
**thinner** — where no heading claim and no divergence entry speaks to the row
directly — are the ones to read with care:

- **stage 2c (5 rows) and stage 2e (5 rows)** — the headings are "the update
  dispatch" / "the patch dispatch", with no "all by name" claim and no per-row
  divergence. Their rows are marked `matched` because each row's note describes
  the leg's observable being ported and the section's "Deferred-with-reason"
  list names **none** of them. That is an absence-of-deferral argument, not a
  positive claim. **Needs the lane owner to confirm.**
- **stage 2d rows 2, 3, 4** — their notes describe the observable but no
  divergence entry names them; marked `matched` on the same absence-of-deferral
  argument. **Needs the lane owner to confirm.**
- **stage 1 row 3** (`workflow_context.rs`'s `workflow_time()` API) — the row
  says "(no dedicated test)", so there is no upstream test to be matched to. It
  is marked `matched` as a port-only surface row. **Needs the lane owner to
  confirm** whether port-only surface rows should carry a verdict at all
  (API-AUDIT §7.6 item 3 already flags the same question for L0-j's
  `local_activity_marker_records_activation_index`).

### Appendix — unmarked rows needing lane-owner confirmation

**Nothing in the 73 is left without a status cell.** The 73 were marked; this
appendix lists the rows whose marking rests on an inference rather than on the
CLONE-MAP's own explicit statement, so a lane owner can confirm or correct them
without re-reading the whole table.

| table | rows to confirm | why it needs confirmation |
|---|---|---|
| Lane 8 stage 2c — the update dispatch | 1–5 (all) | no "all by name" heading claim; the verdict rests on the absence of a deferral in the section's own "Deferred-with-reason" list |
| Lane 8 stage 2e — the patch dispatch | 1–5 (all) | same |
| Lane 8 stage 2d — the cancellation machinery | 2, 3, 4 | same |
| Lane 8 stage 1 — the lang SDK: timer lang support | 3 | a port-only surface row ("no dedicated test" upstream) — it may not belong in a parity count at all |
| M6 Lane 1 — the reconstructed table | the GAP-9 seven-name list | the "7 tests" is the CLONE-MAP's own number; only 3 of the 7 are individually annotated in the tree. The same gap API-AUDIT §7.6 item 1 flags for the 20 `SkipOutstanding` legs |

**None of these are counted as anything.** The roll-up's totals are the 30
contemporaneous tables plus the reconstructed Lane 1 table; the 73 are a
**separate** population that the roll-up reports as its own line, exactly as the
original COUNTS.md did.

### M6 Lane 1 (PR #31) — RECONSTRUCTED 2027-01-01

The Lane 1 section had no parity table; it was prose plus a gap ledger, and the plan's
~30 worker-driven tests were not in the 339. A table was **reconstructed** on 2027-01-01
(M7 bookkeeping) from the merge's own six commits, the CLONE-MAP sections the lane's work
landed in (the GAP-3/4/5 table, the cancel-workflow machine table, the deferred-ledger
harvest) and the test names in the tree. It is now the
`M6 Lane 1 — worker-driven core_tests` row of the status table: **40 rows, 38 matched,
2 different, 0 deferred**, over 38 upstream tests.

**This is a reconstruction, and it is counted separately from the 30 contemporaneous
tables.** The 38 matched rows are inherited verdicts, not a fresh upstream diff; two of
them carry caveats the table spells out (the GAP-9 run-retention setup on 7 legs, and
`use_compatible_version_flag` being a partial port). The 7 GAP-3/4/5 rows remain a
**separate, contemporaneous** table — they are a later sprint's verdict on 7 legs Lane 1
never gave a status cell, so they are not a second count of the reconstruction. See
[CLONE-MAP.md](CLONE-MAP.md) §"M6 Lane 1 — worker-driven core_tests via the mock harness"
for the row-by-row evidence and the open caveat (the GAP-9 seven-name list).

## different → matched flips

Each flip once, attributed to the sprint that changed the verdict. The earlier
cell was **not** edited unless the note says so. The status-table totals above
still count the old cell, so a flip is not added again to the 270.

| upstream name | was | fixing sprint | earlier cell updated? |
|---|---|---|---|
| `received_request_not_sent_again_when_retries_disabled` | different (Lane 5) | gap-fixes, PR #45 | no — Lane 5 row still says different |
| `unsent_request_retried_when_retries_disabled` | different (Lane 5) | gap-fixes, PR #45 | no |
| `activity_not_found_returns_ok` | deferred (Lane 4 ledger, gap 3) | gap-fixes, PR #45 | no |
| `max_tq_acts_set_passed_to_poll_properly` | deferred (Lane 4 ledger, gap 4) | gap-fixes, PR #45 | no |
| `cant_complete_activity_with_unset_result_payload` | deferred (Lane 4 ledger, gap 6) | gap-fixes, PR #45 | no |
| `max_worker_acts_per_second_respected` | deferred (Lane 4 ledger, "deferred with the tuner") | poll rate limiter, PR #58 | no — rate-limiter table says matched |
| `patch_after_discarded_first_task_rejection_replays` | different (Lane 3b row 15, replay half) and deferred (Lane 3b ledger) | gap-fixes 3, PR #62 | no — both earlier cells remain |
| `lang_flag_selection_after_discarded_first_task_rejection_matches_replay` | deferred (Lane 3b ledger) | gap-fixes 3, PR #62 | no |
| `cached_replay_of_other_workers_task_ignores_discarded_lang_flags` | deferred (Lane 3b ledger) | gap-fixes 3, PR #62 | no |
| `la_resolution_after_wft_not_found_during_eviction` | deferred (L0-b ledger and Lane 3 ledger) | gap-fixes 3, PR #62 | no |
| `update_with_start_error_attributes_start_already_started` | deferred (Lane 5 ledger) | proto status-details, PR #66 | yes — cell rewritten `closed` |
| `update_with_start_error_attributes_update_failure` | deferred (Lane 5 ledger) | proto status-details, PR #66 | yes |
| `update_with_start_error_skips_successful_start` | deferred (Lane 5 ledger) | proto status-details, PR #66 | yes |
| `histories_without_activation_indices_replay_unchanged` + continue sibling | deferred (L0-i ledger, one row, two gold tests) | Lane 7 (`0167ed4`) | yes — cell rewritten LANDED |
| `local_activity_fanout_replay` | deferred (L0-i ledger) | Lane 7 (`0167ed4`) | yes |
| `chunking_mode_is_chosen_only_on_first_completion` | deferred (L0-i ledger) | Lane 7 (`b533a55` + `0167ed4`) | yes |
| `HistoryFeeder` / `HistoryFeederStream` | deferred (L0-i ledger; a surface, not a test) | Lane 7 (`3783a3d` + `0167ed4`) | yes |
| `sends_appropriate_sticky_task_queue_responses` | deferred (L0-b ledger) | L0-c | yes — cell rewritten "landed in L0-c"; L0-c table says matched |

18 rows. The three `update_with_start_error_*` names are also bundled as one
"closed" row in the Lane 5b ledger; that bundle is the same flip, not a second.

Not counted as flips:

- `start_workflow_reports_memo_serialization_errors` — gap-fixes says matched
  for the failure path only, and pins it under a new name
  (`gf_start_workflow_reports_memo_serialization_errors`) because the Lane 5
  name was already taken. The Lane 5 row still says different. Partial.
- `activity_poll_timeout_retries` — Lane 4 already said matched. Gap-fixes
  removed the four-slot workaround and re-matched it at cap 1. Same verdict.
- GAP-3/4/5's seven matched rows — Lane 1 never gave them a status cell, so
  there is no different-cell to flip. The section says the workaround steps
  were removed.
- Lane 5's "~43 `schedules.rs` tests" ledger row still says the schedule RPCs
  are unported. The schedules table is the current verdict (34 / 7 / 2). The
  ledger is stale; it is not a second count of those 43.

## Suite arithmetic

**At `main` @ `51d0245` (re-measured 2027-01-01, M7 bookkeeping): `blood test`
gives 880 passed, 44 skipped, 0 failed, 924 executed.** `git grep -c '^test "'`
is 924 declarations, and `blood test --list` lists 924 — one declaration per
executed test, in both directions. The 44 skips are the live gates
(`TEMPORAL_LIVE`, and for the Rust-worker interop also `TEMPORAL_RUST_WORKER`).
This pass did not re-run live.

*Re-measured 2027-01-01 at `bb24de2`:* **`blood test` gives 991 passed, 46 skipped,
0 failed, 1037 executed** (1037 declarations; `blood test --list` lists 1037). The 46
skips are the live gates — **45 live-gated legs** (23 `temporalio.client.live` /
.live integ, 15 `temporalio.core.live`, 8 `temporalio.sdk.live`) plus the **1**
`TODO(envelope)` leg (the 4 MiB h2 send cap). With `TEMPORAL_LIVE=1` against a dev
server: **1035 passed, 5 skipped** (4 Rust-worker-gated + the same envelope leg), 0
failed.

The numbers this section originally quoted — **858 passed, 43 skipped, 901
executed** — were the tree at `ecfcc1b` (PR #68), not at HEAD. They are correct
for `ecfcc1b` and are left in place; the 924 / 880 / 44 above is the `51d0245`
figure, and the 1037 / 991 / 46 is the `bb24de2` one.

### The `~378` vs `386` plan discrepancy — RESOLVED 2027-01-01

[M6-PLAN.md](M6-PLAN.md) §5 says **~378** planned parity ports for lanes 0–7.
That column is `0 + 30 + 55 + 27 + 54 + 160 + 54 + 6` = **386**, not 378.

**386 is the number the plan's own column sums to; 378 is what the plan's total
cell says. The 8-test difference is lane 4, and it is neither double-counting nor
estimate drift — it is two different numbers for the same lane inside one
document, and it was wrong in the plan's very first commit.** The §5 table gives
lane 4 as **~54**; lane 4's own subsection (§3, "Lane 4 — the activity worker")
says **"Value: ~46 tests"**, and its own file table sums to 29 + 5 + 7 + 5 + 8 =
54 — the last row (`worker/mod.rs`, "the 8 unported config legs") is listed under
"**Also in this lane:**", i.e. *outside* the 46. So `30 + 55 + 27 + **46** + 160 +
54 + 6` = **378** (the subsection values) while `30 + 55 + 27 + **54** + 160 + 54 +
6` = **386** (the §5 table's cells): the author summed the subsection "Value:"
lines, wrote the result into the table's total row, and then wrote a different
number in the table's lane-4 cell. **The §5 table is the more accurate of the
two** — it carries lane 4's `worker/mod.rs` 8 legs — and the total row is the one
that is off by 8.

**Not double-counting, and not drift between sprints.** The plan table was written
once, in `d106654` ("docs/M6-PLAN: the parity-sweep worklist"), and §5's lane cells
were never edited afterwards — the only later M6-PLAN commits (`3fd10e3`,
`54e3a61`) touch the L0-k fixture counts, not §5. So the 8-test disagreement was
**internal to the original commit** and has been there since the plan landed. A
"fix the number" edit would be a change to the plan's own historical estimate;
this section records the discrepancy and its cause instead.

Lane 8 is outside that figure ("94 + ~300 unblocked").

858 is not a recount of 378.

- The 378/386 is an estimate of **upstream tests** in lanes 0–7. The status
  tables are rows that were actually written, including lanes the plan put
  outside M6 (lane 8, schedules, heartbeat, gap-fix follow-ups) and excluding
  Lane 1's missing table.
- **Machinery tests** are in the 901 and were never in that column: transition
  coverage, history-builder helpers, mock-poll harness, codec and retry unit
  tests, the proto round-trips. L0-k's nine `ported` builder helpers are this
  kind of row.
- **Multi-case legs** move the counts both ways. One upstream rstest becomes
  one Blood test that loops the cases (`workflow_replayer_returns_every_outcome_in_order`
  folds 3; `replay_flag_is_correct` runs both timer counts in one test; L0-b
  records `1/2`, `3/3`, `2/2` inside a single test). The other direction also
  happens: `update_waits_for_acceptance` is four Blood tests, one per rstest
  case. Folding makes the suite smaller than the upstream case count; splitting
  makes it larger. Neither is the main reason 858 exceeds ~378. The main reason
  is machinery plus the lanes the plan did not put in the 378.

### Footnote — "841 offline" vs 891 declarations (Lane 8 stage 2c)

The Lane 8 stage 2c section (PR #67, `21724d0`) says **841 offline / 42
skipped**. That commit has **891** `test "` declarations, and `blood test` at
`22f5733` (the branch tip it merged) gives **849 passed + 42 skipped = 891
executed**. 891 − 42 = 849, not 841.

**The 841 is not a pass count at all — it is the declaration count at an
earlier commit, and it was labelled "offline".** The stage 2c branch's own
history:

| commit | what it is | declarations | `blood test` |
|---|---|---:|---|
| `dc870e1` | the stage 2c+2d+2e **dispatch** (before the proof legs) | **841** | 841 executed, 800 passed, 41 skipped |
| `ee99b13` | + the **proof legs** (the 20 update/cancel/patch legs) | 861 | — |
| `22f5733` | + `origin/main` merged in (PR #66's proto closure) | **891** | **849 passed, 42 skipped** |

`blood test` at `dc870e1` reports `picked=841 executed=841 passed=800
skipped=41` — so **841 is that commit's declaration count**, and the section's
sentence "841 offline / 42 skipped" mixed that number with the *later* commit's
skip count (42, which is the `22f5733` figure). The two halves of the sentence
are from two different commits.

**Why declarations ≠ passes.** A `test "..." { … }` declaration is one test
*block*; it may contain several assertions and may run a loop over several
upstream cases. The offline pass count is the declarations **minus the
live-gated skips**, and the skips are gated at runtime, not at declaration time:

- `std.test.skip` fires when `TEMPORAL_LIVE` is unset (and, for the Rust-worker
  interop legs, when `TEMPORAL_RUST_WORKER` is unset too). A block that skips is
  still **executed** — it is counted in `executed`, not in `passed`.
- The skips are also **per-package scoped**: the live legs live in
  `packages/core`, `packages/client` and `packages/sdk`, and
  `blood test packages/core` counts only that package's declarations and
  skips.
- A single block can carry more than one skip site (the `TEMPORAL_LIVE` gate and
  the `TEMPORAL_RUST_WORKER` gate), but it reports **one** skip.

At `22f5733` there are 46 `std.test.skip` call sites and 42 skipped tests —
the difference is blocks whose skip site is behind a branch that does not run
(the Rust-worker interop legs are skipped for the *other* reason first).

**The verified arithmetic**, one command each:

```
blood test --list            # at 22f5733: listed=891 picked=891 executed=0
blood test                   # at 22f5733: picked=891 executed=891 passed=849 skipped=42
```

`listed == picked == executed` and `passed + skipped == executed`, so
**declarations = executed = passes + skips**, with no third quantity. The
"841 offline" of the stage 2c sentence is a stale declaration count, and 42 is
a skip count from a later commit; neither number is wrong on its own, but the
sentence pairs them as if they came from one run.

**At HEAD the same identity holds**, with the live gates still closed:

```
git grep -c '^test "' -- '*.blood'   # 924 declarations
blood test --list                    # listed=924 picked=924 executed=0
blood test                           # picked=924 executed=924 passed=880 skipped=44
```

924 = 880 + 44. There are 48 `std.test.skip` call sites in the tree against 44
skipped tests, for the same reason as at `22f5733`.

*Re-derived 2027-01-01 at `bb24de2`.* The block above is the `51d0245` measurement; the
identity still holds, with new figures:

```
git grep -c '^test "' -- '*.blood'   # 1037 declarations
blood test --list                    # listed=1037 picked=1037 executed=0
blood test                           # picked=1037 executed=1037 passed=991 skipped=46
```

1037 = 991 + 46. There are **50** `std.test.skip` call sites in the tree against the 46
skipped tests, for the same reason as at `22f5733` (a site can gate several cases, and a
looping test can gate one case for several upstream cases).

*(This branch — `feat/drift-fixes` — adds the three ContinueAsNew preservation legs, so
its own tree is **1040 declarations / 994 passed / 46 skipped**.)*

## Git cross-check — RE-VERIFIED 2027-01-01 against `gh`

**PR #16 is closed and was never merged.** `gh pr view 16` reports
`state: CLOSED`, `mergedAt: null`, `closedAt: 2027-01-01T02:36:30Z`, title
"Docs: lang-slice divergences + audit refresh". The same title was **re-submitted
as PR #17 and merged** 51 seconds later (`mergedAt: 2027-01-01T02:37:21Z`) — so
#16's work IS in the tree, under a different PR number.

**The merge count, restated.** The counts below are **per tree**, because
`origin/main` moves:

| tree | first-parent `Merge pull request #N` commits | PR numbers |
|---|---:|---|
| `ecfcc1b` (PR #68) — what the original text measured | **67** | 1–68 except #16 |
| `51d0245` (PR #71) — this branch's base | **70** | 1–71 except #16 |
| `9536927` (PR #73) — `origin/main` as of that pass | **72** | 1–73 except #16 |
| `bb24de2` (PR #84) — `origin/main` as of 2027-01-01 | **83** | 1–84 except #16 |

The "67" in the original text was correct for `ecfcc1b`; PRs #69–#71 landed
since, and #72–#73 after that. **At every one of those trees the PR numbers run
1..N with exactly one gap, #16.** **A "68 PRs" count is the highest number, not
the number of merges** — that sentence in the original text is right and is kept.

`gh pr list --state all` confirms it: **#16 is the only PR in the repository that
is not merged**.

**The current count (re-verified 2027-01-01 at `bb24de2`): 84 PRs, 83 merged, 1
closed-unmerged (#16).** The *structure* has held at every tree — the PR numbers run
1..N with exactly one gap, #16 — so only the total moves.

```sh
gh pr list --state all --limit 300 --json number,state,mergedAt --jq 'length'   # -> 84
gh pr list --state merged --limit 300 --json number --jq 'length'                 # -> 83
gh pr list --state closed --limit 300 --json number,mergedAt \
  --jq '[.[] | select(.mergedAt == null)]'                                       # -> [#16]
```

> **A paging trap worth a footnote.** The naive `gh pr list --state merged --json number
> --jq length` returns **30**, not 83. `gh`'s default page size is 30 and `--jq length`
> counts the rows of the **page**, not of the whole result set. Passing `--limit 300`
> fixes it. A "30 merged PRs" figure read off the default call is an artifact of paging,
> not a count — and it is easy to mistake for one because 30 is a plausible-looking
> number. The same trap applies to `--state all` (the default call returns 30 there
> too). Always check `--limit`.

**The root README carries no PR count.** It was checked: `README.md` and
`docs/README.md` mention no PR number and no merge count, so there is no
"68 PRs" claim to correct there. The claim this item refers to lives in this
document's "Git cross-check" section, and it is corrected above.

**PR numbers the map cites — re-verified against `gh`, all match:**

| cited | `gh` state | `gh` title |
|---|---|---|
| #7 | MERGED | Harden the client/common public surface (API-AUDIT polish pass) |
| #15 | MERGED | Lang SDK: temporalio.sdk hello-world slice (their crates/sdk) |
| #31 | MERGED | M6 Lane 1: 38 worker-driven core_tests through the mock harness |
| #45 | MERGED | Gap-fix sprint: all 6 production gaps fixed, 6 deferred tests matched |
| #58 | MERGED | PollRateLimiter: both rate paths, 3 legs un-deferred (769 tests) |
| #62 | MERGED | Gap sprint 3: completion seams — 4 legs, 1 dissolved finding (792 tests) |
| #64 | MERGED | Lane 8 stage 4: fake-sdk harness — 11 replay.rs legs, reusable drive (811 tests) |
| #65 | MERGED | Lane 8 stage 5: builder breadth + interceptors-as-data — 821 tests |
| #66 | MERGED | Proto closure: google.rpc + errordetails — 8 legs, 2 named gaps closed (829) |
| #67 | MERGED | Lane 8 stages 2c-2e: lang updates, cancellation, patches — 21 legs (849 tests) |
| #68 | MERGED | Worker heartbeat + schedules LIVE proof — 858 tests, executor question closed |

Suite sentences that do not match the tree they were committed with:

- Lane 8 stage 2c (PR #67, `21724d0`) says **841 offline / 42 skipped** —
  **explained in the "Suite arithmetic" section above**: 841 is `dc870e1`'s
  declaration count (before the proof legs), not a pass count, and 42 is
  `22f5733`'s skip count; the two halves of the sentence come from two
  different commits.
- Worker-heartbeat divergence says "the 849 suite does not grow an RPC."
  The suite on that commit is 901 declarations / 858 passes. The sentence is
  about poll paths not sending the new RPC, which is still true; the number
  is not.

Stale ledgers (verdict moved, cell not):

- Lane 5 deferred ledger: five schedule RPCs "have no client wrapper" — RPC
  widening 2 and the schedules surface landed them. `SignalWithStart` "is not
  ported" — RPC widening 2 ported it. The test `signal_with_start_workflow_encodes_memo`
  can still be blocked on interceptors; the RPC sentence cannot.
- Lane 4, L0-b, Lane 3, and Lane 3b ledgers still list the flip-table names
  above as blocked.
- L0-i's heading is still "Deferred (blocked)" after four cells were rewritten
  LANDED.

## Machine count — 15 tables / 170 rows (2027-01-01, `feat/modify-workflow-properties`)

`ModifyWorkflowPropertiesMachine` is the 15th live machine (Nexus still phased). The README
how-commands reproduce the new numbers: `rg -c 'pub const [A-Z_]+_TRANSITIONS'
packages/core/machines.blood` → 15, `rg -c 'covered_transition\(' packages/core/machines.blood`
→ 170 (the function definition is included, the same way 168 included it). The historical
tables above are not rewritten.
