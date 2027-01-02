# Nexus scope — what porting Nexus actually costs

**Status:** sizing report. Docs-only. No code landed.
**Date:** 2027-01-01
**Branch:** `feat/nexus-scope` (from `origin/main` @ `5e73adf`)
**Reference (READ-ONLY):** `~/Projects/sdk-rust` (temporalio/sdk-rust)

**The question this doc answers:** should we port Nexus now ("ship it") or defer it
("phase it")? The answer needs numbers, not vibes. Every claim below is cited to a
`file:line` in the reference repo or in this tree.

**Executive summary:** the *core* Nexus surface (**one** live machine, 11 RPCs, 2 activation
jobs, 2 commands) is roughly **3–4 bounded lanes / ~1,500–2,500 LOC** and is the
part that unblocks our deferred parity rows. The *typed SDK* surface (the
`nexus-rpc` proc-macro ecosystem, the workflow client, the standalone client, the
worker handler API) is roughly **8–10 more lanes / ~6,000–9,000 LOC** and is the part
upstream itself gates behind an `experimental` Cargo feature. Phasing the second
half while shipping the first is the cheap split.

> *(Re-verified 2027-01-01 at `bb24de2`.)* This summary used to say "**2 machines**".
> Upstream has **two** machine *files* but only **one** live machine:
> `// mod cancel_nexus_op_state_machine;` is **commented out** at
> `crates/sdk-core/src/worker/workflow/machines/mod.rs:7` ("This machine is kept
> commented out until cancelling externally started nexus operations is supported",
> `mod.rs:5-6`), and the file would not compile as-is — it implements
> `impl Cancellable for CancelNexusOpMachine` but **no `trait Cancellable` exists in
> `crates/sdk-core`**. The cancel path is folded into `NexusOperationMachine` instead.
> §1a, §"Budget one machine, not two" and the ledger row at the tail of this doc already
> said **one**; the headline was the odd one out. The Nexus **phasing decision** itself
> is recorded in [docs/CLONE-MAP.md](CLONE-MAP.md) ("Scope decision — Nexus is PHASED for
> the submission").

---

## 1. Their Nexus surface, complete

### 1a. The two state-machine files — ONE of them live

| machine | file | LOC | states | events | transitions | live? |
|---|---|---|---|---|---|---|
| `NexusOperationMachine` | `crates/sdk-core/src/worker/workflow/machines/nexus_operation_state_machine.rs` | 877 | 7 | 12 | 43 raw clauses → 39 merged arms | **yes** |
| `CancelNexusOpMachine` | `crates/sdk-core/src/worker/workflow/machines/cancel_nexus_op_state_machine.rs` | 119 | 2 | 2 | 2 | **NO — dead code** (`// mod cancel_nexus_op_state_machine;` at `machines/mod.rs:7`) |

**`NexusOperationMachine` (live).** The transition table is a declarative `fsm!`
proc-macro block, not hand-written `match` arms —
`nexus_operation_state_machine.rs:37-104` (the block), with the macro living in
`crates/macros/src/fsm_impl.rs` (524 LOC) and the `StateMachine` trait in
`crates/common/src/fsm_trait.rs` (181 LOC).

- States (7): `ScheduleCommandCreated`, `ScheduledEventRecorded`, `Started`,
  `Cancelled`, `Completed`, `Failed`, `TimedOut`
  (declared at `nexus_operation_state_machine.rs:190, 240, 338, 464, 455, 458, 461`).
  **No state is final** — every state has at least one outgoing transition.
- Events (12): `CommandScheduleNexusOperation` (`:43`),
  `NexusOperationScheduled` (`:45`), `Cancel` (`:46,48,49,63,64,83,95,96,97`),
  `CommandRequestCancelNexusOperation` (`:50,65,84`),
  `NexusOperationCancelRequested` (`:51,66,85`),
  `NexusOperationCompleted` (`:53,68,87`), `NexusOperationFailed` (`:55,70,88`),
  `NexusOperationCanceled` (`:57,72,92`), `NexusOperationTimedOut` (`:59,81,89`),
  `NexusOperationStarted` (`:61,86`),
  `NexusOperationCancelRequestCompleted` (`:75,76,90,98,99,100`),
  `NexusOperationCancelRequestFailed` (`:77,78,91,101,102,103`).
- Per-state transition counts (raw clauses → merged arms): `ScheduleCommandCreated`
  3→3, `ScheduledEventRecorded` 9→8, `Started` 12→9, `Cancelled` 10→10,
  `Completed` 3→3, `Failed` 3→3, `TimedOut` 3→3. **Total 43 raw → 39 arms**
  (the merge is `fsm_impl.rs:502-524`, `merge_transition_dests`).
- Initial state: `ScheduleCommandCreated` (`:148-149`, in `new_scheduled` at `:143-168`).
- Command enum has 8 variants (`:106-124`): `Start{operation_token}`, `StartSync`,
  `FailBeforeStart`, `Complete`, `Fail`, `Cancel`, `TimedOut`, `IssueCancel`.
- Shared state carries 11 fields (`:126-140`): `lang_seq_num`, `scheduled_event_id`,
  `endpoint`, `service`, `operation`, `internal_flags`, `cancelled_before_sent`,
  `cancel_sent`, `cancel_type`, `operation_token`, `annotations`.
- `adapt_response` maps all 8 commands onto the two activation jobs
  (`:633-733`): `StartSync` → `ResolveNexusOperationStart{StartedSync(true)}` (`:640-648`),
  `Start{token}` → `ResolveNexusOperationStart{OperationToken}` (`:649-659`),
  `FailBeforeStart` → `ResolveNexusOperationStart{Failed}` (`:660-670`),
  `Complete`/`Fail`/`Cancel`/`TimedOut` → `ResolveNexusOperation{Completed|Failed|Cancelled|TimedOut}`
  (`:671-716`), `IssueCancel` → a `RequestCancelNexusOperation` server command,
  **suppressed when `cancel_type == Abandon`** (`:717-730`).
- History-event → event mapping covers 9 `EventType`s (`:516-631`): `NexusOperationScheduled`
  (`:523`), `Started` (`:540`), `Completed` (`:551`), `Failed` (`:562`), `Canceled` (`:573`),
  `TimedOut` (`:584`), `CancelRequested` (`:595`), `CancelRequestCompleted` (`:596`),
  `CancelRequestFailed` (`:610`); everything else → `nondeterminism!` (`:624-628`).
- Determinism check on `service`/`operation` mismatch, gated on
  `CoreInternalFlags::NexusOperationDeterminismChecks` (`crates/sdk-core/src/internal_flags.rs:48-49`),
  implemented at `:201-227`.
- 4 in-file unit tests (`:784-876`): `matching_service_and_operation_are_deterministic`
  (`:845`), `service_mismatch_is_nondeterministic` (`:850`),
  `operation_mismatch_is_nondeterministic` (`:861`),
  `mismatch_is_allowed_before_determinism_flag_is_recorded` (`:873`).

**`CancelNexusOpMachine` (dead).** **This machine is not compiled.** The module
declaration is commented out at
`crates/sdk-core/src/worker/workflow/machines/mod.rs:5-7`:

```
5: // This machine is kept commented out until cancelling externally started nexus operations is
6: // supported
7: // mod cancel_nexus_op_state_machine;
```

It has no `Machines` enum variant (`mod.rs:68-85`), no coverage entry, and no
reference anywhere in the workspace. It would not compile as-is: it implements
`impl Cancellable for CancelNexusOpMachine` (`:119`) but **no `trait Cancellable`
exists anywhere in the workspace**. It carries 0 tests.

> **Sizing consequence:** the task brief named "two machines". Only **one** is live.
> The cancel path is folded *into* `NexusOperationMachine` (`Cancel` event at
> `:46,48,49,63,64,83,95,96,97`, plus `Started::on_issue_cancel` at `:342-367`).
> Budget one machine, not two. The 119-line dead file is reference reading, not a
> work package.

### 1b. Machine wiring

- Module registration: `machines/mod.rs:15` (`mod nexus_operation_state_machine;`),
  `:42` (use), `:84` (`Machines::NexusOperationMachine` variant),
  `:196` (`was_cancelled_before_sent_to_server` arm).
- Lang-command → machine creation:
  `crates/sdk-core/src/worker/workflow/machines/workflow_machines.rs:1782-1793`
  (`WFCommandVariant::ScheduleNexusOperation` → `NexusOperationMachine::new_scheduled`).
- Lang-command → cancel delegation: `workflow_machines.rs:1794-1802`
  (`RequestCancelNexusOperation` → `cancel_machine!` macro at `workflow_machines.rs:272-288`).
- Machine identity: `CommandID::NexusOperation(u32)` —
  `crates/sdk-core/src/worker/workflow/mod.rs:1820`.
- History-event → machine dispatch is **generic** (not nexus-specific):
  `workflow_machines.rs:1128-1138` (submachine lookup by `machines_by_event_id`,
  declared at `:171`), `workflow_machines.rs:1207-1214` (command events).

### 1c. Transition coverage

Their coverage is **runtime instrumentation, not a static table**
(`crates/sdk-core/src/worker/workflow/machines/transition_coverage.rs`):

- Global `HashMap<String, HashSet<CoveredTransition>>` (`:18-19`), fed by a
  `SyncSender` (`:20-21`) drained by a background thread that exits after 1s idle
  (`:45-62`).
- Injection point: `OnEventWrapper::on_event_mut` —
  `crates/sdk-core/src/worker/workflow/machines/mod.rs:263-283` (the `#[cfg(test)]`
  `add_coverage(...)` call at `:275-280`).
- The reporter is `#[ignore]`d (`transition_coverage.rs:90`) and writes
  `<machine>_Coverage.puml` into `crates/sdk-core/machine_coverage/`.
- **Nexus touch points are only 3 lines**: the import at `transition_coverage.rs:77`,
  the visualizer at `:119`, and the dispatch arm at `:146`.
- The checked-in `machine_coverage/` directory has 15 `.puml` files and
  **`NexusOperationMachine_Coverage.puml` is not among them** — the committed
  artifacts carry no nexus coverage data. The reporter would also `panic!` on
  `CancelNexusOpMachine` (`:147`, name not in the match list).

> **Sizing consequence:** we cannot port "their" nexus coverage number — it does
> not exist as a checked-in artifact. Our own static-table mechanism
> (`packages/core/machines.blood:541-560`, the `CoveredTransition` struct and the
> `WF_TASK_TRANSITIONS` style const tables) is the target shape, and the nexus
> coverage table is authored from scratch.

### 1d. The client RPCs

**11 `WorkflowService` RPCs** contain "Nexus" —
`crates/protos/protos/api_upstream/temporal/api/workflowservice/v1/service.proto`:

| RPC | line |
|---|---|
| `PollNexusTaskQueue` | 1338 |
| `RespondNexusTaskCompleted` | 1348 |
| `RespondNexusTaskFailed` | 1358 |
| `StartNexusOperationExecution` | 1768 |
| `DescribeNexusOperationExecution` | 1806 |
| `PollNexusOperationExecution` | 1836 |
| `ListNexusOperationExecutions` | 1860 |
| `CountNexusOperationExecutions` | 1880 |
| `RequestCancelNexusOperationExecution` | 1915 |
| `TerminateNexusOperationExecution` | 2102 |
| `DeleteNexusOperationExecution` | 2123 |

> **Correction to the brief:** `DispatchNexusTask` **does not exist** in this SDK.
> Nexus tasks are delivered by `PollNexusTaskQueue`.

**Endpoint registry RPCs live in two other services:**

- `OperatorService` — 5 RPCs,
  `crates/protos/protos/api_upstream/temporal/api/operatorservice/v1/service.proto`:
  `GetNexusEndpoint` (80), `CreateNexusEndpoint` (92), `UpdateNexusEndpoint` (108),
  `DeleteNexusEndpoint` (120), `ListNexusEndpoints` (133).
- `CloudService` — 6 RPCs,
  `crates/protos/protos/api_cloud_upstream/temporal/api/cloud/cloudservice/v1/service.proto`:
  `GetNexusEndpoints` (442), `GetNexusEndpoint` (458), `CreateNexusEndpoint` (474),
  `UpdateNexusEndpoint` (491), `DeleteNexusEndpoint` (508),
  `MoveNexusEndpointToProject` (524).

`crates/protos/protos/api_upstream/temporal/api/nexusservices/workerservice/v1/request_response.proto`
declares **0 RPCs** — only `ExecuteCommandsRequest` (19) and `ExecuteCommandsResponse` (25).

**Which our `packages/client` lacks:** all of them. Our `packages/client` has
no Nexus RPC wrapper at all — the only `nexus` hits are
`packages/client/worker_registry.blood:47` (`enable_nexus` flag),
`:158` (the "at least one capability" check), `packages/client/retry.blood:694,716`
(a retry-tag list mentioning `poll_nexus_task_queue`), and
`packages/client/options.blood:504` + `packages/client/signal_with_start.blood:91`
(the standing "nexus request-id claim is not ported" divergence note).
Our `packages/core/worker_client.blood:22` names the three missing RPCs:
`poll_nexus_task`, `complete_nexus_task`, `fail_nexus_task`.

### 1e. The endpoint registry / endpoint client API — **it does not exist**

There is **no** ergonomic Nexus endpoint registry API in `crates/client` or
`crates/sdk`. The only bindings are raw gRPC trait stubs on `OperatorService`
(`crates/client/src/grpc.rs:1939-1943`) and `CloudService` (`:1986-1990`, `:2039`),
reachable only via `Client::operator_service()` (`crates/client/src/lib.rs:667`)
and `Client::cloud_service()` (`:672`).

The high-level API takes the endpoint as a **plain string**:
`Client::nexus_client<S>(service, endpoint: impl Into<String>)` —
`crates/client/src/nexus.rs:274`; `NexusServiceClientOptions { endpoint: String }` —
`crates/workflow/src/nexus.rs:79-83`. The doc comment at `crates/client/src/nexus.rs:4`
says the APIs "require a server with standalone Nexus execution support and a
registered endpoint" — the registration is the operator's job.

> **Sizing consequence:** the endpoint registry is **not** a work package. It is
> 5–6 thin gRPC passthroughs on `OperatorService`/`CloudService` that our
> `proxier!` pattern already handles. Budget ~60 LOC, not a registry API.

### 1f. The activation JOB types and COMMAND types

**Jobs (2)** — `crates/protos/protos/local/temporal/sdk/core/workflow_activation/workflow_activation.proto`:
`ResolveNexusOperationStart resolve_nexus_operation_start = 15;` (147),
`ResolveNexusOperation resolve_nexus_operation = 16;` (149).
Message bodies at `:378` (`ResolveNexusOperationStart`) and `:396` (`ResolveNexusOperation`).

**Commands (2)** — `crates/protos/protos/local/temporal/sdk/core/workflow_commands/workflow_commands.proto`:
`ScheduleNexusOperation schedule_nexus_operation = 21;` (56),
`RequestCancelNexusOperation request_cancel_nexus_operation = 22;` (57).
Message bodies at `:379` and `:422`.

**History events (9)** — `temporal/api/enums/v1/event_type.proto`:
`NexusOperationScheduled`, `Started`, `Completed`, `Failed`, `Canceled`, `TimedOut`,
`CancelRequested`, `CancelRequestCompleted`, `CancelRequestFailed`.

**Server command types (2)** —
`temporal/api/command/v1/message.proto:329`
(`RequestCancelNexusOperationCommandAttributes`), plus the `ScheduleNexusOperation`
attributes in the same file.

**Our `apply_jobs` skip list.** Both nexus resolves are **silently skipped** —
`packages/sdk/workflows.blood:2984-2986`:

```
// Remaining skipped job kinds (their `ActivationJobContext` arms with no lang handler
// yet): the Nexus resolves arrive and are skipped — they land with the Nexus slice.
```

This matches the brief's Lane 8 stage 3 note. The job *types* are already generated
in our tree (see §3), so the dispatch work is arm-wiring, not codegen.

### 1g. The worker-command-polling machinery

`crates/sdk-core/src/worker/heartbeat.rs` (852 LOC) owns
`SharedNamespaceWorker` — "responsible for polling nexus-delivered worker commands
and sending worker heartbeats to the server" (`:42-44`).

- Capability detection: `worker_commands` from the namespace description caps
  (`:72`, `:87`).
- The poller spawn: `:147` (`handle_worker_command_task`), `:158`
  (`if worker_commands_supported`).
- `handle_worker_command_task` at `:272`.
- **Two command types** (`:310`, `:327`):
  - `CancelActivity` (`:310`) → looks up the activity cancel callback in the
    `callbacks_map` (`:313-322`) and answers
    `WorkerCommandResultType::CancelActivity` (`:322-326`).
  - `WorkflowHeartbeatNotification` (`:327`) → **explicitly ignored**:
    "Core does not advertise workflow heartbeat notification support on its polls" (`:326`).
- Result assembly: `:336`.

Our side: `packages/core/worker_heartbeat.blood:43-45` already ports
`worker_control_task_queue` (the queue name
`temporal-sys/worker-commands/{namespace}/{grouping_key}`), and
`packages/core/worker_heartbeat.blood:180-182` holds
`worker_control_task_queue_enabled` **permanently false**.
`packages/core/worker_heartbeat_tests.blood:276-277` asserts both facts.
The CLONE-MAP divergence entry is at `docs/CLONE-MAP.md:4765`.

### 1h. The worker-side Nexus manager

`crates/sdk-core/src/worker/nexus.rs` (759 LOC) — the `NexusManager` at `:60`,
the poll/respond loop, and the `NexusTaskCompletion` encoding
(`crates/sdk-core/src/worker/client.rs:320-323` trait fn `poll_nexus_task`,
RPC at `:625`).

---

## 2. Their test surface, verified

**54 `#[test]`-annotated functions with "nexus" in the name** across the workspace.
Verified by `rg --multiline '#\[(tokio::)?test[^\]]*\]\s*\n\s*(pub )?(async )?fn [a-z_]*nexus[a-z_]*\('`.

> **Correction to the brief:** the "17 harvest-named legs + 9 context legs" numbers
> do not verify. "Harvest" is *our* terminology for the deferred-ledger harvest
> (`docs/CLONE-MAP.md:4934`), not a nexus test file upstream. The context-side file
> `crates/workflow/src/nexus/tests.rs` has **9** `#[test]` functions, not 9+9.

### 2a. By file

| file | nexus-named tests |
|---|---|
| `crates/sdk-core/src/core_tests/workers.rs` | 13 |
| `crates/sdk-core/tests/integ_tests/workflow_tests/nexus.rs` | 7 |
| `crates/sdk/src/nexus.rs` | 4 |
| `crates/sdk-core/tests/integ_tests/external_storage_tests.rs` | 4 |
| `crates/sdk-core/src/worker/tuner.rs` | 4 |
| `crates/sdk-core/tests/integ_tests/workflow_tests/nexus_workers.rs` | 3 |
| `crates/common-wasm/src/data_converters/failure_converter.rs` | 3 |
| `crates/workflow/src/workflow_context.rs` | 2 |
| `crates/sdk-core/tests/integ_tests/workflow_tests/nexus_typed.rs` | 2 |
| `crates/sdk-core/tests/integ_tests/workflow_tests/nexus_standalone.rs` | 2 |
| `crates/protos/src/protos/mod.rs` | 2 |
| `crates/sdk-core/tests/integ_tests/workflow_tests/event_groups.rs` | 1 |
| `crates/sdk-core/tests/integ_tests/metrics_tests.rs` | 1 |
| `crates/sdk-core/src/worker/nexus.rs` | 1 |
| `crates/sdk-core/src/worker/client.rs` | 1 |
| `crates/sdk-core/src/core_tests/updates.rs` | 1 |
| `crates/sdk-core/src/core_tests/event_groups.rs` | 1 |
| `crates/client/src/lib.rs` | 1 |

### 2b. Full table — every nexus-named test, by name, with its subsystem

**Core machines (4)** — `crates/sdk-core/src/core_tests/nexus_operations.rs` (555 LOC):

| test | line | subsystem needed |
|---|---|---|
| `missing_start_failure_preserves_resolution_kind` | 186 | NexusOperationMachine — `FailBeforeStart` → `ResolveNexusOperationStart{Failed}` |
| `cancel_after_start_resolves_once` | 255 | NexusOperationMachine — cancel-after-start resolution |
| `failed_cancel_request_resolves_once` | 340 | NexusOperationMachine — `CancelRequestFailed` leg |
| `cancel_before_start_resolves_once` | 441 | NexusOperationMachine — cancel-before-start |

Plus the 4 in-file unit tests in
`crates/sdk-core/src/worker/workflow/machines/nexus_operation_state_machine.rs:845, 850, 861, 873`
(determinism checks).

**Core worker (13)** — `crates/sdk-core/src/core_tests/workers.rs`:

| test | line | subsystem needed |
|---|---|---|
| `nexus_request_deadline_missing_header` | 878 | Nexus worker — request deadline header |
| `nexus_request_deadline_valid_header` | 922 | Nexus worker — request deadline header |
| `nexus_request_deadline_invalid_header` | 982 | Nexus worker — request deadline header |
| `nexus_task_completion_with_failure_status` | 1028 | Nexus worker — `NexusTaskCompletion` failure |
| `nexus_task_completion_with_failure_converts_to_legacy_for_old_server` | 1089 | Nexus worker — legacy server compat |
| `nexus_task_completion_with_failure_status_missing_handler_info_fails` | 1154 | Nexus worker — failure conversion |
| `nexus_start_operation_failure_with_application_failure_info` | 1215 | Nexus worker — start failure |
| `nexus_start_operation_failure_with_canceled_failure_info` | 1281 | Nexus worker — start failure |
| `nexus_start_operation_failure_with_invalid_failure_info` | 1347 | Nexus worker — start failure |
| `nexus_start_operation_failure_converts_to_legacy_for_old_server` | 1409 | Nexus worker — legacy server compat |
| `nexus_shutdown_does_not_hang_when_pending_completion_is_cancelled` | 1640 | Nexus worker — shutdown |
| `nexus_shutdown_does_not_hang_when_completion_is_malformed` | 1744 | Nexus worker — shutdown |
| `shutdown_waits_for_nexus_slot_release` | 1812 | Nexus worker — tuner slot release |

Plus the **6 parametrized `test_task_type_combinations_unified` cases**
(`crates/sdk-core/src/core_tests/workers.rs:706-733`): `nexus-only`,
`workflow-nexus`, `activity-nexus`, `nexus-only-idle`, `workflow-nexus-idle`,
`activity-nexus-idle`.

**Integ — workflow caller (7)** — `crates/sdk-core/tests/integ_tests/workflow_tests/nexus.rs` (1533 LOC):

| test | line | subsystem needed |
|---|---|---|
| `nexus_basic` | 111 | workflow→nexus caller + handler |
| `nexus_async` | 323 | async handle + operation token |
| `nexus_cancel_before_start` | 590 | cancellation-before-start |
| `workflow_cancellation_propagates_to_started_nexus_operation` | 658 | cancel propagation |
| `nexus_must_complete_task_to_shutdown` | 797 | worker shutdown semantics |
| `nexus_cancellation_types` | 979 | the 4 `NexusOperationCancellationType` variants |
| `nexus_abandoned_operation_outcome_is_ignored` | 1364 | `Abandon` semantics |

**Integ — typed (2)** — `crates/sdk-core/tests/integ_tests/workflow_tests/nexus_typed.rs` (400 LOC):
`nexus_typed` (105), `nexus_typed_async` (265) — the `#[service]`/`#[operation]` typed path.

**Integ — standalone (2)** — `crates/sdk-core/tests/integ_tests/workflow_tests/nexus_standalone.rs` (256 LOC):
`nexus_standalone` (29), `nexus_standalone_management_and_visibility` (174) — the
standalone-execution RPCs (start/poll/describe/cancel/terminate/list/count).

**Integ — workers (3)** — `crates/sdk-core/tests/integ_tests/workflow_tests/nexus_workers.rs` (517 LOC):
`nexus_worker` (181), `nexus_worker_signal_links` (251),
`standalone_nexus_worker_workflow_links` (354) — the nexus worker + link plumbing.

**Lang — workflow context (9)** — `crates/workflow/src/nexus/tests.rs` (522 LOC):
`execute_uses_renamed_wire_names_and_converts_distinct_input_and_output_types` (159),
`asynchronous_handle_exposes_token_and_repeats_typed_result_without_rescheduling` (220),
`synchronous_handle_has_no_operation_token` (251),
`calls_schedule_eagerly_and_can_cancel_before_start_acknowledgment` (274),
`handle_cancellation_targets_its_schedule_and_is_idempotent` (304),
`workflow_cancellation_is_inherited_but_custom_token_is_independent` (335),
`start_and_result_failures_preserve_server_failure_details` (369),
`serialization_failure_does_not_schedule_or_consume_operation_sequence` (468),
`malformed_output_and_missing_status_return_serialization_errors` (500).

**Lang — SDK handler (4 nexus-named of 24 in-file)** — `crates/sdk/src/nexus.rs` (3096 LOC):
`macro_handlers_receive_intercepted_nexus_info` (1534),
`typed_payloads_apply_nexus_codec_once` (2093),
`nexus_error_causes_and_retry_overrides_survive_conversion` (2223),
`registry_rejects_duplicates_and_enables_only_nexus` (1788).
The file carries 24 `#[test]`/`#[tokio::test]` functions total — the non-nexus-named
ones (operation-token escaping, retry-policy mapping, payload-codec semantics) are
nexus work even though the name lacks the word.

**Client standalone (6)** — `crates/client/src/nexus/tests.rs` (563 LOC):
`request_codec_and_run_pinned_result` (112, rstest ×2),
`start_and_describe_apply_codec_to_json_ui_metadata` (233),
`cancellation_retains_failure_and_targets_exact_run` (335),
`failure_retains_handler_and_application_causes` (395),
`rejects_run_drift_and_missing_terminal_outcome` (451),
`visibility_lists_across_empty_pages_and_preserves_count_groups` (483).

**Other nexus-named (single) tests and their subsystems:**

| test | file:line | subsystem |
|---|---|---|
| `tuner_holder_options_nexus_fixed_size` | `crates/sdk-core/src/worker/tuner.rs` | tuner — **already matched** (`docs/CLONE-MAP.md:3385`) |
| `tuner_builder_with_nexus_slot_supplier` | `crates/sdk-core/src/worker/tuner.rs` | tuner — **already matched** (`docs/CLONE-MAP.md:3386`) |
| `update_activation_has_propagated_nexus_serialization_context` | `crates/sdk-core/src/core_tests/updates.rs` | **already matched** (`docs/CLONE-MAP.md:1201`) |
| `nexus_worker` | `crates/sdk-core/src/worker/nexus.rs` | NexusManager |
| `nexus_start_claims_the_request_id_for_starts_and_signals` | `crates/client/src/lib.rs` | request-id claim — **deferred** (`docs/CLONE-MAP.md:2833`) |
| `nexus_task_completion_*` (3) | `crates/common-wasm/src/data_converters/failure_converter.rs` | failure conversion |
| `nexus_operation_errors_preserve_wrapper_metadata_and_normalized_cause` | `crates/workflow/src/workflow_context.rs` | failure wrapper metadata |
| `event_groups_nexus_operation_cancel` | `crates/sdk-core/tests/integ_tests/workflow_tests/event_groups.rs` | event groups |
| `nexus_metrics` | `crates/sdk-core/tests/integ_tests/metrics_tests.rs` | metrics |
| `nexus_request_deadline_*` (3) | `crates/protos/src/protos/mod.rs` | deadline header helpers |

---

## 3. Our substrate check — what already exists

**Substantial substrate is already in-tree. This materially shrinks the estimate.**

### 3a. Already generated (protos) — **the big one**

| artifact | path | LOC |
|---|---|---|
| `coresdk.nexus` messages | `packages/protos/gen/temporal/sdk/core/nexus/nexus.pb.blood` | 629 |
| `temporal.api.nexus.v1` messages | `packages/protos/gen/temporal/api/nexus/v1/message.pb.blood` | 2878 |
| `temporal.api.nexusoperation.v1` | `packages/protos/gen/temporal/api/nexusoperation/v1/message.pb.blood` | 261 |
| `temporal.api.enums.v1.nexus` | `packages/protos/gen/temporal/api/enums/v1/nexus.pb.blood` | 168 |
| `nexusannotations.v1` | `packages/protos/gen/nexusannotations/v1/options.pb.blood` | 91 |

**4,027 LOC of generated Nexus protos already exist.** `coresdk.nexus` carries
`NexusOperationResult` (`:72`), `NexusOperationResult_Status` (`:65`),
`NexusTaskCompletion` (`:270`), `NexusTaskCompletion_Status` (`:263`),
`NexusTask` (`:447`), `NexusTask_Variant` (`:442`), `CancelNexusTask` (`:588`),
`NexusTaskCancelReason` (`:6`), `NexusOperationCancellationType` (`:33`).

**Our proto tree is the SAME upstream version as theirs** — both
`temporal/api/workflowservice/v1/service.proto` carry the 11 Nexus RPCs at the
identical line numbers (1338, 1348, 1358, 1768, 1806, 1836, 1860, 1880, 1915, 2102, 2123),
and both cloud service protos carry the 6 endpoint RPCs at the identical line numbers
(442, 458, 474, 491, 508, 524). **No proto re-vendoring is needed.**

### 3b. Already generated — activation jobs, commands, history events, RPC stubs

| artifact | path | evidence |
|---|---|---|
| `ResolveNexusOperationStart` job | `packages/protos/gen/temporal/sdk/core/workflow_activation/workflow_activation.pb.blood:209` | enum variant |
| `ResolveNexusOperation` job | same file `:210` | enum variant |
| `ScheduleNexusOperation` command | `packages/protos/gen/temporal/sdk/core/workflow_commands/workflow_commands.pb.blood:56` | enum variant |
| `RequestCancelNexusOperation` command | same file `:57` | enum variant |
| 9 Nexus history event types | `packages/protos/gen/temporal/api/enums/v1/event_type.pb.blood:55-64` | enum variants 48–57 |
| `NexusOperationStarted`/`Completed`/… attributes | `packages/protos/gen/temporal/api/history/v1/message.pb.blood:6478, 6530` | structs |
| `RequestCancelNexusOperationCommandAttributes` | `packages/protos/protos/api_upstream/temporal/api/command/v1/message.proto:329` | proto present |
| **11 typed gRPC client stubs** | `packages/protos/gen/temporal/api/workflowservice/v1/service.grpc.blood:3906+` | `WorkflowServiceClient.poll_nexus_task_queue` etc. |

**All 11 Nexus RPCs already have generated typed client stubs.** The `proxier!`
surface is a thin wrapper over them — no codegen work.

### 3c. Already present in our code

| item | path | state |
|---|---|---|
| `enable_nexus` task-type flag | `packages/client/worker_registry.blood:47`, `packages/core/worker.blood:48` | present (default `false`) |
| "at least one capability" check | `packages/client/worker_registry.blood:158` | present, includes nexus |
| `max_outstanding_nexus_tasks` | `packages/core/worker.blood:166` | present + `> 0` validation (`:244-245`) |
| tuner nexus slot options | `packages/core/tuner.blood:230`, `packages/core/tuner_tests.blood:70,144,152` | present; 2 of 4 tuner legs **matched** (`docs/CLONE-MAP.md:3385-3386`) |
| `worker_control_task_queue` name | `packages/core/worker_heartbeat.blood:43-45` | present |
| `worker_control_task_queue_enabled` | `packages/core/worker_heartbeat.blood:180-182` | present, pinned `false` |
| `PropagatedSerializationContext` (nexus) | `packages/protos/gen/temporal/api/nexus/v1/message.pb.blood` | generated; update leg **matched** (`docs/CLONE-MAP.md:1201`) |
| the two nexus job types | `packages/core/live_job_helpers.blood:62-63` | named in the job-kind table |

### 3d. **NOT** present — this is the gap

| missing | evidence |
|---|---|
| **`NexusOperationMachine`** | `packages/core/` has 19 `*machine*.blood` files; **none is a nexus machine** (`ls packages/core/ \| rg -i nexus` → empty) |
| **`Machines::NexusOperation` variant** | `packages/core/machines.blood:114` has `NexusOperation { seq: u32 }` only as a **command id**; there is no machine variant |
| nexus transition-coverage table | `packages/core/machines.blood` has const tables for **15** machines; none for nexus |
| any Nexus client RPC wrapper | `packages/client/` — no `poll_nexus_task_queue` / `start_nexus_operation_execution` wrapper |
| `poll_nexus_task` / `complete_nexus_task` / `fail_nexus_task` on `WorkerClient` | `packages/core/worker_client.blood:22` names them as deferred; the struct has 23 RPC methods, none of them these |
| lang nexus dispatch | `packages/sdk/workflows.blood:2984-2986` — the two resolves are silently skipped |
| `packages/workflow` nexus module | no `packages/workflow/nexus*.blood` |
| `packages/sdk` nexus handler API | no `packages/sdk/nexus.blood` |

> **Note on a stale CLONE-MAP claim — RESOLVED 2027-01-02 (audit #5).**
> `docs/CLONE-MAP.md:4334` said the core side
> is "LANDED: L0-j event groups, **the nexus machines**, Lane 6". That is **not
> true** — there is no nexus machine in `packages/core/`. The event-groups half is
> landed; the nexus-machine half is not. Line `docs/CLONE-MAP.md:3418` gets it
> right ("deferred (no Nexus machine; Lane 6 / L0-f)"). The two lines contradicted
> each other; §2a of this doc is the accurate one.
>
> **The CLONE-MAP side is now fixed too** — `:4334` reads "the CORE side: **L0-j
> event groups are LANDED**; **the nexus machines are NOT ported**". *(The line
> numbers `:4146` and `:3326` above were themselves stale; audit #5 re-pointed
> them.)*

---

## 4. Effort decomposition

**Calibration.** `ContinueAsNewWorkflowMachine` = 3 states / 3 events / 3 transitions
→ `packages/core/continue_as_new_machine.blood` = **270 LOC**, with
`packages/core/machines_tests.blood` coverage legs. The tuner lane
(`packages/core/tuner.blood` + `packages/core/tuner_tests.blood`) ≈ 230 + ~170 LOC.
`NexusOperationMachine` is **43 transitions / 7 states / 12 events** — ~14× the
ContinueAsNew transition count, and it carries 8 command variants, an 11-field
shared state, 9 history-event mappings, a determinism check, and 4 cancellation
semantics.

| # | work package | files touched | LOC est. | depends on |
|---|---|---|---|---|
| **W1** | **Protos / RPC plumbing** — 11 `WorkflowService` Nexus RPCs + 6 `CloudService` endpoint RPCs through our `proxier!` pattern | `packages/client/<new>.blood` (+ tests) | **250 – 400** (gen already done; wrappers are thin) | — (protos already generated) |
| **W2** | **`NexusOperationMachine`** — the FSM: 7 states, 12 events, 43 transitions, 8 commands, shared state, `TryFrom<HistEventData>`, `TryFrom<CommandType>`, `adapt_response` → the 2 activation jobs | `packages/core/nexus_operation_machine.blood` (new), `packages/core/machines.blood` (variant + coverage table), `packages/core/workflow_machines.blood` (dispatch), `packages/core/worker/workflow/mod.rs` equivalent (`packages/core/workflow_machines.blood`) | **900 – 1,400** production | W1 (for the `RequestCancelNexusOperation` server command) |
| **W3** | **Machine coverage legs** — the static coverage table + the transition-exercising tests (4 upstream core_tests + 4 in-file determinism legs + the 6 `test_task_type_combinations_unified` cases) | `packages/core/machines_tests.blood` (or a new `nexus_machine_tests.blood`) | **600 – 900** test | W2 |
| **W4** | **Lang dispatch** — the two `ResolveNexusOperation*` job arms in `apply_jobs`, the `ScheduleNexusOperation` / `RequestCancelNexusOperation` command emission, the `WorkflowRunState` nexus slots, `packages/workflow` nexus module (options + handle + interceptor seam) | `packages/sdk/workflows.blood`, `packages/workflow/nexus.blood` (new) + tests | **500 – 800** | W2 (the job/command shapes come from the machine) |
| **W5** | **Endpoint client** | — | **~60** (5–6 gRPC passthroughs; **no registry API to build**) | W1 |
| **W6** | **Worker-command polling** — the `SharedNamespaceWorker` nexus poller, the `ExecuteCommands` decode, the `CancelActivity` callback routing, `worker_control_task_queue_enabled` → true | `packages/core/worker_heartbeat.blood`, `packages/core/worker_client.blood` (+ 3 `WorkerClient` RPCs) | **400 – 700** | W1 (needs `PollNexusTaskQueue` + `RespondNexusTaskCompleted`) |
| **W7** | **Worker-side Nexus manager** — the `NexusManager` poll/respond loop, `NexusTaskCompletion` encoding, the `nexus` poller slot | `packages/core/worker/nexus.blood` (new), `packages/core/worker.blood` | **500 – 800** | W1, W2 |
| **W8** | **Typed SDK surface** — the `nexus-rpc` equivalent: a `#[service]` / `#[operation]` codegen pair, the workflow-side typed client, the standalone `NexusClient` (start/execute/poll/describe/cancel/terminate/list/count), the worker handler API, the interceptors | `packages/sdk/nexus.blood` (new), `packages/workflow/nexus.blood`, `packages/client/nexus.blood` (new), a new codegen package | **4,000 – 7,000** | W2, W4, W7; **blocked on a Blood-language proc-macro / codegen story that does not exist today** |

**Totals.**

| scope | LOC | bounded lanes | wall-time at observed velocity |
|---|---|---|---|
| **Core slice (W1 + W2 + W3 + W6)** | 2,150 – 3,400 | **4 lanes** | **4 – 6 h** |
| Core + lang (W1–W4, W6) | 2,650 – 4,200 | **5 lanes** | **5 – 8 h** |
| **Everything (W1–W8)** | 6,650 – 11,200 | **8 lanes** | **10 – 16 h** |

Velocity calibration: a machine + legs lane lands in ~1–2 h of wall time
(ContinueAsNew = 270 LOC machine + ~230 LOC test in one lane). W2+W3 is the
biggest single lane at ~1,400–2,300 LOC across 4 files.

**The 8-lane total is not a linear sum of effort — W8 is a different kind of work.**
It is a *language-codegen* problem (`nexus-rpc`'s `#[service]` / `#[operation]`
proc-macros have no Blood analogue), not a porting problem, and upstream gates it
behind `experimental`. Treat W8 as a separate, later project.

---

## 5. What stays blocked if we phase

### 5a. Deferred parity rows that name Nexus as their blocker

| row | where | blocker |
|---|---|---|
| `cancel_nexus_operation_command_is_annotated` | `docs/CLONE-MAP.md:3418` | "deferred (no Nexus machine; Lane 6 / L0-f)" |
| `worker_command_cancel_activity` | `docs/CLONE-MAP.md:5088` | "deferred (nexus command poller; `WorkerConfig.validate` still rejects `enable_nexus`)" |
| `nexus_start_claims_the_request_id_for_starts_and_signals` | `docs/CLONE-MAP.md:2921`, `:3047` | "the Nexus request-id machinery (`__internal::scope_nexus_links` / `claim_nexus_request_id`)" |
| `tuner_holder_options_nexus_resource_based` | `docs/CLONE-MAP.md:3532` | "deferred (resource-based supplier)" — **blocked by the tuner, not by Nexus** |
| `tuner_holder_options_nexus_custom` | `docs/CLONE-MAP.md:3533` | "deferred (no trait objects)" — **blocked by Blood's lack of trait objects, not by Nexus** |
| `core_tests/nexus_operations.rs` (4 legs) | `docs/CLONE-MAP.md:5434` | "the Nexus machinery (not ported)" |
| `core_tests/workers.rs`'s 13 Nexus legs | `docs/CLONE-MAP.md:5434` | the Nexus machinery |
| `core_tests/workers.rs::test_task_type_combinations_unified` | `docs/CLONE-MAP.md:5435` | "the four task types' combinations (Nexus + local activities)" |
| the `workflow_context.rs` nexus legs + `options/nexus.rs` | `docs/CLONE-MAP.md:4334` | stage 3 / stage 6 |
| `packages/core/worker.blood` `max_outstanding_nexus_tasks` validation | `docs/CLONE-MAP.md:3511` | ported-but-not-dealt (the field exists, the slots do not) |
| `packages/client/retry.blood` `poll_nexus_task_queue` retry tag | `packages/client/retry.blood:694,716` | the tag is listed; there is no RPC to tag |
| the two nexus resolve jobs in `apply_jobs` | `packages/sdk/workflows.blood:2984-2986` | silently skipped — the workflow can never observe a Nexus result |

> **The "where" column was re-pointed on 2027-01-02 (audit #5).** Every CLONE-MAP line
> number in it was stale — the CLONE-MAP has grown since this sizing report was written,
> so the pointers no longer named the rows they were written for (`docs/CLONE-MAP.md:3326`,
> `:4754`, `:2833`, `:2959`, `:3388`, `:3389`, `:4990`, `:4991`, `:4146` and `:3367` now
> hold unrelated content, and four of them are blank). The **blocker column does not
> move** — every row was re-checked at `13aecb6` and every blocker still holds; only the
> pointers are restated, each re-derived by searching the row's own name with `rg -n`.
> The rule is the one `docs/LEDGER-AUDIT.md` already teaches: **a `file:line` pointer
> is a snapshot of a moving file.**

**Also affected but NOT Nexus-named:** `docs/CLONE-MAP.md:2428` (the eight
Nexus legs of `core_tests/workers.rs` and `test_task_type_combinations_unified`),
`:1745` (`test_worker_cfg` does not enable Nexus, so the four-task-type
combination matrix stays at three), and `:4225` (the `apply_jobs`
classification ledger, which lists the nexus resolves among the skipped arms).

*(The line numbers `:2352-2353`, `:1162-1163`, `:4075` and `:4124` above were stale —
they now hold unrelated content. Re-pointed by audit #5 on 2027-01-02; the claims
themselves do not move.)*

### 5b. Non-nexus features that silently depend on Nexus machinery

**One, and it is real: the worker-command poller's `CancelActivity` command.**

`crates/sdk-core/src/worker/heartbeat.rs:310-326` routes the
`WorkerCommandType::CancelActivity` command — which **cancels a running activity** —
through the nexus task queue. The poller is a nexus-only worker
(`temporal-sys/worker-commands/{namespace}/{grouping_key}`). Our
`worker_control_task_queue_enabled` is pinned `false`
(`packages/core/worker_heartbeat.blood:180-182`), so:

> **A non-nexus feature — server-initiated activity cancellation — is unreachable
> in our tree, and the only reason is that the delivery channel is the Nexus
> task queue.** This is the strongest argument *for* shipping at least W1 + W6.

The second worker-command type, `WorkflowHeartbeatNotification`
(`heartbeat.rs:327`), is explicitly ignored upstream ("Core does not advertise
workflow heartbeat notification support on its polls", `:326`) — **no dependency
there.**

Nothing else gates on Nexus. The `max_outstanding_nexus_tasks` tuner slots
(`packages/core/tuner.blood:230`) are recorded but not dealt
(`docs/CLONE-MAP.md:3415-3416`); the resource-based and custom tuner suppliers are
blocked by Blood's lack of a sysinfo package and trait objects respectively
(`docs/CLONE-MAP.md:3397`), **not** by Nexus.

---

## 6. The experimental-status evidence (the argument for phasing)

**Upstream gates the entire typed Nexus SDK behind an `experimental` Cargo feature.**

| evidence | citation |
|---|---|
| The client crate's feature list | `crates/client/Cargo.toml:16` — `features = ["experimental"]` |
| The client's feature definition | `crates/client/Cargo.toml:22` — `experimental = ["dep:nexus-rpc", "temporalio-common/experimental"]` |
| The workflow crate's feature list | `crates/workflow/Cargo.toml:15` — `features = ["experimental"]` |
| The workflow crate's feature definition | `crates/workflow/Cargo.toml:18` — `experimental = ["dep:nexus-rpc", "temporalio-common-wasm/experimental"]` |
| The SDK crate's feature definition | `crates/sdk/Cargo.toml:85` — `experimental = ["temporalio-client/experimental", "temporalio-workflow/experimental", "dep:nexus-rpc", …]` |
| The client's nexus module doc | `crates/client/src/nexus.rs:1` — "Experimental, typed Temporal-managed Nexus executions outside workflows." |
| The SDK's nexus module doc | `crates/sdk/src/nexus.rs:1` — "Experimental Nexus operation handlers and workflow Nexus APIs." |
| The SDK's nexus module doc, second line | `crates/sdk/src/nexus.rs:3` — "This module is experimental and may change without notice." |
| The workflow crate's nexus module doc | `crates/workflow/src/nexus.rs:3` — "**Experimental:** Enable the `experimental` feature. This API and the Nexus SDK it depends on may change." |
| The SDK's registration doc | `crates/sdk/src/lib.rs:417` — "Register an experimental typed Nexus service handler." |
| The SDK's interceptor doc | `crates/sdk/src/lib.rs:427` — "Intercept experimental Nexus start and cancel requests." |
| The client's standalone-nexus doc | `crates/client/src/nexus.rs:3-5` — "These APIs call Temporal's standalone Nexus execution RPCs, not Nexus HTTP endpoints. They require a server with standalone Nexus execution support and a registered endpoint." |
| The workflow options doc | `crates/workflow/src/workflow_context/options/nexus.rs:107` — "**EXPERIMENTAL:** Event Groups is an experimental API and may change without notice." |

**Crucially, the *core* is NOT gated.** `crates/sdk-core/src/worker/nexus.rs` and
`crates/sdk-core/src/worker/workflow/machines/nexus_operation_state_machine.rs` contain
**zero** `cfg(feature = "experimental")` markers — the core always compiles the
Nexus machinery. `crates/sdk-core/Cargo.toml:162` lists `nexus-rpc` as an
*unconditional* dependency (not `optional = true`).

The CHANGELOG corroborates the churn:
`CHANGELOG.md:349-351` ("Nexus operation caller and workflow interceptor APIs …"),
`:524-525` ("`NexusOperationOptions` is now tagged with `#[non_exhaustive]`"),
`:620` ("versioning, and Nexus cancellation policy enums instead of generated
protobuf enums"), `:120-124` (three separate behavioural fixes to Nexus cancellation
semantics), `:198` (a shutdown-hang fix), `:158` (a new nondeterminism check).

> **The phasing argument, stated precisely:** the part upstream considers stable is
> the *core* — the machines, the activation jobs, the RPCs. The part upstream
> flags as unstable is the *typed SDK* — the `nexus-rpc` proc-macro ecosystem, the
> workflow client, the standalone client, the handler API. Ship the core slice
> (W1–W4, W6–W7); treat W8 as a research project with its own feature gate.

---

## 7. Recommendation

**Phase it — but not the way the brief's framing suggests.** The right split is
not "Nexus vs. no Nexus"; it is "core vs. typed SDK":

1. **Ship the core slice (4–5 lanes, ~2,650–4,200 LOC, 5–8 h).** W1 (RPCs),
   W2 (the machine), W3 (coverage legs), W4 (lang dispatch), W6 (worker-command
   polling). This clears `cancel_nexus_operation_command_is_annotated`,
   `worker_command_cancel_activity`, the 4 `core_tests/nexus_operations.rs` legs,
   and the `apply_jobs` skip list — and it is the part that upstream treats as
   stable.
2. **Defer W8 (typed SDK) behind an explicit `experimental` gate**, mirroring
   upstream. It is the expensive half (~4,000–7,000 LOC), it needs a Blood
   proc-macro story that does not exist, and upstream itself says it "may change
   without notice."
3. **Defer W7 (worker-side Nexus manager) with W8** — it exists only to *serve*
   Nexus tasks, which only the typed handler API calls.
4. **W5 is not a work package** — ~60 LOC of gRPC passthroughs, no registry API to
   build.

**The one thing to override in favour of shipping more:** `worker_command_cancel_activity`
blocks **server-initiated activity cancellation**, a non-nexus feature. That is why
W6 belongs in the core slice rather than the deferred half.

---

## 8. Corrections to the task brief

| brief said | actually | evidence |
|---|---|---|
| "the two machines" | **one** live machine; `cancel_nexus_op_state_machine.rs` is commented out at `machines/mod.rs:7` and would not compile (no `trait Cancellable` in the workspace) | `machines/mod.rs:5-7` |
| "`DispatchNexusTask`" | does not exist; Nexus tasks arrive via `PollNexusTaskQueue` | `service.proto:1338` |
| "the 17 harvest-named legs + 9 context legs" | "harvest" is our term for the deferred-ledger harvest, not an upstream nexus file. The context-side file has **9** tests. The workspace has **54** nexus-named test functions | `crates/workflow/src/nexus/tests.rs` (9); `docs/CLONE-MAP.md:4934` |
| "the endpoint registry / nexus endpoint client API surface" | **no such API exists** — the endpoint is a plain string; only raw `OperatorService`/`CloudService` gRPC stubs | `crates/client/src/nexus.rs:274`; `crates/client/src/grpc.rs:1939-1943, 1986-1990` |
| "the core side is LANDED … the nexus machines" (`docs/CLONE-MAP.md:4334`; was `:4146`) | **not landed** — no nexus machine exists in `packages/core/` | `ls packages/core/ \| rg -i nexus` → empty |

---

## 9. Provenance

- Reference: `~/Projects/sdk-rust` @ the checkout used for this report (read-only;
  never modified).
- This tree: `origin/main` @ `5e73adf`, branch `feat/nexus-scope`.
- Gate at authoring time: `blood check` → `ok: check`; `blood test` →
  `ok listed=0 picked=1016 executed=1016 passed=971 failed=0 skipped=45 refused=0`;
  `blood lint` → 3 findings (baseline).
- Docs-only change. No source file was modified.
