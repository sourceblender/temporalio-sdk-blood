# Client-slice evaluation — Phase 1 (2026-12-31)

Read-only eval of `~/Projects/sdk-rust` @ HEAD (temporalio/sdk-rust 1.4.0) against Blood v0.0.28
(`grpc`, `proto`, `proto.gen`, `schedule`, `tls.awslc`, `std.tasks`, `std.Log`). LOC = their
`crates/*/src/**/*.rs`. Evidence: file paths + line numbers cited where a claim is load-bearing.

## 0. Three corrections to docs/CLONE-MAP.md

1. **`temporalio-streams` is NOT async-stream combinators.** It is the experimental *Temporal
   Streams* protocol (append-only log + `StreamStore` trait). Verdict: **defer, do not collapse.**
2. **`temporalio-common` is 10,975 LOC, not 12.4k** — and `RetryPolicy`, `data_converters`,
   `error`, `search_attributes`, `Memo`, `Priority`, `WorkflowExecution` and the
   `*Definition` traits are **re-exported from `temporalio-common-wasm` (9,006 LOC)**, which
   CLONE-MAP lists as "deferred". Phase 1 needs three of its modules. Fix the table.
3. **The service stubs are generated, not hand-written.** `crates/protos/build.rs` runs
   `tonic-prost-build` over 13 proto roots; `client/src/grpc.rs` only re-declares *trait proxies*
   over them via `proxier!`/`proxy_impl!` macros (`grpc.rs:538-699`). So `proto.gen` + `bproto
   --grpc` replaces ~2.5k of `grpc.rs`, not just the protos crate.

## 1. `temporalio-client` (26,561 LOC, 29 files)

| Module | LOC | Class | Notes |
|---|---|---|---|
| `grpc.rs` | 2,581 | **[Blood `grpc`+`proto.gen` replaces]** | 241 proxied RPCs over tonic stubs: Workflow 123, Operator 15, Cloud 95, Test 6, Health 2. Blood: generated `<Svc>Client`; keep only a thin "call + metadata + retry" wrapper (~250 LOC). |
| `lib.rs` (code) | ~2,870 | **[port, subset]** | `Connection` (connect, `get_system_info` for capabilities `:526`, headers, identity, timeouts), `Client`, `NamespacedClient`, `WorkflowClientTrait`, `TemporalServiceClient`. Phase 1 subset ~450 LOC. |
| `lib.rs` (tests) | ~2,540 | [port, subset] | 51 test fns; all via `service_override` + `callback_based` fake. Keep ~25 as parity oracle. |
| `retry.rs` | 922 | **[port on `schedule`]** | Policy is the port, not the loop: 7 retryable codes `:17`, `LONG_POLL_FATAL_GRACE=60s` `:26`, `MAX_UNSENT_REQUEST_RETRIES=3` `:28`, ResourceExhausted throttle backoff `:355`, message-too-large short-circuit `:311`, `CallType::{Normal,UserLongPoll,TaskLongPoll}` `:259`. `backon`+`futures-retry` → `schedule.retry_if` + `Jitter`. ~250 LOC. |
| `interceptors.rs` | 2,084 | **[defer / thin]** | `ClientInterceptor` trait with ~40 hooks + ~40 Input/Output structs + `Next` + `HasArgs`/`TemporalClientValue` (Rust `Any` downcast). Phase 1: 4 hooks (start/signal/query/fetch-history-page) ≈ 300 LOC, **or defer entirely** — `Any` erasure has no obvious Blood analogue; spike before committing. |
| `workflow_handle.rs` | 2,186 | **[port, subset]** | `get_result` history long-poll loop + close-event match `:625-750`, `signal` `:756`, `query` `:847`, `UntypedWorkflow/Signal/Query` `:481-560`. `describe` is ported — all 17 `WorkflowExecutionDescription` accessors over the raw proto (memo / search attributes stay raw protos until the converter seam lands). Still deferred: updates, cancel, terminate; the history `Stream` is fetched eagerly instead (logged divergence). ~750 LOC. |
| `options_structs.rs` | 1,237 | **[port, subset]** | `ConnectionOptions` `:48`, `ClientOptions` `:200`, `WorkflowStartOptions` `:491`, Signal `:791`, Query `:833`, GetResult `:757`, FetchHistory. TLS/keepalive/DNS/payload-limit options deferred. ~300 LOC. |
| `errors.rs` | 727 | **[port, subset]** | Connect/Start/Interaction/Query/GetResult errors. ~220 LOC. |
| `rpc_options.rs` | 246 | **[`grpc` replaces]** | `RpcOptions`/`RpcMetadata` → `grpc.CallOptions.with_metadata` + `with_timeout_ms`. ~60 LOC shim. |
| `request_extensions.rs` | 56 | **[port as struct]** | tonic request extensions (`IsUserLongPoll`, `RetryConfigForCall`, `NoRetryOnMatching`) have no Blood analogue → explicit per-call options struct. Divergence. |
| `metrics.rs` | 346 | **[defer → `std.Log`/`metrics`]** | gRPC latency histograms + namespace/task-queue labels. |
| `workflow_status.rs` | 50 | [port] | Enum + proto mapping. |
| `callback_based.rs` | 132 | **[port as `needs` seam]** | `service_override` is *the* test seam; becomes a Blood `needs { }` service. |
| `schedules.rs` | 3,124 | **[defer]** | 43 tests; needs `temporal.api.schedule` + backfill/overlap policy. Phase 4. |
| `worker.rs` | 1,775 | **[defer]** | Client↔core worker slots, eager-WFT dispatch. Core-side. |
| `nexus.rs` (+tests) | 900 + 563 | **[defer: nexus]** | `experimental` feature-gated. |
| `activity*.rs`, `async_activity_handle.rs` | 1,140 + 654 | **[defer]** | Standalone/async activities. |
| `envconfig.rs` | 812 | **[defer]** | Bridges `common::envconfig` profile → options. Phase 1 reads `TEMPORAL_ADDRESS`/`TEMPORAL_NAMESPACE` via `std.sys.Env`. |
| `proxy.rs`, `dns.rs`, `replaceable.rs`, `plugins.rs`, `test_helpers.rs`, `tls_tests.rs` | 588+363+254+239+64+109 | **[defer]** | HTTP CONNECT proxy, DNS LB, hot-swap client, experimental plugins. |

