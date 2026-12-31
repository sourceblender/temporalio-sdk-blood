# `temporalio-sdk-core` evaluation — subsystem map, classification, sequencing

Date: 2026-12-31 · Reference `~/Projects/sdk-rust` @ `5aee6c92` (read-only) · Blood 0.0.28
LOC = `wc -l`; **prod** excludes each file's inline `mod tests`.

## 0. Headline

| | LOC |
|---|---|
| `crates/sdk-core` all `.rs` (src + tests + benches) | 110,420 |
| `src/` total | 59,222 |
| `src/` minus `core_tests/` (14,233) + `test_help/` (1,810) | 43,179 |
| **`src/` production code** | **~33,570** |

The 110k headline is ~⅓ test scaffolding. The real target is **~33.5k**, of which `worker/` is 25.1k (75%).

## 1. Inventory

### 1.1 `src/` top level

| Path | total | prod | What |
|---|---|---|---|
| `worker/` | 32,260 | 25,069 | the engine (§1.2–1.4) |
| `core_tests/` | 14,233 | — | unit tests — **parity oracle, not ported** |
| `replay/` | 2,747 | 2,486 | `canned_histories` 1411 (fixtures), `history_builder` 713, `history_info` 262, `mod` 132 |
| `pollers/` | 2,226 | 1,393 | `poll_buffer` 901, `mod` 287, `sticky` 226 |
| `test_help/` | 1,810 | — | mocks/fixtures |
| `telemetry/` | 1,777 | 1,236 | `metrics.rs` 1201 — metric names + recorders |
| `ephemeral_server/` | 1,322 | 944 | downloads + runs a dev server |
| `abstractions.rs` (+`take_cell`) | 698 | ~505 | `MeteredPermitDealer`, slot plumbing |
| `protosext/` | 628 | 529 | proto extensions; `protocol_messages` 174 (update protocol) |
| `internal_flags.rs` | 416 | 249 | `CoreInternalFlags` — server-driven gates |
| `lib.rs` | 395 | 395 | re-exports |
| `retry_logic.rs` | 372 | 137 | `ValidatedRetryPolicy` |
| `environment.rs` | 218 | 218 | runtime/env detection |
| `debug_client.rs` + `histfetch.rs` | 120 | 120 | dev binaries |

### 1.2 `worker/` (25,069 prod)

| Path | prod | Role |
|---|---|---|
| `mod.rs` | 2,601 | `Worker`, `WorkerConfig`, slot wiring, shutdown, **the lang API** (`poll_workflow_activation` / `complete_workflow_activation` / `poll_activity_task` / `complete_activity_task` / `poll_nexus_task` / `complete_nexus_task`) |
| `client.rs` (+`mocks` 185) | 1,259 | `WorkerClient` trait (**16 RPCs**) + `WorkerClientBag`; paginated WFT completion |
| `activities.rs` | 1,047 | `WorkerActivityTasks` — **the activity task machine** (poll/complete/cancel/local timeouts) |
| `activities/local_activities.rs` | 1,168 | `LocalActivityManager` |
| `activities/activity_heartbeat_manager.rs` | 482 | heartbeats |
| `heartbeat.rs` | 373 | worker heartbeats / shared-namespace worker |
| `nexus.rs` | 670 | `NexusManager` |
| `tuner.rs` + `resource_based` + `fixed_size` | 346+829+57 | slot suppliers |
| `slot_provider.rs` | 182 | slot provider |

### 1.3 `worker/workflow/` — wft / workflow-runs machinery (6,381 prod)

| Path | prod | Role |
|---|---|---|
| `mod.rs` | 2,090 | `Workflows`: owns pollers, activation stream, completion handling, WFT failure reporting |
| `managed_run.rs` | 1,870 | `ManagedRun` — one cached run: outstanding WFT + activation, buffering, eviction |
| `history_update.rs` | 935 | `HistoryUpdate` + `HistoryPaginator` — **WFT chunking**, page fetch |
| `workflow_stream.rs` | 869 | `WFStream` — the single-threaded run loop (`LocalSet` in Rust) |
| `streams/mod.rs` | 245 | Temporal **Streams** feature (unrelated to workflow runs) |
| `wft_poller.rs` / `wft_extraction.rs` | 158 / 168 | build WFT poller; poll-response → `PermittedWFT` |
| `run_cache` / `driven_workflow` / `activation_order` | 151 / 87 / 53 | LRU run cache, activation-job queue, LA replay ordering |

### 1.4 `worker/workflow/machines/` — the FSMs (9,114 prod)

`workflow_machines.rs` **2,105** (orchestrator: `WorkflowMachines`, `MachineResponse`, event/command dispatch, machine arena) + `local_acts.rs` 124 + `mod.rs` ~280 (`Machines` enum, `TemporalStateMachine`, `WFMachinesAdapter`).

