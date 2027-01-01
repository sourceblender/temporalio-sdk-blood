# M6 — the parity sweep: worklist for fanning out to parallel lanes

Source oracle: `~/Projects/sdk-rust` @ `5aee6c9` (READ-ONLY). Port target: `temporalio-sdk-blood`
@ `96239a2` (`origin/main`).

M6 is the "remaining breadth" milestone: once the update/query machinery (M5b-2b, in flight)
lands, port the rest of their test surface. This document is the **worklist** — it classifies
their test suite by subsystem, states what we already have, names the missing tests, and
proposes disjoint lanes.

---

## 0. The numbers

Their test surface (`crates/*/src/**` unit + `crates/sdk-core/tests/**` integration):

| crate | unit tests (`src/`) | integ tests (`tests/`) | total |
|---|---|---|---|
| `sdk-core` | 430 | 525 | **955** |
| `client` | 196 | — | 196 |
| `common` | 120 | — | 120 |
| `common-wasm` | 119 | — | 119 |
| `workflow` | 94 | — | 94 |
| `sdk` | 84 | — | 84 |
| `streams` | 14 | — | 14 |
| `core-history` | 8 | — | 8 |
| `macros` | 19 | — | 19 |
| **repo total** | | | **1701** |

`rstest` parametrization adds **471** `#[case]` rows over **54** `#[rstest]` fns — the real
assertion count is ~2100. Our repo has **349** `test "..."` blocks (200 core / 82 client /
51 common / 7 sdk / 7 protos / 1 workflow / 1 streams).

**M6 scope = the `sdk-core` 955** (the engine) **+ the ~196 client + ~120 common + ~94 workflow
+ ~84 sdk** that the engine's integ tests exercise end-to-end. `streams` (14) and `core-history`
(8) stay out of M6 — they are separate protocol work (see `docs/CLONE-MAP.md`, the `streams`
deferral decision).

### 0.1 Test-file layout — the finding that shapes the lanes

Their `sdk-core` splits into two very different kinds of test:

- **`crates/sdk-core/src/core_tests/`** (14 files, **~370 tests**) — the *engine* oracle. These
  drive a `Worker` through a **mock poll client** (`test_help/integ_helpers.rs`: `MockPollCfg`,
  `build_mock_pollers`, `mock_worker`) fed by `TestHistoryBuilder` histories. They assert on
  **shipped activations** and **sent commands**.
- **`crates/sdk-core/tests/integ_tests/`** (66 files, **~525 tests**) — the *lang-level* oracle.
  These need a **real Temporal server**, a **real lang SDK** (`temporalio-workflow` /
  `temporalio-sdk`), and mostly the **Rust** `WorkflowReplayer`.