### Long-poll handling (all in `retry.rs` + `grpc.rs`)
`LONG_POLL_TIMEOUT = 70s` / `OTHER_CALL_TIMEOUT = 30s` (`lib.rs:323-324`). `IsUserLongPoll` is set
on `get_workflow_execution_history` when `wait_new_event` (`grpc.rs:828`); `CallType::UserLongPoll`
changes retry classification (`retry.rs:107-122`) — user long polls do **not** get the task-poll
"fatal errors are tolerated for 60s" grace (`:364`). `get_result` is the only Phase-1 long poll.

### Cloud operations
`CloudService` (95 RPCs, `grpc.rs:1946-2058`) + `crates/protos/protos/api_cloud_upstream`. **Defer**;
note `grpc` has no system trust store, so Cloud TLS needs an explicit `tls.TrustStore`.

## 2. `temporalio-common` (10,975) + `temporalio-common-wasm` (9,006)

| Module | LOC | Class | Client+core share? |
|---|---|---|---|
| `protos/mod.rs` | 5 | [codegen] | Re-export only. |
| `payload_visitor.rs` | 912 | [defer] | Codec decode of payloads in failures/headers. Needed only for the `Failed` branch of `get_result`. |
| `payload_limits.rs` | 678 | [defer] | Warn thresholds (`payloads_warn_size`, `memo_warn_size`). |
| `telemetry/*` | 713+1,416+732+959+450+162+119 | **[`std.Log` + `metrics`/`otel`]** | Client uses `telemetry::metrics::MetricKeyValue` + `TemporalMeter` only (2 imports). ~80 LOC shim. |
| `envconfig.rs` | 1,906 | [defer] | `ClientConfigProfile` (address/namespace/api_key/tls/codec/grpc_meta). |
| `external_storage/*` | 519+1,292+403+315 | [defer] | `doc(hidden)`, experimental; called from every client op (`store_external_payloads`) but no-ops without config. |
| `fsm_trait.rs`, `worker.rs` | 181+176 | [defer] | Core-side. |
| **wasm** `retry_policy.rs` | 233 | **[port]** | `RetryPolicy` is a **wire type** over `temporal.api.common.v1.RetryPolicy` (initial_interval / backoff_coefficient / maximum_attempts / non_retryable_error_types). `schedule` does **not** replace it — `schedule` replaces *client gRPC* backoff. ~120 LOC. |
| **wasm** `data_converters.rs` (+`well_known`) | 1,246+123 | **[port, minimal]** | `PayloadConverter` (default = composite of wrappers + `serde_json`) / `PayloadCodec` / `DataConverter` / `SerializationContext` / `RawValue`. Phase 1: JSON-only converter writing `metadata["encoding"]="json/plain"` → `std.json`. ~250 LOC. |
| **wasm** `error.rs`, `data_converters/failure_converter.rs` | 1,722+2,474 | [defer/minimal] | `IncomingError`, failure→error. Minimal string/typed decode ~200 LOC for `get_result` Failed. |
| **wasm** `search_attributes.rs`, `memo.rs`, `priority.rs`, `versioning_override.rs`, `workflow_execution.rs`, `*_definition.rs` | 1,232+264+112+57+99+190 | [defer / small port] | `UntypedWorkflow` / `UntypedSignal` / `UntypedQuery` and `RawValue` are ported (`UntypedWorkflow` landed in `temporalio.client`, not `temporalio_common` — logged divergence). Still deferred: `WorkflowExecution` (list-workflows), `SearchAttributes`, `Memo`, `Priority`, `VersioningOverride` and the `*Definition` traits. |