**16 active `fsm!` machines** (+1 disabled, `cancel_nexus_op`):

| machine | prod | st | ev | tr | | machine | prod | st | ev | tr |
|---|---|---|---|---|---|---|---|---|---|---|
| `child_workflow` | 930 | 10 | 15 | 52 | | `cancel_external` | 214 | 5 | 5 | 5 |
| `local_activity` | 866 | 8 | 8 | 19 | | `upsert_search_attributes` | 178 | 3 | 2 | 2 |
| `activity` | 837 | 12 | 12 | 29 | | `complete_workflow` | 118 | 3 | 3 | 3 |
| `nexus_operation` | 784 | 7 | 12 | 43 | | `fail_workflow` | 114 | 3 | 3 | 3 |
| `update` | 420 | 11 | 6 | 15 | | `continue_as_new` | 105 | 3 | 3 | 3 |
| `signal_external` | 302 | 6 | 6 | 10 | | `modify_workflow_properties` | 102 | 3 | 2 | 2 |
| `patch` | 274 | 6 | 3 | 5 | | `cancel_workflow` | 97 | 3 | 3 | 3 |
| `timer` | 273 | 7 | 7 | 11 | | `workflow_task` | 264 | 6 | 5 | 7 |
| **TOTAL** | **5,878** | **98** | **97** | **214** | | | | | | |

## 2. Classification

**P** port as-is · **B** Blood pkg/std replaces · **C** collapse · **D** defer

| Subsystem | prod | Class | Note |
|---|---|---|---|
| `worker/mod.rs` — Worker/config/lang API | 2,601 | **P** | `CancellationToken`→`std.tasks`; `Arc<dyn WorkerClient>`→enum or `needs` service (**no trait objects in Blood**) |
| `worker/client.rs` — 16 RPCs | 1,259 | **P/B** | tonic→`grpc`; `backon`→`schedule`; keep paginated-completion logic |
| `pollers/` | 1,393 | **P/B** | `futures::Stream`→`std.sync.Channel`; `Box<dyn Poller<T>>`→enum; `tokio::select!`→`race`/`with_timeout` |
| `abstractions.rs` — permits/slots | ~505 | **P/B** | `parking_lot`/`watch`→`std.sync.{Mutex,WaitFlag}` |
| `workflow/{mod,managed_run,workflow_stream}` | 4,829 | **P** | the heart; `LocalSet` run loop → one `std.tasks` task + owned channel |
| `history_update`+`wft_extraction`+`wft_poller` | 1,261 | **P** | WFT chunking is load-bearing — port exactly |
| `machines/{workflow_machines,mod}` | 2,385 | **P** | `SlotMap`→`std.Map`+key; `enum_dispatch`→explicit `match` |
| 16 `fsm!` machines | 5,878 | **P (reshaped)** | §5 — no macro; flat `(state,event)` match |
| `internal_flags.rs` | 249 | **P** | small, load-bearing for replay determinism |
| `protosext/` | 529 | **P** | `prost_types::Any`→`proto` |
| `retry_logic.rs` | 137 | **B** | `schedule` backoff; keep validation |
| `telemetry/metrics.rs` | 1,201 | **B/D** | → `std.Log` + `metrics` pkg; ship a **no-op** `MetricsContext` first |
| `replay/` | 2,486 | **D** | `canned_histories` is fixtures; `history_builder` only for replay tests |
| `worker/activities.rs` + heartbeat mgr | 1,529 | **P** | needed for hello-world |
| `local_activities.rs` | 1,168 | **D** | phase 3+ |
| `nexus.rs` + `nexus_operation` machine | 1,454 | **D** | phase 4 |
| `worker/heartbeat.rs` | 373 | **D** | worker versioning |
| `tuner*` | 1,232 | **B/D** | fixed-size first; `resource_based` (829) defers — `sysinfo` has no Blood equivalent |
| `ephemeral_server/` | 944 | **D** | we use a real `temporal server start-dev` |
| `environment.rs` | 218 | **C** | Blood has one runtime |
| `core_tests/` + `test_help/` | 16,043 | **C as code** | port the *assertions* into Blood tests, not the harness |
| `debug_client.rs`, `histfetch.rs` | 120 | **C** | dev binaries |
| `sdk-core-c-bridge` | 7,390 | **C** | no FFI boundary |
| `crates/core-history` | 543 | **D** | standalone history-structure-hash bin; needs `prost-reflect` |
| `temporalio-streams` usage | 245 | **D** | Streams feature |

Net: **~14k LOC** to write for full core; **~5.5k** for the hello-world slice.

## 3. Minimal vertical slice — hello-world worker vs `temporal server start-dev`