The two need very different prerequisites. The `core_tests` half is portable **now** (assertions
port to Blood's `Workflows`/`WorkflowMachines` + `Scripted` `GrpcCaller`). The `integ_tests` half
is blocked on the **lang SDK** (`packages/workflow` is a placeholder — 11 LOC) and on the
**replayer**, so it is *not* M6's bulk; see the lanes.

---

## 1. Subsystem inventory — their tests → our status

Status legend: **DONE** = every test in the group ported by name. **PARTIAL** = some ported,
missing names listed. **NOT STARTED** = nothing ported.

### 1.1 `core_tests/` — the engine oracle (portable now)

| their file | their tests | status | our port | missing |
|---|---|---|---|---|
| `workflow_tasks.rs` | 99 | **PARTIAL** | `packages/core/workflow_machines_tests.blood` (19) + `worker_tests.blood` | ~86 — see §1.1.1 |
| `activity_tasks.rs` | 28 | **NOT STARTED** | — | all 28 |
| `workers.rs` | 27 | **PARTIAL** | `packages/core/worker_tests.blood` (21, mostly config validation) | ~21 (all the worker-lifecycle + nexus ones) |
| `queries.rs` | 15 | **NOT STARTED** | — | all 15 (blocked on M5b-2b) |
| `updates.rs` | 9 | **NOT STARTED** | — | all 9 (blocked on M5b-2b, in flight) |
| `event_groups.rs` | 5 | **NOT STARTED** | — | all 5 |
| `nexus_operations.rs` | 8 | **NOT STARTED** | — | all 8 (blocked on the Nexus machine) |
| `workflow_cancels.rs` | 4 | **PARTIAL** | `machines_tests.blood` (timer/activity cancel legs) | `timer_then_cancel_req`, `timer_then_cancel_req_then_timer_then_cancelled`, `immediate_cancel` |
| `local_activity_workflow_task.rs` | 3 | **PARTIAL** | `worker_tests.blood` (2) | `failed_tasks_from_every_history_page_are_named` (deferred per CLONE-MAP M5b-2a-2) |
| `local_activity_eviction.rs` | 1 | **NOT STARTED** | — | `local_activity_queued_before_eviction_runs_only_for_rebuilt_run` |
| `query_eviction.rs` | 1 | **NOT STARTED** | — | `preserves_queries_buffered_during_same_run_eviction` |
| `replay_flag.rs` | 2 | **NOT STARTED** | — | `replay_flag_correct_with_query`, `replay_flag_correct_signal_before_query_ending_on_wft_completed` |
| `child_workflows.rs` | 2 | **DONE** | `workflow_machines_tests.blood` — both by name | — |
| `mod.rs` | 3 | **PARTIAL** | `worker_tests.blood` (shutdown legs) | `after_shutdown_server_is_not_polled`, `shutdown_interrupts_both_polls`, `ignores_workflow_options_updated_event` |

**`core_tests/` subtotal: ~370 their tests, ~28 ported → ~8%.**

#### 1.1.1 `workflow_tasks.rs` — the 99-test breakdown (the biggest single gap)

Their 99 split by nature:

- **machine/orchestrator legs** (~35, PORTABLE NOW): `single_timer`, `single_activity_completion`,
  `parallel_timer_test_across_wf_bridge`, `timer_cancel`, `cancel_timer_before_sent_wf_bridge`,
  `scheduled_activity_cancellation_try_cancel`, `scheduled_activity_timeout`,
  `started_activity_timeout`, `cancelled_activity_timeout`, `scheduled_activity_cancellation_abandon`,
  `started_activity_cancellation_abandon`, `abandoned_activity_ignores_late_events`,
  `scheduled_activity_cancellation_try_cancel_task_canceled`,
  `started_activity_cancellation_try_cancel_task_canceled`, `verify_activity_cancellation`,
  `scheduled_activity_cancellation_wait_for_cancellation`,
  `started_activity_cancellation_wait_for_cancellation`,
  `verify_activity_cancellation_wait_for_cancellation`, `complete_activation_with_failure`,
  `simple_timer_fail_wf_execution`, `two_signals`, `signal_activation_has_originating_event_id`,
  `workflow_failures_only_reported_once`, `activity_not_canceled_on_replay_repro`,
  `activity_not_canceled_when_also_completed_repro`, `workflow_update_random_seed_on_workflow_reset`,
  `lang_internal_flags`, `lang_internal_flag_with_update`, `core_internal_flags`,
  `post_terminal_commands_are_retained_when_not_replaying`,
  `post_terminal_commands_are_retained_when_replaying_and_flag_set`,
  `post_terminal_commands_are_not_retained_when_replaying_and_flag_not_set`,
  `jobs_are_in_appropriate_order`, `ignorable_events_are_ok`,
  `use_compatible_version_flag`, `worker_with_default_versioning_behavior`, `pinned_completion`.
  **We have 8 of these** (`single_timer`, `timer_cancel`, `cancel_timer_before_sent_wf_bridge`,
  `parallel_timer_test_across_wf_bridge`, `single_activity_completion` + its `_failure` variant,
  `signal_activation_has_origining_event_id`, `workflow_update_random_seed_on_workflow_reset`,
  `simple_timer_fail_wf_execution` — all in `packages/core/workflow_machines_tests.blood`;
  `complete_activation_with_failure` is covered in spirit by `workflow_machines_complete_round_trip`
  but **not by name**).
  → **~27 missing by name, high value, no prerequisites.**
- **worker-level / cache / eviction legs** (~40, needs a **run cache** + **sticky queues**):
  `lots_of_workflows`, `complete_after_eviction`, `sends_appropriate_sticky_task_queue_responses`,
  `completions_carry_workflow_resource_id`, `task_failures_carry_workflow_resource_id`,
  `new_server_work_while_eviction_outstanding_doesnt_overwrite_activation`,
  `buffered_work_drained_on_shutdown`, `fail_wft_then_recover`,
  `run_failing_workflow_on_nondeterminism`, `langs_nondeterminism_failure`,
  `fails_with_langs_error`, `a_nondeterminism_failure_fails_the_workflow_once_with_langs_error` ✓,
  `a_nondeterminism_failure_in_a_later_activation_of_a_replayed_task_sends_one_command` ✓,
  `a_nondeterminism_failure_in_a_later_activation_of_a_live_task_keeps_its_commands`,
  `default_wft_fail_cause_is_worker_unhandled`, `poll_response_triggers_wf_error`,
  `lang_slower_than_wft_timeouts`, `tries_cancel_of_completed_activity`,
  `failing_wft_doesnt_eat_permit_forever`, `cache_miss_will_fetch_history`,
  `history_byte_size_and_can_suggestion_in_activation`, `tasks_from_completion_are_delivered`,
  `pagination_works_with_tasks_from_completion`, `poll_faster_than_complete_wont_overflow_cache`,
  `eviction_waits_until_replay_finished`, `autocompletes_wft_no_work`, `no_race_acquiring_permits`,
  `continue_as_new_preserves_some_values`, `fetching_to_continue_replay_works`,
  `ignores_reload_for_timed_out_task_after_retry_advances_cache`, `fetching_error_evicts_wf`,
  `ensure_fetching_fail_during_complete_sends_task_failure`,
  `jobless_replay_autocompletions_resume_in_fetch_completion_order`,
  `paginated_replay_runs_cancellation_activation_before_advancing`,
  `poller_wont_run_ahead_of_task_slots`, `poller_wont_poll_until_lang_polls`,
  `slot_provider_cant_hand_out_more_permits_than_cache_size`,
  `both_normal_and_sticky_pollers_poll_concurrently`,
  `grpc_message_too_large_doesnt_spam_task_fails`, `payloads_too_large_doesnt_spam_task_fails`,
  `uncached_legacy_query_fetch_failure_drops_query`,
  `unstored_wft_fetch_failure_doesnt_spam_task_fails`, `cached_run_fetch_failure_doesnt_spam_task_fails`,
  `wft_heartbeat_carries_lang_versioning_behavior`, `la_resolution_after_wft_not_found_during_eviction`,
  `la_cancel_delivered_before_eviction_activation`,
  `eviction_requested_during_activation_cancels_la_before_evicting`,
  `abandoned_la_cancel_delivered_before_workflow_completion_eviction`,
  `la_results_during_withheld_eviction_do_not_surface`,
  `la_result_before_its_cancel_is_polled_releases_withheld_eviction`,
  `la_success_after_its_cancel_is_polled_does_not_surface`,
  `queued_la_cancelled_by_eviction_does_not_surface`,
  `backing_off_la_cancelled_by_eviction_does_not_surface`,
  `queued_la_cancelled_by_workflow_completion_does_not_surface`,
  `wft_timeout_repro`, `paginated_replay_forced_failure_does_not_request_history`,
  `jobless_replay_fetch_does_not_hold_other_runs_activations`.
  **We have 3 of these.** → **~43 missing; most need the run cache (lane-0).**
- **legacy-query legs** (~6): `uncached_legacy_query_fetch_failure_drops_query`,
  `legacy_query_*` (in `queries.rs`). Blocked on M5b-2b.

### 1.2 `sdk-core/src/**` unit tests (the per-module `mod tests`)

| their file | their tests | status | our port | missing |
|---|---|---|---|---|
| `worker/workflow/history_update.rs` | 27 | **DONE** | `packages/core/history_update_tests.blood` (16) + `history_paginator_tests.blood` (13) + `history_unchunked_tests.blood` (4) | — (all 27 names ported) |
| `worker/workflow/managed_run.rs` | 20 | **NOT STARTED** | — | all 20 — the replay/LA/unchunked machinery |
| `pollers/poll_buffer.rs` | 19 | **DONE** | `packages/core/pollers_tests.blood` (17) | 2: `autoscale_wont_fail_caller_on_short_circuited_error`, `poll_shutdown_waits_interrupt_period_before_cancelling` |
| `worker/activities/local_activities.rs` | 18 | **DONE** | `packages/core/local_activities_tests.blood` (20) | — |
| `worker/activities/activity_heartbeat_manager.rs` | 7 | **NOT STARTED** | — | all 7 — **needs the heartbeat manager** (lane-0): `process_heartbeats_and_shutdown`, `send_heartbeats_less_frequently_than_throttle_interval`, `process_tight_loop_and_shutdown`, `report_heartbeat_after_timeout`, `evict_works`, `evict_immediate_after_record`, `no_flush_on_successful_completion` |
| `worker/client.rs` | 14 | **PARTIAL** | `packages/core/worker_client_tests.blood` (13) | `failed_page_cancels_other_inflight_pages` (deliberately divergent), `cancelled_shutdown_does_not_interrupt_successful_completion` (divergent), `worker_heartbeat_resource_id_uses_heartbeat_grouping_key`, `worker_command_nexus_polls_omit_versioning_metadata`, `identity` |
| `worker/tuner/resource_based.rs` | 13 | **NOT STARTED** | — | all 13 — **needs the tuner** (lane-0) |
| `worker/workflow/wft_poller.rs` | 6 | **NOT STARTED** | — | all 6 — needs the **sticky poller** |
| `worker/workflow/machines/child_workflow_state_machine.rs` | 6 | **DONE** | `machines_tests.blood` (7) | — |
| `worker/tuner.rs` | 6 | **NOT STARTED** | — | all 6 — needs the tuner |
| `worker/workflow/mod.rs` | 5 | **NOT STARTED** | — | all 5 (`jobs_sort`, `queries_cannot_go_with_other_jobs`, `transferring_buffer_preserves_query_groups`, `payloads_too_large_wft_failure_is_retryable`, `task_storage_metrics_from_completion_keeps_directions_distinct`) |
| `worker/heartbeat.rs` | 5 | **NOT STARTED** | — | all 5 — needs the worker-heartbeat RPC: `heartbeat_only_includes_started_workers`, `worker_heartbeat_basic`, `worker_heartbeat_reports_auto_enroll_after_worker_starts`, `worker_commands_not_polled_when_capability_disabled`, `worker_command_cancel_activity` |
| `worker/activities.rs` | 5 | **NOT STARTED** | — | all 5 — needs the activity heartbeat manager: `activity_local_timers_start_to_close_wins_despite_resets`, `per_worker_ratelimit`, `local_timeouts`, `local_timeout_heartbeating`, `start_to_close_fires_when_heartbeat_timeout_shorter` |
| `worker/mod.rs` | 10 | **PARTIAL** | `packages/core/worker_tests.blood` (6 config legs: `max_polls_zero_is_err`, `default_versioning_strategy`, `invalid_task_types_fail_validation`, `sticky_queues_and_zero_slots_are_rejected`) | 8: `activity_timeouts_maintain_permit`, `activity_errs_dont_eat_permits`, `test_default_configuration_polls_all_types`, `test_all_combinations`, `rejects_versioning_behavior_when_versioning_off`, `resolve_effective_behavior_enrolls_unset_with_capability`, `resolve_effective_behavior_unset_without_capability_defaults`, `resolve_effective_behavior_configured_unchanged` |
| `telemetry/metrics.rs` | 5 | **NOT STARTED** | — | all 5 — needs a metrics context (lane-0) |
| `internal_flags.rs` | 5 | **DONE** | `internal_flags_tests.blood` (5) | — |
| `worker/workflow/machines/nexus_operation_state_machine.rs` | 4 | **NOT STARTED** | — | all 4 — needs the Nexus machine |
| `worker/workflow/streams/mod.rs` | 3 | **NOT STARTED** | — | all 3 — **Temporal Streams protocol** (deferred, out of M6) |
| `worker/workflow/machines/activity_state_machine.rs` | 3 | **DONE** | `machines_tests.blood` | — |
| `worker/slot_provider.rs` | 3 | **NOT STARTED** | — | all 3 — needs the tuner |
| `worker/nexus.rs` | 3 | **NOT STARTED** | — | all 3 — needs the Nexus worker task: `test_parse_request_timeout`, `parse_request_timeout_go_duration_forms`, `payloads_too_large_nexus_failure_is_retryable` |
| `core_tests/mod.rs` | 3 | **PARTIAL** | see §1.1 | — |
| `core_tests/local_activity_workflow_task.rs` | 3 | **PARTIAL** | see §1.1 | — |
| `replay/mod.rs` | 2 | **NOT STARTED** | — | `client_override_describe_namespace_precedes_fallback`, `delivers_a_history_only_after_the_one_before_reports_back` (see §4) |
| `replay/history_info.rs` | 2 | **NOT STARTED** | — | `history_info_constructs_properly`, `incremental_works` |
| `pollers/mod.rs` | 2 | **DONE** | `pollers_tests.blood` | — |
| `core_tests/replay_flag.rs` | 2 | **NOT STARTED** | — | both |
| `core_tests/child_workflows.rs` | 2 | **DONE** | `workflow_machines_tests.blood` | — |
| `worker/workflow/machines/upsert_search_attributes_state_machine.rs` | 1 | **DONE** | `machines_tests.blood` | — |
| `worker/workflow/machines/transition_coverage.rs` | 1 | **DONE** | per-machine coverage drivers | — |
| `worker/workflow/machines/timer_state_machine.rs` | 1 | **DONE** | `machines_tests.blood` | — |
| `worker/workflow/machines/signal_external_state_machine.rs` | 1 | **DONE** | `machines_tests.blood` | — |
| `pollers/sticky.rs` | 1 | **NOT STARTED** | — | `max_polls_calculated_properly` — needs the sticky poller |
| `lib.rs` | 1 | **N/A** | — | build/doc test |
| `core_tests/query_eviction.rs` | 1 | **NOT STARTED** | — | — |
| `core_tests/local_activity_eviction.rs` | 1 | **NOT STARTED** | — | — |

**`src/**` unit subtotal: ~430 their tests, ~180 ported → ~42%.**

### 1.3 `integ_tests/` — the lang-level oracle (needs the lang SDK + a real server)

`crates/sdk-core/tests/integ_tests/**` — 525 tests. Grouped:

| group | files | their tests | status | blocked on |
|---|---|---|---|---|
| `workflow_tests/local_activities.rs` | 1 | 64 | **NOT STARTED** | lang SDK |
| `workflow_tests/activities.rs` | 1 | 35 | **NOT STARTED** | lang SDK |
| `metrics_tests.rs` | 1 | 26 | **NOT STARTED** | metrics (lane-0) |
| `workflow_tests/child_workflows.rs` | 1 | 25 | **NOT STARTED** | lang SDK |
| `external_storage_tests.rs` | 1 | 23 | **NOT STARTED** | external storage (out of M6 — `common`) |
| `worker_tests.rs` | 1 | 21 | **PARTIAL** (6 live legs in `hello_world_live_tests.blood`) | lang SDK + tuner |
| `update_tests.rs` | 1 | 21 | **NOT STARTED** | lang SDK + M5b-2b |
| `workflow_tests/event_groups.rs` | 1 | 19 | **NOT STARTED** | lang SDK + event groups |
| `workflow_tests/interceptors.rs` | 1 | 16 | **NOT STARTED** | lang SDK + interceptors |
| `data_converter_tests.rs` | 1 | 15 | **PARTIAL** (`packages/common/data_converter_tests.blood` 16) | lang SDK |
| `client_tests.rs` | 1 | 15 | **PARTIAL** (`packages/client/call_tests.blood` 18) | more client RPCs |
| `workflow_tests/patches.rs` | 1 | 14 | **PARTIAL** (2 live legs) | lang SDK |
| `schedule_tests.rs` | 1 | 13 | **NOT STARTED** | client schedules (out of M6 — client) |
| `workflow_tests/determinism.rs` | 1 | 12 | **NOT STARTED** | lang SDK |
| `workflow_tests.rs` (top) | 1 | 12 | **NOT STARTED** | lang SDK |
| `workflow_tests/timers.rs` | 1 | 11 | **NOT STARTED** | lang SDK |
| `workflow_tests/client_interactions.rs` | 1 | 10 | **PARTIAL** (`packages/client/workflow_handle_tests.blood` 20) | lang SDK |
| `worker_heartbeat_tests.rs` | 1 | 9 | **NOT STARTED** | worker heartbeat RPC |
| `workflow_tests/signals.rs` | 1 | 8 | **PARTIAL** (2 canned legs) | lang SDK |
| `workflow_replayer_tests.rs` | 1 | 8 | **NOT STARTED** | **the replayer** (see §4) |
| `ephemeral_server_tests.rs` | 1 | 8 | **NOT STARTED** | ephemeral server |
| `workflow_tests/nexus*.rs` | 4 | 14 | **NOT STARTED** | Nexus |
| `workflow_tests/queries.rs` | 1 | 6 | **NOT STARTED** | lang SDK + M5b-2b |
| `queries_tests.rs` | 1 | 6 | **NOT STARTED** | lang SDK + M5b-2b |
| `workflow_tests/continue_as_new.rs` | 1 | 6 | **NOT STARTED** | lang SDK |
| `workflow_tests/cancel_wf.rs` | 1 | 6 | **NOT STARTED** | lang SDK |
| `worker_versioning_tests.rs` | 1 | 7 | **NOT STARTED** | versioning |
| `plugin_tests.rs` | 1 | 5 | **NOT STARTED** | plugins (out of M6) |
| `standalone_activity_tests.rs` | 1 | 5 | **NOT STARTED** | standalone activity (client) |
| `poll_loop_tests.rs` | 1 | 5 | **NOT STARTED** | client poll-loop helper |
| `lambda_tests.rs` | 1 | 4 | **NOT STARTED** | lambda (out of M6) |
| `workflow_client_tests.rs` | 1 | 4 | **PARTIAL** | client RPCs |
| `polling_tests.rs` | 1 | 4 | **NOT STARTED** | client polling |
| `heartbeat_tests.rs` | 1 | 3 | **NOT STARTED** | activity heartbeat |
| `visibility_tests.rs` | 1 | 3 | **NOT STARTED** | visibility (client) |
| `pagination_tests.rs` | 1 | 2 | **NOT STARTED** | pagination (client) |
| `workflow_tests/upsert_search_attrs.rs` | 1 | 2 | **PARTIAL** | lang SDK |
| `workflow_tests/resets.rs` | 1 | 2 | **NOT STARTED** | reset (client) |
| `workflow_tests/nexus_typed.rs` / `_standalone.rs` | 2 | 4 | **NOT STARTED** | Nexus |
| `workflow_tests/modify_wf_properties.rs` | 1 | 2 | **NOT STARTED** | modify-wf-props RPC |
| `workflow_tests/eager.rs` | 1 | 2 | **NOT STARTED** | eager start (client) |
| `workflow_tests/chunking.rs` | 1 | 2 | **PARTIAL** (chunking legs in core) | lang SDK |
| `async_activity_client_tests.rs` | 1 | 1 | **NOT STARTED** | async activity (client) |
| `workflow_tests/rejected_update_persistence.rs` | 1 | 1 | **NOT STARTED** | M5b-2b + lang SDK |
| `workflow_tests/priority.rs` | 1 | 1 | **NOT STARTED** | priority (client) |

**`integ_tests/` subtotal: 525 their tests, ~45 ported → ~9%.**

### 1.4 Other crates (context, not M6 core)

| crate | their tests | our status |
|---|---|---|
| `crates/client` | 196 | **PARTIAL** — 82 ours. Their surface is 123 proxied RPCs; we implement ~8 (`start_workflow_execution`, `signal_workflow_execution`, `query_workflow`, `describe_workflow_execution`, + client-side `start_workflow`/`signal`/`query`/`get_result`). **~115 RPCs missing.** |
| `crates/common` | 120 | **PARTIAL** — 51 ours. Missing: `search_attributes` (45), `external_storage` (35), `payload_limits` (18), `envconfig` (25), `payload_visitor` (12), `telemetry` (~22). |
| `crates/common-wasm` | 119 | **PARTIAL** — merged into `packages/common`. Missing `transfer_types` (8), `memo` (4), `error` (8). |
| `crates/workflow` | 94 | **NOT STARTED** — `packages/workflow` is an 11-LOC placeholder. This is the **lang SDK** and it gates ~300 of the 525 integ tests. |
| `crates/sdk` | 84 | **PARTIAL** — 7 ours. Missing: `WorkflowReplayer` (8 tests), `nexus` (24), `plugins` (8), `opentelemetry` (8), `testing` (7), `workflow_executor` (6). |
| `crates/streams` | 14 | deferred (Temporal Streams protocol) — out of M6 |
| `crates/macros` | 19 | N/A — hand-rolled FSMs; no proc macros needed |

---

## 2. Prerequisites — what must exist first

### 2.1 Landing now (in flight, other sessions)

| prerequisite | branch / worktree | status | blocks |
|---|---|---|---|
| **Update / query machinery** (M5b-2b): `update_machine.blood` (470 LOC, new), `protocol_messages.blood` (214 LOC, new), `workflow_machines.blood` (+451), `machines.blood` (+51), `protosext.blood` (+31), `wft_extraction.blood` (+4), `workflows.blood` (+7) | `phase2-step5-update-queries` (main tree, uncommitted) | **in flight** | `core_tests/queries.rs` (15), `core_tests/updates.rs` (9), `core_tests/replay_flag.rs` (2), `core_tests/query_eviction.rs` (1), `integ_tests/update_tests.rs` (21), `integ_tests/queries_tests.rs` (6), `integ_tests/workflow_tests/queries.rs` (6) — **~60 tests** |
| **Client RPC widening** (the ~115 missing proxied RPCs) | `feat/client-rpc-widening` (`/tmp/.../temporal-m3-rpc`) | **in flight, not yet committed** | `integ_tests/client_tests.rs` (15), `workflow_client_tests.rs` (4), `polling_tests.rs` (4), `pagination_tests.rs` (2), `visibility_tests.rs` (3), `schedule_tests.rs` (13), `standalone_activity_tests.rs` (5) — **~46 tests** |

### 2.2 Missing infrastructure we do **not** have — the lane-0 list

These are **not** tests; they are the subsystems the remaining tests need. Each is a port of
their production code, and each is a prerequisite for a whole test group.

| # | lane-0 item | their source | LOC (their) | unblocks | why it is lane-0 |
|---|---|---|---|---|---|
| **L0-a** | **Mock poll harness** — `MockPollCfg` / `build_mock_pollers` / `mock_worker` / `OutstandingWFTMap` / `CompletionAssertsBuilder` / `hist_to_poll_resp` | `crates/sdk-core/src/test_help/integ_helpers.rs` (1086) + `worker/client/mocks.rs` (185) | ~600 | **~150 of the 370 `core_tests`** | Every `core_tests` file except the pure-machine ones drives a `Worker` through this. We have the `Scripted` `GrpcCaller` seam (Phase-2 step 1) but no *canned-history → poll-response* builder. **Without it, ~40% of `core_tests` is unreachable.** The port is the single highest-leverage M6 item. |
| **L0-b** | **Run cache + eviction** — `RunCache` (LRU, `max_cached_workflows`), `RemoveFromCache` jobs, eviction reasons | `crates/sdk-core/src/worker/workflow/managed_run.rs` + `worker/workflow/mod.rs` | ~800 | ~43 `workflow_tasks.rs` worker-level tests, `local_activity_eviction.rs`, `query_eviction.rs`, `complete_after_eviction`, `lots_of_workflows` | Our `WorkflowsState.retained` is a *retention* hack (M4c), not a cache. The eviction tests assert on `EvictionReason` and on run-removal ordering. |
| **L0-c** | **Sticky queues** — `StickyPollerShared`, `StickyTaskPoller`, `calc_max_nonsticky`, `nonsticky_to_sticky_poll_ratio` | `crates/sdk-core/src/pollers/sticky.rs` | ~450 | `sends_appropriate_sticky_task_queue_responses`, `both_normal_and_sticky_pollers_poll_concurrently`, `wft_poller.rs`'s 6 tests, `stickyness.rs` (3 integ) | `max_cached_workflows` must stay 0 without it. Blocks the wft_poller unit group outright. |
| **L0-d** | **Worker tuner** — `Tuner`, `TunerHolderOptions`, `FixedSizeSlotSupplier`, `ResourceBasedSlotSupplier` (+cgroup CPU/mem), `slot_provider.rs` | `crates/sdk-core/src/worker/tuner.rs` + `tuner/resource_based.rs` + `tuner/fixed_size.rs` + `worker/slot_provider.rs` | ~1500 | `tuner.rs` (6), `resource_based.rs` (13), `slot_provider.rs` (3), `worker_tests.rs`'s tuner legs, `metrics_tests.rs`'s resource-based legs | We have fixed slots only (`SlotDealer`). 22 unit tests. |
| **L0-e** | **Metrics context** — `MetricsContext`, `MetricBuffer`, the buffered-metric writer, `OtelMetricsProvider` | `crates/sdk-core/src/telemetry/metrics.rs` (+ `common/src/telemetry/*`) | ~1400 | `telemetry/metrics.rs` (5), `metrics_tests.rs` (26), `worker/workflow/mod.rs`'s metric legs, `heartbeat.rs` | `packages/common` has no metrics layer at all. 31 tests. |
| **L0-f** | **Nexus** — the nexus operation machine, the nexus worker task, `nexus.rs` (request parsing, deadline headers, completion → legacy failure) | `crates/sdk-core/src/worker/workflow/machines/nexus_operation_state_machine.rs` + `worker/nexus.rs` + `core_tests/nexus_operations.rs` | ~1800 | `nexus_operation_state_machine.rs` (4), `worker/nexus.rs` (3), `core_tests/nexus_operations.rs` (8), `integ_tests/workflow_tests/nexus*.rs` (14), `workers.rs`'s 8 nexus tests | No Nexus machine exists in our tree. ~30 tests. |
| **L0-g** | **Heartbeat manager + worker heartbeat** — `ActivityHeartbeatManager` (throttling, `evict`), `worker/heartbeat.rs` (`WorkerHeartbeatManager`, worker-command task queue) | `crates/sdk-core/src/worker/activities/activity_heartbeat_manager.rs` + `worker/heartbeat.rs` + `worker/activities.rs` | ~1200 | `activity_heartbeat_manager.rs` (7), `heartbeat.rs` (5), `activities.rs` (5), `core_tests/activity_tasks.rs`'s heartbeat legs (8), `integ_tests/heartbeat_tests.rs` (3), `worker_heartbeat_tests.rs` (9) | ~37 tests. The activity heartbeat manager is a *throttle* + eviction queue — not the same as the local-activity manager we did. |
| **L0-h** | **`packages/workflow` — the lang SDK** (workflow context, futures, determinism, interceptors, event groups, `WorkflowContext`) | `crates/workflow/**` (14.7k LOC, 94 tests) | ~14700 | **~300 of the 525 `integ_tests`** | The single biggest blocker in the repo. `packages/workflow` is an 11-LOC placeholder. Their lang is `async` + macro-generated; Blood has no async — the CLONE-MAP's answer is the "replay-from-the-start function with a command log" pattern already used by `packages/sdk/workflows.blood`. |
| **L0-i** | **The replayer** — `WorkflowReplayer`, `WorkflowReplayerOptions`, `WorkflowReplayResult`, `WorkflowReplayFailure`, `HistoryForReplay`, the replay worker | `crates/sdk/src/workflow_replayer.rs` (542) + `crates/sdk-core/src/replay/mod.rs` (361) | ~900 | `workflow_replayer_tests.rs` (8), `integ_tests/workflow_tests/replay.rs` (12) | See §4. |
| **L0-j** | **Event groups** | `crates/sdk-core/src/core_tests/event_groups.rs` (5) + `crates/workflow/src/event_groups.rs` (5) + `core-history` | ~400 | `core_tests/event_groups.rs` (5), `integ_tests/workflow_tests/event_groups.rs` (19) | Their event-group markers ride `core-history` (the crate we deferred). 24 tests. |
| **L0-k** | **`history_builder.blood` completion** — LANDED (2027-01-01): 8/9 add_* ported (1 already-had), TimerStarted id-stamping fixed, 27/42 canned_* via Lane-1 canonicalization; remaining 15 ride their lanes | | their `replay/history_builder.rs` (713, 39 `add_*`) + `replay/canned_histories.rs` (1411, 42 `canned_*`) | ~1400 | most `core_tests` + all replay | **Gatekeeper-verified counts (exact-name diff vs `origin/main`): we have 35/39 `add_*` + 9/42 `canned_*`.** The add_* gap is: `add_activity_task_cancel_requested`, `add_cancelled`, `add_continued_as_new`, `add_local_activity_cancel_marker`, `add_local_activity_fail_marker`, `add_local_activity_marker`, `add_local_activity_result_marker_with_time`, `add_wfe_started_with_wft_timeout`, `add_workflow_execution_timed_out` (several exist under near-equivalent names — check before adding). The real gap is `canned_*`, which grows per-lane as fixtures are ported — not a lane-0 blocker. The builder is otherwise the fixture substrate; every lane needs more of it. |

**Verified infra we DO have (no lane-0 needed):**

- `history_builder.blood` (1220 LOC) — has `add`, `add_activity_task_*`, `add_cancelled`,
  `add_continued_as_new`, `add_signal_wf`, `add_external_signal_*`, `add_cancel_external_wf*`,
  `add_timer_*`, `add_workflow_*`, `add_local_activity_*`, `add_has_change_marker`,
  `add_upsert_search_attrs_for_patch`, `add_update_accepted`, `add_update_completed`,
  `set_flags_*`, `set_wf_input/type`, `modify_event`, `get_full_history_info`, `get_history_info`,
  `get_one_wft`, `current_event_id`, `last_event`, `wft_start_time`, `from_history` —
  35 of their 39 `add_*` exist (exact-name diff, gatekeeper-verified; the 9 gaps are named in
  L0-k above).
  **And 33 of their 42 `canned_histories`** are missing: `activity_double_resolve_repro`,
  `cancel_child_workflow_before_started_event`, `cancel_not_sent_when_also_complete_repro`,
  `cancel_scheduled_activity*` (4), `cancel_started_activity*` (4), `immediate_wf_cancel`,
  `lots_of_big_signals`, `scheduled_activity_timeout`,
  `scheduled_cancelled_activity_timeout`, `single_child_workflow*` (6),
  `single_local_activity`, `single_timer_wf_completes`, `started_activity_timeout`,
  `timer_then_continue_as_new`, `timer_wf_cancel_req_*` (4),
  `two_local_activities_one_wft`, `two_signals`, `unsent_at_cancel_repro`,
  `workflow_fails_with_failure_after_timer`, `workflow_fails_with_failure_two_different_points`,
  `write_hist_to_binfile`.
- `packages/core/worker_client.blood` — the `Scripted` `GrpcCaller` (28 call sites) is the
  **existing** mock seam; L0-a extends it rather than replacing it.
- `packages/core/pollers.blood` — `PollerBehavior`, `PollScaler`, `PollBackoff`,
  `SlotDealer`, `WorkflowTaskPollBuffer` / `ActivityTaskPollBuffer` — the poll-side seam is done.
- `packages/common/data_converter.blood` — the `DataConverter` value type (2027-01-01 seam) exists.
- **No TimeSkipping history service needed.** Their `poll_workflow_execution_time_skipping` /
  `lock_time_skipping` are *server-side* RPCs of the Go test server, not a mock they implement.
  Our `packages/protos` already carries the protos. **Lane-0 item: none.**

---

## 3. The lanes

Ordered by **value-to-submission** = (tests ported) ÷ (new production LOC) ÷ (blocker risk).

Lanes are **disjoint in file ownership**: each lane owns its own `packages/**` files and may
**only** add files whose names it owns. L0-x items are the shared substrate — they are landed
**first, in their own commits, on `main`**, so the lanes branch from a common base.

---

### Lane 0 — shared substrate (blocking; land on `main` before the lanes)

**Owner: one session. No test ports.**

| item | new files owned | their source | est. their-LOC |
|---|---|---|---|
| **L0-a** mock poll harness | `packages/core/mock_poll.blood`, `packages/core/mock_poll_tests.blood` | `test_help/integ_helpers.rs` + `worker/client/mocks.rs` | ~600 |
| **L0-k** history builder completion | `packages/core/history_builder.blood` (extend), `packages/core/canned_histories.blood` (new) | `replay/history_builder.rs` + `replay/canned_histories.rs` | ~2100 |
| **L0-b** run cache + eviction | `packages/core/run_cache.blood`, `packages/core/run_cache_tests.blood` | `worker/workflow/managed_run.rs` (cache parts) | ~800 |
| **L0-i** replay worker + `HistoryForReplay` | `packages/core/replay.blood`, `packages/core/replay_tests.blood` | `crates/sdk-core/src/replay/mod.rs` + `history_info.rs` | ~900 |

**L0-a and L0-k are the hard blockers.** Everything below needs them.

**Disjointness note:** L0-b and L0-i both touch `packages/core/workflow_machines.blood`
(the eviction job and the replay worker both live near the orchestrator). **Rule: L0-b owns
`run_cache.blood`; the orchestrator wiring edits land in L0-b's commit only.** L0-i owns
`replay.blood` and the `packages/sdk/workflow_replayer.blood` file.

**Estimate: 4 files, ~4400 their-LOC, 0 tests.** L0-a + L0-k are the highest-value 2 days of M6.

---

### Lane 1 — the machine/orchestrator sweep (`core_tests/workflow_tasks.rs`, machine legs)

**Value: ~30 tests, ~0 new production LOC (only test fixtures).** Best value-to-submission ratio.

| their file | their tests | our port | notes |
|---|---|---|---|
| `core_tests/workflow_tasks.rs` (machine legs) | ~35 | `packages/core/workflow_machines_tests.blood` (**owned**) | the ~30 listed in §1.1.1 |
| `core_tests/workflow_cancels.rs` | 4 | `packages/core/workflow_cancels_tests.blood` (**new, owned**) | `timer_then_cancel_req`, `timer_then_cancel_req_then_timer_then_cancelled`, `immediate_cancel` |
| `core_tests/child_workflows.rs` | 2 | DONE | — |
| `core_tests/event_groups.rs` | 5 | **DEFERRED to Lane 6** (event groups = L0-j) | |
| `machines/*_state_machine.rs` unit tests | 14 | `packages/core/machines_tests.blood` (**owned**) | mostly DONE; the remaining `nexus` (4) → Lane 6 |

**Prerequisites:** L0-k (canned histories) + L0-a (for the worker-level legs only). The pure
orchestrator legs need **only L0-k**.
**Owns:** `packages/core/workflow_machines_tests.blood`, `packages/core/workflow_cancels_tests.blood`,
`packages/core/machines_tests.blood`.
**Estimate: ~30 tests (~27 machine legs + 3 cancel legs), ~2500 our-LOC, 0 new prod LOC.**

---

### Lane 2 — the worker-level sweep (`core_tests/workflow_tasks.rs` worker legs + `workers.rs` + `core_tests/mod.rs`)

**Value: ~55 tests. Needs the mock harness + run cache.**

| their file | their tests | our port | notes |
|---|---|---|---|
| `core_tests/workflow_tasks.rs` (worker/cache/eviction legs) | ~43 | `packages/core/worker_tasks_tests.blood` (**new, owned**) | the list in §1.1.1 |
| `core_tests/workers.rs` (worker lifecycle) | ~19 of 27 | `packages/core/workers_tests.blood` (**new, owned**) | `after_shutdown_of_worker_get_shutdown_err`, `shutdown_worker_can_complete_pending_activation`, `worker_shutdown_during_poll_doesnt_deadlock`, `complete_with_task_not_found_during_shutdown`, `complete_eviction_after_shutdown_doesnt_panic`, `shutdown_waits_for_eviction_completion`, `shutdown_evicts_cached_runs_only_when_enabled`, `worker_does_not_panic_on_retry_exhaustion_of_nonfatal_net_err`, `worker_can_shutdown_after_never_polling_ok`, `worker_shutdown_api`, `graceful_shutdown_sends_shutdown_worker_rpc_during_initiate`, `validate_enables_auto_enroll_capability`, `validate_without_auto_enroll_leaves_capabilities_off`, `unchunked_history_skips_jobless_tasks`, `signals_in_separate_heartbeat_tasks_preserve_live_clocks`, `test_task_type_combinations_unified` + the 8 nexus ones → **Lane 6** |
| `core_tests/mod.rs` | 3 | `packages/core/worker_tasks_tests.blood` | `after_shutdown_server_is_not_polled`, `shutdown_interrupts_both_polls`, `ignores_workflow_options_updated_event` |
| `core_tests/local_activity_eviction.rs` | 1 | `packages/core/worker_tasks_tests.blood` | `local_activity_queued_before_eviction_runs_only_for_rebuilt_run` |
| `core_tests/local_activity_workflow_task.rs` | 1 | `packages/core/worker_tasks_tests.blood` | `failed_tasks_from_every_history_page_are_named` (the deferred paging one) |

**Prerequisites:** L0-a, L0-b, L0-k. **Does NOT need** the update machinery (the legacy-query
legs are Lane 3).
**Owns:** `packages/core/worker_tasks_tests.blood`, `packages/core/workers_tests.blood`.
**Estimate: ~55 tests, ~5000 our-LOC, 0 new prod LOC (given L0-a/L0-b).**

---

### Lane 3 — queries + updates + replay-flag (`core_tests/queries.rs`, `updates.rs`, `replay_flag.rs`, `query_eviction.rs`)

**Value: ~27 tests. Blocked on the in-flight M5b-2b work — this lane starts the moment it lands.**

| their file | their tests | our port |
|---|---|---|
| `core_tests/queries.rs` | 15 | `packages/core/queries_tests.blood` (**new, owned**) |
| `core_tests/updates.rs` | 9 | `packages/core/updates_tests.blood` (**new, owned**) |
| `core_tests/replay_flag.rs` | 2 | `packages/core/replay_flag_tests.blood` (**new, owned**) |
| `core_tests/query_eviction.rs` | 1 | `packages/core/queries_tests.blood` |

Their names (all missing): `legacy_query`, `cached_legacy_query_sees_lang_flags_not_yet_in_history`,
`new_queries`, `legacy_query_failure_on_wft_failure`, `query_failure_because_nondeterminism`,
`legacy_query_after_complete`, `query_cache_miss_causes_page_fetch_dont_reply_wft_too_early`,
`query_replay_with_continue_as_new_doesnt_reply_empty_command`,
`legacy_query_response_gets_not_found_not_fatal`, `legacy_query_too_large_responds_with_failure`,
`new_query_fail`, `legacy_query_combined_with_timer_fire_repro`,
`build_id_set_properly_on_query_on_first_task`, `queries_arent_lost_in_buffer_void`,
`a_cached_run_takes_the_next_task_after_a_legacy_query_fails_to_catch_up`,
`replay_with_empty_first_task`, `initial_request_sent_back`, `speculative_wft_with_command_event`,
`replay_with_signal_and_update_same_task`, `update_activation_has_update_id`,
`update_activation_has_propagated_nexus_serialization_context`,
`discarded_first_task_rejection_tasks`, `cached_worker_capturing_completions`,
`evicted_then_reinitialized`, `rejection_and_update_completions`, `replay_persisted_update_completion`,
`reject_update`, `accept_update`, `patch_after_discarded_first_task_rejection_replays`,
`default_enabled_lang_flag`,
`lang_flag_selection_after_discarded_first_task_rejection_matches_replay`, `signal_cmds_unless_flag`,
`cached_replay_of_other_workers_task_ignores_discarded_lang_flags`,
`replay_flag_correct_with_query`,
`replay_flag_correct_signal_before_query_ending_on_wft_completed`,
`preserves_queries_buffered_during_same_run_eviction`.

**Prerequisites:** M5b-2b (**in flight** — `phase2-step5-update-queries`), L0-a, L0-b, L0-k.
**Owns:** `packages/core/queries_tests.blood`, `packages/core/updates_tests.blood`,
`packages/core/replay_flag_tests.blood`.
**Estimate: ~27 tests, ~3500 our-LOC.**

---

### Lane 4 — the activity worker (`core_tests/activity_tasks.rs` + `worker/activities.rs` + the heartbeat manager)

**Value: ~46 tests. Needs L0-g (heartbeat manager) + L0-a.**

| their file | their tests | our port |
|---|---|---|
| `core_tests/activity_tasks.rs` | 29 | `packages/core/activity_tasks_tests.blood` (**new, owned**) |
| `worker/activities.rs` | 5 | `packages/core/activity_manager_tests.blood` (**new, owned**) |
| `worker/activities/activity_heartbeat_manager.rs` | 7 | `packages/core/activity_heartbeat_tests.blood` (**new, owned**) |
| `worker/heartbeat.rs` | 5 | `packages/core/worker_heartbeat_tests.blood` (**new, owned**) |
| `worker/mod.rs` | 8 | `packages/core/worker_config_tests.blood` (**new, owned**) — the 8 unported config legs |

Their names (all missing; `three_tasks` is a *helper*, not a test — 28 tests, not 29):
`max_activities_respected`, `activity_not_found_returns_ok`,
`heartbeats_report_cancels_only_once`, `activity_cancel_interrupts_poll`, `activity_poll_timeout_retries`,
`many_concurrent_heartbeat_cancels`, `activity_timeout_no_double_resolve`,
`can_heartbeat_acts_during_shutdown`, `worker_shutdown_awaits_activity_completion_flushing_result`,
`complete_act_with_fail_includes_latest_heartbeat`, `oversized_throttled_heartbeat_failure_is_reported`,
`activity_failure_distinguishes_no_heartbeat_from_empty_heartbeat`,
`activity_cancellation_still_flushes_latest_heartbeat`, `activity_rpcs_carry_resource_id`,
`payload_too_large_status`, `assert_payloads_too_large_retryable`,
`oversized_activity_result_failure_includes_latest_heartbeat`, `oversized_cancel_details_fails_activity`,
`oversized_final_heartbeat_details_replace_reported_failure`, `oversized_heartbeat_fails_activity`,
`max_tq_acts_set_passed_to_poll_properly`, `max_worker_acts_per_second_respected`,
`no_eager_activities_requested_when_worker_options_disable_it`,
`activity_tasks_from_completion_are_delivered`, `retryable_net_error_exhaustion_is_nonfatal`,
`cant_complete_activity_with_unset_result_payload`, `graceful_shutdown`,
`activities_must_be_flushed_to_server_on_shutdown`, `heartbeat_response_can_be_paused`,
plus the activity-manager + heartbeat-manager + worker-heartbeat names.

**Also in this lane:** `crates/sdk-core/src/worker/mod.rs`'s 8 unported unit tests
(`activity_timeouts_maintain_permit`, `activity_errs_dont_eat_permits`,
`test_default_configuration_polls_all_types`, `test_all_combinations`,
`rejects_versioning_behavior_when_versioning_off`,
`resolve_effective_behavior_enrolls_unset_with_capability`,
`resolve_effective_behavior_unset_without_capability_defaults`,
`resolve_effective_behavior_configured_unchanged`) → `packages/core/worker_config_tests.blood`
(**new, owned**) — these are config-validation legs that need no new production code.

**Prerequisites:** L0-a, L0-g (heartbeat manager, worker heartbeat).
**Owns:** `packages/core/activity_tasks_tests.blood`, `packages/core/activity_manager_tests.blood`,
`packages/core/activity_heartbeat_tests.blood`, `packages/core/worker_heartbeat_tests.blood`,
`packages/core/worker_config_tests.blood`.
**Estimate: ~54 tests, ~5500 our-LOC, ~1200 prod LOC (the heartbeat manager).**

---

### Lane 5 — the client surface (`crates/client`'s 196 tests + the client-side integ tests)

**Value: ~114 their tests ported + ~46 integ unblocked.** Runs **parallel** to the core lanes —
it touches `packages/client` only, which no core lane touches.

| their file | their tests | our port |
|---|---|---|
| `crates/client/src/lib.rs` | 51 | `packages/client/client_tests.blood` (**owned**) |
| `crates/client/src/schedules.rs` | 43 | `packages/client/schedules_tests.blood` (**new, owned**) — **out of M6 core but in the client lane** |
| `crates/client/src/worker.rs` | 18 | `packages/client/worker_tests.blood` (**new, owned**) |
| `crates/client/src/retry.rs` | 12 | `packages/client/retry.blood` (**owned**) |
| `crates/client/src/workflow_handle.rs` | 11 | `packages/client/workflow_handle_tests.blood` (**owned**) |
| `crates/client/src/envconfig.rs` | 11 | `packages/client/envconfig_tests.blood` (**new, owned**) — deferred surface |
| `crates/client/src/dns.rs` | 10 | `packages/client/dns_tests.blood` (**new, owned**) |
| `crates/client/src/grpc.rs` | 9 | `packages/client/transport_tests.blood` (**owned**) |
| `crates/client/src/nexus/tests.rs` | 6 | `packages/client/nexus_tests.blood` (**new, owned**) |
| `crates/client/src/errors.rs` | 4 | `packages/client/errors_tests.blood` (**owned**) |
| `crates/client/src/replaceable.rs` | 3 | `packages/client/replaceable_tests.blood` (**new, owned**) |
| `crates/client/src/proxy.rs` | 3 | `packages/client/proxy_tests.blood` (**new, owned**) |
| `crates/client/src/activity/activity_handle.rs` | 3 | `packages/client/activity_handle_tests.blood` (**new, owned**) |
| `crates/client/src/tls_tests.rs` / `rpc_options.rs` / `plugins.rs` / `async_activity_handle.rs` | 4 | `packages/client/tls_tests.blood` etc. (**owned**) |
| `integ_tests/client_tests.rs` | 15 | `packages/client/live_tests.blood` (**owned**) |
| `integ_tests/workflow_client_tests.rs` | 4 | `packages/client/live_tests.blood` |
| `integ_tests/polling_tests.rs` | 4 | `packages/client/live_tests.blood` |
| `integ_tests/pagination_tests.rs` | 2 | `packages/client/live_tests.blood` |
| `integ_tests/visibility_tests.rs` | 3 | `packages/client/live_tests.blood` |
| `integ_tests/schedule_tests.rs` | 13 | `packages/client/schedules_tests.blood` |
| `integ_tests/standalone_activity_tests.rs` | 5 | `packages/client/standalone_tests.blood` (**new, owned**) |

**Prerequisites:** the client-RPC-widening branch (**in flight**).
**Owns:** all of `packages/client/**` **except** the files the in-flight session is editing**
(`client.blood`, `connection.blood`, `options.blood`, `transport.blood`, `call.blood`,
`retry.blood`) — coordinate: the widening session lands its RPC layer **first**, then this lane
adds only *test* files + the thin typed wrappers.
**Estimate: ~114 unit tests + ~46 integ, ~6000 our-LOC. Biggest test count of any lane.**

---

### Lane 6 — Nexus + event groups (the two standalone feature verticals)

**Value: ~54 tests. Two independent verticals — can be two lanes, but they share a
`packages/core/nexus.blood` + `packages/core/event_groups.blood` split so they stay disjoint.**

| their file | their tests | our port |
|---|---|---|
| `core_tests/nexus_operations.rs` | 8 | `packages/core/nexus_operations_tests.blood` (**owned**) |
| `worker/workflow/machines/nexus_operation_state_machine.rs` | 4 | `packages/core/nexus_machine_tests.blood` (**owned**) |
| `worker/nexus.rs` | 3 | `packages/core/nexus_worker_tests.blood` (**owned**) |
| `core_tests/workers.rs`'s nexus legs | 8 | `packages/core/nexus_worker_tests.blood` |
| `integ_tests/workflow_tests/nexus.rs` | 7 | `packages/core/nexus_live_tests.blood` (**new, owned**) |
| `integ_tests/workflow_tests/nexus_workers.rs` | 3 | `packages/core/nexus_live_tests.blood` |
| `integ_tests/workflow_tests/nexus_typed.rs` | 2 | `packages/core/nexus_live_tests.blood` |
| `integ_tests/workflow_tests/nexus_standalone.rs` | 2 | `packages/core/nexus_live_tests.blood` |
| `core_tests/event_groups.rs` | 5 | `packages/core/event_groups_tests.blood` (**owned**) |
| `integ_tests/workflow_tests/event_groups.rs` | 19 | `packages/core/event_groups_tests.blood` |
| `core_tests/workers.rs`'s `nexus_request_deadline_*` / `nexus_task_completion_*` | 5 | `packages/core/nexus_worker_tests.blood` |

**Prerequisites:** L0-f (Nexus production code — **the lane's own first job**), L0-j (event
groups + `core-history`), L0-a, L0-k.
**Owns:** `packages/core/nexus*.blood`, `packages/core/event_groups*.blood`.
**Estimate: ~54 tests, ~8000 our-LOC, ~2200 prod LOC.**
**Note:** Nexus needs the client-side Nexus RPCs → coordinate with **Lane 5** (client owns
`packages/client/nexus*`; core owns `packages/core/nexus*`).

---

### Lane 7 — the replayer (the headline feature)

**Value: ~20 tests, but it is the *headline*: `WorkflowReplayer` is a headline feature of their
SDK and the parity checklist's most visible row.**

**See §4 for the full assessment.** Short version:

| their file | their tests | our port |
|---|---|---|
| `crates/sdk-core/src/replay/mod.rs` | 2 | `packages/core/replay_tests.blood` (**owned by Lane 0's L0-i**) |
| `crates/sdk-core/src/replay/history_info.rs` | 2 | `packages/core/replay_tests.blood` |
| `integ_tests/workflow_tests/replay.rs` | 12 | `packages/sdk/replay_tests.blood` (**new, owned**) |
| `integ_tests/workflow_replayer_tests.rs` | 8 | `packages/sdk/replay_tests.blood` |

**Prerequisites:** L0-i (the replay worker + `HistoryForReplay`), L0-k (canned histories),
**L0-h (the lang SDK)** for the `integ_tests` half, M5b-2b for the update legs.
**Owns:** `packages/sdk/replay_tests.blood`, `packages/sdk/workflow_replayer.blood`.
**Estimate: ~22 tests, ~2500 our-LOC.** The 8 `workflow_replayer_tests.rs` names:
`workflow_replayer_replays_completed_workflow`, `workflow_replayer_replays_incomplete_workflow`,
`workflow_replayer_replays_failed_workflow`, `workflow_replayer_reports_nondeterminism`,
`workflow_replayer_replays_history_with_workflow_task_failure`,
`workflow_replayer_returns_ordered_results_for_multiple_histories`,
`workflow_replayer_returns_every_outcome_in_order`, `workflow_replayer_applies_plugins`.
The 12 `workflow_tests/replay.rs` names: `replay_flag_is_correct`,
`replay_flag_is_correct_partial_history`, `timer_workflow_replay`,
`workflow_nondeterministic_replay`, `replay_using_wf_function`,
`replay_ending_wft_complete_with_commands_but_no_scheduled_started`, `replay_abrupt_ending`,
`replay_ok_ending_with_terminated`, `replay_ok_ending_with_timed_out`, `replay_shutdown_worker`,
`multiple_histories_replay`, `multiple_histories_can_handle_dupe_run_ids`,
`replay_old_patch_format`, `replay_ends_with_empty_wft`.

---

### Lane 8 — the lang SDK (`packages/workflow`) — **the elephant**

**Value: unlocks ~300 of the 525 `integ_tests` + the 94 `crates/workflow` tests. But it is a
14.7k-LOC port, not a test port.** It is **not** a "parity sweep" lane — it is a separate
milestone (M7). It is listed here so the gatekeeper knows the **critical path**: **no
`integ_tests` lane can start before it lands.**

Splitting it: `packages/workflow` → `workflow_context.blood` (+ `workflow_context/options.blood`),
`workflow_future.blood`, `runtime.blood`, `runtime/instance.blood`, `cancellation.blood`,
`workflow_interceptors.blood`, `event_groups.blood`, `nexus.blood`.
Their 94 tests: `workflow_context.rs` (44), `workflow_context/options.rs` (11),
`runtime/instance.rs` (11), `nexus/tests.rs` (9), `event_groups.rs` (5),
`workflow_interceptors.rs` (4), `cancellation.rs` (4), `runtime/mod.rs` (3),
`options/nexus.rs` (1), `runtime/model.rs` (1).

**Recommendation: do NOT schedule Lane 8 in M6.** Schedule it as **M7**, then the `integ_tests`
become **M8**. M6 = Lanes 0–7 (the `core_tests` + unit-test sweep, ~250 tests).

---

## 4. Replay — the assessment

**Their replay has two layers:**

1. **The core replay worker** (`crates/sdk-core/src/replay/mod.rs`, 361 LOC) — a `Worker` whose
   client is a `MockManualWorkerClient` fed a **stream of `HistoryForReplay`**, with
   `max_cached_workflows = 1` and `workflow_task_poller_behavior = SimpleMaximum(1)`. It drives
   the *real* engine over a recorded history and reports nondeterminism.
2. **The lang-level `WorkflowReplayer`** (`crates/sdk/src/workflow_replayer.rs`, 542 LOC) — a
   user-facing API: `WorkflowReplayer::new(options)`, `.replay_workflow(history)`,
   `.replay_workflows(histories)` → `Vec<WorkflowReplayResult>` with an optional
   `WorkflowReplayFailure`. It registers workflows, runs the core replay worker, and captures
   the per-run outcome via a `ReplayOutcomeInterceptor`.

**What our `history_builder.blood` already supports (1220 LOC):**

- `TestHistoryBuilder` with `add`, `add_by_type` (**missing**), `modify_event`,
  `add_workflow_task_scheduled` / `_started` / `_completed` / `_timed_out` / `_failed_new_id` /
  `_failed_with_failure` (**3 missing**), `add_activity_task_scheduled` / `_started` /
  `_completed` / `_cancel_requested` (**1 missing**) / `_failed`, `add_timer_started` /
  `_fired`, `add_signal_wf`, `add_external_signal_completed` / `_failed`,
  `add_cancel_external_wf` / `_completed` / `_failed`, `add_cancel_requested`,
  `add_cancelled`, `add_continued_as_new`, `add_workflow_execution_completed` / `_failed` /
  `_terminated` (**missing**) / `_timed_out` (**missing**),
  `add_local_activity_marker` / `_result_marker` / `_result_marker_with_time` (**missing**) /
  `_cancel_marker` / `_fail_marker` (**missing**), `add_has_change_marker`,
  `add_upsert_search_attrs_for_patch`, `add_update_accepted` / `_completed`,
  `add_full_wf_task` (**missing**), `add_we_signaled` (**missing**),
  `add_wfe_started_with_wft_timeout` (**missing** — the deferred paging test needs it),
  `set_flags_first_wft` / `set_flags_last_wft`, `set_wf_input` / `set_wf_type`,
  `default_wes_attribs`, `default_act_sched`, `current_event_id`, `last_event`,
  `wft_start_time`, `get_full_history_info`, `get_history_info`, `get_one_wft`,
  `from_history`, `history_info_from_events`.
- `HistoryInfo` (their `history_info.rs`): ours lives inside `history_builder.blood`
  (`full_history_info` / `history_info_from_events`) — **but their `HistoryInfo` has
  `new_from_history`, `make_incremental`, `events`, `orig_run_id`, `wf_task_count`,
  `as_poll_wft_response`, `previous_started_event_id`, `workflow_task_started_event_id`** —
  we have the last two (on `HistoryUpdate`) and `events`; **missing: `make_incremental`,
  `as_poll_wft_response` (this is what L0-a needs!), `new_from_history` with `to_wf_task_num`.**
- 8 `canned_histories` (`canned_single_timer`, `canned_cancel_timer`, `canned_parallel_timer`,
  `canned_single_activity`, `canned_single_failed_activity`, `canned_three_wfts_then_heartbeats`,
  `canned_wft_timeout_repro`, `canned_workflow_fails_with_reset_after_timer`) — **30 of their 44
  are missing.**

**What a replay lane needs:**

| need | their source | status |
|---|---|---|
| `HistoryForReplay` (a history + the workflow id to replay it under) | `replay/mod.rs:186` | **MISSING** — new |
| `init_replay_worker` (the `Worker` over a `MockManualWorkerClient` + a history stream) | `replay/mod.rs:80` | **MISSING** — needs L0-a |
| `HistoryInfo.as_poll_wft_response` (turn a history into a poll response) | `replay/history_info.rs:159` | **MISSING** — this is L0-a's core |
| `HistoryInfo.make_incremental` (the incremental-replay mode) | `replay/history_info.rs:127` | **MISSING** |
| the `ReplayOutcomeInterceptor` (capture the per-run replay outcome) | `crates/sdk/src/workflow_replayer.rs` | **MISSING** — new |
| `WorkflowReplayerOptions` / `WorkflowReplayer` / `WorkflowReplayResult` / `WorkflowReplayFailure` / `WorkflowReplayError` | `crates/sdk/src/workflow_replayer.rs` | **MISSING** — new |
| `packages/workflow` (the lang) to replay *against* | `crates/workflow/**` | **MISSING** — Lane 8 / M7 |
| the `WorkflowMachines` **replay** path: `wm_apply_next_task_if_ready` looping over the run's buffered history, `is_replaying` true until the last WFT, `replay_matches_live_activations` | `managed_run.rs` | **PARTIAL** — M5a ported the multi-sequence loop (`wm_apply_next_task_if_ready`); the **replay-flag** semantics and the "matches live activations" assertion are not yet covered |

**Conclusion:** the replay lane is **two-part**:
- **Part A (M6, ~6 tests): the core replay worker** — `replay/mod.rs`'s 2 + `history_info.rs`'s 2
  + `managed_run.rs`'s `replay_matches_live_activations` + `histories_without_activation_indices*`
  (4). Landed as part of **L0-i** (Lane 0). **No lang SDK needed.**
- **Part B (M8, after the lang SDK): the lang-level `WorkflowReplayer`** — the 8
  `workflow_replayer_tests.rs` + the 12 `workflow_tests/replay.rs`. **Blocked on Lane 8.**

---

## 5. Fan-out summary

| lane | groups | their tests | est. our-LOC | new prod LOC | prerequisites | blocked on in-flight? |
|---|---|---|---|---|---|---|
| **0** (substrate) | mock harness, history builder, run cache, replay worker | 0 (enables ~250) | ~4400 | ~4400 | — | no |
| **1** | machine/orchestrator sweep | **~30** | ~2500 | 0 | L0-k | no |
| **2** | worker-level sweep | **~55** | ~5000 | 0 | L0-a, L0-b, L0-k | no |
| **3** | queries + updates + replay flag | **~27** | ~3500 | 0 | M5b-2b, L0-a, L0-b, L0-k | **yes** (M5b-2b) |
| **4** | activity worker + heartbeats | **~54** | ~5500 | ~1200 | L0-a, L0-g | no |
| **5** | the client surface | **~160** | ~6000 | ~500 | client RPC widening | **yes** (client lane) |
| **6** | Nexus + event groups | **~54** | ~8000 | ~2200 | L0-f, L0-j, L0-a, L0-k | no |
| **7** | the replayer (core half) | **~6** | ~1500 | ~900 | L0-i, L0-k | no |
| **8** | the lang SDK | 94 + ~300 unblocked | ~14700 | ~14700 | — | **the critical path** |
| | **M6 total (Lanes 0–7)** | **~378** | **~36400** | **~9200** | | |

**Recommended M6 = Lanes 0, 1, 2, 4, 6, 7 (~200 tests, no M5b-2b dependency) + Lane 3 once
M5b-2b lands + Lane 5 in parallel with the client session.** Lanes 8 → M7, the `integ_tests`
→ M8.

### 5.1 Disjointness matrix (file ownership — no two lanes touch the same file)

| file | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| `packages/core/history_builder.blood` | **own** | | | | | | | |
| `packages/core/canned_histories.blood` (new) | **own** | | | | | | | |
| `packages/core/mock_poll.blood` (new) | **own** | | | | | | | |
| `packages/core/run_cache.blood` (new) | **own** | | | | | | | |
| `packages/core/replay.blood` (new) | **own** | | | | | | | |
| `packages/core/workflow_machines_tests.blood` | | **own** | | | | | | |
| `packages/core/machines_tests.blood` | | **own** | | | | | | |
| `packages/core/workflow_cancels_tests.blood` (new) | | **own** | | | | | | |
| `packages/core/worker_tasks_tests.blood` (new) | | | **own** | | | | | |
| `packages/core/workers_tests.blood` (new) | | | **own** | | | | | |
| `packages/core/queries_tests.blood` (new) | | | | **own** | | | | |
| `packages/core/updates_tests.blood` (new) | | | | **own** | | | | |
| `packages/core/replay_flag_tests.blood` (new) | | | | **own** | | | | |
| `packages/core/activity_tasks_tests.blood` (new) | | | | | **own** | | | |
| `packages/core/activity_manager_tests.blood` (new) | | | | | **own** | | | |
| `packages/core/activity_heartbeat_tests.blood` (new) | | | | | **own** | | | |
| `packages/core/worker_heartbeat_tests.blood` (new) | | | | | **own** | | | |
| `packages/core/worker_config_tests.blood` (new) | | | | | **own** | | | |
| `packages/client/**` (test files) | | | | | | **own** | | |
| `packages/core/nexus*.blood` | | | | | | | **own** | |
| `packages/core/event_groups*.blood` | | | | | | | **own** | |
| `packages/sdk/workflow_replayer.blood` (new) | | | | | | | | **own** |
| `packages/sdk/replay_tests.blood` (new) | | | | | | | | **own** |

**Shared-production-file rule:** `packages/core/workflow_machines.blood`,
`packages/core/workflows.blood`, `packages/core/worker.blood` and `packages/core/machines.blood`
are touched by several lanes. **Rule: production edits to those four files are serialised —
each lane opens a PR against `main` and the gatekeeper merges them in lane order (0 → 1 → 2 → 3
→ 4 → 6 → 7), so no lane branches from a stale base.** Lanes must not edit those files in the
same PR as another lane's PR; if a lane needs a production change there, it lands it as its own
commit *first*, and the next lane rebases.

**Conflict hot-spots to watch:**

| file | who wants it | mitigation |
|---|---|---|
| `packages/core/workflow_machines.blood` | 0 (eviction wiring), 1 (test-only), 3 (query/update), 6 (nexus arm) | serialised merges; Lane 0 lands eviction first, Lane 3 lands queries second, Lane 6 lands nexus third |
| `packages/core/history_builder.blood` | 0 (own), then **everyone** reads it | Lane 0 lands the complete builder first; downstream lanes only *read* it. If a downstream lane needs a new `add_*`, it adds a **new** helper in its own test file, or files a Lane-0 request |
| `packages/core/machines.blood` | 1 (test-only), 6 (nexus variant) | Lane 6 adds the `Machines::Nexus` variant after Lane 1's test-only edits are merged |
| `packages/client/client.blood` | 5 | the in-flight client session lands its RPC layer first; Lane 5 adds only test files + thin typed wrappers in *new* files |
| `packages/sdk/**` | 7, 8 | Lane 7 owns `workflow_replayer.blood` + `replay_tests.blood`; Lane 8 (M7) owns the rest of `packages/sdk` |

---

## 6. Definition-of-done for an M6 lane

Per `AGENTS.md` ("Definition of done (per slice)"), each lane lands when:

1. Every test in its slice is ported **by name** (their test name → our `test "..."` name), and
   the lane's CLONE-MAP entry carries the **their-test → our-port parity table** (the M5b-2a-1
   table format).
2. `blood check` clean; `blood lint` at or below the 129-finding baseline; `blood test` green;
   `bloodstack-lint --write` applied to the changed `.blood` files.
3. A **live** leg against `temporal server start-dev` (h2c 127.0.0.1:7233) where the slice has a
   user-visible behaviour, with the transcript in `parity/interop/`.
4. Every intentional divergence from their test recorded as a **dated** CLONE-MAP entry.

## 7. Open questions for the gatekeeper

1. **Is `crates/streams` (14) + `crates/core-history` (8) in M6?** The plan says **no** — they
   are separate protocol work and `core-history` gates the event-group lane (L0-j). If the
   gatekeeper wants event groups in M6, `core-history` (543 LOC) must be ported first.
2. **`packages/common`'s missing surface** (`search_attributes` 45 tests, `external_storage` 35,
   `payload_limits` 18, `envconfig` 25, `payload_visitor` 12) — currently unassigned. It gates
   `integ_tests/external_storage_tests.rs` (23). Recommend a **Lane 9** or an explicit deferral.
3. **Is `crates/sdk`'s remaining surface** (`nexus` 24, `plugins` 8, `opentelemetry` 8,
   `testing` 7) in M6? `testing.rs` (7) is the `WorkflowEnvironment` test server — it would
   unlock a *lot* of integ tests without a live server. Recommend **Lane 10** or M7.
4. **Does the `integ_tests` half belong in M6 at all?** The plan's answer is **no** (it needs
   the lang SDK, L0-h). If the gatekeeper disagrees, every integ lane is blocked on Lane 8
   (14.7k LOC) and M6 becomes M6+M7.
5. **The `core_tests` mock harness (L0-a) — is it worth the ~600 LOC?** It unlocks ~150 tests
   across Lanes 1–4. **Yes.** But it is the item most likely to slip, because their harness is
   `Box<dyn Fn>`-heavy (mockall) and Blood has no trait objects — the port must re-express the
   matcher closures as data (a `MockWorkerClient` value with an expectation list, the way the
   existing `Scripted` `GrpcCaller` already does). Budget it as a real design task, not a
   mechanical port.