## 3. `temporalio-streams` (2,387 LOC) — verdict: **DEFER (not collapse, not shim)**

`crates/streams/src/lib.rs` + `README.md`: "Experimental support for Temporal Stream Stores… A
**Stream** is an append-only log. Each **Record** has a body, a Producer and an offset." It is a
domain protocol, not async plumbing:
- `store.rs` (125): `StreamStore` trait — `create_stream` / `append_records` / `read_records` /
  `describe_stream`, with resend detection, attempt fencing, retention restart, bytewise offsets.
- `attempt.rs` (407) `producer_key`/`attempt_key` ordering; `ids.rs` (310) `MAX_STREAM_ID_BYTES=4096`,
  `MAX_OFFSET_BYTES=1024`, producer validation; `record.rs` (291) `StoreLimits`
  (1.5 MiB record / 4 MiB batch / 1000 records); `runtime.rs` (707) `StreamRuntime` request/response
  validation; `error.rs` (323) reason enums.
- `publish = false`, v0.1.0, **only** consumer is `sdk-core/src/worker/workflow/streams`.
- `Channel`/`std.tasks` overlap is limited to the `BoxFuture` signatures; the semantics (fencing,
  offsets, retention) are irreducible. If ported later it is a real ~2.4k port, and it needs
  `temporal.api.stream.v1` + `streamservice.v1` + `sdk.v1.StreamRef` codegen.
- **Action:** change CLONE-MAP row "streams" from "async stream helpers — likely `std.tasks`/`Channel`"
  to "experimental Streams protocol; defer to Phase 4+".

## 4. Phase 1 minimal slice — "connect → start → signal → query → poll result"

RPCs (5 of 123): `GetSystemInfo`, `StartWorkflowExecution`, `SignalWorkflowExecution`,
`QueryWorkflow`, `GetWorkflowExecutionHistory` (`wait_new_event=true`, `CloseEvent` filter).
Optional 6th: `DescribeWorkflowExecution`.