Acceptance = their `crates/sdk/examples/hello_world/{worker,starter}.rs` pair, run side by side with the Rust SDK.

**Protos** (codegen): `workflowservice`, `history`, `command`, `common`, `enums`, `failure`, `taskqueue`, `sdk`, `protocol`, `query`, `update`; coresdk `workflow_activation`, `workflow_commands`, `workflow_completion`, `activity_task`, `activity_result`, `common`. Skip `nexus`, `child_workflow`, `external_data`, `core_interface`.

**`crates/client`** (Phase 1): `Connection`, `Client`, `start_workflow`, `get_result` + 9 worker RPCs — `PollWorkflowTaskQueue`, `RespondWorkflowTaskCompleted`, `RespondWorkflowTaskFailed`, `PollActivityTaskQueue`, `RespondActivityTaskCompleted`, `RespondActivityTaskFailed`, `RecordActivityTaskHeartbeat`, `GetWorkflowExecutionHistory`, `DescribeNamespace`.

**`crates/common`**: `TaskToken`, `Payload`/codec, `RetryPolicy`, `fsm_trait` (reshaped), `WorkflowSlotInfo`/`ActivitySlotInfo`.

**`crates/core`** — exactly:
1. `worker/mod.rs` — `Worker`, `WorkerConfig` (fixed slots, no tuner), 4 poll/complete APIs, shutdown.
2. `worker/client.rs` — `WorkerClient` + bag for the 9 RPCs.
3. `pollers/{mod,poll_buffer}.rs` — `LongPollBuffer` + `TaskPollerStream`. **No sticky** (`max_cached_workflows = 0`) drops `pollers/sticky.rs`.
4. `abstractions.rs` — `MeteredPermitDealer`, fixed-size only.
5. `worker/workflow/{mod,managed_run,workflow_stream,history_update,wft_extraction,wft_poller,run_cache,driven_workflow,activation_order}.rs`, LA hooks stubbed.
6. `machines/{mod,workflow_machines}.rs` + **5 machines**: `workflow_task`, `activity`, `timer`, `complete_workflow`, `fail_workflow`.
7. `worker/activities.rs` + `activity_heartbeat_manager.rs` (stub-able).
8. `internal_flags.rs`, `protosext/mod.rs` (no `protocol_messages` — no updates), `retry_logic.rs`.
9. `telemetry/` — **no-op** `MetricsContext`, trait-shaped so exporters drop in later.

**`crates/workflow` + `crates/sdk`** — minimal `WorkflowContext` that can `execute_activity` + return, and a `run()` that polls activations, runs the workflow, completes. Mirror their `workflow_future.rs` (929) + `workflow_executor.rs` (394).

**Out:** sticky queues, local activities, Nexus, updates/queries/signals, child workflows, replay, resource-based tuner, worker versioning, telemetry exporters, ephemeral server.

## 4. Recommended ordering

1. **Protos + client** (Phase 1, unchanged). Cheapest way to retire the biggest risk (gRPC/TLS/codegen in Blood). Nothing in core is testable without it.
2. **Core skeleton, no machines:** `Worker` + `pollers` + `worker/client` + `abstractions`, `Workflows` returning stub activations. Proves poll loop, slot accounting, shutdown, and long-poll/empty-response semantics (`pollers/mod.rs` has two tests encoding exactly this) against a live dev server.
3. **History plumbing:** `history_update` (chunking + pagination) + `wft_extraction` + `wft_poller`. Their own `arch_docs/workflow_task_chunking.md` names chunking the #1 complexity source — do it *before* machines so machine work has a stable `HistoryUpdate`.
4. **5 machines + `workflow_machines` orchestrator.** Ship `workflow_task` first — smallest (6 states, 7 transitions) and exercised by *every* WFT.
5. **Activity task machine** → **hello-world worker green.** Stop; run interop (Rust starter + Blood worker, and vice versa).
6. **Widen one machine at a time:** `timer` → `signal_external` → `update` (+`protosext/protocol_messages`) → `patch` → `child_workflow` → `local_activity` (+`local_activities.rs`) → `cancel_*`/`continue_as_new`/`modify_props`/`upsert_sa` → `nexus`.
7. **Replay** after the machine set is stable — replay *verifies* machines, so it is worthless before them.
8. **Telemetry exporters, resource-based tuner, worker versioning, Nexus** last; independently shippable, none blocks correctness.

One line: **risk concentrates in (a) the wire, (b) history chunking, (c) the machine orchestrator — and each is only observable end-to-end, so sequence as slices, never file-by-file translation.**

## 5. The FSM decision

