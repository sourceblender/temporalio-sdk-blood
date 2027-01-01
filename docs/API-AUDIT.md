# Public-API audit — `temporalio-sdk-blood` vs `temporalio/sdk-rust`

**Date:** 2026-12-31
**Ours:** `/Users/ericmey/Projects/temporalio-sdk-blood` @ `9c4db80` (main)
**Theirs:** `~/Projects/sdk-rust` @ `5aee6c9` (temporalio/sdk-rust 1.4.0) — READ-ONLY
**Question:** what will a Temporal reviewer see when they diff our public surface against
sdk-rust's, and where does that diff read as *sloppy* rather than *idiomatic translation*?

Read alongside [CLONE-MAP.md](CLONE-MAP.md) (the divergence log) — every "unlogged" verdict
below means "not in the CLONE-MAP divergence log as of `9c4db80`".

---

## 0. Method

* **Theirs:** `rg` over `crates/{client,common,common-wasm,sdk}/src/**/*.rs`, truncated at each
  file's first `#[cfg(test)]` module so test-only items are excluded. Counts are
  `pub struct|enum|trait|type|union`, `pub fn` (incl. `async`/`const`), `pub const|static`.
  The five gRPC service traits in `crates/client/src/grpc.rs` are macro-generated
  (`proxier!`) and are counted separately because their methods are the RPC surface.
* **Ours:** `blood map --docs temporalio.client` / `temporalio.common` / `temporalio.core`
  (blood 0.0.28), cross-checked with `rg` over `packages/*/**.blood` excluding `*_tests.blood`.
* **Status vocabulary:** `matched` (same name, same role, same shape) · `renamed` (same role,
  different spelling — reason given) · `subset` (ours exists but is missing named members) ·
  `absent` (no counterpart; phase given) · `added` (ours has no counterpart in sdk-rust).
* Doc-comment retention is judged against AGENTS.md's rule: *"keep their doc comments' Temporal
  concept explanations (with links to docs.temporal.io)"*.

### Headline counts