| Piece | Blood LOC (est.) |
|---|---|
| protos: `bproto` build wiring + `service.proto` pruning (generated code not counted) | ~150 |
| common: JSON payload converter + `Payload(s)` + encoding metadata | ~250 |
| common: `RetryPolicy` wire type | ~120 |
| common: minimal failure decode + telemetry shim | ~280 |
| client: connection (open/reopen channel, headers, identity, `get_system_info`, timeouts, gzip, envelope limits) | ~450 |
| client: options structs (connection/client/start/signal/query/get-result/fetch-history) | ~300 |
| client: errors | ~220 |
| client: retry policy on `schedule` | ~250 |
| client: per-call wrapper (metadata, call-type, retry, `RpcOptions`→`CallOptions`) | ~250 |
| client: `start_workflow` + request builder | ~200 |
| client: `WorkflowHandle` (signal, query, `get_result` loop, untyped defs) | ~550 |
| client: `workflow_status` + misc | ~80 |
| **Total hand-written** | **~3,100** (~2,800 if the interceptor chain is deferred) |
| Parity tests (subset of their ~150 client test fns) | ~900 |

## 5. What `grpc`'s client surface must support — gap table

Verified against `~/.cache/blood/v1/pkgs/ddb8b5f6…/README.md` + `client.blood`/`options.blood`.

| Need (from sdk-rust client) | `grpc` v0.0.28 | Action |
|---|---|---|
| Per-call metadata (`temporal-namespace`, `client-name`, `client-version`, `authorization: Bearer`, user + `-bin` headers) | ✅ `CallOptions.with_metadata`; text keys `[0-9a-z_.-]`, `-bin` via `append_bytes` | Direct map; no interceptor needed for headers. |
| Per-call deadline (70s long poll, 30s other) | ✅ `with_timeout_ms/ns`, `with_deadline_unix_*`, `without_default_timeout` (default 30,000 ms) | Direct map. |
| Request/response compression (`GrpcCompression::Gzip`) | ✅ `with_compression` (identity/gzip/deflate/zstd) | Direct map. |
| 128 MiB decode cap (`TEMPORAL_MAX_INCOMING_GRPC_BYTES`, `lib.rs:1104`) | ⚠️ default envelope **4 MiB**, queue 64 msgs / 8 MiB | Must set `with_envelope_limits` + `with_queue_limits`; else large histories fail `ResourceExhausted`. |
| Retry / backoff / jitter / throttle | ❌ "No reconnect/retry" | Build on `schedule` (`retry_if`, `retry_with_budget`, `Jitter`, `Driver`). |
| Interceptors (tonic `ServiceCallInterceptor` **and** high-level `ClientInterceptor`) | ❌ "no interceptors" | Header injection becomes plain `CallOptions`; the high-level chain is ours to port. |
| Reconnect after transport failure | ❌ `Channel.failure()` is **sticky**; one Channel = one H2 conn | Retry loop must open a **new** `Channel`. |
| Concurrent calls on one shared connection | ⚠️ `Channel` is single-owner, methods take `mut ch`; "multiplexes sibling calls" | Their `Connection` is `Arc`-cloneable and heavily concurrent → needs `Shared<Mutex<Channel>>` (`release_mutex`) or per-call channels. **Design risk — spike early.** |
| Dev-server h2c on `127.0.0.1:7233` | ✅ `ChannelConfig.cleartext_url(url).with_private_ips()` (loopback refused otherwise) | Use `cleartext_url`; Temporal target is a URL. |
| TLS with system roots (Cloud) | ❌ "never system/user store"; `tls(host, port, roots)` verifies only supplied `tls.TrustStore` | Cloud-phase work; `crypto.awslc` + `tls.awslc` in `main`. |
| Health checking | ❌ not supported | Skip; `HealthService` proxy is 2 RPCs, unused in Phase 1. |
| In-memory transport for tests (`service_override`) | ❌ none | Keep the seam at the **call** layer (their `RawGrpcCaller` / `TemporalServiceClient::from_services`) as a Blood `needs { }` service — do not push it down to `grpc`. |
| `Any`-style type erasure for interceptor payloads | ❌ none found | Blocker for a faithful `TemporalClientValue`; justify deferring interceptors. |

## 6. Recommended first vertical slice test

Mirror `crates/sdk/examples/hello_world/{starter.rs,worker.rs,workflows.rs}` + its README
3-terminal flow, with the **Rust worker** as the worker and **Blood as the starter**:

