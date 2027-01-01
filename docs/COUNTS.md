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
  the rows whose status is unambiguous from context are marked in place. The
  rest are listed in an appendix that asks the lane owner, rather than guessed.
- The `~378` vs `386` plan discrepancy is **explained** (it is a lane-4
  estimate, not double-counting).
- The PR #16 closed-unmerged fact is **verified** against `gh`, and the merge
  count is restated for `51d0245`.
- The `841 offline` sentence is **explained** — it was a declaration count at
  an earlier commit, not a pass count.

See each section for the detail. The original numbers were not rewritten.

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
| M6 L0-c sticky queues | 3 | 1 | 3 | 1 |
| M6 Lane 1 — worker-driven core_tests (RECONSTRUCTED 2027-01-01) | 38 | 2 | 0 | 0 |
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
| **Total (30 tables, 339 rows)** | **270** | **54** | **13** | **2** |

**Total including the reconstructed Lane 1 table (31 tables, 379 rows): 308 matched ·
56 different · 13 deferred · 2 unclassified.** The reconstruction is listed in the
table above with a `RECONSTRUCTED` marker so it can never be read as contemporaneous;
this total is the only place the two are added together.

270 + 54 + 13 + 2 = 339. This is a sum of rows, not of unique upstream tests.
The same name appears in more than one table (live legs re-cite machine-level
ports; stage 4's `replay_using_wf_function` row is `already matched` from
stage 1 and is inside the 12, not a new port).

Schedules' own sentence ("41 / 43 by name. 34 matched, 7 different, 2
deferred") matches its table: 34 + 7 = 41 named ports, plus 2 deferred rows
with no port name.

Lane 4's heading says "the 11 ported legs". The table has 11 rows (10 matched
+ 1 different). "Ported" there includes the different row.

## Unmarked parity tables

These sections call the table parity and port by name, but the last cell is
not a verdict. Not added to the 270.

| section | rows | what the heading claims |
|---|---:|---|
| M6 L0-b run cache | 21 | "all by name" |
| M6 L0-i replay worker | 8 | "all by name" |
| M6 Lane 7 WorkflowReplayer | 8 | "all by name" |
| Lane 8 stage 1 timer lang | 6 | notes; only row 1 says "matched shape" |
| Lane 8 stage 2a+2b signals + queries | 9 | notes; row 7 says the core query injection is deferred-with-name |
| Lane 8 stage 2c updates | 5 | notes, no verdict word |
| Lane 8 stage 2d cancellation | 9 | notes; row 13 is labeled a divergence |
| Lane 8 stage 2e patches | 5 | notes, no verdict word |
| Lane 8 stage 2c replay + live | 2 | notes, no verdict word |
| **Total** | **73** | |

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

`blood test` on this tree: **858 passed, 43 skipped, 0 failed, 901 executed**.
`git grep -c '^test '` is 901 declarations. One declaration per executed test.
The 43 skips are the live gates (`TEMPORAL_LIVE`, and for the Rust-worker
interop also `TEMPORAL_RUST_WORKER`). This pass did not re-run live.

[M6-PLAN.md](M6-PLAN.md) §5 says **~378** planned parity ports for lanes 0–7.
That column is `0 + 30 + 55 + 27 + 54 + 160 + 54 + 6` = **386**, not 378.
The tilde hides an 8-test drift in the plan itself. Lane 8 is outside that
figure ("94 + ~300 unblocked").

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

## Git cross-check

First-parent history has **67** `Merge pull request #N` commits, numbers 1–68
except **#16**. #16 was closed unmerged ("Docs: lang-slice divergences + audit
refresh"). A "68 PRs" count is the highest number, not the number of merges.

PR numbers the map cites match the merge subjects: #7 `fix/api-surface-hardening`,
#15 `phase2-sdk-lang`, #31 `feat/m6-lane1`, #64 `feat/lane8-stage4`, #65
`feat/lane8-stage5`.

Suite sentences that do not match the tree they were committed with:

- Lane 8 stage 2c (PR #67, `21724d0`) says **841 offline / 42 skipped**.
  That commit has 891 `test "` declarations. 891 − 42 = 849, not 841. Off by 8.
  HEAD is 901 declarations and `blood test` is 858 + 43, which does add up.
  The 10 declarations added in PR #68 (heartbeat + the schedule live leg, one
  of them a skip) explain 849 → 858. They do not explain 841.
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