**What the macro is.** `crates/macros/src/fsm_impl.rs` (524 LOC) + `crates/common/src/fsm_trait.rs` (181 LOC). Input: a 519-line DSL over 17 blocks (`Created --(Event(Dat), shared handler) --> Next;`). Per machine it emits: a `{Name}Transition<Ds>` alias; a `{Name}` struct (`Option<{Name}State>` + shared state); a `{Name}State` enum (one payload variant per state struct, `derive_more::From`/`Display`); an `is_final()` impl; a `{Name}Events` enum; multi-destination `AOrB` enums when one handler has several targets; and a `StateMachine` impl whose `on_event` is `match self.state.take() { Some(S::X(state_data)) => match event { … } }` — one arm per transition calling `state_data.handler(args)`, plus a catch-all that restores state and returns `MachineError::InvalidTransition`. It also emits a PlantUML `visualizer()` string.

**Scale.** 17 machines, 98 states, 97 event variants, **214 transitions**. Estimated generated output **~3.4k LOC** (≈44 boilerplate + 9/state + 1/event + 8/transition per machine) — ~6.6× the DSL. That is ~10% of core's prod LOC.

**Is a Blood `@derive` tractable? No.** Blood's derive set is closed — `Copy, Eq, Ord, Hash, Show, Default, std.SoA, std.Draw, bind.Pack, cli.Command, abi.C, abi.Metal, std.Json, std.JsonSchema`. There is no proc-macro / user-derive / macro facility at all (`blood pkg search fsm` and `codegen` return nothing; only `proto.gen` generates code, and only for protobuf).

**Three further Blood constraints break a literal transliteration:**
- **No trait objects** (`dyn Trait` → `unsupported_type`; "use `enum`, `<T: Trait>`, or `service` + `layer`"). Core's `Box<dyn Poller<T>>`, `Arc<dyn WorkerClient>`, `Arc<dyn SlotSupplier>`, `Rc<dyn LocalActivityRequestSink>` all become enums or `needs { }` services.
- **No blanket impls** (`impl<T> Trait for T` → `blanket_impl`). `machines/mod.rs` leans on two: `impl<SM> TemporalStateMachine for SM where SM: StateMachine + WFMachinesAdapter + …` and `impl<SM> OnEventWrapper for SM`. Both must become explicit per-machine impls or fold into the `Machines` enum match.
- **No `From`/`Display` derives.** The state enum's `derive_more::From` + `Display` become explicit conversions / `@derive(Show)`.

**Recommendation: hand-roll a flat, data-shaped machine — drop the typestate.**
- Per machine: `struct {Name} { state: {Name}State, shared: {Name}Shared }`; `{Name}State` is a plain payload-carrying enum (`@derive(Show)`), `{Name}Event` the event enum.
- One `fn on_event(mut self, ev) -> Result<Vec<Command>, MachineError>` whose body is a single `match (self.state, ev)` — **214 arms total**, ~8 lines each. Handlers become plain methods on the machine instead of typestate methods on the source-state struct.
- `TransitionResult<Sm, Ds>` collapses to `Transition { commands: Vec<Command>, next: State }`. **This is the single biggest simplification:** the per-destination generic (and its 214 `Transition<Ds>` signatures) disappears, at the cost of compile-time "this handler must land in state X" — which in Rust is only one `let res: XTransition<Y>` ascription from the macro, not real safety.
- `Machines` stays a 17-variant enum with an explicit `match` for `handle_event` / `handle_command` / `is_final_state` / `name` (replaces `enum_dispatch`).
- Keep a **declarative transition table** (`const` array of `(from, event, to)` per machine) so `visualizer()` and the coverage test (`machines/transition_coverage.rs`) survive — that preserves their 15 `machine_coverage/*.puml` artifacts, the best documentation the machines have.

**Cost** ~4k LOC hand-written (≈3.4k arms + wrappers), no build step, no non-upstream tooling. **Rejected:** (a) build-time Blood generator — no codegen facility, and the upstream submission would have to carry the tool; (b) fully generic table-driven FSM — loses the per-machine payload types carrying real data (event ids, timestamps, command attributes).

**Verdict: tractable, and cheaper than it looks** — but this is the one place where "faithful port" must mean *faithful behavior*, not faithful syntax. Log it in `docs/CLONE-MAP.md` with this date.

## 6. Open questions this pass did not settle

- Does Blood `grpc` support the `PollWorkflowTaskQueue` long-poll deadline (~60 s server-side) and the gRPC metadata/headers Temporal requires? **Verify before step 2.**
- `SlotMap` (generational arena) replacement: `std.Map` + free-list, or `Vec<Option<T>>`. Affects `workflow_machines.rs` throughout.
- Does `std.tasks` give a non-`Send` task (Rust's `LocalSet`)? If not, the run loop needs an explicit actor/channel design.
- Keep `crates/sdk` separate (recommended: **yes** — preserves their architecture and the `coresdk` boundary even without FFI).