| | types | fns | consts | total |
|---|---:|---:|---:|---:|
| their `temporalio-client` | 179 (+5 macro service traits) | 232 (+241 RPC methods) | 4 | **415** (+246) |
| their `temporalio-common` | 89 | 85 | 10 | **184** |
| their `temporalio-common-wasm` | 99 | 211 | 8 | **318** |
| their `temporalio-sdk` | 85 | 134 | 2 | **221** |
| **their total** | **452** (+5) | **662** (+241) | **24** | **1138** (+246) |
| our `temporalio.client` | 37 | 139 | 15 | **216** (+2 services, +3 layers) |
| our `temporalio.common` | 14 | 58 | 11 | **85** |
| our `temporalio.core` (out of scope, for scale) | — | — | — | **200** |
| our `temporalio.protos` / `.workflow` / `.streams` | 0 | 1 each (`crate_name`) | 0 | **3** |
| our `temporalio.sdk` (lang slice, PR #15) | 23 | ~40 | 0 | **~63** — 4 matched / 16 subset / 3 renamed / 62 deferred |

`packages/sdk`, `packages/workflow`, `packages/streams` are **placeholder stubs** (15 LOC each,
one `crate_name()` fn). `packages/protos` hand-glue is one `crate_name()`; the 196,869 LOC under
`packages/protos/gen/` is `bproto` output.

---

## 1. Their public API — the surface a reviewer will diff

### 1.1 `temporalio-client` (26,561 LOC, 29 files)

Root re-exports (`crates/client/src/lib.rs`):

```
Connection · Client · NamespacedClient (trait) · Namespace (enum: Name | Id)
WorkflowExecution · ListWorkflowsStream · WorkflowExecutionCount · WorkflowCountAggregationGroup
WorkflowHandle<CT,W> · UntypedWorkflowHandle<CT> · UntypedSignal · UntypedQuery · UntypedUpdate
WorkflowExecutionInfo · WorkflowExecutionResult<T> · WorkflowExecutionDescription
WorkflowHistory · WorkflowHistoryError · WorkflowResultDetails · WorkflowUpdateHandle
WorkflowExecutionStatus · RetryOptions · RpcOptions · RpcMetadata · RpcMetadataError
HttpConnectProxyOptions · PayloadErrorLimits · SharedReplaceableClient
Memo · RetryPolicy · VersioningOverride (re-exported from temporalio-common) · Url · tonic
danger::ServerCertVerifier
metrics::{LONG_REQUEST_LATENCY_HISTOGRAM_NAME, REQUEST_LATENCY_HISTOGRAM_NAME}
pub mod: callback_based · errors · grpc · interceptors · request_extensions · schedules · worker
```

Feature-gated:

| gate | default? | items |
|---|---|---|
| `experimental` | no | `pub mod nexus` (10 types), `pub mod plugins` (6 types), `NexusRequestIdAlreadyUsed`, `NexusOperationStartOptions` / `NexusOperationListOptions` / `NexusOperationCountOptions`, `PayloadLimitsOptions`, `ClientConnectError::Plugin`, `WorkflowStartError::NexusRequestIdAlreadyUsed`, `WorkflowInteractionError::NexusRequestIdAlreadyUsed`, `ClientNewError::Plugin`, `pub mod __internal` (doc-hidden) |
| `envconfig` | **yes** | `pub mod envconfig` — `ClientConfigEnv`, `ClientConfigExtension`, `ClientConfigExtensionRequest`, `ClientConfigExtensionError` |
| `dynamic-tls` | no | `SignatureScheme`, `ResolvesClientCert`, `CertifiedKey` re-exports |
| `core-based-sdk` | no | `ConnectionOptions::{set_skip_get_system_info, get_skip_get_system_info, get_client_name, get_client_version}` |
| `telemetry` | no | `opentelemetry` metrics meter on `ConnectionOptions` |

**RPC surface** (`crates/client/src/grpc.rs`, `proxier!` macro-generated traits):

| trait | RPCs |
|---|---:|
| `WorkflowService` | **123** |
| `OperatorService` | 15 |
| `CloudService` | 95 |
| `TestService` | 6 |
| `HealthService` | 2 |
| **total** | **241** |

**Options structs** (`options_structs.rs`, 35 types): `ConnectionOptions` (20 fields),
`ClientOptions` (namespace + `data_converter` + `client_interceptors`), `GrpcCompression`,
`TlsOptions`, `ClientTlsOptions`, `ClientKeepAliveOptions`, `DnsLoadBalancingOptions`,
`PayloadLimitsOptions`¹, `WorkflowIdReusePolicy`, `WorkflowIdConflictPolicy`,
`WorkflowStartOptions` (20 fields), `WorkflowUpdateWithStartOptions`, `WorkflowGetResultOptions`,
`WorkflowExecuteUpdateOptions`, `WorkflowSignalOptions`, `QueryRejectCondition`,
`WorkflowQueryOptions`, `WorkflowCancelOptions`, `WorkflowTerminateOptions`,
`WorkflowDescribeOptions`, `ArchivalState`, `RegisterNamespaceOptions`, `HistoryEventFilterType`,
`WorkflowFetchHistoryOptions`, `WorkflowStartUpdateOptions`, `WorkflowListOptions`,
`WorkflowCountOptions`, `ActivityStartOptions`, `ActivityIdReusePolicy`,
`ActivityIdConflictPolicy`, `ActivityListOptions`, `ActivityCountOptions`,
`ActivityDescribeOptions`, `ActivityCancelOptions`, `ActivityTerminateOptions`.
(¹ = `experimental`.)

**Errors** (`errors.rs`, 15 types): `ClientConnectError` (7 variants), `InvalidHeaderError` (3),
`NexusRequestIdAlreadyUsed`¹, `WorkflowStartError` (4), `WorkflowQueryError` (5),
`WorkflowUpdateError` (5), `WorkflowUpdateWithStartError` (5), `WorkflowGetResultError` (9),
`ClientError` (2), `WorkflowInteractionError` (5), `AsyncActivityError` (3), `ClientNewError` (1),
`ActivityInteractionError` (5), `StartActivityError` (4), `ActivityResultError` (8).

**`WorkflowHandle<CT,W>` public methods (15):** `new`, `info`, `client`, `run_id`, `get_result`,
`signal`, `query`, `start_update`, `execute_update`, `get_update_handle`, `cancel`, `terminate`,
`describe`, `fetch_history` (+ private `fetch_history_for_run`, `get_result_raw`).

**`WorkflowExecutionDescription` public accessors (17):** `id`, `run_id`, `workflow_type`,
`status`, `start_time`, `execution_time`, `close_time`, `task_queue`, `history_length`, `memo`,
`parent_id`, `parent_run_id`, `search_attributes`, `static_summary`, `static_details`, `raw`,
`into_raw`.

**`Connection` public methods (15):** `connect`, `set_api_key`, `set_headers`,
`set_binary_headers`, `client_name`, `client_version`, `capabilities`, `retry_options_mut`,
`identity`, `identity_mut`, `workers`, `worker_grouping_key`, `workflow_service`,
`operator_service`, `cloud_service`, `test_service`, `health_service`.

**`Client` public methods (17):** `from_services`, `workflow_service`, `operator_service`,
`cloud_service`, `test_service`, `health_service`, `connect`, `new`, `options`, `options_mut`,
`connection`, `connection_mut`, `start_workflow`, `signal_with_start_workflow`,
`start_update_with_start_workflow`, `execute_update_with_start_workflow`, `get_workflow_handle`,
`list_workflows`, `count_workflows`, `get_async_activity_handle`, `start_activity`,
`get_activity_handle`, `get_untyped_activity_handle`, `list_activities`, `count_activities`.

**Other modules:** `interceptors` (53 public items — `ClientInterceptor` with ~40 hooks,
`Next`, `HasArgs`, `TemporalClientValue`, 49 `*Input`/`*Output` structs), `schedules` (24 types),
`worker` (9), `activity` + `activity/*` (9), `async_activity_handle` (3), `nexus`¹ (10),
`plugins`¹ (6), `callback_based` (3), `request_extensions` (5), `proxy` (1), `replaceable` (1),
`rpc_options` (3), `retry` (1 + doc-hidden `jittered`), `workflow_status` (1).

### 1.2 `temporalio-common` (10,975 LOC) + `temporalio-common-wasm` (9,006 LOC)

`common/src/lib.rs` re-exports 19 items from `common-wasm`:
`ActivityCloseTimeouts · ActivityDefinition · ActivityError · HasWorkflowDefinition · Memo ·
MemoValue · MemoValues · Priority · QueryDefinition · RetryPolicy · SignalDefinition ·
UntypedActivity · UntypedWorkflow · UpdateDefinition · VersioningOverride ·
WorkerDeploymentVersion · WorkflowDefinition · WorkflowExecution · data_converters · error ·
search_attributes`.

`common` modules: `envconfig` (feature), `external_storage` (doc-hidden, experimental),
`fsm_trait` (doc-hidden), `payload_limits` (doc-hidden), `payload_visitor`, `protos`, `telemetry`,
`worker`.

`common-wasm` public types (99): `data_converters` (17 — `DataConverter`, `PayloadConverter`,
`CompositePayloadConverter`, `DefaultPayloadCodec`, `PayloadCodec`, `GenericPayloadConverter`,
`ErasedSerdePayloadConverter`, `SerializationContext`, `SerializationContextData`,
`WorkflowSerializationContext`, `ActivitySerializationContext`, `NexusSerializationContext`,
`DecodablePayloads`, `ProstSerializable`, `RawValue`, `PayloadConversionError`,
`ExternalStorageError`); `data_converters/failure_converter` (13 — `FailureConverter`,
`FailureDecodeHint`, `DefaultFailureConverter`, `CommonAttributes`, 8 `*DecodeHint`,
`NexusOperationDecodeHint`); `data_converters/transfer_types` (3); `error` (25);
`external_storage` (16); `memo` (3); `priority` (1); `retry_policy` (1);
`search_attributes` (7); `versioning_override` (1); `worker` (1);
`workflow_definition` (5); `workflow_execution` (1); `activity_definition` (3);
`lib` (`ActivityCloseTimeouts`).

`common` own public types (89): `telemetry` (16), `payload_visitor` (8), `payload_limits` (4),
`worker` (3), plus `envconfig`/`external_storage`/`fsm_trait`.

### 1.3 `temporalio-sdk` (16.5k LOC)

85 public types, 134 public fns. Root re-exports: `Runtime`, `Worker`, `WorkerOptions`,
`WorkflowDefinitions`, `Namespace` (from client), and 18 error types
(`ActivityExecutionError`, `ApplicationFailure`, `CancelExternalWorkflowError`,
`ChildWorkflowExecutionError`, `ChildWorkflowStartError`, `OutgoingActivityError`, `OutgoingError`,
`OutgoingWorkflowError`, `RetryState`, `RuntimeError`, `TimeoutType`, `WorkerCreateError`,
`WorkerRunError`, `WorkerValidationError`, `WorkflowRegistrationError`, `WorkflowSignalError`)
plus ~45 re-exports from `temporalio-workflow` (contexts, options, cancellation tokens,
`WorkflowResult`, …). Modules: `activities`, `error`, `interceptors`, `runtime`,
`workflow_interceptors`, `workflow_replayer`, `workflows`, plus feature-gated `nexus`¹,
`plugins`¹, `opentelemetry`¹, `testing`, `workflow_wasm`.

---

## 2. Our public surface

### 2.1 `temporalio.client` — 216 items

| file | public items |
|---|---|
| `connection.blood` | `Connection` (+`connect`, `from_options`, `set_api_key`, `set_headers`, `set_binary_headers`, `set_retry_options`, `call_metadata`, `channel_config`), `ConnectionOptions` (+`new`, 10 setters, `validate_headers`, `with_compression`), `GrpcCompression` (+`to_grpc`), `HeaderPair`, `BinaryHeaderPair`, `AttemptOutcome`, `ChannelPool` (shareable service) + `ChannelPool.Live` (layer), `GrpcCaller.Network` (layer), 9 consts (`CLIENT_NAME_HEADER_KEY`, `CLIENT_VERSION_HEADER_KEY`, `TEMPORAL_NAMESPACE_HEADER_KEY`, `AUTHORIZATION_HEADER_KEY`, `LONG_POLL_TIMEOUT_MS`, `OTHER_CALL_TIMEOUT_MS`, `VERSION`, `DEFAULT_MAX_INCOMING_GRPC_BYTES`, `MAX_INCOMING_GRPC_BYTES_ENV`), `get_decode_max_size`, `is_missing_method` |
| `client.blood` | `Client` (+`new`, `connect`, `options`, `connection`, `namespace`, `identity`, 6 typed RPC wrappers; 8 as of 2027-01-01 — + `update_workflow_execution` (M4), + `poll_workflow_execution_update` (Follow-up #1)), `build_start_workflow_request`, `encode_memo`, `encode_user_metadata`, `response_decode_options`, `new_uuid_v4` |
| `options.blood` | `ClientOptions` (+`new`), `RpcOptions` (+`default`), `RpcMetadata` (+8 methods), `RpcMetadataError`, `MetadataEntry`, `BinaryMetadataEntry`, `MemoField`, `WorkflowStartOptions` (+`new`, 13 `with_*`), `WorkflowGetResultOptions`, `WorkflowSignalOptions`, `WorkflowQueryOptions`, `WorkflowDescribeOptions`, `WorkflowFetchHistoryOptions`, `WorkflowIdReusePolicy`, `WorkflowIdConflictPolicy`, `QueryRejectCondition`, `HistoryEventFilterType` (+3 `to_proto`), `is_valid_ascii_metadata_key`, `is_valid_ascii_metadata_value`, `is_valid_binary_metadata_key`. 2027-01-01 (Follow-up #1): + `WorkflowStartUpdateOptions` / `WorkflowExecuteUpdateOptions` (+`default`, 3 `with_*` each) + `WorkflowExecuteUpdateOptions.into_start_update` (their `From`) |
| `errors.blood` | `ClientConnectError` (5), `InvalidHeaderError` (3), `WorkflowStartError` (3), `WorkflowQueryError` (5), `WorkflowInteractionError` (4), `WorkflowGetResultError` (9), `ClientError` (2), + `from_status` ×3, `from_interaction`, `is_workflow_outcome`. 2027-01-01 (Follow-up #1): + `WorkflowUpdateError` (5) + its `from_status` + `Show` |
| `workflow_handle.blood` | `WorkflowHandle` (+10 methods; 17 as of 2027-01-01 — + `start_update` / `execute_update` / `get_update_handle`, Follow-up #1; `cancel` / `terminate` / `describe` were already present), `WorkflowExecutionInfo` (+`new`), `WorkflowExecutionResult` (6), `WorkflowResultDetails` (+4), `WorkflowExecutionDescription` (+4), `WorkflowHistory` (+2), `UntypedWorkflow`, `UntypedSignal`, `UntypedQuery`, `UntypedUpdate` (2027-01-01, Follow-up #1), `history_workflow_id` |
| `update_handle.blood` (2027-01-01, Follow-up #1) | `WorkflowUpdateHandle` (+`new`, `id`, `workflow_id`, `workflow_run_id`, `get_result`), `WorkflowHandle.start_update` / `.execute_update` / `.get_update_handle` (priv: `start_update_at_stage`, `build_update_workflow_request`) |
| `workflow_status.blood` | `WorkflowExecutionStatus` (11 variants) + `from_raw`, `from_proto` |
| `retry.blood` | `RetryOptions` (+`default`, `no_retries`, `task_poll_retry_policy`, `throttle_retry_policy`, `get_call_info`, `jittered_backoff`), `RetryHandler` (+4), `CallInfo`, `CallType` (+`is_long`), `RetryDecision`, `JitteredBackoff` (+`next_backoff`), `NoRetryOnMatching`, 5 consts, `jittered`, `is_retryable_code`, `is_message_too_large` |
| `call.blood` | `CallControls` (+4), `RpcTarget`, `WORKFLOW_SERVICE`, `call_bytes`, `call_timeout_ms` |
| `callback_based.blood` | `GrpcRequest`, `GrpcSuccessResponse`, `GrpcCaller` (shareable service), `CallFailure` (+3), `CallFailureKind`, `Script`, `ScriptEntry`, `ScriptStep`, `GrpcCaller.Scripted` (layer) |

**Doc-comment coverage: 100%.** Every `pub` item in `packages/client` and `packages/common`
carries a `///` doc comment (the 24 apparent gaps from a naive "previous line" scan all have a
`@derive(...)` attribute between the doc comment and the item). The single
`docs.temporal.io` link in their client crate
(`WorkflowStartOptions::execution_timeout`) is preserved verbatim in
`packages/client/options.blood:299`. `RetryPolicy`'s "Durations longer than 10,000 years are
clamped…" and "Zero means unlimited attempts" sentences are preserved.

### 2.2 `temporalio.common` — 85 items

`RetryPolicy` (+13 methods, `@derive(std.Eq, std.Show)`) · `RawValue` (+7) ·
`PayloadConversionError` (2 variants) · 8 payload helpers · 6 payload-key consts ·
`TaskToken` (+6, `@derive(std.Eq, std.Hash)`) · `format_task_token` · `scheduled_event_id` ·
`IncomingError` (10 variants, +10 accessors) · `FailureDetail` · 10 per-kind failure structs ·
`to_incoming_error` · 9 WKT bridges + 3 consts · `crate_name`.

---

## 3. Mapping table

### 3.1 `temporalio-client` — connection / client / handles (the Phase-1 core)

| theirs | ours | status |
|---|---|---|
| `Connection` (Arc-cloneable, 15 methods) | `temporalio.client.Connection` (config-only value, 8 methods) | **subset** — logged (CLONE-MAP 162-165). Missing: `identity`, `identity_mut`, `client_name()`, `client_version()`, `capabilities()`, `retry_options_mut()`, `workers()`, `worker_grouping_key()`, `workflow_service()`, `operator_service()`, `cloud_service()`, `test_service()`, `health_service()`. `client_name`/`client_version`/`capabilities`/`identity`/`retry_options` exist as **public fields**, not accessors. |
| `Connection::connect` | `Connection.connect` | **matched** (incl. the gzip→`Unimplemented` fallback and the `get_system_info` "missing method" tolerance) |
| `Connection::set_api_key` / `set_headers` / `set_binary_headers` (`&mut self`) | `Connection.set_api_key` / `.set_headers` / `.set_binary_headers` (return a new `Connection`) | **renamed** — value semantics; logged (CLONE-MAP 162-165) |
| `Connection::retry_options_mut` | `Connection.set_retry_options` | **renamed** — Blood has no `&mut` out-param return; **unlogged** as a rename |
| `ConnectionOptions` (20 fields) | `ConnectionOptions` (16 fields) | **subset + added** — missing `metrics_meter`, `tls_options`, `override_origin`, `keep_alive`, `http_connect_proxy`, `dns_load_balancing`, `disable_error_code_metric_tags`, `service_override`, `payload_limits`¹. **Added (no counterpart):** `max_incoming_grpc_bytes`, `max_outgoing_grpc_bytes`, `queue_max_messages`, `queue_max_bytes`, `allow_private_ips`. Deferred-with-reason in `options.blood` header; the *additions* are **unlogged**. |
| `ClientOptions` (namespace + `data_converter` + `client_interceptors`) | `ClientOptions` (`r#namespace` + `data_converter`) | **subset** — 2 of 3 fields. `data_converter` added 2027-01-01 as `std.Option<DataConverter> = .None` (upstream's plain `DataConverter` with `#[builder(default)]`; the Option shape keeps every existing constructor compiling). `client_interceptors` deferred (logged). |
| `Client` (Arc-cloneable, 25 methods) | `Client` (plain value, 12 methods) | **subset** — logged. Missing: `from_services`, `options_mut`, `connection_mut`, `signal_with_start_workflow`, `start_update_with_start_workflow`, `execute_update_with_start_workflow`, `get_workflow_handle`, `list_workflows`, `count_workflows`, `get_async_activity_handle`, `start_activity`, `get_activity_handle`, `get_untyped_activity_handle`, `list_activities`, `count_activities`, and the 5 service accessors. |
| `NamespacedClient` (trait: `namespace`, `identity`, `data_converter`, `client_interceptors`) | `Client.namespace` / `Client.identity` / `Client.data_converter` (free fns) | **renamed** — trait → free functions; `client_interceptors()` absent. `data_converter()` added 2027-01-01 (resolves the client's own converter → the connection's → `DataConverter.default()`). **Unlogged** as a shape change. |
| `Namespace` (enum `Name`/`Id`) | — | **absent** — deferred, phase unstated. **Unlogged.** |
| `WorkflowHandle<CT,W>` (generic, 15 methods) | `WorkflowHandle` (untyped, 17 methods) | **all 15 of their methods present** (2027-01-01: `start_update` / `execute_update` / `get_update_handle` landed — M5b-2b Follow-up #1, untyped per the Phase-1 divergence; `start_update`/`execute_update` take an `UntypedUpdate` + `RawValue`). Present extra: `get_result_json`; `fetch_history_for_run` + `get_result_raw` public here (theirs are private). |
| `WorkflowExecutionInfo` (4 fields) | `WorkflowExecutionInfo` (4 fields) | **matched** — `namespace` → `r#namespace` (logged, CLONE-MAP 121-122). Doc comment on `first_execution_run_id` **truncated**: theirs has a 3-line explanation ("Run ID used for cancellation and termination to ensure they happen on a workflow starting with this run ID. This can be set when getting a workflow handle. When starting a workflow, this is set as the resulting run ID if no start signal was provided."); ours keeps 1 line. |
| `WorkflowExecutionResult<T>` | `WorkflowExecutionResult` (non-generic, `RawValue`) | **renamed** — `T` → `RawValue`; logged (CLONE-MAP 154-155). All 6 variants matched. |
| `WorkflowResultDetails` (4 methods) | `WorkflowResultDetails` (4 methods) | **subset** — `into_raw` returns `Vec<Payload>` where theirs returns `RawValue`; `deserialize<T>` reads `payloads[0]` only (theirs goes through `DecodablePayloads`). **Unlogged.** |
| `WorkflowExecutionDescription` (17 accessors) | `WorkflowExecutionDescription` (4: `new`, `history_length`, `raw`, `into_raw`) | **subset — 13 of 17 accessors missing, UNLOGGED.** Missing: `id`, `run_id`, `workflow_type`, `status`, `start_time`, `execution_time`, `close_time`, `task_queue`, `memo`, `parent_id`, `parent_run_id`, `search_attributes`, `static_summary`, `static_details`. Also: ours **validates** `history_length >= 0` and fails with `PayloadConversionError.EncodingError`; theirs does not. `docs/client-evaluation.md:29` still lists `describe` as deferred, so the eval doc and the code disagree. *(The 13 accessors were restored in the surface-hardening pass — see §"Surface hardening landed"; `memo()` still returns the raw proto and `memo_view()` was added 2027-01-01 for their `Memo` shape.)* |
| `WorkflowHistory` (lazy `Stream`, 4 methods) | `WorkflowHistory` (eager `Vec`, 2 methods) | **subset** — lazy→eager logged (CLONE-MAP 153-154). Missing: `from_json`, `to_json`, and `WorkflowHistoryError`. **Unlogged** as a gap. |
| `WorkflowHistoryError` (2 variants) | — | **absent** — unlogged |
| `UntypedSignal<W>` / `UntypedQuery<W>` | `UntypedSignal` / `UntypedQuery` | **matched** (non-generic; `PhantomData<W>` dropped) |
| `UntypedWorkflow` — **in `temporalio-common`** | `UntypedWorkflow` — in **`temporalio.client`** | **renamed (namespace placement), UNLOGGED.** A reviewer diffing `temporalio_common::UntypedWorkflow` will not find it. |
| `UntypedUpdate`, `WorkflowUpdateHandle` | `UntypedUpdate` + `WorkflowUpdateHandle` (non-generic) | **matched** (2027-01-01 — M5b-2b Follow-up #1): generics dropped per the untyped-handle divergence — the handle carries the client by value, results are `RawValue`; their `get_update_handle(update, id)` drops the update-definition param (their body is `let _ = update;`); their `pub(crate) new` is `pub` here (Blood's package boundary is the crate boundary). |
| `WorkflowExecutionStatus` (11 variants) | `WorkflowExecutionStatus` (11 variants) | **matched** — all 11 variants + `from_raw` + `from_proto` |
| `WorkflowExecution` (list-workflows, 13 accessors), `ListWorkflowsStream`, `WorkflowExecutionCount`, `WorkflowCountAggregationGroup` | — | **absent** — deferred with list/count (logged at crate level) |
| `WorkflowService` (123 RPCs) / `OperatorService` (15) / `CloudService` (95) / `TestService` (6) / `HealthService` (2) | 12 hand-written `Client.*` wrappers (2027-01-01: + `UpdateWorkflowExecution` / `PollWorkflowExecutionUpdate` / cancel / terminate / list / count since the 6-wrapper snapshot) | **subset — 12 / 241 RPCs (5.0%); 12 / 123 WorkflowService (9.8%).** Deferred (logged, `call.blood` header + `client-evaluation.md` §4). |
| `ServiceCallInterceptor`, `TemporalServiceClient`, `PayloadLimitsClient` | `Connection.call_metadata`, `call_bytes`, `ChannelPool` | **renamed** — internal in theirs (`ServiceCallInterceptor` is `pub` but not re-exported); logged for the interceptor part. |
| `CallbackBasedGrpcService` + `service_override` | `GrpcCaller` service + `GrpcCaller.Scripted` layer | **renamed** — logged (CLONE-MAP 65-66) |
| `GrpcRequest`, `GrpcSuccessResponse` (in `pub mod callback_based`) | `GrpcRequest`, `GrpcSuccessResponse` (in `temporalio.client` root) | **matched name, module flattened — UNLOGGED** |
| `IsWorkerTaskLongPoll`, `RetryConfigForCall`, `NoRetryOnMatching`, `PayloadErrorLimits`, `RequestExt` (trait) | `CallType.TaskLongPoll`, `RpcOptions.retry_options`, `NoRetryOnMatching`, —, — | **renamed / absent** — the extension→struct move is logged (CLONE-MAP 64). `PayloadErrorLimits` + `RequestExt` absent, unlogged. |

### 3.2 `temporalio-client` — options / retry / rpc / errors

| theirs | ours | status |
|---|---|---|
| `GrpcCompression` (`None`, `Gzip`) | `GrpcCompression` | **matched** |
| `WorkflowIdReusePolicy` (4) | `WorkflowIdReusePolicy` (4) | **matched** |
| `WorkflowIdConflictPolicy` (4) | `WorkflowIdConflictPolicy` (4) | **matched** |
| `QueryRejectCondition` (4) | `QueryRejectCondition` (4) | **matched** |
| `HistoryEventFilterType` | `HistoryEventFilterType` | **matched** |
| `WorkflowStartOptions` (20 fields) | `WorkflowStartOptions` (14 fields) | **subset** — missing `search_attributes`, `links`, `completion_callbacks`, `priority`, `versioning_override`¹, and `memo` is **retyped**: theirs `Option<MemoValues>` (converted by `DataConverter`), ours `Option<Vec<MemoField>>` (already-encoded). Deferred-with-reason in `options.blood` header; the `MemoField` **addition** is unlogged. *(The converter seam landed 2027-01-01, so the memo *read* side is ported (`Memo`, `memo_view()`); `MemoValues` — the memo *write* side — remains deferred with the typed-value wrappers.)* |
| `WorkflowGetResultOptions` (2) | `WorkflowGetResultOptions` (2) | **matched** |
| `WorkflowSignalOptions` (3) | `WorkflowSignalOptions` (3) | **matched** — doc comment on `request_id` **truncated**: theirs adds "A Nexus handler's Temporal client uses the Nexus request ID by default if no earlier call has used it. Set a distinct ID to send a signal after the implicit ID has been used."; ours drops it (Nexus is deferred, so the omission is defensible but should be marked). |
| `WorkflowQueryOptions` (3) | `WorkflowQueryOptions` (3) | **matched** |
| `WorkflowDescribeOptions` (1) | `WorkflowDescribeOptions` (1) | **matched** |
| `WorkflowFetchHistoryOptions` (4) | `WorkflowFetchHistoryOptions` (4) | **matched** |
| `WorkflowCancelOptions`, `WorkflowTerminateOptions`, `WorkflowListOptions`, `WorkflowCountOptions`, `WorkflowStartUpdateOptions`, `WorkflowExecuteUpdateOptions`, `WorkflowUpdateWithStartOptions`¹, `ArchivalState`, `RegisterNamespaceOptions` | — | **absent** — deferred with cancel/terminate/update/list/count (logged at crate level) |
| `TlsOptions`, `ClientTlsOptions`, `ClientKeepAliveOptions`, `DnsLoadBalancingOptions`, `PayloadLimitsOptions`¹, `HttpConnectProxyOptions` | — | **absent** — logged (`options.blood` header) |
| `RetryOptions` (6 fields) + `default` / `no_retries` / `task_poll_retry_policy` / `throttle_retry_policy` / `get_call_info` / `jittered_backoff` | `RetryOptions` (6 fields) + all 6 | **matched**, with one **widening**: theirs `task_poll_retry_policy` / `throttle_retry_policy` / `get_call_info` are `pub(crate)`; ours are `pub`. **Unlogged.** |
| `retry::CallInfo`, `CallType`, `JitteredBackoff`, `TonicErrorHandler`, `futures_retry::RetryPolicy` (all in a **private** `mod retry`) | `CallInfo`, `CallType`, `JitteredBackoff`, `RetryHandler`, `RetryDecision` — all **`pub`** | **added to the public surface, UNLOGGED.** Theirs exposes only `RetryOptions` + `#[doc(hidden)] jittered`. |
| `MESSAGE_TOO_LARGE_KEY`, `ERROR_RETURNED_DUE_TO_SHORT_CIRCUIT` (`#[doc(hidden)] pub static`) | same names, `pub const` | **matched** — but ours are *documented* rather than doc-hidden. |
| `RpcOptions` (3 fields) | `RpcOptions` (3 fields) | **matched** |
| `RpcMetadata` (private `inner: MetadataMap`, 8 methods) | `RpcMetadata` (public `ascii`/`binary` `Vec`s, 8 methods) | **subset/renamed** — methods matched 8/8; the private field became two public fields plus two **added** public types `MetadataEntry`, `BinaryMetadataEntry`. **Unlogged.** |
| `RpcMetadataError` (3) | `RpcMetadataError` (3) | **matched** |
| `ClientConnectError` (7 variants) | `ClientConnectError` (5) | **subset** — missing `Plugin`¹, `DnsResolutionError`. Logged at crate level. |
| `InvalidHeaderError` (3) | `InvalidHeaderError` (3) | **matched** |
| `WorkflowStartError` (4) | `WorkflowStartError` (3) | **subset** — missing `NexusRequestIdAlreadyUsed`¹. `AlreadyStarted.run_id` is always `.None` (logged, CLONE-MAP 150-152). |
| `WorkflowQueryError` (5) | `WorkflowQueryError` (5) | **matched** |
| `WorkflowGetResultError` (9) | `WorkflowGetResultError` (9) | **matched** — incl. `is_workflow_outcome` |
| `ClientError` (2) | `ClientError` (2) | **matched** |
| `WorkflowInteractionError` (5) | `WorkflowInteractionError` (4) | **subset** — missing `NexusRequestIdAlreadyUsed`¹ |
| `WorkflowUpdateError` (5) | `WorkflowUpdateError` (5) | **matched** (2027-01-01 — Follow-up #1); the `Failed` variant's `Show` uses `temporalio.common.failure_to_str` (logged) |
| `WorkflowUpdateWithStartError`, `AsyncActivityError`, `ClientNewError`, `ActivityInteractionError`, `StartActivityError`, `ActivityResultError`, `NexusRequestIdAlreadyUsed`¹ | — | **absent** — logged (`errors.blood` header) |
| `interceptors` (53 items) | — | **absent** — logged (CLONE-MAP 67-68) |
| `schedules` (24 types) | — | **absent** — deferred Phase 4 (logged) |
| `worker` (9), `activity*` (9), `async_activity_handle` (3) | — | **absent** — deferred (logged) |
| `nexus`¹ (10), `plugins`¹ (6) | — | **absent** — experimental, deferred (logged) |
| `envconfig` (4, **default feature**) | — | **absent** — logged (CLONE-MAP 69-70). Note: theirs ships this **on by default**; a reviewer may treat it as baseline, not experimental. |
| `proxy::HttpConnectProxyOptions`, `replaceable::SharedReplaceableClient` | — | **absent** — deferred (logged) |
| `metrics::{REQUEST_LATENCY_HISTOGRAM_NAME, LONG_REQUEST_LATENCY_HISTOGRAM_NAME}`, `ConnectionOptions.metrics_meter`, `disable_error_code_metric_tags` | — | **absent** — deferred to `std.Log`/`metrics` (logged) |

### 3.3 `temporalio-common` / `temporalio-common-wasm`

| theirs | ours | status |
|---|---|---|
| `RetryPolicy` (wire type, 13 methods) | `temporalio.common.RetryPolicy` (13 methods) | **matched** — all fields, all accessors/setters, `raw`/`into_raw`/`from_raw`, the 10,000-year clamp, `Zero means unlimited attempts`. Best-matched item in the port. |
| `data_converters::RawValue` (6 methods) | `RawValue` (7 methods) | **subset + renamed** — `from_value` → `from_json`, `to_value` → `to_json`; `to_payload`/`to_payloads` **consume** instead of `&self` (logged, CLONE-MAP 160-161). No `TemporalSerializable`/`TemporalDeserializable` trait impls. |
| `data_converters::PayloadConversionError` (3 variants) | `PayloadConversionError` (2) | **subset** — missing `ExternalStorage` (logged with external_storage deferral). `EncodingError(Box<dyn Error>)` → `EncodingError { message: str }`. |
| `error::IncomingError` (10 variants, 6 accessors) | `IncomingError` (10 variants, 10 accessors) | **matched variants**; accessors are a *different set*: ours adds `detail`, `message`, `stack_trace`, `source`, `is_non_retryable`, `application_details`, `application_type_name`, `cancelled_details`; **missing `cause()` and `into_failure()`** (reachable only via the public `FailureDetail.cause` field). **Unlogged.** |
| `ApplicationFailure`, `TimeoutError`, `CancelledError`, `TerminatedError`, `ServerError`, `ResetWorkflowError`, `ActivityFailureError`, `ChildWorkflowFailureError`, `NexusOperationFailureError`, `IncomingNexusHandlerError` (private fields + ~50 accessors) | same 10 structs, **all fields public, zero accessors** | **renamed shape — UNLOGGED.** Specific losses: `ChildWorkflowFailureError.workflow_execution() -> Option<&WorkflowExecution>` flattened to `workflow_id`/`run_id` strings; `NexusOperationFailureError.operation_token()` → our field is named **`operation_id`** (theirs has no `operation_id`); `scheduled_event_id() -> Option<i64>` → our non-optional `i64`; `ApplicationFailure::{new, non_retryable, source_error, category, details<T>, raw_details, failure, into_failure, cause, as_timeout, as_cancelled}` all absent; every wrapper's `as_timeout()` / `as_cancelled()` / `into_failure()` / `into_parts()` absent. |
| `protos::TaskToken` (in `temporalio-protos`) | `temporalio.common.TaskToken` | **renamed (package placement)** — logged (CLONE-MAP 105-108) |
| `protos::{proto_ts_to_system_time, duration_to_proto}` | `temporalio.common.{proto_ts_to_system_time, duration_to_proto_duration, …}` | **renamed** — `duration_to_proto` → `duration_to_proto_duration`; logged (CLONE-MAP 123-126) |
| `DataConverter`, `PayloadConverter`, `CompositePayloadConverter`, `DefaultPayloadCodec`, `PayloadCodec`, `GenericPayloadConverter`, `ErasedSerdePayloadConverter`, `SerializationContext`, `SerializationContextData`, `WorkflowSerializationContext`, `ActivitySerializationContext`, `NexusSerializationContext`, `DecodablePayloads`, `ProstSerializable` | `DataConverter`, `PayloadConverter`, `PayloadCodec`, `FailureConverter`, `SerializationContextData`, `DecodablePayloads` (2027-01-01) | **reduced (was: absent — the single largest architectural gap).** The seam landed as **value types**: blood has no trait objects, so `GenericPayloadConverter` / `PayloadCodec` / `FailureConverter` / `TemporalSerializable` reduce to by-value components; `CompositePayloadConverter` and the `UseWrappers` variant reduce to the single JSON converter; `ErasedSerdePayloadConverter` and `ProstSerializable` are absent (no trait objects / no prost wrapper); `SerializationContext` is absent (its `converter` field is the converter itself); `Workflow/Activity/NexusSerializationContext` reduce to the `SerializationContextData` variants (upstream's are empty structs). `ClientOptions.data_converter` (defaulted), `Client.data_converter()`, `WorkflowExecutionDescription.memo_view()` and `WorkflowResultDetails::deserialize` through the converter are now reachable. Still unreachable: a *pluggable* codec, `WorkflowStartOptions.memo: MemoValues`, `SearchAttributes`, `WorkflowHistory` codec decoding. |
| `failure_converter` (13: `FailureConverter`, `FailureDecodeHint`, `DefaultFailureConverter`, `CommonAttributes`, 8 `*DecodeHint`, `NexusOperationDecodeHint`) | — | **absent** — logged (CLONE-MAP 157-159) |
| `error` outgoing types (`ActivityExecutionError`, `ApplicationErrorCategory`, `OutgoingError`, `OutgoingActivityError`, `OutgoingWorkflowError`, `OutgoingNexusError`, `RetryState`, `TimeoutType`, `WorkflowSignalError`, `CancelExternalWorkflowError`, `ChildWorkflowExecutionError`, `ChildWorkflowStartError`, `NexusOperationError`, `StartChildWorkflowExecutionFailedCause`, `FailurePayloads`, `WorkflowCancelFailureError`, `WorkflowSignalFailureError`, `ActivityFailureError` ctors) | — | **absent** — deferred to Phase 3+ (worker side). Not individually logged. |
| `Memo`, `MemoValue`, `MemoValues` | — | **absent** — deferred (`options.blood` header) |
| `Priority`, `VersioningOverride`, `WorkerDeploymentVersion`, `WorkflowExecution`, `ActivityCloseTimeouts` | — | **absent** — deferred. `VersioningOverride` is re-exported at the **client crate root** in theirs, so it is a Phase-1-visible gap. |
| `search_attributes` (7: `SearchAttributes`, `SearchAttributeKey`, `SearchAttributeUpdate`, `SearchAttributeValue`, `SearchAttributeError`, `Timestamp`, `Sealed`) | — | **absent** — deferred (`options.blood` header). Blocks `WorkflowStartOptions.search_attributes` and `WorkflowExecutionDescription.search_attributes()`. |
| `workflow_definition` (`WorkflowDefinition`, `HasWorkflowDefinition`, `SignalDefinition`, `QueryDefinition`, `UpdateDefinition`, `UntypedWorkflow`, `UntypedActivity`) | `UntypedWorkflow` only, and in the wrong package | **subset + misplaced** — see §3.1. The 5 traits are absent (typed handles deferred, logged). |
| `activity_definition` (`ActivityDefinition`, `ActivityError`, `UntypedActivity`) | — | **absent** — deferred |
| `telemetry` (16), `payload_visitor` (8), `payload_limits` (4), `external_storage` (16, doc-hidden+experimental), `envconfig`, `fsm_trait` (doc-hidden), `worker` (`VersioningBehavior`, `WorkerTaskTypes`, `WorkerDeploymentOptions`) | — | **absent** — logged at crate level (CLONE-MAP 10-11) |
| `transfer_types` (`TransferDecoder`, `TransferValue`, `HasTransferType`) | — | **absent** — unlogged |

### 3.4 `temporalio-sdk`

| theirs | ours | status |
|---|---|---|
| 85 public types, 134 public fns (`Runtime`, `Worker`, `WorkerOptions`, `WorkflowDefinitions`, 18 error types, ~45 `temporalio-workflow` re-exports, `activities`, `error`, `interceptors`, `runtime`, `workflow_interceptors`, `workflow_replayer`, `workflows`, + gated `nexus`¹ / `plugins`¹ / `opentelemetry`¹ / `testing` / `workflow_wasm`) | `packages/sdk/` lang slice (PR #15, 1,904 LOC): `workflows.blood`/`worker.blood`/`activities.blood`/`error.blood`/`runtime.blood` | **23 of 85 types (4 matched / 16 subset / 3 renamed), 62 deferred** — deferred = the 11 outgoing error re-exports, ~45 `temporalio-workflow` re-exports (until `packages/workflow` lands), interceptors, replayer, tuner, testing, WASM. Renamed: `PollerBehavior`→`temporalio.core`, `CoreWorker`/`WorkerConfig`→`temporalio.core.Worker`, `WorkflowResult<T>`→`Result<T, WorkflowYield>`. No proc macros → registration data + `json_*_call` adapters; polls sequential (measured: racing poll drops the loser's `Channel.recv`). Attribution header present (added PR #7). Full table: CLONE-MAP §"Lang". |

---

## 4. Submission risks

### R1 — Module layout is flattened; sdk-rust's `pub mod` tree is gone (UNLOGGED)

Theirs exposes `temporalio_client::{errors, grpc, interceptors, request_extensions, schedules,
worker, callback_based, nexus, plugins, envconfig}` as **public modules**. Ours is a single flat
`temporalio.client` namespace: `temporalio.client.ClientError` where theirs is
`temporalio_client::errors::ClientError`. **Blood demonstrably supports nested namespaces** —
`packages/protos/gen/` uses `temporal.api.workflowservice.v1`, `coresdk.child_workflow`,
`grpc_health.v1`. So this is a choice, not a language limit, and there is **no divergence-log
entry** for it. A reviewer diffing module paths will read it as "they didn't bother", and it is
also the change that makes the whole diff harder to review. Same for
`temporalio_common::{data_converters, error, search_attributes, telemetry, worker,
payload_visitor, payload_limits}` → flat `temporalio.common`.

### R2 — `WorkflowExecutionDescription` is 4/17 of theirs, with no log entry (UNLOGGED)

`describe` is the one "read path" a starter uses, and 13 accessors (`id`, `run_id`,
`workflow_type`, `status`, `start_time`, `execution_time`, `close_time`, `task_queue`, `memo`,
`parent_id`, `parent_run_id`, `search_attributes`, `static_summary`, `static_details`) are
missing. Worse, `docs/client-evaluation.md:29` still says "`describe` deferred", so the code, the
eval doc, and the divergence log all disagree. Cheap to fix (pure proto reads + `std.time`
bridges, no new wire behavior) and high reviewer value.

### R3 — Internal plumbing and a test double are in the shipping public API (UNLOGGED)

Their `mod retry` is **private**; `pub use retry::RetryOptions` is the only export (plus
`#[doc(hidden)] jittered`). Ours makes `CallInfo`, `CallType`, `JitteredBackoff`, `RetryHandler`,
`RetryDecision`, `is_retryable_code`, `is_message_too_large`, `RETRYABLE_ERROR_CODES`,
`LONG_POLL_FATAL_GRACE_NS`, `MAX_UNSENT_REQUEST_RETRIES` all `pub`. On top of that,
`Script` / `ScriptEntry` / `ScriptStep` / `GrpcCaller.Scripted` — a **canned-reply test double** —
ship in a non-test file (`packages/client/callback_based.blood`). Their equivalent test seam is
`CallbackBasedGrpcService` (a real, documented extension point); their canned-reply machinery
lives in `#[cfg(test)] mod test_helpers`. This is the item most likely to read as sloppy.

### R4 — The `DataConverter` seam is gone, not deferred (UNLOGGED) — **RESOLVED 2027-01-01**

Their payload pipeline is `DataConverter { payload_converter, failure_converter, codec,
external_storage }` behind four traits. Ours is 8 free functions hardwired to `std.json`. This is
not just a missing feature: it makes `ClientOptions.data_converter`, `MemoValues`,
`WorkflowExecutionDescription.memo()`, `WorkflowResultDetails::deserialize`-through-a-codec, and
codec decode of history all structurally unreachable, and it is the reason `WorkflowStartOptions.memo`
had to be retyped to `Option<Vec<MemoField>>` (a type that does not exist upstream). The
CLONE-MAP has **no entry** saying "the pluggable converter seam is replaced by free functions".

**Resolved 2027-01-01** by the converter-seam slice: `temporalio.common.DataConverter` now exists
as a value type (`packages/common/data_converter.blood`), with `PayloadConverter` /
`PayloadCodec` / `FailureConverter` as its by-value components, `ClientOptions.data_converter`
(defaulted), `Client.data_converter()` (their `NamespacedClient::data_converter`), and
`WorkflowExecutionDescription.memo_view()` (their `Memo`-shaped read accessor). The free functions
remain and the converter composes them, so the wire bytes are unchanged. **Still deferred:**
upstream's trait objects (so `Composite` / `UseWrappers` payload-converter variants and
user-supplied codecs), `MemoValues` (the memo *write* side), `SearchAttributes`, and the
external-storage leg. See docs/CLONE-MAP.md §"DataConverter seam".

### R5 — Error coverage gaps beyond the logged Nexus/activity deferrals

Logged: update / update-with-start / activity / async-activity error enums, `decode_status_detail`
(so `WorkflowStartError.AlreadyStarted.run_id` is always `.None`).
**Unlogged:** `ClientConnectError::DnsResolutionError` and `::Plugin`; `IncomingError::cause()` and
`::into_failure()`; every per-variant `as_timeout()` / `as_cancelled()` / `into_failure()` /
`into_parts()` on the 10 failure wrappers; `WorkflowHistoryError`; the ~50 accessor methods
replaced by public fields on the failure structs; `ApplicationFailure`'s constructors
(`new`, `non_retryable`) and `source_error()` / `category()` / `details<T>()` / `raw_details()`.
Note also that error *variants* carry no `Display`/`Show` strings — theirs has a `#[error("…")]`
message per variant (e.g. `"Workflow already started with run ID: {run_id:?}"`,
`"Invalid client configuration: {0}"`); ours has doc comments only. A reviewer checking
"does the error tell the user what happened" will find nothing.

### R6 — Naming that reads as sloppy rather than idiomatic

| ours | theirs | verdict |
|---|---|---|
| `NexusOperationFailureError.operation_id` | `operation_token()` | **wrong name** — upstream has no `operation_id`; this will look like a port bug, not a translation. |
| `WorkflowStartOptions.memo: Option<Vec<MemoField>>` + `MemoField` | `memo: Option<MemoValues>` | new type with no upstream counterpart; pushes encoding onto the caller. |
| `RpcMetadata.ascii` / `.binary` public `Vec<MetadataEntry>` / `Vec<BinaryMetadataEntry>` | private `inner: MetadataMap` | leaks the representation; two new public types. |
| `ConnectionOptions.allow_private_ips: bool = true` | — | **security-relevant default with no upstream counterpart.** Needed for the h2c dev server, but defaulting it to `true` in a submitted SDK will be questioned. |
| `Connection.set_retry_options` | `Connection::retry_options_mut` | defensible (no `&mut` out-param), but unlogged. |
| `encode_memo` / `encode_user_metadata` / `build_start_workflow_request` as **free functions** | `WorkflowStartOptions::encoded_memo` / `::encoded_user_metadata` (pub(crate)) / `build_start_workflow_request` | free-function spelling is fine; the two `encoded_*` were `pub(crate)` upstream and are now `pub`. |
| `VERSION: str = "0.1.0"` + `client_name = "temporal-blood"` | `env!("CARGO_PKG_VERSION")` + `"temporal-rust"` | hardcoded duplicate of `package.blood`'s `version: "0.1.0"`; will drift. `client-name` is a **server-observable** header — worth an explicit note. |
| `duration_to_proto_duration` | `duration_to_proto` | verbose but clear; logged. |
| `r#namespace` / `r#service` / `r#type` | `namespace` / `service` / `type` | **correct and logged** (CLONE-MAP 76-78, 121-122). This is the good kind of divergence. |
| `temporalio.client.UntypedWorkflow` | `temporalio_common::UntypedWorkflow` | misplaced package; unlogged. |

### R7 — Doc-comment fidelity is high but three explanations were dropped

Coverage is 100% and the `docs.temporal.io` link is preserved, which is the good news. Three
upstream explanations were silently shortened:
`WorkflowExecutionInfo.first_execution_run_id` (3 lines → 1), `WorkflowSignalOptions.request_id`
(the Nexus-request-ID paragraph), and `WorkflowHistory`'s "Events and their containing pages are
fetched lazily as this stream is polled" (replaced by our eager-fetch divergence note — correct,
but the original sentence is gone). `RetryPolicy` and `WorkflowStartOptions` are faithful.

### R8 — `packages/{sdk,workflow,streams}/package.blood` lack the attribution header

AGENTS.md: *"credit to temporalio in README and in each ported file's doc header."* The three
stub `.blood` files have it; their `package.blood` manifests do not. `packages/{client,common,
core,protos}/package.blood` do. Trivial, but it is exactly the kind of thing a license check
flags.

### R9 — `envconfig` is a **default** feature upstream, not experimental

Theirs: `default = ["envconfig"]`. Ours defers it (logged). A reviewer reading "deferred" next to
`envconfig` may consider it baseline surface, so the deferral should be re-stated as
"default-feature gap" rather than "experimental gap".

### R10 — `docs/client-evaluation.md` is stale relative to the code

Line 29 lists `describe` as deferred; `describe` is implemented (partially). Line 68 says Phase 1
needs `WorkflowExecution` and `UntypedWorkflow/Signal/Query`; `WorkflowExecution` was not ported
and `UntypedWorkflow` landed in the wrong package. The eval doc is cited from `package.blood`
doc headers, so a reviewer will read it.

---

## 5. Coverage

Denominator = their public items in `crates/{client,common,common-wasm,sdk}/src`, test modules
excluded. "Ported" = a Blood item with the same role exists (matched / renamed / subset), even if
some members are missing. "Deferred" = absent.

### 5.1 By crate

| crate | their public types | ported | deferred | coverage |
|---|---:|---:|---:|---:|
| `temporalio-client` | 184 (179 + 5 service traits) | 42 | 142 | **22.8 %** |
| `temporalio-common` + `-wasm` | 188 | 22 | 166 | **11.7 %** |
| `temporalio-sdk` | 85 | 23 | 62 | **27.1 %** (lang slice, PR #15: 4 matched / 16 subset / 3 renamed) |
| **total** | **457** | **87** | **370** | **19.0 %** |

(The converter seam added 2027-01-01: 7 `temporalio-common` types — `DataConverter`,
`PayloadConverter`, `PayloadCodec`, `FailureConverter`, `SerializationContextData`,
`DecodablePayloads`, `Memo` — and 1 `temporalio-client` item — `Client.data_converter`.)

### 5.2 By item kind (client, the Phase-1 crate)

| kind | theirs | ours | note |
|---|---:|---:|---|
| public types | 184 | 41 mapped | 37 `pub struct` + 20 `pub enum` in our client, of which ~19 are additions |
| public methods | 473 (232 + 241 RPC) | ~55 mapped | our 139 client `pub fn` include ~84 additions (call layer, pool, script, validators) |
| gRPC RPCs | 241 | **6** | **2.5 %** overall; **4.9 %** of `WorkflowService` (6/123) |
| error types | 15 | 7 | 2 fully matched, 5 subset |
| error variants | 68 | 36 | `WorkflowGetResultError` 9/9, `WorkflowQueryError` 5/5, `ClientError` 2/2, `InvalidHeaderError` 3/3 |
| options structs | 35 | 12 | 7 fully matched, 5 subset |

### 5.3 Phase-1-relevant vs experimental

Splitting their surface by whether a Phase-1 starter/worker user touches it:

| slice | their types | ported | coverage |
|---|---:|---:|---:|
| **Phase-1-relevant baseline** (connect / start / signal / query / describe / get_result / history / retry / rpc options / errors / `RetryPolicy` / `RawValue` / failure decode) | ~62 | 41 | **66 %** |
| **Baseline but deferred** (`DataConverter` + codec + failure-converter traits, `Memo`/`MemoValues`, `SearchAttributes`, `Priority`, `VersioningOverride`, `WorkflowExecution`, the 5 `*Definition` traits, `Namespace`, `envconfig` (default feature), TLS/keep-alive/DNS/proxy/payload-limit options, `interceptors` (53), list/count, cancel/terminate, updates, `payload_visitor`, `payload_limits`, `telemetry`) | ~245 | 8 | **~3 %** (the converter seam: `DataConverter` / `PayloadConverter` / `PayloadCodec` / `FailureConverter` / `SerializationContextData` / `DecodablePayloads` / `Memo` — value types, so the *pluggable* codec and `MemoValues` still wait) |
| **Experimental / feature-gated** (`nexus` 10, `plugins` 6, `NexusRequestIdAlreadyUsed`, `PayloadLimitsOptions`, `external_storage` 16, `sdk::nexus` / `sdk::plugins` / `sdk::opentelemetry`, `workflow` experimental re-exports ~15, `dynamic-tls`, `wasm-workflows`, `testing`, `otel`/`prometheus`) | ~70 | 0 | **0 %** |
| **Worker-side baseline** (`temporalio-sdk` 85 types + `temporalio-workflow` re-exports, `common::worker`, `activity_definition`, outgoing `error` types) | ~120 | 23 | **~19 %** (lang slice PR #15; the ~45 `temporalio-workflow` re-exports ride with `packages/workflow`) |
| **Schedules / standalone activities / async activities** (`schedules` 24, `activity*` 9, `async_activity_handle` 3) | 36 | 0 | **0 %** |

**Headline:** **19.0 %** of their total public type surface; **22.8 %** of `temporalio-client`;
**66 %** of the narrow Phase-1 starter slice; **2.5 %** of their RPC surface; **27.1 %** of
`temporalio-sdk` (the lang slice, PR #15 — the crate a reviewer opens first, now has a real
hello-world surface). Zero of the `experimental` surface is ported (correct — it is gated
upstream and deferred here).

---

## 6. Cheapest high-impact fixes for the polish phase

1. **Restore `WorkflowExecutionDescription`'s 13 missing accessors** (~150 LOC, pure proto reads
   plus the existing `temporalio.common` WKT bridges; no new wire behavior, no new tests beyond
   one describe assertion). Turns the worst unlogged subset into a matched type and removes the
   eval-doc contradiction. **Also delete the invented `history_length < 0` validation** or log it.
2. **Move `Script` / `ScriptEntry` / `ScriptStep` / `GrpcCaller.Scripted` out of the public
   surface** — either `priv` them and give tests a `provide`-only path, or gate them behind a
   `test` capability. Then `priv` `CallInfo` / `RetryHandler` / `RetryDecision` / `JitteredBackoff`
   / `CallType` (or mark them `@internal`) so the public surface matches their private `mod retry`.
   ~30 lines of visibility edits; removes the single most "sloppy-looking" finding.
3. **Add the missing divergence-log entries** — a dated block covering: module flattening (R1);
   the `DataConverter` → free-function replacement (R4); the failure structs' public-fields-instead-
   of-accessors shape (R5); `UntypedWorkflow` package placement; `MemoField`; `MetadataEntry` /
   `BinaryMetadataEntry`; `ConnectionOptions`' five added fields incl. `allow_private_ips = true`;
   `RetryOptions`' three widened methods; `RpcMetadata`'s public fields; `VERSION` / `client_name`
   hardcoding; `Operation_id` → `operation_token`. Zero code, highest reviewer-trust payoff —
   undocumented drift is the finding that costs the most.
4. **Fix `NexusOperationFailureError.operation_id` → `operation_token`, and add `IncomingError.cause()` / `into_failure()` plus the four `as_timeout()` / `as_cancelled()` / `into_failure()` / `into_parts()` wrappers** (~60 LOC). Also give every error variant a `Show`/message string so errors say what happened the way their `#[error("…")]` attributes do. Removes a "port bug" reading and closes the largest error-coverage gap.
5. **Restore the three truncated doc comments and add the attribution headers to
   `packages/{sdk,workflow,streams}/package.blood`** (`WorkflowExecutionInfo.first_execution_run_id`,
   `WorkflowSignalOptions.request_id`, `WorkflowHistory`'s lazy-stream sentence — mark the last as
   superseded by the logged eager-fetch divergence). ~10 lines. Also refresh
   `docs/client-evaluation.md:29` and `:68` so the eval doc matches the code.

**Runner-up (bigger, still cheap-ish):** introduce a `temporalio.common.DataConverter` value type
with `to_payload` / `from_payload` / `to_payloads` / `from_payloads` / `payload_converter()` /
`codec()` — even JSON-only — so `ClientOptions.data_converter`, `MemoValues`, and
`WorkflowExecutionDescription.memo()` become reachable and the `MemoField` workaround can be
retired. This is the one fix that changes the *shape* of the port rather than patching it, and it
is what a Temporal reviewer will look for first.

**DONE 2027-01-01** (the converter-seam slice, `packages/common/data_converter.blood` +
`packages/client`): `DataConverter` / `PayloadConverter` / `PayloadCodec` / `FailureConverter` /
`DecodablePayloads` / `Memo` exist as value types, `ClientOptions.data_converter` is defaulted,
`Client.data_converter()` resolves it, and `WorkflowExecutionDescription.memo_view()` returns
their `Memo`-shaped view. `MemoValues` (the write side) and `SearchAttributes` remain deferred —
they need typed value wrappers, a separate slice.