1. `temporal server start-dev` (h2c, `127.0.0.1:7233`, namespace `default`).
2. `cargo run --features examples --example hello-world-worker` (from `~/Projects/sdk-rust`, read-only).
3. Blood `hello-world-starter`: `Connection::connect` → `Client::new` →
   `client.start_workflow(UntypedWorkflow::new("HelloWorldWorkflow"), RawValue("\"Temporal\""),
   WorkflowStartOptions::new("hello-world", "hello-world-workflow-id"))` → print `run_id` →
   `handle.get_result(WorkflowGetResultOptions::default())` → assert `Hello, Temporal!`.

Why this shape:
- The starter is 30 lines; it is the smallest thing that exercises connect + start + history
  long-poll + payload decode + `get_result` close-event matching.
- Use `UntypedWorkflow`/`UntypedSignal`/`UntypedQuery` + `RawValue` (already in their client,
  `workflow_handle.rs:481-560`) to avoid needing `temporalio-macros`/`temporalio-workflow`.
- `QueryWorkflow` is **served by the worker**, so signal+query cannot be proven without one →
  running the Rust worker makes the slice an interop test by construction (AGENTS.md DoD #2).
  Signal can additionally be asserted from history (`WorkflowExecutionSignaled` event) with no worker.
- Second test (same binary): signal + query a workflow started by the *Rust* starter, asserting
  identical payloads.
- Divergence to log: the starter calls `ClientOptions::load_from_config(...)` (envconfig, 812
  LOC deferred) → Phase 1 reads `TEMPORAL_ADDRESS`/`TEMPORAL_NAMESPACE` via `std.sys.Env`.
- Test-harness parity: their `retry.rs` tests use `tokio::time::advance` → Blood
  `std.sim` / `std.sys.Clock.{Test,Fixed}`.

## 7. Spikes required before committing the estimate

1. **`proto.gen` cannot parse `service.proto` as-is.** `parse.blood:745-747` `skip_extend` fails
   with "proto3 does not support extend", and `workflowservice/v1/service.proto:13-15` imports
   `google/api/annotations.proto`, `nexusannotations/v1/options.proto` and
   `temporal/api/protometa/v1/annotations.proto` — all three declare `extend`; plus
   `google/protobuf/descriptor.proto` is **proto2**. Escape hatches, in order:
   (a) `build_schema_from_descriptor_grpc` (`descriptor.blood:894`) fed a
   `FileDescriptorSet` from `protoc --include_imports` / `buf build -o -`;
   (b) a build-time pruned copy of `service.proto` with the 3 annotation imports (and their
   `option (…) = {…}` blocks) stripped — log as a divergence, keep vendored originals verbatim.
   `request_response.proto` itself is clean: proto3, 246 messages, 16 `oneof`, 13 `map<>`, no
   `optional`, 40 imports all proto3 + google WKTs — so message codegen is low-risk.
2. **Channel concurrency**: single-owner `mut ch` vs their `Arc`-cloneable `Connection`.
3. **`Any` erasure** for `TemporalClientValue` / interceptor args.
4. `std.json` round-trip for `Payload` metadata (`encoding: json/plain`) parity with their
   `SerdeJsonPayloadConverter`.

## 8. Divergences to log in CLONE-MAP (dated 2026-12-31)

- tonic request extensions → explicit per-call options struct.
- `service_override` / `callback_based` → Blood `needs { }` service at the call layer.
- Interceptor chain deferred (or reduced to 4 hooks) pending an `Any` story.
- `envconfig` deferred; `TEMPORAL_ADDRESS`/`TEMPORAL_NAMESPACE` via `std.sys.Env`.
- `temporalio-streams` reclassified (Streams protocol, not async helpers).
- `common-wasm` promoted from "deferred" to "Phase 1 dependency (3 modules)".
- gRPC retry/interceptor/reconnect/envelope-limit policy lives in `temporalio.client`, not `grpc`.

## Verdict

Phase 1 client slice ≈ **3,100 hand-written Blood LOC + ~900 test LOC**, gated on four spikes
(proto.gen descriptor path, Channel concurrency, `Any` erasure, json payload parity). The
recommended first demo is Blood-starter ↔ Rust-worker interop against `temporal server start-dev`.