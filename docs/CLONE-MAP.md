# temporalio-sdk-blood — port map

Source: `~/Projects/sdk-rust` (temporalio/sdk-rust @ HEAD cloned 2026-12-31, read-only).
LOC are their `crates/*/src/**/*.rs`, for scale. Faithful-port project: naming and boundaries
follow theirs; see AGENTS.md.

| Crate (rust) | LOC | Blood crate | Plan |
|---|---|---|---|
| `temporalio-protos` | 103 .proto (25.1k) + 3.5k hand glue | `packages/protos` | **Decided 2026-12-31: codegen via `proto.gen`/`bproto --grpc`, not a port.** Generated code checked in. ~1.2k LOC hand glue (`sdk_helpers`, proto-JSON). Phase 1 moved WKT bridges, `TaskToken`, and payload-key constants into `packages/common`. Blockers + workarounds in docs/protos-grpc-evaluation.md. |
| `temporalio-common` | 10,975 | `packages/common` | Mostly re-exports from `common-wasm` (below). Telemetry → `std.Log`+`metrics` (~80 shim). external_storage/payload_limits deferred. envconfig landed 2027-01-01 in `packages/client` (this lane owns client only). |
| `temporalio-common-wasm` | 9,006 | → `packages/common` | **Promoted 2026-12-31 from "deferred" — Phase 1 dependency**: `RetryPolicy` (wire type, ~120 LOC — `schedule` does NOT replace it), `data_converters` (JSON-only converter ~250), `error`/failure decode (~200). |
| `temporalio-client` | 26,561 | `packages/client` | **Port first (Phase 1, ~3.1k LOC + ~900 tests).** `grpc.rs` (2.5k of proxied RPCs) replaced by `grpc`+codegen; port Connection/retry-on-`schedule`/WorkflowHandle subset. Full classification in docs/client-evaluation.md. |
| `temporalio-sdk-core` | 110k raw / **~33.6k prod** | `packages/core` | The engine; ~14k LOC to write fully, ~5.5k for hello-world slice. Sequencing per docs/core-evaluation.md §4. |
| `temporalio-workflow` | 14.7k | `packages/workflow` | Pairs with core's wft machinery (phase 3). |
| `temporalio-sdk` | 16.5k | `packages/sdk` | **Decided 2026-12-31: keep as separate package** — preserves their architecture and the `coresdk` boundary even though Blood needs no FFI. |
| `temporalio-streams` | 2,387 | `packages/streams` | **Reclassified 2026-12-31: experimental Temporal Streams protocol (append-only log, StreamStore, fencing/offsets), NOT async combinators → defer to Phase 4+.** |
| `temporalio-macros` | 4,166 | — | FSM proc-macro → **hand-rolled flat `(state,event)` match machines** (decision below); other macros → `@derive`. |
| `sdk-core-c-bridge` | 7,390 | — | **Not ported (collapse).** The 6 `poll_*`/`complete_*` lang calls become in-process; keep `coresdk` proto types verbatim. |
| contrib/*, `core-history` (543), examples | — | — | Deferred per phase; examples are the acceptance scripts, ported as demo binaries. |

## Phases

1. **Wire hello-world (starter side).** protos via `bproto` codegen + client slice
   (~3.1k LOC): connect → start → signal → query → `get_result` against the dev server,
   Blood-starter ↔ Rust-worker interop as the acceptance test. Retires the wire/TLS/codegen risk.
2. **Core skeleton, no machines.** `Worker` + `pollers` + `worker/client` + `abstractions`,
   stub activations — proves poll loop, slot accounting, shutdown, long-poll semantics.
3. **History plumbing.** `history_update` (chunking/pagination — their arch docs call it the #1
   complexity source) + `wft_extraction` + `wft_poller`.
4. **Machines.** `workflow_machines` orchestrator + 5 machines (`workflow_task` first, then
   `activity`/`timer`/`complete`/`fail`) → **hello-world WORKER green** → widen one machine at a
   time (timer → signal_external → update → patch → child_workflow → local_activity → cancels →
   nexus). Replay after the machine set is stable.
5. **Parity sweep + submission polish.** their `core_tests`/`integ_tests` assertions, interop both
   directions, docs/naming audit vs their public API, examples port.

## Resolved decisions (2026-12-31, from the eval pass)

- **protos:** codegen via `bproto generate --grpc` (build `bproto.main` from the Blood repo —
  step 0). `proto.gen` rejects `extend`/proto2: use FileDescriptorSet path or pruned
  `service.proto`; vendored originals stay verbatim. Details: docs/protos-grpc-evaluation.md.
- **FSM macros:** hand-rolled flat machines — `{Name}State`/`{Name}Event` enums + one
  `match (state, event)` (214 arms), non-generic `Transition { commands, next }`, declarative
  `(from,event,to)` tables kept for `visualizer()`/coverage. No `@derive` possible (closed set).
  Details: docs/core-evaluation.md §5.
- **`packages/sdk` stays separate** — preserves their architecture and the `coresdk` boundary.
- **Dev server:** running locally (`temporal server start-dev`, h2c 127.0.0.1:7233). CI must
  download the Go binary (`temporalio/cli`).

## Spikes before Phase-1 estimates are committed

1. `bproto` build + one codegen round-trip on the WorkflowService closure (measure `blood check`
   time on ~85k generated LOC).
2. `grpc` Channel concurrency: single-owner `mut ch` vs their `Arc`-cloneable Connection
   (`Shared<Mutex<Channel>>` + `release_mutex`, or per-call channels).
3. Envelope limits: `grpc` default 4 MiB vs Temporal's 128 MiB decode cap (`with_envelope_limits`).
4. `std.json` payload parity with their `SerdeJsonPayloadConverter` (`encoding: json/plain`).
5. `std.tasks` non-`Send` run-loop equivalent (their `LocalSet` WFStream).

## Divergence log

> **2027-01-01 — the two entries below are STALE and are marked as such.** They were
> written on 2027-01-01 and the **gap-fixes-7** lane (also 2027-01-01) dissolved both
> *after* they were logged. They are kept — the history matters, and a reader comparing
> against the tree needs to know which is current — but they are no longer the state.
> The corrections are dated below, and the ledgers they name are the authority:
>
> * the **cache-0 / shutdown** entry: dissolved by §"Gap-fixes-7 — cache-0 ending
>   eviction" and §"Gap-fixes-7 — shutdown does not strand buffered queries" —
>   `preserves_queries_buffered_during_same_run_eviction` is **36 of 36**, and the
>   leg passes offline (`blood test packages/core -k preserves_queries` → 1 passed).
> * the **`a_cached_run`** entry: **narrowed** by gap-fixes-7 (§"The deferred-ledger
>   harvest" → the `queries.rs` row) — the poll-stream gap was stale, because
>   `MocksHolder.push_poll` appends to a live scripted queue, so a leg can inject
>   after the LA heartbeat. The leg was driven; what remains is a **different**
>   assertion (the zero-query-RPC count), not a missing seam.
>
> **What is still a live divergence** is the *cache-0 retention shape* named by the
> INTEG-TAIL lane (2027-01-02): a finished run leaves the cache at cache 0 before the
> eviction's activation completes, so a server-side `UnhandledCommand` rejection is not
> mapped to an eviction reason the way upstream's core maps it. That one is in the
> INTEG-TAIL section's own "Divergences" list, not here.

- 2027-01-01 — **the `ACTIVITY` transition table carries FOUR port-only rows.** The
  port's `ACTIVITY_TRANSITIONS` has **33** rows against upstream's activity machine's
  **29** legs. The extra rows are the **immediate-cancel** divergence (PR #102's
  cancel-lang-surface lane): upstream's `(ScheduleCommandCreated, .Cancel)` COLLAPSES,
  while the port emits the `RequestCancelActivityTask` at that point with a **predicted**
  event id, so two port-only arms absorb the same completion's `CommandScheduleActivityTask`
  and the `ActivityTaskScheduled` confirmation. **14 of the 15 ported tables still match
  upstream leg for leg, in both directions**; the `ACTIVITY` table is a **superset**.
  Measured by `tools/machine-compare.py` (2027-01-01); the detail is in
  `docs/MACHINE-INV.md` §3c and the source's own `PORT DIVERGENCE` comments. The full
  rationale is in §"The cancel lang surface — integ-sweep finding (4) closed" (2027-01-02).
- 2027-01-01 — **~~`preserves_queries` cache 0 and shutdown stay unwired.~~ [STALE —
  dissolved by gap-fixes-7, 2027-01-01; see the note above.]** Cache 0 still
  drops a finished run (no `RemoveFromCache`). Shutdown-during-eviction would call
  `Worker.initiate_shutdown`, which closes the slot dealer before the buffered queries
  are delivered; that interaction is not proven.
- 2027-01-01 — **~~`a_cached_run` was not narrowed.~~ [STALE — narrowed by gap-fixes-7,
  2027-01-01; see the note above.]** Their `failed_completion` answers a
  legacy query on `Nondeterminism` / `Fatal`; the test's zero query RPCs are a different
  path (heartbeat, then a history the cache cannot apply, then a non-query NDE). The
  missing seam is a poll stream extended after `force_create_new_workflow_task`.
- 2027-01-01 — **No local-activity `payloads_too_large` sibling.** Checked `complete_local_act`
  (`crates/sdk-core/src/worker/mod.rs`) and `local_activities.rs`: a local completion is a
  resolution, not a `RespondActivityTask*` RPC. Size rejection of the marker rides the WFT
  completion path already landed in `gap_wft_limits_tests.blood`.
- 2027-01-01 — **`unchunked_local_activity_heartbeats_do_not_activate_lang` did not need a new
  Fanout driver.** `RdFanoutWorkflow` + `ReplayManager` (Lane 7) already drive the leg.
  Both rstest values landed in `replay_tests.blood`. Resolution equality is job name +
  seq + locality + completed result bytes (protos have no `Eq`), same adaptation as
  `replay_matches_live_activations`.
- 2027-01-01 — **TLS at connect is the expressible half of their `add_tls_to_channel`.**
  `Connection.channel_config` uses `grpc.ChannelConfig.tls_url` when the target is `https://`
  or `tls_options` is set (an `http://` target is rewritten to `https`, port kept). The CA PEM
  is `tls.TrustStore.from_pem`; no CA uses `tls.TrustStore.system()` (their `with_native_roots`).
  A `domain` equal to the connect host is a no-op (grpc verifies `url.host`). A differing
  domain and any `client_tls_options` fail the connect: `tls.ClientConfig` has no client
  identity, and `http.H2Socket.connect` takes only a trust store — dropping them would be a
  silent mTLS / SNI miss. `disable_host_verification` stays dropped, matching their
  `build_tls_options`. Field table: docs/POLISH.md #8. Proof: `tls_connect_tests.blood`
  (private-CA handshake) and a live spot-check that `https://127.0.0.1:7233` does not fall
  back to cleartext against the dev server.
- 2027-01-01 — **Generated code is excluded from copy-mark advice.** `blood-lint.json`
  `affine` lists the 127 generated declarations `unmarked_copy` flags (125 empty
  `*Decoder` structs, `grpc_health.v1.HealthWatchStream`,
  `temporal.api.protocol.v1.Message_SequencingId`). Blood 0.0.28 matches that key
  as an exact qualified-name set (`LintConfig.keeps_affine`); namespace, `.*`,
  trailing-dot, and `packages/protos/gen` probes each left all 127 findings in
  place, and one exact name dropped exactly one. `packages/protos/tools/regen-lint-affine.py`
  regenerates the list from `gen/` — do not hand-edit `gen/` or the list.
  The hand-written baseline is **3 intentional findings**, kept for faithful
  signatures: `bool_param_flag` on `HistoryUpdate.from_events` and
  `find_end_index_of_next_wft_seq` (their two-bool history-update signatures),
  and `swappable_str_params` on `build_update_workflow_request` (their consecutive
  `str` builder; logged again under the update-handle slice). `blood lint` reports
  exactly those 3.
- 2026-12-31 — Initial: no C-bridge crate (Blood compiles natively); `macros` → hand-rolled flat
  FSMs (faithful *behavior*, not syntax); wasm deferred.
- 2026-12-31 — tonic request extensions (`IsUserLongPoll` etc.) → explicit per-call options struct.
- 2026-12-31 — `service_override`/`callback_based` test seam → Blood `needs { }` service at the
  call layer (not pushed down into `grpc`).
- 2026-12-31 — High-level interceptor chain deferred (or reduced to 4 hooks) pending an `Any`
  erasure story; header injection maps to plain `grpc.CallOptions.with_metadata`.
- 2026-12-31 — `envconfig` deferred; Phase 1 reads `TEMPORAL_ADDRESS`/`TEMPORAL_NAMESPACE` via
  `std.sys.Env`.
- 2027-01-01 — `envconfig` landed (`packages/client/envconfig.blood`). The Phase-1 example still
  hand-rolls those two variables; `ClientOptions.load_from_config` is the replacement. See
  §"envconfig".
- 2026-12-31 — gRPC retry/interceptor/reconnect/envelope-limit policy lives in `temporalio.client`
  (on `schedule`), not in the `grpc` package — `grpc` has no retry/reconnect (sticky
  `Channel.failure()` → retry loop must open a new Channel).
- 2026-12-31 — `tokio::time::advance` test idiom → `std.sim` / `std.sys.Clock.{Test,Fixed}`.
- 2026-12-31 — generated protos are **wire-identical but name-shifted** (proto.gen rules):
  `namespace`→`r#namespace` segments/fields, `type`/`service` field escapes, enum variants drop
  the proto prefix, RPCs → snake_case methods, oneofs → `Msg_Oneof` enums, maps → synthetic
  `KEntry` vecs. Audit against their public API at submission time.
- 2026-12-31 — codegen blocker solved via **shadowed annotation stubs** (`packages/protos/patches/`)
  + added `field_mask.proto`; `service.proto` stays byte-identical in the staging root. Vendored
  trees remain verbatim copies of sdk-rust's.

## Spike results (2026-12-31)

- **Unary/metadata/deadline/reconnect/long-poll: PASS** against live dev server (h2c,
  `cleartext_url + with_private_ips`). Details + winning patterns: docs/grpc-spike.md.
- **Connection model (decided):** config-only `Connection` + **channel pool keyed by call lane**
  (one `grpc.Channel` per concurrent call/poller; `Shared<Mutex<Vec<Channel>>>` free-list;
  discard on sticky `failure()`; classify transport death on `failure().is_some()`, not status
  code). `Shared<Mutex<Channel>>` behind forks = zero speedup. One in-flight long poll per
  channel per thread → workflow + activity pollers get separate channels.
- **ENVELOPE BLOCKER (open):** `grpc.Channel.open` hardcodes `http.H2Config.streaming()`
  (`max_send_body = 4_259_840`); `ChannelConfig` has no h2 setter → Temporal's 128 MiB cap
  unreachable. Mitigations to pick: upstream Blood issue (preferred — note for submission),
  or payload chunking/external storage. Tests >4 MiB must be marked until fixed.
  **Plan (2026-12-31, owner decision): finish the SDK first; the upstream Blood PR (expose h2
  `max_send_body` via `ChannelConfig`) cites this repo — working gRPC client + worker against a
  real Temporal server — as its evidence. Do not block any phase on it.**
- **Lint noise upstream:** 124 `unmarked_copy` advisories on generated decoders — belongs to
  `proto.gen`, not our tree; don't hand-edit `gen/`. **Superseded 2027-01-01** (divergence
  log): the count is 127, and those names are listed under `affine` in `blood-lint.json`
  so `blood lint` no longer reports them. The fix still belongs upstream in `proto.gen`.
- 2026-12-31 — codegen: `grpc.health.v1` namespace collides with Blood's `grpc` package →
  post-generation rewrite to `grpc_health.v1` for Blood namespaces ONLY; wire paths
  (`/grpc.health.v1.Health/Check`) and proto package names unchanged. `--check` = generate →
  rewrite → diff (superset of `bproto check`).
- 2026-12-31 — Phase 1 client needs WKT bridges, `TaskToken`, payload conversion, `RetryPolicy`,
  and failure decode before the rest of `temporalio.protos` glue lands, so those types live in
  `temporalio.common` for now. sdk-rust keeps `TaskToken` and the payload-key statics in
  `temporalio-protos`; move them back when the protos hand-glue slice lands, or log the keep.
- 2026-12-31 — codegen: coresdk `child_workflow` + `nexus` schemas CANNOT be skipped —
  `workflow_activation`/`workflow_commands` reference 6 of their types; fully-qualified
  generated refs would dangle. `external_data` + `core_interface` are skipped (unused; the
  latter is the C-bridge service).

## Phase-1 client slice (2026-12-31, `packages/common` + `packages/client`)

Shipped: `packages/common` (837 src / 651 test LOC) and `packages/client` (3,005 src / 2,005 test
LOC). `blood check` clean, `blood lint` 0 findings for both packages, 98 workspace tests pass
(3 marked skips). Live acceptance against `temporal server start-dev` (h2c 127.0.0.1:7233):
start → `WorkflowExecutionStarted` → signal → `WorkflowExecutionSignaled` → `describe`.

- 2026-12-31 — `namespace` is a Blood keyword: `ClientOptions.namespace`, `WorkflowExecutionInfo.namespace`
  and every `namespace` parameter are spelled `r#namespace` (the same escape the generated protos use).
- 2026-12-31 — `std.time.Duration` / `std.time.Timestamp` keep their `ns` field private and expose no
  accessor in blood 0.0.28, so the `google.protobuf` WKT bridges read the derived `Show` rendering
  (`Duration { ns: 90000000000 }`). `packages/common/wkt_tests.blood` pins the shape, so a change to
  `std`'s derived `Show` fails there rather than silently corrupting the wire.
- 2026-12-31 — `is_transport_cancelled` / `is_unsent_request` read `tonic::Status`'s error source
  chain; blood's `grpc` has none. The call layer supplies both out of band as
  `CallFailureKind::{Transport, Unsent}`. `Transport` is retried whatever the status code, because
  `grpc` reports transport death with any code (measured `Internal: http/2 protocol error`,
  docs/grpc-spike.md §5) — a deliberate widening of their `Code::Cancelled && transport-source`.
- 2026-12-31 — The `ERROR_RETURNED_DUE_TO_SHORT_CIRCUIT` / `MESSAGE_TOO_LARGE_KEY` status-metadata
  markers become `short_circuited` / `message_too_large` fields on `RetryDecision.ForwardError` and
  `CallFailure`: `grpc.Status` has no mutable metadata.
- 2026-12-31 — `schedule` supplies backoff primitives, but the retry **policy** is ported verbatim as
  `RetryHandler` and driven by an explicit loop: `schedule.retry_if` cannot express a per-error delay
  override (ResourceExhausted throttle, task-long-poll fatal grace) or the unsent-request path that
  must not spend the retry budget. The arithmetic matches `backon`'s `ExponentialBackoff`
  (min delay, factor, max delay, unlimited times) plus their jitter and wall-clock
  `max_elapsed_time`, so their exact-duration assertions port unchanged.
- 2026-12-31 — `maybe_log_retry`'s `tracing` warnings are deferred (Phase 2, `std.Log`), so
  `RetryHandler.handle` needs only `{ std.sys.Clock, std.sys.Random }`.
- 2026-12-31 — Interceptors deferred (already logged). Header injection is
  `Connection.call_metadata`, which ports `ServiceCallInterceptor::call` +
  `ClientHeaders::apply_to_metadata` + `namespaced_request!` onto `grpc.CallOptions.with_metadata`:
  per-call metadata first, then the request's `temporal-namespace`, then `client-name` /
  `client-version` / user headers / user binary headers / `authorization`, each only when absent.
- 2026-12-31 — `Uuid::new_v4()` → hand-rolled `new_uuid_v4()`; blood 0.0.28 ships no UUID package
  (`blood pkg search uuid` finds none).
- 2026-12-31 — `decode_status_detail` deferred: `google.rpc.Status` and
  `temporal.api.errordetails.v1` are not in the generated closure, so
  `WorkflowStartError.AlreadyStarted.run_id` is always `.None`.
  **Closed 2027-01-01** (`feat/proto-status-details`): both schemas were already vendored;
  `closure.txt` now emits them and `from_status` fills `run_id`.
- 2026-12-31 — `WorkflowHistory` is a lazy `Stream` in sdk-rust; this slice fetches every page eagerly
  and hands back the events. `WorkflowExecutionResult<T>`'s `T` is `RawValue` (the untyped handle);
  typed handles arrive with `temporalio-workflow`.
- 2026-12-31 — `IncomingError` keeps all ten variants and the `failure_info` mapping (including
  `Some(ApplicationFailureInfo(_)) | None => Application`); their `Box<dyn Error>` source, the
  per-variant `Display` impls, `FailureDecodeHint`/`FailureConverter` and
  `encode_common_attributes` / `encoded_attributes` round-tripping are deferred.
- 2026-12-31 — `RawValue.to_payload` / `to_payloads` / `to_json` consume the `RawValue` (their
  `&self` forms clone); `Vec.remove` avoids the copy.
- 2026-12-31 — `Connection` and `Client` are plain values, not `Arc`-cloneable. The concurrency seam
  is the `ChannelPool` `shareable service`: a call checks a channel out, runs, and returns it;
  `ChannelPool.Live` discards it when `grpc.Channel.failure()` is `.Some(_)`, so the next checkout
  opens a fresh one. `Connection` itself holds configuration only (docs/grpc-spike.md).
- 2026-12-31 — Root `workspace.blood`: the `Grant { via: ["grpc","http"] }` and
  `Grant { via: ["grpc","http","schedule"] }` entries were removed because `temporalio.client`
  declares `http` and `schedule` as direct dependencies — a direct dependency's authority stays on
  its `Dep` edge, not a grant. `package.lock` was re-locked accordingly.
- 2026-12-31 — `get_result` live interop: **GREEN** (supersedes the same-day "Phase-2-pending"
  note). Blood starter → real Rust `hello-world-worker` (built from a temp copy of sdk-rust
  @ `5aee6c9`, rustc 1.100.1) → `Hello, Temporal!` returned in 36 ms; close-event matching on
  real history is identical to the call-layer fake's arms; payloads round-trip through their
  converter both directions. Evidence + commands: `parity/interop/2026-12-31-rust-worker.md`.
  Gated tests: `TEMPORAL_LIVE=1` + `TEMPORAL_RUST_WORKER=1` in `packages/client/live_tests.blood`.
- 2026-12-31 — **Inherited server behavior (not a port bug):** a parked
  `GetWorkflowExecutionHistory` on an OPEN run returns 0 events **with** a non-empty position
  token (130 B, server 1.33.0), so `fetch_history(wait_new_event: true)` never terminates while
  the run is open — identical in both SDKs; our `events.len() == 0 → continue` branch is
  unreachable against this server. `get_result` unaffected.
- 2026-12-31 — **Long-poll parking measurement:** the dev server holds parked polls until ~1 s
  before the CLIENT deadline (2 s→1001 ms, 4 s→3000 ms). With `LONG_POLL_TIMEOUT_MS = 70_000`
  each parked poll pins a pooled channel ~69 s — the channel pool must size for parked lanes
  (measured: 8 concurrent get_result polls → 9 connections, real overlap, pool returns clean).
- 2026-12-31 — Envelope blocker test marked: `packages/client/envelope_tests.blood` asserts what is
  configured (`with_envelope_limits` at the connection's 128 MiB caps, queue limits) and skips the
  >4 MiB end-to-end case with a reason pointing at this log.

## Phase-2 step 1 — core skeleton, no machines (2026-12-31, `packages/core`)

Shipped 6,473 LOC (4,172 src + 26 `package.blood` / 2,275 test) across `abstractions`,
`worker_client`, `pollers`, `workflows`, `activities`, `worker` + 5 test files. `blood check` clean, `blood lint
packages/core` exits 0 (1 advice note), 146 workspace tests pass (7 gated skips). **Live
acceptance GREEN** against `temporal server start-dev` (h2c 127.0.0.1:7233): the first Blood worker
on a real task queue — start a workflow with the Phase-1 client → the Blood worker polls and
receives the real WFT → activation shape asserted → stub completion → `WorkflowTaskCompleted` in
history → clean shutdown (all slots returned, both pollers joined).

- 2026-12-31 — **Services, not `Arc<dyn Trait>`.** Their `Arc<dyn WorkerClient>`,
  `Box<dyn Poller<T>>`, `Arc<dyn SlotSupplier>` and `Arc<ClosableMeteredPermitDealer>` all become
  `shareable service`s: `SlotDealer`, `Shutdown`, `PollerCountObserver`, `ActiveCounter`,
  `PollScaler`, `WorkflowTaskPollSource` / `ActivityTaskPollSource` (their `Poller<T>`:
  `.Network` / `.Manual`), `WorkflowTaskPollBuffer` / `ActivityTaskPollBuffer` (their
  `Poller<(T, permit)>`: `.Live` = `LongPollBuffer`, `.Permitted` = `MockPermittedPollBuffer`),
  `Workflows`, `ActivityTaskManager`. Two Blood facts force this: no trait objects, and **any struct
  holding a `Shared`/`Channel`/`Mutex`/`Sink` is linear**, so a value cannot be copied into a permit
  or borrowed into a fork the way an `Arc` is cloned.
- 2026-12-31 — **No `Drop`, so permits are plain data + an idempotent release.** Their
  `OwnedMeteredSemPermit` returns its slot in `Drop`; a Blood permit is `{ kind, slot, info }` and
  `SlotDealer.release(kind, slot)` frees the slot only if it is still held. `Worker.shutdown` waits
  for every permit, so a leak surfaces as a shutdown timeout rather than a stuck worker.
- 2026-12-31 — **`Worker` is configuration; the runtime is `provide` + `fork`.** Blood's concurrency
  is structured (a `fork` lives in a `scope` and is joined on exit) and there is no detached spawn,
  so a `Worker` cannot own a background poller. The subsystems are `provide`d layers and the pollers
  are forked by the caller (`run_pollers`); `Worker.shutdown` is a plain function.
- 2026-12-31 — **Measured: blood 0.0.28 cannot cancel an in-flight gRPC long poll.** Neither a
  `race` sibling nor `with_timeout` interrupts the transport wait (the sibling's join hangs) — this
  contradicts the `blood guide concurrency` claim that "`std.sys.Net`/`Unix` peer waits normally
  stop too". Two consequences: (a) the shutdown signal is a `std.sync.Channel` rather than
  `std.tasks.CancelToken` (`CancelToken.wait` is also not interrupted by a winning `race` arm, while
  `Channel.recv` and `WaitFlag.wait_cancel` are); (b) **`ShutdownWorker` was added beyond §3's nine
  RPCs**, because it is the only thing that makes shutdown prompt — the server completes in-flight
  polls and the poller treats "empty response after shutdown" as their graceful-shutdown signal.
  `RespondActivityTaskCanceled` was added for the same reason (`complete`'s `Cancelled` branch).
- 2026-12-31 — **Sequential completion pages.** Their intermediate pages go out through
  `buffer_unordered(MAX_CONCURRENT_WFT_COMPLETION_PAGES = 3)`; `std.tasks.all_n`'s callback takes no
  captures, so pages are sent in order. Ordering is what the server requires (final page last);
  only the burst width differs. Their `failed_page_cancels_other_inflight_pages` and
  `cancelled_shutdown_does_not_interrupt_successful_completion` are therefore not ported.
- 2026-12-31 — **One poller loop per task kind.** Their buffer spawns up to `target` concurrent poll
  tasks and replenishes them; a dynamic poller count cannot be forked (no captures). `PollerBehavior`
  and `PollScaler` are ported in full — including the autoscaling target arithmetic and both
  `scaling_decision_updates_target` / `autoscale_down_on_timeout_respects_server_capability` tables —
  so widening is a fork-count change at the call site.
- 2026-12-31 — **Poll backoff deferred.** `TASK_POLL_BACKOFF`, `THROTTLE_POLL_BACKOFF` and
  `PersistentPollErrorWarningState` are not ported; step 1 reports `(forward = true, backoff =
  .None)` for every error, which is what their `PollerBehavior::SimpleMaximum` path already does.
  The client's `CallControls.task_long_poll()` still applies the retry policy underneath. Deferred
  tests: `autoscaler_applies_backoff_on_errors`, `transient_error_keeps_target`,
  `persistent_poll_error_warning_uses_exponential_backoff_and_resets`.
- 2026-12-31 — **Polling, not edge-triggered.** `SlotDealer.acquire` and `PollScaler.wait_until_allowed`
  re-check every 10 ms through a cancellable `std.tasks.sleep` instead of awaiting a
  `tokio::sync::watch` receiver; `SlotDealer` keeps their `unused_claimants` /
  `extant_permits` / `max_permits` / `close_complete` accounting exactly (including the
  `into_used` double-decrement trap their `Option<Arc<AtomicUsize>>` prevents).
- 2026-12-31 — **`QueryResult::into_components` lives in `temporalio.core`** (their
  `crates/protos/src/protos/mod.rs`); it moves to `temporalio.protos` when that package's
  `sdk_helpers` glue lands.
- 2026-12-31 — **No-op `MetricsContext`** (docs/core-evaluation.md §3 item 9): the dealer exposes
  `extant` / `unused_claimants` / `used_slots` / `released_total` / `used_total`, which is what
  `poll_reservation_cannot_overwrite_a_newer_activity_slot_sample` and
  `poll_reservation_during_release_sees_the_returned_slot` assert on instead of in-memory gauges.
- 2026-12-31 — **Deferred with their subsystems:** sticky queues (`pollers/sticky.rs`,
  `StickyPollerShared`, `StickyTaskPoller`), Nexus, local activities, eager activities,
  `ActivityHeartbeatManager` throttling, activity cancel delivery + local timeouts, worker
  heartbeating / `record_worker_heartbeat`, `respond_legacy_query`, the tuner
  (`tuner.rs`/`resource_based`/`fixed_size`/`slot_provider`), `PollRateLimiter`, `ManagedRun` / run
  cache / eviction, replay, and the `WorkerConfig` fields that belong to them
  (`nonsticky_to_sticky_poll_ratio`, heartbeat intervals, `max_worker_activities_per_second`,
  `fetching_concurrency`, `plugins`, `storage_drivers`, `stream_runtimes`, …).
- 2026-12-31 — **Phase-1 seam change required by step 1:** `temporalio.client.GrpcCaller` is now
  `shareable service` (a fork can only reach shareable services), so `GrpcCaller.Scripted` takes an
  owned `std.sync.Shared<std.sync.Mutex<Script>>` instead of a `view`; its 28 call sites pass
  `state.share()`. All client tests still pass.

## Undocumented drift, documented (2026-12-31, from docs/API-AUDIT.md)

Found in the public-surface audit as divergences with no prior entry — recorded here so the
log is complete; fixes marked → are being landed by the surface-hardening pass.

- 2026-12-31 — module tree flattened: `errors`/`grpc`/`interceptors`/`request_extensions`/
  `schedules`/`worker`/`callback_based` modules collapsed into package-level namespaces
  (Blood nests — restoration is a polish item, not forced by the language).
- 2026-12-31 — `DataConverter`/`PayloadConverter`/`PayloadCodec`/`SerializationContext` seam
  replaced by JSON-only free functions on `std.json`; makes `ClientOptions.data_converter` and
  memo-codec paths structurally unreachable until a converter value type lands.
  **Superseded 2027-01-01** — the seam landed as value types; see §"DataConverter seam".
- 2026-12-31 — failure structs expose public fields instead of ~50 accessor fns (shape
  divergence; accessors being added).
- 2026-12-31 — `WorkflowExecutionDescription` shipped 4/17 accessors + an invented
  `history_length < 0` validation (being restored/removed).
- 2026-12-31 — `UntypedWorkflow`/`UntypedSignal`/`UntypedQuery` placed in `temporalio.client`
  (upstream: `temporalio_common`).
- 2026-12-31 — `MemoField`, `MetadataEntry`/`BinaryMetadataEntry` and `RpcMetadata` public
  fields: our shapes, not theirs.
- 2026-12-31 — `ConnectionOptions` gained five fields not upstream (incl.
  `allow_private_ips = true` DEFAULT — security-relevant deviation, deliberate for dev-server
  h2c, must be called out in submission docs).
- 2026-12-31 — `RetryOptions`: three items widened `pub(crate)`→`pub`;
  `Connection::set_retry_options` renamed; `VERSION`/`client_name` header values hardcoded.
- 2026-12-31 — `NexusOperationFailureError.operation_id` vs upstream `operation_token()`
  (renaming).

## Surface hardening landed (2026-12-31, PR #7) — corrections + new entries

Corrections to entries above:
- `WorkflowExecutionDescription`: the `history_length < 0` validation is NOT invented —
  upstream validates it (`workflow_description_rejects_negative_history_length`); it stays with
  their exact message. All 13 accessors restored; `new` private as upstream.
- `RetryOptions` pub-widening: narrowed back (only `CallType` stays `pub` — core constructs
  `CallControls`); `Script`/`ScriptStep`/`GrpcCaller.Scripted` stay `pub` while core/examples
  build them cross-package — revisit (test-only capability) once both land.
- Failure structs: accessors added on all ten wrappers; nine keep public fields alongside.
- `operation_id`→`operation_token`: DONE — and it was a **wire bug**, not a rename: our port
  read proto field 5 (`operation_id`), upstream reads field 6 (`operation_token`).

New divergences (dated 2026-12-31):
- Description accessors return `""`/`.None`/`.Unspecified` where upstream `expect`s (panics) on
  missing info; `memo()`/`search_attributes()` return raw protos (codec seam deferred); static
  summary/details decode JSON-only.
- `NexusOperationFailureError` keeps our shared `FailureDetail` field (upstream: private
  `failure` + `cause`); wrapper `cause()` returns an owned copy (Blood views can't escape).
- Error texts: where upstream interpolates a `tonic::Status`, `grpc.Status`'s `Show` stands in;
  `Option` interpolations reproduce Rust's `Debug` (`Some("x")`/`None`).
- File placement: `call_bytes`/`call_timeout_ms` + retry tests live in `retry.blood` (upstream
  splits them across `retry.rs`/`grpc.rs`); names/signatures unchanged, core's call site
  unaffected. Driven by Blood's file-scoped `priv`.

## Phase-2 step 3 — history plumbing (2026-12-31, `packages/core`)

Shipped (`blood check` clean, `blood lint packages/core` exits 0, **200 workspace tests pass** —
up from 146 — with 8 gated skips; live acceptance GREEN against `temporal server start-dev`,
h2c 127.0.0.1:7233):

| file | their source |
|---|---|
| `protosext.blood` (334) | `src/protosext/mod.rs` (`ValidPollWFTQResponse`, `TryFrom`, `HistoryEventExt`) + `crates/protos/src/protos/mod.rs` `sdk_helpers` (`is_command_event`, `is_final_wf_execution_event`, `is_wft_closed_event`, `query_to_job`, `start_workflow_from_attribs`, `fix_retry_policy`, `ApiFailure::application_failure`) + `internal_flags.rs` (flag 5) + `workflow_machines.rs` (`str_to_randomness_seed`) |
| `history_update.blood` (1,029) | `src/worker/workflow/history_update.rs` — `HistoryUpdate`, `NextWFT`, `HistoryPaginator`, `NextPageToken`, `NextWFTSeqEndIndex`, `find_end_index_of_next_wft_seq{,_chunked,_unchunked}`, `StreamingHistoryPaginator` |
| `wft_extraction.blood` (303) | `src/worker/workflow/wft_extraction.rs` + the types it carries from `workflow/mod.rs` (`PreparedWFT`, `PermittedWFT`, `CacheMissFetchReq`, `NextPageReq`, `WftFailureKind`, `UnstoredWftFailInfo`, `FailedActivationWFTReport`, `WFTReportStatus`, `handle_activation_failed`) |
| `history_builder.blood` (787) | test support: `replay/history_builder.rs` + `replay/history_info.rs` + 4 `replay/canned_histories.rs` fixtures (the subset the ported assertions need) |
| `workflows.blood` (rewritten poll path) | `src/worker/workflow/mod.rs` `next_workflow_activation` with real extraction → activation |
| tests | `history_update_tests.blood` (424), `history_paginator_tests.blood` (764), `history_unchunked_tests.blood` (336), `wft_extraction_tests.blood` (533), `worker_tests.blood` (+2), `live_tests.blood` (+1) |

- 2026-12-31 — **`HistoryUpdate` uses a cursor, not an owning iterator.** Their
  `events: vec::IntoIter<HistoryEvent>` is consumed by `take_next_wft_sequence`; blood cannot hand
  a borrowed iterator out of a struct and later consume it, so `HistoryUpdate` keeps `events` plus a
  `consumed` cursor (`get_events` / `peek_next_wft_sequence` return copies of the untaken window).
  Every index is absolute, which keeps the arithmetic identical (`ix + 1 < get_events().len()`
  becomes `ix + 1 < events.len()`).
- 2026-12-31 — **`StreamingHistoryPaginator` is `HistoryPaginator.drain_events`.** Their `Stream`
  impl exists for history downloading and is only constructed in tests; the drain pops the queue and
  fetches until a fetch leaves it empty — the same termination condition.
- 2026-12-31 — **`tonic::Status` → `WorkerRpcError`** for `EMPTY_FETCH_ERR` / `EMPTY_TASK_ERR` and
  every page fetch; `dbg_panic!`/`#[cfg(debug_assertions)] assert_contiguous` become a plain
  `NeedFetch` branch and `HistoryUpdate.is_contiguous` (asserted by the tests).
- 2026-12-31 — **The extractor is functions, not a stream.** `extract_new_wft`,
  `extract_full_history` and `extract_next_page` each return one `WFTExtractorOutput`; their
  `stream::select_with_strategy` + `buffer_unordered(max_fetch_concurrency)` (fetch-priority
  ordering) and `HistfetchRC` (which keeps shutdown open while fetches are outstanding — blood's
  structured concurrency already does) are not expressed. `NextPageReq.span` (tracing) is dropped.
- 2026-12-31 — **Protocol messages are carried raw.** Their `TryFrom` runs
  `messages.try_collect()?` (decoding them into `IncomingProtocolMessage`), so an undecodable
  message fails the poll response; decoding needs the update protocol, deferred with updates, so
  `ValidPollWFTQResponse.messages` keeps the wire messages and validation does not reject them.
- 2026-12-31 — **`started_time` stays a `google.protobuf.Timestamp`** (theirs converts to
  `SystemTime` and drops out-of-range values); the activation's `timestamp` is a proto timestamp
  anyway.
- 2026-12-31 — **`validate_wft` moved out of `pollers.blood` into `protosext.blood`** (it is their
  `wft_poller::validate_wft`, i.e. `ValidPollWFTQResponse::try_from`) and returns the validated
  response, failing with a `WftValidationError` whose `message` is their string.
- 2026-12-31 — **Step-1 bug fixed by the port:** an empty poll response (a long-poll timeout) used
  to surface as `PollError::TonicError`; their `new_wft_poller` skips it and keeps polling, which
  is what the poll loop now does.
- 2026-12-31 — **`WorkerClient.duplicate`** (plain-data copy) exists because a `HistoryPaginator`
  owns the client it fetches with and `WorkerClient` is not `Clone`; the `Workflows` layer hands a
  copy to each paginator.
- 2026-12-31 — **`TaskToken` is not `Clone`** and `packages/common` is outside this slice, so
  `wft_extraction.copy_task_token` copies through the public byte view.
- 2026-12-31 — **`str_to_randomness_seed` is `std.crypto.siphash13(0, 0, bytes ++ [0xff])`** —
  exactly their `SipHasher13::new()` + `str::hash`; cross-checked against an independent SipHash-1-3
  implementation (`"run-id"` → `13183365550469184546`) and pinned by a test.
- 2026-12-31 — **The step-3 activation is machines-free.** `build_activation` produces the
  `InitializeWorkflow` job from `WorkflowExecutionStarted` and fills `history_length`,
  `history_size_bytes`, `continue_as_new_suggested`, `suggest_continue_as_new_reasons`,
  `target_worker_deployment_version_changed` and `timestamp` the way the machines would have after
  applying the update; the *other* jobs their machines queue from the rest of the first sequence
  (signals, timers, activities, updates) arrive with step 4, and `is_replaying` is always false
  (no replay machinery). A history with no `WorkflowExecutionStarted` is dropped rather than
  `fatal!`-ed through the machines; a legacy-query task is dropped unanswered (their
  `WftFailureKind::RetryableLegacyQuery`).
- 2026-12-31 — **Measured blood 0.0.28 constraint (native test engine).** A child whose reachable
  code crosses the engine's window fails with `File too large (EFBIG, errno 27)`. Bisected on
  `Workflows.Stub`'s poll loop: (1) moving several fields of a value straight into a closure body,
  (2) binding a `fail`s payload in an arm of the loop and using it after a permit has been moved,
  (3) moving a matched enum payload's fields into a module-level helper *and* building the
  outstanding entry inside a closure. Splitting the loop into module-level helpers made it worse;
  the inline body (their shape) works. Documented in `workflows.blood`'s module docs for step 4.
- 2026-12-31 — **Live multi-page evidence.** The stock dev server serves a 253-event poll response
  inline (no `next_page_token`) and `history.defaultPageSize` / `history.maxPageSize` dynamic-config
  overrides did not change that, so the live test obtains a *real* server page token by asking the
  **client** (not the worker client, which — like theirs — never sends `maximum_page_size`) for a
  20-event first page, then hands that page + token to a `HistoryPaginator` and asserts it walks the
  server's tokens to all 253 events, contiguously. Transcript:
  `poll response inline_history=253 next_page_token_bytes=0` ·
  `server page 1 events=21 next_page_token_bytes=308` ·
  `the paginator walked server tokens to 253 events`.
- 2026-12-31 — `history_builder.blood` is the *smallest* fixture builder that lets their assertions
  port unchanged (docs/core-evaluation.md §2 classifies `replay/` as **D** and `core_tests` as
  "port the assertions, not the harness"): no structural `bail!`s, no local-activity marker details,
  no `accepted_request` payload on update-accepted events, and a fixed original run id so the
  randomness seed a test asserts on is deterministic.

## Phase-2 step 4 — workflow machines (2026-12-31, `packages/core`)

Shipped (`blood check` clean, `blood lint packages/core` exits 0 — 3 pre-existing advisories,
**216 workspace tests pass**, up from 200 — with 8 gated skips; live acceptance GREEN against
`temporal server start-dev`, h2c 127.0.0.1:7233: the worker live test now drives a real task
through the machines and the server records `WorkflowTaskCompleted`; **a hello-world worker is
green in pure Blood** — Blood worker + Blood starter, no Rust worker):

| file | their source |
|---|---|
| `internal_flags.blood` (256) | `src/internal_flags.rs` — `CoreInternalFlags` (`from_u32`/`allows_new_adoption`), `InternalFlags` (`new`, `add_from_complete`, `add_lang_used`, `try_use`, `write_legacy_flags`, `gather_for_wft_complete`, `all_lang`, `all_lang_for_activation`, `last_sdk_version`) + `mod tests` |
| `machines.blood` (350) | `src/worker/workflow/machines/mod.rs` (`Machines`, `TemporalStateMachine`/`WFMachinesAdapter` → explicit dispatch, `HistEventData`, `EventInfo`, `NewMachineWithCommand`) + `machines/workflow_machines.rs` (`MachineResponse`, `WFMachinesError`, `CommandAnnotations`, `CommandID`, `WftAttempt`, `CommandAndMachine`) + `driven_workflow.rs` (`DrivenWorkflow`, `WorkflowStartedInfo`) + `workflow/mod.rs` (`RunBasics`, `OutgoingJob`) |
| `workflow_task_machine.blood` (288) | `machines/workflow_task_machine.rs` (6 states / 5 events / 7 transitions) |
| `complete_workflow_machine.blood` (192) | `machines/complete_workflow_machine.rs` (3/3/3) |
| `fail_workflow_machine.blood` (159) | `machines/fail_workflow_machine.rs` (3/3/3) |
| `workflow_machines.blood` (1,035) | `machines/workflow_machines.rs` — their 2,105-LOC orchestrator (`WorkflowMachines` + the `wm_*` functions) |
| tests | `internal_flags_tests.blood` (133, mirrors their `mod tests` by name), `machines_tests.blood` (260, incl. the `(from,event,to)` coverage drivers), `workflow_machines_tests.blood` (255, mirrors `core_tests/workflow_tasks.rs` by name) |
| wiring | `workflows.blood` (`stub_commands`/`build_activation` removed; `OutstandingWft` carries the run's `WorkflowMachines`; completions run `wm_add_lang_used_flags` → `wm_iterate_machines` → `wm_get_commands` + `wm_metadata_for_wft_complete`), `wft_extraction.blood` + `history_update.blood` (`PreparedWFT.task_queue`), `worker_tests.blood` (capabilities fixture + stale comments), `live_tests.blood` (comment) |

- 2026-12-31 — **The FSMs are hand-rolled** (core-evaluation §5): their `fsm!` proc-macro's
  estimated generated output is ~3.4k LOC for the 16-machine set (≈44 boilerplate + 9/state +
  1/event + 8/transition per machine); each machine here is a `{Name}State`/`{Name}Event` enum, one
  `match (state, event)` in `{name}_on_event`, and a non-generic `Transition { commands, next }`.
  The `(from, event, to)` tables are `pub const` string triples (`CoveredTransition`) exercised
  row by row — both directions (table→machine and machine→table) — by the per-machine
  `*_apply` coverage tests; their `transition_coverage` reporter is test-only and driven by
  string `Display`, so our tables are strings too.
- 2026-12-31 — **`enum_dispatch` + blanket impls become explicit `match`.** Blood forbids blanket
  impls, so `machines_handle_event`, `machines_handle_command`, `machines_is_final_state`,
  `machines_name` and `machines_was_cancelled_before_sent` are each one explicit `match` over the
  `Machines` enum.
- 2026-12-31 — **The arena is `std.Map<i64, Machines>` + a monotonic `next_machine_id`.** Their
  `SlotMap<MachineKey, Machines>` / `SparseSecondaryMap` / `HashMap`s collapse to one map; a
  `MachineKey` is an `i64`. `machine`/`machine_mut` (their `&Machines`/`&mut Machines`, with
  `.expect("Machine must exist")`) become `wm_machine` (a clone) + read-back-and-`insert`, because
  Blood mutates through `mut` params and a `Map` hands out clones. A missing key is treated as
  non-final in `wm_get_commands` (the command rides) rather than panicking.
- 2026-12-31 — **`&mut self` methods are `mut`-param functions.** `wm_foo(mut wfm, ..)` mutates
  `wfm` in place (verified to propagate to the caller), so the orchestrator is threaded through
  call sites rather than borrowed; same for the machines (`workflow_task_on_event(mut m, ev)`).
- 2026-12-31 — **`SystemTime` stays `google.protobuf.Timestamp`** (the step-3 divergence,
  extended): `WftAttempt` and `MachineResponse::TriggerWFTaskStarted` carry proto timestamps;
  `add_terminal_command` has no clock, so `workflow_end_time` is set from `current_wf_time` (it is
  only `is_some`-checked by `workflow_is_finished`, whose consumer is the deferred metrics).
- 2026-12-31 — **`CORE_RELEASE_LINE` is pinned, not read from the package version.** Theirs is
  `env!("CARGO_PKG_VERSION_*")` (sdk-core 0.13.0 → `(0, 13)`); Blood has no package-version macro,
  so the same pair is a `pub const` with a test pinning it.
- 2026-12-31 — **`InternalFlagsRef` (`Rc<RefCell<InternalFlags>>`) is a plain field.** The
  orchestrator holds `observed_internal_flags` as a field; the activity machine's flag-ref sharing
  (their `InternalFlagsRef` handed to the local-activity machinery) is an M4c concern.
- 2026-12-31 — **The complete/fail machines are up-shifted into M4a.** The phase brief had
  `complete_workflow` + `fail_workflow` in M4b, but the hello-world completion path
  (`InitializeWorkflow` → lang emits `CompleteWorkflowExecution` → server command) needs them from
  day one, and the orchestrator's `handle_driven_results` Complete/Fail arms are live in the first
  wiring. M4b is now timer-only.
- 2026-12-31 — **Deferred orchestrator arms fall through to a nondeterminism error.** Local
  activities (`LocalActivityData`), patch markers (`encountered_patch_markers`), update/protocol
  messages (`message_outbox`), sticky/deployment and metrics (`ActivationOrder`/`MetricsContext`),
  and the matching arms of `apply_next_wft_from_history` / `handle_driven_results` /
  `process_machine_responses`: each is marked in the source and returns `nondeterminism(...)`
  rather than being silently dropped. The timer machine (M4b) and the activity machine + worker
  wiring (M4c) complete the set; until then their `WFCommand`s fail with a nondeterminism error.
- 2026-12-31 — **A `Failed` activation completion sends no commands.** Their `failed_completion`
  reports a WFT failure (`WftFailureKind` → `RespondWorkflowTaskFailed`); here `Failed`/`.None`
  status → `[]` commands and WFT-failure reporting rides with the M4c worker-level failure wiring.
  Successful completions mirror their `_process_completion` order exactly: `add_lang_used_flags` →
  commands through `wf_command` → `iterate_machines` → `get_commands` (which writes legacy flags
  first, then filters out final-state machines — a parity port of their `get_commands`).
- 2026-12-31 — **`wm_get_wf_activation`'s all-query simplification.** Their `get_wf_activation`
  computes `all_query` = every job is a `QueryWorkflow`; no M4a machine emits a query job, so
  `jobs.len() == 0` is exactly right for this slice (an empty list is vacuously all-query, a
  non-empty one never is). Query jobs arrive with the update machinery.
- 2026-12-31 — **`RunBasics.capabilities` is `std.Option<GetSystemInfoResponse_Capabilities>`.**
  Theirs is a non-optional `Capabilities` defaulted at the worker wiring
  (`client.capabilities().unwrap_or_default()`); our `Connection.capabilities` is optional until a
  `get_system_info` has run, so the field stays optional and is *stored but unconsumed* in M4a
  (their `server_capabilities` feeds the deferred sticky/deployment + server-info machinery). The
  scripted worker fixture sets `sdk_metadata: true` to stand in for a server that supports
  `sdk_metadata`; the `RunBasics.history` dummy matches their `RunCache` → `ManagedRun::new`
  bootstrap (the real polled history arrives via `new_work_from_server`).

## Phase-2 step 4, M4b — the timer machine (2026-12-31, `packages/core`)

Shipped (`blood check` clean, `blood lint packages/core` exits 0 — the same 3 pre-existing
advisories, **227 workspace tests pass**, up from 216 — with 8 gated skips; live acceptance GREEN
against `temporal server start-dev`, h2c 127.0.0.1:7233):

| file | their source |
|---|---|
| `timer_machine.blood` (388, new) | `machines/timer_state_machine.rs` — the `fsm!` block (7 states / 7 events / 11 transitions), `TimerMachineCommand`, `SharedState`, `new_timer` / `new_scheduled` / `cancel` / `was_cancelled_before_sent_to_server`, both `TryFrom` conversions, `adapt_response`, and the `cancels_ignored_terminal` unit test |
| `machines.blood` | the `Machines::Timer` variant + its five dispatch arms; `TIMER_TRANSITIONS`; `annotations_override_with` (their `CommandAnnotations::override_with`, worker/workflow/mod.rs) |
| `workflow_machines.blood` | the `AddTimer`/`CancelTimer` arms of `handle_driven_results` (+ the `cancel_machine!` port, `wm_cancel_timer`); the `canceled_before_sent` loop in `handle_command_event`; the `commands.retain` in `prepare_commands`; `wf_prepare_to_ship_activation` + `wf_job_variant_ordinal` (their `prepare_to_ship_activation`, worker/workflow/mod.rs) |
| `history_builder.blood` | `add_timer_canceled`, `canned_cancel_timer`, `canned_parallel_timer` (their inline `TimerCanceledEventAttributes` + `canned_histories::cancel_timer` / `parallel_timer`) |
| `workflows.blood` | the Stub's poll loop ships sorted activations (their Workflows-stream call site) |
| tests | `machines_tests.blood` (+7: timer coverage, `cancels_ignored_terminal`, the constructor / cancel / adapt / conversion / override ports), `workflow_machines_tests.blood` (+4: `single_timer`, `timer_cancel`, `cancel_timer_before_sent_wf_bridge`, `parallel_timer_test_across_wf_bridge`; the reset + fail tests upgraded to their full histories) |

- 2026-12-31 — **`prepare_to_ship_activation` lives with the orchestrator, not the Stub.** Their
  job sort (`UpdateRandomSeed` before `FireTimer`, queries last, evictions last; *stable*, so equal
  ordinals keep queue order — the parallel-timer test depends on it) is called by the Workflows
  stream right before shipping. The port is `wf_prepare_to_ship_activation` in
  `workflow_machines.blood` (next to `wm_get_wf_activation`, whose jobs it orders) and
  `Workflows.Stub`'s poll loop calls it; the orchestrator tests call it explicitly after
  `wm_get_wf_activation` because they play both roles. Their `dbg_panic!` on a query mixed with
  non-query jobs is a `dbg`.
- 2026-12-31 — **The timer machine's `is_final_state` is always false.** Their macro's rule is "a
  state with no outgoing transitions"; every timer state has one (`Canceled`/`Fired` self-loop on
  `Cancel` — "ignore any spurious cancellations after resolution"), so no timer state is final and
  the machine never leaves the arena.
- 2026-12-31 — **`u32::to_string` is string interpolation** (`timer_id_of_seq`): their
  `From<StartTimer> for command::Attributes` and `on_timer_fired` compare `seq.to_string()`
  against the event's `timer_id`.
- 2026-12-31 — **Their `panic!("Invalid cancel event response …")` in `TimerMachine::cancel` is a
  `fatal`** (unreachable: only `IssueCancelCmd` or no response can come out of a `Cancel`), and the
  function is named `timer_machine_cancel` so the parity test name `timer_cancel` stays free
  (test names collide with same-namespace functions).
- 2026-12-31 — **`timer_on_event` takes a `mut` machine** because their shared `on_cancel` writes
  `SharedState.cancelled_before_sent` (their `dat: &mut SharedState`).
- 2026-12-31 — **The cancelled-before-sent machinery is now live** (it was dead code in M4a — no
  machine reported the flag): the timer is the first cancellable machine. `prepare_commands`
  retains it (ripping prepared commands out when their machine was cancelled since) and
  `handle_command_event` loops past it (dropping the command and feeding the next one), exactly as
  their `retain` + `loop`/`break command` do. `cancel_timer_before_sent_wf_bridge` is the leg that
  exercises the drop.
- 2026-12-31 — **The M4a reset/fail tests are upgraded to their full histories.**
  `workflow_update_random_seed_on_workflow_reset` now runs on
  `workflow_fails_with_reset_after_timer` (a timer fires, then the task resets) and asserts the
  shipped order `[UpdateRandomSeed, FireTimer]` — which only the job sort explains; the
  chunking-disable flag trick it needed in M4a is gone. `workflow_machines_fail_emits_the_fail_command`
  becomes the full `simple_timer_fail_wf_execution`.

## Phase-2 step 4, M4c — the activity machine, worker wiring, hello-world mini-runner (2026-12-31, `packages/core`)

Shipped (`blood check` clean, `blood lint packages/core` exits 0 — the same 3 pre-existing
advisories, **236 workspace tests pass**, up from 227 — 7 activity machine tests + 2 orchestrator
tests, plus the live mini-runner which is gated; **242 under `TEMPORAL_LIVE=1`**, the remaining
skips being the Rust-worker interop gates; live acceptance GREEN against `temporal server
start-dev`, h2c 127.0.0.1:7233):

| file | their source |
|---|---|
| `activity_machine.blood` (926, new) | `machines/activity_state_machine.rs` — the `fsm!` block (12 states / 12 events / 29 transitions), `ActivityMachineCommand`, `SharedState` (+ the plain `internal_flags` field), `new` / `new_scheduled` / `cancel` / `was_cancelled_before_sent_to_server`, `schedule_activity_cmd_to_api`, both `TryFrom` conversions (`activity_convert_payloads`), `adapt_response`, the `notify_if_not_already_cancelled` / `create_cancelation_resolve` helpers, `new_failure` / `new_timeout_failure` / `new_cancel_failure`, and the three unit tests (`cancels_ignored_terminal`, `cancel_in_schedule_command_created_for_abandon`, `late_events_after_cancellation`) |
| `machines.blood` | the `Machines::Activity` variant + its five dispatch arms; `ACTIVITY_TRANSITIONS` (29 rows) |
| `workflow_machines.blood` | the `.ScheduleActivity` / `.RequestCancelActivity` arms of `wm_handle_driven_results` (+ the `cancel_machine!` port, `wm_cancel_activity`); `wf_determine_use_compatible_flag` |
| `history_builder.blood` | `add_activity_task_failed`; `add_activity_task_completed`'s result fixed to one empty payload (their canned passes `Default::default()`, which `convert_payloads` requires); `canned_single_activity` / `canned_single_failed_activity` (their `canned_histories::single_activity` / `single_failed_activity`) |
| `workflows.blood` | **run retention**: `WorkflowsState.retained`; the `.NewWFT` arm reuses a retained run's machines instead of `wm_new`; `activation_completed` clones before `wm_metadata_for_wft_complete(move wfm)` consumes it and retains when `!wm_workflow_is_finished`; `shutdown` drains; the `retained_workflows()` counter |
| `hello_world_live_tests.blood` (268, new) | the mini-runner — hello-world end to end in pure Blood: starter → WFT #1 (`InitializeWorkflow` → `ScheduleActivity`) → activity task (`"Temporal"` → `"Hello, Temporal!"`) → WFT #2 (**via the retained machines** → `[ResolveActivity]`) → `CompleteWorkflowExecution` → `get_result` |
| tests | `machines_tests.blood` (+7: the 29-row coverage driver, the three unit-test ports by name, the constructor / cancel-command / adapt ports), `workflow_machines_tests.blood` (+2: `single_activity_completion` + its `*_activity_failure` case) |

- 2026-12-31 — **The activity machine's `is_final_state` is `Completed` / `Failed` / `TimedOut`
  only.** Their macro rule is "a state with no outgoing transitions"; `Canceled` self-loops on all
  four late outcomes (the server keeps recording abandoned / late-cancelled activities), so it is
  not final and the machine stays in the arena — `activity_cancels_ignored_terminal` is that leg.
- 2026-12-31 — **`InternalFlagsRef` is a plain field, now live** (the M4a divergence said "an M4c
  concern"): the activity machine carries `internal_flags` as a field, and the orchestrator clones
  its `observed_internal_flags` into each activity machine at `AddActivity` time — exactly as their
  `AddActivity` arm clones `observed_internal_flags` into the `InternalFlagsRef`. The id/type
  determinism check (`IdAndTypeDeterminismChecks`, adopted when the scheduled event is the last in
  history) runs for real: `activity_machine_transition_coverage`'s checked-machine leg asserts the
  mismatched id / type `Err`s leave the state alone.
- 2026-12-31 — **`ActivityCancellationType` / `VersioningIntent` carry `Unknown(i32)`** (blood-only
  variants; their prost enums have exactly the named variants, so their matches are exhaustive).
  Every three-arm match falls through to the `TryCancel` / `Unspecified` behavior — where their
  `try_from(...).unwrap_or(TryCancel)` lands.
- 2026-12-31 — **The machine-internal error-message details** (file header of
  `activity_machine.blood`): `identity: Option<String>` is a plain `str` (their
  `identity.unwrap_or_default()` collapses both call shapes); the `{attrs:?}` / `{event_info:?}`
  debug payloads are dropped (no `Debug` for generated protos); their `panic!("Invalid cancel event
  response …")` is a `fatal` (unreachable) and `on_canceled`'s Abandon-branch `dbg_panic!` is a
  `dbg`; `schedule_activity_cmd_to_api`'s `header: Some(s.headers.into())` becomes the explicit
  `activity_headers_to_header_fields` mapping.
- 2026-12-31 — **Run retention replaces the run cache.** Their `RunCache` (`max_cached_workflows >
  0`, LRU eviction, `RemoveFromCache` jobs, sticky queues) is deferred; the harness's stand-in is
  `WorkflowsState.retained`: a completed-but-unfinished run's `WorkflowMachines` wait by run id
  (holding **no permit** — the task's permit is released like their `ManagedRun` entry's), the next
  WFT sequence for that run applies onto them, and `shutdown` drains them. `cached_workflows()`
  stays 0 (their field is the cache's, not retention's); `retained_workflows()` is the new counter.
- 2026-12-31 — **The multi-sequence replay loop is deferred.** Their
  `ManagedRun::apply_next_task_if_ready` (managed_run.rs:1693) loops `get_next_activation` until
  the machines need a fetch; here the happy path delivers one WFT sequence per poll (the Stub
  returns after one activation), which the two-WFT hello-world flow exercises end to end.
- 2026-12-31 — **The mini-runner's lang side fills what their `execute_activity` fills**:
  `activity_id = seq.to_string()` and the task queue from the worker (`if opts.task_queue.is_none()`),
  because the server rejects `ScheduleActivityTaskCommandAttributes` with an empty task queue name
  (`BadScheduleActivityAttributes: missing task queue name`). Their typed macro does the same in
  `ActivityOptions::into_command`.
- 2026-12-31 — **The second activation's `is_replaying` is `false`, by their own rule.** Replay
  starts `true` (the server's `previous_started_event_id = 3`), but `apply_next_wft_from_history`'s
  replaying rule ends it on the sequence's `ActivityTaskStarted` — a fresh non-command event on the
  final WFT (`has_final_event`, `eid > previous_wft_started_id`). The mini-runner asserts the
  polarity; the orchestrator's `single_activity_completion` exercises the same shape offline.

### M5a — core gaps (commits dd9836c, 1ac0a72, and the acceptance commit)

- 2026-12-31 — **The multi-sequence replay loop lands** (supersedes the "deferred" entry above).
  `wm_apply_next_task_if_ready` / `wm_add_history_page` port their `apply_next_task_if_ready` /
  `add_history_page` (managed_run.rs): a completion applies the next unapplied WFT sequence from
  the run's SAME buffered history, looping while replay continues. `WorkflowsState.pending` queues
  the activations a completion produces (their WFStream: "completions can return more than one
  activation"); `next_workflow_activation` ships them before any new poll, the run's task stays
  outstanding with the same token, and `shutdown` drains them. The `should_respond` gate
  (`!activation_needed && !replaying && !have_seen_terminal_event`) completes the WFT exactly once,
  when caught up. The `Autocomplete` arm fetches the next page **inline** via the task's paginator
  — their `fetched_page_completion` fetches it out of band on the stream; here the completion call
  IS the stream, so the paginator is right there.
- 2026-12-31 — **The NDE→fail-workflow shortcut is deferred.** Their `should_fail_workflow`
  (managed_run.rs:712): when `workflow_failure_errors` / `workflow_types_to_failure_errors`
  contains `Nondeterminism`, a first-attempt `.NonDeterministicError` completion becomes a
  `FailWorkflow` command instead of a WFT failure report. Both config keys are absent (deferred
  with the config surface), so the harness always takes the report path — their
  `fail_wft_then_recover` shape. The machine error still maps `Nondeterminism →
  WorkflowTaskFailedCause::NonDeterministicError`.
  **SUPERSEDED 2027-01-02** — both config keys are now **ported**: `workflow_failure_errors`
  and `workflow_types_to_failure_errors` are on core `WorkerConfig`
  (`packages/core/worker.blood:197` / `:200`), copied onto `WorkflowsState`
  (`packages/core/workflows.blood:258` / `:260`), on the SDK worker
  (`packages/sdk/worker.blood:94`) and on the replayer
  (`packages/sdk/workflow_replayer.blood:163` / `:165`), with the **convert arm** landed in
  `failed_completion` (`packages/core/workflows.blood:3547-3569`). See §"`workflow_failure_errors`
  — the set, not the bool".
- 2026-12-31 — **`failed_wft_started_ids` eviction drops an arbitrary id.** Their BTreeSet
  `pop_first` removes the SMALLEST id when the set exceeds `MAX_FAILED_WFTS`; blood's `std.Set`
  has no ordered pop, so `wm_note_failed_wft` drops `items[0]` — the first item the set hands
  out. (Noted in the code at `workflow_machines.blood`.)
- 2026-12-31 — **`FailedActivationWFTReport.kind` is always `.Task`.** Their
  `WftFailureKind::RetryableLegacyQuery` leg rides with the deferred query machinery.
- 2026-12-31 — **`PollOutcome` is a named struct; their `poll_result` returns the tuple
  `(bool, Option<Duration>)`.** A named pair reads better in a service signature. Their
  `poll_result(&TaskPollerResult<T>)` takes ONE Result argument; the harness splits the legs at
  the call site (`poll_result(empty, delta, err)`) because blood's error leg is not the success
  type — their `TaskPollerResult` wraps both.
- 2026-12-31 — **The short-circuit marker rides out of band.** Their `tonic::Status` carries the
  `ERROR_RETURNED_DUE_TO_SHORT_CIRCUIT` metadata marker; blood's `grpc.Status`
  (`{code, message, details_bin}`) has no mutable metadata. So `WorkerRpcError.short_circuited`
  (set from `CallFailure.short_circuited` in `from_call`) rides into `PollFailure.short_circuited`,
  and the poll steps hand the scaler a `PollErrInfo {code, short_circuited}` — the status itself
  rides the sink path, the scaler only sees the two markers it needs.
- 2026-12-31 — **`PollBackoff` replaces backon's `ExponentialBuilder`.** A plain copyable struct
  whose `next()` replicates the growth arithmetic (returns the current delay, then multiplies by
  the factor, capped at `max_delay_ns` — the same as backon's `without_max_times` schedule and
  the client's `JitteredBackoff.next_backoff`). Constants are identical: TASK 200ms/2.0/10s,
  THROTTLE 1s/2.0/10s, PERSISTENT-WARN 60s/2.0/15min; jitter goes through the same shared
  `temporalio.client.jittered(d, 0.2)` helper their poll_buffer imports (not backon's
  `with_jitter` — same reason: the symmetric +/- factor behavior). Backoff consumption is a
  faithful port: raced against `Shutdown.wait()` BEFORE `release_active` (their
  "apply backoff BEFORE dropping active_guard") — sleep wins → the response is dropped (their
  spawned task's `return`; the harness's loop keeps spawning); shutdown wins → fall through to
  the drop + send.
- 2026-12-31 — **`transient_error_keeps_target` adapts their concurrent pool to the harness's
  sequential poller.** Their test runs four concurrent polls against a paused clock (the fourth
  errors, then a replacement starts within the backoff settle window); the harness's one
  sequential loop asserts the two properties that survive: the target stays (only
  `ResourceExhausted` scales down, never `Cancelled` / `DeadlineExceeded`) and the errored poll
  is replaced (under the backoff, not hot).
- 2026-12-31 — **The acceptance test's predecessor is a raw sequential client** (their mock
  worker's shape). A full-stack predecessor would fork a background WFT poller that dispatches the
  next WFT into a buffer nothing drains — the server times that WFT out and reschedules, so the
  restarted worker's history would carry a stale `WorkflowTaskTimedOut` (observed: a third
  `WorkflowTaskScheduled`). The sequential predecessor keeps the history pristine; the hello-world
  mini-runner covers the full-stack WFT #1. The scratch probe (`scratch_probe_tests.blood`) is
  deleted with this commit — the acceptance test proves the restarted-worker shape through the
  full stack.

## Phase-2 step 5, M5b-1 — the signal-external machine (2026-12-31, `packages/core`)

First of the three EXTERNAL-RESOLVE machines (signal_external → cancel_external → child_workflow;
each its own commit on `phase2-step5-external-resolve-machines`). Shipped (`blood check` clean,
`blood lint` 0 new findings — 129 total, the pre-existing advisories unchanged — **250 workspace
tests pass**, up from 244 — with 10 gated skips):

| file | their source |
|---|---|
| `signal_external_machine.blood` (new) | `machines/signal_external_state_machine.rs` — the `fsm!` block (6 states / 6 events / 10 transitions), `SignalExternalCommand`, `SharedState`, `new_external_signal`, `cancel` / `was_cancelled_before_sent_to_server`, both `TryFrom` conversions, `adapt_response`, and the `cancels_ignored_after_signal_failure` unit test |
| `machines.blood` | the `Machines::SignalExternal` variant + its five dispatch arms; `SIGNAL_EXTERNAL_TRANSITIONS`; `RunBasics.r#namespace` |
| `workflow_machines.blood` | the `SignalExternalWorkflowExecution` / `CancelSignalWorkflow` arms of `handle_driven_results` (+ the `cancel_machine!` port, `wm_cancel_signal_external` — their macro passes *no* annotations to this cancel); `WorkflowMachines.r#namespace`; the two `get_initial_command_event_id` arms (`SignalExternalWorkflowExecutionFailed` / `ExternalWorkflowExecutionSignaled` → `initiated_event_id`) |
| `worker_client.blood` / `workflows.blood` | `WorkerClient.namespace` + the run's `RunBasics.r#namespace` wiring (their `RunBasics.worker_config.namespace`) |
| `history_builder.blood` | `add_signal_wf` / `add_external_signal_completed` / `add_external_signal_failed` (their `replay/history_builder.rs`) |
| tests | `machines_tests.blood` (+4: coverage, `cancels_ignored_after_signal_failure`, the constructor / cancel ports), `workflow_machines_tests.blood` (+2: `sends_signal` (both rstest cases), `cancels_before_sending` — their `integ_tests/workflow_tests/signals.rs` canned tests, ported by name onto the canned-history pattern) |

- 2026-12-31 — **The `fsm!` block is hand-rolled** (core-evaluation §5, as for the timer): a
  `SignalExternalState` / `SignalExternalEvent` enum, one `match (state, event)` in
  `signal_external_on_event`, a non-generic `SignalExternalTransition`, and the
  `SIGNAL_EXTERNAL_TRANSITIONS` const table.
- 2026-12-31 — **`is_final_state` is always false** — their macro's rule is "a state with no
  outgoing transitions"; `Cancelled` / `Signaled` / `Failed` self-loop on `Cancel` ("ignore any
  spurious cancellations after resolution"), so no signal-external state is final.
- 2026-12-31 — **`f.to_string()` (the `ApplicationFailureInfo.type`) is an explicit name
  function** (`signal_external_failed_cause_name`): prost's generated `Display` writes the variant
  name; Blood's generated enums carry `Unknown(i32)`, which renders as `Unknown(${n})` — the one
  case their exhaustive prost match cannot produce.
- 2026-12-31 — **Their two `panic!`s are `fatal`s** (both unreachable: only `Signaled` / `Failed`
  come out of a non-cancel transition, and only `Cancelled` or nothing out of a `Cancel`).
- 2026-12-31 — **`attrs.args.into_payloads()` is `None` on empty args** (their `IntoPayloadsExt`),
  and the `header` is `None` when the headers vec is empty — both ported explicitly
  (`signal_external_args_to_payloads` / `signal_external_headers_to_header`).
- 2026-12-31 — **The machine's value types are `@derive(Copy)`** (state was already, and
  `SignalExternalEvent` / `SignalExternalCommand` / `SignalExternalSharedState` /
  `SignalExternalMachine` follow): every payload is a Copy enum, and `blood lint`'s
  `unmarked_copy` advice demands the marker. The timer / activity equivalents are *not* Copy
  (their shared states carry attrs structs) — a Blood-only difference, no behavioral one.
- 2026-12-31 — **`RunBasics` / `WorkflowMachines` carry a flat `r#namespace` field** instead of
  their `Arc<WorkerConfig>`: the only consumer in this slice is `new_external_signal(attrs,
  &self.worker_config.namespace)` (a `ChildWorkflowId`-targeted command signals a child *by id* in
  the worker's namespace). The worker's namespace reaches `RunBasics` via the new
  `WorkerClient.namespace` accessor; the harness wiring uses "default" (their `MockPollCfg` /
  `CoreWfStarter` workers run in the default namespace).
- 2026-12-31 — **`signal_external_on_event` keeps the `mut`-machine signature** of the timer /
  activity machines even though no arm writes the shared state (it holds only `seq`) — the house
  pattern for `on_event` wins over the micro-optimization.
- 2026-12-31 — **The `sends_signal` / `cancels_before_sending` canned tests are ported as
  orchestrator tests** (CLONE-MAP convention: assertions, not the mock-worker harness). Their
  `MockPollCfg` + `ActivationAssertionsInterceptor` legs become `wm_new_work_from_server` +
  `wm_iterate_machines` + `wm_get_wf_activation` / `wm_get_commands` over the same canned
  histories; the `user_metadata` summary assertion rides `proto_command`'s
  `annotations.metadata → user_metadata`.

## Phase-2 step 5, M5b-1 — the cancel-external machine (2026-12-31, `packages/core`)

Second EXTERNAL-RESOLVE machine. Shipped (`blood check` clean, `blood lint` 0 new findings — 129
total — **254 workspace tests pass**, up from 250 — with 10 gated skips):

| file | their source |
|---|---|
| `cancel_external_machine.blood` (new) | `machines/cancel_external_state_machine.rs` — the `fsm!` block (5 states / 5 events / 5 transitions), `CancelExternalCommand`, `SharedState`, `new_external_cancel`, both `TryFrom` conversions, `adapt_response` |
| `machines.blood` | the `Machines::CancelExternal` variant + its five dispatch arms (the `was_cancelled_before_sent` arm is `false` — their match has no arm for it, `_ => false`); `CANCEL_EXTERNAL_TRANSITIONS` |
| `workflow_machines.blood` | the `RequestCancelExternalWorkflowExecution` arm of `handle_driven_results` (target required — `fatal!` when unset — and the reason composed from *this* run's id: `"Cancel requested by workflow with run id {run_id} with reason: {reason}"`); the two `get_initial_command_event_id` arms (`RequestCancelExternalWorkflowExecutionFailed` / `ExternalWorkflowExecutionCancelRequested` → `initiated_event_id`) |
| `history_builder.blood` | `add_cancel_external_wf` / `add_cancel_external_wf_completed` / `add_cancel_external_wf_failed` / `add_workflow_execution_failed` (their `replay/history_builder.rs`) |
| tests | `machines_tests.blood` (+3: coverage incl. the two final states, the constructor port, the adapt port's both legs), `workflow_machines_tests.blood` (+1: `sends_cancel_canned` (both rstest cases) — their canned test ported by name) |

- 2026-12-31 — **The `fsm!` block is hand-rolled** (core-evaluation §5): a `CancelExternalState` /
  `CancelExternalEvent` enum, one `match (state, event)` in `cancel_external_on_event`, a
  non-generic `CancelExternalTransition`, and the `CANCEL_EXTERNAL_TRANSITIONS` const table.
- 2026-12-31 — **`is_final_state` is real here** — the first machine of the slice whose states *are*
  final: `CancelRequested` and `RequestCancelFailed` have no outgoing transitions (their macro's
  rule), so the machine leaves the arena once the target answers. (The signal-external machine's
  states all self-loop and are never final.)
- 2026-12-31 — **`f.to_string()` is an explicit name function** (`cancel_external_failed_cause_name`),
  and their exhaustive reason match (`Unspecified` → "unknown", the two NotFound causes →
  "not found") has no arm for Blood's `Unknown(i32)` — it lands with `Unspecified`'s "unknown".
- 2026-12-31 — **Their typo'd fatal is kept verbatim**: "Cancelworkflow failed attributes were
  unset" (no space, lowercase w) — `cancel_external_event_from_history`.
- 2026-12-31 — **No cancel method, no before-sent flag.** Their `cancel_machine!` macro is never
  invoked for this machine (lang cancels the *command*, and the orchestrator's
  `prepare_commands` / `handle_command_event` drop it — the same machinery the timer introduced);
  `machines_was_cancelled_before_sent` reports `false`, matching their `_ => false` arm.
- 2026-12-31 — **The reason is composed by the orchestrator, not the machine**: their
  `handle_driven_results` formats `"Cancel requested by workflow with run id {} with reason: {}"`
  from `self.run_id` (the *parent's* run id — the target's run id rides the command attributes
  untouched) + lang's reason. The port asserts the composed string in `sends_cancel_canned`
  (their canned test asserts only the command type; the composition is the one orchestrator line
  this machine owns).
- 2026-12-31 — **The machine's value types are `@derive(Copy)`** (lint's `unmarked_copy` advice;
  every payload is a Copy enum) — a Blood-only difference, no behavioral one.
- 2026-12-31 — **Their canned test has no unit-test counterpart**, so the machine-level ports are
  the coverage driver (asserting the two final states) + the constructor port + an adapt port of
  both resolve legs — the timer / activity convention for machines without unit tests. Their
  `add_workflow_execution_failed` (the `fails` case ends on WFEF, not WEC) joins the builder.

## Phase-2 step 5, M5b-1 — the child-workflow machine (2026-12-31, `packages/core`)

Third and largest EXTERNAL-RESOLVE machine. Shipped (`blood check` clean, `blood lint` 0 new
findings — 129 total — **263 workspace tests pass**, up from 254 — with 10 gated skips):

| file | their source |
|---|---|
| `child_workflow_machine.blood` (new, 1258 LOC) | `machines/child_workflow_state_machine.rs` — the `fsm!` block (10 states / 15 events / 52 transitions), `ChildWorkflowCommand`, `ChildWorkflowInitiatedData`, `ChildWorkflowExecutionStartedEvent`, the `Cancelled` state's payload + its five late-outcome handlers, `SharedState`, `new_scheduled` / `cancel` / `was_cancelled_before_sent_to_server`, both `TryFrom` conversions, `adapt_response`, `failure_info_from_state` / `cancellation_failure` / `resolve_cancelled_msg` / `convert_payloads`, `start_child_workflow_cmd_to_api`, and its six unit tests |
| `machines.blood` | the `Machines::ChildWorkflow` variant + its five dispatch arms; `machines_was_cancelled_before_sent` gains a real arm (their `mod.rs` routes it to the machine — unlike cancel-external's `_ => false`); `CHILD_WORKFLOW_TRANSITIONS` (52 rows) |
| `workflow_machines.blood` | the `AddChildWorkflow` / `CancelChild` arms of `handle_driven_results` (the former clones `observed_internal_flags` into `new_scheduled` + `determine_use_compatible_flag`; the latter is their `cancel_machine!` with `reason` + `annotations` + `replaying`); `wm_cancel_child_workflow`; the seven child arms of `get_initial_command_event_id` (StartChildWorkflowExecutionFailed / ChildWorkflowExecutionStarted/Completed/Failed/Canceled/TimedOut/Terminated → `initiated_event_id`) |
| `history_builder.blood` | `add_start_child_wf_initiated` / `add_child_wf_started` / `add_child_wf_completed` (their `core_tests/child_workflows.rs` builds these inline via `t.add(...)`) + `add_cancel_requested` (their builder's helper — `WorkflowExecutionCancelRequestedEventAttributes::default()`) |
| tests | `machines_tests.blood` (+7: the 52-row coverage driver split into two legs, the six unit tests ported by name), `workflow_machines_tests.blood` (+2: `child_cancel_wait_requested_resolves_on_acknowledgment` — all six rstest cases — and `child_cancel_wait_requested_acknowledged_before_start`) |

- 2026-12-31 — **The `fsm!` block is hand-rolled** (core-evaluation §5): a `ChildWorkflowState` /
  `ChildWorkflowEvent` enum, one `match (state, event)` in `child_on_event`, a non-generic
  `ChildWorkflowTransition`, and the `CHILD_WORKFLOW_TRANSITIONS` const table. Their four
  **dual-destination rows** (the same `(from, event)` pair with two `-->` destinations —
  `StartEventRecorded`/`Started` × `Cancel` / `ExternalWorkflowExecutionCancelRequested`) are two
  table rows each, but a single `match` arm decides the destination at runtime (by
  `resolves_immediately_on_cancel` / `resolve_on_cancel_request`); the coverage driver reaches both
  legs of each pair with different cancellation types / `resolve_on_cancel_request` values, so all
  52 rows are exercised.
- 2026-12-31 — **`Cancelled`'s payload is a state variant** (`Cancelled { seen_cancelled_event: bool
  }`) — the slice's second payload-bearing state (after complete-workflow's `Created { attribs }`),
  and the first payload-state enum that is `@derive(Copy)` (the payload is a `bool`; their
  `Cancelled` struct collapses into the variant). `ChildWorkflowState` is Copy like the activity /
  timer state enums; the machine is not (its shared state holds strings, an `InternalFlags` and
  `CommandAnnotations`).
- 2026-12-31 — **`InternalFlagsRef` is a plain field — plus a refresh at the cancel call site.**
  Their `Rc<RefCell<InternalFlags>>` is *one shared object* between the orchestrator and its
  machines, so a machine's `cancel` sees flags the orchestrator observed mid-run (the
  `ChildWorkflowCancelOnRequest` adoption). Here the machine owns a copy taken at creation, so
  `wm_cancel_child_workflow` refreshes it from `observed_internal_flags` before calling
  `child_workflow_machine_cancel` — the one point after creation where their `cancel` reads the
  flags. A machine's own adoption writes (`core_since_last_complete`) are lost in the refresh;
  nothing diverges because `can_write_sdk_metadata` is false in every canned test and the
  orchestrator's copy is the one that feeds WFT completion.
- 2026-12-31 — **Their `panic!`s are `fatal`s** (`cancel`'s `dbg_panic!` +
  `panic!("Invalid cancel event response {x:?}")` — unreachable: only `StartCancel` /
  `IssueCancelAfterStarted` come out of a `Cancel` event, and a resolved state produces no
  commands; the Debug payload has no Blood counterpart).
- 2026-12-31 — **The api→lang `StartChildWorkflowExecutionFailedCause` mapping** (their
  `adapt_response`'s exhaustive prost match) carries Blood's `Unknown(i32)` through as
  `Unknown(i32)` — the one case their match cannot produce.
- 2026-12-31 — **`coresdk.child_workflow.ParentClosePolicy` ≠ `temporal.api.enums.v1.ParentClosePolicy`**
  — their coresdk proto reuses the API enum, so `start_child_workflow_cmd_to_api` assigns it
  straight through; Blood generates two separate enums with the same variants, so
  `child_parent_close_policy_to_api` maps them explicitly.
- 2026-12-31 — **Their child machine's `cancels_ignored_terminal` shares its name with the timer
  machine's** (both `mod test`s have one; the timer's is ported under the bare name in M4b) — the
  child's carries the `child_` prefix.
- 2026-12-31 — **The orchestrator ports drop the mock-worker harness**: their
  `poll_and_reply` / `gen_assert_and_reply` / `build_fake_worker` become the canned-history
  stepping the signal / cancel legs established (`wm_new_work_from_server` per WFT +
  `wm_iterate_machines` for lang's replies), and their `check_notification` closure becomes
  `assert_child_notification`. Their `replay` rstest cases run under `ResponseType::AllHistory`
  (replaying from the first WFT); here `replaying` is always false in the canned harness —
  behaviorally identical, because flag adoption is gated on `can_write_sdk_metadata` (false) and
  `ChildWorkflowCancelOnRequest`'s adoption target (0.15) is above the pinned core release line
  (0.13), so a live worker never adopts it: the flag reaches the machine only via history
  (`set_flags_last_wft` → `add_from_complete` → the cancel-site refresh). Their
  `legacy_cancel = legacy_cancel || (!replay && !flag.allows_new_adoption())` is ported verbatim
  (it makes the live case always legacy here, as there).
- 2026-12-31 — **The coverage driver is split into two legs** (`child_coverage_leg_a` /
  `child_coverage_leg_b`) inside one test — the 52-row driver is the suite's largest function and
  the EFBIG window (CLONE-MAP §step-4 note) argues for keeping each leg compact; both legs feed
  the same `observed` vec, and the test asserts the table ⇄ observed bijection exactly as the
  activity machine's driver does.

## Phase-2 step 5, M5b-1 — LIVE acceptance: the EXTERNAL-RESOLVE machines on the dev server
   (2026-12-31, `packages/core/hello_world_live_tests.blood`)

The slice's live acceptance extends the hello-world mini-runner with two more tests, each driving
TWO runs on one task queue (the test plays lang for both — their `CoreWfStarter`'s single worker).
Both pass against `temporal server start-dev` (127.0.0.1:7233) with `TEMPORAL_LIVE=1`;
`blood check` clean, `blood lint` 129 (baseline, 0 new), **263 workspace tests pass** offline with
the 11 live tests gated (12 skips incl. the envelope blocker). The signal-external test replaces
the slice's first draft (a self-signal — see below).

| test | their oracle | shape |
|---|---|---|
| `live: signal-external — a workflow signals a second workflow that waits for it, both complete` | `integ_tests/workflow_tests/signals.rs::sends_signal_to_other_wf` | a RECEIVER (`SignalReceiverLive`) whose WFT #1 completes with ZERO commands (its `run` blocks on `wait_condition`); a SENDER (`SignalSenderLive`) whose WFT #1 issues `SignalExternalWorkflowExecution` at the receiver; the receiver's WFT #2 carries `SignalWorkflow("signame", "hi!")`, the sender's WFT #2 the signal machine's `ResolveSignalExternalWorkflow` (no failure); both complete |
| `live: timer-driven cancel — a workflow's timer fires, cancels a second workflow, both resolve` | `integ_tests/workflow_tests/cancel_external.rs::sends_cancel_to_other_wf` | a cancel RECEIVER (`CancelReceiverLive`) waits (zero-command WFT #1); a SENDER (`CancelTimerSenderLive`) starts a 1s timer (the timer machine's live leg, M4b), and on `FireTimer` its lang issues `RequestCancelExternalWorkflowExecution` (the cancel-external machine's live leg); the receiver's WFT #2 carries `CancelWorkflow`, the sender's WFT #3 the machine's `ResolveRequestCancelExternalWorkflow` (no failure) |

- 2026-12-31 — **A self-signal is refused by the server, so the happy leg needs two workflows.**
  The first draft of the signal test had the workflow signal *itself*; the dev server answered
  `SignalExternalWorkflowExecutionFailed(ExternalWorkflowExecutionNotFound)`. The cause is the
  server's `local_check` in `transfer_queue_active_task_executor.go` — `task.WorkflowID ==
  target.WorkflowID` fails the signal regardless of run id ("it does not matter if the run ID is a
  mismatch"); a self-signal deadlocks the transfer processor, so the server refuses it
  (temporalio/temporal issue #682, open since 2020; still unfixed at server 1.33). The `Signaled`
  (success) leg therefore targets a genuinely external run — their `sends_signal_to_other_wf`
  shape. (The draft's NOT_FOUND answer had already proved the machine's `Failed(cause)` leg live.)
- 2026-12-31 — **The multiplexed drain.** Both tests run two runs on one task queue, so each drains
  activations in a `while !(receiver_done && sender_done)` loop, dispatching on `activation.run_id`
  + the job shape (the receiver's and sender's second WFTs land in either order — the live
  transcript shows the receiver's landing first). The receiver's WFT #1 is handled BEFORE the
  sender starts, so its history snapshot predates the signal (the `SignalWorkflow` /
  `CancelWorkflow` job rides WFT #2, not WFT #1) and the per-run WFT counts in the history
  assertions stay deterministic.
- 2026-12-31 — **Zero-command completions.** A waiting run's WFT completes with `commands: []`
  (`wm_get_commands` over an empty `wfm.commands`); the run stays open and its machines are
  retained (`WorkflowsState.retained`) until the signal / cancel arrives.
- 2026-12-31 — **The composed cancel reason reaches the receiver.** The sender's lang reason
  (`"cancel-reason"`) is composed by the orchestrator into
  `"Cancel requested by workflow with run id ${sender_run_id} with reason: cancel-reason"`; the
  server copies it into the receiver's `WorkflowExecutionCancelRequested.cause`, which becomes the
  `CancelWorkflow` job's `reason`. The receiver completes with it as its result and the test
  asserts the exact string — their `sends_cancel_to_other_wf` asserts the receiver's result
  contains `"Cancel requested by workflow"` + `"cancel-reason"`.
- 2026-12-31 — **Mini-runner lang helpers.** `live_wf_completion(run_id, commands)` (a successful
  `WorkflowActivationCompletion`) + `live_complete_cmd(result)` (a `CompleteWorkflowExecution`
  command) are factored out of the two multiplexed loops — the file's first module-level helpers
  (`priv`, same module as the tests).

## Phase-2 step 5 (M5b-2a-1/Lang): `temporalio.sdk` lang slice (2026-12-31, PR #15)

Ported from `crates/sdk/src` (their lang crate) into `packages/sdk/` — 1,904 LOC. Lang-defined
workflow + activity run through core's real machinery; live hello-world is 2 WFTs →
`Hello, Temporal!` (transcript in `packages/sdk/hello_world_live_tests.blood`). Public surface
vs their 85 types: 4 matched / 16 subset / 3 renamed / 62 deferred (see docs/API-AUDIT.md).

- 2026-12-31 — **No proc macros:** their `#[workflow]`/`#[activity]` become registration data —
  a type name + a non-capturing function, with `json_workflow_call`/`json_activity_call` as the
  generated adapters. `ActivityRef<In, Out>` hides the stringly activity type + `RawValue`
  turbofish at call sites (POLISH friction #5/#6 closed).
- 2026-12-31 — **Stored `fn` cannot declare `needs`/`fails`:** the cached workflow future is a
  replay-from-the-start function; the command log lives on `WorkflowContext`; yield is
  `Result`'s `WorkflowYield.Pending`, not `fails`.
- 2026-12-31 — **`Worker` is not `Shareable`, so lang cannot fork beside the pollers:**
  `run` owns the `provide`+`fork` of core's pollers and drives lang on the same stack; shutdown
  is a channel parameter, not `&self.shutdown()`.
- 2026-12-31 — **Measured: racing the workflow poll against the activity poll cancels the
  loser's `Channel.recv`** and the next wait never saw WFT #2. Polls are therefore SEQUENTIAL
  (workflow, activity, workflow) — correct for hello-world, WRONG for a second workflow
  arriving during an activity. Core follow-up: a cancellable poll wait or `try_poll`.
- 2026-12-31 — Workflow-context types live in `temporalio.sdk` until `packages/workflow` is
  ported (upstream re-exports them from `temporalio-workflow`).
- 2026-12-31 — One JSON argument per workflow/activity (their payload-converter tuples deferred
  with the converter seam). Interceptors, plugins, OTel, Nexus, replayer, WASM, testing
  server, resource tuner: deferred, no invented shapes.
- 2026-12-31 — Fixed slot default 2/2 (the count the core harness proved), not their
  `WorkerTuner` default; `max_cached_workflows` must stay 0.

## Client ergonomics (2027-01-01, POLISH #1/#3/#4 — M3 lane, code PR; docs half of #18)

- 2027-01-01 — **Transport is a caller-provided layer, not part of the connection.** Upstream's
  `Connection::connect` opens its channel inside the `Arc`-cloneable connection; Blood's transport
  is a service and `provide` is lexical. Measured reason: a struct holding a `Shared` is linear
  (`not_copyable`), and `Connection` is cloned across core/sdk — making it linear would rewrite
  core. The closure-shaped "connect-and-use" variant was investigated and REJECTED: a closure
  literal is checked against the `needs` of the scope that WRITES it, so it cannot see a service
  provided inside a helper's `provide` (`service_wiring`). Hence `Transport`/`Transport.Live`
  (one multi-service layer giving `Transport` + `ChannelPool` + `GrpcCaller` from ONE instance —
  the `from_options`-before-connect ordering trap is now impossible, not just documented) and
  `Client.connect_live(client_options)` (upstream's `Client::connect` takes both option bags;
  ours can't — the transport layer owns the connection options). Manual path untouched.
- 2027-01-01 — **`WorkflowHandle.get_result_json<T>()`**: interim JSON-only ergonomic tied to
  the deferred converter seam; when `DataConverter` lands this becomes the JSON spelling of the
  typed `get_result`.
- 2027-01-01 — **`Client.start_workflow_borrowed`**: upstream takes `&self`; ours consumes
  because a `WorkflowHandle` owns its client (no struct holds a borrow). The borrowed entry takes
  the client by VIEW and copies it into the handle — cheap, client is config-only. Measured: a
  `move` arg to a view param is a `convention_mismatch`, so the consuming `start_workflow` stays
  (examples/ compiles unchanged).

## DataConverter seam (2027-01-01, additive — completes the "free functions" drift entry)

- 2027-01-01 — `temporalio.common.DataConverter` now EXISTS as a value type (supersedes the
  module-flattening note's "replaced by 8 hardwired std.json free functions" — the free functions
  remain and the converter composes them). Blood has no trait objects, so upstream's four
  traits (`GenericPayloadConverter`, `PayloadCodec`, `FailureConverter`, `TemporalSerializable`)
  reduce to by-value components; `Composite`/`UseWrappers` payload-converter variants reduce to
  the single JSON converter; the failure converter reduces to the default mapping
  `temporalio.common.failure` already implements. Wire-identical: payloads still carry
  `encoding: json/plain` and the real Rust worker's converter reads them (live test).
- 2027-01-01 — `ClientOptions.data_converter` is `std.Option<DataConverter> = .None` with
  `Client.data_converter()` resolving the client's own converter → the connection's →
  `DataConverter.default()` (upstream: a `#[builder(default)]` value read directly). Option shape
  chosen so the additive field does not break existing constructors (core compiles untouched).
  `ConnectionOptions.data_converter` / `Connection.data_converter` are **additive port fields**
  (upstream's `Connection` carries no converter).
- 2027-01-01 — `WorkflowExecutionDescription.memo_view()` added over the seam (raw-proto
  `memo()` kept — the accessor-shape divergence stands until the full converter surface lands).
- 2027-01-01 — `WorkflowResultDetails.deserialize` now refuses a payload count other than one
  (upstream's `DecodablePayloads::deserialize` → `PayloadConverter::from_payloads`, which errors
  with `WrongEncoding` unless `payloads.len() == 1`). The old port decoded the *first* payload
  of a longer list; upstream's behavior is the faithful one, and no test covered the old leniency.
- 2027-01-01 — `WorkflowStartOptions.memo` is still `Option<Vec<MemoField>>` (already-encoded
  payloads) rather than upstream's `Option<MemoValues>`: the typed memo-value container is a
  separate slice (it needs a typed `MemoValue` wrapper), so the memo seam reaches only the
  *read* side here. `Memo` (the read wrapper) is ported; `MemoValues` (the write side) is not.
- 2027-01-01 — `WorkflowExecutionDescription.search_attributes` still returns the raw proto:
  upstream's `SearchAttributes` carries the whole update machinery (typed values, indexable-key
  rules, `SearchAttributeUpdate`), which is a separate slice.
- 2027-01-01 — **Merge note for the concurrent `packages/core` session:** that branch is based on
  `96bb7f3` and has **not** merged `8d158a4` (the client-polish merge), so it has no
  `packages/client/transport.blood` and no `WorkflowHandle.get_result_json`. This seam's diff
  applies onto that branch cleanly (`git apply --3way`, zero conflicts in
  `packages/common` / `packages/client/client.blood` / `connection.blood` / `options.blood`); the
  only conflict is the `get_result_json` block, which is the polish slice's function that the
  core branch does not have yet. Verified: `blood check` clean and **321/321 offline tests pass**
  with the seam applied to `b2c4b22` (their 298 + this seam's 23). `packages/core`, `packages/sdk`
  and `examples` are untouched by this seam.

## Phase-2 step 5, M5b-2a-1 — the patch + upsert-search-attributes machines (2026-12-31, `packages/core`)

The first slice of the patch / local-activities port: the `PatchMachine` (6 states / 3 events /
5 transitions) with its `has_change` constructor, the synthesized search-attribute upsert, and
the orchestrator's patch-marker lookahead (`peek_next_wft_sequence` scan + `NotifyHasPatch` jobs
+ the `activation_needed` filter). Shipped (`blood check` clean, `blood lint` 0 new findings —
129 total — **273 workspace tests pass**, up from 263 — with the 12 gated skips):

| file | their source |
|---|---|
| `patch_machine.blood` (new, 412 LOC) | `machines/patch_state_machine.rs` — the `fsm!` block, `SharedState`, `has_change`, `PatchMachine::matches_patch`, both `TryFrom` conversions, `adapt_response` (their `panic!` — unreachable); plus `protos/mod.rs`'s `build_has_change_marker_details` / `decode_change_marker_details` and `HistoryEventExt::get_patch_marker_details` |
| `upsert_search_attrs_machine.blood` (new, 223 LOC) | `machines/upsert_search_attributes_state_machine.rs` — the `fsm!` block (3/2/2), `SharedState`, `upsert_search_attrs` / `upsert_search_attrs_internal` / `create_new`, both `TryFrom` conversions, `adapt_response`, `MAX_SEARCH_ATTR_PAYLOAD_SIZE` |
| `machines.blood` | the `Machines::Patch` / `Machines::UpsertSearchAttributes` variants + their five dispatch arms each; `MachineResponse::NewCoreOriginatedCommand`; `PATCH_TRANSITIONS` (5 rows) + `UPSERT_SEARCH_ATTRS_TRANSITIONS` (2 rows) |
| `workflow_machines.blood` | `ChangeInfo` + `WorkflowMachines.encountered_patch_markers`; the lookahead scan at the end of `wm_apply_next_wft_from_history` (patch markers → `NotifyHasPatch` jobs); `patch_marker_handling` + `patch_skip_one_or_two_events` and the restructured `wm_handle_command_event` (the patch handling runs against the FRONT command's machine before the pop); the `SetPatchMarker` + `UpsertWorkflowSearchAttributes` arms of `wm_handle_driven_results`; the `NewCoreOriginatedCommand` arm of `wm_process_machine_responses`; the `NotifyHasPatch` filter in `wm_activation_needed` |
| `history_builder.blood` | `add_has_change_marker` + `add_upsert_search_attrs_for_patch` |
| tests | `machines_tests.blood` (8 tests, +396 LOC) + `workflow_machines_tests.blood` (2 tests, +220 LOC) — see the parity table |

Parity oracle — their tests by name:

| their test | the port | status |
|---|---|---|
| `upsert_search_attributes_state_machine.rs::upsert_search_attrs_sm` | `machines_tests.blood::upsert_search_attrs_sm` | matched |
| `upsert_search_attributes_state_machine.rs::upserting_change_version_directly` (rstest `flag_in_history` × `with_patched_cmd`) | `workflow_machines_tests.blood::upserting_change_version_directly` (all four combinations via `upserting_change_version_case`) | matched |
| `core_tests/workflow_tasks.rs::jobless_replay_fetch_preserves_patch_lookahead` | `workflow_machines_tests.blood::jobless_replay_fetch_preserves_patch_lookahead` | matched (fetch is worker-level — see below) |
| `transition_coverage.rs`'s PatchMachine / UpsertSearchAttributesMachine rows | the two coverage drivers (`patch_machine_transition_coverage`, `upsert_search_attrs_machine_transition_coverage`) + `PATCH_TRANSITIONS` / `UPSERT_SEARCH_ATTRS_TRANSITIONS` | matched |
| `patch_state_machine.rs` (no unit `mod test`) | `patch_machine_recorded_marker_id_mismatch_is_nondeterminism` + `patch_machine_handle_event_and_command` + `patch_marker_details_decode_json_and_legacy` + `has_change_builds_the_machine_command_and_the_upsert` | matched (the convention for machines without unit tests: coverage + constructor + adapt ports) |

Deferred to M5b-2a-2 / later (dated):

- 2026-12-31 — **The lookahead's `DelayedAction` enum is patch-only here.** Their scan also queues
  local-activity markers (`LocalActivityMarker(CompleteLocalActivityData)`) and protocol messages;
  the LA leg arrives with the local-activity machines (M5b-2a-2). The protocol-message leg is
  already handled by the existing `wm_handle_non_stateful_event` path.
- 2026-12-31 — **`NewCoreOriginatedCommand` carries only the upsert arm.** Their match also
  handles `RequestCancelExternalWorkflowExecutionCommandAttributes` (`new_external_cancel(0, ...)`)
  — no ported machine produces it yet.

Divergences:

- 2026-12-31 — **The `fsm!` blocks are hand-rolled** (core-evaluation §5, as for the other
  machines): `PatchState`/`PatchEvent` + `UpsertSearchAttributesState`/`UpsertSearchAttributesEvent`
  enums, one `match (state, event)` each, declarative `PATCH_TRANSITIONS` /
  `UPSERT_SEARCH_ATTRS_TRANSITIONS` const tables, and coverage drivers exercising every row.
- 2026-12-31 — **Their command enums are empty**, so the transitions carry no `commands` field
  (`PatchTransition { next }`, `UpsertSearchAttributesTransition { next }`) and
  `*_handle_event` / `*_handle_command` return empty response lists — their `adapt_response`
  panics (patch) / returns `Err(Nondeterminism)` (upsert), both unreachable.
- 2026-12-31 — **`PatchedMarkerData` is hand-rolled JSON** (the `external_data` protos were
  skipped in our codegen): `{"id": "...", "deprecated": false}` under the `patch-data` details
  key, with their legacy raw-bytes fallback (`patch_id` / `deprecated` keys) on decode. Their
  `BTreeSet<String>` search-attribute value is a sorted `Vec<str>` — the JSON array is
  byte-identical; `std.Vec.sort` stands in for the ordered set.
- 2026-12-31 — **`has_change` is `priv`** — their `pub(super)`, and lint's `bool_param_flag`
  advice (3 bools, mirroring their signature) only fires on public functions. `priv` is
  package-visible, exactly their module visibility.
- 2026-12-31 — **`InternalFlagsRef` (their `Rc<RefCell<InternalFlags>>`) is a value `InternalFlags`
  with `mut` write-through at the call sites.** The `SetPatchMarker` / `UpsertWorkflowSearchAttributes`
  arms pass `mut wfm.observed_internal_flags.clone()`, so `try_use` adoption writes propagate to
  the orchestrator's flags exactly like their shared `Rc` (lang's upsert in the same completion
  sees the flag `has_change` just recorded). The M5b-1 machine-copy + refresh pattern is not
  needed: the patch / upsert machines read flags only at creation.
- 2026-12-31 — **`encountered_patch_markers` value updates are remove + re-insert** — a `std.Map`
  has no in-place value write; their map is a `HashMap` (unordered), so the order is immaterial.
- 2026-12-31 — **Their `warn!`s are dropped** (no tracing in this slice): the over-max SA payload
  skip and the direct-`TemporalChangeVersion` notice.
- 2026-12-31 — **The `jobless_replay_fetch_preserves_patch_lookahead` port starts from the fetched
  page.** Their harness drives the fetch through the mock client (the `OneTask(2)` stale poll, the
  page split, the WFT timeout and the `not_found` stale completion are all worker-level); the
  orchestrator port creates the run on page 1 (events 1..17, through timer 2) and exercises the
  machines' half — the lookahead scan finds the marker in the NEXT sequence, the resumed
  activation is `[NotifyHasPatch, SignalWorkflow]` while replaying, and the `SetPatchMarker`
  completion creates the `RecordMarker` command. Page 2 (the trailing WTS + WFTS) is never
  fetched, as in their test (the assertions land before `handle_eviction`).
- 2026-12-31 — **`upserting_change_version_directly`'s mock server has the sdk-metadata
  capability**, so the port builds its `RunBasics` with `capabilities { sdk_metadata: true }`
  (`can_write_sdk_metadata = true`) — their `MockPollCfg` worker reports it, and the four rstest
  cases depend on it (the `flag_in_history = false` cases adopt the flag on the live task).

## Phase-2 step 5, M5b-2a-2 — the local-activity machine + manager (2026-12-31, `packages/core`)

The second machine of the patch / local-activities port: the local-activity machine (8 states /
8 events / 19 transitions, hand-rolled flat per the §5 convention), the LA manager (their
`local_activities.rs`'s `LaManagerState`), the per-run bridge, the orchestrator/worker LA wiring,
and the nondeterminism conversion + command trim. Shipped (`blood check` clean, `blood lint` 129 —
the baseline: the checkpoint carried +101 hand-written findings, all fixed back before this commit
— **309 workspace tests pass + 3 skips with `TEMPORAL_LIVE=1`** (298 pass + 14 skips offline), up
from 273):

| file | their source |
|---|---|
| `local_activity_machine.blood` (new, 942 LOC) | `machines/local_activity_state_machine.rs` — the hand-rolled 8/8/19 FSM, the states, `la_marker_should_get_special_handling`, `la_will_accept_resolve_marker`, `la_try_resolve_with_dat`, `la_encountered_non_replay_wft`, `verify_marker_data_matches` |
| `local_activities.blood` (new, 1406 LOC) | `worker/activities/local_activities.rs` — the `LaManagerState` manager: lazy `LaBackoff` / `LaTimeoutBag` (deadlines, not `JoinHandle`s), the fixed-slot gate, `la_enqueue` / `la_next_pending` / `la_complete` / `la_scan_deadlines`, the cancels queue |
| `local_activity_data.blood` (new, 257 LOC) | the per-run bridge — `LocalActivityData` (preresolutions / new_requests / executing), `lad_insert_peeked_marker`, `lad_take_preresolution`, `lad_next_resolution`, `lad_take_all_reqs` (the port's stand-in for their per-run resolution plumbing) |
| `local_activities_tests.blood` (new, 976 LOC) | `local_activities.rs` `mod tests` (L1168-2116) — the 20 manager tests ported by name |
| `machines.blood` | the `Machines::LocalActivity` variant + its dispatch arm; `LA_TRANSITIONS` (19 rows); the LA machine-response handling |
| `workflow_machines.blood` | the LA prologue in `wm_handle_command_event` (an LA command is never queued; the special handling when `ResolvedFromMarkerLookAheadWaitingMarkerEvent`); the lookahead LA leg (peeked LA-marker events → `lad_insert_peeked_marker` → `wm_apply_local_activity_peeked_resolutions`); the `wm_iterate_machines` LA leg; `wm_stamp_dispatching_task`; `wm_note_wft_events` / `completed_wft` |
| `workflows.blood` | the LA home (`LaManagerState` behind the `WorkflowsState` mutex); the nondeterminism conversion + the command trim (their `managed_run.rs`); `complete_la_drain_stamp_sink` (the drain/stamp/sink inside `activation_completed`); `should_respond` gated on `wm_outstanding_local_activity_count == 0` |
| `worker.blood` | the LA wiring: `poll_activity_task` LA-first, `complete_activity_task` routed on `TaskToken.is_local_activity_task`, the shutdown LA step, `la_workflows_have_shutdown` |
| `protosext.blood` | `is_local_activity_marker`, `event_local_activity_marker_data`, `CompleteLocalActivityData`, `into_local_activity_marker_details`, `application_failure`, the `local_retry_threshold` default (60s) |
| `history_builder.blood` | the real LA marker details (`add_local_activity_marker` / `build_local_activity_marker_details`); `modify_wft_scheduled_attempt` |
| tests | `worker_tests.blood` (the 2 nondeterminism + 2 stamp ports) + `machines_tests.blood` (`local_activity_machine_transition_coverage`) |

Parity oracle — their tests by name:

| their test | the port | status |
|---|---|---|
| `local_activities.rs` `mod tests` (L1168-2116) — 20 tests | `local_activities_tests.blood` — the 20 manager tests ported by name | matched (the rstest case enumerations run as one looping test, per the repo convention) |
| `transition_coverage.rs`'s LocalActivityMachine rows | `machines_tests.blood::local_activity_machine_transition_coverage` + `LA_TRANSITIONS` (19 rows, 8 states, 8 events, every row both directions) | matched |
| `core_tests/workflow_tasks.rs::a_nondeterminism_failure_fails_the_workflow_once_with_langs_error` | `worker_tests.blood::a_nondeterminism_failure_fails_the_workflow_once_with_langs_error` | matched |
| `core_tests/workflow_tasks.rs::a_nondeterminism_failure_in_a_later_activation_of_a_replayed_task_sends_one_command` | `worker_tests.blood::a_nondeterminism_failure_in_a_later_activation_of_a_replayed_task_sends_one_command` | matched |
| `core_tests/local_activity_workflow_task.rs::a_local_activity_names_the_live_task_that_dispatched_it` | `worker_tests.blood::a_local_activity_names_the_live_task_that_dispatched_it` | matched |
| `core_tests/local_activity_workflow_task.rs::a_retry_that_core_runs_keeps_the_dispatching_task` | `worker_tests.blood::a_retry_that_core_runs_keeps_the_dispatching_task` | matched |
| `core_tests/local_activity_workflow_task.rs::failed_tasks_from_every_history_page_are_named` | — | matched — `worker_tests.blood::failed_tasks_from_every_history_page_are_named` asserts (21, 11) and `failed_tasks == [8, 16]`; the 2026-12-31 "paging stamp absent" note is stale |

Deferred to M5b-2b / later (dated):

- 2026-12-31 — **The paging stamp test (`failed_tasks_from_every_history_page_are_named`) is
  deferred.** It is the first *worker-level* paging test; it needs `add_wfe_started_with_wft_timeout`
  (absent) + a paged mock client (the `Scripted` GrpcCaller returning a second + a last page), and
  it is the only coverage of the `failed_wft_started_ids` accumulation across pages (the
  `(21, 11)` + `failed_tasks == [8, 16]` assertions). The paging machinery itself
  (`wm_add_history_page` + `extract_next_page`, `HistoryUpdate.extend_with_next_page`) is ported +
  covered by the paginator tests. M5b-2b inherits the port.
- 2026-12-31 — **The protocol-message command handling, the `update_only_task` computation, and the
  e2e-latency metric are deferred** (M5b-2a-2 scope, `wm_iterate_machines`). The local-activity leg
  of `iterate_machines` (applying the peeked/lookahead resolutions after the commands + releasing
  the held ones) is ported.

Divergences:

- 2026-12-31 — **`dbg_panic!` → `dbg`.** Their `dbg_panic!` (panics in debug builds, skips in
  release) becomes a `dbg`; `duplicate_local_activity_queue_panics` asserts the skip instead of the
  panic.
- 2026-12-31 — **`tokio::time` sleeps → `std.sys.Clock.Test.advance`.** The manager is lazy
  (deadlines checked by `la_scan_deadlines` instead of `JoinHandle`s), so the manager tests advance
  the test clock to fire the deadlines.
- 2026-12-31 — **A `select!` race has no synchronous analogue.** `no_work_doesnt_deadlock_with_complete`'s
  `select!` race becomes an assertion that complete resolves and the queue drains without a spin.
- 2026-12-31 — **The rstest case enumerations run as one looping test**
  (`cancelled_attempt_is_not_retried_locally`, `local_x_to_close_timeout`,
  `queued_request_does_not_survive_eviction`), per the repo's rstest convention.
- 2026-12-31 — **An LA-only worker shuts down eagerly.** A worker with local activities but no
  workflows: `poll_workflow_activation` fails eagerly with `.ShutDown` (`worker.blood`), and the
  shutdown tells the LA manager (`la_workflows_have_shutdown`) to cancel the outstanding LAs. Their
  `poll_workflow_activation` `initiate_shutdown`s on *any* poll error — deferred with the harness's
  lang-driven shutdown.
- 2026-12-31 — **The local backoff is lazy (a stranded-deadline `LaBackoff`).** Their backoff is a
  tokio `JoinHandle` (`sleep(backoff).send(Retry)`); the port is a `LaBackoff` deadline
  (`retry_at_mono_ns`) checked by the deadline scan — the retry fires on the next scan, not
  independently. (The stamp-test retry is immediate because it is under the 60s
  `local_retry_threshold`, not a backoff.)
- 2026-12-31 — **Token exhaustion: `checked_add` panic → `dbg` + stop.** Their `LAMData::gen_next_token`
  uses `checked_add` (panics on overflow); the port's `la_gen_next_token` emits
  `dbg("...tokens exhausted")` + stops at the last token (`u64::MAX`). The ported test
  `local_activity_token_allocation_stops_at_exhaustion_instead_of_wrapping` asserts the stop.
- 2026-12-31 — **`fail_workflow_on_nondeterminism` is a bool stand-in** for their deferred
  `workflow_failure_errors`. The nondeterminism conversion (a *forced* `FailWorkflowExecution`
  through the machines) is gated on `WorkflowsState.fail_workflow_on_nondeterminism`.
  **SUPERSEDED 2027-01-02** — the bool is now a **compatibility alias**, not a stand-in: the
  **sets** are ported and the bool is OR'd with them
  (`packages/core/workflows.blood:252-255` and `:3547-3548`). The conversion is gated on
  `wf_should_fail_workflow` (the worker-wide set OR the per-type set), not on the bool alone.
  See §"`workflow_failure_errors` — the set, not the bool".
- 2026-12-31 — **The forced-failure command trim keeps only the last `.FailWorkflowExecution`.** Their
  `prepare_complete_resp`: the server already has the replayed task lang's queued commands, so a
  forced failure during replay sends only its `FailWorkflowExecution` (not the replayed commands
  again — that would repeat or contradict the recorded history).
- 2026-12-31 — **The LA marker details are now built** (`build_local_activity_marker_details` /
  `LocalActivityMarkerData` JSON), so `add_local_activity_marker` round-trips the payload — the
  earlier "deferred" scope note at the top of `history_builder.blood` is superseded.

## Phase-2 step 5, M5b-2a-2 — LIVE acceptance: the patch + local-activity legs on the dev server
   (2026-12-31, `packages/core/hello_world_live_tests.blood`)

Both legs pass against `temporal server start-dev` (127.0.0.1:7233) with `TEMPORAL_LIVE=1`;
`blood check` clean, `blood lint` 129 (baseline, 0 new), **309 workspace tests pass + 3 skips**
with `TEMPORAL_LIVE=1` (298 pass + 14 skips offline). Each leg drives ONE run — the test plays
lang, like all the existing live tests — and completions carry
`coresdk.workflow_commands.WorkflowCommand { variant: .Some(...) }`.

| test | their oracle | shape |
|---|---|---|
| `live: patch-driven — a patched()/has_change workflow completes with a patch-marker history` | `integ_tests/workflow_tests/patches.rs::writes_change_markers` (a `ctx.patched(MY_PATCH_ID)` workflow) + `core_tests/workflow_tasks.rs::jobless_replay_fetch_preserves_patch_lookahead` (the `SetPatchMarker` completion creates the `RecordMarker` command) | ONE WFT whose completion MERGES `[SetPatchMarker, CompleteWorkflowExecution]`: the patch machine (created live, `MarkerCommandCreated`) ships the `core_patch` `RecordMarker` + the synthesized `UpsertWorkflowSearchAttributes` alongside the completion. History: `WorkflowExecutionStarted, WorkflowTaskScheduled, WorkflowTaskStarted, WorkflowTaskCompleted, MarkerRecorded, UpsertWorkflowSearchAttributes, WorkflowExecutionCompleted` |
| `live: local activity — an LA executes in-process and resolves the workflow` | `core_tests/local_activity_workflow_task.rs::a_local_activity_names_the_live_task_that_dispatched_it` (the dispatch/complete shape) + `integ_tests/workflow_tests/local_activities.rs` (an LA resolves its workflow) | WFT #1's completion carries `ScheduleLocalActivity`; the LA task is dispatched IN-PROCESS (`start.is_local`, type `LaActivities::greet` — no remote activity-queue round trip); completing it resolves the run, whose next activation hands lang `ResolveActivity(is_local, seq 1)` and ships the `core_local_activity` marker alongside the completion. History: `WorkflowExecutionStarted, WorkflowTaskScheduled, WorkflowTaskStarted, WorkflowTaskCompleted, MarkerRecorded, WorkflowExecutionCompleted` |

- 2026-12-31 — **The LA leg's WFT count is 1, not 2.** The `waiting_on_la` response gate holds a
  WFT's response until the LA resolves, so the LA's resolution + marker ride the SAME WFT
  completion — the history has exactly one `WorkflowTaskCompleted`. (No `WFTC == 2` assertion.)
- 2026-12-31 — **The LA worker needs explicit `WorkerTaskTypes`.** `enable_local_activities`
  defaults to FALSE, and `.all()` enables nexus, which `WorkerConfig.validate` rejects; the leg
  builds `WorkerTaskTypes { enable_local_activities: true, …, enable_nexus: false }`.
- 2026-12-31 — **The patch leg's upsert event IS recorded.** The dev server carries the
  `sdk_metadata` capability, so the synthesized `UpsertWorkflowSearchAttributes` reaches the
  history (validated live, not mocked) — the M5b-2a-1 machine's live first proof.
- 2026-12-31 — **`live_count_marker(events, name)`.** A `priv` helper in `live_tests.blood` (shared
  namespace `temporalio.core`) counts the markers of a given name in a fetched history; both legs'
  marker assertions (`core_patch` / `core_local_activity` == 1) ride it, next to the existing
  `live_count` / `live_has_event` / `live_event_summary` helpers.

## Phase-2 step 5, M5b-2b — the update protocol + legacy queries (2026-12-31, `packages/core`)

The LAST big machinery slice: the update protocol (protocol messages + `UpdateMachine` + the
orchestrator's protocol-message plumbing), then the legacy queries (M2), the paging carry-over
(M3), and the live acceptance (M4). Shipped in this milestone (M1): the protocol messages + the
update machine + the orchestrator plumbing — `blood check` clean, `blood lint` 129 (baseline,
0 new), **347 workspace tests pass** (up from 333), with the 17 gated skips.

| file | their source |
|---|---|
| `protocol_messages.blood` (new, 214 LOC) | `protosext/protocol_messages.rs` — `IncomingProtocolMessage` (+ `processable_after_event_id`, `TryFrom<Message>`, `TryFrom<&HistoryEvent>`), `IncomingProtocolMessageBody` (+ `TryFrom<Option<Any>>`), `UpdateRequest` (+ `name` / `headers` / `input` / `meta`, `TryFrom<update::v1::Request>`) |
| `update_machine.blood` (new, 470 LOC) | `machines/update_state_machine.rs` — the `fsm!` block (11 states / 6 events / 15 transitions), `UpdateMachineCommand`, `SharedState`, `init`, `handle_response`, `build_msg` / `build_command_msg`, `UpdateMsg` (+ `pack`, `REJECTION_TYPE_URL`), both `TryFrom` conversions, `adapt_response` |
| `machines.blood` | `NewMachineWithResponse`; `MachineResponse::IssueNewMessage`; the `Machines::Update` variant + its five dispatch arms; `UPDATE_TRANSITIONS` (15 rows) |
| `workflow_machines.blood` | the orchestrator's protocol plumbing: the `protocol_msgs` / `machines_by_protocol_instance_id` / `message_outbox` / `update_only_task` fields; `wm_new_work_from_server`'s signature (+ protocol messages) and `wm_new_history_from_server`; `wm_handle_protocol_message` (SEQIDERR); the UpdateAdmitted stash + the processable-message filter + the `DelayedAction::ProtocolMessage` lookahead leg + the `update_only_task` computation + the LA `encountered_non_replay_wft` pass in `wm_apply_next_wft_from_history`; the update-only gate in `wm_iterate_machines`; the `UpdateResponse` + `RespondToQuery` (fatal) arms of `wm_handle_driven_results`; the `IssueNewMessage` arm of `wm_process_machine_responses`; `wm_get_machine_by_msg` / `wm_add_new_protocol_machine` / `wm_has_messages` / `wm_only_rejects_updates` / `wm_drain_messages` / `wm_reset_last_started_id` |
| `workflows.blood` | the poll `messages` → `wm_new_work_from_server`; the outbox drain → `WorkflowTaskCompletion.messages`; `reset_history_event_id` → `wm_reset_last_started_id` on the retained machines |
| `protosext.blood` | the protocol messages decoded at validation (`WftValidationError::BadProtocolMessage`; `ValidPollWFTQResponse.messages` is now `Vec<IncomingProtocolMessage>`) |
| `wft_extraction.blood` | `PreparedWFT.messages: Vec<IncomingProtocolMessage>` |
| `history_builder.blood` | `add_update_accepted` records the `accepted_request`; `add_update_completed` records the (empty) success outcome |
| tests | `machines_tests.blood` (8 tests, +410 LOC) + `workflow_machines_tests.blood` (6 tests, +594 LOC) — see the parity table |

Parity oracle — their tests by name:

| their test | the port | status |
|---|---|---|
| `core_tests/updates.rs::replay_with_empty_first_task` | `workflow_machines_tests.blood::replay_with_empty_first_task` | matched |
| `core_tests/updates.rs::initial_request_sent_back` (rstest `reject` ∈ {false, true}) | `workflow_machines_tests.blood::initial_request_sent_back` (both cases via `initial_request_sent_back_case`) | matched |
| `core_tests/updates.rs::speculative_wft_with_command_event` | `workflow_machines_tests.blood::speculative_wft_with_command_event` | matched (the reset is `wm_reset_last_started_id` directly — see the divergences) |
| `core_tests/updates.rs::replay_with_signal_and_update_same_task` | `workflow_machines_tests.blood::replay_with_signal_and_update_same_task` | matched |
| `core_tests/updates.rs::update_activation_has_update_id` | `workflow_machines_tests.blood::update_activation_has_update_id` | matched |
| `core_tests/updates.rs::update_activation_has_propagated_nexus_serialization_context` | `workflow_machines_tests.blood::update_activation_has_propagated_nexus_serialization_context` | matched |
| `update_state_machine.rs`'s `fsm!` rows | `machines_tests.blood::update_machine_transition_coverage` + `UPDATE_TRANSITIONS` (15 rows, 11 states, 6 events, every row both directions) | matched |
| `update_state_machine.rs` (no unit `mod test`) | `update_machine_init_emits_do_update_job` + `update_machine_handle_response_accept_emits_message_and_command` + `update_machine_handle_response_reject_before_accept` + `update_machine_handle_response_complete_after_accept` + `update_machine_handle_response_empty_result_is_fatal` + `update_machine_handle_response_invalid_transition` + `update_machine_handle_command_and_event` | matched (the convention for machines without unit tests: coverage + constructor + adapt ports) |
| `protosext/protocol_messages.rs` (no unit `mod test`) | the message-decode legs of `initial_request_sent_back` + `replay_with_empty_first_task` (the lookahead decodes the UpdateAccepted event via `incoming_protocol_message_from_event`) | matched |

Deferred to M2 / M3 / later (dated):

- 2026-12-31 — **The three discarded-first-task tests of `updates.rs` are deferred**
  (`patch_after_discarded_first_task_rejection_replays`,
  `lang_flag_selection_after_discarded_first_task_rejection_matches_replay`,
  `cached_replay_of_other_workers_task_ignores_discarded_lang_flags`): they need eviction
  (`evict_after_report` — the harness has no cache eviction), the replay worker
  (`init_replay_worker`), and completion-metadata capture. The machinery they exercise
  (`only_rejects_updates`, `wm_reset_last_started_id`, the flag-adoption path) is ported.
- 2026-12-31 — **The e2e-latency metric stays deferred** (inherited from M5b-2a-2 — no
  `MetricsContext`).
- 2026-12-31 — **The M5b-2a-2 deferrals "protocol-message command handling + the
  `update_only_task` computation" are now shipped** (this milestone). Still deferred from that
  entry: the replay-latency metric, and the `replay_only` WorkerConfig field (the
  `encountered_non_replay_wft` condition omits it).

Divergences:

- 2026-12-31 — **The `fsm!` block is hand-rolled** (core-evaluation §5): `UpdateState` /
  `UpdateEvent` enums + one `match (state, event)` in `update_on_event` + the declarative
  `UPDATE_TRANSITIONS` table + a coverage driver exercising every row both directions. Their
  `RequestInitiated` carries its `original_request` payload, so the state variant carries it too
  (the child machine's `Cancelled` pattern); the machine's value types are NOT `@derive(Copy)`
  (states hold the request; events hold failures + payloads) — unlike the signal-external / child
  machines, whose payloads were Copy.
- 2026-12-31 — **`UpdateMsg::pack` writes the `Any` by hand** (no prost registry):
  `{type_url, value: encode}` for the three type URLs (Acceptance / Rejection / Response);
  `REJECTION_TYPE_URL` is a const.
- 2026-12-31 — **Their `handle_response`'s `InvalidTransition` mapping is preserved** — the
  `on_event` fallback is a nondeterminism, and `handle_response` rewrites it to "Invalid
  transition while handling update response (id {id}) in state {state}". Their `MachineError`
  split collapses into one `WFMachinesError`.
- 2026-12-31 — **The Reject asymmetry is faithful**: a rejection ships its message WITHOUT a
  `ProtocolMessage` command (the server needs no recorded id for it); accept / complete / fail
  ship both.
- 2026-12-31 — **Their `unimplemented!("Query responses should not make it down into the
  machines")` arm becomes `.Err(fatal(...))`** — same message.
- 2026-12-31 — **`DelayedAction` is a single ordered enum** (LA marker + protocol message),
  replacing M5b-2a-2's LA-only `peeked_la_events` vec, preserving their scan-order application
  (the LA leg needs `self` mutated; the protocol-message leg needs the stashed admitted messages).
- 2026-12-31 — **`protocol_messages.rs`'s `anyhow::Error`s become `WFMachinesError`s** (no
  `fails`); the `Any` body decode is a type-url dispatch (`UPDATE_REQUEST_TYPE_URL`) since Blood's
  generated protos carry no registry; `headers()` returns the proto entry list (the
  `DoUpdate_HeadersEntry` shape, like `header_to_signal_headers`); the accessors' `expect`s are
  unreachable-by-construction (`TryFrom<Request>` validates `input` + `meta`, so the `.None` legs
  stand in for their `panic!`s).
- 2026-12-31 — **Protocol messages are decoded at validation** (`protosext.blood`): their `TryFrom`
  runs `messages.into_iter().map(TryInto::try_into).try_collect()?`, so an undecodable message
  fails the whole poll response — here `.BadProtocolMessage`. `PreparedWFT.messages` /
  `ValidPollWFTQResponse.messages` are now `Vec<IncomingProtocolMessage>`.
- 2026-12-31 — **The completion path drains the outbox + consumes `reset_history_event_id`**
  (`workflows.blood`): the drain happens before the retention clone (the retained machines keep
  the now-empty outbox); the reset lands on the retained machines (their `mark_wft_complete`
  resets the live machines — an unretained finished run has nothing to reset). The eviction leg
  (`evict_after_report`) stays deferred with the harness's cache eviction.
- 2026-12-31 — **`add_update_accepted` / `add_update_completed` now record the request + outcome**
  (their versions do; the lookahead's protocol-message leg decodes `accepted_request` back into
  the message the server would have sent).
- 2026-12-31 — **The `updates.rs` ports are orchestrator-level** (the canned-history convention):
  their harness drives the mock worker (poll batches, completion mocks, the
  `reset_history_event_id` completion response); the ports drive the same state transitions
  through `wm_new_work_from_server` / `wm_get_wf_activation` / `wm_iterate_machines` +
  `wm_reset_last_started_id`.

M6 targets (parity-sweep fan-out) — the remaining deferred test groups:

- `core_tests/queries.rs` (19 tests) + `core_tests/event_groups.rs` — M2 (query machinery);
  prerequisites: the query leg of `handle_driven_results`, `put_queries_in_act`, the
  `RespondLegacyQuery` → `respond_query_task_completed` RPC, and the `WftFailureKind` legs of
  `failed_completion`.
- `core_tests/local_activity_workflow_task.rs::failed_tasks_from_every_history_page_are_named` —
  M3 (the paging carry-over); prerequisites: `add_wfe_started_with_wft_timeout` + a paged mock
  client (the sole coverage of `failed_wft_started_ids` across pages).
- The three discarded-first-task tests of `updates.rs` — prerequisites: eviction + replay worker
  + metadata capture.
- The remaining `core_tests` groups (`activity_tasks`, `child_workflows` beyond the two
  cancel-wait ports, `local_activity_eviction`, `nexus_operations`, `query_eviction`,
  `replay_flag`, `workers`, `workflow_cancels`, and the bulk of `workflow_tasks`) — the M6
  fan-out, per-group prerequisites TBD.

## Phase-2 step 5, M5b-2b M2 — the query machinery + the queries.rs ports (2027-01-01, `packages/core`, `packages/client`, `packages/common`)

Shipped in M2: the full legacy-query + new-query machinery (pending queries ride
`OutstandingWft`, ship as their own activation once the task's other work is done, and answer
through `RespondQueryTaskCompleted` or the WFT completion's `query_results`), the
`WftFailureKind` legs of the failed-activation path, and the seven queries.rs ports. `blood check`
clean, `blood lint` 129 (baseline, 0 new), **354 workspace tests pass** (up from 347), with the
17 gated skips. Branch: `phase2-step5-update-queries`.

| file | their source |
|---|---|
| `worker_client.blood` | `LegacyQueryResult` + `WorkerClient.respond_legacy_query` (the `RespondQueryTaskCompleted` RPC) + `WorkerRpcError.message_too_large` (copied in `from_call`) — their `managed_run.rs`'s `respond_legacy_query` + the query-response leg |
| `task_token.blood` (`packages/common`) | `TaskToken.duplicate` — their `TaskToken` is `Copy`; the wrapper answers twice with the same token |
| `protosext.blood` | `grpc_message_too_large_failure()` — their `make_grpc_message_too_large_failure` |
| `wft_extraction.blood` | `respond_legacy_query_wrapped` (the NotFound → warn / MESSAGE_TOO_LARGE → retry-as-failed / other → warn arms) + the `LegacyQuery` arm of `report_wft_failure` → `.Reported` — their `respond_legacy_query` wrapper + `handle_activation_failed` |
| `workflow_machines.blood` | M2a: the faithful `all_query` check, `ao_start_task` on the new WFT, `ao_activation_emitted(all_query)` — query-only activations are `is_replaying` — plus the `was_legacy_query` pass-through into `wm_new_work_from_server` |
| `workflows.blood` | the whole query machinery: `OutstandingActivationKind` / `OutstandingWft.pending_queries` / `.activation_kind`, `classify_activation_kind`, `pending_work_is_legacy_query`, `put_queries_in_act`, `wf_command_is_terminal`, `preprocess_command_sequence`, `command_is_non_legacy_query`, `has_non_legacy_query_response`; the extraction path (pending-query construction, both-set drop, "Query expired" AutoFail, query-only diversion) + the completion path (`has_pending_query`, the `is_query_playback` / `has_query_responses` gate, the legacy-only short-circuit, the query-activation ship, `query_responses` on the completion) + `complete_failed_activation`'s kind legs |
| `wft_extraction_tests.blood` | case 4 updated: the `LegacyQuery` failure → `.Reported` + the scripted `RespondQueryTaskCompleted` call assertion |
| `queries_tests.blood` (new, 744 LOC) | the seven queries.rs ports + the `qt_*` helpers (the `worker_tests.blood` worker-harness pattern) |
| `callback_based.blood` + `retry.blood` (`packages/client`) | the scripted `.Fail` step computes the message-too-large marker (so tests can drive their retry short-circuit); `is_message_too_large` becomes `pub` |

Parity oracle — their tests by name (`core_tests/queries.rs`, 15 names / 22 rstest cases):

| their test | the port | status |
|---|---|---|
| `legacy_query` (`include_history = false`) | `queries_tests.blood::legacy_query` | matched (the `with_history` case deferred — see below) |
| `new_queries` (`num_queries = 3`) | `queries_tests.blood::new_queries` | matched (the `1` case is the same shape, fewer jobs) |
| `legacy_query_failure_on_wft_failure` | `queries_tests.blood::legacy_query_failure_on_wft_failure` | matched |
| `legacy_query_response_gets_not_found_not_fatal` | `queries_tests.blood::legacy_query_response_gets_not_found_not_fatal` | matched |
| `legacy_query_too_large_responds_with_failure` | `queries_tests.blood::legacy_query_too_large_responds_with_failure` | matched |
| `new_query_fail` | `queries_tests.blood::new_query_fail` | matched |
| `cached_legacy_query_sees_lang_flags_not_yet_in_history` | `queries_tests.blood::cached_legacy_query_sees_lang_flags_not_yet_in_history` | matched |

Deferred (dated):

- 2027-01-01 — **Eight more `queries.rs` tests deferred**:
  `query_failure_because_nondeterminism`, `legacy_query_after_complete`,
  `query_cache_miss_causes_page_fetch_dont_reply_wft_too_early`,
  `query_replay_with_continue_as_new_doesnt_reply_empty_command`,
  `legacy_query_combined_with_timer_fire_repro`,
  `build_id_set_properly_on_query_on_first_task`, `queries_arent_lost_in_buffer_void`,
  `a_cached_run_takes_the_next_task_after_a_legacy_query_fails_to_catch_up` — they need the
  cache eviction, the page fetch (the `GetWorkflowExecutionHistory` cache-miss leg), the poll
  buffer, the continue-as-new replay interaction, or the build-id capture; the machinery they
  exercise (`put_queries_in_act`, the query-activation ship, the query-result gate) is ported.
  The `legacy_query` `with_history` case (query + history on the same task) rides the same
  deferral — the port ships the `without_history` case.
- 2027-01-01 — **The `event_groups.rs` port stays an M6 target** (its query legs are the same
  machinery; the eviction / buffer prerequisites are shared).

Divergences:

- 2027-01-01 — **A query-only WFT diverts directly to a query activation in the extraction path**:
  their flow is Autocomplete → DoNothing → ReadyForQueries; the harness has no `Autocomplete`, so
  the extraction path diverts an empty-history + query task straight to the query activation
  (`is_replaying = true` via the M2a `all_query` leg).
- 2027-01-01 — **`RetryableLegacyQuery` is unreachable from the harness call sites**: their
  `failed_completion`'s `is_no_report_query_fail` needs reason ∈ {Unspecified,
  PaginationOrHistoryFetch}; the harness's call sites pass LangFail / Nondeterminism / Fatal. The
  variant + the `DropWft` arm exist; no call site produces it.
- 2027-01-01 — **No `hold_local_resolutions_until_next_wft`**: their classification of an
  `AttachedQueries` activation holds the LA resolutions until the next WFT; the harness has no LA
  hold, so an attached-query activation ships without it.
- 2027-01-01 — **One pending activation per run**: their `_check_more_activations` can queue more
  activations while one is pending; the harness ships at most one pending activation per run (the
  next waits for the completion to drain the slot).
- 2027-01-01 — **`force_new_wft` for pending LA resolutions not ported** (needs the LA hold).
- 2027-01-01 — **The Query-expired AutoFail ships through the harness's failure legs**: their
  condition (`was_legacy_query && wft_started_id == 0 && previous_wft_started_id <
  last_wft_started_id` → Fatal "Query expired") is preserved, but the failure is constructed via
  `complete_failed_activation` (kind `LegacyQuery` → `respond_legacy_query(Failed)`).
- 2027-01-01 — **`TaskToken.duplicate` instead of `Clone`**: Blood's `TaskToken` is not `Clone`
  (their `TaskToken` is `Copy`); the wrapper duplicates the bytes so it can answer twice.
- 2027-01-01 — **The scripted `.Fail` step computes `message_too_large`** from the status
  (`is_message_too_large`): the production path copies the marker from `CallFailure` (the retry
  layer's short-circuit), the test path synthesizes it, so the too-large port can script the
  first attempt's `ResourceExhausted`.

## Phase-2 step 5, M5b-2b M3 — the paging carry-over test (2027-01-01, `packages/core`)

Shipped in M3: `TestHistoryBuilder.add_wfe_started_with_wft_timeout` + the port of
`core_tests/local_activity_workflow_task.rs::failed_tasks_from_every_history_page_are_named` —
the sole coverage of `failed_wft_started_ids` across history pages. `blood check` clean,
`blood lint` 129 (baseline, 0 new), **355 workspace tests pass** (up from 354), with the 17
gated skips. Branch: `phase2-step5-update-queries`.

| file | their source |
|---|---|
| `history_builder.blood` | `add_wfe_started_with_wft_timeout` — the WES with a `workflow_task_timeout` |
| `worker_tests.blood` | the test port + the first worker-level use of paged `GetWorkflowExecutionHistory` replies |

Parity oracle — their test by name:

| their test | the port | status |
|---|---|---|
| `local_activity_workflow_task.rs::failed_tasks_from_every_history_page_are_named` | `worker_tests.blood::failed_tasks_from_every_history_page_are_named` | matched |

The ported assertions: the LA task's dispatching-task info names `(started_event_id,
previous_started_event_id) == (21, 11)`, `failed_tasks == [8, 16]` (the failed task's started id
and the timed-out-after-starting task's; the task that timed out before starting adds no id), and
`previous_started_time == event 11's time`. The three-activation replay flow (init → StartTimer;
replaying FireTimer → StartTimer; live FireTimer → ScheduleLocalActivity) mirrors theirs.

Divergences:

- 2027-01-01 — **The paging is driven by the harness's inline fetches**: their mock client's two
  `expect_get_workflow_execution_history().times(1)` replies are scripted `GetWorkflowExecutionHistory`
  steps — the second page is fetched during `from_poll`'s extraction, the last page inline during
  the second activation's completion (`extract_next_page` → `wm_add_history_page`, the
  `feed_history_from_new_page` leg). Their poll response carries the first page truncated to 6
  events with `next_page_token = [1]`; the second truncates at the second timer's started id with
  token `[2]`; the last is the full history.
- 2027-01-01 — **Their `max_cached_workflows = 1` config is dropped** — the harness has no cache
  eviction (the same drop the stamp test's port carries; CLONE-MAP's harness-eviction deferral).
- 2027-01-01 — **Their `finish`'s `complete_execution` + `drain_pollers_and_shutdown` become the
  stamp test's completion sequence** (complete the LA → poll the resolution activation →
  CompleteWorkflow → `Worker.shutdown`) — the harness's Worker has no drain-and-shutdown helper.

## Phase-2 step 5, M5b-2b M4 — LIVE acceptance: the update + legacy-query round-trip (2027-01-01, `packages/core`, `packages/client`)

Shipped in M4: the slice's acceptance on the dev server (127.0.0.1:7233, server 1.33.0) — a
workflow receives a legacy query AND an update, each round-tripping through its OWN activation —
plus the raw `Client.update_workflow_execution` RPC that makes the round-trip real (+343 LOC:
29 client, 314 test). `blood check` clean, `blood lint` 129 (baseline, 0 new), **355 workspace
tests pass offline** (18 gated skips), **368 pass with `TEMPORAL_LIVE=1`** (the 5
`TEMPORAL_RUST_WORKER` skips). Branch: `phase2-step5-update-queries`.

| file | what |
|---|---|
| `client.blood` | `Client.update_workflow_execution` + `decode_update_workflow_execution_response` — the raw update RPC, the tier their `SignalWorkflowExecution` / `QueryWorkflow` live on |
| `hello_world_live_tests.blood` | the M4 acceptance test |

The flow (transcript of the passing run):

1. WFT #1 → `InitializeWorkflow`; zero-command completion (the run waits).
2. The QUERY leg: the `QueryWorkflow` RPC blocks until answered → the server schedules a
   legacy-query task → the activation carries `QueryWorkflow { query_id: "legacy_query",
   query_type: "query-type" }` → answered via `RespondToQuery(QuerySuccess "query-answered")` →
   the query RPC returns the answer. The query task adds NO history events (their documented
   legacy-query shape).
3. The UPDATE leg: the `UpdateWorkflowExecution` RPC (wait stage `Completed`) → the activation
   carries `DoUpdate { id, name: "greet" }` → completed with `[UpdateResponse(Accepted),
   UpdateResponse(Completed "update done"), CompleteWorkflow("wf done")]` → the update RPC
   returns `Success("update done")`.
4. Clean shutdown (all slots returned, both pollers joined), `get_result == "wf done"`, and the
   history assertions: `UpdateAccepted` ×1, `UpdateCompleted` ×1, `WorkflowExecutionCompleted`
   present, `UpdateAdmitted` ×0 (see the divergences).

Parity oracle — their tests by name:

| their test | the port | status |
|---|---|---|
| `core_tests/queries.rs::legacy_query` (rstest `include_history` ∈ {false, true}) | the M4 query leg replays the `include_history: false` shape live (the query task carries no history); the machine-level port is `queries_tests.blood::legacy_query` (M2c) | matched |
| `core_tests/updates.rs::update_activation_has_update_id` | the M4 update leg's `DoUpdate` job (id + name legs) live; the machine-level port is `workflow_machines_tests.blood::update_activation_has_update_id` (M1) | matched |

Follow-up #1 (numbered; **shipped** — see the Follow-up #1 section below): **the handle-level
update API** — their `start_update` / `execute_update` / `WorkflowUpdateHandle`
(`crates/client/src/workflow_handle.rs`: `build_update_workflow_request`; `start_update` =
stage `Accepted`, `execute_update` = stage `Completed` + result). The M4 test drives the raw
RPC; the handle API ports on top of that RPC (branch `phase2-step5-followup1-update-handle`).

Divergences:

- 2027-01-01 — **The client's update path is the raw `UpdateWorkflowExecution` RPC** (the tier
  `SignalWorkflowExecution` / `QueryWorkflow` live on): the handle-level API is Follow-up #1
  above. The acceptance wording ("if the client has no update path, document it as a numbered
  follow-up") is satisfied by this split.
- 2027-01-01 — **The two blocking RPCs + the worker driving are ONE `all`, not two sequential
  `all`s**: BIR's `UseUninit` ("reading from an uninitialized or already-moved slot") refuses
  the SECOND of two sequential destructuring `all`s whose first branch reads a by-value
  worker-side value — a compiler quirk (a minimal repro with plain structs + a service +
  `scope`/`fork`/`defer` scaffolding compiles; the real `Worker` + RPC shape does not, and
  re-binding the value before the second `all` does not help). Branch 1 sends the RPCs in
  sequence (query → update), branch 2 drives the activations in sequence (query task → update
  task); the interlock is deadlock-free — branch 2's second poll waits for the update task that
  branch 1's RPC creates, and branch 1's update RPC returns only when branch 2 completes it.
  Their live tests carry no such constraint (the Rust worker drives from separate tasks).
- 2027-01-01 — **`WorkflowExecutionUpdateAdmitted` is asserted ×0**: server 1.33.0 writes that
  event only for DURABLY admitted updates (reset / history-replication conflicts — their
  persistence docs: updates in the Admitted state are "typically non-durable"); a normally
  admitted update shows only `UpdateAccepted` + `UpdateCompleted`. Their machine reads the
  admitted event only on the durable-replay path (the `update_admitted_event_messages` stash);
  the M1 ports construct it where their histories carry it.
- 2027-01-01 — **The M4 test is the first live test with a client RPC in flight while the worker
  drives** — the earlier live tests complete their RPCs before the next activation. The `all`
  structure is the harness's answer to a blocking RPC.

## Phase-2 step 5, M5b-2b Follow-up #1 — the handle-level update API (2027-01-01, `packages/client`)

The numbered follow-up above: the handle-level update API riding the raw `UpdateWorkflowExecution`
/ `PollWorkflowExecutionUpdate` RPCs. Shipped on branch `phase2-step5-followup1-update-handle`:
`blood check` clean, `blood lint` 129 + 1 advice (baseline 129 + ONE new — see divergences),
**377 workspace tests pass** offline (up from 364) plus the new `TEMPORAL_LIVE=1` live test.

| file | their source |
|---|---|
| `update_handle.blood` (new, 318 LOC) | `crates/client/src/workflow_handle.rs` — `build_update_workflow_request` (:564), `execute_update` (:953), `start_update` (:979), `start_update_at_stage` (:999), `get_update_handle` (:1125), `WorkflowUpdateHandle` (:1436) + its accessors + `get_result` (:1446-1567) |
| `update_handle_tests.blood` (new, 672 LOC) | the parity tests — see the table below |
| `client.blood` (+34) | `Client.poll_workflow_execution_update` + its decoder (their `proxier!` does NOT tag it `IsUserLongPoll`; the start path uses the user-long-poll controls their proxier DOES tag) |
| `options.blood` (+97) | `WorkflowStartUpdateOptions` / `WorkflowExecuteUpdateOptions` + `.default()` + `with_*` setters + their `From<WorkflowExecuteUpdateOptions> for WorkflowStartUpdateOptions` (`into_start_update`) |
| `errors.blood` (+46) | `WorkflowUpdateError` (5 variants) + `from_status` + `std.Show` |
| `workflow_handle.blood` (+21) | the `UntypedUpdate` marker (beside UntypedWorkflow / UntypedSignal / UntypedQuery) |
| `live_tests.blood` (+323) | the live test + its raw-RPC mini worker loop (see divergences) |

Parity oracle — their tests by name:

| their test | the port | status |
|---|---|---|
| `workflow_handle.rs` tests `execute_update_requests_completion` | `update_handle_tests.blood::execute_update_requests_completion` — the `Completed` wait stage returns the outcome on the start RPC, so `get_result` must NOT poll (zero `PollWorkflowExecutionUpdate` calls) + the request-shape assertions | matched |
| `update_waits_for_acceptance` (rstest `retries_until_accepted`) | `update_waits_for_acceptance_retries_until_accepted` — Unspecified/Admitted/Admitted → Accepted: every submission carries the SAME request bytes; the `run_id == ""` assertion; the handle's run id comes from `update_ref` | matched |
| `update_waits_for_acceptance` (rstest `already_accepted`) | `update_waits_for_acceptance_already_accepted` — one submission ends the loop | matched |
| `update_waits_for_acceptance` (rstest `already_completed`) | `update_waits_for_acceptance_already_completed` — `Completed` is at-or-past `Accepted`; the known outcome ships with the start response and no poll runs | matched |
| `update_waits_for_acceptance` (rstest `rpc_error`) | `update_waits_for_acceptance_rpc_error` — `.Rpc { status }` surfaces; same-request-bytes assertion | different (retry-budget artifact — see below) |

Their surface → ours:

| their surface | ours |
|---|---|
| `WorkflowHandle::start_update` (stage `Accepted`) | `WorkflowHandle.start_update(h, UntypedUpdate, RawValue, WorkflowStartUpdateOptions) -> WorkflowUpdateHandle` |
| `WorkflowHandle::execute_update` (stage `Completed` + result) | `WorkflowHandle.execute_update(...) -> RawValue` — start at `Completed`, then `get_result` with the PRE-CLONED `rpc_options` (their `execute_update` clones before starting) |
| `WorkflowHandle::get_update_handle(update, update_id)` | `WorkflowHandle.get_update_handle(h, update_id)` — the update-definition param is dropped (their body is `let _ = update;`) |
| `WorkflowUpdateHandle::new` (pub(crate)) | `WorkflowUpdateHandle.new` (pub — Blood's package boundary is the crate boundary) |
| `WorkflowUpdateHandle::id` / `workflow_id` / `workflow_run_id` | the same names, method form |
| `WorkflowUpdateHandle::get_result(rpc_options)` | same — the known-outcome short-circuit (NO poll), then the outcome-`None` poll loop (their server ~60s long-poll), then the outcome decode: `Success` → `RawValue` / `Failure` → `.Failed` / no value → `.Other("Update returned no outcome value")` |
| `build_update_workflow_request` (pub(crate)) | `build_update_workflow_request` (priv — bare priv is the same-crate-scope equivalent) |
| `WorkflowStartUpdateOptions` / `WorkflowExecuteUpdateOptions` + their `From` | the same structs + `.default()` + `with_*` setters + `into_start_update` |
| `WorkflowUpdateError` (5 variants) + `from_status` | the same enum + `from_status` + `std.Show` |
| `UntypedUpdate` | `UntypedUpdate.new(name)` |

Divergences:

- 2027-01-01 — **The update handle is untyped** (the Phase-1 handle divergence, inherited):
  their `WorkflowUpdateHandle<CT, T>` carries the client type + the update's output type as
  generics; ours carries the client by value and returns `RawValue` (the converter decode is
  the caller's `to_json` step). `start_update` / `execute_update` take an `UntypedUpdate`
  (name) + a `RawValue` input.
- 2027-01-01 — **`get_update_handle` drops the update-definition parameter** — their param only
  determines the result type (`let _ = update;` in their body), which the untyped handle has no
  use for; the update ID is the only input.
- 2027-01-01 — **The interceptor legs are not ported** — their `start_update_at_stage` /
  `get_result` wrap the RPCs in `interceptors::call_start_workflow_update` /
  `call_poll_workflow_update`; the client's interceptor chain is deferred (options.blood header).
- 2027-01-01 — **`WorkflowUpdateError::Failed`'s `Show` uses `temporalio.common.failure_to_str`**
  — their text interpolates the `Failure`'s `Debug` ("Update failed: {0:?}"), and Blood's
  generated protos carry no `Show` for the recursive `Failure` type.
- 2027-01-01 — **The `rpc_error` port's retry budget differs from theirs** — their mock client
  REPLACES the retry layer (the error surfaces after one failed submission); ours sits above the
  scripted call layer, so the retryable `Unavailable` burns the connection's retry budget
  (max_retries 10 → the initial attempt plus 10 retries) before the error surfaces: 1 (Admitted)
  + 10 = 11 submissions where their rstest sees 2. The port asserts the measured 11 plus the
  same-request-bytes invariant.
- 2027-01-01 — **The live test drives a raw-RPC mini worker loop** — the client package cannot
  depend on core's worker runtime (core depends on client), so the live test plays lang
  directly: `PollWorkflowTaskQueue` + `RespondWorkflowTaskCompleted`, decoding the update
  request protocol message from the task and answering with the accept + complete messages, the
  `ProtocolMessage` commands that record them, and the workflow completion — the same shapes the
  update machine ships (their `build_msg` / `build_command_msg`). The M4 `all` interlock
  (execute_update branch ↔ drive branch) proves the round trip against the dev server: the
  update result "hello, u-in", the workflow result "wf done", and history
  UpdateAccepted ×1 / UpdateCompleted ×1 / UpdateAdmitted ×0 / WorkflowExecutionCompleted.
- 2027-01-01 — **`build_update_workflow_request` is `priv`** — their `pub(crate)`, and Blood's
  bare priv is the same-crate-scope equivalent (usable by bare name from other files of the
  namespace). Lint's `swappable_str_params` advice fires on it either way — the rule triggers at
  4+ consecutive `str` params, and their 9-arg signature carries
  `#[allow(clippy::too_many_arguments)]` — so the finding is the ONE new advice on top of the
  129 baseline; the faithful signature wins.

## Poll shutdown + client RPC widening (2027-01-01, Grok fix/poll-cancellation + M3 RPC lane)

- 2027-01-01 — **Do not race a buffer `Channel.recv` against shutdown:** a losing recv fails
  `ChannelClosed` even while the channel is open, and the next wait never sees the task
  (measured: WFT #2 lost). `ActPollStream.next` checks shutdown first, then blocks until the
  poller closes the sink. Their `select!` cancels a wait without consuming; Blood's race does
  not.
- 2027-01-01 — **`grpc.Channel.cancel` cannot abort a task long poll from another task** — the
  call path holds a linear channel across `recv`. `Worker.run` observes stop via a WATCHER fork
  calling `initiate_shutdown` (their `run_until` shutdown arm), not a raced poll; on `ShutDown`
  the other task kind is polled once so no delivered task is dropped. Measured live: parked poll
  returned in 405 ms, hello-world on the same queue still completed.
- 2027-01-01 — **Concurrent lang loops impossible this release:** `fn` is neither `Shareable`
  nor `Portable` in blood 0.0.28 (`fork`/`all` reject function pointers; `Shared<Mutex<...>>`
  of registrations is not `Portable`). Polls stay sequential on the task owning registrations;
  the file-level split for the future is recorded in `packages/sdk/worker.blood` docs.
- 2027-01-01 — **`Client.list_workflow_executions` returns ONE page per call** (upstream: lazy
  `ListWorkflowsStream`); callers loop on `next_page_token`. Chosen because the server caps page
  size below namespace totals (measured: 374+ executions, 100/page) and eager-follow cost is
  caller-dependent.
- 2027-01-01 — **Dev-server list index is eventually consistent** — a just-started workflow can
  miss a same-instant list query; live tests retry the page scan tightly (no sleeps — repo
  convention, `sleep_in_test` lint). Cancel assertion goes through the
  `WorkflowExecutionCancelRequested` HISTORY event: the proto status enum has no
  `CancelRequested` (a cancel-requested run still reports `Running`).

## M6 L0-a — mock poll harness (2027-01-01, `packages/core`)

Shipped: the canned-history → poll-response harness their `core_tests` drive a `Worker` through.
`blood check` clean, `blood lint` 129 (baseline, 0 new), harness tests offline (no server). Branch:
`feat/mock-poll-harness`.

| file | their source |
|---|---|
| `packages/core/test_help.blood` | `crates/sdk-core/src/test_help/integ_helpers.rs` (`hist_to_poll_resp`, `MockPollCfg`, `build_mock_pollers`, `mock_worker`, `OutstandingWFTMap`, `CompletionAssertsBuilder`, `FakeWfResponses`, `ResponseType`, `build_fake_worker`) + `worker/client/mocks.rs` (`mock_worker_client`'s completion / fail / legacy-query expectations, as `GrpcCaller.Scripted` rows) |
| `packages/core/test_help_tests.blood` | the unlock proof: their `single_timer` incremental + replay, and `task_failures_carry_workflow_resource_id` |

Test support sits next to `history_builder.blood` (a library file the tests `provide`, not a
`*_tests` module). The plan's `mock_poll.blood` name is this file — lanes should import
`test_help.blood`. It builds on `GrpcCaller.Scripted` (the call-layer fake since step 1) and
`HistoryInfo.as_poll_wft_response`; it does not replace either.

Parity oracle — their tests by name (the proof, not the lane-1 sweep):

| their test | the port | status |
|---|---|---|
| `core_tests/workflow_tasks.rs::single_timer` (`incremental`, `hist_batches=&[1, 2]`) | `test_help_tests.blood::mock_poll_single_timer_incremental` | matched |
| `core_tests/workflow_tasks.rs::single_timer` (`replay`, `hist_batches=&[2]`) | `test_help_tests.blood::mock_poll_single_timer_replay` | matched |
| `core_tests/workflow_tasks.rs::task_failures_carry_workflow_resource_id` | `test_help_tests.blood::mock_poll_task_failures_carry_workflow_resource_id` | matched |

The `mock_poll_` prefix is because `test "single_timer"` already exists as the machine-level port
in `workflow_machines_tests.blood` (test names share the package's fn namespace). The incremental
proof is the unlock: the second history chunk is not delivered while the run is outstanding, the
completion RPC releases it, and the next poll is `FireTimer`. The replay proof is one poll, a
pending `FireTimer`, and a single `CompleteWorkflowExecution` completion. The failure proof is the
fail tally (`num_expected_fails = 1`) plus `resource_id = workflow:resource-wf`.

What L1–L4 can port now (the harness is necessary; it is not every prerequisite):

- **Lane 1** (machine/orchestrator, worker-driven variants): the legs whose canned histories
  already exist — `timer_cancel`, `parallel_timer_test_across_wf_bridge`,
  `single_activity_completion` (+ the failed-activity case), `cancel_timer_before_sent_wf_bridge`.
  The activity-cancel family still needs the missing `canned_*` fixtures (L0-k, or a helper in the
  lane's own test file). ~5 worker-driven legs unblocked on top of the 3 proved here; the pure
  machine ports of these names already exist and did not need this harness.
- **Lane 2** (worker/cache/eviction, ~55): still blocked on **L0-b** (run cache). Shutdown legs
  that do not evict (`worker_can_shutdown_after_never_polling_ok`, `after_shutdown_server_is_not_polled`)
  can start; the ~43 cache/eviction names cannot.
- **Lane 3** (queries/updates/replay-flag, ~27): M5b-2b is on this base, and the harness records
  `RespondQueryTaskCompleted` (legacy-query tally + token release). Legs that evict or miss the
  cache still need **L0-b**. The seven `queries.rs` names already ported in `queries_tests.blood`
  did not use this harness.
- **Lane 4** (activity worker, ~54): `MockPollCfg.activity_responses` feeds
  `ActivityTaskPollSource.Manual`, so non-heartbeat activity-poll legs can start. The heartbeat
  manager, worker heartbeat, and the heartbeat legs of `activity_tasks.rs` still need **L0-g**.

Net: of the ~150 `core_tests` the plan gated on L0-a, the ones that also need a run cache (~43),
sticky queues (L0-c), Nexus (L0-f), or the heartbeat manager (L0-g) stay blocked. The rest — worker
poll → activation → completion against a canned history, including fail tallies and a scripted
activity poller — is reachable offline.

Divergences:

- 2027-01-01 — **mockall closures are data.** `CompletionAssertsBuilder::then(FnOnce)` is
  `CompletionExpect` rows (`then_commands` / `then_resource_id`) checked when the scripted
  completion is drained. `expect_fail_wft_matcher` / `expect_legacy_query_matcher` are recorded
  `RecordedFail` rows plus the `num_expected_*` tallies `MocksHolder.finish` checks (their mockall
  `times` panic on drop). Blood cannot store a `Box<dyn Fn>`.
- 2027-01-01 — **The call layer is `GrpcCaller.Scripted`, not a `MockWorkerClient`.**
  `build_mock_pollers` builds the script (completed / failed / legacy-query / describe-namespace,
  last step repeats). `single_hist_mock_sg` drops their `MockWorkerClient` argument; extra RPCs are
  steps on `MocksHolder.script`. There is no `expect_*` registration order.
- 2027-01-01 — **Outstanding-task release is pull-based.** Their feeder task wakes on a `Notify`
  from inside the mock client's completion future. `Scripted` has no completion hook, so
  `mock_poll_take` / `MocksHolder.sync` drain `Script.requests()` and release tokens before the
  next response is chosen. A test that inspects the map the instant `complete` returns must call
  `sync` first (the proof driver does). `OutstandingWFTMap` is a list of `(run_id, token)` pairs,
  not a `BiMap` — no `Hash` key for the token bytes, and tests hold one or two rows.
- 2027-01-01 — **A poll with remaining work but every run outstanding returns `.None`**, not a
  60 s wait. Their stream blocks on the `Notify`. Returning an empty poll would spin
  `Workflows.Stub`'s empty-response loop. Through the worker that `.None` is `PollError.ShutDown`;
  `mock_poll_take` returns `.None` and increments `blocked_polls`.
- 2027-01-01 — **`UntilResolved` / `UntilResolvedRaw` / `QueueResponse.delay_until` are not
  ported.** They wait on a `BoxFuture`. Callers poll again after the completion that would have
  resolved the future.
- 2027-01-01 — **`make_poll_stream_interminable` is recorded and not applied.** Their stream chains
  `pending()` so running out of mock responses does not end the poll. An empty response here would
  busy-loop the stub, so a poll past the end is still `.None`.
- 2027-01-01 — **Task tokens are `wft-token-N`, not random.** `HistoryInfo.as_poll_wft_response`
  stamps one fixed `test-task-token` (their `as_poll_wft_response` draws 16 random bytes per call).
  `hist_to_poll_resp` leaves that token; `build_mock_pollers` overwrites it so the outstanding map
  can tell tasks apart. Attempt numbers still start at 1 and increment per repeated response key,
  matching their `attempts_at_task_num`.
- 2027-01-01 — **`mock_worker` returns the `MocksHolder`, not a `Worker` with pollers installed.**
  Pollers and the call layer are `provide`d. The test provides `WorkflowTaskPollSource.MockPoll`
  and `GrpcCaller.Scripted` from the holder. `Worker` stays config + client.
- 2027-01-01 — **`test_worker_cfg` does not enable Nexus or local activities, and the task queue is
  `test-tq`.** `WorkerConfig.validate` rejects Nexus in this slice; a uuid task queue never reaches
  a server in these tests. Identity is the connection's `blood-test-identity`, not their
  mockall `test-identity`.
- 2027-01-01 — **Multi-history queues keep caller order**, not `BTreeMap` key order. One-workflow
  tests (every proof here) are unaffected.
- 2027-01-01 — **Not in this slice:** `WorkerExt` / `WorkerTestHelpers` (`drain_pollers_and_shutdown`,
  `complete_timer`, `handle_eviction`), `advance_fut!`, `prost_dur!`, `PollWFTRespExt::add_update_request`.
  Eviction helpers need L0-b; the update-request packer needs a protocol `Any` pack the query lane
  can add beside its tests. `EnsuresWorkDoneWFTStream`'s drop-panic is `MocksHolder.finish`
  (`"Not all workflow tasks were taken from mock"`).

## M6 Lane 1 — worker-driven core_tests via the mock harness (2027-01-01, PR #31)

- 2027-01-01 — **`poll_and_reply` re-expressed as data.** Their driver takes `(asserter, reply)`
  closures; Blood cannot store a closure, so steps are `WtStep` rows naming the job variants the
  activation must carry (in order) + `WtCmd` command descriptors (replayable — `WorkflowCommand`
  is not `Clone`). Driver lives in `core_tests_workflow_tasks.blood` (the harness itself is
  unmodified). Ported driver behaviors: eviction-only activation → empty completion → step-list
  restart; failing step runs once (`executed_failures` analog) so a fail reports exactly once;
  closing assertions (failure count + no outstanding WFTs).
- 2027-01-01 — **`wt_` test-name prefix** where the bare name is owned by an earlier
  machine-level port (test names share the package fn namespace).
- 2027-01-01 — **Closing outstanding-tasks assertion skipped where our engine lacks
  `complete_wft`'s `saw_final` branch** (their workflow_stream.rs:549 — clear the task when the
  completion wasn't sent but the final event was seen). `WtDriveCheck.SkipOutstanding` marks
  exactly those tests; the other closing assertions are ported unchanged. GAP-5.
- 2027-01-01 — **Replay-with-lookahead produces one extra empty activation** in
  `abandoned_activity_ignores_late_events`: our `wm_get_wf_activation` lacks their
  `ManagedRun::get_next_activation` lookahead leg (managed_run.rs:1676 — apply the next ready
  WFT sequence before polling). Explicit `wt_step_any(0, [])` step documents it. GAP-3.
- 2027-01-01 — **`complete_activation_with_failure` step list is one longer** (the
  eviction-restart is spelled out as steps 3–4) — our engine drops failed runs without a
  `RemoveFromCache` job; lands with L0-b. GAP-2.
- 2027-01-01 — **Sticky-run variants run against run-retention instead of
  `max_cached_workflows = 1`** (7 tests): same activations surface, no sticky queue; deliberate
  divergence in SETUP, assertions unchanged. GAP-9.
- 2027-01-01 — **Fixture bug found while porting: `add_by_type(.TimerStarted)` drops the timer
  id**, which breaks `TimerFired` matching — lane used a local helper with the id; L0-k should
  fix `history_builder.blood` proper. **Fixed in L0-k** (section below): `add_timer_fired` /
  `add_timer_canceled` stamp the id back onto that started event, and the canned histories that
  know the id call `add_timer_started`.
- 2027-01-01 — Deferred-by-gap ledger (exact): CancelWorkflow machine (GAP-1, landed in the following section), eviction job (GAP-2/6, L0-b), `get_next_activation` lookahead (GAP-3),
  `preprocess_command_sequence` old-behavior branch + `try_use_flag` (GAP-4), `saw_final`
  (GAP-5), `fanout_tasks`/interminable stream (GAP-7, `lots_of_workflows`), NDE→fail shortcut
  (3 tests, logged earlier), LA+versioning legs (L0-h), ~40 cache/eviction legs (L0-b/c).

### Parity — the 38 worker-driven legs (RECONSTRUCTED 2027-01-01, M7 bookkeeping)

**This table is a reconstruction, not a contemporaneous record.** PR #31 shipped the 38
tests and the gap ledger above but **no parity table**; this table was rebuilt on
2027-01-01 from the merge's own commits, the CLONE-MAP sections the lane's work landed in
(the GAP-3/4/5 table below, the cancel-workflow machine table below, the deferred-ledger
harvest below), and the test names in the tree. The `status` column is therefore
**inherited from those sections, not re-derived from a fresh upstream diff.** Rows whose
status is a `different` are divergences the CLONE-MAP already records (the GAP-9
run-retention setup, the `use_compatible_version_flag` legs that are not ported, the
British-spelling rename). Rows marked `matched` are the ones a named CLONE-MAP section
already recorded as matched.

Reconstructed from the six commits of PR #31 (`35e45ca`, `5eab012`, `6c13de2`, `06ccb25`,
`36b383a`, `ec406d9`) — 36 legs in `core_tests_workflow_tasks.blood` + 2 in
`core_tests_workflow_cancels.blood`.

| # | their test | ours | status | evidence |
|---|---|---|---|---|
| 1 | `single_timer` (incremental case) | `wt_single_timer` | matched | Lane 1; the upstream rstest has 4 cases → 2 Blood tests |
| 2 | `single_timer` (replay case) | `wt_single_timer_replay` | matched | Lane 1 (case split, see row 1) |
| 3 | `parallel_timer_test_across_wf_bridge` | `wt_parallel_timer_test_across_wf_bridge` | matched | Lane 1 |
| 4 | `timer_cancel` | `wt_timer_cancel` | matched | Lane 1 |
| 5 | `cancel_timer_before_sent_wf_bridge` | `wt_cancel_timer_before_sent_wf_bridge` | matched | Lane 1 |
| 6 | `simple_timer_fail_wf_execution` | `wt_simple_timer_fail_wf_execution` | matched | Lane 1 |
| 7 | `single_activity_completion` (incremental case) | `wt_single_activity_completion` | matched | Lane 1 |
| 8 | `single_activity_completion` (`incremental_activity_failure` case) | `wt_single_activity_completion_failure` | matched | Lane 1 (case split, see row 7) |
| 9 | `signal_activation_has_originating_event_id` | `wt_signal_activation_has_origining_event_id` | different (name) | Lane 1 — ours spells *origining*; upstream spells *originating*. Same leg, renamed because the bare name is shared with the package namespace |
| 10 | `two_signals` | `wt_two_signals` | matched | Lane 1 |
| 11 | `complete_activation_with_failure` | `wt_complete_activation_with_failure` | matched | the GAP-3/4/5 table below — "reshapes to their 3-action list" |
| 12 | `scheduled_activity_cancellation_try_cancel` | `wt_scheduled_activity_cancellation_try_cancel` | matched | GAP-5 (the `SkipOutstanding` family) |
| 13 | `scheduled_activity_cancellation_abandon` | `wt_scheduled_activity_cancellation_abandon` | matched | GAP-5 (the `SkipOutstanding` family) |
| 14 | `started_activity_cancellation_abandon` | `wt_started_activity_cancellation_abandon` | matched | GAP-5 (the `SkipOutstanding` family) |
| 15 | `scheduled_activity_timeout` | `wt_scheduled_activity_timeout` | matched | GAP-5 (the `SkipOutstanding` family) |
| 16 | `started_activity_timeout` | `wt_started_activity_timeout` | matched | GAP-5 (the `SkipOutstanding` family) |
| 17 | `cancelled_activity_timeout` | `wt_cancelled_activity_timeout` | matched | GAP-5 (the `SkipOutstanding` family) |
| 18 | `scheduled_activity_cancellation_try_cancel_task_canceled` | `wt_scheduled_activity_cancellation_try_cancel_task_canceled` | matched | GAP-5 (the `SkipOutstanding` family) |
| 19 | `started_activity_cancellation_try_cancel_task_canceled` | `wt_started_activity_cancellation_try_cancel_task_canceled` | matched | GAP-5 (the `SkipOutstanding` family) |
| 20 | `scheduled_activity_cancellation_wait_for_cancellation` | `wt_scheduled_activity_cancellation_wait_for_cancellation` | matched | GAP-5 (the `SkipOutstanding` family) |
| 21 | `started_activity_cancellation_wait_for_cancellation` | `wt_started_activity_cancellation_wait_for_cancellation` | matched | GAP-5 (the `SkipOutstanding` family) |
| 22 | `abandoned_activity_ignores_late_events` | `wt_abandoned_activity_ignores_late_events` | matched | the GAP-3/4/5 table below — "workaround step removed" (the upstream rstest cases fold into one test) |
| 23 | `activity_not_canceled_when_also_completed_repro` | `wt_activity_not_canceled_when_also_completed_repro` | matched | Lane 1 |
| 24 | `activity_not_canceled_on_replay_repro` | `wt_activity_not_canceled_on_replay_repro` | matched | Lane 1 |
| 25 | `tries_cancel_of_completed_activity` | `wt_tries_cancel_of_completed_activity` | matched | Lane 1 |
| 26 | `jobs_are_in_appropriate_order` | `wt_jobs_are_in_appropriate_order` | matched | Lane 1 |
| 27 | `ignorable_events_are_ok` | `wt_ignorable_events_are_ok` | matched | Lane 1 |
| 28 | `lang_internal_flags` | `wt_lang_internal_flags` | matched | Lane 1 |
| 29 | `core_internal_flags` | `wt_core_internal_flags` | matched | Lane 1 — **note**: Lane 7 (`b533a55`) changed the expected flag count 4 → 5; the mirror-test was updated, the verdict unchanged |
| 30 | `post_terminal_commands_are_retained_when_not_replaying` | `wt_post_terminal_commands_are_retained_when_not_replaying` | matched | the GAP-3/4/5 table below — the flag-set / not-replaying case |
| 31 | `post_terminal_commands_are_retained_when_replaying_and_flag_set` | `wt_post_terminal_commands_are_retained_when_replaying_and_flag_set` | matched | the GAP-3/4/5 table below — the flag-set / replaying case |
| 32 | `post_terminal_commands_are_not_retained_when_replaying_and_flag_not_set` | `wt_post_terminal_commands_are_not_retained_when_replaying_and_flag_not_set` | matched | the GAP-3/4/5 table below — the GAP-4 oracle (added by `4f49aef`, after PR #31) |
| 33 | `workflow_update_random_seed_on_workflow_reset` | `wt_workflow_update_random_seed_on_workflow_reset` | matched | Lane 1 |
| 34 | `wft_timeout_repro` | `wt_wft_timeout_repro` | matched | Lane 1 |
| 35 | `default_wft_fail_cause_is_worker_unhandled` | `wt_default_wft_fail_cause_is_worker_unhandled` | matched | Lane 1 |
| 36 | `completions_carry_workflow_resource_id` | `wt_completions_carry_workflow_resource_id` | matched | Lane 1 |
| 37 | `use_compatible_version_flag` (the activity leg) | `wt_use_compatible_version_flag` | different (partial) | Lane 1 — the upstream rstest is 3 intents × 2 task queues × 3 command types; only the **activity** leg is ported. The `ContinueAsNew` and `StartChildWorkflowExecution` legs are deferred (those machines are not in the tree) |
| 38 | `timer_then_cancel_req` | `wt_timer_then_cancel_req` | matched | the cancel-workflow machine table below — "matched — the `Cancel` ending now issues `CancelWorkflowExecution`". The replay `Fail` ending is **still deferred** (that section says so) |
| 39 | `timer_then_cancel_req` (the replay `AllHistory` case) | `wt_timer_then_cancel_req_replay` | matched | the cancel-workflow machine table below — matched for `Complete` and `Cancel`; the `Fail` ending is deferred |
| 40 | `workflow_failures_only_reported_once` | `wt_workflow_failures_only_reported_once` | matched | the GAP-3/4/5 table below — "driver restart semantics + attempt-dedup ported" (added by `5309504`, after PR #31) |

**Reconstruction totals: 38 matched · 2 different · 0 deferred**, over 40 rows.

The 40 rows are 38 upstream tests: `single_timer` (4 rstest cases → 2 rows),
`single_activity_completion` (2 cases → 2 rows), `timer_then_cancel_req` (2 cases → 2 rows)
and 36 one-case tests. The `post_terminal_commands_*` family is 3 upstream tests and 3 rows.

**Caveats a reader must carry:**

- **7 legs run against run-retention, not `max_cached_workflows = 1`** (GAP-9, the divergence
  note above). Their SETUP differs; their assertions do not. The GAP-9 count of "7 tests" is
  the CLONE-MAP's own number, taken from the Lane 1 divergence note; the reconstruction does
  not re-derive which seven from the tree. Only three carry an explicit "their test sets
  `max_cached_workflows = 1`" comment in `core_tests_workflow_tasks.blood`:
  `wt_signal_activation_has_origining_event_id`, `wt_tries_cancel_of_completed_activity` and
  `wt_jobs_are_in_appropriate_order`. They are counted as `matched` here because the
  CLONE-MAP's own verdict is "assertions unchanged"; the setup divergence is recorded above,
  not folded into the status. **The seven-name list needs the lane owner to confirm.**
- **`use_compatible_version_flag` is counted `different (partial)`**, not `matched`: one of the
  three upstream command families is ported, two are deferred. The upstream row is a *leg*
  (the activity one) and the port covers it; the deferred siblings are named in the commit
  that shipped it (`ec406d9`).
- **`wt_timer_then_cancel_req_replay` is `matched` for two of its three endings**; the
  upstream rstest has a third (`Fail`) ending that is still deferred. Counting it `matched`
  follows the cancel-workflow machine section, which is the lane's own verdict.

## M6 — the cancel-workflow command machine (2027-01-01, `packages/core`)

The command half of workflow cancellation. The engine already turned
`WorkflowExecutionCancelRequested` into a `CancelWorkflow` activation job; lang's
`CancelWorkflowExecution` command had no machine and returned a nondeterminism error. Shipped
(`blood check` clean, `blood lint` 130 — baseline, 0 new — **424 workspace tests pass**, up from
420, with 22 gated skips). Offline only (mock poll harness). Branch: `feat/cancel-workflow-machine`.

| file | their source |
|---|---|
| `cancel_workflow_machine.blood` (new, 192 LOC) | `machines/cancel_workflow_state_machine.rs` — the `fsm!` block (3 states / 3 events / 3 transitions), `cancel_workflow(attribs)`, both `TryFrom` conversions, the empty `adapt_response` |
| `machines.blood` | the `Machines::CancelWorkflow` variant + its five dispatch arms (`was_cancelled_before_sent` is `false` — no `Cancel` transition); `CANCEL_WORKFLOW_TRANSITIONS` |
| `workflow_machines.blood` | the `CancelWorkflowExecution` arm of `handle_driven_results` (`cancel_workflow` + `add_terminal_command`) |
| tests | `machines_tests.blood` (+2: the 3-row coverage driver, both directions, and the constructor's `details` copy); `core_tests_workflow_cancels.blood` (the three deferred legs, plus the replay `Cancel` ending) |

Their table → ours (`CANCEL_WORKFLOW_TRANSITIONS`, 3/3/3, one walk, observed == table both ways):

| from | event | to |
|---|---|---|
| `Created` | `Schedule` | `CancelWorkflowCommandCreated` |
| `CancelWorkflowCommandCreated` | `CommandCancelWorkflowExecution` | `CancelWorkflowCommandCreated` |
| `CancelWorkflowCommandCreated` | `WorkflowExecutionCanceled` | `CancelWorkflowCommandRecorded` |

`CancelWorkflowCommandRecorded` is the only final state (no outgoing transitions). `Schedule`
produces no command — their `on_schedule` returns `TransitionResult::default()`; the server
command is built outside the FSM.

Parity oracle — their `core_tests/workflow_cancels.rs` by name, driven through the mock harness:

| their test | the port | status |
|---|---|---|
| `timer_then_cancel_req` (incremental, complete / fail / cancel) | `wt_timer_then_cancel_req` | matched — the `Cancel` ending now issues `CancelWorkflowExecution` |
| `timer_then_cancel_req` (replay, `AllHistory`) | `wt_timer_then_cancel_req_replay` | matched for `Complete` and `Cancel` (the 4th leg that fell out once the machine landed) |
| `timer_then_cancel_req_then_timer_then_cancelled` | `wt_timer_then_cancel_req_then_timer_then_cancelled` | matched |
| `immediate_cancel` | `wt_immediate_cancel` | matched (`ToTaskNum(1)`, one activation: `InitializeWorkflow` + `CancelWorkflow`) |

Still deferred (dated, not this machine): the replay `Fail` ending of `timer_then_cancel_req`.
Its history ends in `WorkflowExecutionFailed`, which the replay path reports as a failure of the
*task*, not a `FireTimer` + `CancelWorkflow` job. The fail-workflow machine already exists; this
is the outstanding-task / replay-terminal gap noted on `wt_drive_opts`, not a missing command
machine.

Divergences:

- 2027-01-01 — **The `fsm!` block is hand-rolled** (core-evaluation §5, as for complete/fail): a
  `CancelWorkflowState` / `CancelWorkflowEvent` enum, one `match (state, event)` in
  `cancel_workflow_on_event`, a non-generic `CancelWFTransition`, and the
  `CANCEL_WORKFLOW_TRANSITIONS` const table.
- 2027-01-01 — **Their empty `CancelWorkflowCommand` enum is a `()` command slot.** No transition
  produces a command (their `TransitionResult::default()`). Blood has no empty enum, so the
  transition's command list is `Vec<()>` and is always empty. The server command is
  `cancel_wf_command_attributes` (their `From<CancelWorkflowExecution> for command::Attributes` —
  `details` copies straight through, unlike complete-workflow's single-payload wrap).
- 2027-01-01 — **Their `expect` string is a copy-paste and is not reproduced.**
  `cancel_workflow` says `expect("Scheduling continue as new machine doesn't fail")`. `Schedule`
  from `Created` cannot fail; the constructor's fallback matches the complete/fail machines
  rather than panicking with the wrong machine's name.
- 2027-01-01 — **The history-event nondeterminism message drops `{e}`.** Their
  `TryFrom<HistEventData>` interpolates the event. The complete/fail machines already use the
  static string; this machine does too.
- 2027-01-01 — **The machine's value types are `@derive(Copy)`** (lint's `unmarked_copy` advice).
  `Created` carries no payload, so the state, the event, and the machine are all Copy — a
  Blood-only difference, no behavioral one.

## M6 L0-k — history fixture substrate (2027-01-01, `packages/core`)

Shipped: the history-builder gaps Lane 1 had copied locally, plus the `TimerStarted` id stamp.
`blood check` clean, `blood lint` 130 (baseline, 0 new), **425 workspace tests pass** (424 + the
regression), 22 gated skips. Offline. Branch: `feat/l0k-fixtures`.

| file | their source |
|---|---|
| `history_builder.blood` | `replay/history_builder.rs` (`add_*` gaps) + the Lane 1 subset of `replay/canned_histories.rs` |
| `history_builder_tests.blood` | the `TimerStarted` id regression (`add_by_type` + `add_timer_fired("7")` → FireTimer seq 7) |
| `core_tests_workflow_tasks.blood` / `core_tests_workflow_cancels.blood` | call sites only — local `wt_canned_*` copies deleted |

`add_*` gap (the nine names from M6-PLAN):

| name | status |
|---|---|
| `add_activity_task_cancel_requested` | ported (sets `workflow_task_completed_event_id`, their method) |
| `add_cancelled` | ported |
| `add_continued_as_new` | ported |
| `add_local_activity_cancel_marker` | ported |
| `add_local_activity_fail_marker` | ported |
| `add_local_activity_marker` | ported — the result-marker body was already the success case; it now calls this |
| `add_local_activity_result_marker_with_time` | ported |
| `add_wfe_started_with_wft_timeout` | already-had |
| `add_workflow_execution_timed_out` | ported |

Two extra helpers the canned histories inline in Rust (not `history_builder.rs` methods):
`add_activity_task_canceled`, `add_activity_task_timed_out`.

Fixture count for the M6-PLAN refresh: **27/42** of their `pub fn` canned histories (was 8/42
on this base, counting only names that exist in `canned_histories.rs`). Ours also has
`canned_three_wfts_then_heartbeats` (their `history_update` test helper, not a canned history),
so the file has 28 `canned_*` functions. Not ported (ride with their lanes): `single_timer_wf_completes`,
`workflow_fails_with_failure_two_different_points`, `single_local_activity`, `lots_of_big_signals`,
`timer_then_continue_as_new`, `activity_double_resolve_repro`, the six `single_child_workflow*`,
`cancel_child_workflow_before_started_event`, `two_local_activities_one_wft`, `write_hist_to_binfile`.

Moved (Lane 1 local name → canonical):

| local | canonical |
|---|---|
| `wt_add_cancelled` | `add_cancelled` |
| `wt_add_activity_task_cancel_requested` | `add_activity_task_cancel_requested` |
| `wt_add_activity_task_canceled` | `add_activity_task_canceled` |
| `wt_add_activity_task_timed_out` | `add_activity_task_timed_out` |
| `wt_canned_two_signals` | `canned_two_signals` |
| `wt_canned_workflow_fails_with_failure_after_timer` | `canned_workflow_fails_with_failure_after_timer` |
| `wt_canned_timer_cancel_req_base` | `canned_timer_cancel_req_base` (priv; their `timer_cancel_req_then`) |
| `wt_canned_timer_wf_cancel_req_cancelled` | `canned_timer_wf_cancel_req_cancelled` |
| `wt_canned_timer_wf_cancel_req_completed` | `canned_timer_wf_cancel_req_completed` |
| `wt_canned_timer_wf_cancel_req_failed` | `canned_timer_wf_cancel_req_failed` |
| `wt_canned_timer_wf_cancel_req_do_another_timer_then_cancelled` | `canned_timer_wf_cancel_req_do_another_timer_then_cancelled` |
| `wt_canned_immediate_wf_cancel` | `canned_immediate_wf_cancel` |
| `wt_canned_cancel_scheduled_activity` | `canned_cancel_scheduled_activity` |
| `wt_canned_scheduled_activity_timeout` | `canned_scheduled_activity_timeout` |
| `wt_canned_started_activity_timeout` | `canned_started_activity_timeout` |
| `wt_canned_scheduled_cancelled_activity_timeout` | `canned_scheduled_cancelled_activity_timeout` |
| `wt_canned_cancel_scheduled_activity_abandon` | `canned_cancel_scheduled_activity_abandon` |
| `wt_canned_cancel_started_activity_abandon` | `canned_cancel_started_activity_abandon` |
| `wt_canned_cancel_scheduled_activity_with_activity_task_cancel` | `canned_cancel_scheduled_activity_with_activity_task_cancel` |
| `wt_canned_cancel_started_activity_with_activity_task_cancel` | `canned_cancel_started_activity_with_activity_task_cancel` |
| `wt_canned_cancel_scheduled_activity_with_signal_and_activity_task_cancel` | `canned_cancel_scheduled_activity_with_signal_and_activity_task_cancel` |
| `wt_canned_cancel_started_activity_with_signal_and_activity_task_cancel` | `canned_cancel_started_activity_with_signal_and_activity_task_cancel` |
| `wt_canned_cancel_not_sent_when_also_complete_repro` | `canned_cancel_not_sent_when_also_complete_repro` |
| `wt_canned_unsent_at_cancel_repro` | `canned_unsent_at_cancel_repro` |

Left in the lane file: `wt_canned_timer_then_wf_completed` (not a `canned_histories` function —
the inline history of `cancel_timer_before_sent_wf_bridge`), plus `wt_add_activity_task_failed_with`
/ `wt_add_activity_task_timed_out_with` / `wt_modify_event` (test-body mutators, not fixtures).

Divergences:

- 2027-01-01 — **`add_by_type(.TimerStarted)` still builds an empty `timer_id`** (their
  `default_attribs` does too). Our timer machine matches `TimerFired.timer_id` to the command
  seq; a server copies that id onto `TimerStarted` as well. `add_timer_fired` and
  `add_timer_canceled` stamp the id onto the started event when it is empty, so a history built
  the reference's way (`add_by_type` then `add_timer_fired(id, id)`) carries the id on both
  events. Callers that already know the id use `add_timer_started`. Proof:
  `add_by_type_timer_started_keeps_id_for_fired_matching` — bare `add_by_type` stays `""`, after
  `add_timer_fired(..., "7")` the started event is `"7"`, and the machines emit `FireTimer` seq 7.
- 2027-01-01 — **`add_local_activity_marker` takes `complete_time` instead of a `FnOnce` mutator.**
  Blood cannot store a capturing closure. The only named caller that mutates sets `complete_time`;
  the other fields stay at the same defaults their closure starts from.
- 2027-01-01 — **Canned timer histories call `add_timer_started` rather than `add_by_type`.**
  Their `canned_histories` use `add_by_type(TimerStarted)` and rely on an empty id. Ours record
  the id the fired/canceled event will carry, which is what the stamp also repairs for the
  remaining `add_by_type` call sites.

## M6 L0-k tail — the last canned histories (2027-01-01, `packages/core`)

Shipped: the 15 canned histories L0-k left, plus the canonicalization of Lane 3's local child
fixtures. `blood check` clean, `blood lint` 130 (baseline, 0 new), **698 workspace tests pass**
(684 + the 14 new smoke legs). Offline. Branch: `feat/l0k-tail`.

| file | their source |
|---|---|
| `history_builder.blood` | the 15 remaining `replay/canned_histories.rs` fixtures + `add_child_wf_failed` / `add_child_wf_cancelled` / `wft_start_time` |
| `canned_histories_tests.blood` (new) | one smoke leg per fixture family (the fixture builds; the builder's invariants hold; the event-type sequence matches their doc-comment list) |
| `core_tests_child_workflows.blood` | fixture-call lines only — the lane's local child fixtures deleted |
| `event_groups_tests.blood` | fixture-call line only — `eg_try_cancelled_child_history` deleted |

Fixture count: **41/42** of their `pub fn` canned histories (was 27/42). The only one left is
`write_hist_to_binfile` — file IO (serialized proto bytes to a path), another lane's.
`canned_three_wfts_then_heartbeats` is ours alone (their `history_update` test helper), so the
file holds 42 `canned_*` functions. Every `add_*` of their `history_builder.rs` (39/39) is present,
plus ten the canned histories need (`add_activity_task_canceled` / `_failed` / `_timed_out`,
`add_child_wf_cancelled` / `_completed` / `_failed` / `_started`, `add_local_activity_marker_at`,
`add_start_child_wf_initiated`, `add_timer_canceled`).

Bonus leg — the deferred ledger's `activity_timeout_no_double_resolve`
(`core_tests/activity_tasks.rs`) was blocked on exactly the unported `activity_double_resolve_repro`
fixture ("the unported `activity_double_resolve_repro` canned history + a workflow activation").
With the fixture landed, the leg ports: the activity is cancelled *and* times out, and lang must
see exactly one resolution. It lives in `canned_histories_tests.blood` (it is the fixture's leg,
not an activity-worker leg) and drives the same `wt_drive` harness the workflow-task legs use.
The other deferred `activity_tasks.rs` legs are blocked on other gaps (the heartbeat manager,
the run cache, eager activities, the hung-RPC seam), not on fixtures.

Ported (by name):

| fixture | their source |
|---|---|
| `single_timer_wf_completes` | `canned_histories::single_timer_wf_completes` |
| `single_local_activity` | `canned_histories::single_local_activity` |
| `timer_then_continue_as_new` | `canned_histories::timer_then_continue_as_new` |
| `lots_of_big_signals` | `canned_histories::lots_of_big_signals` |
| `activity_double_resolve_repro` | `canned_histories::activity_double_resolve_repro` |
| `two_local_activities_one_wft` | `canned_histories::two_local_activities_one_wft` |
| `single_child_workflow` | `canned_histories::single_child_workflow` |
| `single_child_workflow_fail` | `canned_histories::single_child_workflow_fail` |
| `single_child_workflow_signaled` | `canned_histories::single_child_workflow_signaled` |
| `single_child_workflow_cancelled` | `canned_histories::single_child_workflow_cancelled` |
| `single_child_workflow_abandon_cancelled` | `canned_histories::single_child_workflow_abandon_cancelled` |
| `single_child_workflow_try_cancelled` | `canned_histories::single_child_workflow_try_cancelled` |
| `cancel_child_workflow_before_started_event` | `canned_histories::cancel_child_workflow_before_started_event` |

Already-had: `workflow_fails_with_failure_two_different_points` (L0-k landed it with the Lane-1
canonicalization; the event sequence matches theirs exactly).

Canonicalized (lane-local → canonical, "move, don't duplicate"):

| local | canonical |
|---|---|
| `cw_single_child_workflow` (`core_tests_child_workflows.blood`) | `canned_single_child_workflow` |
| `cw_single_child_workflow_fail` | `canned_single_child_workflow_fail` |
| `cw_single_child_workflow_cancelled` | `canned_single_child_workflow_cancelled` |
| `cw_single_child_workflow_try_cancelled` (dead code there) | `canned_single_child_workflow_try_cancelled` |
| `eg_try_cancelled_child_history` (`event_groups_tests.blood`) | `canned_single_child_workflow_try_cancelled` |

Left in the lane files: `cw_cancel_ack_history` (their `child_cancel_wait_requested_resolves_on_acknowledgment`
builds the history *inline*, parameterized by three flags — not a canned history),
`cw_single_child_workflow_start_fail` (their `integ_tests/workflow_tests/child_workflows.rs`,
not `replay/canned_histories.rs`), and `eg_cancel_timer_history` / `eg_cancel_activity_history`
(the same lane's own shapes).

Divergences:

- 2027-01-01 — **`lots_of_big_signals` fills its payloads deterministically.** Theirs draws
  random bytes from a thread-local RNG for each of the five ~1 MiB payloads per workflow task;
  ours cycles a fixed byte pattern (seeded per signal) so the history is reproducible. The
  payload *size* (1 MiB) matches — the fixture only needs large payloads.
- 2027-01-01 — **The child-workflow fixtures record the child's run id as `"child-run"`.**
  Their `canned_histories::start_child_wf_preamble` leaves it empty
  (`WorkflowExecution { workflow_id, ..Default::default() }`), but their
  `core_tests/child_workflows.rs` builds the *same* child-started shape inline with
  `run_id: "child-run"`, and the lane's worker-driven leg asserts that run id. The canonical
  fixtures carry it (`CANNED_CHILD_RUN_ID`) so the lane's assertion still holds.
- 2027-01-01 — **`add_child_wf_failed` / `add_child_wf_cancelled` / `wft_start_time` are ours.**
  Their `history_builder.rs` has no such methods (their canned histories inline the
  attributes); the fixtures need the names.

## M6 L0-g — activity heartbeat machinery (2027-01-01, `packages/core` + `packages/client`)

The activity heartbeat stack: throttle state, the lang → worker → `RecordActivityTaskHeartbeat`
path, and the local heartbeat / start-to-close timers. `blood check` clean. Branch:
`feat/l0g-heartbeats`.

| file | their source |
|---|---|
| `packages/core/activity_heartbeat.blood` (new) | `worker/activities/activity_heartbeat_manager.rs` (`ActivityHeartbeatManager`, `HeartbeatStreamState`, `ActivityHeartbeatError`) + `ActivityLocalTimers` from `worker/activities.rs` |
| `packages/core/activities.blood` | `record_heartbeat` / `complete` / `poll` / `shutdown` now go through the manager; local timeouts are deadlines the next poll turns into a `TimedOut` cancel |
| `packages/core/activity_heartbeat_tests.blood` (new) | the 7 `activity_heartbeat_manager.rs` tests by name, the 4 heartbeat legs of `activities.rs` `mod tests`, and `complete_act_with_fail_includes_latest_heartbeat` |
| `packages/client/activity_rpc.blood` (new) | `grpc.rs` `proxier!` for `record_activity_task_heartbeat` and `record_activity_task_heartbeat_by_id` |
| `packages/client/activity_rpc_tests.blood` (new) | the proxier tag: neither RPC is `IsUserLongPoll` (30s deadline, not 70s) |
| `packages/core/worker.blood` | comment only — `Worker.record_activity_heartbeat` already called `ActivityTaskManager.record_heartbeat`; that call is now the real throttle path |

What was stubbed and is now real:

- Heartbeat throttling. A heartbeat used to call `RecordActivityTaskHeartbeat` immediately. The first report for a token is still immediate; later ones inside the window (80% of `heartbeat_timeout`, or the 30s default when the server sends 0, capped at 60s) are stored and flushed when the window ends.
- `last_heartbeat_details` on the outstanding activity is the latest lang report, independent of whether it has been flushed. A failure request carries those details. `activity_failure_request_includes_last_heartbeat_details` was already a real `WorkerClient.fail_activity_task` assertion (not fake-fed); the runtime path is now `complete_act_with_fail_includes_latest_heartbeat` (50 lang heartbeats, 1 RPC with `[1]`, failure carries `[50]`).
- Local heartbeat and start-to-close timers. A due timer is a `TimedOut` cancel with `is_not_found`, so completion does not report the attempt. A heartbeat ack resets only the heartbeat timer.
- A heartbeat response of cancel / pause / reset / not-found is queued for the next poll. Payload-too-large self-fail is still deferred (no payload-limit layer).

Activity machine: no heartbeat rows. `ActivityMachine` is 12 states / 12 events / 29 transitions (`ACTIVITY_TRANSITIONS`). Heartbeats are not history events and not commands — they never enter that FSM. The coverage driver already walks every row both ways. Nothing to extend. Lane 4's activity-machine work is unaffected.

Parity oracle:

| their test | the port | status |
|---|---|---|
| `process_heartbeats_and_shutdown` | same name | matched |
| `send_heartbeats_less_frequently_than_throttle_interval` | same name | matched |
| `process_tight_loop_and_shutdown` | same name | matched |
| `report_heartbeat_after_timeout` | same name | matched |
| `evict_works` | same name | matched |
| `evict_immediate_after_record` | same name | matched |
| `no_flush_on_successful_completion` | same name | matched |
| `activity_local_timers_start_to_close_wins_despite_resets` | same name | matched |
| `local_timeouts` | same name | matched |
| `local_timeout_heartbeating` | same name | matched |
| `start_to_close_fires_when_heartbeat_timeout_shorter` | same name | matched |
| `per_worker_ratelimit` | `packages/core/poll_rate_limiter_tests.blood::per_worker_ratelimit` | matched — the leg landed in the RATE-LIMITER slice (`poll_rate_limiter_tests.blood::per_worker_ratelimit`, two polls, ≥ 0.5 s apart and < 1 s — `Clock.Test` is exact where their `>` includes scheduler overhead); this table is the HEARTBEAT slice, and "not this slice" was a booking pointer, not an absence (leg-inventory 2027-01-02) |
| `complete_act_with_fail_includes_latest_heartbeat` | same name, scripted RPC | matched |
| `activity_failure_request_includes_last_heartbeat_details` | already in `worker_client_tests.blood` | matched (client encoding; runtime path is the test above) |

Lane 4 can now port, against this manager:

- `heartbeats_report_cancels_only_once`, `many_concurrent_heartbeat_cancels`, `can_heartbeat_acts_during_shutdown`, `activity_cancellation_still_flushes_latest_heartbeat`, `heartbeat_response_can_be_paused` — the cancel/pause/reset queue and `hb_evict(should_flush)` are real.
- `activity_failure_distinguishes_no_heartbeat_from_empty_heartbeat` — a heartbeat always stores `Some`, including an empty vec.
- The oversized-heartbeat family landed with the payload-limit layer (see §"Payload limits"). The manager self-fails on a client-side size rejection; other non-`NotFound` heartbeat errors are still a warn.
- `worker/heartbeat.rs` (worker heartbeat RPC, worker-command queue) is not this slice. It needs `worker.blood`, which L0-b owns.

Live: skipped. The legs are throttle timing and a failure request; they do not need a long-running activity on 127.0.0.1:7233.

Divergences:

- 2027-01-01 — **The heartbeat manager is lazy, not a spawned stream.** Their `tokio::spawn` + `tokio::time::sleep` is deadlines on `std.sys.Clock`, pumped by `hb_pump` / `activity_heartbeat_pump` / `poll` / `record_heartbeat` / `complete` / `shutdown`. Tests advance `Clock.Test` and pump where their sleep would have polled the task (same precedent as the local-activity manager).
- 2027-01-01 — **A synchronous report sees elapsed 0.** Their spawned report always observes a positive `Instant` elapsed, so the throttle sleep is `interval - elapsed`. A pump in the same instant would collapse that to 0 and forget the token before the next record (`process_tight_loop_and_shutdown` would send 50 RPCs). Elapsed 0 keeps the full interval.
- 2027-01-01 — **`mul_f64(0.8)` is integer `* 4 / 5`.** Truncation matches their float for every nanosecond count a prost duration can carry.
- 2027-01-01 — **Start-to-close wins a tie** with the heartbeat timer. Their `select!` is unbiased when both are ready in one poll. The regression (`start_to_close_fires_when_heartbeat_timeout_shorter`) is heartbeat winning exclusively; preferring start-to-close is the safe side of that tie.
- 2027-01-01 — **Shutdown poll on `Clock.Test` needs `Shutdown.trigger()`.** `initiate_shutdown` closes the slot dealer. `SlotDealer.acquire` then sleeps until `Shutdown` fires; on `Clock.Test` that sleep never elapses unless the test triggers shutdown. Their cancel token is that signal.
- 2027-01-01 — **Worker heartbeat (`worker/heartbeat.rs`) is not ported.** Different subsystem, and it would edit `worker.blood` (L0-b's file). The activity path did not need it.
- 2027-01-01 — **`Worker.record_activity_heartbeat`'s comment was the only `worker.blood` edit.** The function already forwarded to the activity manager. Flagged so L0-b can ignore the comment-only diff.
## M6 L0-b — run cache + eviction (2027-01-01, `packages/core`)

Shipped: the real run cache (bounded LRU over retained machines) + the faithful eviction
lifecycle + `max_cached_workflows` `WorkerConfig` plumbing — the lane-0 item that unblocks the
cache/eviction legs of Lanes 2-3. **21 worker-level legs ported by name** into the new
`run_cache_tests.blood` (the cache/eviction family + the LA-cancel family from
`core_tests/workflow_tasks.rs`). `blood check` clean, `blood lint` 130 (baseline, 0 new),
**446 offline / 463 live** workspace tests pass. Branch: `m6-l0b-run-cache-eviction`.

| file | their source |
|---|---|
| `packages/core/run_cache.blood` (new, 251) | `worker/workflow/run_cache.rs` (`RunCache`'s LRU + the `max_cached_workflows` sizing) + `managed_run.rs`'s eviction helpers (`RequestEvictMsg`, `EvictionRequestResult`, `is_only_eviction`) |
| `packages/core/workflows.blood` | `managed_run.rs`'s cache/eviction lifecycle — issuance (`wf_issue_next_eviction` / `wf_issue_for_run` ← their `update_to_acts`'s None branch + the `LocalActivityCancelProcessed` wake), the completion's cache decisions (their `instantiate_or_update` / `process_post_activation`), the FailedFetch arms (incl. reactive issuance at the poll-level arm), the eviction-activation buffered report (`wf_eviction_report_buffered` ← `prepare_complete_resp`), the local-resolution discard (`workflows_notify_local_result` ← `_local_resolution`), the buffered-task pop (`wf_pop_buffered_for_slot` ← `finish_activation` + `reconcile_buffered`), the shutdown drains |
| `packages/core/workflow_machines.blood` | `add_terminal_command`'s `indicate_terminating` (workflow_machines.rs:1842 — the missing piece the queued-LA-completion leg exposed) |
| `packages/core/worker.blood` | `WorkerConfig.validate`'s `max_cached_workflows > 0` lift + `Worker.request_workflow_eviction` |
| `packages/core/run_cache_tests.blood` (new, ~2.3k) | the 21 `core_tests/workflow_tasks.rs` legs below, through the L0-a mock harness |

### Eviction-state mapping (their `ManagedRun` + `RunCache` → ours)

| theirs | ours |
|---|---|
| `RunCache.runs: LruCache<run_id, ManagedRun>` (size `max_cached_workflows`, else 1) | `WorkflowsState.lru: RunLru` + `WorkflowsState.retained: Map<run_id, WorkflowMachines>`; `0` keeps the M4c unbounded retention (divergence below) |
| `ManagedRun.trying_to_evict: Option<RequestEvictMsg>` | `WorkflowsState.evictions: Map<run_id, RequestEvictMsg>` (the `activation_outstanding` marker rides the message) |
| `ManagedRun.activation.is_some()` + `activation_is_eviction()` | `OutstandingWft.activation_kind = .Eviction` + `OutstandingWft.activation_outstanding` |
| their buffered-WFT queue + `runs.remove`'s buffered-task return | `WorkflowsState.buffered: Map<run_id, PermittedWFT>` (FIFO) + `evict_hint` (the evicted run's own task first) |
| the async issuance stream (the `wf_poll` wake) | the poll-top issuance pull (`wf_issue_next_eviction` at `next_workflow_activation`'s head) |
| `waiting_on_la` / the undelivered-cancel hold | `la_has_undelivered_cancels` — the hold clears when the cancel is dispatched |

### Divergences

- 2027-01-01 — **`max_cached_workflows == 0` preserves the status quo**: unbounded retention
  (the M4c stand-in), NO zero-mode auto-eviction. Their `0`-mode evicts each run once its WFT
  completes (LRU size 1 — run_cache.rs's "0 size mode" comment). Legs that rely on their 0-mode
  auto-eviction request eviction explicitly via `Worker.request_workflow_eviction`; `> 0` engages
  the LRU cache + eviction machinery.
- 2027-01-01 — **the buffered queue is a `std.Map<str, PermittedWFT>`** (FIFO by insertion), not
  their reconcile-driven collection. "The evicted run's own task first" is the `evict_hint` set
  at the eviction's completion.
- 2027-01-01 — **pop-before-reconcile**: `wf_pop_buffered_for_slot` reconciles the buffer and
  pops one task at the top of each poll iteration, mirroring their call site
  (workflow_stream.rs:231 + `process_post_activation`).
- 2027-01-01 — **stale-eviction sweep**: `wf_issue_next_eviction` sweeps eviction entries whose
  run left both maps at the top of every issuance (their `runs.remove` takes the request with
  it); `run_lru_remove` on the drop paths.
- 2027-01-01 — **the completion's pre-apply page-fetch gate has no replaying condition** (their
  managed_run.rs:563: `!ready_to_apply_next_wft`). The first port gated it on
  `wfm.replaying && !ready`, which broke `ensure_fetching_fail_during_complete_sends_task_failure`
  (`previous_started=0` → `replaying=false`). Now `!forced_failure && !wm_ready_to_apply_next_wft`.
- 2027-01-01 — **eviction completions report buffered WFT output** (their `_process_completion`'s
  eviction branch → `prepare_complete_resp`): `wf_eviction_report_buffered` — gated on
  no-jobs-waiting / replaying / query-playback / past-terminal;
  `force_create_new_workflow_task = eviction_has_output && outstanding_las`.
- 2027-01-01 — **the local-resolution discard** (their `_local_resolution`'s discard branch,
  managed_run.rs:~937): a resolution arriving while the run's eviction activation is outstanding
  — or while the eviction is withheld — is thrown away with the run. Without it the LA-cancel
  resolution would re-classify the task's activation kind and overwrite the eviction activation.
- 2027-01-01 — **`add_terminal_command` indicates terminating** (workflow_machines.rs:1842):
  `wm_add_terminal_command` now calls `lad_indicate_terminating`, so a queued (never-dispatched)
  LA no longer holds a completing run's WFT response. Exposed by
  `queued_la_cancelled_by_workflow_completion_does_not_surface`.
- 2027-01-01 — **the withheld-poll → ShutDown adaptation**: their pending `wf_poll` (issuance
  withheld, the stream awaiting a cancel delivery) becomes a workflow poll whose top runs the
  issuance and ends in `PollError::ShutDown` on the dry mock queue. The side effect
  (`la_workflows_have_shutdown` flag) is harmless to the cancel paths.
- 2027-01-01 — **`eviction_requested_during_activation_cancels_la_before_evicting` ports only the
  `before_heartbeat_deadline` case**: `StartHeartbeatTimeout` is deferred (their
  `tokio::spawn + sleep`); the observable completion is identical.
- 2027-01-01 — **CompletionExpect checks command TYPES only**: their `completion_mock_fn`'s deep
  marker asserts (seq/activity_id/activation_index/result/force flag) have no harness sink — the
  closest is `CompletionExpect { command_types: [...], check_commands: true }`.
- 2027-01-01 — **`lots_of_workflows` runs at `max_cached_workflows = 10`** (not their 0) with one
  sequential loop replacing their five fan-out pollers — the 0-mode auto-eviction (first
  divergence) makes their exact shape unrepresentable; the churn it proves is the same.
- 2027-01-01 — **`available_wft_permits()` / `unused_wft_permits()` have no harness sink** — the
  `poll_faster` leg skips that assertion; the `max_outstanding_workflow_tasks` gating leg
  (`poller_wont_run_ahead_of_task_slots`) stays with Lane 2 (concurrent `join!` + the permits
  getters).

### Parity — the 21 ported legs (their name → ours; all by name, `workflow_tasks.rs`)

| # | their test | ours (`run_cache_tests.blood`) | rstest cases | status |
| --- | --- | --- | --- | --- |
| 1 | `complete_after_eviction` | same name | — | matched |
| 2 | `new_server_work_while_eviction_outstanding_doesnt_overwrite_activation` | same name | — | matched |
| 3 | `eviction_waits_until_replay_finished` | same name | — | matched |
| 4 | `fail_wft_then_recover` | same name | — | matched |
| 5 | `cache_miss_will_fetch_history` | same name | — | matched |
| 6 | `poll_faster_than_complete_wont_overflow_cache` | same name | — | matched |
| 7 | `lots_of_workflows` | same name (divergences above) | — | different |
| 8 | `fetching_error_evicts_wf` | same name | — | matched |
| 9 | `unstored_wft_fetch_failure_doesnt_spam_task_fails` | same name | — | matched |
| 10 | `cached_run_fetch_failure_doesnt_spam_task_fails` | same name | — | matched |
| 11 | `uncached_legacy_query_fetch_failure_drops_query` | same name | — | matched |
| 12 | `ensure_fetching_fail_during_complete_sends_task_failure` | same name | — | matched |
| 13 | `la_cancel_delivered_before_eviction_activation` | same name | — | matched |
| 14 | `eviction_requested_during_activation_cancels_la_before_evicting` | same name | 1/2 (`before_heartbeat_deadline`) | matched |
| 15 | `la_results_during_withheld_eviction_do_not_surface` | same name | 3/3 | matched |
| 16 | `queued_la_cancelled_by_eviction_does_not_surface` | same name | — | matched |
| 17 | `la_result_before_its_cancel_is_polled_releases_withheld_eviction` | same name | — | matched |
| 18 | `la_success_after_its_cancel_is_polled_does_not_surface` | same name | 2/2 | matched |
| 19 | `backing_off_la_cancelled_by_eviction_does_not_surface` | same name | — | matched |
| 20 | `queued_la_cancelled_by_workflow_completion_does_not_surface` | same name | — | matched |
| 21 | `abandoned_la_cancel_delivered_before_workflow_completion_eviction` | same name | — | matched |

### Deferred (blocked)

| their leg | blocked on |
|---|---|
| `la_resolution_after_wft_not_found_during_eviction` | the failing-completion seam (their `completion_mock_fn` returns `Status::not_found`) + the concurrently spawned completion + the `Notify` sync — their async shape; the pull harness has no seam for a failing completion RPC |
| `local_activity_queued_before_eviction_runs_only_for_rebuilt_run` (local_activity_eviction.rs) | the replay worker (L0-i) |
| `wft_heartbeat_carries_lang_versioning_behavior` | the heartbeat manager (L0-g) |
| `preserves_queries_buffered_during_same_run_eviction` (query_eviction.rs, 36 rstest combos) | the streaming mock + the buffered-query channel — Lane 3's harness work |
| `sends_appropriate_sticky_task_queue_responses` | landed in L0-c (`sticky_tests.blood`) |
| `both_normal_and_sticky_pollers_poll_concurrently` | still blocked: one poller task per queue, not their concurrent pool (L0-c divergence) |
| the tuner legs (`slot_provider_cant_hand_out_more_permits_than_cache_size` and friends) | the worker tuner (L0-d) |

Lane impact: of the ~43 worker legs in M6-PLAN §1.1.1, **21 now ship** (all in
`run_cache_tests.blood`); the remaining ~22 ride Lane 2 (the replay-flavored ones also want
L0-i). Lane 3 keeps its `query_eviction.rs` leg until the streaming-mock harness work lands.

## Payload limits (2027-01-01, `packages/common` + `packages/client` + `packages/core`)

The missing middle between the existing `message_too_large` markers and the activity self-fail.
`blood check` clean. Branch: `feat/payload-limits`.

| file | their source |
|---|---|
| `packages/common/payload_limits.blood` (new) | `common/src/payload_limits.rs` (`LimitClass`, `LimitSeverity`, `PayloadLimits`, `PayloadLimitViolation`, `classify` / `CollectingSink::check`, the `[TMPRL1103]` display) + `PayloadLimitsOptions` / `PayloadErrorLimits` / the two default warn sizes + `make_payloads_too_large_failure` |
| `packages/client/connection.blood` | additive `ConnectionOptions.payload_limits` and the resolved `payloads_warn_size` / `memo_warn_size` on `Connection` |
| `packages/core/worker_client.blood` | `WorkerClient.payload_error_limits` + `guard_activity_blob` (their `validate_request_payload_limits`, before `rpc`) + `WorkerRpcError.payload_limit` (their status-source downcast) |
| `packages/core/activities.blood` | the completion-time heartbeat-details check and the complete/cancel self-fail |
| `packages/core/activity_heartbeat.blood` | the heartbeat-RPC self-fail + `Cancelled` cancel |

Parity oracle:

| their test | the port | status |
|---|---|---|
| `payload_limits_warn_only_vs_error` | `payload_limits_warn_only_vs_error` | matched (value-level; no tonic `Request`) |
| `oversized_heartbeat_fails_activity` | same name | matched |
| `oversized_throttled_heartbeat_failure_is_reported` | same name | matched |
| `oversized_final_heartbeat_details_replace_reported_failure` | same name | matched |
| `oversized_activity_result_failure_includes_latest_heartbeat` | same name | matched |
| `oversized_cancel_details_fails_activity` | same name | matched |

The 4 MiB envelope blocker is unchanged. This layer is the client-side check that runs before `rpc()`; it does not raise `grpc`'s send cap.

Divergences:

- 2027-01-01 — **The generated `PayloadLimitsValidatable` walker is not ported.** Their `build.rs` emits a trait impl per outbound request and `validate_known_payload_limits` downcasts `Any`. Blood has no request-extension `Any`. Callers pass path, class, `encoded_len()` and `enforce_error`. This slice checks the activity blob fields (`details` / `result` error-enforced; a failure request's `failure` and `last_heartbeat_details` stay warn-only, so the manager still does the heartbeat-details check itself). Memo fields and the other request roots wait for the slice that sends them.
- 2027-01-01 — **Byte counts are `u64`, not `usize`.** Blood sizes are `u64`. The thresholds and the measured size use that.
- 2027-01-01 — **Warnings are not logged.** Their sink `warn!`/`error!`s. `tracing` → `std.Log` is still deferred on the worker RPC path (same note as `retry.blood`). An error-level hit is still returned; a warning is dropped.
- 2027-01-01 — **`ActivityTaskManagerState.payload_error_limits` is the mock seam for the completion-time check.** Their `oversized_final_heartbeat_details_replace_reported_failure` uses a mock whose `record_activity_heartbeat` returns `Ok` while `payload_error_limits()` returns `Some`. Blood's `WorkerClient` is a value, so the send-side guard and the completion check share one field. The state override lets that test accept the heartbeat RPC and still replace the lang failure. Production leaves it `.None`.
- 2027-01-01 — **No `PayloadsTooLarge` activity metric.** Their self-fail records `failure_reason=PayloadsTooLarge`. Activity metrics are still deferred with the rest of the activity metric set.
- 2027-01-01 — **`Worker::validate` does not yet install namespace error limits.** Their `validate` copies `blob_size_limit_error` / `memo_size_limit_error` onto the client. This slice sets `WorkerClient.payload_error_limits` directly; the describe-namespace install waits for the worker-validation slice (`worker.blood` is not this session's file).
## M6 L2 — the worker-lifecycle core_tests (2027-01-01, `packages/core`)

Shipped: **16 worker-level legs** ported by name into the new `core_tests_workers.blood` — the
`core_tests/workers.rs` worker-shutdown family plus the `poller_wont_*` legs of
`core_tests/workflow_tasks.rs` that the L0-a mock harness can now reach. `blood check` clean,
`blood lint` 130 (baseline, 0 new), **462 offline** workspace tests pass (was 446). Branch:
`feat/m6-lane2`.

| file | their source |
|---|---|
| `packages/core/core_tests_workers.blood` (new, ~1.3k) | the 16 legs below, through the L0-a mock harness + the `Manual` poll source + the live poll buffer's `did_start` handshake |

### Concurrency adaptations

Their legs drive a tokio stream: `join!(poll_fut, completer)` interleavings, `join!(shutdown_fut,
poll_fut, complete_fut)`, a `Barrier`, and a `futures_util::poll!` on a pending shutdown future.
Blood's concurrency is structured, and the mock harness is pull-driven: a poll with nothing to
ship returns `.None`, which `Workflows.Stub` turns into `PollError.ShutDown`. The ports therefore
run the same operations in the order the `join!` produced and assert the same surviving
observable (which error a poll returns, how many tasks the poller took, how many runs the cache
holds). Where the interleaving itself is the subject — `poller_wont_run_ahead_of_task_slots`,
`worker_shutdown_during_poll_doesnt_deadlock`,
`graceful_shutdown_sends_shutdown_worker_rpc_during_initiate` — the port uses Blood's
`scope` + `fork` (structured concurrency, the same `join!`), and the parked poll is released by
the shutdown exactly as theirs is.

### Divergences

- 2027-01-01 — **the zero-mode auto-eviction is an explicit request.** Their
  `max_cached_workflows = 0` evicts a run once its workflow task completes; the port's zero cache
  keeps the run (the M6 L0-b divergence). The legs that rely on their zero-mode
  (`complete_eviction_after_shutdown_doesnt_panic`, `shutdown_waits_for_eviction_completion`,
  `worker_does_not_panic_on_retry_exhaustion_of_nonfatal_net_err`) request the eviction with
  `Worker.request_workflow_eviction` — the same `RequestEvictMsg` the auto-eviction produces.
- 2027-01-01 — **a late empty completion for an unknown run is rejected, not ignored.**
  Their core ignores an empty completion whose run it does not know ("Empty complete which is
  likely an evict reply, we can just ignore") and answers `Ok(())`. The port rejects it with
  `CompleteWfError::MalformedWorkflowCompletion` — the same rejection
  `worker_tests.blood::workflows_stub_rejects_a_completion_for_an_unknown_run` pins. The property
  `complete_eviction_after_shutdown_doesnt_panic` is named for (no panic) holds either way.
- 2027-01-01 — **the retryable completion error is retried, not swallowed.** Their mockall client
  replaces their whole client, so there is no retry layer under it and the core itself swallows a
  retryable completion failure. The port keeps the client's retry layer, so the scripted caller
  fails the first attempt with the same `Internal` status and the retry succeeds; the observable
  (a non-fatal completion, then an eviction) is the same.
- 2027-01-01 — **the shutdown is lang-driven.** Their `poll_workflow_activation` initiates the
  shutdown on *any* poll error; the port's shutdown is lang-driven (`worker.blood`'s standing
  divergence), so `worker_can_shutdown_after_never_polling_ok` initiates it on the first refused
  poll — the same order, the same observable.
- 2027-01-01 — **`Worker.validate` returns the namespace info; the caller installs the
  capabilities.** Their `worker.validate()` stores them on the worker; the port's `validate`
  returns the `NamespaceInfo` and the caller applies it with `Worker.with_capabilities` — the
  same two steps.
- 2027-01-01 — **the `ShutdownWorker` RPC is scripted from the test's own call layer.** Their
  `worker_shutdown_api` builds a `MockWorkerClient` by hand "because we want to specify the
  expected number of calls for shutdown_worker"; the port's scripted call layer plays that role
  (the step list is the expectation, `Script.calls` counts the calls). The mock holder keeps its
  own script for the completion bookkeeping.
- 2027-01-01 — **`poller_wont_run_ahead_of_task_slots` asserts the slot limit, not the
  `unused_wft_permits` getter.** Their `unused_wft_permits()` counts the permits that were
  claimed but never marked used; the port's workflow-task permit is never marked used (only the
  activity one is), so the getter would report 10 where theirs reports 0. The leg's property —
  the poller does not take more tasks than the slot limit allows, and the eleventh poll parks
  until the shutdown — is asserted through `outstanding_workflow_tasks` /
  `available_wft_permits` and the mock's poll count.
- 2027-01-01 — **`unchunked_history_skips_jobless_tasks` ports the legacy case only.** Their
  `incremental` case relies on their core dropping a workflow task that produces no jobs and
  keeping the replay going, so the second poll already carries the `FireTimer` from the last
  chunk. The port ships the empty activation for the jobless chunk instead (their
  `_check_more_activations`'s jobless-activation suppression is not ported). The legacy case — one
  response carrying the whole history — matches.
- 2027-01-01 — **the timestamp base differs.** Their fixture stamps `100 + event_id`; the port's
  history builder stamps `1_700_000_000 + event_id`. The assertions use the port's base.

### Parity — the 16 ported legs (their name → ours; all by name)

| # | their test | ours (`core_tests_workers.blood`) | rstest cases | status |
|---|---|---|---|---|
| 1 | `after_shutdown_of_worker_get_shutdown_err` | same name | — | matched |
| 2 | `shutdown_worker_can_complete_pending_activation` | same name | — | matched |
| 3 | `complete_eviction_after_shutdown_doesnt_panic` | same name | — | different |
| 4 | `shutdown_waits_for_eviction_completion` | same name | — | matched |
| 5 | `worker_shutdown_api` | same name | 3/3 | matched |
| 6 | `worker_does_not_panic_on_retry_exhaustion_of_nonfatal_net_err` | same name | — | matched |
| 7 | `worker_can_shutdown_after_never_polling_ok` | same name | 2/2 | matched |
| 8 | `can_shutdown_local_act_only_worker_when_act_polling` | same name | — | matched |
| 9 | `worker_shutdown_during_poll_doesnt_deadlock` | same name | — | matched |
| 10 | `graceful_shutdown_sends_shutdown_worker_rpc_during_initiate` | same name | — | matched |
| 11 | `validate_enables_auto_enroll_capability` | same name | — | matched |
| 12 | `validate_without_auto_enroll_leaves_capabilities_off` | same name | — | matched |
| 13 | `unchunked_history_skips_jobless_tasks` | same name | 1/2 (legacy) | matched |
| 14 | `signals_in_separate_heartbeat_tasks_preserve_live_clocks` | same name | 2/2 | matched |
| 15 | `poller_wont_run_ahead_of_task_slots` (workflow_tasks.rs) | same name | — | matched |
| 16 | `poller_wont_poll_until_lang_polls` (workflow_tasks.rs) | same name | — | matched |

### Deferred (blocked)

| their leg | blocked on |
|---|---|
| `complete_with_task_not_found_during_shutdown` | the port rejects a rejected completion (`MalformedWorkflowCompletion`) where their core swallows a not-found completion error and completes anyway; the leg's subject is that ordering |
| `shutdown_evicts_cached_runs_only_when_enabled` | `evict_cached_workflows_on_shutdown` is absent from the port's `WorkerConfig` (their subsystem) |
| the eight Nexus legs of `workers.rs` | the Nexus machinery (not ported) |
| `test_task_type_combinations_unified` | the four task types' combinations (Nexus + local activities) |

Lane impact: the `poller_wont_*` pair leaves the deferred ledger (both shipped);
`core_tests/workers.rs` is down to its not-found-completion, cached-run-eviction and Nexus legs.

## M6 L0-c — sticky queues (2027-01-01, `packages/core` + `packages/sdk`)

Shipped: the sticky completion protocol and the incremental path a cached run takes when the
server returns a partial WFT. There is no `no_sticky` field in their `WorkerConfig` — sticky is
`max_cached_workflows > 0`, which yields a queue name (`sticky_q_name_for_worker`) and
`StickyExecutionAttributes`. Cache 0 leaves completions non-sticky (`sticky_attributes` unset,
`return_new_workflow_task` false, because a returned task is always partial).

| file | their source |
|---|---|
| `packages/core/sticky.blood` (new) | `pollers/sticky.rs` (`calc_max_nonsticky`, `sticky_poller_behavior`, the `wait_if_needed` allow predicate) + `lib.rs` `sticky_q_name_for_worker` + the `StickyExecutionAttributes` build in `worker/mod.rs` |
| `packages/core/worker.blood` | `nonsticky_to_sticky_poll_ratio` (default 0.2), `sticky_queue_schedule_to_start_timeout` (default 10s), the SimpleMaximum-below-2 rejection, `Worker.sticky_queue_name` |
| `packages/core/workflows.blood` | additive: sticky fields on `WorkflowsState` (default `.None`, current completions unchanged), the completion request's sticky attributes + `return_new_workflow_task`, `completion_wfts` drained before the next poll (their `wft_from_complete`), shutdown releases a transferred permit |
| `packages/sdk/worker.blood` | lifts `StickyQueuesUnsupported`; forks one sticky long-poll beside the normal poller when the name is set |

### What already existed (not duplicated)

- Incremental apply against a retained run is `wm_new_work_from_server` (L0-b retention). A partial poll for a cached run already takes that path.
- Sticky cache miss (incremental task, run not cached) already refetches full history (`workflows.blood`'s `PreparedWFT.is_incremental` arm, their `HistoryFetchReq::Full`). `cache_miss_will_fetch_history` covers it. No second miss path.

### Divergences

- 2027-01-01 — **No `no_sticky` field was invented.** Their switch is `max_cached_workflows > 0`.
- 2027-01-01 — **One poller task per queue, not a sized pool.** Their `StickyTaskPoller` is `tokio::select!` over two `LongPollBuffer`s whose `SimpleMaximum` was split by the ratio. A Blood `race` does not cancel an in-flight gRPC long poll (measured, `Worker.initiate_shutdown`). The ratio function is ported and tested; the live worker forks one normal loop and, when sticky is on, one sticky loop. `StickyPollerShared`'s async `watch` wake is not ported; the allow predicate is (`sticky_allow_poll`).
- 2027-01-01 — **The mock harness does not auto-enable sticky when a test only sets `max_cached_workflows`.** Their `mock_worker` derives a sticky queue name whenever the cache is nonzero. Ours stays non-sticky until `workflows_enable_sticky`, so the L0-b legs and the Lane-1 gap-9 stand-ins keep their completions. Those 7 tests were not given a sticky-mode variant.
- 2027-01-01 — **Eviction completions do not advertise sticky.** The run is leaving the cache, so the completion does not ask for a partial returned task. Their shared success path sets sticky attributes whenever the worker has them; this eviction builder does not have the workflows state in hand, and threading it through would not be additive.

### Parity

| their test | ours | status |
|---|---|---|
| `max_polls_calculated_properly` (`pollers/sticky.rs`) | same name | matched |
| `sticky_priority_respects_poller_target` (allow predicate only) | `sticky_allow_poll_reserves_a_first_of_each_kind` | different (decision table, not the async wake) |
| `sends_appropriate_sticky_task_queue_responses` | same name | matched |
| incremental `wft_from_complete` against a cached run | `sticky_returned_partial_history_applies_to_cached_run` | matched (partial history applied, no second poll, no cache-miss fetch) |
| `both_normal_and_sticky_pollers_poll_concurrently` | `gap_sticky_poll_tests.blood::both_normal_and_sticky_pollers_poll_concurrently` | different — the test exists (one task per queue, not their ratio balancer). The "not ported" cell was stale |
| `wft_poller.rs` `target_change_wakes_balancer`, `small_cache_does_not_starve_nonsticky_poller` | — | deferred (async watch / permit-starvation race) |
| `wft_poller.rs` timeout / shutdown / poll-error legs | `parked empty buffer poll returns promptly when the sink closes`, `empty_response_after_shutdown_terminates_stream`, `parked buffer poll keeps a task when shutdown closes the sink` | different (the behaviors are covered by three named port tests; upstream's `new_wft_poller` STREAM wrapper is not ported — the port's poller feeds a `std.sync.Sink` channel, so there is no `Stream::next()` to assert on. docs/API-AUDIT.md §7.8 item 2) |
| `timer_workflow_not_sticky` | `gap_s8_live_tests.blood` | matched (cache 0; one `TimerStarted`; workflow completed) |
| `timer_workflow_timeout_on_sticky` | `gap_s8_live_tests.blood` | matched (failure evicts; one `WorkflowTaskFailed`, one `TimerStarted`) |
| `cache_miss_ok` | `gap_s8_live_tests.blood` | matched (`request_workflow_eviction`, then a non-sticky replay with `InitializeWorkflow`) |

Lane-1 gap-9 sticky-mode variants: not added. The 7 legs still run against run-retention; assertions unchanged. Follow-up if a caller wants them re-run with `workflows_enable_sticky`.

## M6 Lane 1 — GAP-3/4/5 production fixes + the two-failure-point port (2027-01-01, branch `m6-gap-345-production-fixes`)

The three production gaps that blocked the lane (the §"M6 Lane 1" deferred ledger above), plus
the test they unblocked. Four commits: `43afc43` (GAP-3), `4f49aef` (GAP-4), `957fd90` (GAP-5),
`5309504` (the port). Suite: 446 → **448 offline** (447 after GAP-4's oracle), 22 live skips;
lint 130 — baseline, 0 new.

- 2027-01-01 — **GAP-3 lands.** Their `ManagedRun::get_next_activation` lookahead leg
  (managed_run.rs:1676): the first activation out of the machines applies the next ready WFT
  sequence first when the buffered history has lookahead, and a jobless WFT is absorbed as its
  `Autocomplete` (the task stays outstanding, the completion path runs with an empty success
  completion, polling continues). The sibling-layer call didn't resolve, so `activation_completed`
  is hoisted into the priv free fn `wf_activation_completed` — the same pattern as
  `workflows_notify_local_result` — so the poll path's jobless-WFT arm can run it without
  shipping. Workarounds removed: `wt_abandoned_activity_ignores_late_events`'s `wt_step_any(0, [])`
  step passes without it, and `workflows_stub_redelivering_the_same_wft_does_not_double_execute`
  reshapes to the faithful behavior (auto-completion → a second WFT completion RPC, `.ShutDown`
  ends the poll).
- 2027-01-01 — **GAP-4 lands.** Their `ManagedRun::preprocess_command_sequence` wrapper
  (managed_run.rs:604) takes the old-behavior branch while replaying a run without the
  MoveTerminalCommands flag recorded: `preprocess_command_sequence_old_behavior`
  (managed_run.rs:1513) — the first terminal stays in place, every command after it is dropped
  (queries still extracted). The flag gate ports as `wm_try_use_flag` over the existing
  `InternalFlags.try_use` with should_record = false. The oracle is the new
  `wt_post_terminal_commands_are_not_retained_when_replaying_and_flag_not_set` (fails pre-fix,
  passes post); the flag_set sibling passes because its TimerStarted event consumes the
  StartTimer command first.
- 2027-01-01 — **GAP-5 lands.** Their `complete_wft`'s saw_final leg (workflow_stream.rs:549):
  a WFT completion that was NOT reported still clears the task when the run saw the terminal
  event; the machines are retained like the reported path (no ending eviction — theirs is gated
  on a REPORTED completion) and the retained run is the MRU. The leg sits after the
  has_pending_query leg — their `complete_wft` order. With it all 20 `.SkipOutstanding` call
  sites pass, so `WtDriveCheck`/`wt_drive_opts` are removed and `wt_drive` always asserts the
  closing "no outstanding workflow tasks".
- 2027-01-01 — **Failed completions evict unconditionally** (their `failed_completion` —
  `fail_wft_then_recover` calls `handle_eviction` even at `max_cached_workflows = 2`). The M4c
  stand-in ("a zero cache simply drops the run") had kept the failed run out of the eviction
  machinery; the `RemoveFromCache` activation is what frees a task token a `DropWft` failure
  never reported. The zero-cache retention now diverges only on the SUCCESS path (their zero-size
  mode auto-evicts after each WFT completion; ours retains — the live and redelivery tests
  depend on it).
- 2027-01-01 — **`wt_drive` gains their `do_release`.** The eviction leg frees the run's mock
  token (`MocksHolder.release_run` ≈ their `omap.release_run`) and an eviction-only activation's
  reply ends nothing (their empty completion). `wt_complete_activation_with_failure` reshapes to
  their 3-action list (the spelled-out rebuild steps ARE the driver's restart now), and the two
  `worker_tests.blood` `workflows_stub_*` recovery tests gain their `handle_eviction` steps.
- 2027-01-01 — **`workflow_failures_only_reported_once` ports** with its canned history
  (`canned_workflow_fails_with_failure_two_different_points`, their canned_histories.rs:163).
  Their driver `poll_and_reply_clears_outstanding_evicts` restarts the step list on every
  eviction activation (failed steps skip, replies re-run against rebuilt runs) — with the
  engine's unconditional eviction the step list is their action list verbatim (R0, F1-F3, R4,
  F5-F6, R7); their 20 polls (8 queue tasks + 12 pending/eviction activations) collapse into 15
  driven activations. The dedupe oracle is their `handle_activation_failed`: a task failure
  reports on the first attempt only (`attempt > 1 → DropWft`) — the mock queue's repeated
  batches carry attempt numbers 1, 2, 3, ….

### Parity — the newly-unblocked tests

| their test | ours | status |
|---|---|---|
| `abandoned_activity_ignores_late_events` | `wt_abandoned_activity_ignores_late_events` | matched (GAP-3; workaround step removed) |
| `workflows_stub_redelivering_the_same_wft_does_not_double_execute` | same name | matched (GAP-3; reshaped to faithful auto-completion) |
| `_do_post_terminal_commands_test` (flag-not-set case) | `wt_post_terminal_commands_are_not_retained_when_replaying_and_flag_not_set` | matched (GAP-4; new oracle) |
| `_do_post_terminal_commands_test` (flag-set / not-replaying cases) | `wt_post_terminal_commands_are_retained_when_replaying_and_flag_set`, `..._when_not_replaying` | matched |
| the 20 `SkipOutstanding` legs (activity/timer-cancel + timeout + repro families across `core_workflow_tasks_tests.blood` / `core_workflow_cancels_tests.blood`) | same names — the 20 are: `wt_timer_then_cancel_req`<br>`wt_timer_then_cancel_req_replay`<br>`wt_timer_then_cancel_req_then_timer_then_cancelled`<br>`wt_signal_activation_has_origining_event_id`<br>`wt_scheduled_activity_cancellation_try_cancel`<br>`wt_scheduled_activity_cancellation_abandon`<br>`wt_started_activity_cancellation_abandon`<br>`wt_scheduled_activity_timeout`<br>`wt_started_activity_timeout`<br>`wt_cancelled_activity_timeout`<br>`wt_scheduled_activity_cancellation_try_cancel_task_canceled`<br>`wt_started_activity_cancellation_try_cancel_task_canceled`<br>`wt_scheduled_activity_cancellation_wait_for_cancellation`<br>`wt_started_activity_cancellation_wait_for_cancellation`<br>`wt_abandoned_activity_ignores_late_events`<br>`wt_activity_not_canceled_when_also_completed_repro`<br>`wt_activity_not_canceled_on_replay_repro`<br>`wt_tries_cancel_of_completed_activity`<br>`wt_wft_timeout_repro`<br>`wt_completions_carry_workflow_resource_id` | matched (GAP-5; every closing outstanding assertion ported; the names were listed on 2027-01-01 — docs/API-AUDIT.md §7.8 item 1) |
| `workflow_failures_only_reported_once` | `wt_workflow_failures_only_reported_once` | matched (driver restart semantics + attempt-dedup ported; 2 fail RPCs, 15 driven activations) |
| `complete_activation_with_failure` | `wt_complete_activation_with_failure` | matched (reshapes to their 3-action list) |

### Deferred-by-gap ledger (updated)

Landed this branch: `get_next_activation` lookahead (GAP-3), `preprocess_command_sequence`
old-behavior branch + `try_use_flag` (GAP-4), `saw_final` (GAP-5), the failed-completion
eviction + `do_release` driver legs. Still deferred: CancelWorkflow machine (GAP-1 — landed in
its own section), `fanout_tasks`/interminable stream (GAP-7, `lots_of_workflows`), NDE→fail
shortcut (3 tests), LA+versioning legs (L0-h), the sticky queues (L0-c), the replay worker
(L0-i), the worker tuner (L0-d), and the ~22 run-cache legs waiting on them (the table above).

## M6 L0-i — the replay worker machinery (2027-01-01, `packages/core`)

Shipped: the replay worker port (`replay/mod.rs` + `replay/history_info.rs` → the new
`replay.blood`), the deferred `replay_only` `WorkerConfig` field threaded through
`RunBasics`/`WorkflowMachines`/`WorkflowsState`, the post-activate hook, and the
`force_new_wft` completion flag — the lane-0 item that unblocks the replay-flavored legs of
Lanes 0/2. **8 replay legs ported by name** (12 rstest cases) into the new
`replay_tests.blood`. `blood check` clean, `blood lint` 130 (baseline, 0 new), **497 offline
tests pass** (489 + 8). Branch: `m6-l0i-replay-worker`.

| file | their source |
|---|---|
| `packages/core/replay.blood` (new, 393) | `replay/mod.rs` — `HistoryForReplay` (+ the `From` constructors + `orig_run_id`), the `Historator` + its post-activate-hook behavior, `ReplayWorkerInput`, `init_replay_worker` (their `into_core_worker`'s overrides); `replay/history_info.rs` — the validation + poll-response construction (the `HistoryInfo` itself lives in `history_builder.blood`) |
| `packages/core/worker.blood` | `WorkerConfig.replay_only` (the deferred field lands; the absent-fields list shrinks) |
| `packages/core/machines.blood` | `RunBasics.replay_only` |
| `packages/core/workflow_machines.blood` | `WorkflowMachines.replay_only` (copied in `wm_new`) + the `wm_apply_next_wft_from_history` LA gate (`replaying \|\| update_only_task \|\| replay_only`) + `la_new_local_activity`'s `replaying \|\| replay_only` (workflow_machines.rs:882-891's rule — both legs) |
| `packages/core/workflows.blood` | `WorkflowsState.replay_only`/`replay_reports` + the `RunBasics` threading in `Workflows.Stub` + the `wf_replay_post_activate` hook fired at the completion's iterate point + `force_new_wft` on the normal report path (their `prepare_complete_resp`, managed_run.rs:853-908) |
| `packages/core/replay_tests.blood` (new, 1568) | the 8 legs below + the `ReplayManager` driver (their `WorkflowManager`, managed_run.rs:1600-1752) + the `rd_*`/`rp_*` helpers |

### Replay-worker mapping (their `replay/mod.rs` → ours)

| theirs | ours |
|---|---|
| `ReplayWorkerInput { config, history_stream: I, client_override }` | same shape; the stream is the data (`Vec<HistoryForReplay>` — pull world); `client_override` is `DescribeNamespace` script steps |
| `init_replay_worker` → `into_core_worker`'s overrides | `replay_worker_config` + `init_replay_worker` — `max_cached_workflows = 1`, `workflow_task_poller_behavior = SimpleMaximum(1)`, `task_types = workflow_only()`, `replay_only = true`; the result is a `ReplayWorkerHolder` (the `MocksHolder` shape for the replay worker) |
| `Historator` (mpsc pair + `CancellationToken`) | `HistoratorState` + `HistoratorPoll { Delivered, Blocked, Exhausted }` — the await is a `Blocked` poll, the shutdown a dead poll source (`.None` → `PollError.ShutDown`) |
| `WorkflowTaskPollSource`'s replay closure (`expect_poll_workflow_task`) | `WorkflowTaskPollSource.Replay` — syncs the hook's `replay_reports` + the fail RPCs' tokens (`sync_fail_reports`) into the historator, then delivers |
| the post-activate hook (`Worker.set_post_activate_hook`'s `Arc` callback) | `WorkflowsState.replay_only` + `replay_reports`; `wf_replay_post_activate` fires at their point — after the machines iterated and the next WFT sequence applied (`finish_activation_completion` reads `completion_outcome.replaying` = `self.replaying` at `prepare_for_wft_response`) — "Always evict workflows after replay" (`LangRequested`) + the token report |
| `expect_fail_workflow_task`'s `hist_allow_tx.send` | `sync_fail_reports` — the script's `RespondWorkflowTaskFailed` request tokens feed the historator (a history that fails while replaying never completes an activation after replay) |
| their `WorkflowManager` test driver | `ReplayManager` + the `rd_*` helpers; their closures (`respond`, the replay responder) become the `RdReplayMode` enum — Blood cannot store a capturing closure |

### Divergences

- 2027-01-01 — **the history stream is a `Vec`, not a `Stream`**: Blood's harness is
  pull-driven, so the stream is the data. `HistoryFeeder`/`HistoryFeederStream` (their mpsc
  pair, the lang SDK's feed side) defer to the lang lane with the `WorkflowReplayer` that
  feeds them (Lane 7).
- 2027-01-01 — **the worker auto-shutdown is a dead poll source**: their `Historator` cancels a
  `CancellationToken` when the histories run out and the poll loop ends; here the exhausted
  historator makes `WorkflowTaskPollSource.Replay.poll` return `.None`, which `Workflows.Stub`
  turns into `PollError.ShutDown` — the same observable the `MockPoll` source's exhaustion
  produces.
- 2027-01-01 — **the historator's wait becomes a `Blocked` poll**: their `next_poll_response`
  awaits the last delivery's report; the pull harness has nothing to await, so a poll before
  the report returns nothing. The unit test (`delivers_a_history_only_after_the_one_before_
  reports_back`) pins the `Blocked` state directly.
- 2027-01-01 — **the task token is a deterministic counter** (`replay-token-N`), not their
  `random()` 16 bytes — the role is uniqueness per delivery, so the reports tell histories
  apart.
- 2027-01-01 — **`client_override` is `DescribeNamespace` steps**, not a whole mock client:
  the holder's call layer is the `Script`, and a `Script` picks the LAST entry per RPC name —
  so the override is installed after the fallback (their mockall picks the FIRST; the
  construction order inverts, the precedence is the same).
- 2027-01-01 — **the post-activate hook is a `WorkflowsState` flag, not a closure on the
  worker**: their `Worker.set_post_activate_hook` stores an `Arc` callback; Blood's
  `Workflows.Stub` drives completions, so the hook's two effects (request the eviction of a
  finished replay, report the completion's task token) ride `WorkflowsState.replay_only` +
  `replay_reports`. Their hook fires on EVERY completion including the eviction activations;
  ours skips the eviction-completion exit — harmless: duplicate same-token reports are
  absorbed by the historator's gate.
- 2027-01-01 — **the hook's lang-`Failed` and query-only exits report via the RPC instead**:
  there the fail/query RPC's token carries the report (`sync_fail_reports` reads the script's
  `RespondWorkflowTaskFailed`). A legacy-query-only exit reports via the query RPC — a
  divergence from the M5b-2b hook placement: legacy-only + `replay_only` would leave the
  historator Blocked; untested by the ported legs.
- 2027-01-01 — **`skip_client_worker_set_check` is not ported** (a deferred `WorkerConfig`
  field); the replay worker's `into_core_worker` sets everything else.
  **SUPERSEDED 2027-01-01** — the field **is** ported (`packages/core/worker.blood:418`)
  and the multi-worker registry honours it: `skip_client_worker_set_check_admits_the_second_worker`
  (`packages/client/worker_registry_tests.blood:138`) is the leg. See §"Client worker
  registry — multi-worker".
- 2027-01-01 — **`force_new_wft` on the normal report path**: their `prepare_complete_resp`
  computes `due_to_heartbeat_timeout || (can_report_eviction && outstanding_las)`; the port's
  normal path reduces it to `outstanding_las && has_query_responses` — the LA gate in
  `should_respond` holds every non-query report until the LA resolves, so a reported
  completion with an outstanding LA is always a query-responses escape-hatch report (their
  managed_run.rs:886-908 passes `due_to_heartbeat_timeout = true` exactly there). The
  eviction path keeps the full rule (`wf_eviction_report_buffered`). Exposed by
  `local_activity_queued_before_eviction_runs_only_for_rebuilt_run`.
- 2027-01-01 — **(test) `job_names`'s panic arm is `""`** — their matcher is exhaustive over
  the job set; the ported legs never see another variant.
- 2027-01-01 — **(test) `replay_matches_live_activations` compares job names + resolution
  identity**, not full proto equality — the proto structs carry no `Eq`; the names + the
  seq/is_local/result-status of each `ResolveActivity` pin the same observable.
- 2027-01-01 — **(test) the LA-eviction leg's `drain_pollers_and_shutdown` is skipped** — the
  harness's synchronous completions leave nothing to drain, and the replay worker phase ends
  on its own (`PollError.ShutDown` from the exhausted historator).
- 2027-01-01 — **(test) the mock-harness legs rebuild the history builder per response** —
  our `Script`/`MockPollCfg` consume their builder by value (theirs borrow); a `.Raw` batch
  ignores the stored builder entirely, so the second `from_resp_batches` call carries an empty
  one.

Re-verification (scope item 4): the M4c `is_replaying` entry above ("The second activation's
`is_replaying` is `false`, by their own rule") is NOT stale — their `workflow_machines.rs:882-891`
rule (the replaying gate ends on the sequence's first non-command event) matches ours, and the
two `replay_flag.rs` legs ported below pin the same behavior end to end.

### Parity — the 8 ported legs (their name → ours; all by name)

| # | their test | ours (`replay_tests.blood`) | cases | status |
| --- | --- | --- | --- | --- |
| 1 | `delivers_a_history_only_after_the_one_before_reports_back` (`replay/mod.rs`) | same name | — | matched |
| 2 | `client_override_describe_namespace_precedes_fallback` (`replay/mod.rs`) | same name — the port's override response carries a name (theirs is `Default`), pinning the precedence the ported script order gives | — | matched |
| 3 | `a_replay_worker_starts_no_local_activity_after_the_last_completed_task` | same name | — | matched |
| 4 | `local_activity_timeout_failure_matches_on_replay` | same name | — | matched |
| 5 | `replay_matches_live_activations` | same name | 6/6 | different |
| 6 | `replay_flag_correct_with_query` (`replay_flag.rs`) | same name | — | matched |
| 7 | `replay_flag_correct_signal_before_query_ending_on_wft_completed` | same name | — | matched |
| 8 | `local_activity_queued_before_eviction_runs_only_for_rebuilt_run` (`local_activity_eviction.rs`) | same name | 2/2 (`evicted_before_polled`, `kept_in_cache`) | different |

### Deferred (blocked)

| their leg | blocked on |
|---|---|
| `histories_without_activation_indices_replay_unchanged` + `..._continue_and_replay` (the two gold tests) | ✓ **LANDED (Lane 7, `0167ed4`)** — `TestHistoryBuilder::from_history` + the length-delimited `History` reader + the first file-reading test (`rd_gold_histories`, the cwd-relative `include_str!` analogue) |
| `local_activity_fanout_replay` | ✓ **LANDED (Lane 7, `0167ed4`)** — the `RdFanoutWorkflow` driver + the `.Fanout` responder mode |
| `rejected_update_with_deferred_la_result` | the `add_update_request` protocol-message helper on the poll response + the `Rejected` `UpdateResponse` path (the `DoUpdate`/`run_validator` + held-resolution machinery is ported) |
| `chunking_mode_is_chosen_only_on_first_completion` | ✓ **LANDED (Lane 7, `b533a55` + `0167ed4`)** — the `WM_DISABLE_WORKFLOW_TASK_CHUNKING` feature pin + the chunked history delivery (`HistoryFeeder`/`HistoryFeederStream`) |
| `unchunked_local_activity_heartbeats_do_not_activate_lang` | ✓ **LANDED** (`feat/gap-fixes-6`) — the Fanout driver (`RdFanoutWorkflow`) and `ReplayManager` were already in-tree (Lane 7). Both `legacy_query_before_heartbeat` values. The "still needs Fanout" note was stale |
| `unchunked_held_la_resolutions_preserve_separate_activations` | ✓ **LANDED** (`feat/gap-fixes-9`) — the held-resolution replay driver was already in-tree; the "branching responder" note did not match this test. See the appended table |
| `cancel_does_not_pull_resolution_from_later_activation` | ✓ **LANDED** (`feat/gap-fixes-9`) — the job-name table selects `["la-1"]` / `["la-3"]`. See the appended table |
| `each_local_activity_marker_records_its_position` | ✓ **LANDED** (`feat/gap-fixes-9`) — `JobReply` / `job_reply_for` plus `rp_resolve`. See the appended table |
| `unchunked_held_la_resolutions_preserve_separate_activations` | the marker's `activation_index` (the builder's mutator closure was replaced by `complete_time`; `activation_index` is `.None`) |
| `cancel_does_not_pull_resolution_from_later_activation` | the marker's `activation_index` + the Fanout driver |
| `each_local_activity_marker_records_its_position` | the marker's `activation_index` + the closure responders |
| `unchunked_held_la_resolutions_preserve_separate_activations` | **CORRECTED 2027-01-01:** the marker's `activation_index` is **NO LONGER the blocker** — L0-j shipped the sink (`add_local_activity_marker_at`, `history_builder.blood:682`), the machine stamps the index (`local_activity_machine.blood:756,812`), and `lad_has_held_preresolution` (`local_activity_data.blood:216`) reads it. What remains is the **branching responder** (`RdReplayMode` needs a job-name-matching variant) |
| `cancel_does_not_pull_resolution_from_later_activation` | **CORRECTED 2027-01-01:** as above — the index blocker is GONE; the Fanout driver landed (Lane 7) and the remaining blocker is the branching responder |
| `each_local_activity_marker_records_its_position` | **CORRECTED 2027-01-01:** as above — the index blocker is GONE; the remaining blocker is the **branching responder** (upstream's `respond` closure matches on the activation's job names; the port's `RdReplayMode::Respond { on_first }` is a fixed three-variant enum) |
| `HistoryFeeder`/`HistoryFeederStream` | ✓ **LANDED (Lane 7, `3783a3d` + `0167ed4`)** — the lang-side feed with the `WorkflowReplayer` (`history_feeder_streams_until_dropped`) |

### The L0-c conflict shape (merge note)

L0-c (sticky queues) edits the same three production files uncommitted in its side worktree:
WorkflowsState fields appended after `fail_workflow_on_nondeterminism`, the head of
`next_workflow_activation`, and `wf_activation_completed`. This branch's additions are
disjoint from all three: the state fields sit after the `max_cached_workflows` block
(~:171-181, their anchor is ~:220), the hook fires mid-`wf_activation_completed`
(after the iterate + LA drain, ~:1417-1430) with its helper ~:1919-1943, and the
`force_new_wft` computation sits just before the report construction (~:1611-1621 +
:1671). Expect a clean auto-merge; the review points are the `WorkflowsState` field block
and `wf_activation_completed`'s head if L0-c rebase moved them.

Lane impact: the L0-b deferred table's
`local_activity_queued_before_eviction_runs_only_for_rebuilt_run` (blocked on "the replay
worker (L0-i)") now ships; the remaining replay-flavored legs (the gold/fanout/chunking
family above) ride Lane 7's `WorkflowReplayer` + the marker-builder `activation_index`
extension. The worker-lane legs that wanted L0-i (`replay_flag.rs` ×2, the eviction leg)
are done.
## M6 Lane 4 — activity heartbeat core_tests (2027-01-01, `packages/core`)

Shipped: **10** `core_tests/activity_tasks.rs` legs, by name, offline. The six heartbeat
consumers L0-g named, plus four non-heartbeat legs whose machinery already existed (slot
limit, empty-poll retry, cancel-before-server-poll, resource-id on the four activity RPCs).
Oversized-payload legs stay in `activity_heartbeat_tests.blood` (not repeated). No production
edits — `workflows.blood` / `workflow_machines.blood` / `run_cache.blood` were not touched.
`blood check` clean. Branch: `feat/m6-lane4`.

| file | their source |
|---|---|
| `packages/core/core_activity_tasks_tests.blood` (new, ~820) | the 10 legs below, through `ActivityTaskManager` + `Manual` poll source + `Clock.Test` / `activity_heartbeat_pump` (their spawned heartbeat task) |

### Divergences

- 2027-01-01 — **heartbeat sleeps are `Clock.Test` advances plus `activity_heartbeat_pump`.** Their
  `tokio::time::sleep` waits for the spawned heartbeat task. The first report is still immediate;
  a later report inside the throttle is stored and flushed when the pump sees the deadline. Same
  precedent as L0-g.
- 2027-01-01 — **`many_concurrent_heartbeat_cancels` is sequential, not `fanout_tasks`.** Five
  activities record in lockstep (12 records, 50ms apart, 200ms heartbeat timeout, throttle 160ms).
  Pumps at the throttle boundaries send the same 5 RPCs per token; the fifth is the cancel. 25
  heartbeat RPCs, 5 cancel completions. Tokens are `[1]..[5]`, not `i.to_be_bytes()` — the
  assertion is the cancel, not the token width.
- 2027-01-01 — **`activity_cancel_interrupts_poll` is pull-based.** Their `join!` races a heartbeat
  against a poll blocked inside the server wait. The port checks the cancel queue before the next
  server poll, so the waiting step is never consumed (`ManualPoller.calls` stays 1) and lang sees
  the cancel. An in-flight poll already inside `ActPollStream.next` is not woken (gap 1).
- 2027-01-01 — **`max_activities_respected` parks on `SlotDealer.acquire`.** Their `advance_fut!`
  shows the third poll is pending. A forked poll under `Tasks.Deterministic` is still unfinished
  after the park wait, then the first completion releases the slot and the third task (`[3]`)
  arrives.
- 2027-01-01 — **`activity_poll_timeout_retries` is given 4 activity slots.** An empty poll that is
  not a shutdown does not release its permit (gap 2). Their default outstanding cap is far above
  two, so the retry still returns `hello!` after three poller calls. At a cap of 1 the retry
  would block.
- 2027-01-01 — **`activity_rpcs_carry_resource_id` runs both rstest cases in one test.** Workflow
  id present → `workflow:wf-1`; absent → `activity:act1`. Three heartbeat RPCs, one completed, one
  failed, one canceled, every `resource_id` equal to that string. The second heartbeat on the
  third task stays inside the 8s throttle and is flushed by the cancellation, matching their
  `times` on the heartbeat RPC.

### Parity — the 11 ported legs (their name → ours; all by name)

| # | their test | ours (`core_activity_tasks_tests.blood`) | rstest cases | status |
|---|---|---|---|---|
| 1 | `heartbeats_report_cancels_only_once` | same name | — | matched |
| 2 | `many_concurrent_heartbeat_cancels` | same name | — | matched |
| 3 | `can_heartbeat_acts_during_shutdown` | same name | — | matched |
| 4 | `activity_cancellation_still_flushes_latest_heartbeat` | same name | — | matched |
| 5 | `heartbeat_response_can_be_paused` | same name | — | matched |
| 6 | `activity_failure_distinguishes_no_heartbeat_from_empty_heartbeat` | same name | 2/2 | matched |
| 7 | `max_activities_respected` | same name | — | matched |
| 8 | `activity_poll_timeout_retries` | same name | — | matched |
| 9 | `activity_cancel_interrupts_poll` | same name | — | different (pull preference, not an in-flight wake) |
| 10 | `activity_rpcs_carry_resource_id` | same name | 2/2 | matched |
| 11 | `activity_timeout_no_double_resolve` | same name (`canned_histories_tests.blood`) | — | matched (L0-k tail, 2027-01-01) |

### Deferred (blocked) — `activity_tasks.rs` sweep

| their leg | blocked on |
|---|---|
| `activity_not_found_returns_ok` | gap 3: an untracked completion is `MalformedActivityCompletion`, not `Ok` with the RPC uncalled |
| `activity_timeout_no_double_resolve` | **shipped** (L0-k tail, 2027-01-01): the `activity_double_resolve_repro` fixture landed, and the leg ports on it — `canned_histories_tests.blood::activity_timeout_no_double_resolve` |
| `worker_shutdown_awaits_activity_completion_flushing_result` | a hung in-flight RPC. `GrpcCaller.Scripted` answers synchronously; no seam to park a call and release it after shutdown starts |
| `max_tq_acts_set_passed_to_poll_properly` | gap 4: `WorkerConfig.max_task_queue_activities_per_second` is not copied onto `PollSourceConfig` when the SDK starts the activity poller (`PollSourceConfig.new(task_queue)` only). The client encodes the field when a caller sets `PollActivityOptions.max_tasks_per_sec` |
| `max_worker_acts_per_second_respected` | the activity rate limiter (`PollRateLimiter`), deferred with the tuner |
| `no_eager_activities_requested_when_worker_options_disable_it` | **LANDED** — `packages/core/eager_activities_tests.blood:79` (the leg by name) |
| `activity_tasks_from_completion_are_delivered` | **LANDED** — `packages/core/eager_activities_tests.blood:113` (the leg by name) |
| `retryable_net_error_exhaustion_is_nonfatal` | gap 5: a retryable `Internal` on complete fails the completion (`MalformedActivityCompletion`). Their core swallows it and shutdown still finishes |
| `cant_complete_activity_with_unset_result_payload` | gap 6: `Completed { result: None }` is sent. Their core rejects it as `MalformedActivityCompletion` before any RPC |
| `graceful_shutdown` | `graceful_shutdown_period` (outstanding activities are not cancelled on shutdown — noted on `activities.blood`) |
| `activities_must_be_flushed_to_server_on_shutdown` | the same hung-RPC seam as the shutdown/completion race above |
| Nexus / lang replayer legs | not in this file; not this lane |

### Production gaps (numbered; not fixed)

1. A heartbeat cancel does not wake an activity poll already blocked inside `ActPollStream.next`. Cancels are preferred only at the next `poll` entry.
2. An empty activity poll that is not a shutdown `continue`s without `OwnedMeteredSemPermit.release` (`pollers.blood` `ActPollStream.poll_once`). Their permit drops on that path. A worker whose outstanding cap is ≤ the number of consecutive timeouts blocks the retry.
3. `ActivityTaskManager.complete` of an untracked token fails `MalformedActivityCompletion`. Their `activity_not_found_returns_ok` returns `Ok` and does not call the server.
4. `packages/sdk/worker.blood` builds `ActivityTaskPollSource.Network` with `PollSourceConfig.new(task_queue)`, dropping `max_task_queue_activities_per_second`. The poll request therefore never carries `max_tasks_per_second` from worker config.
5. A non-`NotFound`, non-payload-limit error from `complete_activity_task` / `fail_activity_task` fails the lang completion. Their activity worker treats retry exhaustion of a retryable status as non-fatal.
6. A successful completion with an unset result payload is forwarded. Their core rejects it before the RPC.
## M6 Lane 5 — the client crate's unit tests (2027-01-01, `packages/client`, branch `feat/m6-lane5`)

Shipped: **55 client-crate unit tests** ported by name into four new test files. Oracle:
temporalio/sdk-rust `crates/client/src` @ `5aee6c9`, the `#[cfg(test)] mod tests` blocks of
`retry.rs`, `grpc.rs`, `lib.rs`, `errors.rs` and `workflow_handle.rs`. `blood check` clean,
`blood lint` 130 (baseline, 0 new), **565 offline** workspace tests pass (was 510). No production
file touched — the lane adds test files only.

| file | their source | tests |
|---|---|---|
| `packages/client/client_retry_tests.blood` (new) | `crates/client/src/retry.rs` (`mod tests`) | 9 |
| `packages/client/client_grpc_tests.blood` (new) | `crates/client/src/grpc.rs` (`mod tests`) | 12 |
| `packages/client/client_lib_tests.blood` (new) | `crates/client/src/lib.rs` (`mod tests`) — the `start_workflow_interceptor_tests` + `list_workflows_tests` modules | 18 |
| `packages/client/client_errors_tests.blood` (new) | `crates/client/src/errors.rs` (`mod tests`) — the status → variant attribution | 8 |
| `packages/client/client_workflow_handle_tests.blood` (new) | `crates/client/src/workflow_handle.rs` (`mod tests`) | 8 |

### Divergences

- 2027-01-01 — **the forwarded `CallFailure` loses its `CallFailureKind`.** `retry.blood`'s
  `call_bytes` builds the forwarded failure with `kind: .Plain` unconditionally; theirs forwards
  the original `tonic::Status`, whose source chain survives. A caller therefore cannot tell a
  transport death from a server status after the retry budget runs out. **Production gap** (not
  fixed in this lane — production edits are out of Lane 5's scope): `call_bytes` should carry the
  incoming `CallFailure.kind` into the `ForwardError`. The two ports that would assert on the
  kind (`received_request_not_sent_again_when_retries_disabled`,
  `the unsent request is re-sent but the received one is not`) assert the call count instead.
- 2027-01-01 — **`WorkflowStartError.PayloadConversion` is unreachable from `start_workflow`.**
  Their `MemoValues` holds unserialized values and `start_workflow` serializes them, so a
  serialization failure surfaces as `.PayloadConversion` and the request is never sent. This
  port's `MemoField.value` is an already-encoded payload (the caller's conversion happens
  before the call), and the only conversion `start_workflow` performs itself is the static
  summary / details encoding — which cannot fail, because the converter is JSON-only with an
  identity codec. **Production gap**: the `.PayloadConversion` arm of `WorkflowStartError` has
  no reachable producer from `start_workflow`; a non-identity codec (deferred with the codec
  trait-object story) would restore it.
- 2027-01-01 — **`list_workflows` is page-shaped, not a stream.** Their `list_workflows` returns a
  lazy `Stream` that follows pages and honours a `limit`; this port returns ONE page
  (`WorkflowListPage`) and the caller loops on `next_page_token` (the empty token means
  "exhausted"). Their `limit` maps onto the server's `page_size`. This is the standing
  `workflow_list.blood` divergence, now pinned by the ports.
- 2027-01-01 — **`WorkflowHistory` is eager.** Their `WorkflowHistory` is a lazy `Stream` of
  pages; this port fetches every page eagerly and hands back the events. The page walk is the
  same; only the timing differs.
- 2027-01-01 — **the history fetch goes through the retry layer.** Their history mock is a
  `WorkflowService` trait mock, i.e. it sits BELOW the retrying client, so a failing page costs
  exactly one call. This port's fetch goes through the retrying call layer, so a `Unavailable`
  page is retried until the budget runs out before the `.Rpc` error surfaces.
- 2027-01-01 — **no codec layer in the converter.** Their
  `workflow_description_user_metadata_uses_codec` writes the summary / details with a
  byte-swapping codec; this port's converter is JSON-only, so the round-trip goes through the
  JSON encoding. Same property asserted (the metadata decodes to the strings the server sent).
- 2027-01-01 — **the timeout rides on the request, not on a `grpc-timeout` header.** Their
  `rpc_options_reach_the_request` reads `grpc-timeout` out of the request metadata; this port's
  per-call deadline is the `GrpcRequest.timeout_ms` field. Same value, different carrier.
- 2027-01-01 — **`tonic::Status`'s source chain has no blood equivalent.** Their
  `is_transport_cancelled` / `is_unsent_request` read the source chain; blood's `grpc` has none,
  so the call layer supplies the same two predicates out of band as `CallFailureKind`
  (`.Plain` / `.Transport` / `.Unsent`) — the standing `callback_based.blood` divergence.

### Parity — the 55 ported tests (their name → ours)

| # | their test (module) | ours | status |
|---|---|---|---|
| 1 | `retryable_errors` (retry.rs) | `client_retry_tests.blood::retry_retryable_errors` | matched (name prefixed: `call_tests.blood` already had `retryable_errors_through_the_call_layer`) |
| 2 | `is_transport_cancelled_false_for_plain_status` (retry.rs) | `client_retry_tests.blood::is_transport_cancelled_false_for_plain_status` | matched (the source chain is the `CallFailureKind` seam) |
| 3 | `received_request_not_sent_again_when_retries_disabled` (retry.rs, rstest 3 cases) | `client_retry_tests.blood::received_request_not_sent_again_when_retries_disabled` | different (the three server failures collapse into one `.Transport` kind; asserted on the call count) |
| 4 | `unsent_request_retries_do_not_use_retry_budget` (retry.rs) | `client_retry_tests.blood::the retry budget counts only the attempts that spent it` | matched |
| 5 | `unsent_request_retried_when_retries_disabled` (retry.rs) | `client_retry_tests.blood::the unsent request is re-sent but the received one is not` | different (the forwarded failure loses its kind — production gap above) |
| 6 | `task_poll_retries_forever` / `task_poll_retries_deadline_exceeded` (retry.rs) | `retry.blood` (already landed) | matched |
| 7 | `plain_cancelled_not_retried_on_normal_call` (retry.rs) | `retry.blood` (already landed) | matched |
| 8 | `message_too_large_not_retried` (retry.rs) | `retry.blood` (already landed) | matched |
| 9 | `retry_short_circuit` (retry.rs) | `retry.blood` (already landed) | matched |
| 10 | `retry_resource_exhausted` (retry.rs) | `retry.blood` (already landed) | matched |
| 11 | `long_poll_non_retryable_errors` / `long_poll_retryable_errors_never_fatal` (retry.rs) | `retry.blood` (already landed) | matched |
| 12 | `RetryConfigForCall` override (retry.rs, `grpc.rs`) | `client_retry_tests.blood::a per-call retry override replaces the connection's budget` | matched |
| 13 | `RetryConfigForCall` override (retry.rs, `grpc.rs`) | `client_retry_tests.blood::a per-call retry override can also forbid retries` | matched |
| 14 | the same-request-bytes rule (retry.rs) | `client_retry_tests.blood::every attempt re-sends the same request bytes` | matched |
| 15 | the last status the server sent (retry.rs) | `client_retry_tests.blood::a retryable status keeps its code and message` | matched |
| 16 | `namespaced_request!` (grpc.rs) | `client_grpc_tests.blood::the namespace header rides on a namespaced request` | matched |
| 17 | `namespaced_request!` (grpc.rs) | `client_grpc_tests.blood::a namespaced request carries the request's namespace` | matched |
| 18 | `IsUserLongPoll` on `get_workflow_execution_history` (grpc.rs) | `client_grpc_tests.blood::get_workflow_execution_history_is_a_user_long_poll_only_when_waiting_for_a_new_event` | matched |
| 19 | no `IsUserLongPoll` on `poll_workflow_execution_update` (grpc.rs) | `client_grpc_tests.blood::poll_workflow_execution_update_is_not_a_user_long_poll` | matched |
| 20 | `IsUserLongPoll` on `update_workflow_execution` (grpc.rs) | `client_grpc_tests.blood::update_workflow_execution_is_a_user_long_poll` | matched |
| 21 | the untagged RPCs (grpc.rs) | `client_grpc_tests.blood::the plain rpcs are_not_user_long_polls` | matched |
| 22 | `set_default_timeout` (grpc.rs) | `client_grpc_tests.blood::an explicit timeout overrides the tag's deadline` | matched |
| 23 | the per-call metadata (grpc.rs) | `client_grpc_tests.blood::the per-call metadata reaches the wire` | matched |
| 24 | `verify_all_workflow_service_methods_implemented` (grpc.rs) | `client_grpc_tests.blood::the ported rpc names are all workflow service rpcs` | different (the upstream proto is not vendored here; the ported RPC set is pinned instead) |
| 25 | `verify_all_workflow_service_methods_implemented` (grpc.rs) | `client_grpc_tests.blood::every ported rpc reaches the wire under its upstream name` | different (as above) |
| 26 | the list request shape (lib.rs) | `client_grpc_tests.blood::the count request carries the query and the namespace` | matched |
| 27 | the list request shape (lib.rs) | `client_grpc_tests.blood::the list request carries the page size and the page token` | matched |
| 28 | `list_workflows_paginates_through_all_results` (lib.rs) | `client_lib_tests.blood::list_workflows_paginates_through_all_results` | different (page-shaped, not a stream) |
| 29 | `list_workflows_continues_after_empty_page` (lib.rs) | `client_lib_tests.blood::list_workflows_continues_after_empty_page` | different (page-shaped) |
| 30 | `list_workflows_respects_limit` (lib.rs) | `client_lib_tests.blood::list_workflows_respects_limit` | different (the cap is the page size) |
| 31 | `list_workflows_limit_less_than_page_size` (lib.rs) | `client_lib_tests.blood::list_workflows_limit_less_than_page_size` | different (the cap is the page size) |
| 32 | `list_workflows_empty_results` (lib.rs) | `client_lib_tests.blood::list_workflows_empty_results` | matched |
| 33 | the page-token walk (lib.rs) | `client_lib_tests.blood::list_workflows_passes_the_next_page_token` | matched (the port's caller-loop shape) |
| 34 | `list_workflows_exposes_typed_memo` (lib.rs) | `client_lib_tests.blood::list_workflows_exposes_typed_memo` | matched |
| 35 | `count_workflows` (lib.rs) | `client_lib_tests.blood::count_workflows_returns_the_count` | matched |
| 36 | `count_aggregation_group_gets_typed_value` (lib.rs) | `client_lib_tests.blood::count_workflows_reports_the_aggregation_groups` | different (the typed `get::<i64>` accessor needs the search-attribute machinery; the raw payloads + the count are asserted) |
| 37 | `start_workflow` request shape (lib.rs) | `client_lib_tests.blood::start_workflow_sends_the_workflow_type_and_task_queue` | matched |
| 38 | `start_workflow_without_memo_sends_none` (lib.rs) | `client_lib_tests.blood::start_workflow_without_memo_sends_none` | matched |
| 39 | `rpc_options_reach_the_request` (lib.rs) | `client_lib_tests.blood::rpc_options_reach_the_request` | matched (the timeout rides on the request) |
| 40 | `rpc_options_reach_the_request` (lib.rs) | `client_lib_tests.blood::rpc_options_reach_the_list_request` | matched |
| 41 | `rpc_options_reach_the_request` (lib.rs) | `client_lib_tests.blood::a per-call retry config reaches_the_list_request` | matched |
| 41a | `start_workflow_encodes_memo_with_payload_converter_and_codec` (lib.rs) | `client_lib_tests.blood::start_workflow_encodes_memo_with_payload_converter_and_codec` | matched (no codec layer) |
| 41b | `start_workflow_encodes_user_metadata_with_codec` (lib.rs) | `client_lib_tests.blood::start_workflow_encodes_user_metadata_with_codec` | matched (the `signal_with_start: true` case is DEFERRED — the RPC is ported since the client RPC-surface lane, PR #110, but the **leg** is still missing) |
| 41c | `start_workflow_reports_memo_serialization_errors` (lib.rs) | `client_lib_tests.blood::start_workflow_reports_memo_serialization_errors` | different (unreachable here — see the production gap below) |
| 41d | `list_workflows_yields_codec_error_then_ends` (lib.rs) | `client_lib_tests.blood::list_workflows_yields_codec_error_then_ends` | different (the error surfaces from the page's accessor, not from a stream item) |
| 42 | `WorkflowStartError::from_status` (errors.rs) | `client_errors_tests.blood::the start error attributes an already_exists_status` | matched |
| 43 | `WorkflowStartError::from_status` (errors.rs) | `client_errors_tests.blood::the start error attributes_any_other_status_to_rpc` | matched |
| 44 | `WorkflowQueryError::from_status` (errors.rs) | `client_errors_tests.blood::the query error attributes_a_not_found_status` | matched |
| 45 | `WorkflowUpdateError::from_status` (errors.rs) | `client_errors_tests.blood::the update error attributes_a_not_found_status` | matched |
| 46 | `WorkflowInteractionError::from_status` (errors.rs) | `client_errors_tests.blood::the interaction error attributes_a_not_found_status` | matched |
| 47 | `update_with_start_error_without_details_is_rpc` (errors.rs) | `client_errors_tests.blood::a_status_without_details_is_an_rpc_error` | different (the multi-operation reconstruction is deferred — see the ledger) |
| 48 | `From<WorkflowInteractionError> for WorkflowGetResultError` (errors.rs) | `client_errors_tests.blood::the get_result_error_converts_from_an_interaction_error` | matched |
| 49 | `WorkflowGetResultError::is_workflow_outcome` (errors.rs) | `client_errors_tests.blood::the workflow outcome errors are_told_apart_from_the_rpc_ones` | matched |
| 50 | `workflow_history_workflow_id_roundtrips` (workflow_handle.rs) | `client_workflow_handle_tests.blood::workflow_history_workflow_id_roundtrips` | matched |
| 51 | `workflow_history_fetches_pages_lazily` (workflow_handle.rs) | `client_workflow_handle_tests.blood::workflow_history_fetches_pages_lazily` | different (eager fetch) |
| 52 | `workflow_history_yields_page_error_then_ends` (workflow_handle.rs) | `client_workflow_handle_tests.blood::workflow_history_yields_page_error_then_ends` | different (eager fetch; the retry layer is above the mock) |
| 53 | `workflow_result_details_support_typed_decoding` (workflow_handle.rs) | `client_workflow_handle_tests.blood::workflow_result_details_support_typed_decoding` | matched |
| 54 | `workflow_result_detail_conversion_errors_are_reported` (workflow_handle.rs) | `client_workflow_handle_tests.blood::workflow_result_detail_conversion_errors_are_reported` | matched |
| 55 | `workflow_description_memo_uses_saved_converter` (workflow_handle.rs) | `client_workflow_handle_tests.blood::workflow_description_memo_uses_saved_converter` | matched |
| 56 | `workflow_description_user_metadata_uses_codec` (workflow_handle.rs) | `client_workflow_handle_tests.blood::workflow_description_user_metadata_uses_codec` | different (no codec layer) |
| 57 | `workflow_description_rejects_negative_history_length` (workflow_handle.rs) | `client_workflow_handle_tests.blood::workflow_description_rejects_negative_history_length` | matched |
| 58 | `workflow_description_accessors_expose_decoded_fields` (workflow_handle.rs) | `workflow_handle_tests.blood::describe_accessors_expose_the_decoded_fields` (already landed) | matched |
| 59 | `metadata_validates_and_exposes_values` (rpc_options.rs) | `options_tests.blood::metadata_validates_and_exposes_values` (already landed) | matched |

### Deferred (blocked)

| their test (module) | blocked on |
|---|---|
| `update_with_start_error_attributes_start_already_started` (errors.rs) | **closed 2027-01-01** — see "Proto status-details closure". Was blocked on `google.rpc.Status` + `errordetails` not being in `closure.txt`. |
| `update_with_start_error_attributes_update_failure` (errors.rs) | **closed 2027-01-01** — same closure |
| `update_with_start_error_skips_successful_start` (errors.rs) | **closed 2027-01-01** — same closure |
| `count_aggregation_group_gets_typed_value`'s typed accessor (lib.rs) | the search-attribute machinery (`SearchAttributes` / `SearchAttributeKey` / `SearchAttributeValue`) — deferred with the search-attribute update work; the raw payloads + the count are ported |
| `nexus_start_claims_the_request_id_for_starts_and_signals` (lib.rs) | the `SignalWithStartWorkflowExecution` RPC + the Nexus request-id machinery (`__internal::scope_nexus_links` / `claim_nexus_request_id`) |
| `keep_alive_defaults` (lib.rs) | `ClientKeepAliveOptions` (blood's `grpc` has no keep-alive knob) |
| `connect_timeout_bounds_connection_attempt` (lib.rs) | a live socket — it measures the wall clock against a blackholed address |
| the ten `tls_custom_verifier_tests` (lib.rs) | the TLS surface (`TlsOptions` / `ClientCertResolver` / `ServerCertVerifier`); blood's `tls` package has no rustls-style custom verifier seam |
| the ten `dns.rs` tests | `DnsLoadBalancingOptions` + `validate_and_get_dns_lb` + `endpoint_uri` — the DNS-load-balancing subsystem is not ported |
| the three `proxy.rs` tests | `HttpConnectProxyOptions` + the CONNECT proxy transport — the HTTP-connect-proxy subsystem is not ported |
| the three `replaceable.rs` tests | `SharedReplaceableClient` (their `Cow`-returning, generation-counting client wrapper) — not ported |
| `plugins_follow_target_lifecycles` (plugins.rs) | the `ClientPlugin` trait + `apply_connection_plugins` / `apply_client_plugins` — not ported |
| the ~19 `envconfig.rs` tests | **closed 2027-01-01** — see §"envconfig" |
| the ~21 `worker.rs` tests | **closed 2027-01-01** — the 18 `mod tests` legs + the grpc closures; see §"Client worker registry — multi-worker" |
| the ~43 `schedules.rs` tests | the `DescribeSchedule` / `UpdateSchedule` / `DeleteSchedule` / `PatchSchedule` / `ListSchedules` RPCs + the schedule handle — none of the five schedule RPCs is ported |
| `by_id_requests_carry_resource_id` (async_activity_handle.rs, rstest 2 cases) | `AsyncActivityHandle` + the `RespondActivityTaskCompletedById` / `RespondActivityTaskFailedById` / `RespondActivityTaskCanceledById` RPCs (only `RecordActivityTaskHeartbeatById` is ported) |
| `result_decodes_failure_attributes_with_codec` / `describe_decodes_failure_attributes_with_codec` / `describe_leaves_references_to_the_accessor_that_reads_them` (activity/activity_handle.rs) | the `PollActivityExecution` / `DescribeActivityExecution` RPCs + the standalone-activity handle + the external-storage reference machinery |
| `payload_limits_warn_only_vs_error` (grpc.rs) | already ported in `packages/common/payload_limits_tests.blood` |
| `start_workflow_sends_versioning_override` (lib.rs) | `VersioningOverride` is not on this port's `WorkflowStartOptions` (the versioning-override surface is deferred with the worker-versioning work) |
| `signal_with_start_workflow_encodes_memo` (lib.rs) | the RPC is ported (`packages/client/signal_with_start.blood:70`, `rpc: "SignalWithStartWorkflowExecution"` — the client RPC-surface lane, PR #110); the **leg** is still missing |
| the four `signal_with_start_*` interceptor legs (lib.rs) | the `ClientInterceptor` chain (the RPC is ported since PR #110) |
| the five `interceptors_*` / `custom_client_defaults_to_empty_chain` / `payload_conversion_waits_for_next_future_poll` legs (lib.rs) | the `ClientInterceptor` chain (deferred — see the standing interceptor divergence) |
| the seven `update_with_start_*` legs (lib.rs) | the `ExecuteMultiOperation` RPC + the `WorkflowUpdateWithStartError` type + the multi-operation protos |

## M6 Lane 5b — more of the client crate's unit tests (2027-01-01, `packages/client`, branch `feat/m6-lane5b`)

Follow-on to Lane 5. Shipped: **25 more client-crate unit tests** ported by name. Oracle:
temporalio/sdk-rust `crates/client/src` @ `5aee6c9`, the `#[cfg(test)] mod tests` blocks of
`grpc.rs`, `lib.rs`, `retry.rs`, `workflow_handle.rs` and `async_activity_handle.rs`.
`blood check` clean, `blood lint` 130 (baseline, 0 new), **600 offline** workspace tests pass
(was 575 on `origin/main` @ `eb9eafa`, which merged Lane 4). No production file touched — the
lane adds test files only.

| file | their source | tests |
|---|---|---|
| `packages/client/client_rpc_surface_tests.blood` (new) | `crates/client/src/grpc.rs` (`mod tests`) + `crates/client/src/async_activity_handle.rs` | 8 |
| `packages/client/client_retry_tests.blood` (+2) | `crates/client/src/retry.rs` | 2 |
| `packages/client/client_lib_tests.blood` (+8) | `crates/client/src/lib.rs` + `crates/client/src/grpc.rs` | 8 |
| `packages/client/client_grpc_tests.blood` (+4) | `crates/client/src/grpc.rs` | 4 |
| `packages/client/client_workflow_handle_tests.blood` (+3) | `crates/client/src/workflow_handle.rs` | 3 |

### Divergences

- 2027-01-01 — **the service-membership checks are inverted.** Upstream's
  `verify_all_*_service_methods_implemented` assert that EVERY RPC in the upstream service proto
  is implemented by the raw client. This port implements 14 of the 123 `WorkflowService` RPCs
  (docs/API-AUDIT.md §"RPC surface"), so the assertion cannot hold. The lane ports upstream's
  `verify_methods` helper **verbatim** — the vendored upstream protos under
  `packages/protos/protos/` are parsed for their `rpc` lines and compared with the same
  lowercase-and-strip-underscores key — but the comparison runs the other way: the ported RPC
  names must be a subset of the proto's, and the proto's RPC count is pinned (123 / 15 / 95 /
  6 / 2) so a proto bump shows up. The subset direction still protects the invariant upstream's
  test protects: a typo'd RPC name fails the test.
- 2027-01-01 — **the upstream protos are read from disk at test time.** Their test embeds the
  proto with `include_str!`; this port reads `packages/protos/protos/...` through `std.sys.Fs`.
  The workspace root is not the process CWD when the tests run from a package directory, so the
  path is resolved by walking up from the CWD.
- 2027-01-01 — **the health service's RPCs are generated but not wired.** `grpc/health/v1/health.proto`
  is in the proto closure (`packages/protos/tools/closure.txt`) and the generated
  `grpc.health.v1.HealthClient` carries `check` and `watch`, but the client's own raw-RPC layer
  exposes no health client, so both RPCs count as not implemented. **Production gap** (not fixed
  here — production edits are out of Lane 5b's scope): the raw client should expose the health
  service next to the workflow service.
- 2027-01-01 — **the by-id resource-id derivation has no production counterpart.** Upstream's
  `activity_resource_id` is a private helper of `async_activity_handle.rs`, reached through the
  `AsyncActivityHandle`. This port has no async-activity handle, so the lane mirrors the
  derivation as a test-local helper and asserts the property on the by-id requests.
  **Production gap**: `packages/client` has no `activity_resource_id` equivalent, so a caller
  building a by-id request has to derive the key themselves.
- 2027-01-01 — **the eager-start legs are ported without the worker set.** Upstream's
  `start_workflow_execution` `proxier!` closure reserves a WFT slot before the request goes out
  and attaches the reservation's `WorkerDeploymentOptions` as
  `eager_worker_deployment_options`; with a worker set registered but no free slot it also clears
  `request_eager_execution`. The client-side worker registry **is** ported (the multi-worker
  lane, 2027-01-01), so the lane ports the observable legs that do not need it: with no worker set the eager-start flag reaches the
  request untouched and no deployment options are attached, and a start whose reply carries an
  `eager_workflow_task` still succeeds and yields the server's run id. The dispatch leg is
  DEFERRED with the worker subsystem.
- 2027-01-01 — **the identity codec leaves the payloads alone.** Upstream's
  `workflow_result_details_support_typed_decoding` asserts `assert_ne!(details.raw(), payloads)`
  — their `XorCodec` rewrites every byte. This port's `PayloadCodec` is a value type with only
  the identity codec (no trait-object seam), so the raw payloads are the caller's payloads
  unchanged. The lane asserts the equality and records the property.
- 2027-01-01 — **the namespace header is written on every RPC, including the non-namespaced
  ones.** Upstream's `namespaced_request!` macro only touches the RPCs that carry a namespace
  field, and `get_system_info` has no such closure — so upstream sends no `temporal-namespace`
  header there. This port's `Connection.call_metadata` always writes the header, and the
  non-namespaced `get_system_info` passes an empty namespace, so the header goes out with an
  empty value (and a per-call `temporal-namespace` on that RPC is replaced by the empty string
  rather than surviving). **Production gap** (not fixed in this lane — production edits are out
  of its scope): `Connection.call_metadata` should skip the namespace header for a request that
  carries no namespace, the way upstream's `namespaced_request!` does. The lane's test pins the
  CURRENT behaviour and names the gap.

### Parity — the 25 ported tests (their name → ours)

| # | their test (module) | ours | status |
|---|---|---|---|
| 1 | `verify_all_workflow_service_methods_implemented` (grpc.rs) | `client_rpc_surface_tests.blood::verify_all_workflow_service_methods_implemented` | different (the assertion is inverted — the port implements a subset) |
| 2 | `verify_all_operator_service_methods_implemented` (grpc.rs) | `client_rpc_surface_tests.blood::verify_all_operator_service_methods_implemented` | different (as above) |
| 3 | `verify_all_cloud_service_methods_implemented` (grpc.rs) | `client_rpc_surface_tests.blood::verify_all_cloud_service_methods_implemented` | different (as above) |
| 4 | `verify_all_test_service_methods_implemented` (grpc.rs) | `client_rpc_surface_tests.blood::verify_all_test_service_methods_implemented` | different (as above) |
| 5 | `verify_all_health_service_methods_implemented` (grpc.rs) | `client_rpc_surface_tests.blood::verify_all_health_service_methods_implemented` | different (as above) |
| 6 | `can_mock_services` (grpc.rs) | `client_rpc_surface_tests.blood::can_mock_services` | matched (their `list_namespaces` mock is a `WorkflowService` RPC this port does not implement; the mock answers a ported RPC instead) |
| 7 | `raw_client_retry_compiles` (grpc.rs) | `client_rpc_surface_tests.blood::raw_client_retry_compiles` | different (the operator / cloud / test / health services are not ported, so the compile check covers the workflow service only) |
| 8 | `by_id_requests_carry_resource_id` (async_activity_handle.rs, rstest 2 cases) | `client_rpc_surface_tests.blood::by_id_requests_carry_resource_id` | different (the derivation has no production counterpart — see the divergence) |
| 9 | `transport_sourced_cancelled_retried_on_full_budget` (retry.rs) | `client_retry_tests.blood::transport_sourced_cancelled_retried_on_full_budget_through_the_call_layer` | different (the handler-level port already lives in `retry.blood` under the upstream name; this one drives the whole call layer) |
| 10 | the transport death under a "no retries" budget (retry.rs) | `client_retry_tests.blood::a transport death is not retried_when_retries_are_disabled` | matched |
| 11 | `count_aggregation_group_gets_typed_value` (lib.rs) | `client_lib_tests.blood::count_aggregation_group_gets_typed_value` | different (the typed `get::<i64>` accessor needs the search-attribute machinery; the raw group values + the count are asserted) |
| 12 | the same group through the count RPC (lib.rs) | `client_lib_tests.blood::count_aggregation_group_gets_typed_value_through_the_count_rpc` | different (as above) |
| 13 | `rpc_options_reach_the_request` (lib.rs), third leg | `client_lib_tests.blood::rpc_options_reach_the_request_the_per_call_retry_config_reaches_the_start_request` | matched |
| 14 | `start_workflow_encodes_user_metadata_with_codec` (lib.rs), decode-back leg | `client_lib_tests.blood::start_workflow_encodes_user_metadata_with_codec_the_summary_and_details_decode_back` | matched (no codec layer) |
| 15 | `eager_reservations_attach_deployment_options` (grpc.rs) | `client_lib_tests.blood::eager_reservations_attach_deployment_options` | different (the worker-set leg is deferred; the no-worker-set leg is asserted) |
| 16 | the same, without the eager flag (grpc.rs) | `client_lib_tests.blood::eager_reservations_attach_deployment_options_without_the_eager_flag` | different (as above) |
| 17 | `connection_eager_start_dispatches_wft` (grpc.rs) | `client_lib_tests.blood::connection_eager_start_dispatches_wft` | different (the dispatch leg is deferred; the response leg is asserted) |
| 18 | `workflow_description_rejects_negative_history_length` (workflow_handle.rs), error-text leg | `client_workflow_handle_tests.blood::workflow_description_rejects_negative_history_length_the_error_text_names_the_bad_length` | matched (the whole `Encoding error: workflow history_length must be non-negative, got -1` text) |
| 19 | `workflow_description_accessors_expose_decoded_fields` (workflow_handle.rs), unknown-status leg | `client_workflow_handle_tests.blood::workflow_description_accessors_expose_decoded_fields_the_unknown_status_is_reported_as_unknown` | matched |
| 20 | `workflow_result_details_support_typed_decoding` (workflow_handle.rs), codec leg | `client_workflow_handle_tests.blood::workflow_result_details_support_typed_decoding_the_identity_codec_leaves_the_payloads_alone` | different (the identity codec leaves the payloads unchanged) |
| 21 | `namespaced_request!` (grpc.rs) | `client_grpc_tests.blood::every_namespaced_rpc_carries_its_own_namespace` | matched (the request's namespace reaches the header for every namespaced ported RPC) |
| 22 | `namespaced_request!` (grpc.rs) | `client_grpc_tests.blood::the request's namespace replaces_a_per_call_namespace_header` | matched (upstream `insert`s the header, so the request's namespace wins) |
| 23 | `namespaced_request!` (grpc.rs) | `client_grpc_tests.blood::a per_call_namespace_header_survives_on_a_non_namespaced_rpc` | different (this port writes the empty namespace instead of leaving the per-call header alone — see the divergence) |
| 24 | the `proxier!` tags (grpc.rs) | `client_grpc_tests.blood::every_ported_rpc_takes_the_deadline_its_tag_selects` | matched (the whole ported set takes the ordinary deadline except the tagged RPCs) |
| 25 | `count_aggregation_group_gets_typed_value` (lib.rs), multi-value leg | `client_lib_tests.blood::count_aggregation_group_gets_typed_value_with_several_group_values` | different (the typed accessor is deferred; the raw group values at each index are asserted) |

### Deferred (blocked) — Lane 5b

| their test (module) | blocked on |
|---|---|
| `keep_alive_defaults` (lib.rs) | `ClientKeepAliveOptions` — blood's `grpc` has no keep-alive knob (confirmed: no `grpc.*keep*` symbol) |
| `connect_timeout_bounds_connection_attempt` (lib.rs) | a live socket — it measures the wall clock against a blackholed address; the config leg is not observable either (`grpc.ChannelConfig` has no `connect_timeout_ms` accessor) |
| `nexus_start_claims_the_request_id_for_starts_and_signals` (lib.rs) | the Nexus request-id machinery (`__internal::scope_nexus_links` / `claim_nexus_request_id`) + the `SignalWithStartWorkflowExecution` RPC |
| `start_workflow_sends_versioning_override` (lib.rs) | `VersioningOverride` is not on this port's `WorkflowStartOptions` |
| `signal_with_start_workflow_encodes_memo` (lib.rs) | the `SignalWithStartWorkflowExecution` RPC has no typed client wrapper |
| the five `interceptors_*` / `custom_client_defaults_to_empty_chain` / `payload_conversion_waits_for_next_future_poll` legs (lib.rs) | the `ClientInterceptor` chain (the standing interceptor divergence) |
| the seven `update_with_start_*` legs (lib.rs) | **partially closed 2027-01-01** — acceptance loop + error type landed; versioning-override cases and the interceptor leg remain (see "Proto status-details closure") |
| the three `update_with_start_error_*` legs (errors.rs) | **closed 2027-01-01** — `google.rpc.Status` + `errordetails` are in the closure |
| the ten `tls_custom_verifier_tests` (lib.rs) + `tls_tests.rs` | the TLS surface (`TlsOptions` / `ClientCertResolver` / `ServerCertVerifier`) — unchanged from Lane 5's ledger |
| the ten `dns.rs` tests | the DNS-load-balancing subsystem — unchanged from Lane 5's ledger |
| the three `proxy.rs` tests | the HTTP-connect-proxy subsystem — unchanged from Lane 5's ledger |
| the three `replaceable.rs` tests | `SharedReplaceableClient` — unchanged from Lane 5's ledger |
| `plugins_follow_target_lifecycles` (plugins.rs) | the `ClientPlugin` trait — unchanged from Lane 5's ledger |
| the ~19 `envconfig.rs` tests | **closed 2027-01-01** — see §"envconfig" |
| the ~21 `worker.rs` tests | **closed 2027-01-01** — the 18 `mod tests` legs + the grpc closures; see §"Client worker registry — multi-worker" |
| the ~43 `schedules.rs` tests | the schedule handle + the `ScheduleDescription` / `ScheduleSummary` types (24 schedule types are absent; the five schedule RPCs have no client wrapper) — unchanged from Lane 5's ledger |
| `result_decodes_failure_attributes_with_codec` / `describe_decodes_failure_attributes_with_codec` / `describe_leaves_references_to_the_accessor_that_reads_them` (activity/activity_handle.rs) | the `PollActivityExecution` / `DescribeActivityExecution` RPCs + the standalone-activity handle — unchanged from Lane 5's ledger |
| the seven `nexus/tests.rs` tests | the `#[nexus_rpc::service]` macro + the Nexus client + the interceptor chain — unchanged from Lane 5's ledger |
| the `start_workflow_execution` slot-reservation leg + the eager-task dispatch leg (grpc.rs) | **closed 2027-01-01** — ported in `worker_registry_tests.blood`; see §"Client worker registry — multi-worker" |

## Gap fixes — call_bytes keeps CallFailureKind (2027-01-01, `feat/gap-fixes`)

- 2027-01-01 — **`call_bytes` forwards the incoming `CallFailure.kind`.** Their
  `RetryPolicy::ForwardError(e)` returns the original `tonic::Status`, so the source chain still
  answers `is_transport_cancelled` / `is_unsent_request` after the budget runs out. The port had
  rebuilt the failure with `kind: .Plain`. `RetryDecision.ForwardError` now carries `kind`, and
  `call_bytes` fails with that kind. The two Lane 5 rows that were `different` only because the
  kind was dropped are now **matched**:
  `received_request_not_sent_again_when_retries_disabled` and
  `unsent_request_retried_when_retries_disabled` (ported as
  `the unsent request is re-sent but the received one is not`). The kind itself is pinned by
  `gap_fixes_tests.blood::forwarded_transport_failure_keeps_its_kind` and
  `forwarded_unsent_failure_keeps_its_kind` (Lane 5b owns the existing `*_tests.blood` files).

## Gap fixes — start_workflow surfaces a codec rejection (2027-01-01, `feat/gap-fixes`)

- 2027-01-01 — **`WorkflowStartError.PayloadConversion` is reachable from `start_workflow`.** Their
  `encoded_memo` serializes memo values and then runs `encode_payloads` through the codec; a
  failure is `PayloadConversion` and the request is not sent. This port's `MemoField.value` is
  already a payload, so the producer is the codec pass: `encode_memo` now calls
  `PayloadCodec.try_encode`, and `DataConverter.to_payload` does too (static summary / details).
  A user codec is still not a trait object (`DataConverter` is `Copy`); `PayloadCodec.failing`
  is the value that makes `encode` return `Err`, reporting the fixed `CODEC_ENCODE_ERROR`
  (`"memo serialization failure"`). Pinned by
  `gap_fixes_tests.blood::gf_start_workflow_reports_memo_serialization_errors` (the Lane 5 name
  is already taken by the weaker port in `client_lib_tests.blood`, which this session does not
  edit). Status: **matched** for the failure path; the pre-encoded memo field remains the
  standing reduction.

## Gap fixes — empty activity poll releases its slot (2027-01-01, `feat/gap-fixes`)

- 2027-01-01 — **An empty activity poll drops its permit.** Their `TaskPollerStream` `continue`s
  on a long-poll timeout and the `permit` goes out of scope (`Drop`). Blood has no `Drop`, and
  `ActPollStream.poll_once` continued without `OwnedMeteredSemPermit.release`, so each timeout
  held a slot. A worker whose outstanding cap was ≤ the number of consecutive timeouts blocked
  the retry. The release is now explicit on that arm (the shutdown arm already released).
  `activity_poll_timeout_retries` runs at a cap of 1 and is **matched** — the four-slot workaround
  is gone.

## Gap fixes — untracked activity complete returns Ok (2027-01-01, `feat/gap-fixes`)

- 2027-01-01 — **Completing an untracked activity returns `Ok`.** Their `WorkerActivityTasks::complete`
  warns and returns when the token is not in the outstanding map; the public
  `complete_activity_task` then returns `Ok(())` and the mock expects zero completion RPCs. The
  port failed `MalformedActivityCompletion`. It now increments `unknown_completions` and returns.
  `activity_not_found_returns_ok` is **matched**. `activity_manager_ignores_a_completion_for_an_untracked_token`
  asserted the old error; it now asserts `Ok` and the counter.

## Gap fixes — task-queue activity rate reaches the poll (2027-01-01, `feat/gap-fixes`)

- 2027-01-01 — **`max_task_queue_activities_per_second` is copied onto the activity poll.** Their
  `LongPollBuffer::new_activity_task` sets `ActivityTaskOptions.max_tps` from
  `config.max_task_queue_activities_per_second`, and the client encodes it as
  `task_queue_metadata.max_tasks_per_second`. The port's client already encoded
  `PollActivityOptions.max_tasks_per_sec`, but `sdk` worker start built
  `PollSourceConfig.new(task_queue)` and dropped the rate. `activity_poll_config` is that copy;
  `Worker.run_for` uses it. `max_tq_acts_set_passed_to_poll_properly` is **matched** (rate 9.28
  on the decoded poll request).

## Gap fixes — unset activity success payload is rejected (2027-01-01, `feat/gap-fixes`)

- 2027-01-01 — **A successful completion with an unset result is not sent.** Their
  `validate_activity_completion` rejects `Completed { result: None }` as
  `MalformedActivityCompletion` ("Activity completions must contain a `result` payload (which may
  be empty)") before any RPC. The port forwarded `None` as an empty `Payloads`.
  `reject_unset_activity_result` runs at the start of `ActivityTaskManager.complete`, before the
  outstanding-map removal, so a rejection keeps the slot. `cant_complete_activity_with_unset_result_payload`
  is **matched**. Their check also covers local activities (it sits on `Worker::complete_activity_task`
  before the local/remote split); this port's local-activity completions still accept an unset
  result, because the stamp tests complete local activities with `Success {}` and that path does
  not send a result RPC.
### M6 L0-i gate fix — config validation moved to the build boundary (2027-01-01)

- 2027-01-01 — **`Worker.validate` no longer runs `WorkerConfig.validate`.** Their
  `Worker::validate` (worker/mod.rs:668) is async-only (describe namespace + payload limits +
  eager pollers); the config rules live in `WorkerConfigBuilder::build` (worker/mod.rs:354, the
  SimpleMaximum>=2 rule at :406). Our port had folded the build rules into `validate`, which the
  sticky lane's new SimpleMaximum rule made fatal for the REPLAY worker: their
  `replay/mod.rs:79-80` sets `max_cached_workflows = 1` + `SimpleMaximum(1)` AFTER build, and
  `Worker::new` (pub(crate), :633) validates nothing. Caught by the L0-i merge gate
  (`client_override_describe_namespace_precedes_fallback` — InvalidConfig on the replay path).
- 2027-01-01 — **core `WorkerValidationError` drops the `InvalidConfig` variant** (theirs has
  only `NamespaceDescribeError`, worker/mod.rs:1807). The lang boundary gains
  `WorkerCreateError.InvalidConfig` — their build error is an anyhow string; typing it is our
  divergence, at the same lifecycle point (create, not run).

## M6 Lane 7 — the lang-level `WorkflowReplayer` (2027-01-01, branch `feat/m6-lane7`)

Lane 7 ports temporalio/sdk-rust's **lang SDK `WorkflowReplayer`** (their
`crates/sdk/src/workflow_replayer.rs`, 542 LOC) on top of the landed L0-i replay core — the
headline feature: feed a `WorkflowHistory` through a registered workflow and get back the
per-history replay outcome, in input order. The core legs (the `HistoryFeeder` pair, the
length-delimited `History` reader, the chunking feature pin, the gold/fanout/history_info
fixtures) landed in the three commits before this lane's SDK + test commits.

### What landed where

| commit | surface |
|---|---|
| `3783a3d` | core: `TestHistoryBuilder::from_history` + the length-delimited `History` reader + `HistoryFeeder`/`HistoryFeederStream` + 69 gold fixtures (`packages/core/replay.blood`, `history_builder.blood`) |
| `b533a55` | core: `WM_DISABLE_WORKFLOW_TASK_CHUNKING` feature pin + the chunking `try_use` in `get_metadata_for_wft_complete` — the ONE flagged `workflows.blood` edit; `wt_core_internal_flags` mirror-test 4→5 |
| `0167ed4` | core tests: the gold ×2 + fanout + chunking + history_info ×2 + the feeder leg (`packages/core/replay_tests.blood`, 7 legs) |
| this lane | sdk: `packages/sdk/workflow_replayer.blood` (513 LOC) + `packages/sdk/replay_tests.blood` (423 LOC) + the fail-leg hook + the eviction LRU fallback + the `DriveOutcome.failed_task` / `WorkflowYield.FailedTask` surfacing |

### Replay-worker mapping (their `workflow_replayer.rs` → ours)

| their surface | ours (`packages/sdk/workflow_replayer.blood`) |
|---|---|
| `WorkflowReplayer::new(options)` | `WorkflowReplayer.new(opts)` (`needs { Clock, Random, Tasks }`) |
| `WorkflowReplayer::options(&self)` | — not ported (no accessor; see divergences) |
| `WorkflowReplayer::replay_workflow(history)` | `WorkflowReplayer.replay_workflow(r, history)` — `r` by view |
| `WorkflowReplayer::replay_workflows(histories)` | `WorkflowReplayer.replay_workflows(r, histories)` |
| `WorkflowReplayerOptions::new()` | `WorkflowReplayerOptions.new()` |
| `.register_workflow::<T>()` | `WorkflowReplayerOptions.register_workflow(opts, wf)` |
| `.with_worker_plugins(...)` (experimental) | `WorkflowReplayerOptions.worker_plugin(opts, plugin)` |
| `.with_worker_interceptors(...)` | `WorkflowReplayerOptions.worker_interceptor(opts, interceptor)` |
| `.workflow_failure_errors({Nondeterminism})` | `WorkflowReplayerOptions.workflow_failure_errors: std.Set<WorkflowErrorType>` (`packages/sdk/workflow_replayer.blood:163`) + `workflow_types_to_failure_errors: std.Map<str, std.Set<WorkflowErrorType>>` (`:165`). **The bool `fail_workflow_on_nondeterminism` (`:161`) is a compatibility alias, not the whole surface** — corrected 2027-01-02 (the sets landed; see §"`workflow_failure_errors` — the set, not the bool") |
| `WorkflowReplayFailure` (Nondeterminism / WorkflowTaskFailure) | `WorkflowReplayFailure` (+ `InvalidHistory` / `Internal`) |
| `WorkflowReplayResult` / `ReplayHistory` | same names (`ReplayHistory.events` / `.workflow_id` accessors) |
| `ReplayOutcomeInterceptor::on_workflow_activation` | the observer inside `rd_drive_one_activation` (`rd_replay_failure`) — one outcome per `RemoveFromCache` job, in delivery order |
| `HistoryForReplay` + `init_replay_worker(ReplayWorkerInput)` | the L0-i core replay worker (`temporalio.core`) |
| the drive loop (`worker.run_inner`) | `rd_replay_drive` + `rd_drive_one_activation` — SEPARATE top-level `needs { temporalio.core.Workflows }` fns (the `lang_loop` shape); an inline-in-`provide` loop fails the ownership analysis |
| `WorkflowReplayer::replay_workflow` → single-result unwrap | same: `.pop()` → `.Err(.Worker(.Internal))` if empty, `.Err(.Replay(failure))` on a failure |

### Parity — the 8 ported legs (their name → ours; all by name, `replay_tests.blood`)

| # | their test (`workflow_replayer_tests.rs`) | ours | notes | status |
| --- | --- | --- | --- | --- |
| 1 | `workflow_replayer_replays_completed_workflow` | same name | `replay_workflow` + `replay_workflows([h, h])` (shared run id) | matched |
| 2 | `workflow_replayer_replays_incomplete_workflow` | same name | their `waiting` query → the history-polling sync stand-in (divergence) | different |
| 3 | `workflow_replayer_replays_failed_workflow` | same name | `should_error` → `.Err(.Failed)` | matched |
| 4 | `workflow_replayer_reports_nondeterminism` | same name | the `StartTimer`-push nondeterminism branch | matched |
| 5 | `workflow_replayer_replays_history_with_workflow_task_failure` | same name | `should_fail_task` → `.Err(.FailedTask)`; exercises the fail-leg hook fix | matched |
| 6 | `workflow_replayer_returns_ordered_results_for_multiple_histories` | same name | success + nondeterministic, DISTINCT run ids | matched |
| 7 | `workflow_replayer_returns_every_outcome_in_order` | same name | the 3 rstest cases folded into one test (`rd_every_outcome_case`): `histories_sharing_a_run_id`, `nondeterminism_failing_the_workflow`, `nondeterminism_failing_the_workflow_first` | matched |
| 8 | `workflow_replayer_applies_plugins` | same name | 2 legs: the worker plugin (`configure_calls`) + the lifecycle interceptor (`run_calls` 0 / `replay_calls` 1) | matched |

### Divergences

- 2027-01-01 — **the post-activate hook fires on the FAILED completion too** (the fail-leg
  hook fix). Their `finish_activation_completion` runs `get_post_activate_hook` for EVERY
  completion (their `replay/mod.rs:305-323`); the port's `wf_activation_completed` only fired it
  on the success leg. Core `workflows.blood` now captures `task.machines.replaying` + the task
  token before the failed task moves and fires `wf_replay_post_activate` after
  `complete_failed_activation`. `wf_request_eviction` keeps the MOST RECENT reason, so a replay
  worker's "Always evict workflows after replay" (LangRequested) overrides the LangFail — the
  replayer's fail-task leg observes LangRequested → `None` (their leg 5 expects `Ok`). Their
  capture point is `reply_to_complete`'s read of `wfm.machines.replaying` (managed_run.rs:1437).
- 2027-01-01 — **the eviction request must tolerate the hook's mid-completion tracking gap.**
  Their hook runs AFTER `handle_activation_completed_result` (the run is still cached); ours fires
  mid-`wf_activation_completed` — after the task left `outstanding` (the completion's first act)
  but before a finished run is re-cached. A replay worker's finished run would otherwise land in
  `retained` with no eviction request, filling the `max_cached_workflows = 1` slot and stalling
  the next history (their two live runs have distinct run ids; the port keys the engine run cache
  on the WES `original_execution_run_id`). `wf_request_eviction` now registers for a run the LRU
  still knows (`run_lru_contains`) instead of `NotFound`; the LRU scan ships it once the run is
  cached. Exposed by legs 6/7 (multi-history).
- 2027-01-01 — **(test) the histories' run ids are derived from the wf_id.** Their legs 6/7 build
  two SEPARATE live runs (`wf_id-success` / `wf_id-nondeterministic`) with distinct run ids, and a
  reset run keeps the original run id. The port's `say_hello_base` derives the WES
  `original_execution_run_id` from the wf_id, so two histories with different ids are separate
  runs to the engine; histories sharing a wf_id share the id (their reset runs).
- 2027-01-01 — **the chunking feature is pinned, not negotiated.** `WM_DISABLE_WORKFLOW_TASK_CHUNKING: bool = true`
  (a `temporalio.core` const) — the replay worker always disables Workflow Task chunking; the
  `wt_core_internal_flags` mirror-test now expects 5 flags.
- 2027-01-01 — **the plugin + interceptor are eager, not lazy.** `worker_plugin` bumps
  `configure_calls` + merges the plugin's workflows at BUILDER time; `worker_interceptor` bumps
  `replay_calls` at builder time. Divergence: their `replay_calls` bumps per replay RUN, ours at
  registration — equivalent for the oracle's single-replay `applies_plugins` leg (the interceptor
  asserts `run_calls` stays 0, which holds either way).
- 2027-01-01 — **leg 2's `waiting` query is a history-polling sync stand-in**, not their
  `handle.query(SayHelloWorkflow::waiting)`: the port's histories are offline
  (TestHistoryBuilder-constructed), so the "workflow is waiting" gate becomes a poll of the
  constructed history.
- 2027-01-01 — **`WorkflowReplayer::options` is not ported** (no accessor). Their `options()`
  exposes the built `WorkflowReplayerOptions`; the port's replayer consumes them at construction
  and no ported leg reads them back.
- 2027-01-01 — **the `WorkflowHistory` JSON round-trip is deferred.** Their legs serialize +
  re-parse the history (`to_json` / `from_json`); the port's `WorkflowHistory` carries no `Json`
  derive, so the legs feed the constructed history directly. **Closed 2027-01-01** — the
  "no `Json` derive" reason was stale (`@derive(std.Json)` exists); the generated history types
  still cannot take it. A hand-written prost-compatible codec landed for the event types those
  legs use. See "WorkflowHistory JSON round-trip".
- 2027-01-01 — **the 12 `integ_tests/workflow_tests/replay.rs` legs are deferred** — they need
  the fake-sdk harness + timer lang support the replay worker's `replay.rs` suite uses, which the
  lang slice does not have yet.

### The file-reading finding (the tree's first file-reading test)

Their gold fixtures ride `include_str!` / `include_bytes!` of
`tests/histories/la_replay_without_activation_index.{json,bin}`. Blood has no `include_str!`, so
the port's `rd_gold_histories` (`packages/core/replay_tests.blood`) reads them at RUNTIME through
`std.sys.Fs`: a CWD-relative walk-up (`rd_workspace_file` / `rd_workspace_bytes`, the
`crst_workspace_file` precedent — up to 6 `..` so the test works from the workspace root OR a
package directory), the JSON side `std.json.decode`d into `RdGoldJson` and zipped with the
length-delimited `History` buffer read via `read_regular_bounded`. This is the first test in the
tree that reads a fixture off disk; the pattern is reusable for any future file-backed leg.

### What the other lanes can now port

- **Lane 6 / Lane 8 (the worker-lane replay legs):** the lang `WorkflowReplayer` + the
  `HistoryFeeder` pair are in place, so a worker lane can drive a replay worker end to end (the
  `replay.rs`-style legs that only need a registered workflow + a history, not the fake-sdk
  harness).
- **The gold/fanout/chunking/history_info family** is DONE at the core level (`0167ed4`); a lane
  needing them reads the fixtures via the `rd_gold_histories` pattern above.
- **Still blocked:** the 12 `replay.rs` legs (fake-sdk harness + timer lang support), and the
  marker `activation_index` extension (the L0-i deferred rows that ride it). The
  `WorkflowHistory` JSON round-trip is no longer on this list — see "WorkflowHistory JSON
  round-trip".
## M6 Lane 3b — the update-protocol core_tests (2027-01-01, `packages/core`, branch `feat/m6-lane3b`)

Shipped: **17** worker-level legs of `crates/sdk-core/src/core_tests/updates.rs` (plus their
`managed_run.rs` sibling `rejected_update_with_deferred_la_result` and their
`core_tests/workflow_tasks.rs` sibling `lang_internal_flag_with_update`), by name, offline. The
M5b-2b ports of the same file drive the orchestrator's machines directly; these drive a `Worker`
through the mock poll harness, so they observe the **wire**: the `DoUpdate` job lang receives, the
`UpdateResponse` command lang sends back, and the protocol messages + `ProtocolMessage` commands
the completion carries. No production edits — `workflows.blood` / `workflow_machines.blood` /
`update_machine.blood` / `history_builder.blood` were not touched. `blood check` clean,
`blood lint` 130 (baseline, 0 new), **631 offline tests pass** (up from 614).

| file | their source |
|---|---|
| `packages/core/core_updates_tests.blood` (new, ~1750) | the 17 legs below, through the `MockPoll` harness (`ResponseType.Raw` carries the update-request message) + the `ReplayManager` / replay worker for the replay legs |

### Local helpers (the Lane-1 convention)

- `ux_add_update_request` / `ux_add_update_request_ctx` — their `PollWFTRespExt::add_update_request`
  (a trait method on the poll response). `test_help.blood` is not ours to edit, so the helper is
  local (<30 LOC): the update-request protocol message a poll response carries, packed by hand
  (the port has no prost registry — M5b-2b's `UPDATE_REQUEST_TYPE_URL`).
- `ux_add_update_admitted` — their `TestHistoryBuilder::add_update_admitted`. The port's
  `history_builder.blood` has no such fixture and is not ours to edit.
- `ux_update_request_message` — their `IncomingProtocolMessage::try_from(Message)`; the M5b-2b
  orchestrator-level helper is file-private.
- `ux_add_update_request_headers` — the same helper with the request's `input.header` set (the
  `UpdateRequest::headers` leg).

### Divergences

- 2027-01-01 — **the live activation's job order is `[DoUpdate, SignalWorkflow]`; the replay
  activation's is `[SignalWorkflow, DoUpdate]`.** Their `replay_with_signal_and_update_same_task`
  is a replay leg — the update message is made by the lookahead, after the signal event, so the
  signal comes first. The port's live leg (a protocol message on a poll response) handles the
  message when its sequencing event id is reached, which is before the signal's own event is
  processed. Both orders are pinned (the replay leg by `ux_replay_with_signal_and_update_same_task`,
  the live one by `ux_update_and_signal_in_one_activation`).
- 2027-01-01 — **the update machine's `ProtocolMessage` command is re-sent until the accepted event
  arrives.** Their `commands()` filter (`!machine.is_final_state()`) keeps the command while the
  machine waits in `AcceptCommandCreated`, so a later completion carries it again. The port matches
  (the `ux_update_accepted_in_one_task_rejected_in_another` leg's third completion carries two
  `ProtocolMessage` commands — the re-sent accept and the rejection's own task's command).
- 2027-01-01 — **an admitted event's message id is `{instance}/request`**, so its acceptance message
  is `{instance}/request/accept` (their `incoming_protocol_message_from_event`: the message id for
  an `UpdateAdmitted` event). The M5b-2b port already reads the same rule.
- 2027-01-01 — **a replayed update's job does not run the validator** (`run_validator: false`,
  their `update_machine_init`'s `!replaying`). The live legs pin `run_validator: true`; the
  replay legs pin the false half.

### Parity — the 17 ported legs (their name → ours; all by name)

| # | their test | ours (`core_updates_tests.blood`) | cases | status |
|---|---|---|---|---|
| 1 | `initial_request_sent_back` | `ux_initial_request_sent_back` | 2/2 | matched (the wire: the acceptance / rejection message + the `ProtocolMessage` command) |
| 2 | `update_activation_has_update_id` | `ux_update_activation_has_update_id` | — | matched |
| 3 | `update_activation_has_propagated_nexus_serialization_context` | `ux_update_activation_has_propagated_nexus_serialization_context` | — | matched |
| 4 | `replay_with_signal_and_update_same_task` | `ux_replay_with_signal_and_update_same_task` | — | matched |
| 5 | `replay_with_empty_first_task` | `ux_replay_with_empty_first_task` | — | matched |
| 6 | `speculative_wft_with_command_event` | `ux_speculative_wft_with_command_event` | — | matched (the reset rides the completion's response) |
| 7 | `rejected_update_with_deferred_la_result` (`managed_run.rs`) | `ux_rejected_update_with_deferred_la_result` | 2/2 | matched (the L0-i deferral this lane unblocks) |
| 8 | the update-only task gate (`workflow_machines.rs:721-731`) | `ux_update_only_task_accepts` | — | matched |
| 9 | the update-only task gate | `ux_update_only_task_rejects_a_non_update_command` | — | matched (the nondeterminism → the task fails with `NonDeterministicError`) |
| 10 | the durable-update path (live) | `ux_update_admitted_event_drives_a_do_update_job` | — | matched |
| 11 | the durable-update path (replay stash) | `ux_update_admitted_stashed_on_replay` | — | matched |
| 12 | the accept-in-one / reject-in-another shape | `ux_update_accepted_in_one_task_rejected_in_another` | — | matched |
| 13 | the update + timer interleave | `ux_update_and_timer_interleave` | — | matched |
| 14 | the update + signal interleave (live) | `ux_update_and_signal_in_one_activation` | — | matched (job order — see the divergence) |
| 15 | `patch_after_discarded_first_task_rejection_replays` (the replay half) | `ux_persisted_update_completion_replays_deterministically` | — | different (the update is delivered exactly once, while replaying; the eviction + the patch half are deferred — see the gaps) |
| 16 | `lang_internal_flag_with_update` (`core_tests/workflow_tasks.rs`) | `ux_lang_internal_flag_with_update` | — | matched |
| 17 | their `UpdateRequest::headers` (`protosext/protocol_messages.rs`) | `ux_update_activation_carries_the_request_headers` | — | matched |

### Production gaps (numbered; not fixed here)

1. **`evict_after_report` is not wired.** Their `prepare_complete_resp` (managed_run.rs:1298-1309)
   evicts a run whose FIRST task's completion only rejected updates — "The server may discard a
   completion that only rejects updates, without persisting it … On the first task, workflow
   initialization still ran, so the cached state can diverge from whatever history the server goes
   on to record." The port computes `wm_only_rejects_updates` (workflow_machines.blood) but the
   completion path never calls it, and the port has no `previous_started_event_id == 0` check at the
   completion point. This blocks the live half of `patch_after_discarded_first_task_rejection_replays`,
   `lang_flag_selection_after_discarded_first_task_rejection_matches_replay` and
   `cached_replay_of_other_workers_task_ignores_discarded_lang_flags`.
2. **The replay worker's `LangRequested` eviction is dropped.** `wf_replay_post_activate` requests
   the eviction from inside the completion path, which removes the run from the outstanding map
   before the retention insert — so `wf_request_eviction` finds no run ("eviction requested for
   unknown run") and the eviction never happens. Their `post_activate_hook` runs against the run
   cache, where the run is still present.
3. **A replayed update's patch marker finds no change command.** The persisted history's
   `WorkflowExecutionUpdateAccepted` / `WorkflowExecutionUpdateCompleted` events consume the update
   machine's two `ProtocolMessage` commands, and the patch machine's `RecordMarker` command goes
   with them; the `MarkerRecorded` event then finds no matching change command ("Non-deprecated
   patch marker encountered for change …, but there is no corresponding change command!"). The
   reference's `patch_after_discarded_first_task_rejection_replays` needs this shape to replay.

### Deferred (blocked)

| their leg | blocked on |
|---|---|
| `patch_after_discarded_first_task_rejection_replays` (the live half) | gap 1 (`evict_after_report`) + gap 3 (the patch marker) |
| `lang_flag_selection_after_discarded_first_task_rejection_matches_replay` | gap 1 (the discarded first task's rejection must evict the run) + the completion-metadata capture of the *dropped* completion |
| `cached_replay_of_other_workers_task_ignores_discarded_lang_flags` | gap 1 (same) + the lang-flag adoption path for a cached replay |

## M6 L0-j — event groups (2027-01-01, `packages/core`)

Shipped: the lang grouping state (`EventGroup` / `ActiveEventGroups` / `merge_event_group_markers`)
and the worker-driven `core_tests/event_groups.rs` legs the mock harness can reach. Command
attribution was already in `CommandAnnotations` (Lane 1 / M5b-1); this lane proves it on the
completion RPC and adds the marker-builder `activation_index` sink L0-i named. No edits to
`replay.blood`, `workflows.blood`, or `packages/sdk`. Branch: `feat/l0j-event-groups`.

| file | their source |
|---|---|
| `packages/core/event_groups.blood` (new) | `crates/workflow/src/event_groups.rs` — `EventGroup`, `ActiveEventGroups`, `merge_event_group_markers` |
| `packages/core/event_groups_tests.blood` (new) | their 5 unit tests + the reachable `core_tests/event_groups.rs` legs, through `test_help.blood` |
| `packages/core/history_builder.blood` | `add_local_activity_marker_at` — the detail-mutator fields `activation_index` / `activation_sub_index` (the existing `add_local_activity_marker` delegates with `.None`) |

### Substrate mapping

| theirs | ours |
|---|---|
| `EventGroup` / `with_label` / `inbound_event` / `inbound_update` / `to_marker` | same names |
| `ActiveEventGroups` (`implicit` replaces the explicit scope; explicit ids upsert) | same |
| `merge_event_group_markers` (direct markers win on a shared key) | same |
| `CommandAnnotations` + `override_with` on cancel | already in `machines.blood` (not re-ported) |
| command → server `event_group_markers` | `proto_command` / the machine cancel paths; asserted on `RespondWorkflowTaskCompleted` |

`activation_index` is **not** this machinery. It is a field of `LocalActivityMarkerData`. The
builder's mutator closure had been replaced by `complete_time`, so the index stayed `.None`.
`add_local_activity_marker_at` is that sink. It does not unblock the replay-driver legs.

### Parity

| their test | ours | status |
|---|---|---|
| `user_provided_id_is_used_verbatim` | same name | matched (label is `json/plain` `"ccc"`) |
| `omitted_label_emits_no_payload` | same name | matched |
| `merge_collapses_duplicate_ids_and_keeps_direct_label` | same name | matched |
| `empty_id_panics` / `empty_label_panics` | same names | different (fail `.EmptyId` / `.EmptyLabel`, not a trap) |
| `cancel_timer_command_is_annotated` | same name | matched (2/2) |
| `cancel_activity_command_is_annotated` | same name | matched (2/2) |
| `cancel_child_workflow_command_is_annotated` | same name (worker-driven) | matched (2/2). Machine-level `cw_cancel_child_workflow_command_is_annotated` not duplicated |
| `patch_search_attribute_upsert_is_annotated` | same name | matched (marker + `TemporalChangeVersion` upsert) |
| `cancel_nexus_operation_command_is_annotated` | — | deferred (no Nexus machine; Lane 6 / L0-f) |
| `local_activity_marker_records_activation_index` | new, pins the builder sink | different (not one of their names) — **CORRECTED 2027-01-01: the "not one of their names" was a FALSE absence**; the upstream leg EXISTS (`managed_run.rs::each_local_activity_marker_records_its_position` @3275). **CORRECTED AGAIN 2027-01-02 (audit #5 re-verified 2027-01-02 at `13aecb6`): the "tracked as deferred at CLONE-MAP:2622" pointer was stale twice over** — `:2622` no longer holds that row (it reads "*the LA-eviction leg's `drain_pollers_and_shutdown` is skipped*"), and the leg **LANDED** (`packages/core/gap_la_marker_tests.blood:145`, `feat/gap-fixes-9`). The upstream leg is ported **by name** and the parity row is `matched` (`:6887`) |

### Divergences

- 2027-01-01 (the counterpart-harvest lane) — **the row's "not one of their names" was a FALSE
  absence, and the deferred row's blocker is STALE.** The row said the port's
  `local_activity_marker_records_activation_index` matches no upstream leg. Searching upstream by
  the **scenario** — "a local activity marker records the position it was delivered in" — finds the
  leg:

  | | upstream | port |
  |---|---|---|
  | leg | `crates/sdk-core/src/worker/workflow/managed_run.rs::each_local_activity_marker_records_its_position` @3275 | `packages/core/event_groups_tests.blood:92` `test "local_activity_marker_records_activation_index"` |
  | the observable | each LA marker's `(seq, activation_index, activation_sub_index)` — the assert @3345-3353 pins `[(1, Some(2), Some(0)), (2, Some(1), Some(0)), (3, Some(1), Some(1)), (4, Some(2), Some(1))]` | the port's leg pins `seq == 2`, `activity_id == "la-2"`, `activation_index == Some(3)`, `activation_sub_index == Some(1)` — **on the BUILDER SINK**, not on a worker-driven marker |
  | the level | the machine's behaviour: core records the position at **each site that resolves one** (a result, the cancel of a running LA, the cancel of a queued one), then a replay reproduces the same activations | the history builder's ability to *carry* the index — the substrate the machine leg needs |

  So the upstream leg **exists**, it is already **tracked as deferred** at `CLONE-MAP.md:2622`
  (L0-i), and the port's leg is the **substrate** it needs, not a port-only test. **The verdict
  does not move** (`different`); what moves is the *label* — "not one of their names" implied
  "no upstream counterpart", and there is one.

  **The deferred row's stated blocker is stale.** `CLONE-MAP.md:2620-2622` says these three legs are
  blocked on *"the marker's `activation_index` (the builder's mutator closure was replaced by
  `complete_time`; `activation_index` is `.None`)"*. That is **no longer true** — this very lane
  (L0-j) shipped the sink:

  - `packages/core/history_builder.blood:682` `add_local_activity_marker_at(…, activation_index,
    activation_sub_index)` writes both fields into the marker details;
  - `packages/core/local_activity_machine.blood:756,812` the machine stamps
    `activation_index: .Some(slot.activation_index)` / `activation_sub_index: .Some(slot.sub_index)`
    onto the marker it emits — upstream's `local_activity_state_machine.rs:280-281,339-340`;
  - `packages/core/local_activity_data.blood:216` `lad_has_held_preresolution` is a faithful port
    of upstream's `has_held_preresolution` (`local_acts.rs:105-110`) — it **reads** the marker's
    `activation_index` and compares it to the activation.

  **What still blocks the three L0-i legs is the BRANCHING RESPONDER, not the index.** Upstream's
  leg drives a `respond` closure that matches on the activation's **job names** (`["init"]` →
  schedule three LAs; `["la-2","la-3"]` → cancel 1, schedule 4, cancel 4). The port's replay
  driver offers `RdReplayMode::Fanout` and `RdReplayMode::Respond { on_first: RdOnFirstResult }`
  (`packages/core/replay_tests.blood:472-475`), and `RdOnFirstResult` is a **three-variant enum**
  (`.Nothing` / `.CancelActivity` / `.CancelLaThenActivity`) — a fixed responder, not a
  job-name-matching closure. **The three L0-i legs therefore need a new responder mode**, and that
  is the real, named follow-up: `RdReplayMode` gains a job-name-branching variant, then
  `each_local_activity_marker_records_its_position`,
  `unchunked_held_la_resolutions_preserve_separate_activations` and
  `cancel_does_not_pull_resolution_from_later_activation` become writable. The searches that
  produced this are recorded in [docs/LEDGER-AUDIT.md](LEDGER-AUDIT.md) §"Absence claims must be
  searched by scenario, not by our strings" (2027-01-01).

- 2027-01-01 — **Empty id / label fails instead of panicking.** Their `EventGroup::new` /
  `with_label` assert. Blood has no panic-and-catch; the constructors fail `EventGroupError`.
- 2027-01-01 — **TryCancel's immediate resolve is its own activation.** Their third poll of
  `cancel_child_workflow_command_is_annotated` completes the workflow. Here the resolve ships
  before the cancel-external history (pending activation before the next poll). Completing the
  workflow on that activation drops a cache-0 run (L0-b: a finished run is not retained) and the
  next task replays from the start. The port completes the resolve with no commands, then
  completes the workflow after the cancel history applies. The server command is still
  `RequestCancelExternalWorkflowExecution` carrying the inherited or explicit group. Not a
  production gap — the substrate did not have to change.
- 2027-01-01 — **The three L0-i replay legs stay deferred.**
  `each_local_activity_marker_records_its_position`,
  `unchunked_held_la_resolutions_preserve_separate_activations`,
  `cancel_does_not_pull_resolution_from_later_activation` need the Fanout replay driver in
  `replay_tests.blood` (Qwen's file). The builder can now record the index; the drivers are not
  cheap and are not this lane's.
  > **2027-01-01 (the counterpart-harvest lane) — the Fanout half of this blocker is also GONE.**
  > The Fanout driver landed with Lane 7 (`RdFanoutWorkflow`, `replay_tests.blood:535`; the
  > L0-i deferred table's `local_activity_fanout_replay` row is marked `✓ LANDED (Lane 7)`). The
  > **remaining** blocker for the three legs is the **branching responder** — upstream's `respond`
  > closure matches on the activation's JOB NAMES, and the port's `RdReplayMode::Respond { on_first }`
  > is a fixed three-variant enum. See the 2027-01-01 entry at the top of this section's
  > Divergences for the full citation set, and the L0-i deferred table's three corrected rows.
- 2027-01-01 — **`stickyness.rs` is unrelated.** Those three integ legs still need a real server
  and the lang SDK sticky worker (L0-c). Event groups do not unblock them.

### Conflict shape

No shared-file edits. `replay.blood`, `workflows.blood`, and `packages/sdk` were not touched.
`history_builder.blood` gained `add_local_activity_marker_at`; the old signature delegates.

## M6 L0-d — worker tuner / slot suppliers (2027-01-01, `packages/core`)

Shipped: the fixed-size tuner surface and the eager-reservation slot provider, offline.
`blood check` clean, `blood lint` 130 (baseline, 0 new), **636** offline tests pass
(was 625; +11). Branch: `feat/l0d-tuner`.

| file | their source |
|---|---|
| `packages/core/tuner.blood` (new) | `worker/tuner.rs` + `tuner/fixed_size.rs` — `TunerHolder`, `TunerBuilder`, `TunerHolderOptions`, `FixedSizeSlotSupplier`, the `resource_based_config` validation, `Worker::new`'s dealer construction (`dealer_counters_for_config`) |
| `packages/core/tuner_tests.blood` (new) | the three fixed-size / validation legs of `tuner.rs`'s `mod tests`, plus pins of `from_config`, the conflict rule, and the cache cap |
| `packages/core/slot_provider.blood` (new) | `worker/slot_provider.rs` — `SlotProvider`, `try_reserve_wft_slot`, `schedule_wft` |
| `packages/core/slot_provider_tests.blood` (new) | the three `slot_provider.rs` unit tests, by name |
| `packages/core/worker.blood` | `WorkerConfig.tuner`, `max_outstanding_nexus_tasks`, the mutual-exclusion rule (worker/mod.rs:412), `unused_wft_permits` |
| `packages/core/workflows.blood` | additive `unused_wft_permits` (their test-only getter; `SlotDealer.unused`) |

### Surface mapping

| theirs | ours |
|---|---|
| `Arc<dyn SlotSupplier>` / `Arc<dyn WorkerTuner>` | `TunerHolder` of four `u64` sizes + `FixedSizeSlotSupplier { size }` (no trait objects) |
| `FixedSizeSlotSupplier`'s semaphore | `SlotDealer.Fixed` built from `dealer_counters_for_config` |
| `TunerBuilder::build` default 100 | `DEFAULT_FIXED_SIZE_SLOTS` |
| `MeteredPermitDealer::new(..., max(2, max_cached_workflows))` | `DealerCounters.wft.max_permits` |
| `Slot` / `SlotProvider` `Drop` | `WftSlot.release` / `SlotProvider.release` |
| `unused_wft_permits() -> Option<usize>` | `u64` (`SlotDealer.unused` = available + unused claimants). A fixed dealer always knows. |

### Parity — tuner.rs + slot_provider.rs unit tests

| their test | ours | status |
|---|---|---|
| `tuner_holder_options_nexus_fixed_size` | same name | matched (also asserts the 50 / 100 sizes) |
| `tuner_builder_with_nexus_slot_supplier` | same name | matched |
| `tuner_holder_options_builder_validates_resource_based_requirements` | same name | matched (message contains `resource_based_config`) |
| `tuner_holder_options_nexus_resource_based` | — | deferred (resource-based supplier) |
| `tuner_holder_options_nexus_custom` | — | deferred (no trait objects) |
| `tuner_holder_options_all_slot_types` | — | deferred (resource-based supplier) |
| `slot_propagates_through_channel` | same name | matched |
| `channel_closes_when_provider_drops` | same name | different (explicit `release`, not `Drop`; the last sender share closing the channel is the same) |
| `unused_slots_reclaimed` | same name | different (explicit `WftSlot.release`; available 2 → 1 → 2 is the same) |

### Resource-based verdict

**Deferred.** `blood pkg search sysinfo` finds no package. `std.sys` has cgroup *string* parsers (`parse_cgroup_cpu_max`, `parse_cgroup_cpu_stat`) and `std.rt.proc_cpu_ns` / `std.os.cpu_count`, but no process RSS and no global-CPU refresh. `RealSysInfo` reads those from the `sysinfo` crate plus a cgroup filesystem walker. Porting the PID half against a fake sampler would invent a supplier their `RealSysInfo` tests do not exercise and still could not run `realsysinfo_reports_sane_values` or the cgroup filesystem legs. Same deferral shape as Nexus: the option variant exists so the validation rule is real; `build_tuner_holder` fails `ResourceBasedNotImplemented` rather than substituting fixed slots.

Deferred by name (`tuner/resource_based.rs`): `refresh_interval_clamped`, `realsysinfo_reports_sane_values`, `mem_workflow_sync`, `mem_activity_sync`, `shared_controller_has_same_behavior_across_tuners`, `mem_workflow_async`, `mem_activity_async`, `minimum_respected`, `cgroup_cpu_files_support_v1_mounts_and_prefer_v2`, `cgroup_quota_respected`, `cgroup_unlimited_quota_is_ignored`, `cgroup_stat_file_temporarily_unavailable`, `cgroup_realsysinfo_uses_cgroup_limits_cpu`, `cgroup_realsysinfo_uses_cgroup_limits_mem`.

### What did not get un-deferred

- **`max_worker_acts_per_second_respected`.** `max_worker_activities_per_second` is `PollRateLimiter` in `pollers/poll_buffer.rs` (a pre-permit delay on the activity long-poll), not the tuner. The field stays off `WorkerConfig`. Not this lane.
- **`slot_provider_cant_hand_out_more_permits_than_cache_size`.** Their leg installs an `EndlessSupplier` (a custom `SlotSupplier` that never refuses) and asserts the cache cap still stops the 11th task. No trait object, so the supplier cannot be represented. The cap itself is wired (`max_permits = max(2, max_cached_workflows)`) and pinned by `dealer_counters_follow_the_tuner`.
- **`packages/sdk` worker start** still builds `SlotDealer.Fixed` from its own `DEFAULT_WORKFLOW_SLOTS` (2), not `dealer_counters_for_config`. Out of this lane's ownership.

### poller_wont_run_ahead_of_task_slots

Left as Lane 2's fork (their `join!(hung_poll, ender)`). The permits getters did fall out: `unused_wft_permits` is `SlotDealer.unused`, and the test now asserts it is 0 next to `available_wft_permits`, matching their two assertions. No further concurrency change — a Blood `race` still does not cancel an in-flight poll, which is why the hung poll is a forked task shutdown ends.

### Divergences

- 2027-01-01 — **The tuner is fixed sizes, not `dyn SlotSupplier`.** Blood has no trait objects. `TunerHolder` stores four capacities. Custom suppliers are not a variant.
- 2027-01-01 — **Resource-based slot suppliers are not implemented.** See the verdict above. `SlotSupplierOptions.ResourceBased` exists only so `validate_tuner_holder_options` can emit their exact message: `` `resource_based_config` must be set if any slot options are ResourceBased ``.
- 2027-01-01 — **Their conflict check omits `max_outstanding_nexus_tasks`.** worker/mod.rs:412 names workflow, activity, and local activity only. Matched, not widened. The `> 0` check for the nexus field is ported with the field.
- 2027-01-01 — **Nexus slots are recorded, not dealt.** `SlotKind` has no Nexus arm. `dealer_counters_for_config` feeds workflow / activity / local activity only.
- 2027-01-01 — **`SlotProvider` is not installed on the worker.** Eager workflow start is a separate path. The type and its three unit tests stand alone, the way their `mod tests` construct a provider without a worker.

## M6 Lane 5c — the client-side integ legs, live (2027-01-01, `packages/client`, branch `feat/m6-lane5c`)

The CLIENT-SIDE integration legs of temporalio/sdk-rust @ `5aee6c9`, ported by name into one new
file, `packages/client/live_integ_tests.blood` (TEMPORAL_LIVE-gated, like the established
`packages/client/live_tests.blood`). Oracle: `crates/sdk-core/tests/integ_tests/client_tests.rs`,
`crates/sdk-core/tests/integ_tests/workflow_client_tests.rs`,
`crates/sdk-core/tests/integ_tests/visibility_tests.rs` and
`crates/sdk-core/tests/shared_tests/mod.rs` (`grpc_compression`).

`blood check` clean, `blood lint` 130 (baseline, 0 new), **662 offline** workspace tests pass
(unchanged; the new legs self-skip without `TEMPORAL_LIVE=1`). **10 live** legs pass against the
running dev server (h2c `127.0.0.1:7233`, namespace `default`). No production file touched — the
lane adds one test file.

### Parity — the 10 ported legs (their name → ours)

| their leg | ours | status |
|---|---|---|
| `client_tests.rs::calls_get_system_info` | `live integ: calls_get_system_info — the connect reads the server's capabilities` | matched |
| `client_tests.rs::can_use_retry_client` | `live integ: can_use_retry_client — ten consecutive retried calls all succeed` | different |
| `shared_tests::grpc_compression` (Part 1) | `live integ: grpc_compression — the server compresses its response only when asked` | different |
| `workflow_client_tests.rs::list_workflows` | `live integ: list_workflows — the started executions are listed and counted` | matched |
| `workflow_client_tests.rs::already_started_error_contains_run_id` | `live integ: already_started_error_contains_run_id — a duplicate start is AlreadyStarted` | different |
| `workflow_client_tests.rs::start_workflow_with_memo` | `live integ: start_workflow_with_memo — the memo round-trips through describe` | matched |
| `client_tests.rs::per_call_timeout_respected_one_call` | `live integ: per_call_timeout_respected_one_call — a zero deadline fails the call` | matched |
| `client_tests.rs::per_call_timeout_respected_whole_client` | `live integ: per_call_timeout_respected_whole_client — a connection-wide zero deadline` | different |
| `client_tests.rs::non_retryable_errors` | `live integ: non_retryable_errors — a non-retryable code is surfaced without a retry` | different |
| `client_tests.rs::non_retryable_errors` (the control) | `live integ: non_retryable_errors — the control: a retryable code DOES back off` | different |

### Divergences

- 2027-01-01 — **the `grpc-encoding` RESPONSE header is not observable.** Upstream reads it off the
  tonic response metadata; this port's `grpc` package consumes `grpc-encoding` as a PROTOCOL
  header (`grpc.parse_response_headers` records it into `ResponseHead.encoding`), so it never
  reaches the application metadata `GrpcSuccessResponse.headers` carries. The `grpc_compression`
  leg therefore asserts the BEHAVIOUR the header stands for, which is a stronger claim: with
  `.Gzip` the client sends a gzip-compressed request and the `grpc-encoding: gzip` header, the
  dev server INFLATES the request (a raw body would have failed to inflate) and GZIPS its answer,
  and this client's deframer is built from the RESPONSE's encoding, so the answer is inflated only
  if the server really said gzip. A successful call proves every link. Measured against the dev
  server: a `ListWorkflowExecutions` answer is 555 bytes uncompressed and 378 bytes gzipped.
- 2027-01-01 — **`ListNamespaces` and `DescribeNamespace` are not ported** (14 of the 123
  `WorkflowService` RPCs are).
  **SUPERSEDED (the client RPC-surface lane, PR #110, 2027-01-02)** — `ListNamespaces`
  **is** ported (`packages/client/namespace_rpc.blood:32`, `rpc: "ListNamespaces"`).
  `DescribeNamespace` still has no public `Client.*` wrapper — it is used internally by the
  registry (`packages/client/worker_registry.blood`) — so it remains unported as a *public*
  surface. The port now names **37** of the 123 `WorkflowService` declarations.
  `can_use_retry_client` therefore runs the same
  ten-consecutive-retried-calls shape over `CountWorkflowExecutions`, and the two timeout legs run
  their zero-deadline shape over `ListWorkflowExecutions`. What each leg proves is the same either
  way — the retry machinery and the gRPC deadline, not the RPC that carries them.
- 2027-01-01 — **this dev server RESERVES `grpc-timeout`.** Upstream's whole-client timeout leg
  attaches the zero deadline as a `grpc-timeout: 0S` request header and the server honours it;
  grpc-go treats `grpc-timeout` as a reserved metadata key and this server answers
  `InvalidArgument: reserved metadata key` — the connection cannot even complete its connect. The
  leg asserts that observable and says why. (The port's own whole-client knob, the connection's
  default deadline, has no public zero setting.)
- 2027-01-01 — **the retry count is read off the test clock, not off a request counter.** Upstream
  counts the requests its fake server saw. Here the leg runs under `std.sys.Clock.Test`, whose
  `sleep` ADVANCES the clock reading by exactly the slept duration and returns at once: a retry
  costs a backoff sleep, so a retried call advances the clock and an un-retried call leaves it
  alone. The `non_retryable_errors` leg asserts the reading is UNCHANGED across the failing call
  (`NotFound`, `AlreadyExists` — one attempt, no retry), and its CONTROL leg asserts the opposite
  for a retryable code (`ResourceExhausted`, one of the seven the client retries) so the observable
  is shown to be live rather than vacuous.
- 2027-01-01 — **`AlreadyStarted.run_id` is always `.None`.** The run id lives in the gRPC status
  DETAILS (`google.rpc.Status` / `temporal.api.errordetails.v1`), which are not in the generated
  proto closure this port builds against. The leg asserts the error VARIANT and the run id the dev
  server names in the status MESSAGE.
  **Closed 2027-01-01** (`feat/proto-status-details`): the leg now asserts `run_id == Some(first_run_id)`,
  matching upstream. Offline proof is `update_with_start_error_attributes_start_already_started`.
- 2027-01-01 — **upstream's `eventually` becomes a tight retry loop.** The dev server's list index
  is EVENTUALLY CONSISTENT, so the `list_workflows` leg re-scans the page in a tight loop (never a
  sleep) until the five executions appear. Upstream's worker completes the five workflows; this
  leg leaves them open on a UUID-suffixed task queue (cleanup-tolerant, as the brief requires), and
  its count assertion holds because the task queue is unique per run.

### Deferred (blocked) — by name

`client_tests.rs::can_use_retry_raw_client` (`DescribeNamespace`),
`client_tests.rs::namespace_header_attached_to_relevant_calls` (needs a fake gRPC server to read
the request header; this dev server accepts a mismatched header and a missing one, so the header's
presence is not observable live — measured 2027-01-01),
`client_tests.rs::gzip_get_system_info_failure_reconnects_without_compression`,
`client_tests.rs::compression_none_does_not_retry_compression_fallback`,
`client_tests.rs::generic_gzip_unimplemented_does_not_reconnect_without_compression`,
`client_tests.rs::unknown_method_unimplemented_does_not_trigger_compression_reconnect` (all four
need a fake server that answers `GetSystemInfo` with `Unimplemented`; the real dev server ACCEPTS
gzip),
`client_tests.rs::timeouts_respected_one_call_fake_server` (fake server),
`client_tests.rs::update_get_result_retries_on_empty_outcome` (fake server; the behaviour is
covered offline by `update_handle_tests.blood::get_update_handle_polls_again_when_the_outcome_is_none`),
`client_tests.rs::cloud_ops_test` (cloud API key; `CloudService` not implemented),
`workflow_client_tests.rs::client_interceptor_start_workflow` (no trait objects, so no
`ClientInterceptor`),
`visibility_tests.rs::client_list_open_closed_workflow_executions`
(`ListOpenWorkflowExecutions` / `ListClosedWorkflowExecutions`),
`visibility_tests.rs::client_create_namespace` (`RegisterNamespace`),
`visibility_tests.rs::client_describe_namespace` (`DescribeNamespace`),
`standalone_activity_tests.rs::get_result` / `::describe` / `::cancel` / `::terminate`
(the RPCs are ported as of 2027-01-02; the blocker is `Worker.run_until_completions`
counting workflow completions only, plus `RegisteredActivity.run` not being Shareable,
and — for cancel/terminate — `ActivityContext.cancelled` / `record_heartbeat`).
`::list_and_count` landed the same day (client-only; the worker is not forked).

The full list, with the reason for each, is at the bottom of
`packages/client/live_integ_tests.blood`.
## Client RPC widening 2 (2027-01-01, `packages/client`, branch `feat/client-rpc-widening-2`)

The next proxier batch after the Phase-1 / list / heartbeat wrappers. Shipped: **13 typed
WorkflowService RPCs** plus the signal-with-start composer and the update-with-start request
the multi-operation RPC carries. `blood check` clean, `blood lint` 130 (baseline, 0 new),
**675 offline** (was 653 on `origin/main` @ `ab377ed`; +22 scripted tests). No proto codegen —
every request and response was already in `packages/protos/gen`.

| file | their source |
|---|---|
| `packages/client/schedule_rpc.blood` | `grpc.rs` `proxier!` — `create_schedule`, `describe_schedule`, `update_schedule`, `patch_schedule`, `delete_schedule`, `list_schedules`, `list_schedule_matching_times` |
| `packages/client/activity_rpc.blood` | `grpc.rs` — `respond_activity_task_{completed,failed,canceled}_by_id`, `poll_activity_task_queue`; `async_activity_handle.rs` `activity_resource_id` |
| `packages/client/signal_with_start.blood` | `grpc.rs` `signal_with_start_workflow_execution`; `lib.rs` `signal_with_start_workflow` field copy (`task_queue.kind = Normal`, signal payloads always `Some`) |
| `packages/client/multi_op_rpc.blood` | `grpc.rs` `execute_multi_operation` (always `IsUserLongPoll`); `lib.rs` update-with-start request (start, then `build_update_workflow_request` with an empty run id, `resource_id` = workflow id) |

### Per-RPC status

| RPC | status | proxier tag |
|---|---|---|
| `CreateSchedule` / `DescribeSchedule` / `UpdateSchedule` / `PatchSchedule` / `DeleteSchedule` / `ListSchedules` / `ListScheduleMatchingTimes` | ported | `namespaced_request!` only — 30s |
| `SignalWithStartWorkflowExecution` | ported (raw + `Client.signal_with_start_workflow`) | `namespaced_request!` + task-queue label — 30s, not a long poll, no eager slot |
| `RespondActivityTaskCompletedById` / `FailedById` / `CanceledById` | ported | `namespaced_request!` only — 30s. Spelling is `canceled` |
| `PollActivityTaskQueue` | ported | `namespaced_request!` + task-queue label — not `IsUserLongPoll`. A worker passes `CallControls.task_long_poll()` |
| `DescribeWorkflowExecution` | already ported — no addition | `namespaced_request!` only |
| `ExecuteMultiOperation` | ported | always `IsUserLongPoll` (70s). An explicit `RpcOptions.timeout` still wins |

Decode failure is `CallFailure.plain(grpc.Status.internal("invalid response message"))`, the same
convention as the earlier wrappers. A server status is forwarded unchanged.

### Unlock table

| deferred block | substrate now | still blocked |
|---|---|---|
| the ~43 `schedules.rs` tests | the seven schedule RPCs | `ScheduleHandle` / `ScheduleDescription` / `ScheduleSummary` (24 schedule types). Not this lane |
| signal-with-start (4): `signal_with_start_workflow_encodes_memo`, the four interceptor legs, the Nexus request-id claim | the RPC + the composer (memo reaches the request; a codec rejection does not send) | the `ClientInterceptor` chain; Nexus `__internal::scope_nexus_links` / `claim_nexus_request_id` |
| update-with-start (10) | `ExecuteMultiOperation` + acceptance loop + `WorkflowUpdateWithStartError` (2027-01-01) | versioning-override cases (3) and the interceptor leg — `VersioningOverride` / `ClientInterceptor` still absent |
| async-activity by-id (the rstest, 2 cases) | the three by-id respond RPCs + production `activity_resource_id` | `AsyncActivityHandle` itself (codec, external payloads, interceptors). The Lane 5b test now calls the production helper |
| eager-reservations worker legs | **not unlocked** | the slot reservation is the second closure on `start_workflow_execution`, not on signal-with-start. Still needs the client worker registry (`packages/core` owns the slot provider) |

The Lane 5b service-membership pin moved from 14 / 109 missing to **27 / 96 missing** of 123.
`DescribeWorkflowExecution` was already in the 14.

### Divergences

- 2027-01-01 — **`UpdateWithStartParts` groups the update half.** Their
  `start_update_with_start_workflow` inlines the arguments to `build_update_workflow_request`.
  A faithful 6-`str` signature would add a `swappable_str_params` advice on top of the 130
  baseline (the existing advice is the priv builder). The parts struct keeps the empty-run-id
  decision in one place without a new lint.
- 2027-01-01 — **Signal-with-start does not reserve an eager slot.** Their proxier closure for
  this RPC only attaches metric labels. Eager reservation stays on `StartWorkflowExecution` and
  is still deferred with the worker set.
- 2027-01-01 — **Interceptors and Nexus links are not wrapped around signal-with-start.** The
  standing interceptor divergence. The composer calls the RPC directly, the way `start_workflow`
  does.
- 2027-01-01 — **`activity_resource_id` is `pub`.** Theirs is a private helper of
  `async_activity_handle.rs`. Blood's package boundary is the crate boundary, and the Lane 5b
  test (and the next handle lane) call it by name. The derivation matches: `workflow:<id>`, else
  `activity:<id>`, else empty.

## Schedules client surface (2027-01-01, `packages/client`, branch `feat/schedules-surface`)

The user-facing layer on the seven schedule RPCs. There is no `ScheduleClient` and no
`ScheduleListHandle` in sdk-rust: create / get-handle / list are methods on `Client`, and
describe / update / pause / unpause / trigger / backfill / delete are methods on `ScheduleHandle`.
`ListScheduleMatchingTimes` stays an RPC wrapper — their `schedules.rs` has no method for it.
The proto `ScheduleAction` oneof, and their enum, have only `StartWorkflow`. Nexus action is not
a thing to port.

`blood check` clean. `blood lint` 130 (baseline, 0 new). Offline **726 passed / 24 skipped / 0
failed** (was 684 passed on `origin/main` @ `c236a17`; +42 scripted tests). Live leg green
against `127.0.0.1:7233`.

| file | their source |
|---|---|
| `packages/client/schedule.blood` | `schedules.rs` types: action, spec, calendar, interval, overlap, backfill, description, summary, update |
| `packages/client/schedule_handle.blood` | `ScheduleHandle` + `Client::create_schedule` / `get_schedule_handle` / `list_schedules` |
| `packages/client/schedule_tests.blood` | `schedules.rs` `mod tests`, client-side legs, by name |
| `packages/client/schedule_live_tests.blood` | one live create → describe → trigger → list → delete |
| `packages/client/errors.blood` | `ScheduleError` |

### Surface mapping

| theirs | ours |
|---|---|
| `Client::create_schedule` | `Client.create_schedule_handle` — the RPC already owns `Client.create_schedule` |
| `Client::get_schedule_handle` | `Client.get_schedule_handle` |
| `Client::list_schedules` → `ListSchedulesStream` | `Client.list_schedule_summaries` → `Vec<ScheduleSummary>` (pages until an empty token; the RPC owns `list_schedules`) |
| `ScheduleHandle::{describe, update, send_update, delete, pause, unpause, trigger, backfill}` | same names on `ScheduleHandle` |
| `ScheduleAction::start_workflow<W: HasWorkflowDefinition>` | `ScheduleAction.start_workflow(UntypedWorkflow, RawValue, ...)` |
| `ScheduleWorkflowInput` trait object | `RawValue`, encoded at create / replacement |
| `SearchAttributes` | `ScheduleSearchAttributes` emptiness view (typed search attributes still deferred) |
| `args<MultiArgs2>` | `args<T: std.Json>` — one JSON value |
| pause/unpause `.None` note | `"Paused via Rust SDK"` / `"Unpaused via Rust SDK"` |
| create `trigger_immediately` | initial patch overlap is `AllowAll`, not `opts.overlap_policy` (their code, not the comment) |
| `update` closure `&mut ScheduleUpdate` | closure returns `ScheduleUpdate`; argument order puts the closure last |

### Parity — `schedules.rs` `mod tests` (43)

| their test | ours | status |
|---|---|---|
| `schedule_handle_exposes_namespace_and_id` | same name | matched |
| `schedule_describe_returns_response_fields` | same name | matched (also pins namespace, id, 30s deadline) |
| `schedule_description_exposes_typed_memo` | same name | different (identity codec; no `XorCodec`) |
| `schedule_summary_exposes_typed_memo` | same name | matched |
| `list_schedules_continues_after_empty_page` | same name | matched (2 list RPCs, second-page id) |
| `list_schedules_yields_codec_error_then_ends` | same name | different (`PayloadCodec.fail_encode` stands in for `FailingCodec`; the call fails instead of yielding a stream item, and does not fetch the next page) |
| `schedule_update_preserves_encoded_action` | same name | different (distinctive payload metadata instead of XOR; action, header and memo are sent back untouched) |
| `schedule_update_describes_then_sends` | same name | matched |
| `schedule_update_does_not_nest_describe_or_send_update_hooks` | same name | different (one describe + one update; hook counts need the interceptor chain) |
| `schedule_multiple_updates_each_call_service` | same name | matched |
| `schedule_delete_calls_service` | same name | matched (also pins identity and schedule id) |
| `schedule_pause_calls_patch` | same name | matched (note `"taking a break"`) |
| `schedule_pause_with_none_uses_default` | same name | matched (`"Paused via Rust SDK"`) |
| `schedule_unpause_calls_patch` | same name | matched |
| `schedule_trigger_calls_patch` | same name | matched (`Unspecified`, no scheduled time) |
| `schedule_backfill_calls_patch` | same name | matched (Skip then BufferOne) |
| `schedule_describe_propagates_rpc_errors` | same name | matched |
| `schedule_update_propagates_rpc_errors` | same name | matched |
| `schedule_delete_propagates_rpc_errors` | same name | matched |
| `schedule_patch_operations_propagate_rpc_errors` | same name | matched |
| `schedule_all_patch_operations_call_service` | same name | matched |
| `schedule_describe_accessors_with_populated_fields` | same name | matched |
| `schedule_describe_defaults_when_nested_fields_are_none` | same name | matched |
| `schedule_note_returns_none_for_empty_string` | same name | matched |
| `schedule_summary_note_returns_none_for_empty_string` | same name | matched |
| `schedule_summary_accessors` | same name | matched |
| `schedule_summary_defaults_when_info_is_none` | same name | matched |
| `schedule_description_raw_round_trip` | same name | matched |
| `schedule_description_action_decodes_start_workflow_args` | same name | different (one JSON string, not `MultiArgs2`) |
| `schedule_description_start_workflow_args_returns_none_without_input` | same name | matched |
| `schedule_description_start_workflow_args_propagates_decode_errors` | same name | matched (`EncodingError`) |
| `schedule_describe_leaves_argument_references_to_args` | same name | different (raw args left untouched; decode fails as payload conversion, not `ExternalStorage(NotConfigured)`) |
| `schedule_updates_send_argument_references_back_untouched` | same name | matched |
| `schedule_updates_do_not_store_a_retained_action_again` | — | deferred (`experimental` external storage) |
| `schedule_update_stores_a_replacement_action` | — | deferred (`experimental` external storage) |
| `schedule_describe_errors_when_required_field_is_missing` | same name | matched (all three rstest reasons) |
| `schedule_summary_raw_round_trip` | same name | matched |
| `schedule_into_update_preserves_schedule` | same name | matched |
| `schedule_update_setters_are_chainable` | same name | matched |
| `schedule_recent_action_from_proto_with_timestamps` | same name | matched |
| `schedule_recent_action_panics_without_workflow_result` | same name | different (fails with their expect message; Blood does not panic) |
| `schedule_overlap_policy_default_is_unspecified` | same name | matched |
| `schedule_action_start_workflow_with_input_into_proto` | same name | matched |

**41 / 43 by name. 34 matched, 7 different, 2 deferred.** Extra pin, not in their `mod tests`:
`create_schedule_sends_the_definition_and_defaults` (paused, note, Skip policies, AllowAll initial
trigger, memo unset, rpc metadata and the 250ms deadline).

### Live

`TEMPORAL_LIVE=1`: created paused `blood-sched-38cc3cd8-23cc-4908-8d6c-8fa6f562c448`, described
(paused, note `blood-live-paused`, workflow type `ScheduleLiveWorkflow`), triggered `AllowAll`,
list contained the id, deleted. No sleep, no worker.

### What stays blocked

- **Worker execution of a fired schedule.** Closed 2027-01-01 — see "Schedule fired by a
  mini worker" below. The other `schedule_tests.rs` integ legs (`create_schedule_with_calendar_spec`,
  `get_schedule_handle_for_existing_schedule`, `list_schedules`, `create_schedule_with_workflow_input`)
  are still not ported; they do not need a worker.
- **External payload store / retrieve** (`store_external_payloads`, `retrieve_external_payloads`).
  The two `experimental` tests above, and the `ExternalStorage(NotConfigured)` arm of
  `schedule_describe_leaves_argument_references_to_args`.
- **Interceptor hook counts** on describe / update / send_update. Standing interceptor divergence.
- **`XorCodec` / a transforming `PayloadCodec`.** Identity and `fail_encode` are the value codec.
- **`MultiArgs2` schedule args.** Tuple decoding stays with the converter trait.
- **Typed `SearchAttributes`.** Emptiness only.
- **Conflict-token retry.** Their `update` has the same TODO; we do not add it. `UpdateSchedule`
  leaves `conflict_token` empty, matching their `send_update_raw`.
- **`ListScheduleMatchingTimes` as a handle method.** RPC only; they have no client method.

### Divergences

- 2027-01-01 — **No `ScheduleClient`.** Their surface is `Client` + `ScheduleHandle`. The two
  names that collide with the typed RPCs are `create_schedule_handle` and `list_schedule_summaries`.
- 2027-01-01 — **List is a collected `Vec`, not a stream.** Empty pages with a non-empty token are
  followed. A codec rejection fails the call and stops, which is their "yield the error, then end"
  when the error is the first item.
- 2027-01-01 — **Schedule input is a `RawValue`, not `Arc<dyn SerializableScheduleInput>`.** Same
  reduction as `Client.start_workflow`. Encoded through `DataConverter` at create and when a
  replacement action is sent. A retained action is not re-encoded.
- 2027-01-01 — **`fail_encode` stands in for a codec whose decode fails** on schedule memo decode
  and `args()`. `PayloadCodec.decode` cannot fail. Not a change to `packages/common`.
- 2027-01-01 — **A missing `start_workflow_result` fails instead of panicking.** The message is
  their `expect` text: `unsupported schedule action: start_workflow_result should be present`.
- 2027-01-01 — **Interceptors are not wrapped around schedule RPCs.** The handle calls the RPC
  directly, the way `start_workflow` does.
- 2027-01-01 — **`ScheduleUpdate` setters take and return the update.** Theirs return `&mut Self`.
  The `update` closure is last so it can be a trailing closure; theirs takes the closure first.

## M6 Lane 3 — the local-activity core_tests (2027-01-01, `packages/core`, branch `feat/m6-la`)

Shipped: **17** local-activity legs in the new `packages/core/core_tests_local_activity.blood` —
the LA *basic flows* at the worker level. `blood check` clean, `blood lint` 130 (baseline, 0 new),
**758 offline tests pass** (741 + 17).

The lane brief named `crates/sdk-core/src/core_tests/local_activity.rs` as the parity oracle.
**That file does not exist upstream.** The LA core_tests live in two files, and both are already
ported:

| their file | its legs | the port | where |
|---|---|---|---|
| `core_tests/local_activity_workflow_task.rs` | 3 (`a_local_activity_names_the_live_task_that_dispatched_it`, `a_retry_that_core_runs_keeps_the_dispatching_task`, `failed_tasks_from_every_history_page_are_named`) | all three, by name | `worker_tests.blood` (M5b-2a-2) |
| `core_tests/local_activity_eviction.rs` | 1 leg / 2 rstest cases (`local_activity_queued_before_eviction_runs_only_for_rebuilt_run`) | by name, both cases | `replay_tests.blood` (L0-i) |
| `core_tests/workflow_tasks.rs`'s LA family | 11 legs | by name | `run_cache_tests.blood` (L0-b) |

So this lane ports the **LA basic flows the brief enumerates** — schedule → dispatch → resolve,
the retry/backoff shapes, the close timeouts, the cancel paths that are *not* the eviction family,
the LA+query / LA+update interleaves, and the max-concurrent / activity-slot interactions — at the
worker level, with the assertions their manager and eviction legs make. The ported legs are the
worker-level analogues of the upstream legs named in each row below; the upstream leg they mirror
is named so the parity claim is traceable.

### The 14 legs

| # | leg | the upstream leg it mirrors | status |
|---|---|---|---|
| 1 | `la_schedule_dispatch_resolve_completes_the_workflow` | `local_activity_workflow_task.rs::a_local_activity_names_the_live_task_that_dispatched_it` (its `finish` shape) | matched |
| 2 | `la_failure_is_retried_locally_after_the_backoff` | `local_activity_workflow_task.rs::a_retry_that_core_runs_keeps_the_dispatching_task` | matched |
| 3 | `la_retry_beyond_the_maximum_attempts_reports_the_failure_to_lang` | `local_activities.rs::cancelled_attempt_is_not_retried_locally` (the exhausted-retry side) | matched |
| 4 | `la_start_to_close_timeout_reports_a_failure_resolution` | `local_activities.rs::local_x_to_close_timeout` (the `start` case) | matched |
| 5 | `la_schedule_to_start_timeout_reports_a_failure_resolution` | `local_activities.rs::sched_to_start_timeout` | matched |
| 6 | `la_cancel_from_lang_delivers_a_cancel_task_to_the_running_activity` | `local_activities.rs::can_cancel_in_flight` | matched |
| 7 | `la_cancel_from_lang_drops_an_activity_that_was_never_dispatched` | `local_activities.rs::cancel_all_in_run_drops_la_not_yet_dispatched` | matched |
| 8 | `la_slot_gate_holds_the_second_activity_until_the_first_completes` | `local_activities.rs::max_concurrent_respected` | matched |
| 9 | `la_query_reaches_lang_while_the_activity_is_outstanding` | `queries.rs::a_cached_run_takes_the_next_task_after_a_legacy_query_fails_to_catch_up` (the LA side) | matched — the DoNothing SUPERSEDE divergence pin: their `buffer_wft_if_outstanding_work` `wft.is_some()` term would buffer a task for a run held for its local activities (managed_run.rs:1000-1017); the port's busy predicate checks only `activation_outstanding` (workflows.blood:952-958), so the query is delivered at once. Dated 2027-01-02 in the EOF log |
| 10 | `la_backoff_above_the_local_retry_threshold_reports_a_backoff_to_lang` | `local_activities.rs::respects_timer_backoff_threshold` | matched |
| 11 | `la_non_retryable_failure_is_reported_to_lang_without_a_retry` | `local_activities.rs::respects_non_retryable_error_types` | matched |
| 12 | `la_resolution_records_a_local_activity_marker_command` | their `completion_mock_fn`'s deep `RecordMarker` assert | matched |
| 13 | `la_update_reaches_lang_while_the_activity_is_outstanding` | `rejected_update_with_deferred_la_result` (the LA side) | matched |
| 14 | `la_two_activities_in_one_task_are_both_dispatched` | `local_activities.rs::queued_activity_is_dispatched_after_workflows_shutdown` | matched |
| 15 | `la_result_payload_reaches_lang_unchanged` | `local_activity_workflow_task.rs`'s `finish` (their `ActivityExecutionResult::ok`) | matched |
| 16 | `la_abandon_cancel_resolves_the_activity_without_waiting_for_the_attempt` | the `Abandon` cancellation type (their `la_adapt_response`'s `AbandonLocalActivity`) | matched |
| 17 | `la_workflow_completion_is_held_while_the_activity_is_outstanding` | their `should_respond`'s LA gate + their `complete_wft`'s `saw_final` leg (`workflow_stream.rs:549`) | matched |

**17 / 17 matched.** No name collides with the existing `la_*` legs (`run_cache_tests.blood`'s
eviction family, `replay_tests.blood`'s replay family, `local_activities_tests.blood`'s manager
legs).

### Divergences

- 2027-01-01 — **The manager is pumped by the activity poll.** The LA manager's lazy deadlines are
  scanned by `la_next_pending`, which `Worker.poll_activity_task` calls; the workflow poll never
  scans them. The timeout legs therefore observe the timeout in the *activity* poll (which hands
  lang the timeout's cancel task) and then read the resolution from the workflow poll. Their
  tokio timers fire on their own; the port's deadlines fire on the next scan.
- 2027-01-01 — **Each LA resolution reaches lang in its own activation.** Their `update_to_acts`
  generates the activation the resolution's jobs produced, right there — one activation per
  resolution, not one activation per workflow task. The two-activity legs read two activations.
- 2027-01-01 — **The backoff-above-the-threshold leg pins `attempt: 5` on the
  `ScheduleLocalActivity`.** The computed backoff is `initial_interval × coefficient^(attempt-1)`,
  capped at the maximum interval; their `respects_timer_backoff_threshold` uses attempt 5 so the
  computed backoff exceeds the local retry threshold. With attempt 1 the backoff is *below* the
  threshold and the activity is retried locally instead.
- 2027-01-01 — **A start-to-close timeout is retried locally under the default (unlimited) retry
  policy**, so the timeout leg pins `maximum_attempts: 1` (their `local_x_to_close_timeout`
  shape) — otherwise the timeout never reaches lang.
- 2027-01-01 — **The schedule-to-start timeout is detected at dispatch time**, so the activity
  poll observes the timeout and then falls through to the (dead) remote activity poll. The leg
  asserts that `PollError.ShutDown` is what the poll reports — their `Ok(None)` round.
- 2027-01-01 — **The update request rides the first task's poll response** (their
  `PollWFTRespExt::add_update_request`), and the `DoUpdate` job shares the activation with the
  LA's schedule. The local `la_update_request_message` helper does not depend on the update
  lane's test file.
- 2027-01-01 — **The marker leg asserts the command *type* only** (`RecordMarker`), not the
  marker's details — the harness's completion sink has no deep marker assert (the same gap
  `run_cache_tests.blood` names).
- 2027-01-01 — **An abandon-cancel keeps the running attempt tracked.** The abandon drops the
  activity from the *run's* tracking (`AbandonLocalActivity` → `lad_done_executing`) but the
  manager's in-flight map still holds the attempt; lang may still report it, and the report is
  then untracked and silently dropped. The leg pins both halves.
- 2027-01-01 — **A workflow completion with an outstanding LA is not reported.** Their
  `should_respond` gate holds the response, and their `complete_wft`'s `saw_final` leg then
  releases the run (the completion carried a terminal command). The activity's late resolution
  therefore finds no run — it never reaches lang. The leg pins the held completion, the released
  run, and the unsurfaced resolution.

### Deferred (not this lane)

| their leg | blocked on |
|---|---|
| `core_tests/local_activity_workflow_task.rs::failed_tasks_from_every_history_page_are_named` | the paged mock client (the `Script` returns the *last* entry per RPC name, so a second + a last page cannot be scripted) — already deferred in M5b-2a-2 |
| `core_tests/workflow_tasks.rs::la_resolution_after_wft_not_found_during_eviction` | the failing-completion seam (`Status::not_found`) — already deferred in L0-b |
| the `StartHeartbeatTimeout` (LA heartbeat) leg | the WFT-timeout heartbeat — deferred since L0-b |

## M6 Lane 8 — the LIVE feature matrix (2027-01-01, `packages/core`, branch `feat/live-matrix`)

The live test matrix's missing legs — one real-server leg per landed feature, each driven by the
established mini-runner shape (`packages/core/hello_world_live_tests.blood`): the test plays
lang, the mini worker loop answers the server's workflow tasks, and every claim is asserted
through the recorded HISTORY (the repo convention — the dev server is eventually consistent, so
list / status enums are not evidence).

New file: `packages/core/live_feature_matrix_tests.blood` (5 legs, +1500 LOC). `blood check`
clean, `blood lint` 130 (baseline, 0 new), **758 workspace tests pass offline** (unchanged;
the 5 new legs self-skip without `TEMPORAL_LIVE`), **live acceptance GREEN** against
`temporal server start-dev` (h2c 127.0.0.1:7233, server 1.33.0).

| leg | their oracle | status |
|---|---|---|
| `live: child workflow — a parent starts a child, the child completes, the parent resolves` | `integ_tests/workflow_tests/child_workflows.rs` + `core_tests/child_workflows.rs` | matched |
| `live: external signal to a child — the parent signals its child, the child's history shows it` | `integ_tests/workflow_tests/signals.rs::sends_signal_to_other_wf` + `core_tests/child_workflows.rs` | matched |
| `live: external cancel of a child — the parent cancels its child, the child's history shows the cancellation` | `integ_tests/workflow_tests/cancel_external.rs::sends_cancel_to_other_wf` + `core_tests/cancel_external.rs` | matched |
| `live: timer chain — two timers across three workflow tasks, each fire advancing the history` | `integ_tests/workflow_tests/timers.rs` + `core_tests/workflow_tasks.rs` | matched |
| `live: upsert-search-attributes — the patch machinery's upsert lands in the history as an event` | `integ_tests/workflow_tests/upsert_search_attrs.rs` + `integ_tests/workflow_tests/patches.rs::writes_change_markers` | matched (with the finding below) |

What each leg proves, live:

1. **Child workflows** — the M5b-1 child machine (52 offline rows) had NEVER run against a
   server. The parent's WFT #1 issues `StartChildWorkflowExecution`; the child's own WFT
   completes it; the parent's machine resolves lang with `ResolveChildWorkflowExecutionStart`
   (the child's run id) and then `ResolveChildWorkflowExecution` (the child's result). The
   parent's history carries `StartChildWorkflowExecutionInitiated` +
   `ChildWorkflowExecutionStarted` + `ChildWorkflowExecutionCompleted`; the child's own history
   (fetched by the raw RPC — the parent's handle carries the PARENT's workflow id) carries
   `WorkflowExecutionStarted` + `WorkflowExecutionCompleted`.
2. **The external signal against a CHILD** — the M5b-1 leg proved
   `SignalExternalWorkflowExecution` between two INDEPENDENT workflows; this leg proves it
   against the child the parent itself started. The child's history carries
   `WorkflowExecutionSignaled`.
3. **The external cancel against a CHILD** — the same shape with
   `RequestCancelExternalWorkflowExecution`; the child's history carries
   `WorkflowExecutionCancelRequested`.
4. **A timer CHAIN** — the M5b-1 leg proved ONE timer; this leg proves two timers across three
   workflow tasks. The chain is what makes the history GROW between the workflow tasks (the
   incremental history application the run-cache / sticky path depends on): each activation's
   `history_length` is asserted strictly larger than the previous one's (3 → 8 → 13 measured
   live).
5. **The upsert-search-attributes shape** — the patch machinery's synthesized upsert lands as an
   `UpsertWorkflowSearchAttributes` event (the M5b-2a-2 patch leg did not assert it).

### FINDING 1 — the server's `UnhandledCommand` rejection is FATAL here, while sdk-rust evicts the run

**Gap (numbered):** `Worker.complete_workflow_activation` treats the server's
`InvalidArgument` + `"UnhandledCommand"` rejection as a fatal `CompleteWfError.MalformedWorkflowCompletion`.
sdk-rust does NOT: `crates/sdk-core/src/worker/workflow/mod.rs::handle_wft_reporting_errs` (line
~860) matches `tonic::Code::InvalidArgument if err.message() == "UnhandledCommand"` and
**evicts the run** (`EvictionReason::UnhandledCommand`) with the comment "Silence unhandled
command errors since the lang SDK cannot do anything about them besides poll again, which it
will do anyway." The `NotFound` case is handled the same way (`EvictionReason::TaskNotFound`).
The port's `packages/core/workflows.blood` (the `sent is .Err(e)` arm of `wf_activation_completed`)
fails hard on ANY rejection, so a server-side `UnhandledCommand` — which the server treats as a
ROUTINE, RETRYABLE outcome ("New Events … arrived while the Workflow Task was running, and the
Workflow tried to close without handling them … The Temporal Service fails the Workflow Task
and schedules a new one") — kills the run instead of evicting it and polling again.

**Status: different-with-finding.** The port is not WRONG (the server's retry keeps the run
correct), but a production worker must survive it: the upstream oracle's own comment says the
SDK "cannot do anything about them besides poll again". Fixing this means porting
`handle_wft_reporting_errs`'s three-arm match (UnhandledCommand / NotFound / fatal) and the
matching eviction reasons — a follow-up, not this lane.

**How the live legs work around it.** The `UnhandledCommand` rejection is REAL and reachable: the
server refuses a `CompleteWorkflowExecution` when the workflow still has a running child and the
child's completion added an event to the parent's history that the parent's workflow task has
not seen (temporalio/temporal's engineer: "Completing the child workflow will add an event to
the parent workflow history, the server will reject closing the parent while there are buffered
events"). The live legs therefore make the parent AWAIT the child's result — the parent's
closing workflow task is scheduled only after the child's terminal event is in the parent's
history — which is also the natural lang shape.

### FINDING 2 — a lang-issued `UpsertWorkflowSearchAttributes` cannot be proven live on a stock dev server

**Gap (numbered, faithful to sdk-rust):** the standalone upsert-search-attributes machine's
command is rejected by the server in both shapes a stock dev server allows:

* a CUSTOM key → `"BadSearchAttributes: Namespace default has no mapping defined for search
  attribute …"` — the registration needs the cluster's operator service, which this port does
  NOT implement (all 15 `OperatorService` RPCs are missing, pinned by
  `client_rpc_surface_tests.blood::verify_all_operator_service_methods_implemented`);
* `TemporalChangeVersion` → the machine's `warn!` path (their `upsert_search_attrs`: a direct
  version upsert "is not permitted and has no effect") creates the command with an EMPTY
  `indexed_fields` map → `"BadSearchAttributes: IndexedFields is not set on
  UpsertWorkflowSearchAttributesCommand"`. sdk-rust sends the SAME empty map (their
  `create_new(Default::default())` wraps it in `Some`), so the port is faithful — the upstream
  oracle avoids the case by upserting custom attributes on a provisioned cluster.

The patch machinery's OWN upsert carries a real `TemporalChangeVersion` value, so it IS
accepted — that is the shape leg 5 proves.

### The three dev-server orderings the legs pin down

Each is a REAL server behavior, not a port artifact; the legs encode them so they are
deterministic (each leg was run 5+ times live):

1. **A new workflow task is scheduled for the target when an external signal / cancellation
   lands**, and a completion for the target's still-pending workflow task is then stale
   (`"Workflow task not found"`). The target's first workflow task must therefore be COMPLETED
   before the parent issues the external command — the legs complete the target's first task
   first, and the parent's command rides a LATER parent workflow task (one the test triggers
   with a client signal).
2. **The parent's next workflow task can be scheduled by the CHILD's completion** instead of by
   the parent's own — and then its history lacks the external command's events, so the command
   is re-sent (the signal-external and cancel-external machines are never final, so
   `get_commands` keeps them — sdk-rust behaves the same). The legs send a SECOND client signal
   to the parent AFTER the first command's completion RPC returned (so the server has persisted
   the command's events) — the parent's next workflow task then carries them and the command is
   POPPED, not re-sent.
3. **The parent cannot close while the child is running** (finding 1 above) — the parent's
   closing workflow task is the one scheduled after the child's terminal event.

### Divergences

- 2027-01-01 — **The live legs use CLIENT signals to drive the parent's later workflow tasks.**
  The mini runner plays lang and the test drives the parent with `WorkflowHandle.signal` (the
  Phase-1 client) instead of relying on the server's natural event ordering. The reason is the
  three orderings above: a client signal's RPC returns only after the server persisted the
  preceding workflow task's completion, which is the ordering guarantee the legs need. Their
  live tests carry no such constraint (the Rust worker drives from separate tasks).
- 2027-01-01 — **The child's history is fetched by the raw `GetWorkflowExecutionHistory` RPC**,
  not by `WorkflowHandle.fetch_history_for_run` — the parent's handle carries the PARENT's
  workflow id, so the handle-level fetch would look up the wrong run.
### The live legs WAIT FOR THE OBSERVABLE (2027-01-01, `feat/m3-hard-harvest`)

The external-signal and external-cancel legs failed at the MERGE GATE three times since PR #57
(`a37658e`) — the `assert false` sites at `live_feature_matrix_tests.blood:524` (the signal leg)
and `:964` (the cancel leg): the leg asserted that a SPECIFIC poll carried a SPECIFIC job at
job index 0, and the dev server's task ordering does not promise that.

**The root cause** is ordering 2 above ("the parent's next workflow task can be scheduled by the
CHILD's completion instead of the parent's own"): the activation carrying the parent's
`SignalWorkflow("go")` job can arrive at ANY poll — after another activation that carries
something else — and the resolution job (`ResolveSignalExternalWorkflow` /
`ResolveRequestCancelExternalWorkflow`) can land in a DIFFERENT activation than the one that
carried the command.

**The fix** (the repo's "no sleeps" convention — `std.time.sleep` trips the `sleep_in_test`
lint, so the legs loop on the observable, never on a clock):

- New file `packages/core/live_job_helpers.blood`: the job-scanning helpers
  (`live_find_signal_job`, `live_find_cancel_job`, `live_find_initialize_job`,
  `live_find_child_start_job`, `live_find_child_resolve_job`,
  `live_find_signal_resolve_job`, `live_find_cancel_resolve_job`,
  `live_find_fire_timer_job`) + `live_job_summary` (the diagnostic a failed leg prints — the
  activation's job names) + `LIVE_JOB_POLL_BUDGET` (the poll budget that turns a hang into a
  legible assertion failure; each poll is already paced by the server's long poll).
- Every live leg now SCANS the activation's jobs for the one it is waiting for. An activation
  that carries neither is completed with ZERO commands (the parent awaits its child anyway) and
  the loop continues.
- The resolution jobs are recorded WHEREVER they appear — including in the SAME activation that
  carries the child's result (the closing one) — so the leg does not depend on which task
  carried them. (Before the fix, the `signal_resolved` / `cancel_resolved` flags were set only
  in the "intermediate task" branch, so a resolution that landed in the closing activation was
  lost — a latent bug the scan exposed.)
- The timer-chain leg got the same treatment (`FireTimer` for a SPECIFIC timer sequence).

**Proof:** six CONSECUTIVE full `TEMPORAL_LIVE=1 blood test packages/core` runs, 487 passed /
0 failed each (against `temporal server start-dev` 1.33.0 on 127.0.0.1:7233). Offline stays at
858 green; `blood lint` stays at the 3-finding baseline (0 new).

## Poll rate limiter — `PollRateLimiter` (2027-01-01, `packages/core`, branch `feat/rate-limiter`)

Un-deferred from L0-d / Lane 4 / L0-g. Their `PollRateLimiter` in `pollers/poll_buffer.rs` is the
local activity-poll pace, not the tuner. The L0-d note that left
`max_worker_acts_per_second_respected` off `WorkerConfig` is superseded here.

| their surface | ours |
|---|---|
| `PollRateLimiter { interval, next_allowed_at }` | `PollRateLimiter { interval_ns, next_allowed_at_ns }` |
| `new(1/rate)` | `PollRateLimiter.new` / `poll_rate_interval_ns` (`1e9/rate`, truncating; exact for 1.0 and 2.0) |
| `wait` lock section, then `sleep_until`, before the permit | `take_rate_limit_delay_ns` + `poll_rate_sleep` in `act_poll_step`, before `SlotDealer.acquire` |
| `max_worker_acts_per_second` | `WorkerConfig.max_worker_activities_per_second` → `activity_poll_config` → `PollSourceConfig.rate_interval_ns` |
| `max_tps` (server rate) | already `max_task_queue_activities_per_second` → `max_tasks_per_sec` on the poll |
| shared across SimpleMaximum / autoscaling pollers | one poller loop; `next_allowed_at` is on the activity buffer's started-cell mutex (not the channel mutex — `poll()` holds that across `recv`). The scaler target is not touched |

### Parity

| their test | ours | status |
|---|---|---|
| `max_worker_acts_per_second_respected` | same name | matched (2 polls while the test clock is `< 900ms` at 1/s; measured `>= 1s` and `< 2s`) |
| `per_worker_ratelimit` | same name | matched (`>= 0.5s` and `< 1s` at 2/s with `SimpleMaximum(5)`; their `>` includes scheduler overhead, `Clock.Test` sleep is exact) |
| schedule gate (unnamed in their suite) | `poll_rate_limiter_gate_opens_only_after_the_interval` | matched via `Clock.Test.advance` + `PollRateLimiter.pump` (900ms shut, 1000ms open) |
| both rates on `new_activity_task` | `both_activity_rates_reach_the_poller` | matched (interval 0.5s at 2/s; `max_tasks_per_second` 9.28 on the poll) |
| autoscaling still paced | `autoscaling_poller_is_still_paced_by_the_rate_limiter` | matched (target stays 3, second poll waits 0.5s) |
| shutdown during the pre-permit wait | `shutdown_during_the_rate_wait_does_not_take_a_slot` | matched (no slot, no poll) |

### Divergences

- 2027-01-01 — **the wait is `std.sys.Clock.sleep`, raced with shutdown.** Their `tokio::time::sleep_until` is cancelled by `select!`. `std.tasks.sleep` does not move `Clock.Test`, so a test loop would spin the window with the clock stuck at 0 (measured). `Clock.sleep` advances `Clock.Test` by the delay at once and blocks on `Clock.Live`.
- 2027-01-01 — **one poller loop, so the shared cell is the buffer started-cell rate mutex, not an `Arc` cloned into N spawned pollers.** `SimpleMaximum(n)` and autoscaling still pass through the same pre-permit delay. A layer method cannot mutate `PollSourceConfig`, and the channel mutex is held across `recv`, so `next_allowed_at` cannot live in either.
- 2027-01-01 — **`from_secs_f64` truncates via `f64.to_u64`.** Exact for the rates their tests use. `worker_acts_rate_ok` is their `is_normal && !is_sign_negative`.
- 2027-01-01 — **SDK `WorkerOptions` does not yet copy `max_worker_activities_per_second`.** Core `activity_poll_config` does, and `packages/sdk` already calls it. The lang option is another lane's file. A core `WorkerConfig` that sets the field is paced.

## Gap fixes 3 — dropped-completion metadata (2027-01-01, `packages/core`, branch `feat/gap-fixes-3`)

The three full legs gap-sprint-2 left on "dropped-completion metadata capture". No new production
edit: gap-sprint-2's `evict_after_report` plus the already-ported flag rules are the machinery.
Flags count as recorded only once `add_from_complete` sees them in history (`gather_for_wft_complete`
keeps re-sending anything still in `*_since_last_complete`). A replay activation offers
`all_lang()` only, so a flag sent with a discarded rejection does not leak into a cached replay.
A first-task rejection-only completion still writes the legacy core flags (`wm_get_commands` →
`write_legacy_flags`) before the metadata is gathered, so the dropped completion carries
`UpsertSearchAttributeOnPatch`. The legs capture that metadata off the scripted completion RPC
(their `completion_mock_fn`) and rebuild the persisted history from it.

| their test | ours | status |
|---|---|---|
| `patch_after_discarded_first_task_rejection_replays` | same name | matched |
| `lang_flag_selection_after_discarded_first_task_rejection_matches_replay` | same name | matched |
| `cached_replay_of_other_workers_task_ignores_discarded_lang_flags` | same name | matched |

- 2027-01-01 — **No `workflows.blood` / `workflow_machines.blood` / `run_cache.blood` edit.** Lane 7's
  fail-path hook and `wm_metadata_for_wft_complete` chunking `try_use` are untouched. The proof is
  the three legs, in `core_updates_tests.blood`.

## Gap fixes 3 — failing-completion seam (2027-01-01, `packages/core`, branch `feat/gap-fixes-3`)

L0-b deferred `la_resolution_after_wft_not_found_during_eviction` on the failing-completion seam.
Two additive pieces:

1. **`CompletionFail` on `MockPollCfg`** (`test_help.blood`). A row `{ nth, status }` makes that
   completion return the status; a trailing success is appended so the script's last-step repeat
   does not keep failing. Flagged for the harness owner — expectations-as-data, same precedent as
   `CompletionExpect`. Empty list keeps the open-ended success.
2. **The WFT-timeout heartbeat reports a held completion.** Their first `complete` with an
   outstanding LA is `DoNothing`; the completion RPC is the heartbeat at 80% of the WFT timeout
   (`due_to_heartbeat_timeout`), which is what returns NotFound. The port arms
   `la_heartbeat_deadline_ns` on that hold and `wf_fire_due_la_heartbeats` reports it on the next
   poll once `Clock` has passed the deadline. `force_create_new_workflow_task` is set, matching
   their heartbeat report. Eviction stays withheld until the LA cancel is delivered.

| their test | ours | status |
|---|---|---|
| `la_resolution_after_wft_not_found_during_eviction` | same name | matched (pull: `Clock.Test` advance stands in for their spawned sleep + `Notify`; a withheld poll is `ShutDown`) |

- 2027-01-01 — **`workflows.blood` hunks, disjoint from lane 7's fail-path hook.** (1) two defaulted
  fields on `OutstandingWft` (`la_heartbeat_deadline_ns`, `heartbeat_autocomplete`); (2) the
  DoNothing tail arms the deadline; (3) `should_respond`'s gate gains `&& !heartbeat_autocomplete`
  and `force_new_wft` ors the heartbeat; (4) `next_workflow_activation` calls
  `wf_fire_due_la_heartbeats` before eviction issuance; (5) the two new `priv` helpers. Lane 7's
  edit is the lang-Failed exit around `complete_failed_activation` — not these lines.
## M6 Lane 8 stage 1 — the lang SDK: the workflow executor core + TIMER lang support (2027-01-01, branch `feat/m6-lane8-lang-sdk`)

Lane 8 is the plan's declared critical path (M6-PLAN §Lane 8 — "not a parity sweep, a separate
milestone"). **Stage 1** lands the lang WORKFLOW EXECUTOR core — the dispatch that turns the
replayer's "registered workflow" into a REAL user function — and TIMER lang support, the named
blocker for the 12 `workflow_tests/replay.rs` integ legs. Stages 2+ are the split plan at the end
of this entry (the gatekeeper fans it out; this lane is stage 1 only).

### What landed where

| file | surface |
|---|---|
| `packages/sdk/workflows.blood` | the executor core: the `apply_jobs` dispatch (InitializeWorkflow / ResolveActivity / **FireTimer** / **UpdateRandomSeed**), `WorkflowContext.timer` + `TimerResult`, `workflow_time`, `random`, the split seq counters, the deterministic-context fields (`next_timer_seq` / `randomness_seed` / `timestamp` / `random` / `fired_timers`) |
| `packages/sdk/replay_tests.blood` | the `say_hello` nondeterminism leg rides the real `timer()` API — the hand-pushed `StartTimer` command is gone (proof a: the upgraded replayer leg) |
| `packages/sdk/timer_tests.blood` (new) | the proofs: the executor legs (init → `StartTimer` → `FireTimer` → complete through the REAL fn), `replay_using_wf_function` (the replayer × `canned_long_sequential_timers(10)`), the workflow-time + random-stream legs, and the LIVE timer leg (proof b) |

### Executor mapping (their dispatch → ours)

| their surface | ours |
|---|---|
| `WorkflowExecutionFactory` (`workflow_registry.rs`) — `Arc<dyn Fn(WorkflowExecutionInput) -> Box<dyn WorkflowInstance>>` | `RegisteredWorkflow.run` — the erased `fn(move WorkflowContext, move Vec<Payload>) -> WorkflowFinish` (no proc macros: the registration data IS the factory) |
| `WorkflowDefinitionDescriptor` (`runtime/types.rs`) — workflow_type + has_init + signals/queries/updates lists | `RegisteredWorkflow.workflow_type` only — the descriptor's handler lists land with their handlers (stage 2+) |
| `WorkflowInstance::activate(activation, waker) -> ActivationResult` (`runtime/guest.rs`) | `drive_activation_for` — apply-then-drive: every job is applied to `WorkflowRunState` FIRST (`apply_jobs`), then the function re-executes from the top. The proto's job-ordering guarantee is core's to make; the lang side is the "apply all jobs to state FIRST" shape the `workflow_activation.proto` comment describes |
| `translate_activation`'s job classification (`workflow_future.rs:244`) | `apply_jobs`' arms: InitializeWorkflow / ResolveActivity / FireTimer / UpdateRandomSeed APPLIED; SignalWorkflow / QueryWorkflow / DoUpdate / CancelWorkflow / NotifyHasPatch / the child + external + nexus resolves SKIPPED (no lang handler yet — stage 2+) |
| `TimerOptions::into_command` → `StartTimer { seq, start_to_fire_timeout }` | `WorkflowContext.timer` — the same command; the seq comes from the independent `next_timer_seq` counter |
| `UnblockEvent::Timer(seq, TimerResult::Fired)` | the `FireTimer` job → `WorkflowRunState.fired_timers` → the re-executed function's `timer()` returns `.Ok(.Fired)` |
| `workflow_time()` = `activation.timestamp` (`try_into_or_none`) | `WorkflowContext.workflow_time` — the activation timestamp (cloned into the ctx BEFORE `apply_jobs` consumes it) via `temporalio.common.proto_ts_to_system_time`. The clock's SOURCE is the history: core's `wm_task_started` sets it from the WFT started events |
| `WorkflowRandomState::new(randomness_seed)` / `reseed` | `WorkflowRunState.randomness_seed` (from `InitializeWorkflow.randomness_seed`, updated by `UpdateRandomSeed`) + `WorkflowContext.random` (`std.rand.seeded`) |
| `WfCtxProtectedDat { next_timer_sequence_number, next_activity_sequence_number }` | `WorkflowContext.next_timer_seq` / `next_activity_seq` — TWO counters, both starting at 1 (the old shared `next_seq` is renamed to the activity counter; their two `RefCell` counters are independent) |
| the completion → commands path | UNCHANGED (Lane 7's `WorkflowFinish` → `DriveOutcome` → `successful_activation`); the timer commands ride the same `ctx.commands` log |

### Parity — legs touched (their name → ours; `timer_tests.blood` unless noted)

| # | their test | ours | notes | status |
| --- | --- | --- | --- | --- |
| 1 | `workflow_tests/replay.rs::replay_using_wf_function` | same name | matched shape: the replayer × `TimersWf` × `canned_long_sequential_timers(10)` — ten sequential timers, each firing in its own workflow task, replayed through the REAL user fn. Their leg runs a full SDK worker over the core replay worker; ours the lang `WorkflowReplayer` (the same drive loop) | matched |
| 2 | `core_tests/workflow_tasks.rs::single_timer` (the `wt_single_timer` shape) | `timers_wf schedules a timer, FireTimer unblocks it, the loop schedules the next` | their core leg HAND-PLAYS the commands; ours drives the real fn through `drive_activation_for` (init → `StartTimer(seq=1)` → `FireTimer(1)` → `StartTimer(seq=2)` → `FireTimer(2)` → complete with `"2 timers fired"`) | different |
| 3 | `workflow_context.rs`'s `workflow_time()` API — **CORRECTED 2027-01-01: the "(no dedicated test)" annotation was a FALSE absence** (see the dated note below) | `workflow_time is the activation's workflow-time clock` | the clock is the activation timestamp (proto round-trip asserted: `1767225600`), `.None` before the first WFT start | matched |
| 4 | `workflow_context.rs`'s `random()` / `WorkflowRandomState` | `the random stream is deterministic from the randomness seed` | same seed → same draws; a different seed → different draws; `UpdateRandomSeed` overrides the init seed | different |
| 5 | the live oracle (their `timer_workflow_history.bin`'s source workflow) | `live: a timer workflow runs end-to-end and the result proves the timers fired` | 2 sequential timers on the dev server (3 WFTs, `NewWFT` ×3 in the transcript); `get_result` = `"2 timers fired"` — the workflow completes only after BOTH `FireTimer` jobs | matched |
| 6 | `workflow_replayer_tests.rs::workflow_replayer_reports_nondeterminism` (UPGRADED) | same name (`replay_tests.blood`) | the nondeterminism branch now calls the real `timer()` API instead of pushing `StartTimer` by hand — the NDE still lands (the recorded history has no timer), and the timer seq is now their timer counter's 1, not the activity counter's 2 | matched |

### Divergences

- 2027-01-01 (the counterpart-harvest lane) — **row 3's "(no dedicated test)" was a FALSE absence.**
  The row claimed no upstream leg exercises `workflow_time()`. Searching upstream for the
  **scenario** (the *observable* — "the activation's timestamp IS the workflow clock") rather than
  for the *API name* finds **three** upstream legs that assert exactly that observable, and the
  port already has the strongest of them:

  | upstream leg (cited) | what it asserts about the activation's timestamp | the port's counterpart |
  |---|---|---|
  | `crates/sdk-core/src/core_tests/workers.rs::unchunked_history_skips_jobless_tasks` @74 (the assert @117-123) | `activation.timestamp == Some(Timestamp { seconds: 100 + final_started_id, nanos: 0 })` — the activation's timestamp IS the WFT-started event's time | `packages/core/core_tests_workers.blood:954` `test "unchunked_history_skips_jobless_tasks"` — asserts the same (the port's timestamp base is `1_700_000_000 + event_id`); **this is the CLONE-MAP's row 13 of the 16-leg worker-lifecycle table (`matched`)** |
  | `crates/sdk-core/src/core_tests/workers.rs::signals_in_separate_heartbeat_tasks_preserve_live_clocks` @139 (the observed tuple @188-192) | each activation's `timestamp` is the WFT-started event's time | `packages/core/core_tests_workers.blood` (the same file; the leg is `matched` as row 14) |
  | `crates/sdk-core/tests/integ_tests/workflow_tests/local_activities.rs::legacy_query_must_not_execute_local_activity` @3026 (the asserts @3106, @3132, @3160) | `activation.timestamp == history.last_event().event_time` — the clock is the **history's** time, not the wall clock — and it **persists unchanged** across the query activation | **LANDED** — `packages/core/legacy_query_la_tests.blood:189` `test "legacy_query_must_not_execute_local_activity"` (the leg by name; the parity row is `matched` at §"The integ-sweep tail" below) |

  The searches that produced the null (and the ones that did not) are recorded in
  [docs/LEDGER-AUDIT.md](LEDGER-AUDIT.md) §"Absence claims must be searched by scenario, not by
  our strings" (2027-01-01). **The verdict does not move** — the row was already `matched`, and the
  port's test asserts the *source* of the clock, which is a **stronger** claim than upstream's
  (upstream's legs assert the clock's *value*; only the `workers.rs` pair asserts its *source*).
  What moves is the **annotation**: the row is no longer "no dedicated test", it names the three
  upstream legs it is matched against.

  **The two `workflow_time()`-CALLER legs** (already in [docs/COUNTS.md](COUNTS.md)'s table of
  live integ legs — `local_activities.rs:101,108` (`OneLocalActivityWf::run`), `chunking.rs:72,75`,
  `rejected_update_persistence.rs:57,61,70`, `sdk/src/workflow_future.rs:775`) assert the clock
  **advances** and **gates a wait**. The port's leg asserts the clock's **source**. Both are the
  same API; the port's leg is the one that pins the semantics upstream's `workflow_context.rs:551-558`
  actually implements.

  **Follow-up (named, not hidden) — RESOLVED 2027-01-02:** upstream's
  `local_activities.rs::legacy_query_must_not_execute_local_activity` (4 rstest cases:
  `task_started` × `cached` × `unchunked`) is **LANDED** —
  `packages/core/legacy_query_la_tests.blood:189` `test "legacy_query_must_not_execute_local_activity"`
  (the leg by name). It asserts the activation's timestamp equals the history's last event
  time and that it survives a legacy-query activation. The port's `wm_set_current_time`
  (`packages/core/workflow_machines.blood:367-374`) is a faithful port of their `set_current_time`
  (`workflow_machines.rs:1291-1294`), and the clock's *value* is already asserted by the two
  `workers.rs` legs, so the leg is **small** — and it is now written. The parity row is
  `matched` (§"The integ-sweep tail" below).

- 2027-01-01 — **`TimerResult.Cancelled` is unreachable in this slice.** Their timer future resolves
  `Fired` or `Cancelled`; cancellation (`TimerOptions.cancellation_token`, the `CancelTimer`
  command, the `TimerCanceled` history event) is deferred with the cancellation slice (stage 2+).
  The variant exists because their enum has it; `timer()` only ever returns `.Fired` here.
- 2027-01-01 — **the random stream is `std.rand`, not their PCG.** Their `Pcg64Mcg` draws and our
  SplitMix-family `std.rand` draws differ in VALUES; the determinism property holds because the
  seed is the run's `randomness_seed` (from the WES run id — `str_to_randomness_seed`), so every
  replay of a run draws the same sequence. Their `random<T>` is generic over the sealed
  `WorkflowRandomValue` trait (u8..u128, f32, f64); this slice reduces it to `u64` draws.
- 2027-01-01 — **a reseed RESTARTS the stream, it does not splice it.** Their
  `WorkflowRandomState::reseed` resets the stream of a CACHED future mid-execution; ours is a
  replay-from-the-start function, so the new seed applies at the next execution's first draw and
  the pre-reseed draws replay from the new seed. Determinism holds either way; only a workflow
  that draws randomness both BEFORE and AFTER a reseed observes a difference.
- 2027-01-01 — **the `TimersWf` wire type is `DEFAULT_WORKFLOW_TYPE`.** Their
  `#[run(name = DEFAULT_WORKFLOW_TYPE)]` macro attribute makes the wire name `"default_wf_type"`;
  the port's registration data carries the same wire name, and `default_wes_attribs()` already
  defaults the history's `WorkflowExecutionStarted` to it — no `set_wf_type` needed.
- 2027-01-01 — **`TimersWf`'s result is a `str`, not `()`.** Their `WorkflowResult<()>`; JSON has
  no unit in this slice's one-JSON-payload convention, and the live leg's `get_result` proof needs
  a value (`"2 timers fired"`).
- 2027-01-01 — **the 12 `replay.rs` legs stay deferred, but their named blocker is GONE.** What
  remains for them: the fake-sdk harness (their `build_fake_sdk_intercepted_with_options` — a lang
  `Worker` over a MockPoll core worker, i.e. a `Worker::new_from_core_options`-shaped entry) and
  the `WorkerInterceptor` surface (ActivationAssertionsInterceptor / UniqueRunsCounter /
  UniqueShutdownWorker — one interceptor struct per assertion, the Lane 7 `ReplayLifecycleInterceptor`
  pattern). Stage 4 of the split plan below.
- 2027-01-01 — **`apply_jobs` skips the handler-shaped jobs** (SignalWorkflow / QueryWorkflow /
  DoUpdate / CancelWorkflow / NotifyHasPatch / the child + external + nexus resolves). Their
  `translate_activation` classifies every job; ours applies the four the executor core needs and
  skips the rest — a skipped job is inert until its handler lands (stage 2+), which is the honest
  assertion for a registration shape with no handler lists yet.

### The stages 2+ split plan (the fleet's fan-out)

Stage 1 proved the executor shape; everything below extends it. Parallelism note: stages 2a–2e
are independent FEATURES but all touch `packages/sdk/workflows.blood` (`apply_jobs` + the context)
— same serialisation rule as core's four shared files: each stage lands its own PR, the gatekeeper
merges in order, the next rebases.

| stage | scope | their surface | prerequisites | parallelizable? |
|---|---|---|---|---|
| **2a — signals** | `SignalWorkflow` job dispatch + signal handler registration (the descriptor's `signals` list) + the signal payload decode | `workflow_context.rs`'s signal legs (of the 44) | stage 1 | yes, but owns `workflows.blood` |
| **2b — queries** | `QueryWorkflow` job → the `QueryResult` command (the core's query path is LANDED: `worker_client.query_responses`, `has_non_legacy_query_response`) + the query-only activation shape (queries come in their own activation — `should_poll_routines` false) | the query legs + the `waiting` query of the replayer legs | stage 1; core queries (M5b-2b) landed | yes, disjoint job arms |
| **2c — updates** | `DoUpdate` job + the update handler + the `UpdateResponse` protocol command (the core's update machine is LANDED: M5b-2b + Lane 3b's 17 worker legs) | the update legs + M5b-2b's deferred `waiting`-style legs | stage 1; core updates landed | yes, disjoint job arms |
| **2d — cancellation** | `CancelWorkflow` job + the cancellation token + `ctx.cancelled()` + `TimerResult.Cancelled` reachable (the `CancelTimer` command) + `ActivityCancellationType.WaitCancellationCompleted` | `cancellation.rs` (4) + the cancellation legs of `workflow_context.rs` (of the 44) | stage 1; the timer machine's cancel path is LANDED | yes |
| **2e — patches** | `NotifyHasPatch` job + `ctx.has_patch` / the patched API (the core's patch machine + lookahead are LANDED: M5b-2a-1) | the patch legs | stage 1; core patches landed | yes |
| **3 — the command surface** | child workflows (`StartChildWorkflowExecution` + the two resolve jobs), signal-external, cancel-external (the core machines are LANDED: the external-resolve machines + `child_workflow_machine`), `continue_as_new` | the child/external legs of `workflow_context.rs` + `options.rs` (11) | stages 2a–2e (they share the context) | after 2 |
| **4 — the fake-sdk harness + the 12 replay legs** | the lang `Worker` over a MockPoll core worker (their `build_fake_sdk_intercepted_with_options` / `Worker::new_from_core_options`) + the `WorkerInterceptor` struct surface + the 12 `replay.rs` legs by name (the timer blocker is GONE) + the replayer's `waiting`-query legs once 2b lands | `replay.rs` (12) + the `workflow_replayer_tests.rs` query legs | stage 1 (done); 2b for the query legs | the harness is independent of 2a–2e; the legs ride after |
| **5 — the interceptors + plugins breadth** | the `WorkerInterceptor` / `WorkflowInterceptor` surfaces (their `interceptors.rs` 310 + `workflow_interceptors.rs`), the plugin breadth (their `plugins.rs` 849 — the replayer's eager plugin is the seed), `WorkerBuilder` breadth (deployment options, the tuner wiring) | `workflow_interceptors.rs` (4) + the plugin/interceptor legs | stage 4 (the interceptor struct pattern) | yes |
| **6 — nexus + event groups (context side)** | the context's nexus APIs + event groups (the CORE side: **L0-j event groups are LANDED**; **the nexus machines are NOT ported** — there is no Nexus machine in `packages/core/`; Nexus is phased for the submission, see `docs/NEXUS-SCOPE.md`) | `nexus/tests.rs` (9) + `event_groups.rs` (5) + `options/nexus.rs` (1) | L0-f/L0-j (event groups landed); stage 3 | yes — the Lane 6 fleet's territory |
| **7 — the `packages/workflow` migration** | MOVE the context types from `packages/sdk` to `packages/workflow` (their crate boundary — M6-PLAN §Lane 8's split table), with the re-export the sdk keeps | — | stages 2–6 (the full context surface first — migrating a half-moved context churns every file twice) | last |

**What does NOT need a stage:** the sync codec / payload-converter tuples (the DataConverter seam
landed 2027-01-01 — the single-JSON convention stands until the converter trait lands; no test
blocks on it), the testing server (`WorkflowEnvironment` — M6-PLAN open question 3, Lane 10
candidate), OpenTelemetry (their `opentelemetry.rs` 1502 — no oracle test in the 94; deferrable
indefinitely), WASM workflows (no Blood analogue expected).

**The 94 grouped by prerequisite** (their crates/workflow tests): the 44 `workflow_context.rs`
split across 2a–2e + 3 (by API area — timers DONE in stage 1); the 11 `options.rs` ride 3 (the
options surface) + 6 (nexus options); the 11 `instance.rs` (the `GuestWorkflowInstance` lifecycle)
ride stage 1's executor core (the lifecycle IS `drive_activation_for` + `WorkflowRunState` — the
remaining instance legs are the init-failure / failure-conversion shapes, stage 2+); the 9
`nexus/tests.rs` + 5 `event_groups.rs` + 1 `options/nexus.rs` → stage 6; the 4
`workflow_interceptors.rs` → stage 5; the 4 `cancellation.rs` → 2d; the 3 `runtime/mod.rs` +
1 `runtime/model.rs` → 2d/3 (the model types are the result enums — `TimerResult` DONE in stage 1).

## M6 Lane 8 stage 4 — the fake-sdk harness + the replay.rs legs (2027-01-01, branch `feat/lane8-stage4`)

The timer blocker is gone (stage 1). This stage is the harness those legs were waiting on:
a lang drive loop over a core worker, reusable by stage 5 and the workflow-context legs.
`blood check` clean, `blood lint` 130 (baseline, 0 new), the legs offline. No
`packages/sdk/workflows.blood` hunk (Qwen's stage 2 owns that file). No `packages/core`
production edit.

| file | their source |
|---|---|
| `packages/sdk/fake_sdk.blood` | `crates/sdk-core/tests/common/mod.rs` — `build_fake_sdk_intercepted_with_options`, `replay_sdk_worker_intercepted_with_options`, `init_core_replay_preloaded`, `ActivationAssertionsInterceptor` |
| `packages/sdk/fake_sdk_tests.blood` | `crates/sdk-core/tests/integ_tests/workflow_tests/replay.rs` |
| `packages/sdk/histories/*.bin` | their `tests/histories/timer_workflow_history.bin` + `ends_empty_wft_complete.bin` (the two binaries the hand-played legs decode) |

### Harness mapping

| their surface | ours |
|---|---|
| `build_fake_sdk_intercepted_with_options` + `worker.run()` | `fake_sdk_run(cfg, defs, icept)` — `build_mock_pollers`, cache forced to 1, `WorkflowTaskPollSource.MockPoll` + `Workflows.Stub`, then the lang drive loop. `MocksHolder.finish` is their stream drop-check |
| `replay_sdk_worker_intercepted_with_options` + `worker.run()` | `replay_sdk_run(histories, defs, icept)` — `init_replay_worker` on task queue `replay_worker_test`, `WorkflowTaskPollSource.Replay`, the same drive loop |
| `init_core_replay_preloaded` + hand-played poll/complete | `replay_core_run(task_queue, histories, steps)` — the three legs that never register a workflow |
| `Worker::new_from_core_options` | not a second `Worker` type. `Worker.run` stays the network hello-world loop; the harness is the provide+drive those constructors wrap. Stage 5 / the 44 context legs call `fake_sdk_run` |
| `WorkerInterceptor` trait object | **not ported** (no `Box<dyn Fn>`). The legs observe three structs: `ActivationAssertionsInterceptor` (expected `is_replaying` flags, not closures), `UniqueRunsCounter`, `UniqueShutdownWorker`. `FakeSdkInterceptors.fail_on_nondeterminism` is their `FailOnNondeterminismInterceptor` |
| drive loop | `fs_drive_one`: observer, then eviction-only empty completion (their `is_only_eviction`) or `handle_workflow` (the registered function). Same split as the replayer |

### Parity — the replay.rs legs (their tokio tests; the plan's "12" is 13 names in the file today)

| # | their test | ours | status |
|---|---|---|---|
| 1 | `replay_flag_is_correct` | same name | matched — both rstest cases (1 and 5 timers), `AllHistory`, every asserted activation `is_replaying` |
| 2 | `replay_flag_is_correct_partial_history` | same name | matched — first batch only, first activation not replaying |
| 3 | `timer_workflow_replay` | same name | matched shape — binary history, `StartTimer` seq 0, eviction, activity poll `ShutDown`, shutdown sticks. Their `join!` is sequential (pull poll; see divergences) |
| 4 | `workflow_nondeterministic_replay` | same name | matched — `ScheduleActivity` against the timer history, eviction reason `Nondeterminism`, then shutdown |
| 5 | `replay_using_wf_function` | same name in `timer_tests.blood` | already matched (stage 1, `WorkflowReplayer`). Package fn namespace owns the name; not duplicated |
| 6 | `replay_ending_wft_complete_with_commands_but_no_scheduled_started` | same name | matched — `TimersWf` input 3 over a 2-timer history that ends on a completed task |
| 7 | `replay_ok_ending_with_terminated` | same name | matched |
| 8 | `replay_ok_ending_with_timed_out` | same name | matched |
| 9 | `replay_shutdown_worker` | same name | matched — `UniqueShutdownWorker` records 1 task queue |
| 10 | `multiple_histories_replay` | same name | matched assertion (2 unique run ids), both rstest values. The feeder value collects `HistoryFeeder` then preloads (divergence) |
| 11 | `multiple_histories_can_handle_dupe_run_ids` | same name | matched — three copies of one history, one run id |
| 12 | `replay_old_patch_format` | same name | matched — `old_change_marker_format.bin` through `ChangesWf`; the legacy `patch_id` bytes decode and the replay is clean |
| 13 | `replay_ends_with_empty_wft` | same name | matched — `ends_empty_wft_complete.bin`, schedule activity, empty completion, eviction |

**deferred-to-2b: 0.** No `replay.rs` leg queries. The replayer's `waiting` query stays with stage 2b (in flight); not reimplemented here.

### Divergences

- 2027-01-01 — **no interceptor trait object.** Their `WorkerInterceptor` is a `Box<dyn WorkerInterceptor>` and `ActivationAssertionsInterceptor::then` stores a `FnOnce`. Blood cannot store that. The three structs the legs assert through are data: expected `is_replaying` flags, a set of completion run ids, a set of shutdown task queues. Stage 5 grows this into the chain; the drive loop is the hook point (`fs_note_activation` / `fs_note_completion` / `fs_note_shutdown`).
- 2027-01-01 — **the flag legs fail if fewer activations arrive than assertions.** Their `Drop` only panics when the interceptor was never used; leftover closures are dropped unrun. We also require `seen >= expected`, so a short run cannot pass. Extras past the list are still ignored, matching their queue.
- 2027-01-01 — **`timer_workflow_replay`'s race is sequential.** Their `join!` holds an activity poll and an eviction poll in flight while `complete_execution` runs. A pull poll cannot be in flight (L0-a). The completion runs first; the eviction poll then returns the activation it unblocked. The activity poll is `ShutDown` because `replay_worker_config` does not enable activities — the same observable, without the race.
- 2027-01-01 — **the feeder half of `multiple_histories_replay` is collected, then preloaded.** Their `use_feeder: true` feeds a buffer-1 stream while the worker runs. `init_replay_worker` takes a `Vec`; wiring a live `HistoryFeeder` into `WorkflowTaskPollSource.Replay` is a core edit this stage does not make. The test feeds both histories (buffer 2), drains them, and replays the vec. The assertion — two distinct run ids — holds either way.
- 2027-01-01 — **two histories need two run ids stamped by the test.** Their builder mints a uuid per instance. Ours stamps `TEST_ORIGINAL_RUN_ID` on every started event (history_builder divergence, already logged). `fs_with_run_id` rewrites the started event so `multiple_histories_replay` observes two runs. The dupe-run leg keeps the shared id.
- 2027-01-01 — **`replay_old_patch_format` is stage 2e, not this stage.** It registers `ChangesWf`, which calls `ctx.patched`. `apply_jobs` still skips `NotifyHasPatch`. Not reimplemented, not waited on.
- 2027-01-01 — **no `workflows.blood` hunk.** The harness calls the existing `handle_workflow` / `drive_activation_for` / `timers_wf`. Stage 2's in-flight edit of that file was not touched.
## M6 Lane 8 stage 2a+2b — SIGNALS + QUERIES in the lang workflow executor (2027-01-01, branch `feat/m6-lane8-signals-queries`)

**Stage 2a** lands the signal dispatch (the descriptor's `signals` list + the `SignalWorkflow` job
→ handler), **stage 2b** the query dispatch (the `QueryWorkflow` job → the `QueryResult` command,
including their `should_poll_routines` query-only activation shape). Both ride stage 1's executor
core; both land together because the query-only activation shape and the signal dispatch share the
`drive_activation_for` restructure (one landing beats two rebases on the same function).

### What landed where

| file | surface |
|---|---|
| `packages/sdk/workflows.blood` | `SignalHandler` / `QueryHandler` (name + erased fn) on `RegisteredWorkflow.signals` / `.queries` (default `[]` — stage-1 registrations unchanged); `ReceivedSignal` + `WorkflowRunState.signals` (delivered) / `.pending_signals` (apply_jobs buffer); `WorkflowContext.signals` + `has_delivered_signal` / `delivered_signal`; `json_signal_call` / `json_signal_call0` / `json_query_call0`; `apply_jobs` buffers `SignalWorkflow`; the `drive_activation_for` restructure — `activation_should_poll_routines` + `collect_query_jobs` BEFORE the jobs are applied, `dispatch_signals` before the run, `dispatch_queries` after it (mixed case) or instead of it (query-only) |
| `packages/sdk/signal_query_tests.blood` (new) | the nine proofs: the seven executor legs, the replayer leg (signal-carrying canned history), and the ONE live leg (signal → dev-server history → handler → result) |

### Their dispatch → ours

| their surface | ours |
|---|---|
| `WorkflowDefinitionDescriptor.signals` / `.queries` (`runtime/types.rs:32`) — `Vec<String>` names + the `#[signal]` / `#[query]` macro dispatch | `RegisteredWorkflow.signals` / `.queries` — name + the erased handler fn (no proc macros: the registration data IS the handler, the `RegisteredWorkflow.run` shape stage 1 established) |
| `start_signal_routine` (`instance.rs:543`) — the signal routine spawned per buffered signal | `dispatch_signals` — `apply_jobs` buffers the `SignalWorkflow` jobs into `pending_signals` (no defs needed; the drive resolves the registered workflow after the init job sets the type), the drive dispatches after `find` |
| `decode_signal_input` → `Ok(None)` for an unhandled name (`ActivationJobResult::None`) | an unknown signal name is DROPPED — no handler lookup match, no delivery recorded |
| `RoutineCompletion::Signal(Ok(()))` / `Signal(Err(failure))` → `fail_wft` (`workflow_future.rs:481-482`) | a successful handler records a `ReceivedSignal` delivery; a handler error fails the workflow TASK (`failed_task` + `task_failure_message` — the same path the panic leg rides) |
| `received = true` / `wait_condition(\|s\| s.received)` (the `SignalReceiver` shape) | the delivery record: `WorkflowContext.signals` is copied in before each execution; the run side reads it via `has_delivered_signal(ctx, name)` (+ `delivered_signal` for the payload) |
| `WorkflowInstance::query` (`instance.rs:723`) + `ActivationJobContext::Query { query_id }` | `dispatch_queries` — each query runs its handler against the run state; the handler's recorded commands are DROPPED (a query is read-only — their `enter_read_only`); an unknown name is answered with a failure ("No query handler for '<name>'") |
| `translate_activation`'s `should_poll_routines` (`workflow_future.rs:244`) | `activation_should_poll_routines` — a query/update-only activation (all jobs `QueryWorkflow` \| `DoUpdate`) answers the queries and does NOT re-execute the workflow's routines; the classification is read off the activation BEFORE `apply_jobs` consumes it |
| `put_queries_in_act` (core) — non-legacy queries ship in their OWN activation AFTER the main one | consumed as-is: the current core ships query-only activations, so the query-only path is the live shape; a MIXED activation dispatches the queries AFTER the run advance (their `non_legacy_query_should_see_state_after_workflow_advances` fallback) |
| `QueryResult` proto — `Succeeded(QuerySuccess { response })` / `Failed(Failure)` | `query_success_command` / `query_failure_command` — the `RespondToQuery` commands ride the drive's command log |
| the per-execution context build | `workflow_context_from` — the inline ctx build factored out; the activation timestamp is cloned per call (the clock rides into every handler's context) |

### Parity — legs touched (their name → ours; `signal_query_tests.blood` unless noted)

| # | their test | ours | notes | status |
| --- | --- | --- | --- | --- |
| 1 | `signals.rs`'s `SignalReceiver` shape (`wait_condition` + `#[signal]`) | `a signal job runs its handler and the delivery unblocks the workflow` | the init activation leaves the run waiting; the `SignalWorkflow` job runs the handler, records the delivery, and the re-executed function completes with `"received"` | matched |
| 2 | `workflow_tests.rs::signal_workflow_signal_not_handled_on_workflow_completion` (the lang side) | `an unhandled signal is dropped and the workflow keeps waiting` | their `decode_signal_input` → `Ok(None)`; the delivery list stays empty | matched |
| 3 | `workflow_future.rs:481`'s `Signal(Err)` → `fail_wft` | `a failing signal handler fails the workflow task` | the handler's `Failed` yield becomes `failed_task` + the message | matched |
| 4 | `queries.rs::query_only_activation_should_not_advance_workflow` (`CompleteOnSecondPollWf`) | `a query-only activation does not advance the workflow` | the query-only activation answers `get_value` and the workflow stays pending | matched |
| 5 | `queries.rs::nonexistent_query_should_not_advance_workflow` | `a nonexistent query does not advance the workflow` | the unknown name is answered with a failure; the workflow still does not advance | matched |
| 6 | `queries.rs::non_legacy_query_should_see_state_after_workflow_advances` (`CounterWf`, queries.rs:186) | `a non-legacy query sees the state after the workflow advances` | q1 = `1` (before the signal), q2 = `2` (after the signal advances the run) — the counter DERIVED from the delivery record (see divergence) | different |
| 7 | the replayer legs' `waiting` query | `the waiting query reports the wait state and flips as the workflow advances` | the core replay historator still injects no queries (a CORE gap), so the leg rides `drive_activation_for` in `signal_query_tests.blood`: waiting `get_value` is false, the signal advances the run, the next query is true | different — direct-drive; the historator still does not inject queries |
| 8 | `workflow_replayer_tests.rs`'s signal-carrying replay leg | `replay: a signal-carrying history replays through the registered signal handler` | the stage-1 `replay_using_wf_function` pattern extended: WES + first WFT (waiting) + `WorkflowExecutionSignaled` + second WFT (handler runs from history) + completion — a clean replay (no failure) is the proof | matched |
| 9 | the live oracle (their `signal_workflow` canned history's source workflow) | `live: a lang signal handler runs when the server delivers the signal` | the signal sent right after `start_workflow` lands in the first WFT or a later one (the run yields `Pending` until delivery; `run_until_completions` handles either); the dev-server result `"received"` proves the lang handler ran | matched |

**The `workflow_context.rs` signal/query groups are THIN** — the dedicated signal/query dispatch
legs ride `queries.rs` / `signals.rs` / `workflow_tests.rs::signal_workflow` (the legs above). The
one context leg not covered here is #24 (the OUTBOUND signal — `ctx.signal_workflow`), which is
stage 3/5 territory (the command surface), not inbound dispatch.

### Divergences

- 2027-01-01 — **the handler lists are name + fn, not just names.** Their descriptor carries
  `Vec<String>` and the `#[workflow]` macro generates the name-based dispatch; Blood has no proc
  macros, so the registration data IS the handler (the `RegisteredWorkflow.run` shape).
- 2027-01-01 — **the workflow struct `W` has no Blood analogue; the persisted state is the SIGNAL
  DELIVERY RECORD.** Their `#[signal]` / `#[query]` handlers mutate and read a struct
  (`received`, `counter`, `polled_once`, `waiting`); a replay-from-the-start function re-executes
  from the top, so `WorkflowRunState.signals` (the deliveries) + values derived from it are the
  persisted state. A general persisted-state slot is DEFERRED-WITH-NAME: SET-mutations would fit a
  slot, INCREMENT-mutations don't replay from the start cleanly — `CounterWf`'s counter is
  therefore DERIVED (1 base increment + 1 per delivered signal).
- 2027-01-01 — **the handlers are synchronous.** Their signal routines can await (the handler is a
  spawned routine); our erased fns are sync, so a `.Pending` yield from a handler fails the
  dispatch ("a signal/query handler yielded pending"). No oracle test needs an awaiting handler in
  this slice.
- 2027-01-01 — **the query handler's commands are dropped.** Their `enter_read_only` makes a query
  unable to record commands; ours drops whatever the handler's context recorded (the query leg's
  handlers record nothing).
- 2027-01-01 — **`CounterWf::my_signal` and the query-wait legs' `go` are no-op handlers.** Their
  struct-field mutation (`self.got_signal = true`) IS the delivery the runner records; the port's
  handlers carry no body beyond `.Ok(())` (the delivery record carries the state change).
- 2027-01-01 — **the `waiting`-query leg rides the executor, not the replay worker.** The core
  replay historator injects no queries into its poll responses (their historator does); the leg
  drives the query-only activation through `drive_activation_for` instead. The core gap is
  deferred-with-name (a core-side fix would land the leg through `WorkflowReplayer` directly).
- 2027-01-01 — **the live leg's signal timing is either-or by design.** A signal sent right after
  `start_workflow` lands in the first WFT or a later one; the workflow yields `Pending` until the
  delivery, so `run_until_completions(worker, 1)` proves the handler ran in both shapes.

### The apply_jobs skip list after this stage

`SignalWorkflow` is BUFFERED + dispatched (2a) and `QueryWorkflow` is DISPATCHED (2b). The
remaining skipped job kinds: `DoUpdate` (2c), `CancelWorkflow` (2d), `NotifyHasPatch` (2e), and
the child-workflow / external-workflow / nexus resolve jobs (stage 3 — the command surface).

### What 2c/2d/2e inherit

- **The dispatch pattern**: a buffered job → a named handler on the registered workflow → a
  delivery/failure outcome; `dispatch_signals` is the template (the update's response protocol and
  the cancellation's token land on the same shape).
- **The query-only activation shape**: `activation_should_poll_routines` already classifies
  `DoUpdate` jobs as non-polling — 2c only needs the update handler + the `UpdateResponse` command.
- **`workflow_context_from`**: the factored ctx build is the single place a handler's context comes
  from — 2c/2d/2e add their state there, not per-handler.

## M6 Lane 8 stage 5 — interceptor surfaces + WorkerBuilder breadth (2027-01-01, branch `feat/lane8-stage5`)

Extends stage 4's interceptors-as-data. No trait objects, no `packages/sdk/workflows.blood`, no
`packages/core` production, no `packages/client`. `blood check` clean. Plugins deferred (below).

| file | their source |
|---|---|
| `packages/sdk/interceptors.blood` | `crates/sdk/src/interceptors.rs` (`WorkerInterceptor` hooks) + `crates/workflow/src/workflow_interceptors.rs` (the cancellable outbound the 4 tests assert through) + the `client_interceptor_start_workflow` wrap |
| `packages/sdk/interceptor_tests.blood` | the 4 `workflow_interceptors.rs` tests + the start-workflow wrap |
| `packages/sdk/fake_sdk.blood` | registration-order chain on the existing drive (`fs_note_activation` / completion / shutdown) + per-run `run_worker` / `with_workflow_replay_worker` counters |
| `packages/sdk/worker.blood` | `WorkerOptions` fields `Worker.new` was leaving at core defaults, for fields core already consumes |

### Builder surface (their `WorkerOptionsBuilder` → `Worker.new`)

| field | status |
|---|---|
| `max_worker_activities_per_second` | **landed** — forwarded; the activity poll rate limiter reads it. Zero fails `WorkerConfig.validate` at create |
| `max_outstanding_local_activities` | **landed** — forwarded; `Worker.run` passes it to the LA manager (unset stays 100) |
| `tuner` (`TunerHolder`, fixed-size) | **landed** — dealer uses the tuner's slots; mutually exclusive with `max_outstanding_*`. Unset still uses the 2-slot hello-world default, not their 100 |
| `evict_cached_workflows_on_shutdown` | **landed** — forwarded and copied onto the workflow stream at run |
| `versioning_build_id` | **landed subset** — `WorkerVersioningStrategy::None { build_id }` only |
| `WorkerDeploymentOptions` / `WorkerDeploymentBased` | **landed 2027-01-02** — `WorkerOptions.deployment_options` → `WorkerVersioningStrategy.WorkerDeploymentBased`; poll and completion send `deployment_options`. `LegacyBuildIdBased` is still absent |
| plugins (`worker_plugin`) | **deferred 2027-01-01** — proc-macro surface, no oracle without the macro. The replayer's eager plugin (Lane 7) stays the seed |
| heartbeat throttle, eager-activity reservations, ~~`workflow_failure_errors` sets~~, Nexus poller, WASM | **deferred 2027-01-01** — not on core `WorkerConfig`, or core rejects `enable_nexus`. **The `workflow_failure_errors` sets LANDED 2027-01-02** (`packages/core/worker.blood:197` / `:200`) — the rest of the row still holds |
| `enable_local_activities` auto-on when both are registered | **deferred 2027-01-01** — their `to_core_options` sets it; the activity poller has no local-activity branch, so turning the flag on would lie |
| `{pid}@{hostname}` when connection identity is empty | **deferred 2027-01-01** — no hostname API without adding `Env` to `Worker.new`; live callers set an identity |
| activity-inbound / client interceptor trait objects | **deferred 2027-01-01** — data hooks only. Client RPC wiring is `packages/client` |

### Parity

| # | their test | ours | status |
|---|---|---|---|
| 1 | `pending_cancellable_future_observes_token_cancellation` | same name | matched — pending registration fires on cancel (count 1) |
| 2 | `completed_cancellable_future_unregisters_from_token` | same name | matched — a ready poll unregisters; cancel fires 0 |
| 3 | `mapped_cancellable_future_unregisters_from_token` | same name | matched — map keeps the registration on the inner; poll yields 2 and unregisters |
| 4 | `shared_cancellable_future_unregisters_from_token` | same name | matched — shared poll yields 1 and unregisters |
| 5 | `client_interceptor_start_workflow` | same name | matched observation (calls 2, unit args, `integration-interceptor=present`). The live RPC is not wired |
| 6 | `workflow_replayer_applies_plugins` sibling (per-run `replay_calls`) | `workflow_replayer_interceptor_bumps_per_replay_run` | matched on the harness — one `replay_sdk_run` with two histories is 1; a second run is 2; `run_calls` stays 0. The replayer still bumps at registration (Lane 7) |
| 7 | `WorkerInterceptor` registration order (`for i in &worker_interceptors`) | `worker_interceptors_observe_activations_in_registration_order` | matched — `fake_sdk_run` records outer then inner on activation, completion, and shutdown |

### Divergences

- 2027-01-01 — **no interceptor trait object.** Stage 4's data reduction stands. The chain is a `Vec<str>` of names; the drive appends one `WorkerHookEvent` per name, in registration order. Outbound workflow interceptors (activity / child / signal mutate-and-replace) are not this slice — they need `workflows.blood`, which stage 2c–2e owns.
- 2027-01-01 — **the four `workflow_interceptors.rs` tests are the cancellation-registration unit tests, not the integ `interceptors.rs` suite.** Those integ legs (mutate inputs, wrap execute, poll-once, per-instance constructors) need handler dispatch this stage does not own. The unit tests' observable — register, poll-unregisters, cancel fires only what is still live — is data.
- 2027-01-01 — **`client_interceptor_start_workflow` does not call the server.** The wrap their interceptor asserts (before/after bump, unit args, metadata insert) is `observe_start_workflow`. Inserting that into `Client.start_workflow` is a `packages/client` edit.
- 2027-01-01 — **plugins stay deferred.** `crates/sdk/src/plugins.rs` is a proc-macro configure surface. No oracle runs without it. One line, dated here.
- 2027-01-01 — **the replayer's `replay_calls` bump stays at registration.** Moving it onto the replayer would make `WorkflowReplayer` hold a `Shared` and become linear (Lane 7 consumed the interceptor so the options stay affine). `replay_sdk_run` is the per-run hook the sibling asserts through.
- 2027-01-01 — **unset tuner still means 2 slots, not 100.** Their `TunerBuilder` defaults an unset supplier to 100. `Worker.run` only consults the tuner when one is set, so hello-world's proved slot count does not move.

## M6 Lane 8 stage 2c+2d+2e — lang updates, cancellation, patches (2027-01-01, branch `feat/m6-lane8-updates-cancels-patches`)

The update protocol, the cancellation machinery, and the patch dispatch land in the lang executor.
`workflows.blood` carries the executor surface (+840/-34); `update_cancel_patch_tests.blood` is new
(1232 lines — 20 offline legs + 1 live leg). `timer_tests.blood` + `replay_tests.blood` migrate one
line each to the new `TimerOptions` signature. Suite: **878 passed / 0 failed / 5 skipped** with
`TEMPORAL_LIVE=1` (841 offline / 42 skipped); lint holds the **130** baseline (0 NEW).

> **2027-01-01 (M7 bookkeeping) — the "841 offline / 42 skipped" pair is two commits.**
> **841 is `dc870e1`'s DECLARATION count** — the branch tip before the proof legs landed
> (`blood test` there: `picked=841 executed=841 passed=800 skipped=41`) — not a pass
> count. **42 is `22f5733`'s SKIP count** — after the proof legs and after `origin/main`
> merged in, when the tree had **891** declarations and `blood test` gave
> **849 passed + 42 skipped = 891 executed**. The sentence pairs the earlier commit's
> declaration count with the later commit's skip count; neither number is wrong on its
> own. The full arithmetic (and why declarations ≠ passes: live-gated skips are
> runtime, not declaration-time) is in
> [COUNTS.md](COUNTS.md) §"Suite arithmetic" → "Footnote — '841 offline' vs 891
> declarations".

Merged `origin/main` mid-run (stage 4+5 landed as PR #64 + #65 — `fake_sdk.blood`,
`fake_sdk_tests.blood`, `interceptors.blood`, `interceptor_tests.blood`, `histories/*.bin`,
`worker.blood` +162, `sdk.blood` +6). **No hunk overlap**: their side left `workflows.blood` and
the timer/replay test files untouched (`d081702..origin/main` over those four files is empty); the
merge (`c92420d`) was clean and the merged tree is green.

| file | their source |
|---|---|
| `packages/sdk/workflows.blood` | `crates/sdk/src/workflow_future.rs` (the update protocol + the cancellation dispatch), `crates/workflow/src/workflow_context.rs` (the timer-cancel + patch paths, `patch_impl`), `crates/workflow/src/cancellation.rs` (the token), `crates/sdk-core/src/lib.rs`'s activation-job arms (`DoUpdate` / `CancelWorkflow` / `NotifyHasPatch`) |
| `packages/sdk/update_cancel_patch_tests.blood` | the legs below |

### Stage 2c — the update dispatch

Their surfaces: `update_tests.rs`'s protocol legs, `workflow_future.rs`'s
`process_activation_results` (the routine's `Accepted` ships when the routine STARTS — even for a
synchronously-failing handler; the core's update machine models Accept→Complete/Fail as
`CompletedImmediately`), and the `rejection_for_missing_update_handler` rejection.

| # | their test | ours | notes | status |
| --- | --- | --- | --- | --- |
| 1 | `update_tests.rs::handle_update` / `update_workflow` (the accept→complete protocol) | `an accepted update answers accepted then completed and the delivery unblocks the workflow` | `Accepted` THEN `Completed` ride the drive; the handler's payload rides the completion; the delivery record unblocks the run | matched |
| 2 | `update_tests.rs::update_rejection_sdk` | `an update whose validator rejects is rejected without running the handler` | the validator is read-only (its ctx commands dropped); the rejection ships WITHOUT an acceptance and the update-only activation does not poll the routines | matched |
| 3 | `update_tests.rs::unknown_update_rejected_sdk` | `an update with no registered handler is rejected` | `No update handler registered for update name {name}` | matched |
| 4 | `update_tests.rs::update_fail_sdk` | `an update handler failure is rejected after acceptance` | `Accepted` then `Rejected` — the acceptance still polls the routines (`should_poll_routines \|= update_accepted`), but the run has no delivery and keeps waiting | matched |
| 5 | `update_tests.rs::rejected_update_does_not_evaluate_conditions_sdk` (`ConditionEvaluationWf` gate) | `a rejected update does not advance the workflow and an accepted one does` | the rejected `finish(false)` leaves the run waiting; the accepted `finish(true)` delivers and completes it | matched |

### Stage 2d — the cancellation machinery

Their surfaces: `cancel_wf.rs`'s `CancelledWf` + `cancel_during_timer` + the shield leg,
`workflow_context.rs`'s timer-cancel paths (`notify_cancel` / the `timer` cancel branch /
`locally_cancelled_timers`), and `cancellation.rs`'s four token tests.

| # | their test | ours | notes | status |
| --- | --- | --- | --- | --- |
| 6 | `cancel_wf.rs`'s `CancelledWf` (the cancel job + the waiting run) | `a cancel job cancels the run and a waiting function observes it` | the `CancelWorkflow` job cancels the run (first reason wins, idempotent, empty reason → `.None`); the waiting run observes the cancellation through `wait_condition`'s cancel leg (the PR #119 seam — RE-DONE 2027-01-02, branch `feat/cancel-during-timer`; the hand-rolled `if !ctx.cancelled` park was the pre-seam stand-in) and ends as a `.Cancelled` termination (the PR #102 fold — this row's "the failure carries the reason" note is stale since then). **RECLASSIFICATION** (no new test — the test body changed, the verdict did not): the layer divergence stands — the server-side `Canceled` status has no OFFLINE oracle; the RE-HOMED live leg asserts it | different |
| 7 | `cancel_wf.rs::cancel_during_timer` (the timer-cancel family) | `a cancelled timer resolves TimerResult.Cancelled with a CancelTimer command` | stage 1's divergence RESOLVES — `TimerResult.Cancelled` is reachable; the `CancelTimer` command ships. **But the upstream leg's observable is at a different layer**: upstream (`cancel_wf.rs` @103) asserts the **server-side** execution status is `Canceled` (read via `describe()`); the port asserts the **lang-side** resolution + the `CancelTimer` command. The server-side status has no lang-side oracle leg (see the "the cancellation termination is a workflow FAILURE" divergence below) — the same reason rows 6 and 10 are `different` | different |
| 8 | `workflow_context.rs::cancelled_timer_accepts_only_one_late_fire` | `a cancelled timer accepts only one late fire` | the late `FireTimer` is SWALLOWED (the `apply_jobs` FireTimer arm checks `cancelled_timers`); the timer stays cancelled | matched |
| 9 | `workflow_context.rs::fired_timer_does_not_accept_another_fire_after_cancel` | `a fired timer does not accept a cancel` | the fired check precedes the cancel path — a fired timer never re-resolves, no `CancelTimer` ships | matched |
| 10 | `cancel_wf.rs::detached_token_shields_work_after_workflow_cancellation` (`ShieldedCancellationWf`) | `a detached cancellation token shields the timer from the workflow cancellation` | the explicit `TimerOptions.cancellation_token` REPLACES the root inheritance — the workflow's cancellation does not resolve the timer; it still fires | different |
| 11 | `cancellation.rs::child_cancellation_is_downward_and_first_reason_wins` | `a child token's cancellation is downward and the first reason wins` | each token keeps its OWN first reason; the propagation is downward | different |
| 12 | `cancellation.rs::child_inherits_reason` | `a child token inherits its parent's reason` | the parent's cancellation reaches the child (the pull link) | different |
| 13 | `cancellation.rs::parent_cancellation_ignores_dropped_child_with_callback` | `a parent cancellation reaches the child on read, not by callback` | the divergence — the leg ports the observable (the child reads the parent's cancellation), not the dropped-child callback | different |
| 14 | `cancellation.rs::detached_token_does_not_follow_an_unrelated_token` | `a detached token does not follow an unrelated token` | — | different |

### Stage 2e — the patch dispatch

Their surfaces: `workflow_context.rs`'s four `patch_activation_*` legs + `patch_impl` (the
memo → replay/notified rule → callback → `SetPatchMarker` order) + the `NotifyHasPatch` job.

| # | their test | ours | notes | status |
| --- | --- | --- | --- | --- |
| 15 | `workflow_context.rs::patch_activation_callback_activates_and_memoizes` | `a patch activation callback activates and memoizes` | one callback invocation, one marker; the callback sees the workflow identity | matched |
| 16 | `workflow_context.rs::patch_activation_callback_can_decline_and_memoizes` | `a patch activation callback can decline and memoizes` | the declining memo sticks — one invocation, no marker | matched |
| 17 | `workflow_context.rs::patch_activation_callback_bypasses_history_and_deprecation` | `a patch activation callback bypasses history and deprecation` | replay/notified follow history; deprecations always activate — the callback is consulted for NONE (their `panic!("callback must not run")` becomes the zero-invocation assertion) | matched |
| 18 | `workflow_context.rs::patch_activation_defaults_to_active` | `a patch defaults to active` | no callback — a fresh patch activates | matched |
| 19 | the `NotifyHasPatch` executor leg (their `base.notify_patch`) | `a notify-has-patch job replays the patch as present` | the job records the notified patch; the re-executed function's `patched` reads it | matched |

### Replay + live

| # | their test | ours | notes | status |
| --- | --- | --- | --- | --- |
| 20 | core `replay_with_empty_first_task`'s sdk complement | `replay: an update-carrying history replays through the registered update handler` | the canned history through the REAL `WorkflowReplayer` — the builder sequences the accepted event off the MOST RECENT WFT-scheduled id, so the update rides the SECOND full task (the port's handler is synchronous — Accepted + Completed + the completion all ship in that WFT's activation) | matched |
| 21 | the M4 live interlock | `live: a lang update handler runs when the server delivers the update` | `start_update` RPC + `Worker` in ONE `all` — the RPC blocks until ACCEPTED and only the worker drives the lang that accepts. The sdk `Worker` is built INSIDE the arm (its `WorkflowDefinitions` store fns — not plain bits); the arm captures the `Client` + the task-queue name (the client live-test's capture shape) | matched |

### Divergences

- 2027-01-01 — **the update handlers are synchronous.** Their `#[update]` method is an async
  routine (`Accepted` ships when the routine STARTS, `Completed`/`Rejected` when it finishes —
  same or a later activation). The port's erased handler is sync, so `Accepted` +
  `Completed`/`Rejected` ship in ONE activation — the core's update machine models exactly that
  (`CompletedImmediately` via Accept → Complete/Fail).
- 2027-01-01 — **the workflow struct `W` has no Blood analogue; the persisted state is the UPDATE
  DELIVERY RECORD** (the stage-2a divergence's SET slot — the delivery record IS the state change).
- 2027-01-01 — **the token propagates by PULL, not PUSH.** Their `child_token` registers push
  callbacks on the parent (a `BTreeMap<u64, Rc<dyn Fn>>` with a `Weak` child upgrade — cancelling
  the parent WRITES the child's state). Blood stores no capturing closure, so the child's cell
  holds a SHARE of the parent's LIVE cell (`std.sync.Shared<Mutex<TokenState>>`) and propagation is
  observed on read (`is_cancelled` / `reason` walk the chain — the first cancelled cell's reason is
  the observable their push model writes into the child's cell). The chain covers arbitrary depth;
  a cancel AFTER `child_token` still propagates (the snapshot-clone first cut missed it). The
  weak-upgrade / dropped-child callback has no analogue. The token is LINEAR (an atomic-RC cell) —
  `TimerOptions` is linear, so `WorkflowContext.timer` consumes its `cancellation_token` before
  the branches, and the legs release their tokens.
- 2027-01-01 — **the cancellation termination is a workflow FAILURE.** Their `CancelledWf` fails
  with a `WorkflowCancellationError` (the server classifies the run `Canceled`); the port's
  `WorkflowYield.Failed` carries the reason message — the server-side status has no lang-side
  oracle leg. *(SUPERSEDED 2027-01-02: the PR #102 fold gives the run a real `.Cancelled`
  termination, and the RE-HOMED live leg — `cancel_wf_live_tests.blood` — asserts the server-side
  `Canceled` status via describe. The layer divergence survives only for the OFFLINE rows of this
  table, whose oracles are lang-side.)*
- 2027-01-01 — **the patch callback is a capture-free fn + an atomic counter.** Their
  `Arc<dyn Fn(PatchActivationInput) -> bool>` captures; the port splits the fn
  (`WorkflowContext.patch_activation_callback`) from the invocation counter
  (`patch_callback_calls` — their `AtomicUsize`; an `Atomic` refuses `.clone()`, so fn + counter
  can't ride one matchable struct), and the callback's input assertions fold into the decision.
  Their callback's `workflow_info` carries the random streams; the port's `PatchActivationInput`
  carries the identity triple.
- 2027-01-01 — **the patch memo is per-execution.** Their `changes` memo persists on the workflow
  instance; the port re-executes the function from the top, so the cross-activation state
  re-derives (notified_patches + the replaying flag decide identically) and the memo needs no
  run-state counterpart.
- 2027-01-01 — **the completion arm's commands ride in history order**: the job responses (the
  update responses + the query answers) first, then the execution's own recorded commands (their
  `host.take_commands()` carries everything — e.g. a `SetPatchMarker` recorded before completion),
  then the completion last (their history's terminal event).

### Deferred-with-reason

- **Worker-options patch-callback threading** (their `WorkerOptions.patch_activation_callback` →
  the context build): the context API + the `NotifyHasPatch` dispatch land here; the four oracle
  legs build the context directly (their `patch_test_context`), and the executor paths
  (replay / notified / default) never consult the callback.
- **`TimerOptions.summary` / `event_groups`**: no oracle leg reads them.
- **A timer first scheduled AFTER run cancellation records `CancelTimer` without `StartTimer`**
  (their shape records both): no oracle leg needs it.
- **Handler-side timer cancellations lose `cancelled_timers`** (the handler ctx is consumed):
  the handler's timer cancellations do not persist — no oracle leg needs it.
- **`PatchActivationInput` carries the identity triple only** (their `workflow_info.random_stream`
  has no analogue until the named random streams land).

### The apply_jobs skip list after this stage

`SignalWorkflow` (2a), `QueryWorkflow` (2b), `DoUpdate` (2c), `CancelWorkflow` (2d), and
`NotifyHasPatch` (2e) are all dispatched. The remaining skipped job kinds: the
**child-workflow / external-workflow / nexus resolve jobs — stage 3** (the command surface).

### What stage 3 inherits

- **The child/external/nexus resolve jobs** — the buffered-job → named-handler → outcome pattern is
  established (`dispatch_signals` / `dispatch_updates` are the templates); the resolve jobs arrive
  and are skipped until the command surface lands.
- **The outbound signal** (`ctx.signal_workflow`) — the stage-2b handoff called it stage 3/5
  territory (the command surface).
- **The outbound workflow interceptors** — stage 5's divergence note needed `workflows.blood`; it
  now exists, so they can ride the dispatch surface.
- **The cancellation bookkeeping** — the token + `cancelled_timers` + the `CancelTimer` command
  are the child-workflow cancellation path's ingredients (the parent cancellation cascades).
- **The completion-arm ordering** — the child-workflow completion commands follow the same
  ride-then-recorded-then-completion shape.

## M6 Lane 8 stage 3 — the command surface: child workflows, signal/cancel-external, continue-as-new (2027-01-01, branch `feat/m6-lane8-command-surface`)

The lang command surface lands: child workflows (start + the two resolve jobs → outcome to the
waiting fn, child signal/cancel handles), outbound `signal_workflow` + `cancel_external`, and the
core ContinueAsNew machine. Core side: `continue_as_new_machine.blood` is NEW (270 lines) +
`machines.blood` (+29/-4: the `Machines::ContinueAsNew` variant, its 5 dispatch arms,
`CONTINUE_AS_NEW_TRANSITIONS`) + `workflow_machines.blood` (+119/-2: the `handle_driven_results`
arm, `wm_augment_continue_as_new`, `wm_current_search_attributes`, `memo_to_lang_entries`).
SDK side: `workflows.blood` (+1326/-3), `error.blood` (+5: the `WorkflowYield.ContinueAsNew`
variant), `worker.blood` (+3: the namespace stamp), `command_surface_tests.blood` is NEW (1105
lines — 26 legs: 25 offline + 1 live). Suite: **879 passed / 0 failed / 43 skipped** offline
(849 baseline + 30 new; the 43rd skip is the live leg, green under `TEMPORAL_LIVE=1`); lint holds
the **130** baseline (0 NEW).

Grok's `feat/worker-heartbeat` worktree stayed clean vs main through the run — the only
`packages/core` production edits are the ContinueAsNew machine file + the five dispatch-arm
sites in `machines.blood` / `workflow_machines.blood` (the standing rule's exception).

| file | their source |
|---|---|
| `packages/core/continue_as_new_machine.blood` | `crates/sdk-core/src/worker/workflow/machines/continue_as_new_workflow_state_machine.rs` + `crates/protos/src/protos/mod.rs`'s `continue_as_new_cmd_to_api` @ 5aee6c9 |
| `packages/core/machines.blood`, `workflow_machines.blood` | the `Machines` enum arm, `was_cancelled_before_sent_to_server` (their `_ => false`), the `handle_driven_results` ContinueAsNew arm (~1646), `augment_continue_as_new_with_current_values` (~1884), `DrivenWorkflow::get_current_search_attributes` |
| `packages/sdk/workflows.blood` | `crates/workflow/src/workflow_context.rs` (the child + external + continue-as-new paths, `StartedChildWorkflow`, the resolve-job unblockers) + `crates/workflow/src/workflow_context/options.rs` |
| `packages/sdk/command_surface_tests.blood` | the legs below |

### The ContinueAsNew decision — the core machine LANDS

Their `continue_as_new_workflow_state_machine.rs` ports whole: `Created` is a UNIT (no attribs
payload — the lang attributes ride the CONSTRUCTOR's command, not the machine's state), `Schedule`
produces NO command (their `on_schedule` returns `TransitionResult::default()`), the server command
comes from `continue_as_new_cmd_to_api(attribs, use_compat)`; 3 states / 3 events / 3 transitions
(`Schedule` → self-loop on the command echo → `WorkflowExecutionContinuedAsNew` → Recorded);
`adapt_response` → `[]`; final = Recorded. The hand-rolled `fsm!` divergence follows
`cancel_workflow_machine.blood`'s shape (CLONE-MAP §5) with `()` as the empty command slot.

Their arm in `handle_driven_results` ports in order: **augment FIRST**
(`wm_augment_continue_as_new` — the memo + retry policy from the started info, the search
attributes from the CURRENT view), then `determine_use_compatible_flag`, then `continue_as_new` +
`add_terminal_command`.

Proof (3 core legs, `machines_tests.blood` + `workflow_machines_tests.blood`):
`continue_as_new_workflow_machine_transition_coverage` (the 3/3/3 table — mirroring
`complete_workflow_machine_transition_coverage` + the `can_apply` helper),
`continue_as_new_constructor_builds_the_machine_and_command` (the constructor's machine state +
the command attributes), `continue_as_new_machine_handle_command_and_event` (the `TryFrom`
conversions), `workflow_machines_continue_as_new_terminal_command` (the terminal command ships +
the run finishes), `workflow_machines_continue_as_new_augments_from_started_info` (the augment —
memo + retry policy + search attributes inherit).

### The options.rs legs (10 of 11 by name)

| # | their test (`workflow_context/options.rs`) | ours | notes | status |
|---|---|---|---|---|
| 1 | `activity_cancellation_default_preserves_sdk_behavior` | same name | — | matched |
| 2 | `child_workflow_cancellation_defaults_to_wait_for_completion` | same name | + the seq/id/type command assertions | matched |
| 3 | `other_policy_defaults_preserve_sdk_behavior` | same name | — | matched |
| 4 | `continue_as_new_options_maps_backoff_start_interval_to_request` | same name | + the versioning-intent mapping | matched |
| 5 | `activity_options_with_start_to_close_timeout_wrapper_supports_builder_chaining` | same name | the builder's chaining is the struct spread (`..base`) | matched |
| 6 | `activity_options_with_schedule_to_close_timeout_wrapper_supports_builder_chaining` | same name | — | matched |
| 7 | `activity_options_both_close_timeouts_map_to_command` | same name | — | matched |
| 8 | `local_activity_arguments_marker_option_maps_to_command` | same name | + the 100s `schedule_to_close` normalization their `into_command` runs | matched |
| 9 | `child_workflow_run_timeout_uses_run_timeout_field` | same name | — | matched |
| 10 | `child_workflow_run_timeout_none_when_unset` | same name | + the `Unspecified` → `AllowDuplicate` mapping (their match INSIDE `into_command`) | matched |
| 11 | `child_versioning_overrides_map_to_command` | **DEFERRED** | experimental — no `WorkerDeploymentVersion` analogue (the standing deferral) | deferred |

> **2027-01-02 (the M3 marking lane) — the status column, and why these verdicts.**
> The 11 rows of this table were UNMARKED: the last cell was prose (the `notes` column), not a
> verdict. The verdicts above rest on the TREE, not on inference:
>
> - **rows 1–10 — `matched`.** Each is a port **BY NAME**: `packages/sdk/command_surface_tests.blood`
>   declares `test "<their name>"` for all ten (lines 43, 48, 63, 70, 89, 112, 134, 164, 188, 219),
>   and each declaration's doc comment names the upstream leg it ports. The upstream names are
>   `crates/workflow/src/workflow_context/options.rs` @ 5aee6c9 — the same names, so the
>   "same name" cell is literally true for these ten.
> - **row 11 — `deferred`.** The tree has NO declaration for `child_versioning_overrides_map_to_command`
>   (the file's own header says so: "10 legs ported BY NAME; `child_versioning_overrides_map_to_command`
>   is deferred"), and this section's "Deferred-with-reason" list names it explicitly
>   ("experimental — the `WorkerDeploymentVersion` type has no analogue (the standing deferral)").
>   The row's own cell already said **DEFERRED**; the column now says it in the parser's vocabulary.
>
> The table's heading ("10 of 11 by name") agrees with the tree: ten `same name` rows, one
> deferred row. Nothing here is inferred.

### The child-workflow legs

| # | their test | ours | notes | status |
|---|---|---|---|---|
| 12 | `workflow_context.rs::child_start_failure_preserves_server_cause` | same name | the 4-cause loop (999 → `Unknown` passthrough); the api-i32 → lang mapping is core's `child_start_fail_cause_to_lang` (M5b-1), so the ctx-level leg loops the LANG causes | matched |
| 13 | the unblocked start future (`start_child_workflow` + `unblock(WorkflowStart(Succeeded))`) | `a recorded child start resolution hands the started handle back` | no command on the resolution path; `Cancelled` start → `a cancelled child start resolution fails the call` | matched |
| 14 | `StartedChildWorkflow::result()` | `await_child_result decodes the child's result` | completed / failed / cancelled / unresolved — 4 legs in one test | matched |
| 15 | `StartedChildWorkflow::cancel` (first-reason-wins — their `custom_token_cancels_command_backed_operations` asserts exactly one cancel with the first reason) | `cancel_child keeps the first reason` | the dedupe list seeds from the run state, rides back through `WorkflowFinish.cancelled_children` | matched |
| 16 | `child_workflows.rs::cancel_child_after_cancel_external_uses_correct_seq` | same name | the seq counters are INDEPENDENT per family (cancel-external seq 1 → child seq stays 1) | matched |
| 17 | `random_is_deterministic_for_supported_numeric_types`'s `uuid4` assertion | `a default child workflow id is deterministic per seed` | two runs, same seed → same v4-shaped id (8-4-4-4-12); the draw precedes the resolution check (replay re-derives) | different |
| 18 | `custom_token_cancels_command_backed_operations` (the child + signal legs — the timer/activity/local-activity legs are stages 1-2) | `an already-cancelled token cancels the child and signal commands at once` | the dated PULL divergence below; the cancel rides the same completion WITH the token's reason | different |

> **2027-01-02 (the M3 marking lane) — the status column, and why these verdicts.**
> The 7 rows of this table were UNMARKED (the last cell was prose). Every verdict rests on
> the TREE — `packages/sdk/command_surface_tests.blood` declares a leg for all seven, and
> each declaration's doc comment names the upstream surface it ports:
>
> - **row 12 `matched`, row 16 `matched`** — ported BY NAME. The upstream names are
>   `crates/workflow/src/workflow_context.rs::child_start_failure_preserves_server_cause`
>   (@4228) and `crates/sdk-core/tests/integ_tests/workflow_tests/child_workflows.rs::cancel_child_after_cancel_external_uses_correct_seq`
>   (@1803); our declarations carry the SAME two names.
> - **rows 13, 14, 15 `matched`** — these rows name an upstream API SURFACE, not an upstream
>   test. The tree's own doc comments carry the mapping ("Their unblocked start future…",
>   "Their `temporalio.workflow.StartedChildWorkflow::result()`…", "Their
>   `temporalio.workflow.StartedChildWorkflow::cancel` — idempotent, FIRST reason wins"), and
>   the upstream surfaces exist (`start_child_workflow` @2748, `StartedChildWorkflow::result`
>   @3881, `StartedChildWorkflow::cancel` @3899). The observables are the same ones upstream
>   asserts: one cancel command carrying the FIRST reason; the four result outcomes.
> - **row 17 `different`** — the DATE DIVERGENCE, not a guess: "the uuid4 draw is two
>   `u64`s" (2027-01-01) — upstream draws ONE `u128` and builds a UUID from it
>   (`workflow_context.rs` @493); the port draws two `u64`s. The determinism property upstream
>   asserts (`first.uuid4() == second.uuid4()`) still holds, but the draw is not the same
>   draw — the same divergence the M7 bookkeeping marked `different` for stage 1's
>   `random()` row.
> - **row 18 `different`** — the dated divergence NAMES this leg: "an ALREADY-CANCELLED token
>   reads as an immediate cancel (the stage-2c PULL divergence's child/signal legs)"
>   (2027-01-01) — and it cites `custom_token_cancels_command_backed_operations'`
>   `child_cancellations[0].reason == "group cancelled"` by name. The SCENARIO differs, not
>   only the mechanism: upstream starts the child with a LIVE token and cancels it AFTER
>   (`token.cancel_with_reason("group cancelled")` at `workflow_context.rs` @4421 — the leg
>   proves a cancel after the start still propagates), while ours cancels the token BEFORE
>   the start and reads it at start/signal time. The observable upstream asserts (exactly
>   ONE `CancelChildWorkflowExecution` carrying the token's reason) is what ours asserts too,
>   but a different scenario is exercised, so the row is `different` — the same call the M7
>   bookkeeping made for the stage-2d rows the PULL divergence names. Upstream's
>   timer/activity/local-activity/nexus halves of the same leg are stages 1-2 and the nexus
>   half is deferred (stage 6's submission boundary); this row names the child + signal
>   halves only.

### The signal / cancel-external legs

| # | their test | ours | notes | status |
|---|---|---|---|---|
| 19 | `signal_workflow`'s target mapping (`SignalWorkflowTarget`) | `signal_workflow maps child and external targets to commands` | `Child` → `ChildWorkflowId`; `External` → `WorkflowExecution(NamespacedWorkflowExecution)`; `run_id.unwrap_or_default()` | matched |
| 20 | `ExternalWorkflowHandle` (`external_workflow` + `signal` / `cancel`) | `an external workflow handle signals and cancels its target` | the handle carries the worker's namespace; the cancel counter is independent of the signal counter | matched |
| 21 | the `register_unblocker(SignalExternal / RequestCancelExternal)` replay re-execution | `recorded signal and cancel-external resolutions answer the calls` | ok + failed legs for both families | matched |
| 22 | `cancelled_operations`' `CancellableID::SignalExternalWorkflow` idempotency | `cancel_signal_workflow is idempotent` | the second call is a no-op | matched |

> **2027-01-02 (the M3 marking lane) — the status column, and why these verdicts.**
> The 4 rows of this table were UNMARKED (the last cell was prose). All four are `matched`,
> and each rests on the TREE plus the upstream source it ports:
>
> - **row 19** — `packages/sdk/command_surface_tests.blood:586` declares
>   `test "signal_workflow maps child and external targets to commands"`, and the upstream
>   mapping it ports is IDENTICAL, not merely similar: upstream's `signal_workflow` builds
>   `SignalWorkflowTarget::Child { workflow_id }` → `Target::ChildWorkflowId` and
>   `External { namespace, workflow_id, run_id }` → `Target::WorkflowExecution(
>   NamespacedWorkflowExecution { .., run_id: run_id.unwrap_or_default() })`
>   (`crates/workflow/src/workflow_context.rs` @1654-1670) — the same `unwrap_or_default()`
>   the row's note names, and the same `SignalWorkflowTarget` enum shape
>   (`workflow_interceptors.rs` @1269).
> - **row 20** — `command_surface_tests.blood:667` declares the leg. The upstream surface
>   carries a namespace too: `pub struct ExternalWorkflowHandle { workflow_id, run_id,
>   namespace, .. }` (@3942) — so the observable (the handle's namespace reaching the
>   target) is the same on both sides.
> - **row 21** — `command_surface_tests.blood:725` declares the leg. The upstream surface is
>   `fn register_unblocker(&self, id: PendingCommandId, unblocker: oneshot::Sender<UnblockEvent>)`
>   (@706); the observable — a recorded resolve job answers the call and NO command rides
>   that execution — is what ours asserts (ok + failed, both families).
> - **row 22** — `command_surface_tests.blood:801` declares the leg. The dated divergence
>   states the SAME observable: "the cancel dedupe lists are full write-backs … `cancel_child`
>   is first-reason-wins; `cancel_signal_workflow(seq)` is idempotent" (2027-01-01). The
>   mechanism differs (upstream's `cancelled_operations.insert` returning false; ours a
>   write-back list), the observable does not.

### The continue-as-new legs (sdk side)

| # | their test | ours | notes | status |
|---|---|---|---|---|
| 23 | `WorkflowContext::continue_as_new` (the `WorkflowTermination::continue_as_new` leg) | `continue_as_new builds the continuation attributes` | the default inherits the run's type; the overrides win | different |
| 24 | the runner's terminal-command arm | `the runner emits a terminal continue-as-new command` | `drive_activation_for`'s `.Err(.ContinueAsNew)` leg — finished + the command rides the completion | different |

> **2027-01-02 (the M3 marking lane) — the status column, and why these verdicts.**
> The 2 rows of this table were UNMARKED (the last cell was prose). Both are `different`,
> and both rest on the DATED DIVERGENCE this section already records:
>
> - **row 23** — "**continue-as-new is a YIELD.**" (2027-01-01): "Their `continue_as_new` always
>   returns `Err(WorkflowTermination::continue_as_new)`; the port folds the termination into
>   `WorkflowYield.ContinueAsNew { attributes }`". The upstream surface is
>   `pub fn continue_as_new(...)` (`crates/workflow/src/workflow_context.rs` @2009) and the
>   divergence names it. The tree declares the leg
>   (`packages/sdk/command_surface_tests.blood:820`, `test "continue_as_new builds the
>   continuation attributes"`), and the row's own doc comment says "the
>   `WorkflowTermination::continue_as_new` leg (always Err)" — the mechanism differs from
>   upstream's, so the row is `different`.
> - **row 24** — the same dated divergence names the PORT side explicitly: "`drive_activation_for`'s
>   arm emits the terminal `ContinueAsNewWorkflowExecution` command + `finished: true`".
>   The tree declares the leg (`command_surface_tests.blood:875`, `test "the runner emits a
>   terminal continue-as-new command"`). Upstream's runner arm is the `wf_completing_with_
>   continue_as_new` integ leg (`crates/sdk-core/tests/integ_tests/workflow_tests/
>   continue_as_new.rs` @165), which asserts the `ContinueAsNewWorkflowExecution` command — the
>   same command, reached through a different mechanism (ours folds the termination into a
>   YIELD; upstream's is a `WorkflowTermination`).

### Fake-sdk + live

| # | their test | ours | notes | status |
|---|---|---|---|---|
| 25 | `child_workflows.rs::single_child_workflow` (the canned core leg) | `fake-sdk: a parent starts a child and gets its result` | the child lifecycle INLINE in the parent's history (their canned shape — including the preamble's second full task; without it both resolves bundle into one activation); the start command must carry the started event's wf id + type (the child machine's determinism check); the completion's RESULT payload is built inline (their `add_child_wf_completed` carries none). 3 activations, all replaying; the run finishing at (3) ends the drive | different |
| 26 | the stage-3 live requirement | `live: a parent workflow starts a child and proves the chain` | `ParentWf` starts `ChildWf` + awaits the result; `run_until_completions(2)`; `get_result(parent)` == `"parent saw child says hi"` — the chain proven end-to-end on the dev server. **The upstream leg IS `child_workflows.rs::child_workflow_happy_path` @88** (a LIVE `CoreWfStarter` leg): the same scenario — a parent starts a child and awaits its result — but a different ASSERTION: upstream's `ChildWf::run` @60 asserts `info.parent().workflow_id() == info.root().workflow_id()` and the leg replays the fetched history with no nondeterminism failure (`fetch_history_and_replay` @1094); the parent returns `()` and **no result value is asserted**. The port asserts the parent's **result payload** carries the child's decoded value and does not assert the identity or the replay | different |

> **2027-01-02 (the M3 marking lane) — the status column, and why these verdicts.**
> The 2 rows of this table were UNMARKED (the last cell was prose). One is marked; one is
> deliberately left for the lane owner:
>
> - **row 25 `different`** — the tree declares the leg (`packages/sdk/command_surface_tests.blood:982`,
>   `test "fake-sdk: a parent starts a child and gets its result"`), but the port is NARROWER
>   than the upstream leg it ports, and the divergence is visible in the upstream source:
>   upstream's `single_child_workflow_until_completion`
>   (`crates/sdk-core/tests/integ_tests/workflow_tests/child_workflows.rs` @1125) is an
>   `#[rstest]` with TWO cases — `case::success(child_workflow_happy_hist())` and
>   `case::failure(child_workflow_fail_hist())` — and it asserts PER-WFT command counts
>   (1 / 0 / 1 commands across the three WFTs). Ours drives ONE path (the success path; the
>   tree has no `Expectation` branch — upstream's `ParentWf::run` branches on the expectation
>   input, @1085) and asserts three replaying activations plus the decoded parent result. The
>   row's own note records the second difference: "the completion's RESULT payload is built
>   inline (their `add_child_wf_completed` carries none)". Same observable, different
>   assertion strategy and a narrower case set — the call the M7 bookkeeping made for stage 1
>   row 2 ("a different assertion strategy, the same observable" → `different`).
> - **row 26 — marked `different` on 2027-01-02 (the lane-owner proxy).** The M3 marking
>   lane left it unmarked on the premise that "there is NO upstream leg behind it". **That
>   premise was wrong**, and it came from searching upstream for the PORT's own result
>   string (`rg "parent saw child says hi"`) instead of for the **scenario**. The upstream
>   leg exists: `crates/sdk-core/tests/integ_tests/workflow_tests/child_workflows.rs::
>   child_workflow_happy_path` @88 — a LIVE `CoreWfStarter` leg whose `HappyParent::run`
>   @77 starts `ChildWf::run` and awaits `started.result()`. The port's leg
>   (`command_surface_tests.blood:1063`) is the same scenario against the dev server.
>   **The assertions differ in kind**, which is why the row is `different` and not
>   `matched`: upstream's `ChildWf::run` @60 asserts the child's `info.parent() ==
>   info.root()` workflow-id identity, and the leg replays the fetched history with
>   `FailOnNondeterminismInterceptor` (no nondeterminism failure); upstream's parent
>   returns `()` and asserts **no result value**. The port asserts the parent's **result
>   payload** carries the child's decoded value (`"parent saw child says hi"`) and asserts
>   neither the identity nor the replay. **The "port-only LIVE requirement" framing is
>   withdrawn**; the row now carries a verdict that rests on a test-body comparison, not
>   on an inference. See [docs/COUNTS.md](COUNTS.md) §"Appendix — the M3 marking lane's
>   rows needing lane-owner confirmation — RESOLVED 2027-01-02".

### Divergences

- 2027-01-01 — **continue-as-new is a YIELD.** Their `continue_as_new` always returns
  `Err(WorkflowTermination::continue_as_new)`; the port folds the termination into
  `WorkflowYield.ContinueAsNew { attributes }` and `drive_activation_for`'s arm emits the terminal
  `ContinueAsNewWorkflowExecution` command + `finished: true`. The handler surfaces
  (signals/queries/updates validators) carry the exhaustiveness arm.
- 2027-01-01 — **an ALREADY-CANCELLED token reads as an immediate cancel (the stage-2c PULL
  divergence's child/signal legs).** Their token PUSHES the cancel through the registered
  unblocker when it fires; the port reads the token at start/signal time — a cancelled token emits
  the `CancelChildWorkflowExecution` / `CancelSignalWorkflow` command on the SAME completion,
  carrying the token's reason (`custom_token_cancels_command_backed_operations`'
  `child_cancellations[0].reason == "group cancelled"` — the pull chain's first cancelled cell's
  reason; the root-cancellation leg reads `ctx.cancel_reason`). The start-failure error shape
  follows: `ChildWorkflowStartError { Pending, StartFailed, Cancelled }` — `Pending` folds their
  unresolved future into the house yield convention.
- 2027-01-01 — **the child result with no payload records an empty payload**
  (`Completed { encoding: "", data: [] }`) — the decode then fails like any type mismatch. Their
  `Completed(Success { result: None })` has the same shape.
- 2027-01-01 — **the uuid4 draw is two `u64`s** (`std.rand` — the stage-1 algorithm divergence's
  seed is the run's `randomness_seed`, so the id is replay-deterministic). The hyphenated
  8-4-4-4-12 shape is asserted by the determinism leg.
- 2027-01-01 — **`ActivityOptions.into_command` leaves an EMPTY task queue** (their
  `unwrap_or_default`); the port's `execute_activity` fills the parent's task queue instead (the
  server rejects an empty queue name), so the options leg asserts the timeout + cancellation
  mapping only.
- 2027-01-01 — **the cancel dedupe lists are full write-backs** (mirroring stage 2d's
  `cancelled_timers`): the ctx lists seed from the run state, the execution appends,
  `WorkflowFinish.cancelled_children` / `.cancelled_signals` carry back, and
  `drive_activation_for` merges with dedupe. `cancel_child` is first-reason-wins;
  `cancel_signal_workflow(seq)` is idempotent.
- 2027-01-01 — **the namespace stamps at the worker boundary.** The activation carries no
  namespace: `handle_workflow` stamps `WorkflowRunState.r#namespace` from
  `core.config.r#namespace`; `workflow_context_from` copies it to `ctx.r#namespace`; the
  `ExternalWorkflowHandle` carries it.
- 2027-01-01 — **`default()` companion fns instead of `Default`.** Blood has no trait `Default`
  for user enums; each defaulted enum carries `X.default()` (ActivityCancellationType →
  TryCancel, ChildWorkflowCancellationType → WaitCancellationCompleted, ParentClosePolicy →
  Unspecified, WorkflowIdReusePolicy → Unspecified, VersioningIntent → Unspecified) plus
  `ChildWorkflowOptions.default()` / `ContinueAsNewOptions.default()` / `LocalActivityOptions.default()`.

### Deferred-with-reason

- **`child_versioning_overrides_map_to_command`** (options.rs leg 11): experimental — the
  `WorkerDeploymentVersion` type has no analogue (the standing deferral).
- **`ChildWorkflowOptions.search_attributes` / `priority` / `versioning_override` /
  `event_groups`**: no oracle leg reads them (RE-VERIFIED 2027-01-02 by the tail lane: no
  `.search_attributes` on a `ChildWorkflowOptions` anywhere in `crates/` — the deferral HOLDS);
  the versioning override rides the standing deferral.
- **`ContinueAsNewOptions.memo` / `search_attributes` / `initial_versioning_behavior` /
  `event_groups`**: LANDED at the PROTO level in stage 6 — the `options.blood` fields +
  `into_request`'s mapping, the core's `wm_augment_continue_as_new` inheritance
  (`Some(empty)` PRESERVES the empty override) + the `continue_as_new_legs_tests.blood` legs.
  The earlier text ("the options legs don't") was STALE — re-verified 2027-01-02 by the tail
  lane against `continue_as_new.rs`'s legs. Their typed `MemoValues` / `SearchAttributes`
  wrappers stay deferred (the common package's typed keys are unported).
- **`SignalWorkflowOptions.summary`** + the `event_groups` fields everywhere: no oracle leg reads
  them.
- **`LocalActivityOptions` beyond the marker option** (`attempt`, `original_schedule_time`,
  `timer_backoff_threshold`, `summary`, the timeouts beyond `schedule_to_close_timeout`): the lang
  `execute_local_activity` surface is a later stage; the OPTIONS mapping lands now so the command
  mapping is honest.
- **`ActivityOptions.cancellation_token` / `summary` / `priority` / `event_groups`**: no oracle
  leg reads them (the token's timer/activity legs are stages 1-2).
- **`child_and_nexus_tokens_remain_active_after_start`** (their experimental mod): rides stage 6's
  nexus surface.
- **The outbound workflow interceptors** (stage 5's handoff): the command surface is the surface
  they wrap — still stage 5.

### The apply_jobs skip list after this stage

`ResolveChildWorkflowExecutionStart`, `ResolveChildWorkflowExecution`,
`ResolveSignalExternalWorkflow`, `ResolveRequestCancelExternalWorkflow` are all dispatched. The
remaining skipped job kinds: **the NEXUS resolves (`ResolveNexusOperationStart` /
`ResolveNexusOperation`) — they stay until stage 6** (the nexus context side).

### Stage 6/7 handoff notes

- **Stage 6 (nexus + event groups)** inherits: the external-handle pattern for nexus operations
  (the handle carries the namespace — `nexus_operation` targets follow the same shape); the
  resolve-job → named-handler → outcome pattern (`apply_jobs`' four stage-3 arms are the
  templates for the two nexus resolves); the PULL token model (a nexus operation's
  `cancellation_token` reads the same chain); the deferred options surface (`versioning_override`
  + `WorkerDeploymentVersion` — the nexus options ride together).
- **Stage 7 (the `packages/workflow` migration)** moves: the whole `WorkflowContext` + the
  stage-3 records (`ChildWorkflowRef`, `StartedChildWorkflow`, `ResolvedChildStart`,
  `ChildStartStatus`, `ResolvedChild`, `ChildResultOutcome`, `ResolvedSignalExternal`,
  `ResolvedCancelExternal`, `SignalWorkflowTarget`, `ExternalWorkflowHandle`) + the three error
  enums + the options types — all in `packages/sdk/workflows.blood` (+ the new
  `command_surface_tests.blood` follows the types). The `WorkflowYield.ContinueAsNew` variant
  (`error.blood`) rides the executor side, not the context.
## Proto status-details closure (2027-01-01, `packages/protos` + `packages/client`, branch `feat/proto-status-details`)

`google/rpc/status.proto` and `temporal/api/errordetails/v1/message.proto` were already vendored
(sdk-rust include roots). They were excluded from `tools/closure.txt`, so `bproto` never emitted
them. Adding the two paths and regenerating with the pinned `bproto` is the whole codegen change.
`BPROTO=… packages/protos/tools/generate.sh --check` is byte-identical.

Wired: `WorkflowUpdateWithStartError` + `from_status` (the four `errors.rs` tests, by name),
`WorkflowStartError.AlreadyStarted.run_id` from `WorkflowExecutionAlreadyStartedFailure`, and the
update-with-start acceptance loop on the existing `ExecuteMultiOperation` RPC.

### Still deferred

| their test | blocker |
|---|---|
| `update_with_start_builds_multi_operation_request` pinned / auto_upgrade / one_time | `VersioningOverride` is not on `WorkflowStartOptions` (standing deferral; the unset case is ported under the same name) |
| `update_with_start_interceptor_can_mutate_args` | no `ClientInterceptor` chain |

- 2027-01-01 — **`UpdateWithStartCall` groups the method arguments.** Their
  `start_update_with_start_workflow` takes the workflow, both inputs, options, and a wait stage
  as separate parameters. The call struct keeps the swappable-`str` lint off the new entry. The
  wait stage stays a parameter so `execute_update_with_start_workflow` can force `Completed`.

## Worker heartbeat loop (2027-01-01, `packages/core` + `packages/client`, branch `feat/worker-heartbeat`)

The L0-g deferral of `worker/heartbeat.rs`. Verified against their source: the loop is
**not** deployment-gated. `SharedNamespaceWorker::new` describes the namespace and returns
only when `worker_heartbeats` is not advertised, describe fails, `RecordWorkerHeartbeat`
answers `Unimplemented`, or the last worker unregisters. A deployment version is a field
on the payload (`WorkerConfig::computed_deployment_version`), not a gate. `RecordWorkerHeartbeat`
was not in our client; it is now, with their `proxier!` tag (`namespaced_request!` only,
30s deadline, not `IsUserLongPoll`).

| file | their source |
|---|---|
| `packages/client/worker_heartbeat_rpc.blood` | `grpc.rs` `proxier!` entry `record_worker_heartbeat` |
| `packages/client/worker_heartbeat_rpc_tests.blood` | the tag: not `IsUserLongPoll` |
| `packages/core/worker_client.blood` | `WorkerClient::record_worker_heartbeat` (`resource_id = worker:{grouping_key}`) |
| `packages/core/worker_heartbeat.blood` | `SharedNamespaceWorker` + `tick_heartbeat` + `computed_deployment_version` + `worker_control_task_queue` |
| `packages/core/worker_heartbeat_tests.blood` | `heartbeat.rs` `mod tests`, by name where the machinery exists |

### Parity — `heartbeat.rs` `mod tests`

| their test | the port | status |
|---|---|---|
| `heartbeat_only_includes_started_workers` | same name | matched |
| `worker_heartbeat_basic` | same name | different (host/pid are the slot snapshot, not `gethostname` / `process::id`; no in-memory meter fields; environment is a presence flag, not `environment::detect`) |
| `heartbeat_reports_auto_enroll_after_worker_starts` | — | deferred (their `activity_poller_info` is filled only when an in-memory meter exists; we have no meter) |
| `worker_commands_not_polled_when_capability_disabled` | same name | matched (control queue stays disabled; no `PollNexusTaskQueue`) |
| `worker_command_cancel_activity` | — | deferred (nexus command poller; `WorkerConfig.validate` still rejects `enable_nexus`) |

Extra pins, not in their `mod tests`: `worker_heartbeat_cadence_follows_the_interval` (Clock.Test: inside the interval does not send, the boundary does), `heartbeat_deployment_version_follows_build_id` (their `None { build_id }` arm), `worker_heartbeat_does_not_start_without_the_capability`, `worker_heartbeat_stops_on_unimplemented`, `heartbeat_interval_must_be_between_1s_and_60s` (their `RuntimeOptionsBuilder::build`, 1s..=60s; the loop itself does not enforce it, matching `SharedNamespaceWorker::new`).

`worker_heartbeat_tests.rs` (9 integ legs) stays blocked: it needs a live worker that heartbeats on its own, plus `ListWorkers` / metrics exporters. Not this slice.

### Divergences

- 2027-01-01 — **The loop is a pump, not a spawned task.** Their `tokio::spawn` + `tokio::time::interval` is `SharedNamespaceWorker.pump` on `std.sys.Clock`. The first pump describes and ticks immediately (their interval's first tick). A pump inside the interval is a no-op. One pump fires one tick, even if the clock jumped several intervals. Same precedent as the activity heartbeat manager.
- 2027-01-01 — **Not wired into `Worker.poll`.** Their loop is owned by the client worker set, not by each poll. `Worker` still does not start it. A caller registers slots and pumps. Existing poll paths do not send `RecordWorkerHeartbeat`, so the 849 suite does not grow an RPC.
- 2027-01-01 — **`WorkerDeploymentBased` is still absent.** `computed_deployment_version` implements their `None { build_id }` arm only: a non-empty build id is a version with an empty deployment name; an empty build id is `None`. A deployment name never appears until that variant lands. The loop still runs without it.
- 2027-01-01 — **Nexus worker-command polling is not started.** When `worker_commands` is advertised, their spawn builds a nexus-only worker on `temporal-sys/worker-commands/{namespace}/{grouping_key}`. We record the capability and leave `worker_control_task_queue_enabled` false. `worker_control_task_queue` is ported so the name is ready.
- 2027-01-01 — **No in-memory heartbeat metrics.** Slot info, poller info, sticky-cache counters, cpu/mem, plugins, and drivers stay unset. `environment` is a one-shot presence flag cleared on the first successful send (their success callback), not `environment::detect()`.
- 2027-01-01 — **Host name and process id are caller-supplied.** No `gethostname` in std. The slot carries the snapshot the payload copies. Grouping key lives on the shared loop, not on `Connection` (their `worker_grouping_key()`).
- 2027-01-01 — **`RecordWorkerHeartbeat` is RPC 28 of 123.** The surface pins moved from 27/96 missing to 28/95 missing.

## Schedule fired by a mini worker (2027-01-01, `packages/core`, branch `feat/worker-heartbeat`)

Closes the schedules-ledger item "worker execution of a fired schedule".

Verified against the dev server, not guessed: a schedule action is started by the **server**.
`ScheduleHandle.trigger` on a paused schedule records `action_count >= 1` and a running
workflow within tens of milliseconds. There is no worker-side schedule executor. The
remaining work is an ordinary workflow poll on the action's task queue.

`packages/core/schedule_worker_live_tests.blood` — `live: a triggered paused schedule is
executed by a mini worker`. Unique ids, no sleeps. Describe retries until the server lists
the fired run, the hello-world mini worker completes that WFT with
`CompleteWorkflowExecution`, history is
`WorkflowExecutionStarted, WorkflowTaskScheduled, WorkflowTaskStarted, WorkflowTaskCompleted, WorkflowExecutionCompleted`,
then the schedule is deleted.

Live, `TEMPORAL_LIVE=1`, 127.0.0.1:7233, twice:
`blood-sched-fire-4907bd6a-083c-48a6-a6e1-738129c33a6f` and
`blood-sched-fire-088412c8-40c6-4e29-a741-4c61cc3e0780`. Offline the leg skips.

- 2027-01-01 — **The server appends `-{nominal time}` to the action's workflow id.** Their
  default does not set `keep_original_workflow_id`. The fired id is
  `configured-{rfc3339}`, not the configured id. The test matches that prefix. Not a missing
  executor.
- 2027-01-01 — **Still not ported from `schedule_tests.rs`:** the calendar / list / input integ
  legs. They do not need a worker. External payload store, interceptor hook counts, `XorCodec`,
  `MultiArgs2`, typed search attributes, and conflict-token retry stay as the schedules ledger
  left them.

## Client worker registry + eager activities (2027-01-01, `packages/client` + `packages/core`, branch `feat/worker-registry`)

Their eager path is two machines, not one.

`ClientWorkerSet` (`crates/client/src/worker.rs`) is a multi-worker registry on the client,
keyed by namespace + task queue. `StartWorkflowExecution`'s proxier closure reserves a
workflow-task slot, attaches `eager_worker_deployment_options`, and clears
`request_eager_execution` when no slot is free. The response's `eager_workflow_task` is
`schedule_wft`'d onto that slot. A missing worker set leaves the flag alone.

Eager *activities* are not that registry. `Workflows::reserve_activity_slots_for_outgoing_commands`
turns `request_eager_execution` off on schedule commands unless the activity is on this
worker's queue, under `max_eager_activity_reservations_per_workflow_task` (default 3), and an
activity slot was reserved. The handle is absent when remote activities are off or
`max_task_queue_activities_per_second > 0`. `RespondWorkflowTaskCompletedResponse.activity_tasks`
is zipped with those permits and pushed on `eager_activities_tx` — a channel into the activity
poller, not a poll RPC. Start responses do not carry activity tasks.

This port's workers are not registered on the client. `Worker.new` consumes a `Client` value;
core `Worker` is configuration. There is no multi-worker-per-client map. **Superseded
2027-01-01** (branch `feat/multi-worker-registry`) — the map landed as a
registration-ordered `Vec<ClientWorkerEntry>` and the worker-side edge is
`temporalio.core.Worker.register_on`; see §"Client worker registry — multi-worker".

- 2027-01-01 — **`ClientWorkerSet` holds one worker.** **Superseded 2027-01-01** — the
  multi-worker map landed; see §"Client worker registry — multi-worker". Still true: the set
  is a `Shared` the caller passes to `Client.start_workflow_execution_with_workers`. It is
  not a field of `Client`: Blood has no `Drop`, and a `Shared` on every client would leak in
  the existing tests. `Client.start_workflow` stays the no-worker-set path (flag unchanged).
- 2027-01-01 — **eager activities are installed explicitly.** `install_eager_activities` is
  their `at_task_mgr.and_then` (remote activities on, task-queue rate not positive, cap > 0).
  Until that call, the stream has no handle and clears `request_eager_execution`, which is
  what their code does when the handle is `None`. Completions stash returned activity tasks;
  `Worker.poll_activity_task` issues them before the next poll RPC. The rate-limit check
  their `reserve_slot` TODO names is still open. SDK `Worker.run` does not call install yet.

### Parity

| their test | ours | status |
|---|---|---|
| `eager_reservations_attach_deployment_options` (no worker set) | `client_lib_tests.blood` same name | matched (unchanged) |
| the same, with a worker set (both versioning modes) | `worker_registry_tests.blood::eager_reservations_attach_deployment_options_when_a_worker_is_registered` | matched |
| no slot clears the flag | `eager_reservations_clear_the_flag_when_the_worker_has_no_slot` | matched |
| `connection_eager_start_dispatches_wft` | `connection_eager_start_dispatches_wft_to_the_registered_worker` | matched (dispatch is a vec on the worker, not a trait object) |
| `no_eager_activities_requested_when_worker_options_disable_it` | same name, both rstest reasons | matched |
| `activity_tasks_from_completion_are_delivered` | same name | matched (cap 2, different queue cleared, two tasks polled without an activity poll) |

**Closed 2027-01-01** — the multi-worker set landed (branch `feat/multi-worker-registry`):
the ~21 `worker.rs` legs are ported by name (their 18 `mod tests` + the grpc closures), the
SDK auto-registration is `Worker.register_on`; the production shuffle order is the one dated
divergence left. See §"Client worker registry — multi-worker".

## Client worker registry — multi-worker (2027-01-01, `packages/client` + `packages/core` + `packages/sdk`, branch `feat/multi-worker-registry`)

The structural reduction the single-worker set left: PR #70's `ClientWorkerSet` holds one
worker; their set (`crates/client/src/worker.rs` @ `5aee6c9`) is a multi-worker map. This
lane ports the map, the registration lifecycle, and the N-worker eager-start selection.

**Map shape.** Their set is `slot_providers: HashMap<SlotKey, Vec<RegisteredWorkerInfo>>`
(the SlotKey is namespace + task queue) + `all_workers: HashMap<Uuid, Arc<dyn ClientWorker>>`
+ a per-namespace `shared_worker` for heartbeat callbacks. This port keeps the same data as
ONE registration-ordered `Vec<ClientWorkerEntry>`: each entry carries its own SlotKey
(namespace, task queue) and an `in_slot_providers` flag — that flag IS the two-map split:
`unregister_slot_provider` clears it (their `slot_providers` bucket), `finalize_unregister`
removes the entry (their `all_workers` map). Vec order is their
`worker_ids_in_selection_order`'s `cfg!(test)` arm (registration order).
`ClientWorkerSet.registered` reads the bucket, `registered_entries` the full map.

**Selection / dispatch.** `try_reserve_wft_slot` walks the SlotKey's workers in registration
order; the first workflow worker with `wft_slots > 0` wins, and the reservation carries that
worker's instance key + deployment options (their `Box<dyn Slot>` becomes the key — the
registry identifies the worker, `finish_start` dispatches the response's
`eager_workflow_task` back to the reserver; a `schedule_wft` error is warn-only and the slot
comes back, as does the slot when the response carries no eager task).

**Lifecycle.** Their `Worker::new` registers on `client.workers()` at construction;
`initiate_shutdown` unregisters the slot provider first ("First, disable Eager Workflow
Start"); `finalize_shutdown` — which takes `self` — removes the entry. This port: core
`Worker` gains an optional `ClientWorkerSet` handle; `Worker.register_on` registers at
construction (the sdk `Worker.new` calls it when `WorkerOptions.client_worker_set` is set,
and `WorkerCreateError.Initialization` carries the failure — their `anyhow` string); the two
deregistration steps land in `Worker.initiate_shutdown` / `Worker.finalize_shutdown` (errors
swallowed like their `let _res`); the sdk `run_for` ends with `finalize_shutdown`, their
`run_until`'s tail. The handle is linear, so `Worker` is linear: `Worker.release` consumes
one, `Worker.described` absorbs the validate + with-capabilities rebind pattern the live
legs used (the inline `validate?` leaked the worker on its failure path), and the mock
holders' release functions consume the held worker.

- 2027-01-01 — **Selection order is registration order, always.** Their
  `worker_ids_in_selection_order` returns registration order in a test build and a shuffle in
  production; this port is always registration-ordered, so the retry legs are deterministic
  exactly where their `cfg!(test)` arm is. The production shuffle is deferred — it only
  reorders which same-queue worker answers an eager reservation.
- 2027-01-01 — **`NamespaceDescriptionSource` entries live until the set is released, and
  the fetch is synchronous.** Their `Weak` refs let a per-namespace source die with the last
  worker; this port's entries live until the last `ClientWorkerSet.release`. Their async
  concurrent fetch (`tokio::join!` + a call counter) becomes a distinguishable-fetch trick:
  the fetch-runs-once observable holds (a resolved cell never re-fetches), the concurrency
  does not.
- 2027-01-01 — **`heartbeat_enabled` is false from worker registration.** Their heartbeat
  manager exists only when the runtime supplies a heartbeat interval; this port's `Runtime`
  defers that (their `WorkerHeartbeatOptions`). The registry's heartbeat half is data —
  `HeartbeatNamespace` (namespace + the callback `keys`) + the `register_mock_shared_worker`
  seam their direct-map-insert test needs — and the concrete loop is
  `temporalio.core.SharedNamespaceWorker`, which lives behind the dependency edge (core deps
  on client).
- 2027-01-01 — **The deployment build id is read off `WorkerVersioningStrategy::None { build_id }`.**
  Their `deployment_options()` is `Some` only for `WorkerDeploymentBased`, which core does not
  have yet; a build id still disambiguates same-queue workers (their overlap rule keys on it).
- 2027-01-01 — **`wft_slots` is derived sdk-side.** Their `SlotProvider` wraps the worker's
  WFT permit dealer; the sdk `Worker.new` already computes `max_wft` (tuner →
  max_outstanding → `DEFAULT_WORKFLOW_SLOTS` = 2) and core cannot see that constant, so the
  registration reads the same sources — and `register_on` repeats the default in core for
  direct core use.
- 2027-01-01 — **`skip_client_worker_set_check` is honored** (supersedes the heartbeat
  section's divergence): a skipped second worker on the same queue is admitted — their
  replay-worker coexistence.
- 2027-01-01 — **Two workers need distinct instance keys in tests.** Their `all_workers` is a
  `HashMap` keyed by a random `Uuid`; `Worker.new` mints the key with `new_uuid_v4`, so a
  `Random.Fixed` test mints the same key twice and dispatch-by-key hits the first entry. The
  two-worker dispatch leg runs `Random.Live`.

### Parity

Their 18 `worker.rs` `mod tests` legs, by name (`packages/client/worker_registry_tests.blood`
+ `packages/core/worker_set_lifecycle_tests.blood`):

| their test | ours | status |
|---|---|---|
| `namespace_description_source_resolves_once` | `namespace_description_source_resolves_once` | matched (sequential distinguishable fetch — the concurrency divergence above) |
| `namespace_description_source_resolves_unimplemented_as_default` | same name | matched |
| `namespace_description_sources_are_scoped_by_namespace` | same name | matched (their `Arc::ptr_eq`, observably: the cell stays resolved) |
| `reserve_wft_slot_retries_another_worker_when_first_has_no_slot` | same name | matched |
| `reserve_wft_slot_retries_respects_slot_boundary` | same name | matched |
| `registry_keeps_one_provider_per_namespace` | same name | matched |
| `worker_control_task_queue_enabled_reflects_shared_worker` | same name | matched |
| `duplicate_namespace_task_queue_registration_fails` | same name | matched |
| `duplicate_namespace_with_different_build_ids_succeeds` | same name | matched |
| `multiple_workers_same_namespace_share_heartbeat_manager` | same name | matched |
| `different_namespaces_get_separate_heartbeat_managers` | same name | matched |
| `unregister_heartbeat_workers_cleans_up_shared_worker_when_last_removed` | same name | matched |
| `workflow_and_activity_only_workers_coexist` | same name | matched |
| `overlapping_capabilities_rejected` | same name | matched |
| `wft_slot_reservation_ignores_non_workflow_workers` | same name | matched |
| `worker_invalid_type_config_rejected` (2 cases) | `register_rejects_a_worker_with_no_capability` + `register_rejects_local_activities_without_workflows` | matched (split by variant — their one fn, two bail strings) |
| `unregister_with_multiple_workers` | same name | matched |
| `worker_unregister_order` | same name | matched |
| their `Worker::new` registration + the shutdown deregister (spread over `sdk-core`'s `mod.rs`, no single test) | `worker_registers_on_the_set_and_deregisters_on_shutdown` + `register_on_derives_the_registration_from_the_worker_config` + `register_on_rejects_an_overlapping_second_worker_unless_skipped` | matched |
| `connection_eager_start_dispatches_wft` (grpc.rs) at two workers | `two_registered_workers_eager_start_dispatches_to_the_reserving_worker` | matched |
| two workers on one queue, live | `live: two workers registered on one task queue coexist and eager-start round-trips` | matched |

## envconfig (2027-01-01, `packages/client`, branch `feat/envconfig`)

Shipped: the profile loader and the `ClientOptions::load_from_config` conversion.
Oracle: temporalio/sdk-rust `crates/common/src/envconfig.rs` + `crates/client/src/envconfig.rs`
@ `5aee6c9`. `blood check` clean, `blood lint` 3 (baseline, 0 new), **910 passed / 44 skipped /
0 failed** (was 873 passed on `b6bb293`; +37). Examples were not switched.

| file | their source |
|---|---|
| `packages/client/envconfig.blood` | `crates/common/src/envconfig.rs` (loader) + `crates/client/src/envconfig.rs` (conversion) |
| `packages/client/envconfig_tests.blood` | their client `mod tests` (13 names; rstest cases unrolled) + their common `mod tests` (24 names) |
| `packages/client/connection.blood` | additive `TlsOptions` / `ClientTlsOptions` / `ConnectionOptions.tls_options` (applied at channel open for the expressible half; see POLISH #8) |

### Substrate mapping

| theirs | ours |
|---|---|
| `temporalio_common::envconfig` + client re-exports | `temporalio.client` (this lane owns `packages/client` only; a later split can move the loader) |
| `std::env` / `HashMap` override | `std.sys.Env` when the override map is `.None`; the map otherwise. Tests use `Env.Fixed` or the map |
| `std::fs` | `std.sys.Fs` |
| `dirs::config_dir()` | macOS: `$HOME/Library/Application Support` (their `dirs` path). Linux/Windows: `std.sys.config_dir` (XDG / APPDATA), which is what `dirs` uses there |
| `toml` crate + serde deny-unknown | `toml.parse` + a key walk. Strict errors include the unknown key name |
| `ClientConfigExtension` (`experimental`, trait object → `ErasedClientPlugin`) | not ported. `ext` tables are carried as `Map<str, toml.Value>`. Plugin registration stays deferred with `ClientPlugin` |
| `ClientOptions::load_from_config` → `Client::connect` | returns `(ConnectionOptions, ClientOptions)`. Caller passes the first to `Transport.Live` and the second to `Client.connect_live`. `connect_live`'s signature is unchanged |

### TLS fields (POLISH #8 — updated 2027-01-01, `feat/gap-fixes-6`)

Consumed at channel open (`Connection.channel_config` → `grpc.ChannelConfig.tls_url`):

- `ConnectionOptions.tls_options.server_root_ca_cert` — PEM trust store; absent → system roots
- `ConnectionOptions.tls_options.domain` — consumed when it equals the connect host; refused when it differs (no separate SNI)

Refused at channel open (Blood grpc has no slot; connecting without them would be a silent miss):

- `ConnectionOptions.tls_options.client_tls_options.client_cert`
- `ConnectionOptions.tls_options.client_tls_options.client_private_key`

Still dropped, matching their `build_tls_options` (and not expressible: `tls_url` always verifies `url.host`):

- `ClientConfigTLS.disable_host_verification` — not copied onto `TlsOptions`
- `ClientConfigCodec.endpoint` / `.auth` — on the profile only. Their `TryFrom` ignores `codec` the same way

Live: the target string (a missing scheme becomes `https` when TLS will be enabled, else `http`),
`api_key` (already the authorization header), `grpc_meta` → `headers`, and the namespace.

### Env race

`blood test` workers are parallel (`BLOOD_JOBS`, default from RAM). Process-global set/unset
would race. This slice never mutates the process env: overrides are a `Map`, and the
system-env leg provides `std.sys.Env.Fixed`. No race observed.

### File fixtures

Their tests write `temporal.toml` / certs with `tempfile::TempDir`. Ours use
`std.test.TempDir` (real `std.sys.Fs` under `Host`), not the walk-up reader — these tests
create files, they do not search for a vendored one.

### Parity — client `mod tests` (the ~19 block; 13 names, rstest cases inside the name)

| their test | ours | status |
|---|---|---|
| `address_parsing` (5 cases) | `address_parsing` | matched |
| `invalid_address_errors` | same | matched |
| `empty_profile_defaults` | same | different (their `headers: Option` is our empty `Vec`; tls/api_key `None` matched) |
| `namespace_override` | same | matched |
| `grpc_metadata_passthrough` | same | matched |
| `api_key_populates_field` | same | matched |
| `tls_enablement` (7 cases) | same | matched (on the carried field; connect does not apply it) |
| `data_source_certs` | same | matched (carried bytes) |
| `path_source_certs` | same | matched |
| `server_ca_cert` | same | matched (carried) |
| `server_name_sni` | same | matched (carried `domain`) |
| `partial_tls_errors` (2 cases) | same | matched |
| `load_from_config_from_toml` | same | matched |

The common `mod tests` (24, including `test_load_client_config_profile_with_env_overrides`,
the path/data conflict texts, strict unknown keys, and `test_profile_not_found`) are ported
under the same names. `test_load_client_config_profile_from_system_env` is the `Env.Fixed`
leg, not their cargo subprocess. The experimental `extensions` submodule (plugin trait
objects) is not ported.

### Divergences

- 2027-01-01 — **loader lives in `temporalio.client`, not `temporalio.common`.** Ownership of
  this lane is `packages/client`. Upstream's client module already re-exports the types callers
  use. A later common split can move the file without changing names.
- 2027-01-01 — **`namespace` field is `r#namespace`.** `namespace` is a keyword (same escape as
  `ClientOptions` and the protos). TOML key stays `namespace`.
- 2027-01-01 — **`load_from_config_with_env` is public.** Theirs is a private test seam. Sibling
  test files cannot see a file-private item, and callers need the map injection.
- 2027-01-01 — **no `ClientConfigExtension`.** Experimental, and it returns `ErasedClientPlugin`,
  which this port does not have. `ext` tables are still parsed and left untouched by env overrides.
- 2027-01-01 — **TLS material is inert** (list above). The scheme written into `target` is not.
## The deferred-ledger harvest — the module-level stragglers (2027-01-01, `packages/core`, branch `feat/m3-hard-harvest`)

The ledgers name the legs a lane had a USE for. The module-level stragglers — the legs in the
reference's `core_tests/mod.rs` and the `workflow_tasks.rs` names no lane ever listed — were
never on any lane's list, so they were never ported, even though the machinery they need has
since landed. This pass sweeps them: each leg was CHECKED in the tree with `rg` before porting
(and before deferring).

New files:

| file | legs | oracle |
|---|---|---|
| `packages/core/core_tests_module_legs.blood` (new) | 3 | their `crates/sdk-core/src/core_tests/mod.rs` — the module-level worker tests that are NOT in any per-feature file |
| `packages/core/core_workflow_tasks_ledger_tests.blood` (new) | 4 | their `crates/sdk-core/src/core_tests/workflow_tasks.rs` — the stragglers the lanes never named |

| leg | their oracle | status |
|---|---|---|
| `ignores_workflow_options_updated_event` | `core_tests/mod.rs` | matched — a `worker_may_ignore` `WorkflowExecutionOptionsUpdated` event does not stop the workflow from starting (the port's ignorable-event machinery, `workflow_machines.blood`'s `is_ignorable`) |
| `after_shutdown_server_is_not_polled` | `core_tests/mod.rs` | matched — after the shutdown the workflow poll answers `PollError.ShutDown` rather than asking the server again |
| `shutdown_interrupts_both_polls` | `core_tests/mod.rs` | matched — the shutdown interrupts the workflow poll AND the activity poll (both answer `ShutDown`) |
| `autocompletes_wft_no_work` | `core_tests/workflow_tasks.rs` | matched — a workflow task with nothing to do is AUTOCOMPLETED by the worker; no activation reaches lang and the poll ends in `ShutDown` |
| `a_nondeterminism_failure_in_a_later_activation_of_a_live_task_keeps_its_commands` | `core_tests/workflow_tasks.rs` | matched — the LIVE sibling of the port's replayed-task leg: exactly ONE completion reaches the server, carrying the live task's `StartTimer` FOLLOWED BY the `FailWorkflowExecution` with lang's error ("changed") — the live task's commands are KEPT |
| `fetching_to_continue_replay_works` | `core_tests/workflow_tasks.rs` | matched — a replay that runs out of history FETCHES the next page and CONTINUES: the signal (then the timer fire) reaches lang instead of the run stalling |
| `paginated_replay_runs_cancellation_activation_before_advancing` | `core_tests/workflow_tasks.rs` | matched — a PAGINATED replay (two pages) carries an activity cancellation: the "cancel" signal's workflow task arrives, and the cancellation's `ResolveActivity` activation runs BEFORE the replay advances past it |

**Pull-harness adaptations.** Their tests drive a tokio stream and interleave a poll with a
completion via `tokio::join!`; the port's mock poller hands out the next task whose run has no
outstanding task, and the `wt_drive` driver in `core_tests_workflow_tasks.blood` walks the
(expectation, reply) list. Names and the asserted observables are kept; the step order is
adapted.

### Still deferred — with the CURRENT blocker

Each was checked in the tree (`rg`) on this branch; the blocker is what is missing NOW, not what
was missing when the ledger was written.

| their leg | current blocker (2027-01-01) |
|---|---|
| `core_tests/mod.rs`'s `ignores_workflow_options_updated_event`'s sibling — none | — (landed) |
| `core_tests/workflow_tasks.rs::continue_as_new_preserves_some_values` | ~~the ContinueAsNew machine is on the Lane 8 branch (`c537734`), NOT in `origin/main` — the port's workflow machines still answer "Workflow command not yet supported by the M5b-2a-2 machines" for `ContinueAsNewWorkflowExecution`~~ → **BOOKED** `matched` — the leg is ported BY NAME (`packages/core/continue_as_new_legs_tests.blood::continue_as_new_preserves_some_values`); the blocker was stale (the ContinueAsNew machine landed). See "Parity — the 21 legs the blocker tables never counted" |
| `core_tests/workflow_tasks.rs::jobless_replay_autocompletions_resume_in_fetch_completion_order`, `jobless_replay_fetch_does_not_hold_other_runs_activations`, `paginated_replay_forced_failure_does_not_request_history` | the replay worker's PAGE-FETCH interaction — the port fetches every page eagerly (the `WorkflowHistory` divergence), so the "fetch in the middle of a replay, at a specific page, with a GATED second page" seam the three legs need does not exist. (`fetching_to_continue_replay_works` and `paginated_replay_runs_cancellation_activation_before_advancing` DID port: their fetches are the whole remaining history, which the eager fetch covers — the two-page scripted reply cycles through the `Script`'s steps.) |
| `core_tests/workflow_tasks.rs::payloads_too_large_doesnt_spam_task_fails`, `grpc_message_too_large_doesnt_spam_task_fails` | ✓ **LANDED** (`feat/gap-fixes-4`) — `gap_wft_limits_tests.blood`. The completion path reports the size rejection once (`report_wft_failure`'s attempt > 1 drop) then evicts. Their status-source downcast is the `[TMPRL1103]` message (`WorkerRpcError.from_call`); the meter count of 5 is deferred with workflow-task metrics |
| LA `payloads_too_large` sibling | ✓ **DISSOLVED** (`feat/gap-fixes-6`, checked). Their payload-limit detection is on remote activity completion / heartbeat / cancel (`activities.rs`, `activity_heartbeat_manager.rs`, `core_tests/activity_tasks.rs` `oversized_*`) and on WFT completion (`workflow_tasks.rs`, already landed). `complete_local_act` (`worker/mod.rs`) only records a `LocalActivityResolution` and notifies the workflow — `local_activities.rs` has no `PayloadsTooLarge` check. An LA result becomes a marker on the next WFT completion, which is the landed WFT path. No local-activity completion analogue to port |
| `core_tests/workflow_tasks.rs::buffered_work_drained_on_shutdown` | **still blocked** (`feat/mock-streaming`). Checked: Gap 1's query inbox does not cover it (the 50 tasks are ordinary WFTs, not legacy queries), and a repeat-count on the script does not either. Their poller spins and buffers while the first activation is outstanding; this port polls only when lang asks for the next activation, so the 50 tasks stay gated on the outstanding token and are never buffered for shutdown to drain |
| `core_tests/workflow_tasks.rs::no_race_acquiring_permits`, `reserve_slot` | **dissolved** (`feat/gap-fixes-4`). A counter barrier needs no racing `Channel.recv` (measured: a losing recv drops the loser's pending task). It still cannot reproduce the race: the pull buffer acquires the permit before the poll RPC returns, so two polls cannot observe "two tasks, one permit". `reserve_slot` is not a separate test — the harvest paired the `SlotSupplier` method with this barrier. No trait object, so a custom supplier cannot park inside `reserve_slot` either |
| `core_tests/workflow_tasks.rs::ignores_reload_for_timed_out_task_after_retry_advances_cache` | **dissolved** (`feat/gap-fixes-4`). `reload_is_superseded` drops a *failed* fetch the run has moved past; a *successful* stale page is still applied. The leg parks that page until the retry advances the cache. The park seam exists (`GrpcCaller.Parked`); the discard of a late successful reload does not |
| `core_tests/workflow_tasks.rs::replay_persisted_update_completion` | ~~the persisted-update completion's replay shape (their `managed_run.rs` unit harness)~~ → **BOOKED** `different` — ported as `core_updates_tests.blood::ux_persisted_update_completion_replays_deterministically`; the PATH was wrong (upstream it is a HELPER in `core_tests/updates.rs:569`, not a `workflow_tasks.rs` test). See "Parity — the 21 legs the blocker tables never counted" |
| `core_tests/workflow_tasks.rs::slot_provider_cant_hand_out_more_permits_than_cache_size` | ✓ **LANDED** (`feat/gap-fixes-4`) — `gap_cache_cap_tests.blood`. No trait object, so EndlessSupplier is a fixed supplier of 50; `dealer_counters_for_config` still caps at `max(2, cache)` and the 11th poll does not take a task |
| `core_tests/queries.rs::legacy_query_after_complete` | ✓ **LANDED** (`feat/mock-streaming`, `full_history = true`) — `core_query_stream_tests.blood` (renamed from `core_tests_query_stream.blood`, 2027-01-01). The `full_history = false` value was not re-run this pass |
| `core_tests/queries.rs::build_id_set_properly_on_query_on_first_task` | ✓ **LANDED** (`feat/deployment-based`) — `deployment_version_tests.blood` same name. `None { build_id: "1.0" }` is a version with an empty deployment name; the live activation and the following empty (query-only, always replaying) activation both report it. Not their mock-poll harness |
| `core_tests/queries.rs::queries_arent_lost_in_buffer_void` | ✓ **LANDED** (`feat/mock-streaming`, `buffered_because_cache = false`) — the pump takes the two legacy queries while WFT 1 is outstanding. The cache-full value is still blocked: the cache-slot buffer holds one task per run, and the pump will not skip a non-query head |
| `core_tests/query_eviction.rs::preserves_queries_buffered_during_same_run_eviction` | ✓ **LANDED** — 36 of 36 (counts 1–3 × cache 0, 1, 10 × both fetch flags × shutdown). Cache 0 is `evict_finished_at_zero`. Shutdown: their `initiate_shutdown` (`worker/mod.rs:1656`) does not close the WFT semaphore; this port closes the dealer, so the query's permit is taken at enqueue (`InboxQuery`) — their pull buffer's order — and delivery does not re-acquire |
| `core_tests/activity_tasks.rs::worker_shutdown_awaits_activity_completion_flushing_result`, `activities_must_be_flushed_to_server_on_shutdown` | ✓ **LANDED** (`feat/gap-fixes-4`) — `gap_hung_rpc_tests.blood`. `GrpcCaller.Parked` holds one RPC until release (one sleeper, no racing recv). Shutdown waits on `completions_in_flight` and a checked-out heartbeat manager. Grace cancellation is still deferred, so both grace values pin the flush-wait |
| `core_tests/activity_tasks.rs::graceful_shutdown` | ~~`graceful_shutdown_period` is on `WorkerConfig` but the outstanding activities are NOT cancelled on shutdown (`activities.blood` lists it)~~ → **BOOKED** `matched` — ported BY NAME (`packages/core/core_activity_tasks_tests.blood::graceful_shutdown`); the blocker was stale (the outstanding activities ARE cancelled now — the `WorkerShutdown` cancel arm with `is_worker_shutdown` details). See "Parity — the 21 legs the blocker tables never counted" |
| `core_tests/activity_tasks.rs::retryable_net_error_exhaustion_is_nonfatal` | the port's retryable `Internal` on an activity completion is retried by the CLIENT's retry layer; the leg needs the exhaustion (no retries left) to be non-fatal |
| `core_tests/activity_tasks.rs::no_eager_activities_requested_when_worker_options_disable_it`, `activity_tasks_from_completion_are_delivered` | ✓ **LANDED (PR #70, `d15798b`)** — `packages/core/eager_activities_tests.blood` (the eager-activity delivery + the client worker registry) |
| `core_tests/queries.rs::query_replay_with_continue_as_new_doesnt_reply_empty_command`, `legacy_query_combined_with_timer_fire_repro`, `a_cached_run_takes_the_next_task_after_a_legacy_query_fails_to_catch_up` | **narrowed** (`feat/gap-fixes-7`). The poll-stream gap was stale: `MocksHolder.push_poll` appends to a live scripted queue (`test_help.blood`) and clears `all_work_delivered`, so a leg can inject after the LA heartbeat. Drove the catch-up leg that way. Activations were `start, eviction, start, eviction` and WFT 3 failed `NonDeterministicError` — their two asserts. The third (zero query RPCs) did not: the query history fails to apply (`No command scheduled for event`, `workflows.blood` `wf_autofail_history_apply`) and `failed_completion`'s `LegacyQuery` arm answers it, the same arm `qx_query_failure_because_nondeterminism_legacy` pins. Suppressing that arm would diverge from their `failed_completion` (`managed_run.rs:698`). Not a missing stream. **RESOLVED** (`feat/wft-buffer`): all three land — the catch-up leg via the AutoFail reason normalization (their `AutoFail` completion carries `complete_resp_chan: None` → `is_autocomplete = true` → the reason normalizes to `Unspecified` → the pending legacy query takes kind `RetryableLegacyQuery` and is DROPPED, zero query RPCs; the run, `am_broken`, still evicts — 17cfbf0), the continue-as-new query-replay leg (79e5da8 — different: the port's immediate-cancel divergence PR #102 emits `[ScheduleActivityTask, RequestCancelActivityTask, ContinueAsNewWorkflowExecution]`, their single command is a `(ScheduleCommandCreated, .Cancel)` collapse), and the combined leg (819e7ae) |
| `core_tests/nexus_operations.rs` (4 legs) + `core_tests/workers.rs`'s 13 Nexus legs | the Nexus machinery (not ported) |
| `core_tests/workers.rs::test_task_type_combinations_unified` | the four task types' combinations (Nexus + local activities) → **BOOKED** `deferred` — the Nexus half needs `enable_nexus`, which `WorkerConfig.validate` still rejects. See "Parity — the 21 legs the blocker tables never counted" |
| `core_tests/workflow_tasks.rs::both_normal_and_sticky_pollers_poll_concurrently` | ✓ **different** (`feat/gap-fixes-5`) — both queues polled with two slots outstanding. Not their ratio balancer; one task per queue |
| `core_tests/workflow_tasks.rs::wft_heartbeat_carries_lang_versioning_behavior` | ✓ **LANDED** (`feat/gap-fixes-4`) — `gap_wft_heartbeat_tests.blood`. The heartbeat is the held completion with `force_create_new_workflow_task` (their mock reads that flag, not a separate RPC). It carries `lang_versioning_behavior`, not Unspecified |
| `core_tests/workflow_tasks.rs::la_resolution_after_wft_not_found_during_eviction` | the `Notify` sync + the concurrently spawned completion (the failing-completion seam now exists — `core_tests_worker_evictions.blood` uses it — but the leg's concurrent shape does not) |
| `core_tests/local_activity_workflow_task.rs::failed_tasks_from_every_history_page_are_named` | **dissolved** (`feat/mock-streaming`). The leg is already `worker_tests.blood::failed_tasks_from_every_history_page_are_named` and it passes. `Script.next` indexes steps by call count inside the last matching entry (`taken` clamped to the last step), so a second page and a last page in one `GetWorkflowExecutionHistory` entry are distinct replies. The old "returns the LAST entry" note described `override` replacing a previous entry, not steps within one entry |
| the `StartHeartbeatTimeout` (LA heartbeat) legs | ✓ **LANDED** (`feat/gap-fixes-5`) — the manager records the deadline and emits `HeartbeatTimeout`; an eviction boundary aborts it. `after_heartbeat_deadline` does not report. `unchunked_local_activity_heartbeats_do_not_activate_lang` landed in `feat/gap-fixes-6` (the Fanout deferral was stale) |

`blood check` clean; `blood lint` 3 (baseline, 0 new). The seven legs are offline — they need no
server. (The workspace's offline count after this branch also includes PR #70's eager-activity
legs: 880 pass offline, up from 858 at `c77fd7b`.)

### Parity — the 21 legs the blocker tables never counted (2027-01-02, branch `feat/unbooked-legs`)

**What this table is.** PR #127 made `tools/count-parity.py` **report** the tables that carry a
leg/name header but no `status` column — 19 tables, 167 rows, not counted. Running that report
against the ledger then showed the thing nobody had seen: **21 distinct upstream legs are named
as blocked or unportable in those tables and appear in NO counted row.** The "17 deferred leg
rows" headline was therefore accurate about what it measured and **smaller than the honest
denominator** — and the flattering direction is the one a reviewer checks.

**This table books them.** Each of the 21 was adjudicated against the port by the §115 rule
(**search by scenario, not by name**) and against the READ-ONLY reference at
`~/Projects/sdk-rust` @ `5aee6c9` (the `file:line` is given for every claim of absence). The
verdict is the port's OBSERVABLE, and a row is a **booking, not a landing** (PR #117 rule: no
new test is written here — every `matched` / `different` row names the port test that already
carries it).

**Dedupe.** The 21 names were deduped **by upstream function name**, because several rows spell
the same leg with two different path prefixes (`core_tests/queries.rs::x` vs
`crates/sdk-core/src/core_tests/queries.rs::x`). After the dedupe the 21 names are **16 distinct
upstream core/queries legs** plus **6 macro-crate legs** (Job 2's symmetry ruling) — the
`grpc_message_too_large_doesnt_spam_task_fails` companion is the 16th's neighbour and is booked
in its own right because it is a separate upstream `#[tokio::test]`.

| their leg | ours | status |
|---|---|---|
| `core_tests/workflow_tasks.rs::continue_as_new_preserves_some_values` | `packages/core/continue_as_new_legs_tests.blood::continue_as_new_preserves_some_values` (+ `..._on_the_augmented_lang_command`) | matched — the leg is ported BY NAME. The port asserts both the shipped server command and the AUGMENTED lang command carry the run's memo / search attributes / retry policy; their assertion is on the RPC that would be sent (`complete_workflow_task`), the port's is one step earlier (`wm_get_commands`) — the server command is a pure projection of the augmented lang command, and the port asserts BOTH sides so the projection is covered. Their `HashMap` memo/search maps are unordered; the port asserts the single entry (their map has one entry each, so ordering is not a difference) |
| `core_tests/workflow_tasks.rs::payloads_too_large_doesnt_spam_task_fails` | `packages/core/gap_wft_limits_tests.blood::payloads_too_large_doesnt_spam_task_fails` | matched — ported BY NAME. Five completions rejected as payload-too-large report ONE task failure; the sixth succeeds. Blood's `grpc.Status` has no source chain, so the upstream `PayloadLimitViolation` source is the `[TMPRL1103]` error message (`WorkerRpcError.from_call`) — an adaptation, not a different observable. Their metric count of 5 is deferred with the workflow-task metrics (no meter in the port) |
| `core_tests/workflow_tasks.rs::grpc_message_too_large_doesnt_spam_task_fails` | `packages/core/gap_wft_limits_tests.blood::grpc_message_too_large_doesnt_spam_task_fails` | matched — ported BY NAME (the sibling of the row above; a separate upstream `#[tokio::test]`, so it is booked in its own right) |
| `core_tests/workflow_tasks.rs::slot_provider_cant_hand_out_more_permits_than_cache_size` | `packages/core/gap_cache_cap_tests.blood::slot_provider_cant_hand_out_more_permits_than_cache_size` | matched — ported BY NAME. Their leg installs an `EndlessSupplier` (a custom `SlotSupplier` that never refuses) and asserts the cache cap still stops the 11th task. Blood has no trait objects, so the supplier is a fixed size of 50 — larger than the cache, which is the SAME "supplier would allow it" condition. The cap is `dealer_counters_for_config`'s `max(2, max_cached_workflows)` |
| `core_tests/workflow_tasks.rs::wft_heartbeat_carries_lang_versioning_behavior` | `packages/core/gap_wft_heartbeat_tests.blood::wft_heartbeat_carries_lang_versioning_behavior` | matched — ported BY NAME. The heartbeat is the held completion with `force_create_new_workflow_task` (their mock reads that flag, not a separate RPC). It carries `lang_versioning_behavior` (`Pinned`), not the worker default (`Unspecified`) |
| `core_tests/workflow_tasks.rs::replay_persisted_update_completion` | `packages/core/core_updates_tests.blood::ux_persisted_update_completion_replays_deterministically` | different — the persisted-update completion's replay SHAPE. **Path correction:** upstream this is a HELPER, not a test — `crates/sdk-core/src/core_tests/updates.rs:569` (`async fn replay_persisted_update_completion`), called from `patch_after_discarded_first_task_rejection_replays` (`updates.rs:747`) and `lang_flag_selection_after_discarded_first_task_rejection_matches_replay` (`updates.rs:826`). The blocker row cited `core_tests/workflow_tasks.rs`; there is NO such symbol in `workflow_tasks.rs` (`rg -n "replay_persisted_update_completion" crates/` → `updates.rs` only). The port's observable is the same replay: the accepted update is delivered EXACTLY ONCE, WHILE REPLAYING, and the replay worker ends with only its routine `LangRequested` eviction. Their patch half (the `RecordMarker` command's marker + search-attribute upsert) is a PRODUCTION GAP in the port — the marker event finds no matching change command — so the port pins the update half only, and the patch half stays with `patch_after_discarded_first_task_rejection_replays` |
| `core_tests/activity_tasks.rs::worker_shutdown_awaits_activity_completion_flushing_result` | `packages/core/gap_hung_rpc_tests.blood::worker_shutdown_awaits_activity_completion_flushing_result` | matched — ported BY NAME. All THREE upstream rstest cases (hung heartbeat / hung fail / hung complete) in one port test. The park is `GrpcCaller.Parked`: one sleeper on a flag, no racing `Channel.recv`. Shutdown waits on `completions_in_flight` (and a checked-out heartbeat manager) before tearing the manager down. Their short grace period does not abort an in-flight client call; this port has no grace cancellation, so both grace values are the same flush-wait |
| `core_tests/activity_tasks.rs::graceful_shutdown` | `packages/core/core_activity_tasks_tests.blood::graceful_shutdown` | matched — ported BY NAME. Both upstream `at_max_outstanding` values (3 and 100). A sleep longer than the 200 ms grace BEFORE `initiate_shutdown` must not cancel; after initiate + the grace, the three outstanding tasks come back as `WorkerShutdown` cancels, and completing them reports FAILURES (not cancels). Token [1]'s failure carries the latest heartbeat details ([2]), the others carry none |
| `core_tests/queries.rs::query_replay_with_continue_as_new_doesnt_reply_empty_command` | `packages/core/queries_tests.blood::query_replay_with_continue_as_new_doesnt_reply_empty_command` | different — ported BY NAME, with the port's immediate-cancel divergence. A query replay over a continue-as-new run must not reply the WFT completion with EMPTY commands. **The port's completion carries `[ScheduleActivityTask, RequestCancelActivityTask, ContinueAsNewWorkflowExecution]`** (the immediate-cancel machine, PR #102) **where their single command is the bare `ContinueAsNewWorkflowExecution`** — their `(ScheduleCommandCreated, .Cancel)` COLLAPSES (the schedule command drops, lang resolves `Cancelled(None)`). The leg's point — the query response is NOT replied on an empty-commands completion — holds either way; the count pins the port's truth. Their eviction request between the query poll and its completion is load-bearing ("Repro required a pending eviction during complete") |
| `core_tests/queries.rs::legacy_query_combined_with_timer_fire_repro` | `packages/core/queries_tests.blood::legacy_query_combined_with_timer_fire_repro` | matched — ported BY NAME. A task carrying a query arrives while the run is mid local-only work; the query must NOT be combined with the resolve job. Their observable: exactly ONE `RespondQueryTaskCompleted` — the new-style query rides the WFT completion's query responses instead. The port drives the same three tasks (first task, incremental WFT 2 + the NEW-STYLE query, full history + the LEGACY query) against a 1-run cache |
| `core_tests/workflow_tasks.rs::jobless_replay_autocompletions_resume_in_fetch_completion_order` | — | deferred — the replay worker's PAGE-FETCH interaction. The port fetches every page EAGERLY (the `WorkflowHistory` divergence), so the "fetch in the middle of a replay, at a specific page, with a GATED second page" seam the leg needs does not exist. Their leg gates TWO pages with `Notify`/`oneshot` and releases the SECOND first, asserting the resume order is the fetch-completion order; the port's eager fetch has no mid-replay fetch point to gate |
| `core_tests/workflow_tasks.rs::buffered_work_drained_on_shutdown` | — | deferred — the SPINNING poller. Their poller spins and buffers 50 tasks while the first activation is outstanding; this port polls only when lang asks for the next activation, so the 50 tasks stay gated on the outstanding token and are never buffered for shutdown to drain. The port's `Workflows.shutdown` DOES release every buffered task's permit (`workflows.blood`'s shutdown arm) and the run-cache's buffered tasks come back with it — but the port never BUFFERS the 50, so the drain has nothing to drain. The observable (shutdown finishes without stranding a buffered task) is covered at the permit layer; the spinning-poller shape is not expressible |
| `core_tests/workflow_tasks.rs::no_race_acquiring_permits` | — | deferred — the permit-ACCOUNTING race cannot be reproduced. Upstream uses a `tokio::sync::Barrier` so two polls both return before either task is delivered, and the bug was "two tasks, one permit". The port's pull buffer acquires the permit BEFORE the poll RPC returns, so two polls cannot observe "two tasks, one permit"; a counter barrier needs no racing `Channel.recv` (measured: a losing recv drops the loser's pending task). `reserve_slot` is NOT a separate upstream test — the harvest paired the `SlotSupplier` method with this barrier — and Blood has no trait objects, so a custom supplier cannot park inside `reserve_slot` either |
| `core_tests/workflow_tasks.rs::ignores_reload_for_timed_out_task_after_retry_advances_cache` | — | deferred — the LATE-SUCCESSFUL-RELOAD discard. `reload_is_superseded` drops a FAILED fetch the run has moved past; a SUCCESSFUL stale page is still applied. The leg parks that page until the retry advances the cache, then asserts the late page is IGNORED. The park seam exists (`GrpcCaller.Parked`) — `gap_hung_rpc_tests.blood` and `gap_sticky_poll_tests.blood` use it — but the DISCARD of a late successful reload does not. Upstream's three rstest cases (page returned / fetch failed / retry still replaying) differ in WHICH arm is needed, and the port has the failed arm only |
| `core_tests/activity_tasks.rs::retryable_net_error_exhaustion_is_nonfatal` | — | deferred — the port's retryable `Internal` on an activity completion is retried by the CLIENT's retry layer, so the completion never exhausts; the leg needs the EXHAUSTION (no retries left) to be non-fatal. The port's `activities.blood` fails the completion with `MalformedActivityCompletion { reason }` on any non-`NotFound`, non-payload-limit error — the standing production GAP 5. Their core swallows it and shutdown still finishes. **The workflow-level sibling IS ported** (`core_tests_workers.blood::worker_does_not_panic_on_retry_exhaustion_of_nonfatal_net_err`, `matched`) — but that is the WFT completion path, not the ACTIVITY completion path, and the §115 rule forbids booking one for the other |
| `core_tests/workers.rs::test_task_type_combinations_unified` | — | deferred — the four task types' combinations need the Nexus machinery (not ported, by decision — docs/NEXUS-SCOPE.md). Upstream's 12 rstest cases span workflows / local activities / remote activities / Nexus, and the `enable_nexus` half needs `create_test_nexus_task` + `expect_complete_nexus_task`. The port's `WorkerTaskTypes` carries `enable_workflows` / `enable_local_activities` / `enable_remote_activities` but not `enable_nexus` — `WorkerConfig.validate` still rejects it |

### The macro-crate legs — why they are booked (Job 2's symmetry ruling)

**The asymmetry.** The roll-up counts **80 deferred *names*** (two `| upstream name | status |`
tables) but left **6 unportable *legs*** in a NON-counted table (§"The ledger — the macro-crate
legs not expressible without the macro", headed `| leg | current symbol | state |`). If a NAME
deferral belongs in the roll-up, a LEG deferral belongs in it too — the same rule, applied
inconsistently, is the kind of thing a reviewer finds.

**The ruling: BOOK them as `deferred` leg rows.** The reason is not symmetry for its own sake:
the 80 deferred names are **public API type names** — a surface this port does not express. The
6 macro legs are **upstream test legs** — the SAME unit as the 620 counted leg rows. A deferral
of an upstream TEST is a deferral of behavior, and the roll-up's unit is the leg. Leaving them
in a blocker inventory is what made the denominator dishonest.

**But the reason they are deferred is NOT "no macro".** Each of the six is deferred because its
MECHANISM is a proc-macro — and a proc-macro is a compile-time code generator, which Blood has no
analogue for. That is a statement about the MECHANISM, not about the BEHAVIOUR: the behavior each
leg pins is a *compile-time rejection* (a `trybuild` compile-fail expectation), and a compile-fail
expectation is not a runtime observable at all. This is why they are booked as `deferred` rather
than `different`: nothing in the port can assert them at runtime.

| their leg | ours | status |
|---|---|---|
| `typed_signal_with_start/mismatched_signal_fail` (`<S as SignalDefinition>::Workflow == W::Run`) | — | deferred — language-forced: Blood traits have NO associated types (the names ledger's `StateMachine` row); the marker struct has no Blood analogue. The leg is a `trybuild` COMPILE-FAIL expectation (`crates/client/tests/typed_signal_with_start/mismatched_signal_fail.stderr` — "type mismatch resolving `<SecondSignal as SignalDefinition>::Workflow == Run`"), so its observable is a compiler diagnostic, not a runtime behavior |
| `macros/src/lib.rs::workflow_attribute_rejects_name_override` | — | deferred — language-forced: no attributes in Blood. The name IS the `RegisteredWorkflow.workflow_type` field (their `#[run(name = ...)]` override is the literal itself). Upstream's leg is a `#[test]` over `validate_workflow_attributes` asserting the error text names `#[run(name = ...)]` — a compile-time validation, not a runtime behavior. `crates/macros/src/lib.rs:430` |
| `client_interactions.rs::test_typed_signal` | — | deferred — the typed-handle driver is CLIENT-side: `handle.signal(W::method, ...)` with the typed `get_workflow_handle::<W>()`. The port has no client-side typed handle. **The mechanism IS ported** (`signal_query_tests.blood::a signal job runs its handler and the delivery unblocks the workflow`) — but the driver is the client API, so the leg is not expressible as a port test. `crates/sdk-core/tests/integ_tests/workflow_tests/client_interactions.rs:130` |
| `client_interactions.rs::test_async_signal` | — | deferred — the AWAITING handler (the stage-2a divergence: the port's erased handlers are sync; Blood has no `async`). `crates/sdk-core/tests/integ_tests/workflow_tests/client_interactions.rs:365` |
| `client_interactions.rs::test_update_validation` | — | deferred — the typed `execute_update` driver is client-side. **The mechanism IS ported** (`update_cancel_patch_tests.blood::an update whose validator rejects is rejected without running the handler` — the stage-2c line-2 leg), but the client-side `execute_update` handle is the leg's driver. `crates/sdk-core/tests/integ_tests/workflow_tests/client_interactions.rs:301` |
| `client_interactions.rs::test_untyped_signal_query_update` | — | deferred — the client's untyped family (`UntypedSignal` / `UntypedQuery` / `RawValue`) — the client-side handle API, out of the registration / definitions / worker-wiring lane. `crates/sdk-core/tests/integ_tests/workflow_tests/client_interactions.rs:498` |

**Why this is a deferral of BEHAVIOR and not a bookkeeping entry.** The sibling rows in the same
non-counted table are already `COVERED` (`test_typed_update` / `test_typed_query` /
`test_typed_signal_query_update` — "the mechanism legs … are pinned by the drive legs"), which is
a DIFFERENT verdict from `DEFERRED` and is not booked here: a leg whose mechanism is ported and
whose driver is client-side is a **layer** difference, and the client-side layer is out of this
port's scope by decision. The six rows above are the ones where there is **no port analogue at
all** — no async, no associated types, no attributes, no client-side typed handle. Booking them
as `deferred` says exactly that: an upstream leg exists, it is not ported, and the reason is
named.

### What this table changes in the roll-up

**The honest denominator.** The counted leg rows go from **620 → 642** (two new tables, 22 rows)
and the deferred leg rows from **17 → 29**: **10** of the new rows are `matched` / `different`
(8 matched, 2 different — a BOOKING for behavior the port already carries) and **12** are
`deferred` (6 core/queries + 6 macro — the genuinely-unlanded legs, each naming its blocking
symbol). **12 more upstream legs are known-unlanded** — and every one of them now names its
blocking symbol in a COUNTED row.

**The 22 rows, in one line:** 16 core/queries legs (10 landed-under-another-name, 6 genuinely
blocked) + 6 macro legs (all 6 language-forced). The `grpc_message_too_large_doesnt_spam_task_fails`
companion is one of the 16 — a separate upstream `#[tokio::test]`, so it is booked in its own
right, not folded into its sibling's row.

**The rule this pass adds (LEDGER-AUDIT §9's family).** **A denominator is only honest if the
search for its own omissions is MECHANICAL.** PR #127's report is what made this discoverable —
a blocker inventory that is not counted is a blocker inventory nobody audits. The report is the
argument for REPORTING rather than silently recounting: a table that carries a leg header and no
`status` column is not a parity table, and folding it in would change the denominator silently
(the failure the report exists to replace with a different failure). So the fix is a **booking**,
not a recount — and the booking is what makes the 21 visible.

### Parity — the leg-inventory bookings (2027-01-02, branch `feat/leg-inventory`)

**What this table is.** `tools/leg-inventory.py` measured the denominator: **1,675 declared
upstream test fns** against this ledger's 642 booked leg rows, and classified every declared fn
into five buckets — docs/LEG-INVENTORY.md carries the canonical block. The legs below are bucket
(ii): **landed but unbooked**, the §115 search's false absences (143 by name + 17 adjudicated by
scenario). A row is a **booking, not a landing** (PR #117 rule): every `matched` / `different`
row names the port test that already carries the leg. The rows carry the leg-inventory marker
(this section's heading), so the bucket classification SURVIVES the booking: these fns stay
visible as (ii) — the false-absence rate — instead of silently joining (i).

**The method.** The port's convention is "ported by name": a landed leg's port test carries the
upstream fn's name (or a recorded prefix/renaming). The name search is the MECHANICAL half of
§115's scenario search; the two scenario clusters (the failure decode, the payload visitor) are
adjudicated from the port files' own oracle headers. The family rows book through the tool's
GUARDED grouping rule: a family claim ("the N tests ported by name") books only the fns whose
names the port actually carries (and not as a skip stub) — a partial file is never booked whole.

| their leg | ours | status |
|---|---|---|
| `crates/sdk-core/src/worker/workflow/history_update.rs` `mod tests` — the 30 tests ported by name | `packages/core/history_update_tests.blood` (14), `packages/core/history_paginator_tests.blood` (12), `packages/core/history_unchunked_tests.blood` (4) | matched — every leg BY NAME; the file's three test surfaces split across the three port files exactly as the port's history lane splits them (update / paginator / unchunked). The chunking + pagination machinery is their arch docs' #1 complexity source — the ledger had never booked a single one of its legs |
| `crates/sdk-core/src/abstractions.rs` `mod tests` — the 8 tests ported by name | `packages/core/abstractions_tests.blood` | matched — every leg BY NAME: the closable-semaphore family + the slot-reservation surfaces |
| `crates/sdk-core/src/internal_flags.rs` `mod tests` — the 5 tests ported by name | `packages/core/internal_flags_tests.blood` | matched — every leg BY NAME |
| `crates/common-wasm/src/retry_policy.rs` `mod tests` — the 4 tests ported by name | `packages/common/retry_policy_tests.blood` | matched — every leg BY NAME. The namesake collision is ruled: the port's setters leg exercises RetryPolicy's setters, so the workflow-execution file's namesake is a FALSE NAME HIT (docs/LEG-INVENTORY.md), not a landing |
| `crates/protos/src/protos/task_token.rs` `mod tests` — the 1 test ported by name | `packages/common/task_token_tests.blood` | matched — BY NAME (`read_scheduled_event_id_from_field_four`; the Phase-1 move of `TaskToken` into `packages/common` re-homed it) |
| `crates/sdk-core/src/replay/history_info.rs` `mod tests` — the 2 tests ported by name | `packages/core/replay_tests.blood` | matched — every leg BY NAME |
| `crates/sdk-core/src/core_tests/activity_tasks.rs` `mod tests` — the 4 tests ported by name | `packages/core/core_activity_tasks_tests.blood` (3) + `packages/core/gap_hung_rpc_tests.blood` (1: the flush-on-shutdown leg) | matched — every leg BY NAME; the flush-on-shutdown leg rides the hung-RPC file (it is a park-then-shape leg) |
| `crates/client/src/errors.rs` `mod tests` — the 3 tests ported by name | `packages/client/client_errors_tests.blood` | matched — every leg BY NAME (the update-with-start error attributes) |
| `crates/sdk-core/tests/integ_tests/workflow_tests/signals.rs` — the 2 tests ported by name | `packages/core/workflow_machines_tests.blood` | matched — every leg BY NAME (`cancels_before_sending`, `sends_signal` — the signal legs re-homed to the machines lane, where the signal machinery is pinned) |
| `crates/sdk-core/tests/integ_tests/workflow_tests/cancel_external.rs` — the 1 test ported by name | `packages/core/workflow_machines_tests.blood` | matched — BY NAME (`sends_cancel_canned`) |
| `crates/sdk-core/src/core_tests/workers.rs` `mod tests` — the 1 test ported by name | `packages/core/core_tests_worker_evictions.blood` | matched — BY NAME (`shutdown_evicts_cached_runs_only_when_enabled`) |
| `crates/sdk-core/src/pollers/poll_buffer.rs` `mod tests` — the 10 tests ported by name | `packages/core/pollers_tests.blood` | matched — every leg BY NAME: the poll-buffer autoscaler family. (The file declares 12; the 2 the port does not carry by name stay unbooked.) |
| `crates/sdk-core/src/worker/client.rs` `mod tests` (L1260-2194) — the 9 tests ported by name | `packages/core/worker_client_tests.blood` | matched — every leg BY NAME: the paginated-completion + buffer-loss family. The `client.rs` basename collides with the c-bridge's; the cited range + the `mod tests` open resolve the row to the WORKER file. (The file declares 14; the 5 the port does not carry by name stay unbooked.) |
| `crates/sdk-core/src/worker/workflow/managed_run.rs` `mod tests` — the 5 tests ported by name | `packages/core/replay_tests.blood` | matched — every leg BY NAME. (The file declares 19; the rest stay unbooked.) |
| `crates/common-wasm/src/data_converters.rs` `mod tests` — the 5 tests ported by name | `packages/common/data_converter_tests.blood` | matched — every leg BY NAME |
| `crates/common-wasm/src/memo.rs` `mod tests` — the 3 tests ported by name | `packages/common/data_converter_tests.blood` | matched — every leg BY NAME; the memo legs are co-homed in the converter test file (the port's wire-type tests live together) |
| `crates/common/src/envconfig.rs` `mod tests` (L1113-1907) — the 24 tests ported by name | `packages/client/envconfig_tests.blood` | matched — every leg BY NAME. The §"envconfig" section (2027-01-01) describes the landing in prose but its tables carry no unit word; THIS row books the 24. The three envconfig.rs namesakes (client, common, c-bridge) are disambiguated by the cited range + the `mod tests` open: the COMMON file's tests mod opens at L1113 inside the cited range; the client file's at L369 and the c-bridge's at L360, both outside it (the client file's 13 are the §envconfig table's other family; the c-bridge's are bucket (iii)) |
| `crates/client/src/lib.rs` `mod tests` — the 7 header/system-info legs (`applies_headers`, `invalid_ascii_header_key`, `invalid_ascii_header_value`, `invalid_binary_header_key`, `get_system_info_missing_method_falls_back_to_empty_capabilities`, `get_system_info_non_missing_unimplemented_fails_connect`, `rpc_metadata_combines_with_and_overrides_connection_defaults`) ported by name | `packages/client/call_tests.blood` | matched — every leg BY NAME |
| `crates/client/src/lib.rs` `mod tests` — the 4 update-with-start legs (`execute_update_with_start_requests_completion`, `update_with_start_builds_multi_operation_request`, `update_with_start_rejects_malformed_operation_responses`, `update_with_start_retries_until_update_is_accepted`) ported by name | `packages/client/update_with_start_tests.blood` | matched — every leg BY NAME |
| `crates/sdk-core/src/pollers/mod.rs` + `crates/sdk-core/src/worker/mod.rs` — the 2 tests ported by name | `packages/core/pollers_tests.blood` (`empty_response_before_shutdown_retries`) + `packages/core/worker_tests.blood` (`max_polls_zero_is_err`) | matched — BY NAME. The `mod.rs` basenames collide across the tree, so these are booked by name, not by a family row |
| `crates/sdk-core/src/core_tests/child_workflows.rs` — the 2 tests (`child_cancel_wait_requested_acknowledged_before_start`, `child_cancel_wait_requested_resolves_on_acknowledgment`) ported by name | `packages/core/workflow_machines_tests.blood` | matched — every leg BY NAME (the child-cancel wait-requested ack family). The `child_workflows.rs` basename collides with the INTEG file and NEITHER file opens a nested `mod tests`, so the row books by NAME, not by a family row |
| `timer_state_machine.rs::cancels_ignored_terminal` | `packages/core/machines_tests.blood::cancels_ignored_terminal` | matched — BY NAME. The port's bare-name test IS the timer machine's (its own comment says so) — the three machines' namesake legs are disambiguated in the rows below and in the 2026-12-31 divergence log |
| `child_workflow_state_machine.rs` — the 5 exact-name tests ported by name (`cancel_after_started_targets_latest_run`, `cancel_in_start_event_recorded`, `child_start_failure_activation`, `child_versioning_override_command`, `immediately_cancelled_ok_with_terminal_events`) | `packages/core/machines_tests.blood` | matched — every leg BY NAME |
| `child_workflow_state_machine.rs::cancels_ignored_terminal` | `packages/core/machines_tests.blood::child_cancels_ignored_terminal` | different — the port carries it UNDER THE `child_` PREFIX (the logged divergence 2026-12-31: "their child machine's `cancels_ignored_terminal` shares its name with the timer machine's — the child's carries the `child_` prefix"). The behavior is the child machine's cancel-ignored-terminal sweep |
| `activity_state_machine.rs` — the 2 exact-name tests ported by name (`cancel_in_schedule_command_created_for_abandon`, `late_events_after_cancellation`) | `packages/core/machines_tests.blood` | matched — every leg BY NAME |
| `activity_state_machine.rs::cancels_ignored_terminal` | `packages/core/machines_tests.blood::activity_cancels_ignored_terminal` | different — the port carries it UNDER THE `activity_` PREFIX (the same name-collision divergence; the machine file's own booking notes "`activity_cancels_ignored_terminal` is that leg") |
| `signal_external_state_machine.rs::cancels_ignored_after_signal_failure` | `packages/core/machines_tests.blood::cancels_ignored_after_signal_failure` | matched — BY NAME |
| `failure_converter.rs` — the 5 decode-core legs (`failure_info_decodes_to_expected_incoming_error`, `timeout_error_exposes_timeout_info_fields`, `cancelled_error_exposes_details`, `failure_converter_encodes_and_decodes_cause_chain`, `application_failures_decode_with_metadata_and_proto`) | `packages/common/failure_tests.blood` — the file header names `failure_converter.rs` (`decode_failure`) as its parity oracle | different — the port carries the decode scenarios under DESCRIPTIVE names ("a timeout failure decodes to Timeout with its timeout type", "the cause chain is decoded recursively", …). This is the §115 scenario search's second half: the file landed with no ledger mention; the oracle header is the adjudication. The remaining 32 legs (the nexus + decode-hint slices) stay unlanded below |
| `payload_visitor.rs` `mod tests` — the 12 legs (`test_fields_can_be_transformed_concurrently`, `test_direct_visitor_records_paths`, `test_encode_workflow_activation_completion_with_schedule_activity`, `test_decode_workflow_activation_with_initialize`, `test_decode_workflow_activation_with_resolve_activity`, `test_search_attributes_skipped_on_encode`, `test_search_attributes_skipped_on_decode`, `test_encode_single_payload`, `test_decode_single_payload`, `test_encode_payloads_message`, `test_codec_errors_stop_subsequent_codec_invocations`, `test_encode_failure_encodes_application_failure_details`) | `packages/common/payload_visitor_tests.blood` — the file header lists ALL 12 upstream legs as its oracle | different — the port asserts the SAME rule at the SAME seam: the generated per-message walker is NOT ported (Blood has no proc macros), so the legs that drove it assert over the field list the port reaches (the file header: "the SAME rule, at the SAME seam"). The file landed with no ledger mention |

### The leg-inventory deferred bookings — the (v) clusters that name their symbol

**Why these rows exist.** The inventory's bucket (v) is 940 fns — too many for one row each, so
the clusters whose blocking symbol is NAMED get counted `deferred` rows here (the 21-legs
table's rule: every known-unlanded leg names its blocker), and the rest is the measured tail
docs/LEG-INVENTORY.md's (v) table lists by file. These rows are BOOKINGS of the tail's shape,
not of every fn: a cluster row stands for its cluster's count, the way the ledger's family rows
stand for their files.

| their leg | ours | status |
|---|---|---|
| the `external_storage` legs — 68 fns (`crates/common/src/external_storage/*` + the integ `external_storage_tests.rs`) | — | deferred — the external-storage runner: the crate table defers `external_storage`/`payload_limits` together; the port has no runner, no references walker, no external-storage integ legs |
| the `payload_limits` legs — 18 fns (`crates/common/src/payload_limits.rs`) | — | deferred — the payload-LIMITS module's config surface; the port's payload-limit surface is the error path (`gap_wft_limits_tests.blood`), not the limits module |
| the `metrics_tests.rs` legs — 27 fns (`crates/sdk-core/tests/integ_tests/metrics_tests.rs`) | — | deferred — the metrics legs: the port's telemetry lane is `std.Log` + metrics shims (the crate table's ~80-shim plan); no prometheus/otel exporter for these legs to assert |
| the Nexus legs — 60 fns (`crates/sdk/src/nexus.rs`, `crates/workflow/src/nexus/*`, the nexus-named legs elsewhere) | — | deferred — Nexus: not ported, by decision (docs/NEXUS-SCOPE.md); the 21-legs table's `test_task_type_combinations_unified` row names `enable_nexus` as the blocker |
| the `streams` legs — 14 fns (`crates/streams/src/*`) | — | deferred — Phase 4+: the crate table reclassifies `temporalio-streams` as the experimental Streams protocol (append-only log, StreamStore, fencing/offsets), deferred to Phase 4+ |
| the `failure_converter.rs` residue — 32 fns | — | deferred — the failure_converter's nexus + decode-hint slices: the nexus failure shapes need the Nexus machinery; the activity/cancel/child/signal decode hints are the port's error-conversion surface still to come. The decode CORE (5 legs) is booked above |
| the `workflow_context.rs` residue — 32 fns | — | deferred — the WorkflowContext's unported slices: named-random streams, memo/search-attribute upserts, async context values, outbound interceptors. The event-groups + timer/patch/child slices ARE ported (`packages/sdk/workflows.blood`, M6 Lane 8) |
| the sdk driver surface — 25 fns (`crates/sdk/src/lib.rs`) | — | deferred — the sdk package's driver surface: `run_until` lifecycle, registration/duplicate errors, plugin merge, client-identity resolution. `packages/sdk` exists (hello_world/fake_sdk) but these 25 legs are unlanded |
| the sdk package's remaining surfaces — 64 fns (`opentelemetry`, `plugins`, `testing`, `workflow_executor`, `activities`, `runtime`, `workflow_future`, `workflow_wasm`) | — | deferred — the sdk package's port is the hello-world slice; these surfaces are unlanded |
| the `integ_tests` residue — ~250 fns (`local_activities.rs` 62, `activities.rs` 33, `child_workflows.rs` 23, `worker_tests.rs` 21, `update_tests.rs` 16, `interceptors.rs` 16, `data_converter_tests.rs` 15, …) | — | deferred — the dev-server legs beyond the port's live lane (hello-world + the booked live-integ tails); the port's canned-history + live lanes carry the booked surface, the rest of the integ suite is unlanded |

### Parity — the leg-adjudication bookings (2027-01-02, branch `feat/leg-adjudication`)

**What this table is.** The scenario half of §115 — the adjudication that #136's own estimate
bound deferred. `tools/leg-inventory.py --candidates` lists every (v) fn with its best
word-overlap candidate, banded (≥70% top / 50–70% strong / 34–50% weak / <34%); this lane
worked the bands TOP-FIRST and measured the tail with it: the whole ≥70% band (**83 fns**)
plus a deterministic spread sample of the 50–70% band (**every 8th of its 222 = 28 fns**) —
**111 of the 305** ≥50%-candidate fns adjudicated, by scenario, on BOTH sides: the upstream
test body in the read-only sdk-rust and the port test. The conversion rates are in
docs/LEG-INVENTORY.md.

A row is a **booking, not a landing** (PR #117 rule), like the leg-inventory bookings above:
every row names the port test that already carries the leg. The section heading carries the
inventory marker (`INVENTORY_MARKERS` — "leg-adjudication" alongside "leg-inventory"), so the
booked fns stay bucket (ii) — false absences of the §115 search — and the rate survives the
booking. The word-overlap ruler is an ESTIMATE, never a verdict: many top-band candidates were
FALSE FRIENDS (a short upstream name overlapping an unrelated port name 100%, or the port test
of that name belonging to ANOTHER upstream file — the #136 `setters_update_raw_proto` ruling's
shape). The adjudication is what books.

| their leg | ours | status |
|---|---|---|
| `crates/sdk-core/src/core_tests/workflow_tasks.rs::poll_response_triggers_wf_error` | `packages/core/core_tests_worker_evictions.blood::wev_poll_response_triggers_wf_error` | matched — BY NAME under the recorded `wev_` prefix (the file's header names `workflow_tasks.rs` as its oracle); the leg's observables are asserted — the failed WFT reports `NonDeterministicError` exactly once and the run ships its `RemoveFromCache` eviction |
| `crates/sdk-core/src/core_tests/workflow_tasks.rs::lang_slower_than_wft_timeouts` | `packages/core/core_tests_worker_evictions.blood::wev_lang_slower_than_wft_timeouts` | matched — BY NAME under the recorded `wev_` prefix; the leg's choreography is asserted — the not-found completion evicts the run (`TaskNotFound`), the buffered WFT re-applies (`InitializeWorkflow`), the completion returns Ok. The M6 L2 "Concurrency adaptations" rule covers the pull-driven harness |
| `crates/sdk-core/src/core_tests/workflow_tasks.rs::failing_wft_doesnt_eat_permit_forever` | `packages/core/core_tests_worker_evictions.blood::wev_failing_wft_doesnt_eat_permit_forever` | matched — BY NAME under the recorded `wev_` prefix; the permit accounting is asserted leg-for-leg (outstanding 0, permits 1 after the unbuffering, 2 after shutdown); their `handle_eviction()` is the file's recorded pull-driven adaptation (the eviction activation ships on the next poll) |
| `crates/sdk-core/src/core_tests/workflow_tasks.rs::tasks_from_completion_are_delivered` | `packages/core/core_tests_worker_evictions.blood::wev_tasks_from_completion_are_delivered` | matched — BY NAME under the recorded `wev_` prefix; the leg's observable is asserted — the completion's returned WFT is applied and its `SignalWorkflow` activation ships on the next poll. (The NAME collision with `activity_tasks.rs::activity_tasks_from_completion_are_delivered` — booked by the eager-activities table — is the ruler's false friend: the port's namesake test there ports the ACTIVITY-legs file, this test the workflow-tasks one) |
| `crates/sdk-core/src/core_tests/workflow_tasks.rs::history_byte_size_and_can_suggestion_in_activation` | `packages/core/core_tests_worker_evictions.blood::wev_history_byte_size_and_can_suggestion_in_activation` | matched — BY NAME under the recorded `wev_` prefix; the leg's observables are asserted — `history_size_bytes` 30 → 70, `continue_as_new_suggested` flips, the reasons carry through (the port pins the reason enum values — a stronger claim) |
| `crates/sdk-core/src/core_tests/workers.rs::complete_with_task_not_found_during_shutdown` | `packages/core/core_tests_worker_evictions.blood::wev_complete_with_task_not_found_during_shutdown` | matched — BY NAME under the recorded `wev_` prefix; the leg's observable is asserted — the completion lands BEFORE the shutdown finishes (their `complete_order == [1, 2]`, the port's sequential pull-driven order) and the not-found completion is swallowed. The M6 L2 deferred-ledger row ("the port rejects a rejected completion") was STALE — this leg landed in the eviction file |
| `crates/common/src/external_storage/mod.rs::merged_passes_report_the_time_they_spanned` | `packages/common/log_export_tests.blood::merged passes report the time they spanned` | different — the port carries it under a SPACED name (the exact-name search missed it: underscores vs spaces), and the representation differs: the port's `StorageOperationMetrics` holds a `Duration` + a max-merge where upstream holds an `Instant` pair + the earliest-start/latest-end span — the file header (`packages/common/log_export.blood`) records the divergence and the merge rule is upstream's; the asserted observable (payload_count 2, the merged 150ms) is upstream's |
| `crates/sdk-core/tests/integ_tests/workflow_tests/local_activities.rs::cancel_immediate` | the worker-level legs: `packages/core/core_tests_local_activity.blood::la_cancel_from_lang_delivers_a_cancel_task_to_the_running_activity`, `la_cancel_from_lang_drops_an_activity_that_was_never_dispatched`, `la_abandon_cancel_resolves_the_activity_without_waiting_for_the_attempt` | different — the scenario is carried at the WORKER level (the three rstest cases Wait/TryCancel/Abandon ride those three legs; the M6 Lane 3 table books them; the file header records the pull-harness adaptation); the dev-server CoreWfStarter enumeration itself stays integ residue (the deferred row above) |
| `crates/sdk-core/tests/integ_tests/workflow_tests/local_activities.rs::one_la_success` | `packages/core/core_tests_local_activity.blood::la_resolution_records_a_local_activity_marker_command` | different — PARTIAL: the leg carries the incremental success-marker case (the marker command in the completion); missing the failure-marker case, the two-command order, and the REPLAY case (the port's replay legs cite managed_run.rs / local_activity_eviction.rs instead — a different oracle) |
| `crates/sdk-core/tests/integ_tests/workflow_tests/local_activities.rs::one_local_activity` | `packages/core/hello_world_live_tests.blood` — `live: local activity — an LA executes in-process and resolves the workflow` | different — PARTIAL: the live leg carries the dev-server LA lifecycle (is_local dispatch → ResolveActivity → marker → result) and cites this file as its oracle; missing the workflow_time-advance assertion and the replay (nondeterminism) leg (the live carrier passes 20/20 consecutive targeted rounds, the flaky gate, 2027-01-02) |
| `crates/sdk-core/tests/integ_tests/workflow_tests/local_activities.rs::x_to_close_timeout` | `packages/core/local_activities_tests.blood::local_x_to_close_timeout` (manager, both cases) + `packages/core/core_tests_local_activity.blood::la_start_to_close_timeout_reports_a_failure_resolution` (worker, start case) | different — PARTIAL: the manager carries both timeout cases and the worker carries the start-to-close resolution (the M6 Lane 3 rows 4/5 book the sibling fns); missing the worker-level SCHEDULE-to-close leg and the lang-visible `TimeoutType` assertion (ScheduleToClose vs StartToClose — the port asserts "Failed" status only) |
| `crates/sdk-core/tests/integ_tests/workflow_tests/local_activities.rs::local_act_retry_timer_backoff` | `packages/sdk/event_groups_tests.blood::local_activity_backoff_uses_timer_and_retry_chain` | different — PARTIAL: the SDK-layer chain (DoBackoff → StartTimer → retry with attempt 2 + origin {seq, activity_id}) carries the scenario; its oracle is workflow_context.rs `LATimerBackoffFut`; missing the two HISTORY-level backoff markers and the replay leg |
| `crates/sdk-core/tests/integ_tests/workflow_tests/local_activities.rs::test_schedule_to_start_timeout` | `packages/core/core_tests_local_activity.blood::la_schedule_to_start_timeout_reports_a_failure_resolution` | different — PARTIAL: the Failed-resolution + never-dispatched are carried at the worker level (the manager `sched_to_start_timeout` is the oracle; the M6 Lane 3 table books the leg); missing the ScheduleToStart timeout-type and the failure activity_type assertions |
| `crates/sdk-core/tests/integ_tests/workflow_tests/local_activities.rs::local_act_retry_long_backoff_uses_timer` | `packages/sdk/event_groups_tests.blood::local_activity_backoff_uses_timer_and_retry_chain` + `packages/core/core_tests_local_activity.blood::la_backoff_above_the_local_retry_threshold_reports_a_backoff_to_lang` | different — the same scenario (a long backoff becomes a TIMER between the two LA markers, then retries) carried at the SDK command layer / core DoBackoff layer; the representation differs (lang commands vs history TimerStarted/TimestampFired events); the event_groups_tests.blood header names the `LATimerBackoffFut` oracle (M6 Lane 8 stage 6) |
| `crates/sdk-core/tests/integ_tests/workflow_tests/timers.rs::timer_cancel_workflow` | `packages/core/workflow_machines_tests.blood::timer_cancel` | different — the machine-level port carries the same scenario (StartTimer×2 → CancelTimer + Complete ride the completion); the port test books the SIBLING core_tests/workflow_tasks.rs::timer_cancel by name (the rows above); the core-driven dev-server leg itself stays integ residue |
| `crates/sdk-core/tests/integ_tests/workflow_tests/timers.rs::cancel_before_sent_to_server` | `packages/core/workflow_machines_tests.blood::cancel_timer_before_sent_wf_bridge` | different — the port test's own comment cites core_tests/workflow_tasks.rs::cancel_timer_before_sent_wf_bridge; the same observable (exactly one command, CompleteWorkflowExecution) via a direct machine drive + the Canceled/cancelled_before_sent state asserts, not the mock-worker lang run |
| `crates/sdk-core/tests/integ_tests/workflow_tests/timers.rs::timer_immediate_cancel_workflow` | `packages/core/workflow_machines_tests.blood::cancel_timer_before_sent_wf_bridge` | different — the same immediate-cancel-before-send scenario at the machine layer (as the row above); the port asserts the stronger dropped-command observable; the dev-server acceptance leg itself stays integ residue |
| `crates/sdk-core/tests/integ_tests/workflow_tests/signals.rs::external_workflow_signal` | `packages/core/hello_world_live_tests.blood` — `live: signal-external — a workflow signals a second workflow that waits for it, both complete` | matched — the same observable (the payload "hi!" is delivered, ResolveSignalExternal no-failure, both complete); the recorded harness adaptation in the test header + the sibling oracle citation (the sends_signal_to_other_wf family); the live leg passes 20/20 consecutive targeted rounds (the flaky gate, 2027-01-02) |
| `crates/sdk-core/tests/integ_tests/workflow_tests/upsert_search_attrs.rs::upsert_search_attrs_from_workflow` | `packages/core/live_feature_matrix_tests.blood` — `live: upsert-search-attributes — the patch machinery's upsert lands in the history as an event` | different — the live leg cites this fn as its oracle (the M6 table's "matched (with finding)" row) but proves the PATCH machinery's synthesized TemporalChangeVersion upsert; the lang custom-key UpsertWorkflowSearchAttributes command payloads are unasserted (the operator service is unported — FINDING 2); the live leg passes 20/20 consecutive targeted rounds (the flaky gate, 2027-01-02) |
| `crates/sdk-core/tests/integ_tests/workflow_tests/eager.rs::eager_wf_start` | `packages/core/worker_set_lifecycle_tests.blood::two_registered_workers_eager_start_dispatches_to_the_reserving_worker` + the file's `live: two workers registered on one task queue coexist and eager-start round-trips` | different — PARTIAL: the dispatch-to-reserving-worker bookkeeping (offline) + the live start success are carried; missing the `Some(eager_workflow_task)` assertion (the live leg tolerates its absence) and the eager WFT consumed by a poller / the wf completion (the live leg runs none); the live carrier passes 20/20 consecutive targeted rounds (the flaky gate, 2027-01-02) |
| `crates/sdk-core/src/core_tests/queries.rs::query_failure_because_nondeterminism` | `packages/core/core_queries_tests.blood::qx_query_failure_because_nondeterminism_legacy` + `qx_query_failure_because_nondeterminism_new` | matched — BOTH rstest cases ported; the failure is routed through the right RPC (legacy → the QUERY RPC fails with NonDeterministicError; new → a task failure), asserted via scripted RPC counts + the TMPRL1100 message (the mock-matcher adaptation is recorded in the tests) |
| `crates/common/src/envconfig.rs::test_load_client_config_profile_from_system_env_impl` | `packages/client/envconfig_tests.blood::test_load_client_config_profile_from_system_env` | matched — the port MERGES their wrapper + the `#[ignore]`ed impl (their wrapper re-runs the impl via a cargo subprocess; `Env.Fixed` replaces the subprocess race — recorded in the test comment and the standing ledger row); identical asserts (address/namespace load from the system env) |
| `crates/sdk-core/src/worker/workflow/mod.rs::payloads_too_large_wft_failure_is_retryable` | `packages/common/payload_limits_tests.blood::make_payloads_too_large_failure_is_retryable` | different — the builder moved to packages/common (the standing row names the move); the port asserts type + retryable + message (it ADDS a TMPRL1103 message assert upstream lacks); `force_cause` is pinned at the REPORT level instead — the port's `Failure` has no force_cause, the cause rides the WFT report (`gap_wft_limits_tests` carries it) |
| `crates/common/src/telemetry/otel.rs::default_resource_instance_service_name_default` | `packages/common/telemetry_options_tests.blood::a telemetry instance attaches the service name by default` (+ the constant pin `the service name is the upstream default`) | different — the same observable ("temporal-core-sdk" attached by default) but there is NO OTel SDK in the port: it asserts on `TelemetryInstance.default_kvs` (the oracle is the resource builder); the off-case is pinned too; the file header records the OTel adaptation |
| `crates/sdk-core/src/retry_logic.rs::no_non_retryable_application_failure` | `packages/core/core_tests_local_activity.blood::la_non_retryable_failure_is_reported_to_lang_without_a_retry` | different — the same scenario (a non_retryable AFI → NO retry) carried at the LA worker layer (resolution "Failed", no retry) instead of the pure unit; the port's unit fn has no direct test; NOT a false friend — the policy/failure shape (max_attempts 10, empty types list, non_retryable=true) matches retry_logic, not the types-list LA test (the port test's own comment cites the wrong oracle) |
| `crates/common-wasm/src/search_attributes.rs::decode_garbage_json_data` | `packages/common/payload_tests.blood::a json/plain payload with non-JSON data is an EncodingError` | different — the search_attributes module is deferred (the standing row), but its decode PURELY DELEGATES to the JSON converter, which the port asserts (→ EncodingError); the guessed carrier (binary/null → Null) is a false friend |
| `crates/common/src/telemetry/otel.rs::exponential_histogram_options_are_validated` | `packages/common/telemetry_options_tests.blood` — the three `base-2 exponential aggregation rejects …` tests (bucket overrides / empty name suffix / scale above the maximum) | different — PARTIAL: the port tests pin the invalid INPUT shapes only; the rejection VERDICT (the provider's `is_err`) is missing — no validator/provider exists in the port (the file header claims the rule "is asserted on the options", but the tests assert shapes; the `:125` guess is the DEFAULTS test) |
| `crates/sdk-core/src/worker/mod.rs::rejects_versioning_behavior_when_versioning_off` | `packages/core/worker_tests.blood::worker_deployment_based_rejects_a_default_behavior_without_versioning` | different — PARTIAL: the port asserts `.Err(_)` only; upstream ALSO pins the message substring ("default_versioning_behavior must be None"); the port's validate emits the same message (worker.blood) but untested |
| `crates/workflow/src/workflow_context.rs::continue_as_new_preserves_explicit_empty_search_attributes` | `packages/sdk/clear_search_attrs_live_tests.blood` — `live: clear_search_attributes_on_continue_as_new — a CAN with empty search attributes clears the run's view` | different — PARTIAL: the live leg (oracle: the INTEG namesake) asserts the continued run's VIEW; the offline command-level pin (the terminated command's `attributes.search_attributes == Some(empty)`, empty-vs-unset) is missing — the distinction is pinned offline only at the START wire (client_lib_tests); augment fills only when `.None` (workflow_machines); the live carrier passes 20/20 consecutive targeted rounds (the flaky gate, 2027-01-02) |
| `crates/sdk-core/tests/integ_tests/client_tests.rs::grpc_compression` | `packages/client/live_integ_tests.blood` — `live integ: grpc_compression — the server compresses its response only when asked` | different — the standing "10 ported legs" table already records this verdict for Part 1 (its `shared_tests::` citation shape does not join-book; this row books the DECLARED fn); the port's grpc layer consumes grpc-encoding as a protocol header → the leg asserts the behavioural round-trip (stronger; dated 2027-01-01); the request-side wire-level half (the fake-server fallback legs) stays deferred (the live_integ tail). The live leg passes 20/20 consecutive targeted rounds (the flaky gate, 2027-01-02) |
| `crates/sdk-core/tests/integ_tests/worker_tests.rs::shutdown_worker_not_retried` | `packages/client/worker_shutdown_rpc_tests.blood::shutdown_worker_is_not_retried_under_the_no_retries_override` (+ the mirror `shutdown_worker_would_be_retried_without_the_override`) | different — the same observable (one ShutdownWorker attempt) at the RPC lane: the scripted GrpcCaller + the per-call CallControls override instead of their fake server + the worker shutdown path; the no-retries policy stays at the CALL site (the dated divergence, 2027-01-01); the core-side caller is unlanded |
| `crates/sdk-core/tests/integ_tests/worker_tests.rs::grpc_message_too_large_test` | `packages/core/gap_wft_limits_tests.blood::grpc_message_too_large_doesnt_spam_task_fails` | different — the scenario (a 5MB result must not spam the task fails) carried at the MOCK layer; the prom metric counter + the server-terminate alternative deferred (the file header: the fail tally is the doesn't-spam oracle); the standing row books the SIBLING core_tests fn — this row books the worker_tests.rs one (the cloud_tests.rs namesake stays in the exclusion bucket) |
| `crates/client/src/lib.rs::signal_with_start_workflow_encodes_memo` | `packages/client/signal_with_start_tests.blood::signal_with_start_workflow_composes_the_start_request_end_to_end` | matched — the memo reaches the composed request (memo.fields[0].key == "note"), asserted end-to-end through the scripted caller; the standing unlock table books the substrate landed; the codec layer is recorded absent (upstream's XorCodec round-trip has no port counterpart — "no codec layer"); the guessed `:145` is the failure SIBLING |
| `crates/sdk-core/tests/integ_tests/heartbeat_tests.rs::activity_heartbeat` | `packages/core/hello_world_live_tests.blood` — `live: hello-world mini-runner — Blood worker and Blood starter, one activity, end to end` | different — PARTIAL: the hello-world live leg carries the schedule/poll/complete/resolve lifecycle (its oracle is the hello_world example, NOT this fn); missing the heartbeat loop / the no-timeout claim (20 heartbeats @100ms); the guessed core_activity_tasks carrier ports core_tests/activity_tasks.rs — a false friend; M6-PLAN heartbeat_tests.rs NOT STARTED |
| `crates/sdk-core/tests/integ_tests/update_tests.rs::update_with_start` | `packages/client/update_with_start_tests.blood` (the three lib.rs unit legs) + `packages/client/client_errors_tests.blood` (the error reconstruction) | different — PARTIAL: the port composes the UseExisting policy field + the execute result + the acceptance loop + the error shapes; missing the LIVE conflict-policy behaviour (the UseExisting result against an existing run; the fresh-run get_result) — the rstest's 4 cases are half-carried; the guessed update_handle_tests `:632` is the options conversion |
| `crates/sdk-core/tests/integ_tests/pagination_tests.rs::extreme_pagination_doesnt_drop_wft_events_worker` | `packages/core/history_paginator_tests.blood::extreme_pagination_doesnt_drop_wft_events_paginator` | different — PARTIAL: the port test ports the SIBLING history_update.rs paginator fn and carries the SAME fixture (asserting both WFT sequences extract intact); missing the worker-level delivery (the sig_ctr == 6 claim); M6-PLAN pagination_tests.rs NOT STARTED — same scenario, different harness/layer |
| `crates/sdk-core/tests/integ_tests/metrics_tests.rs::sticky_queue_label_strategy` | `packages/common/telemetry_options_tests.blood::the task queue label strategy defaults to use-normal` | different — PARTIAL: the port pins the type + the DEFAULT only; the label behaviour under both strategies (the rstest's UseNormal/UseNormalAndSticky cases) is missing — "no prometheus/otel exporter for these legs to assert" (the standing metrics row); a DEFAULTS test is not the INTEG strategy leg |
| `crates/sdk-core/tests/integ_tests/workflow_tests/activities.rs::activity_cancellation_abandon` | `packages/core/core_tests_workflow_tasks.blood::wt_scheduled_activity_cancellation_abandon` | different — PARTIAL: the wt_ leg is the SIGNAL-driven core_tests/workflow_tasks.rs::scheduled_activity_cancellation_abandon port (the file header names it); missing the dev-server leg's observables — the activity-task Start poll, the FireTimer assert, the immediate-activation timing. The name collision is the ruler's trap: the integ activity_cancellation_* legs are TIMER-driven dev-server legs, not the wt_ family's oracle |
| `crates/sdk-core/tests/integ_tests/workflow_tests/activities.rs::activity_cancellation_try_cancel` | `packages/core/core_tests_workflow_tasks.blood::wt_scheduled_activity_cancellation_try_cancel` | different — PARTIAL: as above — the wt_ leg ports the core_tests signal-driven sibling; missing the dev-server leg's activity-task + FireTimer + immediate-activation observables |
| `crates/sdk-core/tests/integ_tests/workflow_tests/activities.rs::activity_workflow` | `packages/core/hello_world_live_tests.blood` — `live: hello-world mini-runner — Blood worker and Blood starter, one activity, end to end` (+ `core_tests_workflow_tasks.blood::wt_single_activity_completion`, `workflow_machines_tests.blood::single_activity_completion`) | different — PARTIAL: the mini-runner carries the dev-server flow + the activity_type/input asserts (live-gated; 20/20 the flaky gate); missing the Start.run_id-empty + the scheduled_event_id ↔ history event-id correspondence |
| `crates/sdk-core/tests/integ_tests/workflow_tests/activities.rs::one_activity_only` | `packages/sdk/hello_world_live_tests.blood` — `live: lang-defined hello-world runs through core without the test playing lang` | matched — the same mechanism (SDK worker + dev server + the result assert); live-gated; the echo→greet substitution is cosmetic; the typed/untyped split collapses port-side; the live carrier passes 20/20 consecutive targeted rounds (the flaky gate, 2027-01-02) |
| `crates/sdk-core/tests/integ_tests/workflow_tests/activities.rs::untyped_activity_only` | `packages/sdk/hello_world_live_tests.blood` (the same live carrier as one_activity_only) | different — the raw round trip is carried, but the leg's namesake path isn't: the `UntypedActivity` marker (sdk/activities.blood) drives no test; all activities go typed `ActivityRef<In,Out>`; API-AUDIT §3.3: activity_definition absent/deferred |
| `crates/sdk-core/tests/integ_tests/workflow_tests/activities.rs::activity_failure_includes_latest_heartbeat_on_retry` | `packages/core/activity_heartbeat_tests.blood::complete_act_with_fail_includes_latest_heartbeat` (+ `core_activity_tasks_tests.blood::activity_cancellation_still_flushes_latest_heartbeat`, the oversized_* family) | different — PARTIAL: "the latest heartbeat rides the completion" is carried at the WORKER level (the ports of core_tests/activity_tasks.rs); missing the retry Start-task carrying the latest heartbeat + the post-retry resolution on the dev-server leg |
| `crates/sdk-core/tests/integ_tests/workflow_tests/activities.rs::activity_cancellation_wait_cancellation_completed` | `packages/core/core_tests_workflow_tasks.blood::wt_scheduled_activity_cancellation_wait_for_cancellation` (+ the started variant) | different — PARTIAL: the wt_ legs port the core_tests signal-driven wait-for-cancellation ladder; missing the dev-server leg + the activity-task cancel_from_details completion |
| `crates/sdk-core/tests/integ_tests/workflow_tests/activities.rs::activity_non_retryable_failure` | `packages/core/workflow_machines_tests.blood::single_activity_completion_failure` (+ `core_tests_workflow_tasks.blood::wt_single_activity_completion_failure`) | different — PARTIAL: the machine/wt legs assert the failed ResolveActivity + the "Activity task failed" message; missing the ActivityFailureInfo details + the NonRetryableFailure retry state on the dev-server leg |
| `crates/sdk-core/tests/integ_tests/workflow_tests/child_workflows.rs::cancel_child_before_started_event` | `packages/core/canned_histories_tests.blood::canned_cancel_child_workflow_before_started_event_builds_a_balanced_history` (+ `packages/core/machines_tests.blood::cancel_in_start_event_recorded`) | different — PARTIAL: the fixture smoke + the machine transition (the port of the child_workflow_state_machine.rs unit) carry the mechanics; missing the worker-driven 3-activation choreography leg |
| `crates/sdk-core/tests/integ_tests/workflow_tests/child_workflows.rs::cancel_child_workflow` | `packages/core/core_tests_child_workflows.blood::cw_child_workflow_cancelled_resolves_the_child` | different — the same canned history + choreography, but the leg asserts the CORE resolution (ResolveChildWorkflowExecution Cancelled via the pull-driven mock harness — the file header records the driver adaptation); the lang-level Failed(cancelled) wrapper + raw_details-none are absent |
| `crates/sdk-core/tests/integ_tests/workflow_tests/child_workflows.rs::signal_child_workflow` | `packages/core/live_feature_matrix_tests.blood` — `live: external signal to a child — the parent signals its child, the child's history shows it` | different — the port carries the scenario LIVE (signal_sent/resolved, child_done — the full lifecycle) but the mechanism differs: the dev-server mini-runner plays lang vs the mock worker driving a lang wf; the rstest serial/parallel enumeration collapses; the live carrier passes 20/20 consecutive targeted rounds (the flaky gate, 2027-01-02) |
| `crates/sdk-core/tests/integ_tests/workflow_tests/child_workflows.rs::single_child_workflow_start_fail` | `packages/core/core_tests_child_workflows.blood::cw_child_workflow_start_fail_resolves_the_start` | matched — the test header cites this exact integ fn; the same history + observables (the start resolves Failed → complete) on an offline mock harness; the asserter-data adaptation is recorded in the cw_ file header |
| `crates/sdk-core/tests/integ_tests/workflow_tests/child_workflows.rs::cancel_child_workflow_with_details` | `packages/core/core_tests_child_workflows.blood::cw_child_workflow_cancelled_resolves_the_child` (+ `packages/sdk/command_surface_tests.blood::await_child_result decodes the child's result`, the Cancelled arm) | different — PARTIAL: the cancelled-resolution is carried; missing the cancellation-details round trip — the port's ChildResultOutcome.Cancelled carries only message (runtime_model.blood) |
| `crates/sdk-core/tests/integ_tests/workflow_tests/event_groups.rs::event_groups_continue_as_new` | `packages/sdk/event_groups_tests.blood::continue_as_new_merges_scope_and_direct_event_groups` | different — PARTIAL: the port test is the workflow_context.rs::continue_as_new unit-leg port (the command-level CAN merge — the M6 stage-6 row, matched); missing the history-event label (the M3 note: the history-level legs are unported) |
| `crates/sdk-core/tests/integ_tests/workflow_tests/event_groups.rs::event_groups_child_workflow_cancel` | `packages/core/event_groups_tests.blood::cancel_child_workflow_command_is_annotated` (+ `packages/core/core_tests_child_workflows.blood::cw_cancel_child_workflow_command_is_annotated`) | different — PARTIAL: the port tests the core_tests/event_groups.rs leg (the cancel command carries the inherited/explicit group); missing the scope+direct MERGE on the start + cancel history events |
| `crates/sdk-core/tests/integ_tests/workflow_tests/event_groups.rs::event_groups_child_workflow_signal` | `packages/sdk/command_surface_tests.blood::signal_workflow maps child and external targets to commands` (+ the live feature-matrix child-signal leg) | different — PARTIAL: the signal command mapping + the live delivery are carried; missing: NO leg asserts markers on the signal (command or history) — the merged label set + the unlabeled start |
| `crates/sdk-core/tests/integ_tests/workflow_tests/event_groups.rs::event_groups_timer_commands` | `packages/sdk/event_groups_tests.blood::event_groups_markers_on_start_timer` | different — PARTIAL: the port is the pass_event_group_markers_on_start_timer leg (the single-group marker on the StartTimer COMMAND — the M6 stage-6 row); missing the history label sets + the TimerCanceled + the cancelled-timer observables |
| `crates/sdk-core/tests/integ_tests/worker_tests.rs::oversize_grpc_message` | `packages/core/gap_wft_limits_tests.blood::grpc_message_too_large_doesnt_spam_task_fails` | different — PARTIAL: the port carries the GrpcMessageTooLarge cause + the report-once behaviour via injected rejections (ports the core_tests/workflow_tasks.rs namesake — the standing row); missing the genuine 5 MB trigger, the oversize event, the metric count (deferred with the WFT metrics) |
| `crates/sdk-core/tests/integ_tests/workflow_tests/local_activities.rs::local_act_fanout` | `packages/core/core_tests_local_activity.blood::la_two_activities_in_one_task_are_both_dispatched` (+ the slot-gate leg) | different — PARTIAL: multi-LA dispatch+resolve is carried at scale 2; missing the 50-way join_all fanout, the tuner slot pressure, run-to-done |
| `crates/sdk-core/tests/integ_tests/workflow_tests/signals.rs::sends_signal_with_create_wf` | `packages/client/signal_with_start_tests.blood::signal_with_start_workflow_composes_the_start_request_end_to_end` | different — PARTIAL: the port carries the client-side request composition (scripted RPC); missing the worker-driven signal delivery + completion |
| `crates/sdk-core/tests/integ_tests/workflow_tests/activities.rs::activity_non_retryable_failure_with_error` | `packages/core/workflow_machines_tests.blood::single_activity_completion_failure` | different — PARTIAL: the failed-activity resolution ("Activity task failed") is carried via history; the production `activity_new_failure` exists (activity_machine.blood); missing the live-completion path + the retry_state/event-id/identity shape |
| `crates/sdk-core/tests/integ_tests/workflow_tests/local_activities.rs::local_activity_after_wf_complete_is_discarded` | `packages/core/core_tests_local_activity.blood::la_workflow_completion_is_held_while_the_activity_is_outstanding` | different — PARTIAL: hold-while-outstanding + late-resolution discard carried (run_cache_tests carries the marker+CWE sequences); missing the 2-LA command-pair assert + the heartbeat-replay case |
| `crates/common-wasm/src/data_converters/transfer_types.rs::transfer_values_round_trip_through_raw_value` | `packages/common/payload_tests.blood::RawValue wraps payloads and defers deserialization` | different — PARTIAL: the RawValue round-trip is carried (from_json/to_json — the ported RawValue API, data_converters.rs oracle); missing the transfer converter seam (the explicit-converter from_value + the transfer newtypes) |
| `crates/client/src/activity/activity_handle.rs::describe_leaves_references_to_the_accessor_that_reads_them` | `packages/client/activity_surface_tests.blood::describe_sends_the_include_flags_and_reads_status_input_and_outcome` | different — PARTIAL: Describe + the accessors carried; the reference leg stays deferred (the standing row names it: `retrieve_external_payloads` / `ExternalStorageError::NotConfigured` not ported); the schedule sibling carries the analogue (schedule_tests, "different") |
| `crates/sdk-core/src/worker/mod.rs::activity_timeouts_maintain_permit` | `packages/core/core_activity_tasks_tests.blood::activity_poll_timeout_retries` | different — PARTIAL: the sibling port (ports the core_tests/activity_tasks.rs namesake) carries the same accounting behaviourally ("their permit drops on an empty poll, so one slot suffices"); missing the direct unused_permits assert + the 5-cap config |
| `crates/sdk-core/tests/integ_tests/ephemeral_server_tests.rs::test_workflow_environment_local` | `packages/client/worker_registry_tests.blood::registry_keeps_one_provider_per_namespace` | different — PARTIAL: the registry leg carries the "Worker not found" (NotRegistered) observable; the sdk live lanes carry run_until_completions; missing the WorkflowEnvironment start/shutdown + the run_until flow |
| `crates/sdk-core/tests/integ_tests/workflow_tests/client_interactions.rs::static_summary_and_details_visible_after_start` | `packages/client/client_lib_tests.blood::start_workflow_encodes_user_metadata_with_codec_the_summary_and_details_decode_back` (+ the describe-side decode leg, client_workflow_handle_tests) | different — PARTIAL: the port carries both halves at the scripted layer (the start-side encode + the describe-side decode); missing the worker-driven end-to-end |
| `crates/sdk-core/tests/integ_tests/workflow_tests/local_activities.rs::local_act_command_immediately_follows_la_marker` | `packages/core/core_tests_local_activity.blood::la_resolution_records_a_local_activity_marker_command` | different — PARTIAL: the live-path marker command + the marker replay positions carried (gap_la_marker_tests); missing the cache-off replay repro (marker + following-command ordering, max_cached_workflows=0) |
| `crates/sdk-core/tests/integ_tests/workflow_tests/local_activities.rs::old_batched_local_activity_history_replays` | `packages/core/replay_tests.blood::local_activity_fanout_replay` | different — PARTIAL: the old-format batched replay via the manager driver (the rp_fanout_case legacy cases — ports managed_run.rs::local_activity_fanout_replay); missing the intercepted-worker form + the 2-then-1 in-activation ordering assert |
| `crates/sdk-core/tests/integ_tests/workflow_tests/upsert_search_attrs.rs::sends_upsert` | `packages/core/live_feature_matrix_tests.blood` — `live: upsert-search-attributes — the patch machinery's upsert lands in the history as an event` (+ `machines_tests.blood::upsert_search_attrs_sm`, the upsert machinery) | different — PARTIAL: the upsert machinery + the live upsert-event leg via the PATCH path carried (ports upsert_search_attrs_from_workflow — the row above); missing the lang-issued custom-key upsert (the operator service unported — bare dev server rejects it), the CAN round, the describe assert; the live carrier passes 20/20 consecutive targeted rounds (the flaky gate, 2027-01-02) |

### The leg-adjudication deferred bookings — the (v) items whose symbol this lane named (2027-01-02, branch `feat/leg-adjudication`)

**Why these rows exist.** The same adjudication's not-landed outcomes: each names the blocking
symbol, so the fuzzy tail item becomes a counted `deferred` row (the 21-legs table's rule:
every known-unlanded leg names its blocker). The fns stay bucket (v) — booked-as-deferred,
not landed — but the row is a name, not a shrug. The one already-RULED top-band candidate
(`workflow_execution.rs::setters_update_raw_proto`, #136's false-name-hit) gets NO row here —
a row naming it would steal the retry-policy namesake from bucket (ii) through the join; its
symbol is named in the rates section instead: the `WorkflowExecution` wrapper type (setters +
`.raw()`) is not ported. Three more of this tranche's not-landed fns get NO row here either:
`standalone_activity_tests.rs::describe`, `::get_result` and `::terminate` are ALREADY booked
as deferred by the standing legs table (the worker gap: `Worker.run_until_completions` counts
workflow completions only; `RegisteredActivity.run` is not Shareable) — the adjudication
agrees with the standing rows, and a second row would double-book. Three more from the unit
tranche: `worker/heartbeat.rs::worker_command_cancel_activity` and the two tuner fns
(`tuner_holder_options_nexus_resource_based`, `tuner_holder_options_nexus_custom`) are ALREADY
booked as deferred by the standing heartbeat/tuner rows (the nexus command poller; the
`Custom` trait-object variant "is not a variant") — same rule, no double-book. Two more from
the client/misc tranche: `worker_heartbeat_tests.rs::docker_worker_heartbeat_basic` +
`::worker_heartbeat_without_exporter` are ALREADY booked as deferred by the standing
9-integ-legs row (the skip stubs' own blockers: the PluginInfo/StorageDriverInfo heartbeat
collection + the docker OTEL exporter) — same rule, no double-book. One more from the
mid-band sample: `worker/tuner.rs::tuner_holder_options_all_slot_types` is ALREADY booked
as deferred by the standing tuner row (the resource-based supplier / RealSysInfo blocker) —
same rule, no double-book.

| their leg | ours | status |
|---|---|---|
| `crates/sdk-core/tests/integ_tests/workflow_tests/nexus.rs::nexus_cancel_before_start` | — | deferred — the blocker: NexusOperationMachine + start_nexus_operation + mk_nexus_endpoint — no Nexus machine in packages/core; Nexus is PHASED by decision (docs/NEXUS-SCOPE.md, 2027-01-01; the "Nexus legs — 60 fns — deferred" row) |
| `crates/sdk-core/tests/integ_tests/workflow_tests/resets.rs::reset_workflow` | — | deferred — the blocker: Client.reset_workflow_execution — "the client slice has no reset_workflow_execution" (packages/sdk/replay_tests.blood); M6-PLAN.md "reset (client) — NOT STARTED" |
| `crates/workflow/src/workflow_context/options/nexus.rs::cancellation_defaults_to_wait_for_completion` | — | deferred — the blocker: the workflow-context nexus options surface (NexusOperationOptions — Lane 6's standing row); the enum + `Default` exist (nexus.pb.blood) but nothing pins them; the guessed carrier (child_workflow_cancellation_defaults…) ports the CHILD-workflow options fn — a false friend |
| `crates/sdk-core/src/worker/nexus.rs::payloads_too_large_nexus_failure_is_retryable` | — | deferred — the blocker: the nexus worker-task surface (NexusTaskFailure / payloads_too_large_nexus_failure) — M6-PLAN "NOT STARTED"; Nexus is PHASED by decision (NEXUS-SCOPE) |
| `crates/workflow/src/workflow_context.rs::named_random_streams_are_isolated` | — | deferred — the blocker: `WorkflowContext.random_stream(name)` — the port carries only the single unnamed `random` (workflow_context.blood; the residue row); the guessed carrier asserts the CAN-reseeding CAUSE, not the named-stream draws (the dated divergence) |
| `crates/sdk-core/tests/integ_tests/client_tests.rs::can_use_retry_raw_client` | — | deferred — the blocker: the public DescribeNamespace surface (DescribeNamespace has no `Client.*` wrapper — the registry uses it internally only; the SUPERSEDED note of 2027-01-01); already deferred by name in the standing "Deferred (blocked)" section — this row makes it COUNTED; the guessed can_use_retry_client carrier is the OTHER fn (CountWorkflowExecutions shape) |
| `crates/sdk-core/tests/integ_tests/visibility_tests.rs::client_describe_namespace` | — | deferred — the blocker: the public DescribeNamespace surface (as can_use_retry_raw_client); already deferred by name in the standing "Deferred (blocked)" section — this row makes it COUNTED; the guessed replay_tests `:714` carrier ports src/replay/mod.rs — a false friend |
| `crates/sdk-core/tests/integ_tests/update_tests.rs::update_after_empty_wft` | — | deferred — the blocker: the dev-server CoreWfStarter update lane (the update_tests.rs residue, the standing deferred row); the port's live update legs are the hello-world family; the guessed history_update_tests `:358` carrier ports the update_accepted_after_empty_wft CHUNKING test — a false friend |
| `crates/sdk-core/tests/integ_tests/update_tests.rs::task_failure_after_update` | — | deferred — the blocker: the dev-server update lane (as above) — the port's update legs carry the PROTOCOL family, not the task-failure family; the guessed update_cancel_patch_tests `:564` carrier ports update_fail_sdk — a false friend |
| `crates/sdk-core/tests/integ_tests/update_tests.rs::task_failure_during_validation` | — | deferred — the blocker: the dev-server update lane; the port's validator leg is update_rejection_sdk (Err-rejection, not a panic); the guessed run_cache_tests `:855` carrier ports core_tests/workflow_tasks.rs — a false friend |
| `crates/sdk-core/tests/integ_tests/pagination_tests.rs::weird_pagination_doesnt_drop_wft_events` | — | deferred — the blocker: the worker-level pagination delivery leg (M6-PLAN pagination_tests.rs NOT STARTED); the port carries only the paginator layer (the history_update.rs ports); no sig_ctr-style delivery leg exists for the weird fixture |
| `crates/sdk-core/tests/integ_tests/metrics_tests.rs::resource_based_tuner_metrics` | — | deferred — the blockers: the prometheus exporter / CoreMeter wiring (the standing metrics row: the port's telemetry lane is `std.Log`) + the ResourceBasedSlotSupplier / RealSysInfo (no sysinfo pkg); the guessed tuner_tests `:37` carrier validates the resource_based_config rule — a false friend |
| `crates/sdk-core/tests/integ_tests/worker_versioning_tests.rs::child_workflow_versioning_override` | — | deferred — the blockers: SetWorkerDeploymentCurrentVersion / DescribeWorkerDeployment / routing RPCs + the two-worker deployment lane (M6-PLAN NOT STARTED); the guessed machines_tests `:1991` carrier ports the child_workflow_state_machine.rs machine fn — a false friend |
| `crates/sdk-core/tests/integ_tests/workflow_tests/activities.rs::activity_retry` | — | deferred — the blocker: the remote-activity retry leg — the port's retry coverage is LA-only (`worker_tests.blood::a_retry_that_core_runs_keeps_the_dispatching_task`, the la_retry_* family); the activities.rs residue is booked "dev-server legs beyond the live lane" (the standing row); the guessed LA-backoff-chain carrier is a FALSE FRIEND (a different upstream scenario) |
| `crates/sdk-core/tests/integ_tests/workflow_tests/activities.rs::async_activity_completion_workflow` | — | deferred — the blocker: `AsyncActivityHandle` / `Client.get_async_activity_handle` — recorded unported (the activity_task_token_rpc_tests.blood header; API-AUDIT async_activity_handle ~0-1/3); the task-token RPC arm is ported as a bare request only |
| `crates/sdk-core/tests/integ_tests/workflow_tests/activities.rs::pass_activity_summary_to_metadata` | — | deferred — the blocker: `ActivityOptions.summary` — the deferred field (options.blood: "Deferred: … summary …"; "no oracle leg reads them"); the ported pass_timer_summary_to_metadata is a DIFFERENT fn (workflow_tests.rs, TIMER) — a false friend |
| `crates/sdk-core/tests/integ_tests/workflow_tests/child_workflows.rs::child_workflow_cancellation_propigates` | — | deferred — the blocker: the child-failure failure TREE — the port's ResolvedChild.Failed carries only message (runtime_model.blood); the wrapper accessors + the cause chain + the grandchild tier have no counterpart |
| `crates/sdk-core/tests/integ_tests/workflow_tests/child_workflows.rs::cancel_child_wf_before_started_event_real_server` | — | deferred — the blocker: the live race leg — the port's child-cancel live leg (the feature matrix) sequences the cancel AFTER the child's WFT#1 completes; no leg asserts the WFT-failure-shape + replay observables |
| `crates/client/src/dns.rs::disabled_returns_none` | — | deferred — the blocker: the DnsLoadBalancingOptions / validate_and_get_dns_lb surface — the unlock table names the ten dns.rs tests not ported (client/options.blood); the guessed schedule_tests carrier is another file's port (the "returns_none" name overlap) — a false friend |
| `crates/common-wasm/src/external_storage.rs::a_limit_of_zero_is_rejected` | — | deferred — the blocker: ExternalStorageConcurrency — no such type in packages/common; the external-storage cluster deferred (the standing row); the guessed worker_tests carrier is the WorkerConfig sticky/slot rule — a false friend |
| `crates/sdk-core/tests/integ_tests/ephemeral_server_tests.rs::test_server_default` | — | deferred — the blocker: the Ephemeral-server module unported (the live lane uses an EXTERNAL temporal server start-dev); the unlock table names it "Lane 10 candidate"; the guessed envconfig carrier is the profile config — a false friend |
| `crates/common-wasm/src/data_converters/transfer_types.rs::transfer_conversion_errors_are_reported_as_encoding_errors` | — | deferred — the blocker: the transfer_types module absent (API-AUDIT; M6-PLAN "8 missing"); the port's EncodingError has no source chain; the guessed client_workflow_handle carrier ports workflow_handle.rs — a false friend |
| `crates/client/src/replaceable.rs::client_replaced_from_multiple_threads` | — | deferred — the blocker: SharedReplaceableClient — no SharedReplaceable in packages/client; the unlock table names the three replaceable.rs tests not ported; the guessed envconfig carrier is the TOML parsing — a false friend |
| `crates/common-wasm/src/data_converters.rs::multi_args_round_trip` | — | deferred — the blocker: the converter-trait tuple / MultiArgs decoding ("MultiArgs2 ... stays with the converter trait" — the standing row); the guessed protos_tests carrier is the codegen smoke — a false friend |
| `crates/sdk/src/lib.rs::child_start_targets_the_child_in_its_namespace` | — | deferred — the blocker: RunStoreTargets::for_command / CommandStoreTargets — the StoreTarget type exists (log_export.blood) but the command-resolution walk does not; the guessed command_surface carrier is the child-start resolution leg — a false friend |
| `crates/sdk-core/src/core_tests/workers.rs::nexus_start_operation_failure_with_application_failure_info` | — | deferred — the blocker: the Nexus task RPCs deferred with the subsystem (worker_client.blood: "Ten RPCs, not sixteen"); Nexus is PHASED by decision (NEXUS-SCOPE); the guessed failure_tests carrier is the decode core — a false friend |
| `crates/sdk-core/tests/integ_tests/plugin_tests.rs::plugins_configure_client_and_worker` | — | deferred — the blocker: the ClientPlugin trait + apply_*_plugins not ported (the standing row: "plugins ... deferred"; the sdk driver surface (plugin merge) deferred); the guessed worker_registry carrier is the replay skip check — a false friend |
| `crates/sdk-core/tests/integ_tests/worker_tests.rs::history_length_with_fail_and_timeout` | — | deferred — the blockers: the MockPollCfg has no UntilResolvedRaw delayed-fetch response (test_help.blood); no worker-level history_length leg anywhere in packages; the guessed canned_histories carrier is a builder test — a false friend |
| `crates/sdk-core/tests/integ_tests/workflow_tests/activities.rs::activity_interceptor_observes_activity_error` | — | deferred — the blocker: the Activity-inbound interceptor seam deferred (the standing row: "data hooks only"; the port's WorkerHookKind is Activation/Completion/Shutdown only — sdk/interceptors.blood); the guessed activity_surface carrier is the StartActivityError decoding — a false friend |
| `crates/sdk-core/tests/integ_tests/workflow_tests/nexus_typed.rs::nexus_typed` | — | deferred — the blocker: the Nexus machines unported (no Nexus machine in packages/core; NEXUS-SCOPE; the "Nexus legs — 60 fns — deferred" row); the guessed log_export carrier is the StoreTarget::nexus constructor — a false friend |

## M6 Lane 8 stage 6 — the event-groups half: context API, LA backoff chain, handler contract (2027-01-01, branch `feat/m6-lane8-stage6-event-groups`)

The lang-side event-group/annotation context API lands: every command option struct gains
`event_groups`, the context gains the `with_event_group(s)` / `with_implicit_inbound_event(_update)`
derivation family + `record_command`'s scope merge, the handler contract becomes `WorkflowFinish`
(handlers SCHEDULE — their implicit-handler leg), the LA timer-backoff chain
(`LATimerBackoffFut`) ports whole, and the remaining workflow_context + instance.rs legs whose
machinery already exists land. **The Nexus half is a pending scope decision — nothing Nexus is
ported** (the submission-boundary list below is what stays blocked on it).

Suite: **959 passed / 0 failed** offline (947 baseline + 12 new legs), **1000 passed / 0 failed**
under `TEMPORAL_LIVE=1` (the dev server on 127.0.0.1:7233 — the new live leg included); `blood
check` clean; `blood lint` **3** (baseline, 0 NEW).

| file | their source |
|---|---|
| `packages/sdk/workflows.blood` (+1592/-206) | `crates/workflow/src/workflow_context.rs` — the `with_event_group` family (@985-1030), `record_command`'s merge (@877), the options' `event_groups` fields (options.rs), `PatchedOptions`/`DeprecatePatchOptions`/`UpsertMemoOptions`/`UpsertSearchAttributesOptions`/`CancelChildWorkflowOptions` (@2196-2410), `force_task_fail`, the CAN merge (@2008), `local_activity_no_timer_retry` (@1583) + the `LATimerBackoffFut` chain (@3184-3340), `HANDLER_SEQ_BASE` |
| `packages/sdk/error.blood` (+6/-2) | `WorkflowYield.ContinueAsNew` gains `event_group_markers` (their `ContinueAsNewRequest`) |
| `packages/sdk/event_groups_tests.blood` (NEW, 1209 lines) | the legs below — `crates/sdk-core/tests/integ_tests/workflow_tests/event_groups.rs` + the workflow_context/instance unit legs |
| `packages/sdk/signal_query_tests.blood` (+10/-7), `update_cancel_patch_tests.blood` (+9/-6) | the six erased wrappers migrated to the `WorkflowFinish` contract (+ the `unit_finish_value` helper) |
| `packages/sdk/command_surface_tests.blood` (+5) | two tests' `release_opt(move opts.cancellation_token)` fixes (the token leaves the options on every exit path) |

### The handler contract — handlers SCHEDULE (their implicit-handler leg)

Their `event_groups_implicit_signal_and_update_handlers` schedules activities INSIDE signal/update
handlers — the port's handlers must return the commands they recorded. `SignalHandler.run` +
`UpdateHandler.run` now return `WorkflowFinish` (commands + value + the stage-6 merge-back
fields); `QueryHandler` stays `std.Result<Payload, WorkflowYield>`, validators stay
`std.Result<(), WorkflowYield>`. The wrapper pattern: `let value = ...; WorkflowFinish {
commands: std.mem.take(mut ctx.commands), value: value }` (unit handlers map via the new
`unit_finish_value`). Six existing wrappers migrated; the drive's handler commands ride in a NEW
bucket: **all job responses (incl. query responses) → handler commands (update-handler bucket
first, then signal-handler bucket) → execution commands → completion**.

### The ride order + `merge_execution_state`

`merge_execution_state(mut state, move finish) -> (commands, value, forced_failure)` mutates the
run state IN PLACE and CONSUMES the finish whole — a whole-struct move after piecemeal field
moves is rejected (`use_after_move`), and cloning `value` was avoided (WorkflowYield's
Clone-ability unknown). It merges the stage-6 bookkeeping back: `issued_ops` (the cached-future
guard + the handler seq cursor), the five cancelled lists, and the LA chain links (replaced by
`la_seq`). Callers: `drive` (`mut applied`), `dispatch_signals`/`dispatch_updates` (`mut state`).

### Token linearity (verified by compile)

Plain param = VIEW; `move t` = consume; `mut t` = mut borrow. Every exit path must consume the
linear token fields — the options' `cancellation_token` leaves the options BEFORE the resolution
check (their `opts.cancellation_token.take().unwrap_or_else(root)`); a no-`move` `match x` MOVES
x; `std.mem.take(mut field)` keeps the struct WHOLE (the key to whole-struct moves after field
extraction — the `start_child_workflow` pattern). The LA chain's two handles (the timer's + the
retry recursion's SPARE — their `self.cancellation_token.clone()` on every poll) ride the new
`TokenHandles` struct + `clone_token_handles` so each field moves separately.

### The handler seq space — `HANDLER_SEQ_BASE: u32 = 1000`

`handler_context_from` seeds ALL five counters at the base + `state.handler_seq_cursor`;
`merge_execution_state` advances the cursor (`op_seq - 999`) for ops at/above the base. The MAIN
context restarts at 1 every execution (the replay determinism). **Divergence (dated): theirs
continues ONE shared counter** with the main routine's — the base is internal-only, the seqs
appear in no leg assertion.

### The LA timer-backoff chain (`LATimerBackoffFut`)

`execute_local_activity` → resolution branch (a `.Backoff` resolution → `la_backoff_chain`; else
`resolved_to_value`) → link branch (`find_la_backoff` → chain) → issue side. `la_backoff_chain`
creates the link on first reach (timer_seq = next_timer_seq, retry_seq = next_activity_seq
RESERVED — their shared-counter consumption replayed), runs the backoff timer through the `timer`
method at the link's FIXED seq (NO save/restore — the counters restart every execution →
deterministic replay), and on fire runs `la_run_retry` at the reserved seq (advancing
`next_activity_seq` past it on BOTH resolution and record paths); a retry that BACKOFFS again
RECURSES the chain (the link follows: same `la_seq` slot, next-level seqs). Timer-cancelled →
`.Err(.Failed { "Activity cancelled" })` (their "Activity cancelled" Cancellation's house fold).
The backoff timer + the retry LA carry the LA's OWN event groups (their fut clones `la_opts`
onto every level).

### The FireTimer pre-mark + forced failure + CAN markers

- **FireTimer pre-mark**: swallow if the seq is in `cancelled_timers` OR (`state.cancelled` &&
  an ISSUED root-inheriting timer at that seq) — their instance.rs cancel-time marking; a
  same-activation `FireTimer` after `CancelWorkflow` is swallowed, the re-execution resolves
  `.Cancelled` with the one `CancelTimer`.
- **`forced_failure`**: `WorkflowFinish.forced_failure`; the drive checks it BEFORE the
  completion match — it WINS over a ready completion (the job responses + handler commands +
  the execution's commands still ride; `finished: false`, `failed_task: true`).
- **CAN markers**: `WorkflowYield.ContinueAsNew { attributes, event_group_markers }`; the drive
  passes both to `continue_as_new_command`.

### Parity — the stage-6 legs (their name → ours)

`packages/sdk/event_groups_tests.blood` (12 offline + 1 live):

| # | their test | ours | notes | status |
|---|---|---|---|---|
| 1 | `event_groups.rs::pass_event_group_markers_on_schedule_activity` | `event_groups_markers_on_schedule_activity` | the `ScheduleActivity` markers (+ the label payload); the completion carries NONE | different (name) |
| 2 | `event_groups.rs::pass_event_group_markers_on_start_child_workflow` | `event_groups_markers_on_start_child_workflow` | the `StartChildWorkflowExecution` markers; the start resolution completes | different (name) |
| 3 | `event_groups.rs::pass_event_group_markers_on_start_timer` | `event_groups_markers_on_start_timer` | the `StartTimer` markers; the fire completes | different (name) |
| 4 | `event_groups.rs::pass_event_group_markers_on_schedule_local_activity` | `event_groups_markers_on_schedule_local_activity` | the `ScheduleLocalActivity` markers; their `[RecordMarker, Complete]` completion's RecordMarker is the CORE machine's — matched by `la_resolution_records_a_local_activity_marker_command` (core_tests_local_activity) | different (name) |
| 5 | `event_groups.rs::event_groups_labels_scopes_and_aggregation`'s scoped/explicit family (command level) | `event_group_scope_merges_with_direct_command_groups` | the scope + direct merge (scope first, then direct); the scope-only command. Their HISTORY-level label/aggregation/codec legs stay matched at the CORE (`event_groups_tests.blood`, Lane 3) | different |
| 6 | `workflow_context.rs::invalid_inbound_event_id_isolates_from_enclosing_explicit` | same name | inbound id 0/-1 → NO markers (the enclosing scope does not leak); the plain scoped timer keeps its marker | matched |
| 7 | `workflow_context.rs::continue_as_new`'s merge (@2008) | `continue_as_new_merges_scope_and_direct_event_groups` | the CAN command carries `merge(scope, direct)`; TERMINAL | matched |
| 8 | `instance.rs::cancelled_timer_can_fire_in_same_activation` | same name | `[CancelWorkflow, FireTimer]` in ONE activation → the fire is pre-mark-swallowed; the run COMPLETES with the `.Cancelled` resolution + the one `CancelTimer` | matched |
| 9 | `instance.rs::forced_failure_set_during_ready_poll_wins_over_completion` | same name | the forced WFT failure WINS over the `.Ok` completion (`failed_task`, no completion command) | matched |
| 10 | `workflow_context.rs`'s `LATimerBackoffFut` chain (@3184-3340) + `local_activity_no_timer_retry` | `local_activity_backoff_uses_timer_and_retry_chain` | four drives: issue → `.Backoff` → timer at the reserved seq → fire → retry at the reserved seq (attempt 2 + original schedule time + origin) → the retry's resolution values the call site | matched |
| 11 | `workflow_context.rs::local_activity_token_cancels_retry_backoff_timer` (@4581) | `local_activity_token_cancels_the_backoff_timer` | the root-cancel variant (a detached per-call token does not survive activations — divergence below); the chain's timer resolves CANCELLED → "Activity cancelled" | different |
| 12 | `event_groups.rs::event_groups_implicit_signal_and_update_handlers`'s signal half | `implicit_signal_handler_commands_carry_the_inbound_event_marker` | the handler's activity command rides the IMPLICIT inbound-event scope (`e:5`) + its direct group; the handler-space seq (≥ the base) | different |
| 13 | `event_groups.rs::event_group_markers_persist_to_history_events`'s activity half | `live: event-group markers ride a live activity schedule into history` | the markers survive the round trip through the dev server into the history's `ActivityTaskScheduled` event. Their LA half needs the live LA machinery (the core-level persistence is already matched) | different |

> **2027-01-02 (the M3 marking lane) — the status column, and why these verdicts.**
> The 13 rows of this table were UNMARKED (the last cell was prose). 5 matched / 8 different,
> and every verdict rests on the TREE or on a dated divergence this section already records.
>
> **Rows 1–4 — `different (name)`.** The table's "same name" cell was WRONG, and the tree says
> so. Upstream's legs are `pass_event_group_markers_on_schedule_activity`,
> `…_on_start_child_workflow`, `…_on_start_timer`, `…_on_schedule_local_activity`
> (`crates/sdk-core/tests/integ_tests/workflow_tests/event_groups.rs` @76 and the three siblings);
> ours are `event_groups_markers_on_schedule_activity` etc.
> (`packages/sdk/event_groups_tests.blood` @205, @287, @357, @430) — the `pass_` prefix is
> dropped. The file's own section header says so ("The four oracle mock legs — their
> `pass_event_group_markers_on_*` family"), so the rename is deliberate, not a slip. The
> observable is the same leg; the NAME differs, which the Lane 1 table already records as
> `different (name)` (its row 9: "ours spells *origining*; upstream spells *originating*").
>
> **Row 5 — `different`.** The assertion LEVEL differs, and the table's own note about the
> CORE is not tree-proven. Upstream's `event_groups_labels_scopes_and_aggregation`
> (@507) asserts on HISTORY: the scheduled activity's LABEL IDS and the label payload BYTES
> (`c_label.metadata.get("encoding") == Some(b"json/plain")`, `c_label.data == b"\"ccc\""`).
> Our leg (`event_group_scope_merges_with_direct_command_groups`) asserts MARKER IDS on the
> COMMAND — the tree's own section comment says so ("their
> `event_groups_labels_scopes_and_aggregation`'s scoped/explicit family, COMMAND-LEVEL"), and
> the tree's helper comment says "the label payload gets its own assertion where it matters".
> The note's claim that the HISTORY-level label/aggregation/codec legs "stay matched at the
> CORE (`event_groups_tests.blood`, Lane 3)" does NOT hold in the tree: the core's file
> (`packages/core/event_groups_tests.blood`) covers `crates/workflow/src/event_groups.rs`'s
> UNIT tests plus the `crates/sdk-core/src/core_tests/event_groups.rs` worker-driven legs
> (the cancel/annotate family) — five declarations, none of them the SDK integ
> labels/scopes/aggregation/codec legs. Those history-level legs are not ported by name
> anywhere in `packages/`.
>
> **Rows 6, 7, 8, 9 — `matched`.** All four are ported BY NAME, and the observables are the
> ones upstream asserts:
> - row 6 — `event_groups_tests.blood:562` declares
>   `test "invalid_inbound_event_id_isolates_from_enclosing_explicit"` (upstream
>   `workflow_context.rs` @4646). Upstream asserts three timers — the first two with EMPTY
>   markers, the third carrying "outside"; ours asserts exactly that.
> - row 7 — `event_groups_tests.blood:620` declares
>   `test "continue_as_new_merges_scope_and_direct_event_groups"`, which is ALSO upstream's
>   test name (`workflow_context.rs` @5350). Upstream collects the CAN command's marker ids
>   into a set and asserts `{direct-id, scope-id}`; ours asserts the same two ids (scope
>   first, then direct).
> - row 8 — `event_groups_tests.blood:679` declares
>   `test "cancelled_timer_can_fire_in_same_activation"` (upstream `runtime/instance.rs`
>   @1268): the routine blocks, then `[CancelWorkflow, FireTimer]` in ONE activation, and the
>   timer resolves `.Cancelled`.
> - row 9 — `event_groups_tests.blood:760` declares
>   `test "forced_failure_set_during_ready_poll_wins_over_completion"` (upstream
>   `runtime/instance.rs` @1666): upstream asserts `TaskFailed(failure)` with the message
>   "forced failure"; ours asserts `failed_task` + `task_failure_message == "forced failure"`
>   + no completion command.
>
> **Row 10 — `matched`.** `event_groups_tests.blood:819` declares the leg, and the chain's
> mechanics are upstream's: the `.Backoff` resolution schedules the backoff timer at the
> link's fixed seq, the fired timer records the retry LA at the reserved seq carrying the
> attempt / original schedule time / origin, and the retry's resolution values the call site
> (upstream `LATimerBackoffFut` @3184-3340, `local_activity_no_timer_retry` @1583 — the same
> four steps our leg drives). No dated divergence changes this observable.
>
> **Row 11 — `different`.** TWO dated divergences name this leg:
> - "**the LA backoff timer's command shape.** Their timer COMMAND FUT pushes `StartTimer`
>   at creation and the cancellation adds a `CancelTimer` after it (**their leg asserts
>   BOTH**). The port's `timer` method observes the cancellation BEFORE issuing — it records
>   the ONE `CancelTimer`" (2027-01-01). Upstream asserts two commands; ours records one.
> - "**the per-call LA token does not survive activations.** Their `LATimerBackoffFut` holds
>   the LA's resolved token across the chain; the port's per-call token cell dies with the
>   execution … so the token-cancellation leg cancels via the `CancelWorkflow` job" (2027-01-01)
>   — the tree's doc comment repeats it.
>
> **Row 12 — `different`.** The assertion LEVEL differs. Upstream's
> `event_groups_implicit_signal_and_update_handlers` (@1023) asserts on HISTORY — the
> scheduled activity's `inbound_event_id` and the scoped activity's label set
> (`label_ids(scheduled["from-static-signal-scoped"]) == set(["aaa"])`). Our leg
> (`implicit_signal_handler_commands_carry_the_inbound_event_marker`) asserts the marker ids
> on the COMMAND ("e:5" + the handler's direct group) and the handler-space seq. The scope is
> the command level, not the history level. The dated "the synchronous handlers" divergence
> (upstream's handlers are async routines; the port's return `WorkflowFinish`) is the
> mechanism behind it.
>
> **Row 13 — `different`.** Two dated divergences bear on it:
> - "**the label codec.** Their label legs run a DATA CONVERTER codec (`json/plain` metadata +
>   codec-encoded ids); the port's convention is one-JSON payloads — the marker's label payload
>   is the JSON of the label string" (2027-01-01). Upstream's leg asserts the FULL marker
>   equality (`scheduled_events[0].event_group_markers == vec![label_marker(id, label)])`,
>   the label bytes `b"\"ccc\""`); ours decodes the label as one-JSON.
> - the leg's own scope: the table names the ACTIVITY half only, and the LA half "needs the
>   live LA machinery" — this section's "submission boundary" item 2 says so: "the live LA half
>   of `event_group_markers_persist_to_history_events` — the live worker's LA machinery … is
>   not wired for a lang-driven LA on the dev server yet".

The remaining `event_groups.rs` legs (labels/scopes/aggregation/codec/persist-LA/implicit-update/
cancel-external-upsert-patch/timer-commands/LA-cancel-backoff) assert on HISTORY — the CORE
machine family is matched in `packages/core/event_groups_tests.blood` (Lane 3 + the stage-6
cancellations); the SDK-level context surface lands through legs 5/6/7/12/13 above.

> **2027-01-01 (the counterpart-harvest lane) — the sentence above is a PARTLY FALSE absence,
> and so is the heading under it.** Two claims are corrected:
>
> 1. **"the CORE machine family is matched in `packages/core/event_groups_tests.blood`" does NOT
>    hold** — the M3 marking lane already proved this in the table's own note above (the core's
>    file covers `crates/workflow/src/event_groups.rs`'s UNIT tests plus the
>    `crates/sdk-core/src/core_tests/event_groups.rs` worker-driven legs — **five declarations**,
>    none of them the SDK integ labels/scopes/aggregation/codec legs; "Those history-level legs
>    are not ported by name anywhere in `packages/`"). The sentence above contradicts the note
>    **in the same section**, and it is the sentence a reader skims.
> 2. **"no dedicated legs" is FALSE for the stage-6 context/options API.** Upstream has **dedicated**
>    legs for it, and the searches that find them use the API's *own* vocabulary. The clearest is
>    `crates/sdk-core/tests/integ_tests/workflow_tests/event_groups.rs::event_groups_cancel_external_upsert_and_patch_commands`
>    @1222 — its workflow (`CancelAndMetadataWf::run` @1139) calls **exactly** the surface this
>    heading says has no legs:
>
>    | upstream call site | the stage-6 API item |
>    |---|---|
>    | @1142 `ctx.with_event_group(scope)` | `with_event_group` / `with_event_groups` |
>    | @1146 `TimerOptions::…event_groups(vec![direct])` | the Timer options' `event_groups` |
>    | @1158 `ActivityOptions::…event_groups(vec![direct])` | the Activity options' `event_groups` |
>    | @1173 `SignalWorkflowOptions::…event_groups(vec![direct])` | the Signal options' `event_groups` |
>    | @1179 `.cancel_with_options(CancelExternalWorkflowOptions::…event_groups(…))` | `CancelChildWorkflowOptions` / the cancel options' `event_groups` |
>    | @1186 `scoped.upsert_memo_with_options(…, UpsertMemoOptions::…event_groups(…))` | `UpsertMemoOptions` + `upsert_memo_with_options` |
>    | @1192 `scoped.upsert_search_attributes_with_options(…, UpsertSearchAttributesOptions::…event_groups(…))` | `UpsertSearchAttributesOptions` + `upsert_search_attributes_with_options` |
>    | @1198 `scoped.patched_with_options("eg-patch-1", PatchedOptions::…event_groups(…))` | `PatchedOptions` + `patched_with_options` |
>    | @1204 `scoped.deprecate_patch_with_options("eg-patch-2", DeprecatePatchOptions::…event_groups(…))` | `DeprecatePatchOptions` + `deprecate_patch_with_options` |
>
>    and it asserts the **merge** (the scope + the direct group) on the resulting HISTORY events —
>    the timer, the `TimerCanceled`, the `ActivityTaskScheduled`, the `ActivityTaskCancelRequested`,
>    the `SignalExternalWorkflowExecutionInitiated`, the `RequestCancelExternalWorkflowExecutionInitiated`,
>    the memo upsert, the search-attribute upserts, and the patch markers (the asserts @1251-1319).
>    Upstream's `event_groups_timer_commands` @1358 is a second dedicated leg (the timer command
>    family); `event_groups_local_activity_cancel_and_backoff` @1495, `event_groups_child_workflow_cancel`
>    @1612, `event_groups_child_workflow_signal` @1706, `event_groups_child_workflow_cancel_handle` @1772,
>    `event_groups_nexus_operation_cancel` @1853 and `event_groups_continue_as_new` @1985 are the
>    rest of the family.
>
>    **The heading is therefore corrected** to name the upstream legs, and the **gap is named**:
>    the port has **no** leg for the stage-6 context/options API's *merge* — its closest legs are
>    the **command-level** ones (rows 5, 6, 7, 12 above), and the M3 note already records that the
>    history-level legs "are not ported by name anywhere in `packages/`". **`event_groups_cancel_external_upsert_and_patch_commands`
>    is the named follow-up** — it is the one upstream leg that exercises the whole
>    `with_event_group` + `*_with_options` + options-`event_groups` surface in one workflow.
>
>    **What genuinely has no upstream counterpart** (and so is *not* a missing leg but a port-side
>    addition): `clone_token` + `clone_token_handles`, `LABackoffLink` / `LABackoffData`, `IssuedOp`,
>    `TokenHandles`, `ResolvedOutcome.Backoff` — upstream has **no** `clone_token`, no `TokenHandles`,
>    no `IssuedOp`, no `LABackoffLink`/`LABackoffData` and no `ResolvedOutcome` type at all
>    (`rg -n 'clone_token|TokenHandles|IssuedOp|LABackoffLink|LABackoffData|ResolvedOutcome' ~/Projects/sdk-rust/crates`
>    → **no hits**). Upstream's equivalents are `LATimerBackoffFut` (`workflow_context.rs:3184`) and
>    `activity_resolution::Status::Backoff` (`:3277, :4612`), and the upstream **API surface**
>    for that behaviour is `local_activity_no_timer_retry` @1583 — a **private method**, not a
>    test leg (`sed -n '1583p' crates/workflow/src/workflow_context.rs` → `fn local_activity_no_timer_retry(`,
>    with no `#[test]` above it) — which the table's row 10 already mirrors. The port's
>    names are its own; the *behaviour* is upstream's.

### The stage-6 context/options API (no dedicated legs — exercised by the above)
<!-- CORRECTED 2027-01-01 (the counterpart-harvest lane): "no dedicated legs" is a FALSE
     absence -- upstream HAS dedicated legs for this surface. The heading's parenthetical is
     wrong; the item list below is right. See the dated note immediately above this heading
     (and the 2027-01-01 entry at the top of this section's Divergences) for the upstream legs
     and the named follow-up. -->

`WorkflowContext.event_groups` (the `ActiveEventGroups` scope) + `record_command`'s merge onto
EVERY command; `with_event_group` / `with_event_groups` / `with_implicit_inbound_event` /
`with_implicit_inbound_update`; `clone_token` + `clone_token_handles`; the options' `event_groups`
fields (Activity / Child / Signal / CancelExternal / LocalActivity / CAN / Timer);
`PatchedOptions` / `DeprecatePatchOptions` / `UpsertMemoOptions` / `UpsertSearchAttributesOptions`
/ `CancelChildWorkflowOptions` + `patched_with_options` / `deprecate_patch_with_options` /
`upsert_memo_with_options` / `upsert_search_attributes_with_options` / `force_task_fail`; the
`ResolvedOutcome.Backoff` variant + `resolution_from_job`'s pass-through; `LABackoffLink` /
`LABackoffData` / `IssuedOp` / `TokenHandles`; `merge_execution_state`'s stage-6 fields
(`handler_seq_cursor`); the dispatch's implicit-handler scoping (`originating_event_id`).

### Divergences (dated)

- 2027-01-01 (the counterpart-harvest lane) — **the stage-6 context/options API HAS dedicated
  upstream legs; the "no dedicated legs" heading above is withdrawn.** Upstream's
  `event_groups.rs::event_groups_cancel_external_upsert_and_patch_commands` @1222 exercises the
  whole surface in one workflow (`CancelAndMetadataWf::run` @1139): `with_event_group` @1142,
  the Timer/Activity/Signal/CancelExternal options' `event_groups` @1146/@1158/@1173/@1181,
  `upsert_memo_with_options` @1186, `upsert_search_attributes_with_options` @1192,
  `patched_with_options` @1198, `deprecate_patch_with_options` @1204 — and asserts the scope+direct
  merge on the HISTORY events (@1251-1319). Upstream's `event_groups_timer_commands` @1358 is a
  second dedicated leg. **The port has no leg for this merge** (its closest legs are the
  command-level ones, and the M3 note already records that the history-level legs "are not ported
  by name anywhere in `packages/`"). **`event_groups_cancel_external_upsert_and_patch_commands` is
  the named follow-up.** The searches are in
  [docs/LEDGER-AUDIT.md](LEDGER-AUDIT.md) §"Absence claims must be searched by scenario, not by
  our strings" (2027-01-01). **The port's own names** — `clone_token` / `clone_token_handles` /
  `LABackoffLink` / `LABackoffData` / `IssuedOp` / `TokenHandles` / `ResolvedOutcome.Backoff` —
  have **no upstream counterpart** (`rg` over `~/Projects/sdk-rust/crates` → no hits); upstream's
  equivalents are `LATimerBackoffFut` and `activity_resolution::Status::Backoff`, whose API
  surface is `local_activity_no_timer_retry` @1583 — a private method, not a leg — the one row 10
  above already mirrors.
- 2027-01-01 — **the handler seq base.** Their handlers continue ONE shared counter with the
  main routine's; the port seeds handler contexts at `HANDLER_SEQ_BASE` (1000) + the run's
  `handler_seq_cursor` (the cursor merges back for handler-space ops). The base is
  internal-only — the seqs appear in no leg assertion.
- 2027-01-01 — **the consuming derivation.** Their `with_event_group(&self)` returns a derived
  context sharing the inner; a Blood `WorkflowContext` is not structurally `Clone` (the Rng/
  Atomic fields), so derivation CONSUMES the context and returns it. Test legs re-derive per
  call; workflow bodies refill the `mut` place (`ctx = with_event_group(move ctx, g)`).
- 2027-01-01 — **the synchronous handlers.** Their signal/update handlers are async routines;
  the port's handlers return `WorkflowFinish` (the commands they recorded ride the drive's
  handler bucket). A handler that yields `.Pending` fails the task (their `Signal(Err)` shape).
- 2027-01-01 — **the LA backoff timer's command shape.** Their timer COMMAND FUT pushes
  `StartTimer` at creation and the cancellation adds a `CancelTimer` after it (their
  `local_activity_token_cancels_retry_backoff_timer` asserts BOTH). The port's `timer` method
  observes the cancellation BEFORE issuing — it records the ONE `CancelTimer` (the resolution
  is the same `TimerResult::Cancelled`).
- 2027-01-01 — **the per-call LA token does not survive activations.** Their `LATimerBackoffFut`
  holds the LA's resolved token across the chain; the port's per-call token cell dies with the
  execution (only the ROOT token persists as run state), so the token-cancellation leg cancels
  via the `CancelWorkflow` job. The chain's timer/retry still clone the LA's token handles when
  one exists (the `TokenHandles` shape is theirs).
- 2027-01-01 — **the label codec.** Their label legs run a DATA CONVERTER codec
  (`json/plain` metadata + codec-encoded ids); the port's convention is one-JSON payloads —
  the marker's label payload is the JSON of the label string (their `to_json_payload`).
- 2027-01-01 — **the upsert family is proto-level.** Their typed `MemoValues` /
  `SearchAttributes` need the common package's typed keys; the stage-6 legs read the proto
  entries (`temporal.api.common.v1.SearchAttributes` etc.).

### Deferral dispositions (re-checked on this branch)

| stage 1-3 deferral | disposition |
|---|---|
| `TimerOptions.event_groups` | **DISSOLVED** — the field landed; leg 3 asserts it |
| the event-group summary (`user_metadata`) | STAYS — the proto's `UserMetadata` summary path is not ported |
| `short_circuited_outbound_call` (workflow_context.rs @4304) | STAYS — the outbound-call short-circuit needs the interceptor seam |
| `interceptor_constructors_run_before_workflow_input_decoding` (@1703) + the named random streams | STAYS — the interceptor-constructor seam is stage 5's deferral; the named streams need their typed random API |
| `child_and_nexus`'s child half | **LANDED (stage 3)** — the child tokens/cancels; the NEXUS half stays blocked |
| `event_groups_nexus_operation_cancel` | BLOCKED — no Nexus machine |
| the label-codec legs | DIVERGENCE above (one-JSON convention) |
| the upsert family | PROTO-level above |

### The submission boundary — what remains ONLY-Nexus / deployment-blocked

1. The Nexus legs (`event_groups_nexus_operation_cancel`, the `child_and_nexus` Nexus half, the
   `nexus_operations.rs` family) — the Nexus machine is not ported; pending the scope decision.
2. The live LA half of `event_group_markers_persist_to_history_events` — the live worker's LA
   machinery (the core LA machine + the live activity path) is not wired for a lang-driven LA on
   the dev server yet.
3. The stage-5 deferrals that need seams Grok's gap-sprint-4 owns (`test_worker_cfg` LA-on and
   the interceptor-constructor seam) — deferred WITH NAME (the sprint-4 worktree stayed out of
   this branch; no seam was needed for a stage-6 leg).
## Gap sprint 4 — WFT completion size rejection (2027-01-01, `feat/gap-fixes-4`)

`wf_activation_completed` now classifies a failed `complete_workflow_task` the way their
`handle_activation_completed_success` does: `request_too_large` → `RequestTooLarge`,
`message_too_large` → `GrpcMessageTooLarge`, `payload_limit` → `PayloadsTooLarge`. The report
goes through `report_wft_failure` (first attempt only); the existing eviction still runs.

- 2027-01-01 — **Their status-source downcast is the `[TMPRL1103]` message.** `grpc.Status` has
  no source chain. `WorkerRpcError.from_call` sets `payload_limit` when the message is the
  error-limit display. Path/size/limit are not on the wire; the failure text only needs class
  and severity.
- 2027-01-01 — **The meter count of 5 is not asserted.** `workflow_task_execution_failed` is
  still deferred with the workflow-task metric set. The mock fail tally (1, with the cause)
  is their `num_expected_fails` + matcher.

## Gap sprint 4 — hung activity RPC (2027-01-01, `feat/gap-fixes-4`)

`GrpcCaller.Parked` (test_help) parks one named RPC until `HungRpcGate.release`. The waiter
sleeps on the flag; there is no `Channel.recv`, so the measured racing-recv loss does not
apply. It answers from the same `Script` through `Script.answer`.

Shutdown waits until outstanding activities are gone, `completions_in_flight` is 0, and the
heartbeat manager is not checked out, before `hb_shutdown`. A completion increments the
counter when it leaves the map and drops it when it returns, including a hung result RPC.
An in-flight heartbeat holds `heartbeats_checked_out` until `put_heartbeats`; the completion's
evict waits for that, matching their "evict returns after the in-flight report".

- 2027-01-01 — **Grace does not cancel outstanding activities.** Both values of
  `activities_must_be_flushed_to_server_on_shutdown` pin the flush-wait. Their short grace
  still lets the client call finish; we have no grace cancellation to abort it.

## Gap sprint 4 — WFT heartbeat versioning (2027-01-01, `feat/gap-fixes-4`)

A completion held for an outstanding local activity stores `lang_versioning_behavior`.
The timeout heartbeat (`heartbeat_autocomplete`) reports that behavior on the completion
instead of the synthetic Unspecified. Their test's mock reads `force_create_new_workflow_task`
on `RespondWorkflowTaskCompleted`; there is no separate `RecordWorkflowTaskHeartbeat` call
in the completion path they assert. The RPC is not added.

- 2027-01-01 — **The heartbeat is pull-fired.** Their spawned sleep becomes a clock advance
  plus the next workflow poll, the same adaptation as the LA heartbeat pump.

## Gap sprint 4 — permit-acquire barrier (2027-01-01, dissolved)

`no_race_acquiring_permits` and the harvest's paired `reserve_slot` stay deferred.

A counter barrier (N sleepers on a shared count, one release flag) needs no racing
`Channel.recv`. Measured constraint: a losing `Channel.recv` fails `ChannelClosed` while the
channel is open, and the next wait never sees the task. That is why the barrier must not be
two racing recvs.

It still does not reproduce their race. Their stream polls, then reserves when the task
arrives; the barrier lets two polls return together so a missing reservation panics. This
port's `WorkflowTaskPollBuffer.Permitted` acquires the permit before the poll RPC returns a
task, so two polls cannot observe "two tasks, one permit". `reserve_slot` is not a test name
in `workflow_tasks.rs`; the harvest paired the `SlotSupplier` method with this barrier. No
trait object, so a custom supplier cannot park inside `reserve_slot` either.

## Gap sprint 4 — stale WFT reload (2027-01-01, dissolved)

`ignores_reload_for_timed_out_task_after_retry_advances_cache` stays deferred.

`wf_handle_failed_fetch` drops a failed reload whose started id the run has already passed
(`reload_is_superseded`). A successful page that arrives after the retry has advanced the
cache is still applied. Their three cases park that page (`oneshot`) until the retry
completes, then assert the page produces no activation and requests no further page. The
park seam (`GrpcCaller.Parked`) can hold `GetWorkflowExecutionHistory`; the discard of a late
successful reload is the missing production path, and it is not a one-line check on the
failed-fetch arm.
---

## M7 submission-prep — `blood build` unblocked (2027-01-01, branch `feat/m7-verify`)

- 2027-01-01 — **`blood build` was broken on `main` and now builds.** The README's quickstart
  says `blood build temporalio.examples.main -o ./hello-world-starter`; on `main` @ `791a27f` that
  command produced **no binary** and printed 27 `unbound_name` rejections. The cause is Blood's
  file-naming convention: a `*_tests.blood` file is **excluded from a build**, so a helper
  defined in one is not in the build's scope. Four `packages/core` files and one `packages/sdk`
  file broke that rule in the *other* direction — they were named `core_tests_*.blood`
  (NOT `*_tests.blood`, so they ARE built) and carried `test` blocks that call helpers defined
  in a real `*_tests.blood` file. `blood check` passed because `check` includes the test files;
  `blood build` failed because it does not.

  The rejected references, with the file each helper lived in:

  | reference | defined in | used by |
  |---|---|---|
  | `act_response`, `hb_reply`, `hb_client`, `hb_canceled_reply` | `packages/core/activity_heartbeat_tests.blood` | `packages/core/core_tests_activity_tasks.blood` |
  | `wt_connection`, `wt_nondeterminism_response` | `packages/core/worker_tests.blood` | `packages/core/core_tests_queries.blood`, `packages/core/core_tests_workflow_tasks_ledger.blood` |
  | `rd_manager` | `packages/core/replay_tests.blood` | `packages/core/core_tests_updates.blood` |
  | `greet_activity` | `packages/sdk/hello_world_tests.blood` | `packages/sdk/worker.blood` |

  The fix is the convention the guide states ("Put tests in a sibling `foo_tests.blood`"): the
  four `core_tests_*.blood` files were renamed to `core_*_tests.blood`, and `worker.blood`'s
  three inline `test` blocks moved to a new `packages/sdk/worker_tests.blood`. **No test body
  changed** — this is a file-move plus a relocation, not a re-port. The CLONE-MAP's own
  references to the four old names were updated to the new ones.

  The other `core_tests_*.blood` files (`core_tests_child_workflows.blood`,
  `core_tests_local_activity.blood`, `core_tests_module_legs.blood`,
  `core_tests_worker_evictions.blood`, `core_tests_workers.blood`,
  `core_tests_workflow_cancels.blood`, `core_tests_workflow_tasks.blood`) do NOT break the
  build — they reference only helpers that live in files with the same (non-test) name, so
  they are left as they are. Renaming them is cosmetic and would churn the CLONE-MAP's
  tables for no build benefit.

  Gate: `blood build temporalio.examples.main` and all five new example programs build;
  `blood check` clean; 962 offline passed (947 + the 15 new example tests); `blood lint` 3
  (baseline, 0 new).

## Mock streaming — query alongside an outstanding WFT (2027-01-01, `feat/mock-streaming`)

Their `from_wft_stream` / `stream::iter` delivers a legacy-query poll while a workflow task for
the same run is still outstanding. The pull harness's `take_next` will not: it skips a run that
holds a token, which is what keeps the scripted sequence. Two additive seams, and one flagged
production path:

- `poll_is_query_alongside` / `MockPollState.take_query_alongside` / `MocksHolder.pump_query_alongside`
  — pop only a head whose `query` field is set AND whose run is already outstanding. The outstanding
  token is not replaced, and a non-query head is not skipped, so normal tasks stay in order.
- `MocksHolder.push_poll` — append a response (their channel `send`).
- `WorkflowsState.query_inbox` + `workflows_enqueue_query_alongside` + `wf_take_ready_query` —
  the poll loop applies the front query only once the run is neither outstanding nor evicting
  (their `BufferedTasks.get_next_wft`). Flagged: this is the delivery path their streaming mock
  needs; a normal poll never lands here.

Pull adaptation: the test pumps after the run is outstanding and before the eviction is
acknowledged. Their background poller has already buffered by then; the observables (query
types, order, legacy-query tally) are the same.

Landed in `packages/core/core_query_stream_tests.blood` (was `core_tests_query_stream.blood`):

| leg | status |
|---|---|
| `queries_arent_lost_in_buffer_void` | matched for `buffered_because_cache = false` |
| `preserves_queries_buffered_during_same_run_eviction` | matched for 36 of 36 |
| `legacy_query_after_complete` | matched for `full_history = true` |

Not re-ported this pass (checked, blocker restated above): `query_replay_with_continue_as_new_doesnt_reply_empty_command`, `legacy_query_combined_with_timer_fire_repro`, `a_cached_run_takes_the_next_task_after_a_legacy_query_fails_to_catch_up`, the cache-full value of `queries_arent_lost`, `legacy_query_after_complete(false)`, Cache 0 and shutdown-during-eviction of `preserves_queries` landed in gap-fixes-7.

## Mock streaming — 50-task shutdown drain (2027-01-01, still blocked)

`buffered_work_drained_on_shutdown` streams 50 copies of WFT 2 while lang still holds the
first activation, then shuts down and expects the buffer to drain. Checked against the
query-alongside seam and against a repeat-count:

- The 50 tasks are ordinary history tasks. `pump_query_alongside` will not take them.
- A repeat on the script would hand the same reply out 50 times only when polled. The
  worker polls when lang asks for the next activation, and `take_next` still refuses a
  second task for a run that holds a token. Nothing spins in the background, so the 50
  tasks are never buffered for shutdown to drain.

Not landed. The missing piece is a poll loop that keeps pulling while an activation is
outstanding — their stream, not a script row.

## Gap sprint 5 — sticky poll overlap (2027-01-01, `feat/gap-fixes-5`)

`both_normal_and_sticky_pollers_poll_concurrently` is **different**, not matched and not
"cannot express". Their `SimpleMaximum(2)` at ratio 0.2 is one poller per queue. This port
forks one loop per queue onto the same sink (`run_workflow_task_poller` +
`run_sticky_workflow_task_poller`). The test parks the first `PollWorkflowTaskQueue`, waits
until `SlotDealer.outstanding(.Workflow) == 2`, then checks the request log for both
`TaskQueueKind.Normal` and `TaskQueueKind.Sticky`.

- 2027-01-01 — **Not their ratio balancer.** `sticky_poller_behavior` / `sticky_allow_poll`
  are not consulted by the live loops. The 1+1 split is "we forked one of each". A pool
  larger than one task per queue is still not expressed. The lang-loop `Channel.recv` loss
  is a different seam and is not this test.

## Gap sprint 5 — LA StartHeartbeatTimeout (2027-01-01, `feat/gap-fixes-5`)

`StartHeartbeatTimeout { run_id, deadline_ns }` records a deadline on the LA manager.
`la_scan_heartbeat_timeouts` emits `HeartbeatTimeout` when it elapses (their spawned
sleep). `la_abort_heartbeat_timeout` is the abort handle: the eviction boundary drops the
deadline and any notification already queued, so advancing the clock cannot report the
held completion while the cancel is undelivered.

- 2027-01-01 — **The deadline is also mirrored on the outstanding task.** The poll fires
  from the notification or from that field, but not if the manager no longer has the
  deadline. One fire per elapsed deadline.

## Gap sprint 5 — graceful activity shutdown (2027-01-01, `feat/gap-fixes-5`)

`ActivityTaskManagerState.grace_period_ns` is their `ActivityTaskStream.grace_period`.
`initiate_shutdown` stamps `now + period`. The next poll after that deadline enqueues a
`WorkerShutdown` cancel for every outstanding activity (`pump_grace_cancels`). A start that
arrives after the flag is set is still returned, and a shutdown cancel is queued for the
following poll. Completing that cancel reports `fail_activity_task` with
`worker_shutdown_failure`, not `cancel_activity_task`. `None` (the default) cancels nothing.

- 2027-01-01 — **The SDK worker does not copy `WorkerConfig.graceful_shutdown_period` onto
  the activity state.** The field is public; tests set it. The one-line copy sits next to
  the `evict_cached_workflows_on_shutdown` assignment in `packages/sdk/worker.blood`, which
  this sprint does not touch. Nexus has no grace path.

## Gap sprint 5 — query before ending eviction (2027-01-01, `feat/gap-fixes-5`)

A finished run at a nonzero cache used to request `WorkflowExecutionEnding` in the same
completion that queued a follow-up WFT. The next poll issued `RemoveFromCache` before
applying that task, so a query the server returned on the completion left with the run.
Their `process_post_activation` applies `wft_from_complete` (and a buffered query) before
the ending-eviction check; `_check_more_activations` then emits `ReadyForQueries`.

The port now holds the ending-eviction request while a completion-returned task, a
query-inbox task, or a buffered task for that run is queued (`wf_run_has_queued_followup`).
A heartbeat autocomplete also holds when queries are still unanswered, so that report
cannot consume the task token first.

- 2027-01-01 — **The follow-up is applied on the next poll, not inside the completion.**
  Their stream applies it before returning. The pull harness pops `completion_wfts` at
  the top of the next activation, after pending activations and before a new poll. The
  observable is the same: the query activation ships, then the held completion, and only
  then may the ending eviction issue.

## Mock streaming — paged history client (2027-01-01, dissolved)

`failed_tasks_from_every_history_page_are_named` was listed as blocked on a paged mock
client. Checked before adding one: `worker_tests.blood` already ports the leg, and
`blood test -k failed_tasks_from_every_history_page_are_named` passes. The script answers
`GetWorkflowExecutionHistory` with two `.Reply` steps (page token `[2]`, then the last
page). `Script.next` walks those steps by call count and only repeats the last step once
they are exhausted. No new seam.

## Nexus scope — the sizing report (2027-01-01, branch `feat/nexus-scope`, docs-only)

**Nexus is deferred; this entry points at the numbers.** The port surface, the already-present
substrate, the effort decomposition, and the phasing recommendation live in
**[docs/NEXUS-SCOPE.md](NEXUS-SCOPE.md)**. Summary: one live machine (not two), 11 RPCs, 2 activation
jobs, 2 commands, 54 nexus-named tests; 4,027 LOC of Nexus protos and all 11 typed gRPC stubs are
**already generated** in `packages/protos/gen`, so the core slice is ~4–5 bounded lanes / ~2,650–4,200
LOC, while the typed SDK half (`nexus-rpc`'s proc-macro ecosystem) is ~4,000–7,000 LOC behind an
`experimental` feature upstream.

Facts this entry corrects in the map above:

- **2027-01-01 — `docs/CLONE-MAP.md:4334` overstates the landed state** (the line was
  `:4146` when this was written; re-pointed by audit #5 on 2027-01-02). It says the core side is
  "LANDED: L0-j event groups, **the nexus machines**, Lane 6". There is **no Nexus machine** in
  `packages/core/` (`ls packages/core/ | rg -i nexus` is empty); `docs/CLONE-MAP.md:3418` gets it
  right ("deferred (no Nexus machine; Lane 6 / L0-f)"). The event-groups half is landed; the
  nexus-machine half is not. See docs/NEXUS-SCOPE.md §3d.
  **FIXED 2027-01-02 (audit #5)** — `:4334` now reads "the CORE side: **L0-j event groups
  are LANDED**; **the nexus machines are NOT ported**".
- **2027-01-01 — the "two machines" is one.** `cancel_nexus_op_state_machine.rs` (119 LOC) is
  commented out at `crates/sdk-core/src/worker/workflow/machines/mod.rs:5-7` and would not compile
  (no `trait Cancellable` exists in the workspace). The cancel path lives inside
  `NexusOperationMachine` (`Cancel` event, `Started::on_issue_cancel`).
- **2027-01-01 — there is no Nexus endpoint registry API to port.** The endpoint is a plain
  string (`crates/client/src/nexus.rs:274`); the only bindings are raw `OperatorService`
  (`crates/client/src/grpc.rs:1939-1943`) and `CloudService` (`:1986-1990`) gRPC stubs.
- **2027-01-01 — a non-Nexus feature is blocked on the Nexus poller.**
  `worker_command_cancel_activity` (`docs/CLONE-MAP.md:5088`; was `:4754`) delivers **server-initiated activity
  cancellation** over the nexus task queue (`crates/sdk-core/src/worker/heartbeat.rs:310-326`).
  That is why the worker-command lane belongs in the core slice, not the deferred half.
- **2027-01-01 — the "17 harvest legs + 9 context legs" framing does not verify.** "Harvest" is our
  term for the deferred-ledger harvest (`docs/CLONE-MAP.md:5377`; was `:4934`), not an upstream Nexus file. The
  context-side file `crates/workflow/src/nexus/tests.rs` has 9 tests; the workspace has 54
  nexus-named test functions.

## ModifyWorkflowPropertiesMachine (2027-01-01, `feat/modify-workflow-properties`)

The 15th live machine. Upstream has 16 live machines (17 files minus
`cancel_nexus_op_state_machine.rs`, commented out at `machines/mod.rs:7` — see
docs/NEXUS-SCOPE.md). We had 14; Nexus stays phased. This one was not Nexus-gated — it was
simply never noticed. Not a dissolve into the upsert-search-attributes path: that machine
drives `UpsertWorkflowSearchAttributes` / `UpsertWorkflowSearchAttributes` history events;
this one drives `ModifyWorkflowProperties` (the upserted memo) /
`WorkflowPropertiesModified`. `is_command_event` already listed the history event; nothing
created the machine, so a lang memo upsert fell through `wm_handle_driven_results`'s
catch-all.

| file | their source |
|---|---|
| `modify_workflow_properties_machine.blood` (new) | `machines/modify_workflow_properties_state_machine.rs` — the `fsm!` block (3/2/2), empty `SharedState`, `modify_workflow_properties`, both `TryFrom` conversions, `adapt_response` |
| `machines.blood` | `Machines::ModifyWorkflowProperties` + the five dispatch arms; `MODIFY_WORKFLOW_PROPERTIES_TRANSITIONS` (2 rows) |
| `workflow_machines.blood` | the `ModifyWorkflowProperties` arm of `wm_handle_driven_results` (`CommandIdKind::NeverResolves`). No separate history-event arm: `WorkflowPropertiesModified` is already a command event, so `wm_handle_command_event` feeds it to the machine |
| `history_builder.blood` | `add_workflow_properties_modified` |

Parity — their tests by name:

| their test | the port | status |
|---|---|---|
| `modify_workflow_properties_state_machine.rs` (no unit `mod test`) | `modify_workflow_properties_sm` + `modify_workflow_properties_machine_transition_coverage` | matched (the convention for machines without unit tests: coverage + constructor + the `TryFrom` arms) |
| `transition_coverage.rs`'s `ModifyWorkflowPropertiesMachine` row | `MODIFY_WORKFLOW_PROPERTIES_TRANSITIONS` + the coverage driver | matched |
| `integ_tests/workflow_tests/modify_wf_properties.rs::workflow_modify_props` | `workflow_machines_tests.blood::workflow_modify_props` | matched (core half: the completion command's `upserted_memo` fields, then the recorded event drives the machine to `Done`) |
| `integ_tests/workflow_tests/modify_wf_properties.rs::sends_modify_wf_props` | `modify_wf_props_live_tests.blood` | matched (`feat/gap-fixes-7`, tree-proven: `test "live: sends_modify_wf_props — describe and history show the upserted memo"`). Describe shows `cat_name=enchi`, `cute_level=9001`, and no `temporary`. History has `WorkflowPropertiesModified`. The test plays lang; no `packages/workflow` edit |

SDK follow-up: **none needed.** `WorkflowContext.upsert_memo_with_options`
(`packages/sdk/workflows.blood`) already records `ModifyWorkflowProperties`. Core now consumes
it. The unported live proof is `sends_modify_wf_props`.

Counts: **15** `pub const *_TRANSITIONS` tables, **170** `covered_transition(` lines. The
README how-commands still reproduce those numbers
(`rg -c 'pub const [A-Z_]+_TRANSITIONS' packages/core/machines.blood` ·
`rg -c 'covered_transition\(' packages/core/machines.blood`). The `170` includes the
`covered_transition` function definition, the same way `168` did.

Divergences:

- 2027-01-01 — **The `fsm!` block is hand-rolled** (core-evaluation §5): state/event enums, one
  `match (state, event)`, the const table, a coverage driver for every row.
- 2027-01-01 — **Their command enum is empty**, so the transition carries no `commands` field
  and the handlers return empty response lists. Their `adapt_response` returns
  `Err(Nondeterminism("ModifyWorkflowProperties does not use state machine commands"))` and is
  unreachable.
- 2027-01-01 — **`upserted_memo.map(Into::into)` is a copy.** Both sides are
  `temporal.api.common.v1.Memo`.

Not this slice: Nexus (`NexusOperationMachine`, still phased). The sprint-5 residual
`a_cached_run_takes_the_next_task_after_a_legacy_query_fails_to_catch_up` was not re-opened —
`complete_failed_activation`'s `LegacyQuery` arm is unchanged.

## Ledger integrity sweep — the overstatement corrections (2027-01-01, branch `feat/ledger-audit`, docs-only)

A verification pass over this map's completion claims — the same class of stale
overstatement as the Nexus one above, swept systematically. Every claim was checked against
the tree with `rg` / `git grep` / `blood map --sig`; the full method, the 43 claim sites,
the verdicts and the reproduction commands live in
**[docs/LEDGER-AUDIT.md](LEDGER-AUDIT.md)**. The machine inventory that anchors it is
**[docs/MACHINE-INV.md](MACHINE-INV.md)**.

**This section is append-only.** No prose above was rewritten; each entry below points at
the line it corrects.

- **2027-01-01 — `docs/CLONE-MAP.md:4973`'s blocker for `continue_as_new_preserves_some_values`
  is stale: the ContinueAsNew machine IS in `origin/main`.** The row says the machine "is on
  the Lane 8 branch (`c537734`), **NOT in `origin/main`**", and that "the port's workflow
  machines still answer 'Workflow command not yet supported by the M5b-2a-2 machines' for
  `ContinueAsNewWorkflowExecution`". Neither is true today:
  `git merge-base --is-ancestor c537734 origin/main` succeeds; `c537734` is the commit
  "M6 Lane 8 stage 3 — the ContinueAsNew machine + its dispatch arms";
  `packages/core/machines.blood:593` carries `CONTINUE_AS_NEW_TRANSITIONS`; and the
  `augment_continue_as_new_with_current_values` helper is at
  `packages/core/workflow_machines.blood:535-560`. **The row's verdict (deferred) still
  stands** — the upstream leg (`crates/sdk-core/src/core_tests/workflow_tasks.rs:3474`) is
  not ported and no test of that name exists in our tree — but its *reason* names a
  blocker that a merge already removed. **What is actually missing** is a test leg only: the
  memo / search-attributes / retry-policy preservation assertions on the ContinueAsNew
  command. The seam it needs (`augment_continue_as_new_with_current_values`) is already
  ported, so this is a `packages/core` test slice with no production change. Owner: the
  core lane.
- **2027-01-01 — `docs/CLONE-MAP.md:4334` (the Nexus overstatement; was `:4146`) is scoped here.** The
  PR #80 entry above already corrects it; this entry adds what the correction did not say.
  The missing machine is **one**, not two, and it is **43 upstream legs**
  (`crates/sdk-core/src/worker/workflow/machines/nexus_operation_state_machine.rs`, 877 LOC) —
  a 5-lane / 2,650–4,200 LOC core slice per `docs/NEXUS-SCOPE.md` §4. The inventory of
  all 17 upstream machines (16 live, `cancel_nexus_op_state_machine.rs` commented out at
  `machines/mod.rs:7`) and the 15 tables we do have is in `docs/MACHINE-INV.md`; the 15
  match upstream leg for leg. The prose at `:4334` was still unedited, so the contradiction
  was still visible to a reader of the table — a **docs** fix, not a code one. Owner: the
  Nexus core slice (Lane 6).
  **FIXED 2027-01-02 (audit #5)** — `:4334` now says the nexus machines are NOT ported.
  (Also note: "the 15 match upstream leg for leg" is **14 of 15** — `ACTIVITY` carries 4
  port-only rows for the immediate-cancel divergence; `docs/MACHINE-INV.md` §3c has said so
  since 2027-01-02.)
- **2027-01-01 — `docs/CLONE-MAP.md:2757`'s heading count is behind.** The heading reads
  "### Parity — the 55 ported tests" but the table under it has **63** rows (numbered
  1–59 plus `41a`–`41d`, one upstream test split into four legs), all carrying a verdict
  (48 matched + 15 different). The heading was accurate at `6d89862` ("55 client-crate
  unit tests"); later lanes appended rows 56–59 and the `41a`–`41d` split without
  re-reading it. `docs/COUNTS.md` counts this table as 48 matched + 15 different = 63
  rows, which **agrees with the table** and disagrees with the heading. The work is real;
  the number is behind. (The other eight "the N ported" headings — `:2175`, `:2325`,
  `:2570`, `:2657`, `:2923`, `:3101`, `:3233`, `:3433` — were checked and **match** their
  tables exactly.)
- **2027-01-01 — the "170 coverage rows" figure is one too many.** `rg -c 'covered_transition('
  packages/core/machines.blood` returns **170**, but `rg -c` counts *lines that match*, and
  `packages/core/machines.blood:569` is the helper **definition**
  (`pub fn covered_transition(...)`). The true row count is **169**, across **15** tables.
  All 15 tables match their upstream machine leg for leg; see `docs/MACHINE-INV.md` §2 and
  §4a for the count that reproduces. (The same artefact is in the §"ModifyWorkflowPropertiesMachine"
  entry above — "**170** `covered_transition(` lines … The `170` includes the
  `covered_transition` function definition" — which is accurate about *why* the number is
  170, but the row count it should be reporting is 169.)
- **2027-01-01 — the machine inventory itself is now recorded.** Upstream has **17**
  `*_state_machine.rs` files, **16 live** (214 transitions written, 212 live); we have
  **15** tables / **169** rows, and all 15 match upstream leg for leg. The **one** live
  machine we do not have is `nexus_operation_state_machine.rs` (43 legs, deferred — see the
  Nexus entries above). (`modify_workflow_properties_state_machine.rs` was the second gap
  when this inventory was first written; PR #82 landed it, and it is now the 15th table.)


## Scope decision — Nexus is PHASED for the submission (2027-01-01)

Decided by the maintainer on the numbers in [NEXUS-SCOPE.md](NEXUS-SCOPE.md), not on vibes. This is a **chosen difference**, not a port bug: a future session finding
Nexus absent should stop here, not start porting.

- **What ships:** everything except Nexus. 15 of upstream's 16 live workflow machines (the missing one is
  `NexusOperationMachine`), 28 of 123 WorkflowService RPCs (the 11 Nexus RPCs are among the unpicked), and the
  `apply_jobs` skip list keeps exactly the two Nexus resolve jobs.
- **What is deferred, by name:** the 54 Nexus-named tests tabulated in NEXUS-SCOPE.md, plus the ledger rows
  `cancel_nexus_operation_command_is_annotated`, `nexus_start_claims_the_request_id_for_starts_and_signals`,
  `test_task_type_combinations_unified`, and the 4 `core_tests/nexus_operations.rs` + 13 `workers.rs` legs.
- **Cost if we later change our mind, measured:** the core slice is 4-5 bounded lanes (~2,650-4,200 LOC);
  the typed-SDK half is ~4,000-7,000 LOC and is a proc-macro/codegen problem, not a porting one. Substrate
  already in the tree: 4,027 LOC generated Nexus protos, all 9 history event types, all 11 typed gRPC stubs.
- **Known coupling, so the phasing is honest:** upstream delivers server-initiated activity cancellation
  (`WorkerCommandType::CancelActivity`) over the Nexus task queue (`heartbeat.rs:310-326`), so
  `worker_command_cancel_activity` is blocked by this decision even though it is not a Nexus feature. It is
  listed here rather than quietly dropped.
- **Why phasing is defensible upstream's own terms:** the typed Nexus SDK sits behind their `experimental`
  Cargo feature (`client/Cargo.toml:22`, `workflow/Cargo.toml:18`, `sdk/Cargo.toml:85`; `sdk/src/nexus.rs:3`
  "may change without notice"). The core machinery is not gated, which is the strongest argument against this
  decision — recorded so the counter-case survives the decision it loses to.

The other missing machine, `ModifyWorkflowPropertiesMachine`, was NOT part of this decision and landed
immediately after it (PR #82, 15th transition table).

## M6 Lane 8 stage 7 — the crate boundary: `packages/workflow` (2027-01-01, branch `feat/m6-lane8-stage7-crate-boundary`)

The last stage of the Lane 8 split: the workflow-authoring declarations MOVE out of
`packages/sdk/workflows.blood` (4634 lines, the repo's largest file) into `packages/workflow`,
mirroring their crate boundary. A MOVE, not a rewrite — names, docs, attribution and behavior
unchanged; only the declarations' home and the call-site qualification change. Suite **991/0/46**
offline and **1032/0/5** live — UNCHANGED from the de178c5 baseline; `blood lint` 3 (baseline,
0 NEW); `sh tools/build-examples.sh` 6/6.

Commits (in order): `dc8590d` wiring (package.blood Dep edges) · `8abc9ef` event-group state
core → workflow · `82acc4a` runtime_model · `11ce71b` cancellation · `a7fc8ba` options ·
`cabb002` workflow_context · (docs).

### Files moved (cluster by cluster)

| ours (packages/workflow/) | LOC | their source (crates/workflow/src/) | their LOC |
|---|---|---|---|
| `workflow_context.blood` | 1967 | `workflow_context.rs` (context + API) + the port's stage-1..6 context surface | 5918 |
| `options.blood` | 771 | `workflow_context/options.rs` (+ the port's `ActivityCloseTimeouts` from sdk) | 1227 |
| `cancellation.blood` | 189 | `cancellation.rs` | 220 |
| `event_groups.blood` | 290 | `event_groups.rs` (moved from `packages/core` in this stage) | 308 |
| `runtime_model.blood` | 271 | `runtime/model.rs` (TimerResult/WorkflowResult/WorkflowTermination family) + the port's resolution types | 330 |
| `event_groups_tests.blood` | 98 | the 6 unit legs + `eg_label_data` split out of `packages/core/event_groups_tests.blood` | — |

`packages/sdk/workflows.blood` 4634 → 1562 lines: what stays is the **sdk-crate side** — their
`workflow_registry.rs` + `workflow_future.rs` (HANDLER_SEQ_BASE, merge_execution_state/merge_u32_list/
issued_op_seq, the handler structs, RegisteredWorkflow, WorkflowFinish, WorkflowDefinitions, the
json_* adapters, WorkflowRunState, DriveOutcome, drive_activation_for, apply_jobs and the
dispatch/find/copy/restore helpers). `packages/core` loses no production edge (its consumers
read the proto-level `EventGroupMarker`s only — `machines.blood:120`, `protosext.blood:966`;
their sdk-core does the same, `crates/sdk-core/src/worker/workflow/mod.rs:1657`'s
`CommandAnnotations` holding `Vec<EventGroupMarker>`s).

### The boundary, verified against their Cargo.tomls (read-only `~/Projects/sdk-rust`)

| their edge | citation | our edge |
|---|---|---|
| `workflow` → `common-wasm` + `macros` ONLY | `crates/workflow/Cargo.toml:46,50` | `workflow` → `temporalio.common` + `temporalio.protos` (`packages/workflow/package.blood`; caps mirror temporalio.common) |
| `sdk` → `workflow` | `crates/sdk/Cargo.toml:59` | `sdk` → `workflow` (C1's Dep) + 5 example packages (C1) |
| `client` → `workflow` is DEV-only | `crates/client/Cargo.toml:89` (inside `[dev-dependencies]` @ :77) | no edge — `packages/client` needed no edits |
| `sdk-core` → `workflow` is DEV-only | `crates/sdk-core/Cargo.toml:177` (inside `[dev-dependencies]` @ :144) | no edge — core keeps its proto-marker consumption |

**Dependency-direction finding:** there is NO `workflow-common` crate (the Lane 8 plan's
assumption) — their `crates/workflow` depends on `common-wasm` + `macros` only, and the
client/sdk-core workflow deps are dev-only test legs. Our direction mirrors theirs exactly:
`workflow` sits below `sdk` and depends only on `common` + `protos`; nothing in `workflow`
points back at `sdk`. Their `pub use temporalio_workflow::{...}` re-export wall
(`crates/sdk/src/lib.rs:104-122`) becomes call-site qualification — Blood has no imports and
no re-exports (language.md), so the sdk's executor and the examples name the moved types
`temporalio.workflow.X` (the POLISH #5 convention; the divergence their re-export hid is now
visible at every call site, which is the honest shape).

The re-export list is also the boundary oracle: of the 33+12 types their sdk re-exports, the
port's slices ride — options + enums + the six experimental option types → `options.blood`;
`WorkflowCancellationToken` → `cancellation.blood`; `EventGroup` → `event_groups.blood`;
`ExternalWorkflowHandle` → `workflow_context.blood`; `TimerResult`/`WorkflowResult`/
`WorkflowTermination`/`StartedChildWorkflow` → `runtime_model.blood` (their two result enums
merge into the port's `WorkflowYield`). The rest is their wasm/async surface
(`WorkflowContextFuture`/`WorkflowContextKey`/`WorkflowContextView`/`CancellableFuture*`/
`SyncWorkflowContext`/`BaseWorkflowContext`/`WorkflowRandomValue`/`WaitConditionOptions`/
`MemoValue`/`StartChildWorkflowOutput` — generic-over-WD futures and view machinery) the port
deliberately does not carry (the plain-value context divergence, dated below).

### Divergences (dated)

- 2027-01-01 — **`ActivityCloseTimeouts` home.** Theirs sits in `common-wasm` (re-exported by
  the workflow crate); the port keeps it next to the options it parameterises
  (`options.blood`). It parameterises `ActivityOptions`/`LocalActivityOptions` at every call
  site, so co-location reads better than a phantom `common` crate the port does not have.
- 2027-01-01 — **`ActivityRef` is a struct, not a trait.** Theirs is a trait in `common-wasm`;
  the port's is a struct (`runtime_model.blood`) because a stored `fn(...)` cannot be generic
  over the trait's associated types. `UntypedActivity` stays in `packages/sdk/activities.blood`
  (its only callers are sdk-side).
- 2027-01-01 — **`WorkflowYield` merges their result family.** Their `WorkflowResult` +
  `WorkflowTermination` + `UnblockEvent` (runtime/model.rs) become one `WorkflowYield` enum in
  `runtime_model.blood`; `packages/sdk/error.blood` keeps the sdk-crate errors only.
- 2027-01-01 — **Visibility crossings (priv → pub), all for cross-package callers:**
  `contains_issued_op` + `put_la_backoff` (the sdk-side `merge_execution_state` calls them),
  `copy_one_resolved` (the sdk's `copy_resolved` calls it), and the proto-bridge helpers
  (`proto_timeout`, `split_close_timeouts`, `cancellation_to_proto`, `versioning_to_proto`) +
  `release_child_token` — their PRIVATE `From<Options> for Proto` impls / builder helpers, pub
  here because the context methods ride the boundary with them. Everything else keeps its
  visibility; same-package callers stay bare.
- 2027-01-01 — **Event-group state home fix.** Their `event_groups.rs` is workflow-crate
  material (`ActiveEventGroups` is `pub(crate)` inside it, `event_groups.rs:50`); the port's
  pre-stage-7 tree had the state in `packages/core` (a Lane 8 split artifact). The move back is
  a layout fix, not a behavior change — core's worker-driven test legs stay in core.
- 2027-01-01 — **The context is a plain value, not `WorkflowContext<WD>` with cached futures.**
  Carried from stage 6, restated at the new home: Blood has no async and a stored `fn(...)`
  cannot declare `needs`/`fails`, so the replay-from-the-start executor owns the context and
  the workflow function mutably borrows it; derivation is consuming
  (`with_event_group(move ctx, g) -> WorkflowContext`), not their `&self` clone.

### Proc-macro decision — the declarative equivalent is already in the tree (deferred, dated)

Their `crates/macros` (3893 LOC; `workflow_definitions.rs` 1424) expands `#[workflow]` /
`#[workflow_methods]` + `#[init]`/`#[run]` / `#[signal]` / `#[query]` / `#[update]` /
`#[update_validator]` into `WorkflowDefinition` + `HasWorkflowDefinition` +
`SignalDefinition`/`QueryDefinition`/`UpdateDefinition` + the `Executable*` impls
(`workflow_definitions.rs:654-925`); the descriptor carries `Vec<String>` of handler NAMES and
the macro generates the name-based dispatch.

Blood has no proc macros. The declarative equivalent ALREADY EXISTS on the sdk side
(`packages/sdk/workflows.blood`): `RegisteredWorkflow` (workflow_type + run fn),
`SignalHandler`/`QueryHandler`/`UpdateHandler` (name + fn — "the registration data IS the
handler"), `WorkflowDefinitions.register/find/all`, the name-based dispatch
(`find_signal_handler`/`find_query_handler`/`find_update_handler`), and the payload-decoding
adapters (`json_workflow_call`/`json_signal_call`/`json_signal_call0`/`json_query_call0`/
`json_update_call`/`json_update_validate_call`/`json_update_validate_call0` +
`unit_finish_value`) — the Executable-impl equivalents. **Decision: defer the macro surface
with the dated reasoning** — their macro derives the descriptor from the TYPE; the port's
examples/tests hand-write the `RegisteredWorkflow` literal with the type name as a string
literal. Same call as the stage-5 plugins deferral: the shape is declarative in both, only the
name-derivation is manual. Nothing further to port.

### Proof

- `blood test`: **991 passed / 0 failed / 46 skipped** (1037 executed) — the de178c5 baseline,
  count-for-count; `TEMPORAL_LIVE=1`: **1032 / 0 / 5** (the 5 skips are the
  `TEMPORAL_RUST_WORKER=1` interop legs); with the worker also up
  (`TEMPORAL_RUST_WORKER=1`): **1036 / 0 / 1** — the one remaining skip is the documented
  ENVELOPE BLOCKER. The interop re-proof post-move: the Blood starter against the freshly
  built sdk-rust `hello-world-worker` returns `get_result=Hello, Temporal!` in 32 ms
  (`workflow_type=HelloWorldWorkflow`, `task_queue=hello-world`, 11-event history,
  describe=Completed — transcript in the test's `--show-output`).
- `blood check` clean; `blood lint` **3** (baseline: history_update.blood:148/:491 +
  update_handle.blood:33, 0 NEW); `sh tools/build-examples.sh` **6/6**.
- POLISH #6 updated below; `packages/sdk/sdk.blood`'s divergence-list note ("Workflow-context
  types live in this package until packages/workflow is ported") retired — it was the pre-move
  state.

## ContinueAsNew preservation legs — the false blocker, closed (2027-01-01, branch `feat/drift-fixes`)

**The upstream leg.** `crates/sdk-core/src/core_tests/workflow_tasks.rs:3474`
`continue_as_new_preserves_some_values` — the WES event carries the run's memo, search
attributes and retry policy; lang answers with a bare
`ContinueAsNewWorkflowExecution { workflow_type: "meow" }`; the shipped
`ContinueAsNewWorkflowExecutionCommandAttributes` must carry the workflow type AND all three
of the run's values.

**The blocker was false.** `docs/CLONE-MAP.md:4973`'s deferred-ledger row named the blocker
"the ContinueAsNew machine is on the Lane 8 branch (`c537734`), NOT in `origin/main`". The
ledger-audit pass proved that wrong (`docs/LEDGER-AUDIT.md` §2 C1):
`git merge-base --is-ancestor c537734 origin/main` succeeds. The machine, its dispatch arm
and the augment were all in the tree. What was missing was a **test leg only** — so the row
sat behind a blocker that a merge had already removed.

**Landed, for real.** `packages/core/continue_as_new_legs_tests.blood` — three legs, all
offline, all in `packages/core` (a test-only slice; **no production change**):

**The ledger row's VERDICT is now stale too.** When the audit checked it, the row said
"deferred" and that verdict was right — only its *reason* was false. It is no longer right:
the leg is ported. `docs/CLONE-MAP.md:4973`'s blocker cell should now read
**✓ LANDED** — `packages/core/continue_as_new_legs_tests.blood` — like the other landed
rows in that same table (`✓ **LANDED**` at `:4975` and the rest). **This file is
append-only for this lane, so the row was not edited here**; two sibling lanes are
appending to it concurrently. The entry below is the record.

| leg | what it pins |
|---|---|
| `continue_as_new_preserves_some_values` | the shipped server command carries the run's memo, search attributes and retry policy, plus the lang command's workflow type |
| `continue_as_new_preserves_some_values_on_the_augmented_lang_command` | the AUGMENTED lang command (`wm_augment_continue_as_new`) carries them too — so a divergence in the projection cannot hide one in the augment |
| `continue_as_new_explicit_values_win_over_the_runs` | the augment is CONDITIONAL: a lang command that sets its own values keeps them (their `if attrs.memo.is_empty()` / `if attrs.retry_policy.is_none()` / `if attrs.search_attributes.is_none()`) |

**The path the leg drives** (upstream drives it through the worker; the port drives the
orchestrator, which is the same value one step earlier — the server command is
`continue_as_new_cmd_to_api(augmented)`, a pure projection, and the leg asserts BOTH sides):

```
WES event (memo / search_attributes / retry_policy)
  → driven_workflow_start           (packages/core/machines.blood:214)
  → DrivenWorkflow.started_attrs
  → wm_augment_continue_as_new       (packages/core/workflow_machines.blood:540)
  → ContinueAsNewWorkflowExecutionCommandAttributes
```

**No `packages/sdk` work was needed.** The lang surface was already complete:
`packages/sdk/workflows.blood`'s `ContinueAsNewOptions.into_request` (`:494`) carries `memo`
/ `search_attributes` / `retry_policy`, and `packages/core/workflow_machines.blood:2186`'s
`.ContinueAsNewWorkflowExecution` dispatch arm calls the augment before the machine is
created. The upstream leg's lang command sets none of the three, so the preservation is
entirely the core's work — which is why the leg lives in `packages/core` and not in the lang
slice.

**The verdict.** Their leg asserts `assert_eq!(a.memo, wes_attrs.memo)` — equality of the
whole map. The port asserts the same three values field-by-field, because the Blood proto's
memo is a `Vec<MemoEntry>` on the lang side and a `Memo` on the server-command side (their
`HashMap<String, Payload>` is both at once). Their map holds one entry each, so ordering is
not a difference. **matched** — the preserved set is the same three values, read from the
same source (the run's start attributes).

## Heading-count corrections — the parity table's own rows vs its heading (2027-01-01, branch `feat/drift-fixes`)

The drift pass's other doc-only findings, recorded here because this file is
**append-only** — the headings themselves are not rewritten.

- **2027-01-01 — `docs/CLONE-MAP.md:2757`'s heading count is behind.** The heading reads
  *"### Parity — the 55 ported tests"* but the table under it has **63** rows (numbered
  1–59 plus `41a`–`41d`, one upstream test split into four legs). Every one of the 63
  carries a verdict: **48 matched + 15 different**. The heading was accurate at `6d89862`
  ("55 client-crate unit tests", which added rows up to 55) and was never updated when
  later lanes appended rows 56–59 and the `41a`–`41d` split. `docs/COUNTS.md` counts this
  same table as "M6 Lane 5 client unit tests | 48 | 15 | 0 | 0" — 63 rows — so **the
  heading is the odd one out**: it disagrees with the table under it AND with COUNTS.md,
  while the two others agree. Re-derived at `bb24de2`: the verdict split is 48 / 15,
  unchanged. *(This was already flagged by the ledger-audit pass at
  `docs/LEDGER-AUDIT.md` §2 C9; the prose was not edited then.)*

## Live-integration sweep — the schedule_tests.rs legs, by name (2027-01-02, branch `feat/live-integ-sweep`)

The LIVE-INTEGRATION SWEEP's first file. `packages/core/live_schedule_integ_tests.blood` (NEW,
13 legs) ports **every named leg** of temporalio/sdk-rust
`crates/sdk-core/tests/integ_tests/schedule_tests.rs` @ 5aee6c9 against the dev server
(h2c `127.0.0.1:7233`, namespace `default`). The ledgers named "the calendar / list / input integ
legs" as unported (the 2027-01-01 `feat/worker-heartbeat` entry); this closes that row by name —
the consolidated `packages/client/schedule_live_tests.blood` leg stays, and the by-name legs are
additive.

These are CLIENT-side legs (no worker): a schedule is a server-side construct, and every
observable is a `DescribeSchedule` / `ListSchedules` answer. Conventions: unique ids per leg
(`new_uuid_v4`), NO sleeps — the three legs that wait for an eventual server observable
(`create_schedule_with_trigger_immediately`, `trigger_schedule`, `list_schedules`) scan with a
bounded retry loop (`livei_wait_action_count` / the inline list scan), the same shape as the
`list_workflows` leg's eventually-consistent rescan. Every leg deletes its schedule; the
workflows a trigger starts stay open on the shared `my-task-queue` with unique ids
(cleanup-tolerant, as the `list_workflows` leg established).

`blood check` clean; `TEMPORAL_LIVE=1 blood test -k "live integ:"` — **23/23 green** (the 13 new
legs + the 10 existing lane-5c client legs, unchanged). Offline the 13 legs skip
(`TEMPORAL_LIVE` unset).

### Parity — the 13 ported legs (their name → ours)

| their leg | ours | status |
|---|---|---|
| `schedule_tests.rs::create_and_describe_schedule` | `live integ: create_and_describe_schedule — a paused schedule describes its note and conflict token` | matched |
| `schedule_tests.rs::create_schedule_with_calendar_spec` | `live integ: create_schedule_with_calendar_spec — the server normalizes the calendar into structured_calendar` | matched |
| `schedule_tests.rs::create_schedule_with_trigger_immediately` | `live integ: create_schedule_with_trigger_immediately — the initial patch fires the action at create` | matched |
| `schedule_tests.rs::pause_and_unpause_schedule` | `live integ: pause_and_unpause_schedule — the patch RPCs flip the state and carry the note` | matched |
| `schedule_tests.rs::update_schedule` | `live integ: update_schedule — the describe/update round-trip replaces the note` | matched |
| `schedule_tests.rs::trigger_schedule` | `live integ: trigger_schedule — an explicit trigger fires the action` | matched |
| `schedule_tests.rs::backfill_schedule` | `live integ: backfill_schedule — a past-window backfill is accepted on a paused schedule` | matched |
| `schedule_tests.rs::delete_schedule` | `live integ: delete_schedule — the deleted schedule describes as NotFound` | matched |
| `schedule_tests.rs::get_schedule_handle_for_existing_schedule` | `live integ: get_schedule_handle_for_existing_schedule — the id-obtained handle describes the schedule` | matched |
| `schedule_tests.rs::list_schedules` | `live integ: list_schedules — three created schedules are listed and counted` | matched |
| `schedule_tests.rs::describe_accessors_match_created_values` | `live integ: describe_accessors_match_created_values — every accessor reads the created values` | matched |
| `schedule_tests.rs::create_schedule_with_workflow_input` | `live integ: create_schedule_with_workflow_input — the raw payload input round-trips through describe` | matched |
| `schedule_tests.rs::schedule_action_start_workflow_encodes_typed_input` | `live integ: schedule_action_start_workflow_encodes_typed_input — the typed input decodes back` | matched |

### Divergences

- 2027-01-02 — **their `eventually(10s)` becomes a bounded scan.** The three legs that wait for
  the server (`trigger_immediately` at create, `trigger`, and the list index) re-describe /
  re-list in a tight loop with a 100-attempt budget instead of a wall-clock `eventually`: each
  iteration is a server round trip, so the loop is paced by the server and the budget turns a
  hang into a legible assertion failure. Same precedent as the `list_workflows` leg.
- 2027-01-02 — **the calendar leg asserts the SERVER-normalized form.** Their
  `ScheduleCalendarSpec::builder().hour("2-7")` is sent as a deprecated `CalendarSpec` and the
  server reads it back as one `StructuredCalendarSpec` — their test asserts
  `structured_calendar.len() == 1`, and so does ours (the client's `into_proto` writes the
  deprecated field on both sides).
- 2027-01-02 — **the typed-input leg names the workflow type at the action site.** Their macro
  derives `ScheduleInputWorkflow` from the Rust type; the port writes the same string at the
  `ScheduleAction.start_workflow` site (the standing macro-surface divergence, stage 7's dated
  decision). The observable — `workflow_type() == "ScheduleInputWorkflow"` and `args::<str>() ==
  "hello"` — is identical.
- 2027-01-02 — **the backfill window is wall-clock.** Their `[SystemTime::now - 2h, now]` uses
  `std.time.wall_ns()` — the same source the worker heartbeat's timestamps read (0.0.28 has no
  `SystemTime` value; `std.time.Timestamp { ns }` literals are the tls-leg precedent).
- 2027-01-02 — **`update_schedule`'s updater is a trailing closure.** Their
  `handle.update(|u| u.set_note(...))` takes `&mut ScheduleUpdate`; the port's
  `ScheduleHandle.update` takes `(move ScheduleUpdate) -> ScheduleUpdate` (the value-type
  divergence the handle's doc comment already names). Same wire, same assertion.

## Live-integration sweep — the workflow integ legs (2027-01-02, branch `feat/live-integ-sweep`)

The sweep's second file. `packages/core/live_workflow_integ_tests.blood` (NEW, 9 legs) ports the
server-driven workflow legs of temporalio/sdk-rust `crates/sdk-core/tests/integ_tests/` @ 5aee6c9
that the mini-runner pattern can express TODAY — by name. The mini-runner shape is the established
one (the feature matrix): the test plays lang, a real worker polls the dev server's task queue,
and every claim goes through the recorded HISTORY or a describe/result answer. Unique ids per leg,
NO sleeps: every wait is a job-scanning loop bounded by a poll budget (`live_job_helpers.blood`);
the 25-run and 5-run multiplexed legs carry a 200-poll budget (4x the 50/10 minimum polls) and say
so in their headers.

`blood check` clean; `TEMPORAL_LIVE=1 blood test -k "live integ:"` — **32/32 green** (the 9 new
legs + the 13 schedule legs + the 10 lane-5c client legs). Offline the 9 legs skip.

### Parity — the 9 ported legs (their name → ours)

| their leg | ours | status |
|---|---|---|
| `workflow_tests.rs::signal_workflow` | `live integ: signal_workflow — two self-signals ride their own workflow tasks, then the run completes` | matched |
| `workflow_tests.rs::fail_workflow_execution` | `live integ: fail_workflow_execution — a timer-driven workflow fails with an application failure` | matched |
| `workflow_tests.rs::parallel_workflows_same_queue` | `live integ: parallel_workflows_same_queue — 25 timer workflows share one queue and all complete` | matched |
| `cancel_wf.rs::workflow_cancellation_records_details` | `live integ: workflow_cancellation_records_details — a cancelled run carries the cancellation details` | matched |
| `cancel_wf.rs::cancel_during_timer` | `live integ: cancel_during_timer — an external cancel closes the run as Canceled` | matched |
| `continue_as_new.rs::continue_as_new_happy_path` | `live integ: continue_as_new_happy_path — five continued runs chain to a final completion` | matched |
| `modify_wf_properties.rs::sends_modify_wf_props` | `live integ: sends_modify_wf_props — the memo upserts land in describe and history` | matched |
| `queries_tests.rs::simple_query_legacy` | `live integ: simple_query_legacy — a legacy query is answered while the run is open` | matched |
| `queries_tests.rs::multiple_concurrent_queries_no_new_history` | `live integ: multiple_concurrent_queries_no_new_history — three concurrent queries are buffered without advancing the run` | different |

### Divergences

- 2027-01-02 — **the query answer is a json/plain payload, not raw bytes.** Their
  `simple_query_legacy` asserts `q_resp.payloads[0].data == b"response"` (their converter writes
  raw); the port's JSON-only converter encodes the string, so the leg asserts the DECODED value.
  The standing converter divergence; the round trip is the same.
- 2027-01-02 — **the cancellation details are a bare JSON string, not a typed struct.** Their
  `cancelled_with_details(CancellationDetails { reason })` serializes a struct; the port's lang
  command carries the bare string. The machinery under test — `CancelWorkflowExecution.details`
  → the `WorkflowExecutionCanceled` event → `get_result`'s `Cancelled { details }` →
  `WorkflowResultDetails.deserialize` — is fully exercised either way.
- 2027-01-02 — **`multiple_concurrent_queries_no_new_history` runs THREE queries, not ten, and
  asserts the event SHAPE, not the clock.** Their ten concurrent queries + `elapsed < 9s` guard
  against task redelivery; the port's three (nested in a flat four-branch `all`) prove the same
  buffering, and the "no new history" claim becomes: zero `WorkflowExecutionSignaled` /
  `TimerStarted` / child events after the queries, then a terminate still closes the run.
- 2027-01-02 — **the signal leg records signal NAMES until both arrive.** Their test accepts one
  or two signals per activation (server ordering); the port's scan loop records each name it sees
  and completes the run once BOTH have arrived — the same acceptance, robust to either ordering.
- 2027-01-02 — **`cancel_during_timer` holds a 60s timer instead of a bare condition wait.**
  Their `CancelledWf` waits on a condition; the port's run holds an outstanding 60s timer so the
  external cancel truly lands "during" outstanding work (the leg's name). The assertions — the
  cancel reason on the `CancelWorkflow` job, `WorkflowExecutionCancelRequested` +
  `WorkflowExecutionCanceled` in history, describe status `Canceled` — are theirs. *Re-doable now
  `wait_condition` landed (branch `feat/wait-condition`): their `CancelledWf` waits on a CONDITION
  — the port's 60s-timer stand-in could become a `wait_condition(|_| false)` park (the faithful
  "during outstanding work"); the timer shape is a valid stand-in meanwhile. **LANDED** —
  2027-01-02, branch `feat/cancel-during-timer`: the park IS the `wait_condition` wait; see the
  `## cancel_during_timer re-done` section.*
- 2027-01-02 — **the fail leg asserts more than their test.** Their
  `fail_workflow_execution` issues `FailWorkflowExecution` and stops; the port additionally
  asserts `get_result` fails with `Failed` and the history carries `TimerStarted` +
  `WorkflowExecutionFailed` with the `"I'm ded"` message.
- 2027-01-02 — **the continue-as-new leg walks the chain through the histories.** Their test runs
  the worker to done and stops; the port additionally asserts `get_result` (follow_runs, the
  default) returns the FINAL run's result and walks the four `WorkflowExecutionContinuedAsNew`
  links (`new_execution_run_id`) to the final `WorkflowExecutionCompleted`.
## Gap-fixes-7 — cache-0 ending eviction (2027-01-01)

Their `process_post_activation` (`workflow_stream.rs`) requests `WorkflowExecutionEnding`
whenever a finished run's WFT was reported. The cache size is not part of that check. The
zero-size *auto*-eviction (`request_eviction_of_lru_run`, reason `CacheFull`, after every WFT
with no pending work) is a different path and stays off: hello-world and the redelivery legs
retain an unfinished run across WFTs at the default `max_cached_workflows = 0`.

`WorkflowsState.evict_finished_at_zero` is the ending-eviction check alone. `qs_set_cache(0)`
sets it. A finished run is retained until lang completes `RemoveFromCache`, which is what
`preserves_queries_buffered_during_same_run_eviction`'s cache-0 rows need. The default stays
the M4c drop (`retained == 0` the moment the completion returns).

Combo after this commit: **18 of 36** (counts 1–3 × cache 0, 1, 10 × both fetch flags). The
shutdown half is the next item.

## Gap-fixes-7 — shutdown does not strand buffered queries (2027-01-01)

Their `Worker::initiate_shutdown` (`crates/sdk-core/src/worker/mod.rs:1656`) cancels the
shutdown token, unregisters the eager slot provider, bumps the workflow stream, and tells
the activity manager to stop polling. It does **not** close the workflow-task semaphore.
Buffered queries already hold the permits the pull buffer took before the task entered the
stream, so closing nothing cannot strand them.

This port's `initiate_shutdown` does close the workflow dealer (the pull harness has no
background poller to stop otherwise), and `SlotDealer.acquire` returns `None` once
`Shutdown` is triggered. A query that waited until delivery to take a slot was stranded.
The fix is their order, not removing the close: `workflows_enqueue_query_alongside` takes
the permit with `try_acquire` and stores it on `InboxQuery`. Delivery uses that permit.
`Workflows.shutdown` releases any inbox permit that was never applied.

`preserves_queries_buffered_during_same_run_eviction` is now **36 of 36**. The activity
manager is provided in the leg (`initiate_shutdown` `needs` it even when the body only
calls it for remote activities). Their `ShutdownWorker` RPC's `Unimplemented` is swallowed,
matching their spawned task.

## Gap-fixes-7 — legacy-query catch-up stream (2027-01-01)

**The stream gap was stale.** `MocksHolder.push_poll` (`packages/core/test_help.blood`) appends
to a live scripted queue and clears `all_work_delivered`. A leg can inject tasks after it has
observed the LA heartbeat (`force_create_new_workflow_task` on `RespondWorkflowTaskCompleted`).
That is their unbounded channel + `Notify`. No new seam was required.

**The leg was driven that way and is not landed.** After the heartbeat, the injected legacy
query's history fails to apply (`No command scheduled for event`). `wf_autofail_history_apply`
reports that through `failed_completion`'s `LegacyQuery` arm — one query RPC. Their test
asserts zero. The other two asserts matched: activations `start, eviction, start, eviction`,
and one `NonDeterministicError` on workflow task 3.

Suppressing the query RPC would diverge from their `failed_completion`
(`managed_run.rs`, the `LegacyQuery` arm for `Nondeterminism` / `Fatal`) and from the landed
`qx_query_failure_because_nondeterminism_legacy`, which pins that same message on the query
RPC. The zero-RPC observable is not a missing poll stream.

## Gap-fixes-7 — sends_modify_wf_props live (2027-01-01)

Their `sends_modify_wf_props` (`integ_tests/workflow_tests/modify_wf_properties.rs`) starts
`can_upsert_memo`, upserts `cat_name` / `cute_level` / `temporary`, removes `temporary`, and
asserts describe. The port plays lang against `127.0.0.1:7233` (`TEMPORAL_LIVE=1`): one
completion carries both `ModifyWorkflowProperties` commands and `CompleteWorkflowExecution`.
`get_result` is the wait. Describe returns `enchi` / `9001` and does not contain `temporary`.
History contains `WorkflowPropertiesModified` and `WorkflowExecutionCompleted`. Removal is
`binary/null`, the same sentinel `WorkflowContext.upsert_memo_with_options` writes for `None`.
No `packages/workflow` edit.

## Gap-fixes-7 — tuner rows are not closed by a data-shaped supplier (2027-01-01)

Checked, not changed. The two Nexus-report rows are not Nexus:

- `tuner_holder_options_nexus_resource_based` builds a resource-based supplier and calls
  `nexus_task_slot_supplier()`. A data tag could make `build_tuner_holder` return instead of
  `ResourceBasedNotImplemented`, which is all their test asserts. It would not close the row:
  `SlotProvider.try_reserve_wft_slot` (`slot_provider.blood`) calls `SlotDealer.try_acquire`,
  not a supplier `reserve_slot`. The ramp / min / sysinfo behavior their supplier implements
  has nowhere to run, and `resource_based_supplier_is_not_implemented` pins the refusal.
- `tuner_holder_options_nexus_custom` passes `Arc<dyn SlotSupplier>` (`TestSlotSupplier` with
  `reserve_slot` / `try_reserve_slot` / `mark_slot_used` / `release_slot`). Blood has no trait
  objects. A named data variant cannot accept that impl, and the slot provider would still
  ignore it. Still deferred.

## The parity roll-up is now measured, not tallied (2027-01-01, `feat/counts-refresh`)

`docs/COUNTS.md` was a hand-tallied roll-up of every parity table in this file. It went stale
because a lane that added a table had to remember to re-tally, and because the previous
roll-up's 40-table population never counted **5 of the 45** status tables that were already in
this file. The lesson is the same one `tools/status.sh` (PR #89) taught the README's Status
block: a number nobody can re-run drifts, so the number is now produced by a tool.

**`tools/count-parity.py` is the source of truth for the roll-up from now on.** It walks this
file's markdown tables mechanically, finds every table with a `status` column, classifies each
row's verdict cell, and prints the totals — in the two scopes `docs/COUNTS.md` has always
kept (the **contemporaneous** tables, and the **inclusive** scope that adds the reconstructed
M6 Lane 1 table). PR #85 documented why both scopes are legitimate; they are not merged.

The rule is one sentence: **a table is a status table iff its header row contains a `status`
column**, and a row's verdict is that cell's first verdict word (`matched` / `different` /
`deferred`). Three tables carry a `status` column but are **not** test tables and are excluded
by name — the L0-k builder-helper inventory, the client RPC-widening surface, and the Lane 8
stage 5 builder-field inventory. Rows whose cell is an **exclusion note** rather than a verdict
are **unclassified**, and are reported rather than dropped; there are **2** of them today.

**What this file is NOT edited for.** The parity tables that still have **no** `status`
column — the Lane 8 stage 3 leg tables (26 rows) and the Lane 8 stage 6 legs (13 rows),
39 rows in all — are the next marking job, and marking them means ADDING a column to an
existing table, which is a rewrite, not an append. This file is append-only on this branch
(two sibling lanes append to it concurrently), so they are **reported in `docs/COUNTS.md` as
uncounted** rather than folded in. Their rows contribute **0** to the totals until a lane
owns the marking.

Two **stale cells** were found by diffing this file cell-by-cell between PR #85's tree and
`main` @ `68694f4`; they are recorded in `docs/COUNTS.md`'s flip ledger and are NOT edits here:

- `core_tests/workflow_tasks.rs::both_normal_and_sticky_pollers_poll_concurrently` — the L0-c
  status cell at `:2421` still reads `deferred`, but the ledger at `:5029` has carried
  **different** since `feat/gap-fixes-5` (PR #85): both queues are polled with two slots
  outstanding; it is not upstream's ratio balancer.
- `envconfig`'s `tls_enablement` — the cell at `:4944` still says *"connect does not apply it"*,
  but `feat/gap-fixes-6` (PR #87) applied `tls_options` at channel open. The verdict is still
  `matched`; the parenthetical is stale.

The roll-up's own numbers are in `docs/COUNTS.md` §"Roll-up refresh (2027-01-01)".

## WorkflowHistory JSON round-trip (2027-01-01, branch `feat/history-json`)

The ledger line "no `Json` derive" was stale. `std.json` has `@derive(std.Json)` (rename, alias,
`raw`, `deny_unknown_fields`). What is still true, at the symbol: generated
`temporal.api.history.v1.History` / `HistoryEvent` cannot take that derive.
`proto.UnknownFields`, `google.protobuf.Timestamp` and `google.protobuf.Duration` have no
`std.Json` impl, bytes on the wire are base64 rather than a JSON array of `u8`, and Blood's
externally tagged newtype enum encodes as `{"Variant":{"0":...}}` while prost encodes
`{"Variant":{fields}}` (`workflow_handle.rs:407-416` is `serde_json` of prost's derived serde,
not protojson). A derive on the generated struct was never the viable path.

Landed a hand-written codec (`packages/common/history_json.blood`) and
`WorkflowHistory.from_json` / `to_json` (`packages/client/workflow_handle.blood`). Mirrored:

| their leg | where | ours |
|---|---|---|
| `workflow_history_workflow_id_roundtrips` | `crates/client/src/workflow_handle.rs:1605-1626` | `client_workflow_handle_tests.blood` — id equality plus encoded-event equality |
| `from_json(include_bytes!(opentelemetry_replay_history.json))` | `crates/sdk-core/tests/integ_tests/plugin_tests.rs:606-610` | `core/history_json_tests.blood` decodes the vendored fixture (5 events) and round-trips the encoded events |
| `to_json` then `from_json`, workflow id | `crates/sdk-core/tests/integ_tests/workflow_replayer_tests.rs:150-152` | the same core test |

Supported attribute variants (the ones those fixtures and the unit test use):
`WorkflowExecutionStarted`, `WorkflowTaskScheduled`, `WorkflowTaskStarted`,
`WorkflowTaskCompleted`, `WorkflowExecutionCompleted`, including the nested
`WorkflowType` / `TaskQueue` / `Payloads` / `Header` / `WorkerVersionStamp` (`buildId`) /
`WorkflowTaskCompletedMetadata` / `MeteringMetadata` / `Priority` / RFC 3339 timestamps /
prost-wkt durations (`"10.000000000s"`). Any other attribute variant fails
`HistoryJsonError.Json` naming the variant — it is not dropped. Also refused when populated:
`links`, `event_group_markers`, `user_metadata`, `principal`, `Payload.external_payloads`, and
the started-event messages that are null in the fixture (`Failure`, `RetryPolicy`, `Memo`,
`SearchAttributes`, `ResetPoints`, `Callback`, deployment / session / time-skipping / Nexus
context). Timestamp encode is `Z` only (no numeric offset). Negative timestamps are refused.

Not this slice: the sdk replayer call that consumes the decoded history
(`packages/sdk/replay_tests.blood:30` still says the round-trip is deferred — left untouched;
that comment is now stale). `WorkflowHistoryIterator` is not a symbol in sdk-rust; paginated
history remains the existing eager-fetch divergence. `history_builder.blood` does not write
JSON fixtures today — making canned histories human-editable JSON is a follow-up, not done here.

Divergence: `from_json` takes `str` (their `&[u8]` of UTF-8 JSON); `to_json` is synchronous and
returns `str` (theirs is async `Vec<u8>` because it drains the lazy stream). `WorkflowHistoryError`
has `Fetch` and `Json`, matching `workflow_handle.rs:396-402`; only `Json` is produced by the
codec.

## Naming — `core_tests_query_stream` (2027-01-01, branch `feat/history-json`)

`d629a25` (#77) renamed four `core_tests_*.blood` files to `core_*_tests.blood` because they
are not `*_tests.blood`, so `blood build` compiles them, and their `test` blocks called
helpers that live only in an excluded `*_tests.blood` file (`unbound_name`). The commit
explicitly left the other seven: they reference only helpers in files the build includes
(`test_help.blood` and the like), and renaming them would churn this file for no build benefit.

`core_tests_query_stream.blood` is one of those seven. It does not call a `*_tests.blood`-only
helper (`hist_to_poll_resp` / `build_mock_pollers` / `complete_workflow_completion` live in
`test_help.blood`; `LEGACY_QUERY_ID` is in `protosext.blood`). Its tests were never silently
excluded from `blood build` — the `core_tests_*` name is what *includes* them. The four
siblings were renamed the other way, so the build would *stop* compiling tests that called
excluded helpers; those tests still run under `blood test`. This rename is the same
destination convention, applied to the file sprint 7 flagged, with no body change.

Sweep (`git ls-files | rg 'core_tests_|_tests_[^b]'`, plus every non-`*_tests.blood` file
whose `test` blocks call a symbol defined only in a `*_tests.blood` file): no other file
breaks the #77 rule. The remaining seven `core_tests_*.blood` files stay, for the reason
`d629a25` gave. `start_timer_cmd` hits in those files are comments, not calls.

## The two unclassified parity rows — adjudicated (2027-01-02, branch `feat/parity-ci-gate`)

Two rows the roll-up reported as **unclassified** are adjudicated here. One is a malformed
table row and its verdict is now knowable from the tree; the other is legitimately **not a
parity row** and stays unclassified on purpose.

**1. `ModifyWorkflowPropertiesMachine`'s `sends_modify_wf_props` row — the malformed
2-cell row, now a 3-cell row carrying a verdict.** The row's status cell was `✓ **LANDED**
(feat/gap-fixes-7)`, which is not one of the three verdict words (`matched` / `different` /
`deferred`), AND the row had only 2 cells against the table's 3-cell header
(`their test | the port | status`) — the port cell and the status cell had been merged into
one. `tools/count-parity.py` therefore read the verdict from the LAST cell, found no verdict
word, and counted the row **unclassified** while reporting the malformation.

**The row's verdict IS knowable from the tree — it is `matched`, and the evidence type is
tree-proven.** `packages/core/modify_wf_props_live_tests.blood` carries
`test "live: sends_modify_wf_props — describe and history show the upserted memo"`, and that
test asserts the same observables upstream's leg asserts: `cat_name=enchi` and
`cute_level=9001` in `Describe`, `temporary` **removed** from the memo, and
`WorkflowPropertiesModified` present in the history. The row is therefore
`matched (feat/gap-fixes-7, tree-proven: …)` and the `the port` cell names the file — a
**formatting fix plus a verdict**, made in place on this row only. No prose above was
rewritten; the judgment is the entry above it.

**2. L0-g's `per_worker_ratelimit` row — legitimately NOT a parity row; it stays
unclassified.** The row reads `| per_worker_ratelimit | — | not this slice (rate limiter, not
heartbeats) |`. Its port cell is `—` and its status cell is a **scope pointer**, not a
verdict: it says the leg is *out of scope for the heartbeat lane*. The leg itself **is**
ported and **is** a parity row — but in the **"Poll rate limiter"** table above, where
`per_worker_ratelimit` reads `matched` (`>= 0.5s` and `< 1s` at 2/s with `SimpleMaximum(5)`).
Marking the L0-g row `matched` or `deferred` would **double-count a leg already counted in
the table that owns it**, and inventing either verdict would be wrong: it is neither ported
by this lane nor deferred by it. It stays **unclassified** — a cross-reference, not a
parity row — and `tools/count-parity.py` reports it as such, which is the correct outcome.
**Recorded 2027-01-02 so nobody re-litigates it.**

## Worker-descriptor RPCs (2027-01-01, `packages/client` + `packages/core`, branch `feat/list-workers`)

`ListWorkers` and `DescribeWorker` are the `proxier!` entries their `worker_heartbeat_tests.rs`
integ legs call. Both tags are `namespaced_request!` only (30s deadline, not `IsUserLongPoll`).
The proto types were already generated. `RecordWorkerHeartbeat` was already landed; the pump
now copies a caller-attached `HeartbeatSlotSnapshot` (dealer available/used, supplier kind
`"Fixed"`, the one `PollScaler`'s poller reading) onto the payload so the server echoes real
worker data.

| file | their source |
|---|---|
| `packages/client/worker_descriptor_rpc.blood` | `grpc.rs` `list_workers`, `describe_worker` |
| `packages/client/worker_descriptor_rpc_tests.blood` | the tag: not `IsUserLongPoll` |
| `packages/core/worker_heartbeat.blood` | snapshot copy + `detect_worker_environment` (the fields `assert_worker_environment` reads) |
| `packages/core/worker_heartbeat_live_tests.blood` | `integ_tests/worker_heartbeat_tests.rs`, by name |

### Parity — the 9 integ legs

| their test | status |
|---|---|
| `docker_worker_heartbeat_basic` | deferred — blocked on heartbeat collection of PluginInfo and StorageDriverInfo (proto types exist) and the docker OTEL exporter |
| `worker_heartbeat_without_exporter` | deferred — blocked on heartbeat collection of PluginInfo and StorageDriverInfo (proto types exist; not copied onto the heartbeat) |
| `docker_worker_heartbeat_tuner` | deferred — blocked on `ResourceBasedSlotSupplier` (absent; `TunerError.ResourceBasedNotImplemented` is the stand-in) |
| `worker_heartbeat_sticky_cache_miss` | matched (`total_sticky_cache_miss >= 1` after an incremental task for an evicted run) |
| `worker_heartbeat_multiple_workers` | matched (environment, shared grouping key, key filter, describe vs list, `ShuttingDown`) |
| `worker_heartbeat_failure_metrics` | matched (activity `total_failed_tasks == 3`, workflow `total_failed_tasks == 1`, `last_interval_failure_tasks >= 1`) |
| `worker_heartbeat_no_runtime_heartbeat` | matched |
| `worker_heartbeat_skip_client_worker_set_check` | matched (environment absent; slot kind `Fixed` and the workflow poller reading echoed) |
| `worker_heartbeat_reports_storage_driver_types` | deferred — blocked on `WorkerConfig.storage_drivers` (absent; `StorageDriverInfo` is a proto type, not collected) |

Live, `TEMPORAL_LIVE=1`, 127.0.0.1:7233, the three matched legs green twice (second with
`BLOOD_NO_VERDICT_CACHE=1`). The six blocked legs skip with the symbol above even when the
server is up. Offline they skip on `TEMPORAL_LIVE`.

### Divergences

- 2027-01-01 — **Slot and poller info are a snapshot the caller attaches, not an in-memory meter.** `capture_heartbeat_snapshot` reads `SlotDealer` and the one `PollScaler` this provide holds. Their callback closes over four `PollerHeartbeatState`s and `WorkerHeartbeatMetrics`. Sticky and nexus poller info stay unset.
- 2027-01-02 — **Sticky-cache and slot counters are the subsystems' own tallies, read at snapshot time.** Hit is an incremental real update that reused a cached run (`managed_run`). Miss is an incremental task for a run not in the cache, counted before the refetch (`workflow_stream`). Size is `Workflows.cached_workflows` (their `RunCache.len` gauge). Workflow `total_processed_tasks` is the `wf_task_latency` call count; `total_failed_tasks` is `FailedActivationWFTReport` construction. Activity processed/failed are `act_execution_latency` / `act_execution_failed`. `last_interval_*` is the client's `update_slots` delta, stored on the heartbeat slot. PluginInfo, StorageDriverInfo, and the docker OTEL exporter are still absent.
- 2027-01-01 — **`detect_worker_environment` is opt-in.** Native runtime, empty version, platform architecture from `std.os.host_cpu`, macos vs linux from `std.os.macos`. OS version, libc, and hosting environments (docker / k8s / lambda) stay unset — no `sysinfo`, no `/.dockerenv`. The unit-test presence flag is still an empty `EnvironmentInfo` unless the slot sets `detect_environment`.
- 2027-01-01 — **Host name is still caller-supplied** (`"blood-worker"` in the live legs). Process id is `std.os.current_pid`, not `gethostname` / `process::id`.
- 2027-01-01 — **`skip_client_worker_set_check` still does not admit a second worker.** The flag is accepted; the single-worker registry rejects overlap anyway. The integ leg starts one worker, so the server-visible claim (a heartbeat with no environment) holds. **Superseded 2027-01-01** — the multi-worker registry honors the flag (§"Client worker registry — multi-worker"): `register_rejects_an_overlapping_worker` vs `skip_client_worker_set_check_admits_the_second_worker`.
- 2027-01-01 — **Describe vs list is field-wise**, not prost `Eq`. We do not hold both decoded heartbeats as owned values at once. Compared: instance key, task queue, identity, environment, status.
- 2027-01-01 — **`ListWorkers` and `DescribeWorker` are RPCs 29 and 30 of 123.** `git grep` only sees tracked files, so `status.sh` reports 30 once these wrappers are committed.

## The integ-sweep tail — the `legacy_query_must_not_execute_local_activity` gap (2027-01-01, branch `feat/integ-tail`)

The live-integration sweep (PR #91) left six groups of `integ_tests/` legs named as needing
surfaces. This lane re-verified each prerequisite IN THE TREE and ported the legs whose
machinery genuinely exists.

**The first leg is the fresh gap the counterpart-harvest lane (PR #97) found**: upstream's
`crates/sdk-core/tests/integ_tests/workflow_tests/local_activities.rs::legacy_query_must_not_execute_local_activity`
@3026 (4 rstest cases: `task_started` × `cached` × `unchunked` — upstream's `#[values(false,
true)] unchunked` doubles the four `#[case]` rows to EIGHT). It was ported NOWHERE and appeared
in NO deferred list. It is now ported BY NAME.

`packages/core/legacy_query_la_tests.blood` (NEW, one test) drives the mock poll harness with
upstream's own history (WES, a full workflow task, a remote activity scheduled/started/completed,
a scheduled-and-started workflow task) and upstream's own scripted sequence (the legacy-query task
FIRST, then the workflow task). The port's `MockPollCfg.from_resp_batches` scripts both.

### Parity — the ported leg

| their leg | ours | status |
|---|---|---|
| `integ_tests/workflow_tests/local_activities.rs::legacy_query_must_not_execute_local_activity` | `packages/core/legacy_query_la_tests.blood::legacy_query_must_not_execute_local_activity` | matched |

The three claims, one for one:

| # | upstream's claim | the port's assertion |
|---|---|---|
| 1 | the activation's timestamp is the **HISTORY's** time, not the wall clock (the asserts @3106 / @3132 / @3160) | the first activation's timestamp is the first workflow task's started event's time (`1_700_000_000 + 3`, upstream's `100 + 3`); the activity-resolution activation's timestamp is the history's LAST event's time — upstream's `next_task_time` — and its `history_length` is the history's length |
| 2 | the timestamp **PERSISTS UNCHANGED** across the legacy-query activation (the assert @3132) | the query activation's timestamp equals the previous activation's timestamp — unchanged |
| 3 | the legacy query **MUST NOT EXECUTE THE LOCAL ACTIVITY** ("Dispatch must lose to query handling without relying on a timing window") | the local activity was QUEUED (the completion carried `ScheduleLocalActivity`) but never DISPATCHED — `Workflows.la_num_outstanding() == 0` |

### Divergences

- 2027-01-01 — **the port scans for the two activations instead of assuming their indices.**
  Upstream's two cases put the query activation and the activity-resolution activation in
  OPPOSITE orders (`!task_started` → the query first; `task_started` → the resolution first),
  and upstream's assertions are index-specific. The port scans for both, in the order the
  harness produces them, and asserts each one's timestamp where it appears — the same
  observable, the repo's "WAIT FOR THE OBSERVABLE" convention.
- 2027-01-01 — **the query's timestamp is unchanged relative to the PREVIOUS activation, not
  relative to `first_task_time` in every case.** Upstream asserts the unchangedness only in the
  `!task_started` case (in the `task_started` case upstream's resolution activation runs first
  and advances the clock). The port asserts the SAME invariant in both cases — the query
  activation's timestamp equals the activation before it — and upstream's `!task_started`
  assertion is reproduced verbatim (the query activation's timestamp IS `first_task_time`).
- 2027-01-01 — **the local-activity claim is asserted WITHOUT the race.** Upstream races the
  activity poll against the query handling and panics if the activity arrives; the port asserts
  the same end state — the LA manager holds no outstanding activity — which is what the race
  establishes. The port's activity poller is `Manual` with a single `.Dead {}` step, so an
  activity task would also be observable as the step being consumed.
- 2027-01-01 — **the clock's base is the port's builder's, not upstream's.** Upstream stamps
  every event's time to `100 + event_id`; the port's builder stamps `1_700_000_000 + event_id`.
  The RELATION the leg asserts (the activation's timestamp IS the history's event time) is
  unchanged — the same adaptation the `unchunked_history_skips_jobless_tasks` leg documents.
- 2027-01-01 — **the port reads the history's last event's time off the builder's public
  `events` field** rather than adding a `last_event` helper to the production builder (the
  production `packages/core` files are another lane's).
- 2027-01-01 — **the poll-count check is off** (`cfg.enforce_correct_number_of_polls = false`,
  the setting the `gap_*_tests.blood` legs use). The leg's OWN assertions are the claims; the
  harness's "every canned response was taken" tally cannot be satisfied when the run's workflow
  task is deliberately left undelivered in the `!cached` half (upstream's leg ends on the
  eviction too). The legacy-query tally (`num_expected_legacy_query_resps = 1`) stays ON.
- 2027-01-01 — **the eviction is requested explicitly** with `Worker.request_workflow_eviction`
  (the port's seam for upstream's `core.request_workflow_eviction(&run_id)`, the same call the
  `run_cache_tests.blood` legs use) rather than arriving on its own.

## Job-name command table — the three LA marker legs (2027-01-01, branch `feat/gap-fixes-9`)

Their `respond` closure matches an activation's job names. Blood cannot store that closure,
and `RdReplayMode::Respond { on_first }` is a fixed three-variant enum for one workflow. The
seam is data, in `packages/core/test_help.blood`: `JobReply` (an exact job-name list, or an
empty list for their `_ =>` arm) and `job_reply_for`. The companion is the existing
`rp_resolve` (`replay_tests.blood`) — their `resolve(seq)`, which drains queued local
activities and completes that seq. A test builds the table, drives `ReplayManager`, and calls
`rp_resolve` between activations. Selection is by job identity, not by poll-response position.

The three L0-i legs the ledger had deferred on "the branching responder" were re-checked
against upstream before landing. Only `each_local_activity_marker_records_its_position`
matches on job names (`["init"]` schedules 1–3; `["la-2", "la-3"]` cancels 1, schedules 4
as `WaitCancellationCompleted`, cancels 4; anything else completes). The other two are
straight replays of a prebuilt history. All three pass offline, by name, in
`packages/core/gap_la_marker_tests.blood`. Positions on the first leg are
`[(1, 2, 0), (2, 1, 0), (3, 1, 1), (4, 2, 1)]`, and replay reproduces the live activations.

The ledger cells at the L0-i deferred table (`:2622-2624`) are marked LANDED. The older
duplicate rows under them (the `activation_index` note and the 2027-01-01 correction) are
historical and superseded by this section. `local_activity_marker_records_activation_index`
stays `different`: it pins the builder sink, not the machine behaviour this table ports.

### What the seam does not unlock

Checked, not landed:

| their leg | still blocked on |
|---|---|
| `core_tests/queries.rs::query_replay_with_continue_as_new_doesnt_reply_empty_command` | not a named-job script. The query history fails to apply (`No command scheduled for event`, `wf_autofail_history_apply`) and `failed_completion`'s `LegacyQuery` arm answers it. Same blocker as the gap-fixes-7 note → **BOOKED** `different` — ported BY NAME (`packages/core/queries_tests.blood::query_replay_with_continue_as_new_doesnt_reply_empty_command`); the blocker was stale (the `feat/wft-buffer` resolution landed it). See "Parity — the 21 legs the blocker tables never counted" |
| `core_tests/queries.rs::legacy_query_combined_with_timer_fire_repro` | the same history-apply failure, not the job-name table → **BOOKED** `matched` — ported BY NAME (`packages/core/queries_tests.blood::legacy_query_combined_with_timer_fire_repro`); the blocker was stale (the `feat/wft-buffer` resolution landed it). See "Parity — the 21 legs the blocker tables never counted" |
| `core_tests/queries.rs::a_cached_run_takes_the_next_task_after_a_legacy_query_fails_to_catch_up` | the same. Two of three asserts already match; the third (zero query RPCs) does not, because that arm answers the query |
| `docker_worker_heartbeat_basic` | `PluginInfo` / `StorageDriverInfo` are proto types; the heartbeat still does not collect them, and there is no docker OTEL exporter. Not a job-name script |
| `worker_heartbeat_without_exporter` | heartbeat does not collect `PluginInfo` or `StorageDriverInfo` |
| `docker_worker_heartbeat_tuner` | `TunerError.ResourceBasedNotImplemented` exists; `ResourceBasedSlotSupplier` does not (no sysinfo sampler). Docker OTEL is the other gate |
| `worker_heartbeat_reports_storage_driver_types` | `WorkerConfig.storage_drivers` is still absent (`worker.blood` deferred-config list) |

### Parity — the three landed legs

| their test | ours | status |
|---|---|---|
| `managed_run.rs::each_local_activity_marker_records_its_position` | `gap_la_marker_tests.blood` same name | matched |
| `managed_run.rs::unchunked_held_la_resolutions_preserve_separate_activations` | `gap_la_marker_tests.blood` same name | matched |
| `managed_run.rs::cancel_does_not_pull_resolution_from_later_activation` | `gap_la_marker_tests.blood` same name | matched |

### Divergences

- 2027-01-01 — **the responder is a job-name table, not a closure and not a new `RdReplayMode` variant.** `RdReplayMode` stays the fixed enum the gold/fanout legs use. These three legs do not go through it.
- 2027-01-01 — **`unchunked_held_la_resolutions_preserve_separate_activations` did not need the table.** Upstream pushes explicit commands at explicit steps. The "branching responder" correction (2027-01-01) over-applied a blocker that belongs only to `each_local_activity_marker_records_its_position`. The history builder and the held-resolution path were already sufficient. Verified by running the leg, not by re-reading the ledger.
- 2027-01-01 — **`cancel_does_not_pull_resolution_from_later_activation` uses the table for the seq branch** (`["la-1"]` cancels 3, `["la-3"]` completes). Upstream matches on `seq` inside the test loop, which is the same selection.

## History JSON codec — the variants real histories contain (2027-01-01, branch `feat/gap-fixes-9`)

PR #93 landed 5 attribute variants and named "the other ~55" as the gap, failing closed
by name. Measured before extending, rather than grinding the enum.

**Method.** `rg` of `sdk-rust/crates/sdk-core/tests/histories/*.json`, a protobuf wire
walk of `la_replay_without_activation_index.bin` (69 length-delimited `History`s), and
the `add_*` calls inside our 42 `canned_*` builders (`history_builder.blood`).

| source | attribute variants |
|---|---|
| `opentelemetry_replay_history.json` (the only history JSON) | the 5 already supported. Timestamps are all `Z`. `links` / `user_metadata` / `principal` / `event_group_markers` are null or empty. `external_payloads` does not appear |
| gold `.bin` (69 histories, the replay fixtures) | those 5, plus `ActivityTaskScheduled` (3; fields 1–2 only), `MarkerRecorded` (354; name, details, wft-completed id), `WorkflowExecutionSignaled` (2; name + input). No event carries links, user_metadata, principal, or event_group_markers |
| `canned_*` builders | additional proto variants (timers, the rest of the activity lifecycle, child workflows, cancels, continue-as-new). None of those are in a history file. They are not JSON |

The codec now covers the fixture set: 5 → **8**. `gold_bin_histories_roundtrip_the_variants_they_contain`
round-trips all 69 histories (encoded event bytes). `fixture_history_variants_roundtrip`
round-trips a builder history of the three added variants. Fail-closed arms in
`attrs_to_raw`: **56 → 53**. The 53 do not appear in any history file. No fixture needs
a non-`Z` timestamp, a populated `links` / `user_metadata`, or `Payload.external_payloads`.

Not this slice: the canned-builder variants. They are synthetic proto, not a history a
JSON leg decodes. Covering them would be the next codec pass, not a fixture gap.

## Skip-reason sweep (2027-01-01, branch `feat/gap-fixes-9`)

Every `std.test.skip(` in `packages/` was re-checked against the tree. No named blocker
had disappeared, so no leg was un-skipped.

- Envelope (`client/envelope_tests.blood`): still true. `http.H2Config.streaming()` in
  toolchain 0.0.28 sets `max_send_body` to `H2_STREAM_WINDOW` (`4_259_840`). Wording left.
- The four heartbeat skips named proto types that exist (`PluginInfo`, `StorageDriverInfo`,
  `TunerError.ResourceBasedNotImplemented`) as if the types were missing. The types are
  generated. What is missing is collection onto the heartbeat, `WorkerConfig.storage_drivers`,
  `ResourceBasedSlotSupplier`, and the docker OTEL exporter. The two skips that said
  `blocked on` without `deferred —` now use that prefix. The parity cells in the
  worker-descriptor table match.
- `TEMPORAL_LIVE` / `TEMPORAL_RUST_WORKER` skips are env gates, not stale symbols.

## INTEG-TAIL — the live-integration sweep's leftovers, re-verified (2027-01-02, branch `feat/integ-tail-2`)

The LIVE-INTEGRATION SWEEP (PR #91) inventoried
`crates/sdk-core/tests/integ_tests/` — **50 files, 494 legs** — and ported **22**,
classifying the rest as blocked on surfaces. A dozen landings have happened since
(#62 the 80 % WFT deadline heartbeat, #73 the ContinueAsNew machine, #76 the
query-alongside pump, #85 `continue_as_new_preserves_some_values`, #88 the
permit-at-enqueue eviction, #91 the sweep, #95 ListWorkers/DescribeWorker, #97 the
absence-claim sweep, #100 the job-name command table).

**The standing rule applies in BOTH directions.** A blocker can be stale (the surface
landed and the leg became expressible) and an absence claim can rot (the surface was
never missing and the leg was wrongly deferred). **SEVEN stale blockers have dissolved
this way**, and PR #97 proved the absence claims rot too. So this lane re-checked
**every leftover in the tree** — with `rg`, before believing either the deferral or
the brief — and ported what the tree can now express.

`packages/core/live_integ_tail_tests.blood` (NEW, 8 legs) ports them by name. **No
production edit** — the file is new, and every leg plays lang through the established
mini-runner (the sweep's own shape): a real worker polls the dev server's task queue,
and every claim is asserted through the recorded HISTORY, an activation's JOB SET, or
a describe/result answer. Unique task-queue and workflow ids per leg, NO sleeps:
every wait is a job-scanning loop bounded by a poll budget
(`live_job_helpers.blood`'s convention).

`blood check` clean; `TEMPORAL_LIVE=1 blood test -k "live integ:"` — **40/40 green**
on this lane's own base (`2536161`: the 8 new legs + the 32 the sweep landed), and
**38/38 green** at the merged state (`0037750` — the Qwen lane re-homed two cancel
legs out of `live_workflow_integ_tests.blood` into `packages/sdk/cancel_wf_live_tests.blood`,
whose names are the `live:` family, not `live integ:`). Offline the 8 legs skip.

### Parity — the 8 ported legs (their name → ours)

| their leg | ours | status |
|---|---|---|
| `workflow_tests/continue_as_new.rs::continue_as_new_multiple_concurrent` | `live integ: continue_as_new_multiple_concurrent — 20 continued runs share one queue and all reach their final run` | matched |
| `workflow_tests/continue_as_new.rs::continue_as_new_reseeds_named_random_streams` | `live integ: continue_as_new_reseeds_named_random_streams — the continued run is independently seeded` | different |
| `queries_tests.rs::query_should_not_be_sent_if_wft_about_to_fail` | `live integ: query_should_not_be_sent_if_wft_about_to_fail — the query waits for the run to be re-initialized` | matched |
| `workflow_tests.rs::fail_wf_task` (the incremental case) | `live integ: fail_wf_task — the failed task is retried by the server and the run still completes` | matched |
| `workflow_tests.rs::signal_workflow_signal_not_handled_on_workflow_completion` | `live integ: signal_workflow_signal_not_handled_on_workflow_completion — the unhandled signal arrives after the eviction` | matched |
| `queries_tests.rs::fail_legacy_query` (the `with_nde: false` case) | `live integ: fail_legacy_query — a legacy query on a closed run is answered with the failure` | matched |
| `queries_tests.rs::query_after_execution_complete` (the `do_evict: false` case) | `live integ: query_after_execution_complete — a query on the closed run is answered` | matched |
| `queries_tests.rs::query_after_execution_complete` (the `do_evict: true` case) | `live integ: query_after_execution_complete (evict) — the evicted run still answers three queries` | matched |

### Parity — the leftovers that stay blocked (re-verified, with the CURRENT symbol)

| their leg | blocked on | status |
|---|---|---|
| `workflow_tests/continue_as_new.rs::clear_search_attributes_on_continue_as_new` | `WorkflowStartOptions.search_attributes` — **LANDED** by the tail lane (branch `feat/start-options`, 2027-01-02): `packages/client`'s `SearchAttributeField` + `WorkflowStartOptions.search_attributes` + `encode_search_attributes` (the `MemoField` split) ride `build_start_workflow_request`'s field 15; the lang half (`WorkflowContext.search_attributes`, seeded from `InitializeWorkflow.search_attributes` by `apply_jobs`) + the SDK live leg `packages/sdk/clear_search_attrs_live_tests.blood` carry the leg. The dev-server key divergence (their `CustomTextField` needs the unported operator service; the port uses `TemporalChangeVersion`) is dated in the leg's doc | different — LANDED (branch `feat/start-options`): the SDK live leg; the dev-server key divergence dated |
| `workflow_tests/continue_as_new.rs::continue_as_new_suggested_flag_exposed` | `WorkflowContext.continue_as_new_suggested()` — **LANDED** by the tail lane (branch `feat/start-options`, 2027-01-02): the CORE half was already there (the activation carries `continue_as_new_suggested` + `target_worker_deployment_version_changed`; `wev_history_byte_size_and_can_suggestion_in_activation` reads them); the lang half landed (`WorkflowContext`'s two fields + the accessors, threaded through `drive_activation_for` → `workflow_context_from` on the `timestamp` pattern) + the offline leg `packages/sdk/command_surface_tests.blood::continue_as_new_suggested_flag_exposed`. Their persistent-future vs the port's replay-from-the-top encoding divergence is dated in the leg's doc | different — LANDED (branch `feat/start-options`): the offline leg; the replay-gated encoding dated |
| `workflow_tests/continue_as_new.rs::wf_completing_with_continue_as_new` | **LANDED** (`packages/sdk/command_surface_tests.blood::wf_completing_with_continue_as_new`): canned `canned_timer_then_continue_as_new("1")` through `fake_sdk_run`; the mock's completion assert checks `StartTimer` then `ContinueAsNewWorkflowExecution` with `initial_versioning_behavior == AutoUpgrade` on the `RespondWorkflowTaskCompleted` wire (`CompletionExpect.check_initial_versioning`). Replay-from-the-top, not a persisted future | different — LANDED (branch `feat/deferred-triage`): history-apply via fake-sdk; AutoUpgrade on the wire; replay-from-the-top dated |
| `workflow_tests.rs::nondeterminism_errors_fail_workflow_when_configured_to` | the SET is ported. The live leg restarts the worker with a different workflow implementation (timer, then activity). **LANDED** (`packages/sdk/worker_restart_live_tests.blood`): `Worker.run` + stop sink, then a second `Worker.new` on the same queue with a different `RegisteredWorkflow` of the same type. The machine-error arm of `failed_completion` now converts (their `managed_run.rs:1193` → `:709`). Both rstest shapes (worker-wide set, per-type set) | different — LANDED (branch `feat/worker-restart`): SDK live leg; no prometheus scrape; cache 0 so no `ResetStickyTaskQueue` |
| `workflow_tests.rs::wft_timeout_doesnt_create_unsolvable_autocomplete` | a REMOTE ACTIVITY (not a local one), `max_cached_workflows = 0` + `PollerBehavior::SimpleMaximum(1)`, and the WFT-timeout heartbeat on a held ACTIVITY — the 80 % deadline heartbeat (#62) is the LOCAL-ACTIVITY hold (`la_heartbeat_deadline_ns` in `packages/core/activities.blood`), not the remote-activity path | deferred — blocked on the remote-activity WFT-timeout heartbeat |
| `workflow_tests.rs::slow_completes_with_small_cache` | a WORKER INTERCEPTOR (`on_workflow_activation_completion` sleeps 100 ms) — Blood has no trait objects, and the leg's observable IS the interceptor's slowness | deferred — blocked on the worker-interceptor seam |
| `workflow_tests.rs::deployment_version_correct_in_wf_info` | **reclassification, not a landing.** The strategy, poll/complete `deployment_options`, and the activation mapping are ported (`feat/deployment-based`). The live 1.0-then-2.0 query assert is not: dev server 1.33 writes `worker_deployment_name` on `WorkflowTaskCompleted` and does not write `deployment_version`, `worker_version.build_id`, or `binary_checksum`, which is what their `apply_wft_complete_data` reads. A completion that sent `deployment-1/1.0` came back as name-only, so the replaying query activation's build id is empty. Not a missing port symbol | deferred — blocked on the server recording the build id their apply reads |
| `workflow_tests.rs::history_out_of_order_on_restart` | the SET is ported. **LANDED** (`packages/sdk/worker_restart_live_tests.blood`): LA+activity+timer, then LA+timer+activity, same type name, `get_result` is `Failed`. The SDK worker leaves `enable_local_activities` false; the test sets the package-visible flag (the core poller already serves LAs). Stop waits for `TimerStarted`, not the activity — stopping earlier left the WFT at attempt > 1 and the convert did not fire | different — LANDED (branch `feat/worker-restart`): SDK live leg; stop on `TimerStarted` rather than their notify; LA flag set in the test |
| `workflow_tests.rs::pass_timer_summary_to_metadata` | `TimerOptions.summary` — **LANDED** by the tail lane (branch `feat/start-options`, 2027-01-02): the field + the `StartTimer` command's `user_metadata` (their `command_with_metadata`'s summary leg; their `CancelTimer` is `push_command_no_metadata`, so START only) + the offline leg `packages/sdk/timer_tests.blood::pass_timer_summary_to_metadata` asserting the recorded command's `user_metadata`. The `CompletionExpect` rows check command types only, so the port's leg is the direct-drive shape — dated in the leg's doc | different — LANDED (branch `feat/start-options`): the offline leg; the direct-drive harness dated |
| `queries_tests.rs::queries_handled_before_next_wft` | `buffer_wft_if_outstanding_work` — **LANDED** (`packages/core/live_integ_tail_tests.blood`, branch `feat/wft-buffer`): the poll loop now buffers a NEW task when the run holds an ACTIVATION (`tb_buffer`/`tb_take_next` mirror `BufferedTasks`, workflows.blood:3198-3292; the busy predicate is `outstanding` + `activation_outstanding`, :952-958). The leg's choreography diverges from theirs — init completes BEFORE the query RPCs (their continuously-extracting stream lets the first query race the init attach), the signal rides the SECOND query (the port extracts LAZILY, so a late first-query WFT can land behind the signal's), and NO sleep (the scan loop's next poll waits for the observable). Kinds assert `[query, query, signal, eviction]` | different — LANDED (branch `feat/wft-buffer`): the live leg; the lazy-extraction topology + second-query signal dated |
| `workflow_tests.rs::shutdown_aborts_actively_blocked_poll` | covered AT A DIFFERENT LAYER, verified 2027-01-02: `packages/sdk/poll_shutdown_live_tests.blood::live: stop during a parked poll exits promptly and the queue still completes` proves a parked long poll unblocks on the stop request (`elapsed_ms < 8000`, then a new run on the same queue completes). The core's `fail .ShutDown` is `packages/core/worker.blood` (a disabled poller). Their `PollError::ShutDown` on an in-flight poll is that SDK observable, not a missing core leg | different — covered at the SDK layer (`poll_shutdown_live_tests.blood`); core `fail .ShutDown` is the disabled-poller arm |
| `queries_tests.rs::fail_legacy_query` (the `with_nde: true` case) | `live integ: fail_legacy_query (with_nde) — an unmatched timer fails the legacy query with TMPRL1100` | matched |
| `workflow_tests/cancel_wf.rs::workflow_cancellation_propagates_to_operations` | `join!` + `wait_condition` + a child workflow + a local activity, all cancelled together — **LANDED** (branch `feat/wait-condition`, 2027-01-02): `WorkflowContext.wait_condition`/`wait_condition_with_options` (`packages/workflow`) + the SDK live leg `packages/sdk/cancel_wf_live_tests.blood::live: workflow_cancellation_propagates_to_operations`. Their `tokio::join!` over five futures is the port's SEQUENTIAL body (replay-from-the-top re-executes every call site; the first unresolved `.Err(.Pending)` propagates — the sequential IS the join; `std.tasks`' `Task.join`/`all`/`race` serve the FORK side). The timer COLLAPSES (cancel-before-send — its cancellation is asserted through the parent's `TimerResult::Cancelled`); the child + activity + LA cancel through the server events; the run ends CANCELLED carrying the activity's `ACTIVITY_ID_NOT_STARTED` details | different — LANDED (branch `feat/wait-condition`): the SDK live leg; `join!` = sequential re-execution + the timer collapse + the child's `.Ok`-path cancel dated |
| `workflow_tests/cancel_wf.rs::wf_completing_with_cancelled` | the named leg exists: `packages/sdk/update_cancel_patch_tests.blood::wf_completing_with_cancelled — the fired timer then the cancel request end the run with CancelWorkflowExecution`. It drives `[InitializeWorkflow]` → `[StartTimer]`, then `[FireTimer, CancelWorkflow]` → `[CancelWorkflowExecution]` with empty details. Their canned-history interceptor is the direct-drive shape (the core twin remains `wt_timer_then_cancel_req`) | different — LANDED by name (`update_cancel_patch_tests.blood`); direct-drive, not the canned-history interceptor |
| `workflow_tests/cancel_wf.rs::workflow_cancellation_records_details`, `cancel_during_timer`, `detached_token_shields_work_after_workflow_cancellation`, `workflow_failed_cancellation_propagates_details` | the SDK-level lang runner — **LANDED** (PR #102): `packages/sdk/cancel_wf_live_tests.blood` still carries all four by name (`live: workflow_cancellation_records_details`, `live: cancel_during_timer`, `live: detached_token_shields_work_after_workflow_cancellation`, `live: workflow_failed_cancellation_propagates_details`). The family's own table marks the first three matched and the details-propagation leg different | different — covered by `cancel_wf_live_tests.blood` (PR #102); not a missing surface |

### Divergences

- 2027-01-02 — **the CAN-concurrent leg asserts each chain's TERMINAL EVENT and RESULT; their
  leg asserts only "the worker ran to done".** Their `max_cached_workflows = 5` +
  `TunerHolder::fixed_size(5, 1, 1, 1)` tune the worker's cache and slots; the port's
  mini-runner has one cache slot per run and no server-side tuner, so the concurrency is
  bounded by the poll budget instead. The observable under test — twenty continued runs on
  one queue — is the same.
- 2027-01-02 — **the reseeding leg asserts the RUN's reseeded seed, not a DRAW from a named
  stream.** The named-random-stream surface (`ctx.random_stream(name)`) is NOT in the tree —
  `WorkflowContext.random` is the single unnamed stream — and it belongs to `packages/workflow`,
  which another lane owns. The port's assertion is the upstream assertion's CAUSE: the core
  derives each run's seed from that run's OWN id (`str_to_randomness_seed(
  attrs.original_execution_run_id)` — their call, byte for byte) and upstream's named stream
  is seeded FROM that seed (`named_random_seed(randomness_seed, name)`), so distinct seeds
  are exactly what make the named streams independent.
- 2027-01-02 — **MEASURED: the dev server sets a continued run's `original_execution_run_id`
  to that run's OWN id** (not the chain's first run's), so the per-run seed genuinely differs
  across a continue-as-new chain. That is what makes the reseeding leg's assertion true, and
  it is upstream's behaviour too (upstream's core makes the same call).
- 2027-01-02 — **the query-not-on-fail leg drives the core's OWN `RemoveFromCache` eviction
  activation** (the failed completion requests it, through `complete_failed_activation` →
  `wf_request_eviction`); their leg requests the eviction by hand (`core.handle_eviction()`).
  The leg asserts the eviction happened BEFORE the query's activation — their claim, read off
  the activation order rather than off a clock.
- 2027-01-02 — **`fail_wf_task`'s REPLAY case (`#[values(true, false)]`) is the `packages/sdk`
  replayer path** (`init_core_replay_preloaded` with a canned history), not the live worker's.
  The port covers the INCREMENTAL case only; the replay case is deferred with the replayer.
- 2027-01-02 — **the unhandled-signal leg's core runs with a run cache of ONE, not the
  harness's cache of ZERO.** The `UnhandledCommand` eviction has to FIND the run: the core's
  `wf_request_eviction` drops a request for a run that is in neither `outstanding` nor
  `retained` ("eviction requested for unknown run"), and a FINISHED run at cache 0 leaves the
  cache the moment its completion returns — before the server's rejection is mapped. With a
  cache of one the finished run is retained, the eviction is found, and the reason is the
  `UnhandledCommand` the server sent. This is the SAME observable their leg reads; only the
  cache size differs. (Upstream's default `max_cached_workflows` is 0 too, but upstream's
  core keeps the run in the cache until the eviction's activation completes — the port's
  cache-0 stand-in does not. That is a `packages/core` divergence, not a leg divergence.)
- 2027-01-02 — **the unhandled-signal leg's restarted run RE-ISSUES its timer.** The replayed
  `TimerStarted` needs its command, or the completion fails with "No command scheduled for
  event". Upstream's second attempt shows `[SignalWorkflow, FireTimer]` — the signal AND the
  timer fire together — and so does the port's.
- 2027-01-02 — **the query-not-on-fail leg's re-initialized run COMPLETES** (the
  `CompleteWorkflowExecution` command) rather than waiting, so the server releases the
  pending query's task. Their leg's `complete_execution` does the same thing.
- 2027-01-02 — **`fail_legacy_query`'s `with_nde: true` case is the NONDETERMINISM path**
  (`TMPRL1100`). The note that it needed `workflow_types_to_failure_errors` was wrong (a
  legacy query's kind is `LegacyQuery`); the real gap was `wm_error_message` omitting their
  Display prefix. **LANDED 2027-01-02** (`feat/core-seams`): the sibling live leg.
- 2027-01-02 — **the legacy-query legs assert the QUERY CALLER's error, not a status code.**
  Their `err_msg.contains(query_err)` becomes the port's `WorkflowQueryError`'s message
  (`Rpc { status }` / `NotFound { status }` / `Other { message }`) containing `"oh no broken"` —
  the same claim, read off the error the caller receives.
- 2027-01-02 — **`query_after_execution_complete` (the `do_evict: true` case) runs the core
  with a run cache of ONE**, for the same reason as the unhandled-signal leg: a FINISHED run
  at cache 0 leaves the cache before `Worker.request_workflow_eviction` finds it. The leg
  ALSO pins the eviction's reason to the core's `LangRequested` — an extra pin, not a
  replacement; the three queries' answers are still asserted.
- 2027-01-02 — **the closed-run query legs re-complete the replayed run.** The closed run is
  re-created for the query, and the port completes it again (as upstream's leg does), so the
  server releases the query's task. The query's answer — not the run's completion — is the
  observable.

### The blockers that DID dissolve (the TEN this lane found)

Ten of the sweep's deferrals named surfaces that have since landed; the standing rule
says check BEFORE porting AND before deferring, and these were the ones that had
dissolved:

1. **`continue_as_new_multiple_concurrent`** — the ContinueAsNew machine (#73) plus the
   `ContinueAsNewWorkflowExecution` command make the chain expressible in the mini-runner.
2. **`continue_as_new_reseeds_named_random_streams`** — the per-run seed divergence is
   observable on the `InitializeWorkflow` job (the core's `start_workflow_from_attribs`).
3. **`query_should_not_be_sent_if_wft_about_to_fail`** — the failing-completion path
   (`complete_failed_activation` → `wf_request_eviction` → the `RemoveFromCache` job) is in
   the tree, and the query's task is released after the run is re-initialized.
4. **`fail_wf_task`** — the failing completion plus the server's retry is expressible.
5. **`signal_workflow_signal_not_handled_on_workflow_completion`** — the `UnhandledCommand`
   mapping (`wf_handle_wft_reporting_errs`) and the `RemoveFromCache` job's reason field are
   both in the tree.
6. **`wf_completing_with_cancelled`** — the canned history
   (`canned_timer_wf_cancel_req_cancelled`) and the cancel-workflow machine were already in
   the tree; the leg's observable was covered by `wt_timer_then_cancel_req` under a
   different name.
7. **`shutdown_aborts_actively_blocked_poll`** — the core's `fail .ShutDown` and the SDK's
   parked-poll leg cover the observable at their respective layers.
8. **`fail_legacy_query`** (the `with_nde: false` case) — the LEGACY-QUERY FAILURE path is
   IN the tree: the core's `report_wft_failure` has a `.LegacyQuery` arm that answers the
   blocked query caller with the failure (`respond_legacy_query_wrapped` +
   `LegacyQueryResult::Failed`), and the server DOES deliver a query task for a CLOSED
   workflow (a query-only task — `wft_started = 0`). The sweep's deferral said the surface
   was absent; it was not.
9. **`query_after_execution_complete`** (both cases) — the same legacy-query path answers
   the query SUCCESSFULLY, and `Worker.request_workflow_eviction` (the core's PUBLIC
   eviction seam — upstream's `core.request_workflow_eviction(&run_id)`) covers the
   `do_evict: true` case.
10. **the closed-run query path itself** — MEASURED live: the dev server releases a query's
    task once the previous one is answered, and the run's own completion is what lets the
    closed run be re-created for the query. The port's `do_evict: false` and `do_evict:
    true` legs both ride it.

### What the re-verification found on the ABSENCE side

Two claims in the sweep's deferral list were about surfaces that DO exist, but the leg
still does not follow:

- **`clear_search_attributes_on_continue_as_new`** — the CORE half of the search-attribute
  carry-over IS landed (`wm_augment_continue_as_new` + `wm_current_search_attributes`, #73 /
  M5b), and the `ContinueAsNewWorkflowExecution` command HAS a `search_attributes` field. The
  gap is on the CLIENT side: `WorkflowStartOptions` has no `search_attributes` field and
  `build_start_workflow_request` never sets the proto's field 15. The leg STARTS a run with
  search attributes, so it needs the start path, not the CAN path.
- **`continue_as_new_suggested_flag_exposed`** — the CORE half is landed (the activation
  carries `continue_as_new_suggested`; `wev_history_byte_size_and_can_suggestion_in_activation`
  reads it), but there is no `WorkflowContext.continue_as_new_suggested()` for the lang to
  call. The leg's assertions are in the workflow function.

## The cancel lang surface — integ-sweep finding (4) closed (2027-01-02, branch `feat/cancel-lang-surface`)

The sweep's finding (4): the port carried `CancelWorkflowExecution` on the command surface (the
machine + the command builder) but **no lang surface** — no `WorkflowYield.Cancelled`, no
`ctx.cancelled()`, and no runner-side fold turning an operation's cancellation into the run's
terminal `Cancelled { details }`. The consequences were visible in the tree: the two cancel legs
in `live_workflow_integ_tests.blood` played lang by hand (the mini-runner built the
`CancelWorkflowExecution` command itself), and `cancel_wf.rs::workflow_failed_cancellation_propagates_details`
sat deferred because the fold did not exist. This lane lands the surface, re-homes the legs to the
SDK-level runner, and cashes the deferred leg.

### Verify-finding (4) — TRUE

`packages/workflow` had no `Cancelled` yield, no `cancelled()` context read, and no fold that
maps an activity's cancellation to the run's terminal result; the drive's resolution fold had no
`.Cancelled` arm. The re-home below is the proof: the same two legs now drive the real lang API.

### Mapping — their cancel API → ours (citations: `~/Projects/sdk-rust` @ 5aee6c9)

| their surface | ours |
|---|---|
| `WorkflowTermination::Cancelled { details }` + `cancelled()` / `cancelled_with_details(T)` (`crates/workflow/src/runtime/model.rs:197-231`) | `WorkflowYield.Cancelled { details }` + `WorkflowYield.cancelled()` / `.cancelled_with_details(T)` (`packages/workflow/runtime_model.blood`) |
| `TerminalOutcome::Cancelled` → `CancelWorkflowExecution { details }` (`workflow_future.rs:575-580`) | `cancel_workflow_execution_command` (`packages/workflow/workflow_context.blood`) |
| the runner fold — `Failed(err)` + the run's token cancelled + `err.as_cancelled()` → `Cancelled(cancelled.raw_details())` (`crates/workflow/src/runtime/instance.rs:868-876`) | `resolved_to_value`'s Cancelled arm, guarded by the run's `run_cancelled` token (`packages/workflow/workflow_context.blood`) |
| `ctx.cancelled()` (`workflow_context.rs:1996-2003`) | `WorkflowContext.cancelled(mut ctx)` (same file) |
| `ActivityError::cancelled_with_details` | `ActivityError.cancelled_with_details` (`packages/sdk/error.blood`) |
| `cancelled.raw_details()` — the CAUSE's `CanceledFailureInfo.details`, NOT the top-level house message (`crates/workflow/src/runtime/instance.rs:872`) | `cancel_resolution_message` (`packages/sdk/workflows.blood`) — `to_incoming_error` → `ActivityFailureError.cause` → `IncomingError.as_cancelled` → details → `from_json_payload<str>` |

### Legs — re-homed, cashed, deferred (`cancel_wf.rs` family)

| their leg (`integ_tests/workflow_tests/cancel_wf.rs`) | ours | status |
|---|---|---|
| `workflow_cancellation_records_details` (:64) | RE-HOMED from `packages/core/live_workflow_integ_tests.blood` to `packages/sdk/cancel_wf_live_tests.blood`: the workflow yields `WorkflowYield.cancelled_with_details("contract expired")` and the DRIVE emits the terminal command — the mini-runner used to play lang and build the command itself | matched |
| `cancel_during_timer` (:103) | RE-HOMED (same file); RE-DONE (2027-01-02, branch `feat/cancel-during-timer`): the run parks on `WorkflowContext.wait_condition` — their `CancelledWf`'s actual condition wait; the 60s-timer stand-in (an operation their workflow never had) is retired. The external cancel resolves the wait with the reason; the reason assert rides INSIDE the run; the run ends CANCELLED with NO details (their `Err(err.into())`); the server-side `Canceled` status rides describe + the history events. 20/20 consecutive targeted live runs green | matched |
| `detached_token_shields_work_after_workflow_cancellation` (:172) | CASHED — their worker-level shape (the offline drive twin lived in `update_cancel_patch_tests.blood` since stage 2d); asserts their result `"shielded after shield me"` | matched |
| `workflow_failed_cancellation_propagates_details` (:254) | CASHED — the deferred leg: the activity's cancellation details reach the run's `Cancelled { details }` through the runner-side fold | different |
| `workflow_cancellation_propagates_to_operations` (:399) | LANDED (`packages/sdk/cancel_wf_live_tests.blood`, branch `feat/wait-condition`): the family's fifth leg — the parent's 30s timer + activity + local activity + child + `wait_condition` all cancel together; the port's SEQUENTIAL body IS their `join!` (replay-from-the-top re-executes every call site); the timer collapses (cancel-before-send — asserted via the parent's `TimerResult::Cancelled`); the child cancels through the `.Ok`-path re-execution; the run ends CANCELLED carrying the activity's `ACTIVITY_ID_NOT_STARTED` details | different |
| — (offline twin, added) | `wf_completing_with_cancelled` (`update_cancel_patch_tests.blood`): the fired timer then the cancel request end the run with `CancelWorkflowExecution` at the drive level | added |

### Divergences (dated 2027-01-02)

- **The cancellation details are a bare JSON string, not a typed struct** (the standing
  one-JSON convention): their `cancelled_with_details(CancellationDetails { reason })` serializes
  a struct; the port's lang command carries the bare string. The machinery under test —
  `CancelWorkflowExecution.details` → the `WorkflowExecutionCanceled` event → `get_result`'s
  `Cancelled { details }` → `WorkflowResultDetails.deserialize` — is fully exercised either way.
- **The activity self-cancels** (the seam of leg 4): their `wait_for_cancellation` blocks on the
  activity's cancellation token with a 100ms heartbeat loop (`cancel_wf.rs:210-227`); the port's
  `ActivityContext` (`packages/sdk/activities.blood`) carries only `info` + `task_token` — no
  `cancelled()` observation, no `record_heartbeat` — so the port's activity cancels ITSELF with
  the details. The `WaitCancellationCompleted` resolution and the details propagation are the
  same observable. Deferred with the ActivityContext cancellation surface.
- **The port cancels BEFORE the worker starts**: their canceller acquires the activity's `started`
  permit BEFORE `wf_handle.cancel()` (`cancel_wf.rs:278-284`), so the cancel lands post-dispatch;
  the port's handle-cancel is recorded before the first task the worker polls. The ordering their
  handshake achieves is the same observable: every activation that resolves an operation sees the
  run's cancellation. (This is the divergence that creates the circle below.)
- **The immediate `RequestCancelActivityTask` + predicted `ScheduledEventId` + two port-only
  arms**: their `(ScheduleCommandCreated, .Cancel)` COLLAPSES (`on_canceled` sets
  `cancelled_before_sent`, the schedule command is dropped, lang resolves `Cancelled(None)`). The
  port's immediate-cancel divergence (an already-cancelled token cancels the child at schedule
  time) needs the activity to RUN and be cancelled with its own details — so v3 EMITS the
  `RequestCancelActivityTask` at `(SCC, .Cancel)` with a PREDICTED event id
  (`wm_cancel_activity` sets `last_processed_event + 2` — the server rejects an unset id) and
  moves to `ScheduledActivityCancelCommandCreated`; two port-only arms absorb the same
  completion's `CommandScheduleActivityTask` and the `ActivityTaskScheduled` confirmation (which
  corrects the prediction). Deferring the emit to the `ActivityTaskScheduled` event circles
  because this port's dev server creates no WFT on a lone `ScheduleActivityTask` and rejects
  `RespondActivityTaskCanceled` until cancel-requested. Their SDK never needs the prediction: its
  canceller waits on the activity's `started` permit, so `scheduled_event_id` is real.
- **Server-side cancel-without-dispatch — the `ACTIVITY_ID_NOT_STARTED` carrier**: the dev server
  cancels a SCHEDULED (never-dispatched) activity atomically with the server's own details
  (`ACTIVITY_ID_NOT_STARTED` — the completion is rejected until cancel-requested). Leg 4 asserts
  that carrier: the activity's own details never reach the run because the activity never runs.
  Accepted as the faithful carrier for the port's topology.
- **The details carrier is the CAUSE's `CanceledFailureInfo.details`** — their `raw_details()`
  (`crates/workflow/src/runtime/instance.rs:872`), NOT the top-level `"Activity cancelled"` house message. The port's
  `cancel_resolution_message` mirrors the walk: `to_incoming_error` → `ActivityFailureError.cause`
  → `IncomingError.as_cancelled` → details[0] → `from_json_payload<str>` `?? message`.
- **The WFT-buffer starvation fix**: when the WFT lands while the activity arm already blocks, the
  worker could starve. Two layers: a one-shot WFT-buffer peek (`wft_buffer_pending`) before the
  activity poll, and the `race_poll_arms` helper — the race must live in a helper whose params are
  the only captures, because `std.tasks.race`'s forked branches capture BY MOVE (a local any
  branch reads is consumed — measured).
- **The replay recorder records the cancel command's consequence**: their
  `record_wft_completion` PANICS on an unexpected command — in THEIR flow a
  `RequestCancelActivityTask` never outlives the WFT (SCC cancels collapse). The port's v3
  machine emits the cancel command in the schedule completion, so `rd_record_wft_completion`
  records its consequence (`ActivityTaskCancelRequested`) — without the branch the command dangles
  and the command-pop loop mis-routes the next event to the activity machine.
- **The ledger leg's failure completion carries the SACC machine's commands**: their completion is
  `[StartTimer, FailWorkflowExecution]`; the port's immediate-cancel machine keeps the activity
  machine NON-FINAL (waiting for cancel events the scripted server never sends), so the completion
  is `[StartTimer, ScheduleActivityTask, RequestCancelActivityTask, FailWorkflowExecution]`. The
  live task's `StartTimer` is still KEPT — the test's point.

### Seam — deferred, dated

- **`workflow_cancellation_propagates_to_operations` (`cancel_wf.rs:399`)** — the family's fifth
  leg: a parent + child + activity topology whose canceller joins `tokio::join!` with
  `worker.run_until_done()` and cancels via the external handle after all THREE operations start
  (`started.acquire_many(3)`). The port has the handle surface (`WorkflowHandle.cancel` /
  `get_result` — `packages/client/workflow_handle.blood`), but `Worker.run_until_completions` is a
  blocking loop with no concurrent canceller to join — so the ported legs cancel before the worker
  starts (divergence above). **LANDED** (branch `feat/wait-condition`, 2027-01-02) ON that
  divergence: the leg cancels the handle before the worker starts, and the port's SEQUENTIAL
  body (replay-from-the-top re-executes every call site — the first unresolved `.Err(.Pending)`
  propagates) stands in for their `join!`. See the `feat/wait-condition` section below.
- **The ActivityContext cancellation surface** (`cancelled()` + `record_heartbeat`) — divergence
  2's seam; leg 4's self-cancelling activity is the stand-in until it lands.

### Proof

- Offline: **1076 declared / 1004 passed / 72 skipped / 0 failed** — the baseline restored; the
  three v3-induced failures (the machine coverage walk, the replay history recording, the ledger
  completion) fixed in-lane and documented above.
- Live (`TEMPORAL_LIVE=1`): **1071 passed / 0 failed / 5 skipped** — the four legs green BY NAME
  (`live: workflow_cancellation_records_details…`, `live: cancel_during_timer…`,
  `live: detached_token_shields_work_after_workflow_cancellation…`,
  `live: workflow_failed_cancellation_propagates_details…`). No sleeps: every wait is the
  observable (the run's completion / the recorded history); unique task-queue + workflow ids per
  leg.
## Dev-server namespace rate limit (2027-01-01, branch `feat/live-ratelimit`)

Banked next to the other dev-server behaviors (eventually-consistent list, no self-signal,
reserved `grpc-timeout`, long polls parking ~1s).

### Item 1 — why shutdown surfaced it: (c), not a retry bug

`RESOURCE_EXHAUSTED` is one of the seven retryable codes on both sides
(`crates/client/src/retry.rs` `RETRYABLE_ERROR_CODES`; `packages/client/retry.blood`
`RETRYABLE_ERROR_CODES`). The matched leg is `retry_resource_exhausted`.

Their defaults (`RetryOptions::default`, `crates/client/src/retry.rs`): initial interval
100ms, randomization 0.2, multiplier 1.7, max interval 5s, max elapsed 10s, max retries 10.
`ResourceExhausted` also takes the throttle schedule (initial 1s, multiplier 2, max 10s,
unlimited elapsed, `max_retries = 0`). Task polls use `task_poll_retry_policy` (initial
200ms, multiplier 2, max 10s, no elapsed cap, unlimited retries) and still add that throttle
backoff. `RespondWorkflowTaskCompleted` is not excluded — it uses the caller's retry config,
with a short-circuit only for the completion-buffer-lost predicate
(`wft_completion_page_request` / our `wft_completion_page_controls`).

`ShutdownWorker` is excluded. Their `WorkerClient::shutdown_worker`
(`crates/sdk-core/src/worker/client.rs`) inserts
`RetryConfigForCall(RetryOptions::no_retries())` — one attempt, no backoff. The integ leg
`shutdown_worker_not_retried` asserts the RPC is sent once. Our
`WorkerClient.shutdown_worker` does the same (`RetryOptions.no_retries()`). Their
`initiate_shutdown` warns on anything other than `Unimplemented` / `Unavailable`
(`crates/sdk-core/src/worker/mod.rs`). So (a) is false — the policy covers the code, the
RPC opts out — and (b) is false — there is no budget to exhaust, because there is no retry.
(c) is the faithful answer: the shutdown path deliberately does not retry, and the test
must tolerate the throttle.

### Item 4 — the leg, not the retry

Production retry is unchanged. `Worker.initiate_shutdown` no longer `dbg`s
`ResourceExhausted`. Upstream would `warn!`; `dbg` is this port's test transcript, and a
throttled-but-local shutdown was being read as a broken worker (`worker.blood` the old
line 581). `Unimplemented` and `Unavailable` were already swallowed, matching their
`matches!`. Local shutdown still proceeds. Divergence dated here: we do not warn on a
namespace throttle during shutdown.

### Item 2 — measured ceiling

Method: drained token-bucket probe against the running `temporal server start-dev`
(CLI 1.11.0, server 1.33.0, `127.0.0.1:7233`, namespace `default`). Eight or four
in-process gRPC workers hammer one RPC for 1s (drain) then count admits over the next
window. `RESOURCE_EXHAUSTED` message was `namespace rate limit exceeded` in every case.
The server's own `host_rps_limit{service_name="frontend"}` gauge read 2400.

| RPC | sustained admits/s | notes |
|---|---|---|
| `PollWorkflowTaskQueue` (50ms deadline) | **2400.3** | the namespace ceiling; matches `frontend.namespaceRPS` default 2400 |
| `SignalWorkflowExecution` | 2501 | same bucket; the extra is leftover burst across the window |
| `ShutdownWorker` | 1185 | fans out to matching `CancelOutstandingWorkerPolls`; matches `matching.rps` default 1200 |
| `DescribeNamespace` | 480 | operator slice; `system.operatorRPSRatio` default 0.2 × 2400 |
| `CountWorkflowExecutions` | 100 | visibility bucket; docs say `frontend.namespaceRPS.visibility` default 10, this server sustains 100 |

Practical rule for the fleet: **one live suite at a time against this dev server's
`default` namespace.** Do not overlap lanes or gate re-runs on `127.0.0.1:7233`. A single
suite's parked long polls are cheap (they hold concurrency, not RPS — `frontend.namespaceCount`
default is 1200). What blows the 2400/s budget is parallel suites plus tight success-loops
(ListWorkers / list rescan, no sleep) sharing that one namespace. Two full suites, or a
suite plus a re-run, sit on the same 2400/s bucket and the next `ShutdownWorker` (no
retries) and the next first poll both lose.

### Item 3 — a throttled poll must not fail the observable

Their `SimpleMaximum` path forwards every poll error after the client retry gives up.
Task polls retry `ResourceExhausted` with no elapsed cap, so a throttle normally never
reaches the poller — the activation just waits, and a test timeout looks like "the WFT
never arrived." When the error does surface (client gave up, or a short-circuit), forwarding
it fails `poll_workflow_activation` at the first observable and burns
`LIVE_JOB_POLL_BUDGET` on a throttle rather than on a late task.

`PollScaler.poll_result` now swallows `ResourceExhausted` on a non-autoscaling pool and
backs off on the existing throttle schedule (1s, ×2, cap 10s) — the same delay their
autoscaler already uses — and does not forward it. The caller's observable wait is not
charged. Other codes are still forwarded, matching `SimpleMaximum`. Offline proof:
`simple_maximum_does_not_forward_namespace_throttle`. Divergence dated here: we do not
surface a namespace throttle as a failed activation.

## The three query legs — the NDE is the empty command queue, not the throttle (2027-01-01, branch `feat/status-cacheless`)

Re-checked in tree after PR #101, not re-ported. The query-alongside pump and the job-name
responder still do not unlock these three. The remaining blocker is history-apply
nondeterminism, narrowed to one symbol.

| their leg | still blocked on |
|---|---|
| `core_tests/queries.rs::query_replay_with_continue_as_new_doesnt_reply_empty_command` | the same NDE, below |
| `core_tests/queries.rs::legacy_query_combined_with_timer_fire_repro` | the same |
| `core_tests/queries.rs::a_cached_run_takes_the_next_task_after_a_legacy_query_fails_to_catch_up` | the same. Two of three asserts already matched on the gap-fixes-7 drive; the third (zero query RPCs) does not |

**RESOLVED 2027-01-02** (`feat/wft-buffer`): all three land. The catch-up leg's zero-query-RPC
observable is produced by the AutoFail reason normalization, not by suppressing the `LegacyQuery`
arm — their `AutoFail` completion carries `complete_resp_chan: None` (`managed_run.rs:1795-1799`),
so it completes with `is_autocomplete = true` and the reason normalizes to `Unspecified`
(`workflow_stream.rs:373-377`); the pending legacy query then takes kind `RetryableLegacyQuery` and
is DROPPED, while the broken run (`am_broken`) still evicts (17cfbf0). The continue-as-new
query-replay leg lands 79e5da8 (different — the port's immediate-cancel emits three commands) and
the combined leg 819e7ae. The per-leg detail is in the EOF divergence log below.

**The symbol.** `nondeterminism("No command scheduled for event")`, raised by
`wm_handle_command_event` when the command queue is empty
(`packages/core/workflow_machines.blood:1241`, the same string again at `:1246`). Upstream's
`WorkflowMachines::handle_command_event` raises the same error on the same empty pop
(`crates/sdk-core/src/worker/workflow/machines/workflow_machines.rs:1198`). Not a different
check.

**Why the query RPC fires.** `wf_autofail_history_apply` (`workflows.blood:641`) turns that
error into `complete_failed_activation` with reason `.Nondeterminism`.
`is_no_report_query_fail` is true only for `.Unspecified` / `.PaginationOrHistoryFetch`, so a
pending legacy query takes kind `.LegacyQuery` and `respond_legacy_query` answers it. That is
the same kind table as their `failed_completion` (`managed_run.rs:698`). Suppressing the arm
would diverge from that function. The legs do not land `different`: the observable they pin
(zero query RPCs, or a completion that is not a query failure) is the thing that does not match.

**Not PR #101.** `simple_maximum_does_not_forward_namespace_throttle` swallows
`ResourceExhausted` on a live `SimpleMaximum` poll (`PollScaler.poll_result`). These three
legs are offline canned histories. The failure string is the machine NDE, not a gRPC status.
A throttle code was never the activation these legs failed on.

**One order bug, not the unlock.** Upstream's `_incoming_wft` checks "Query expired"
(`started_id == 0 && previous_wft_started_id < last_wft_started_id`) and AutoFails with
`Fatal("Query expired")` *before* `new_work_from_server` (`managed_run.rs:254`). We apply
history first (`workflows.blood` `wm_new_work_from_server`, then the expired check at
`:1116`). A query the run has already moved past can therefore NDE instead of expiring. The
driven catch-up failure was the NDE, not "Query expired", and the expired path already answers
via `LegacyQuery` (divergence 2027-01-01). Reordering does not by itself make the third assert
hold. Not fixed here.

## The tail lane's Item A/B/C — start search attributes, CAN-suggested, timer summary (2027-01-02, branch `feat/start-options`)

The three re-verified ledger rows this lane closes, the deferrals it re-verifies, and the
divergences it dates. Parity oracle: temporalio/sdk-rust @ 5aee6c9.

**Item A — `WorkflowStartOptions.search_attributes` + the CAN empty-override leg.** The client
start path now carries search attributes: `packages/client`'s `SearchAttributeField { key,
value: Payload }` (the already-encoded split their typed `SearchAttributeKey` + `value_set`
pair makes, the `MemoField` precedent), `WorkflowStartOptions.search_attributes:
std.Option<std.Vec<SearchAttributeField>> = .None` + the `with_search_attributes` setter,
`encode_search_attributes` (the `encode_memo` codec pass) and a `search_attributes` PARAM on
`build_start_workflow_request` — the same param shape memo/user_metadata ride, so
`Client.start_workflow`, `signal_with_start_from_start` (which already COPIED the field —
`signal_with_start.blood:49` — and could never see a value) and
`start_update_with_start_workflow` all flow without further change. The lang half:
`WorkflowRunState.search_attributes` seeded by `apply_jobs`' `InitializeWorkflow` arm +
`WorkflowContext.search_attributes` + the `search_attributes_is_empty` accessor (the
`ScheduleSearchAttributes` "missing or empty map" convention — their typed
`SearchAttributes::is_empty`). The leg: `packages/sdk/clear_search_attrs_live_tests.blood`.

*The empty-vs-unset answer, with the proto evidence.* Their
`ContinueAsNewOptions.search_attributes: Option<SearchAttributes>` maps by
`.map(|t| t.into_proto())`; `Some(empty)` serializes as a PRESENT length-0 message, `None` as
the absent field — distinguishable on the wire. Our port already had that shape at the CAN
level (`packages/workflow/options.blood`'s proto-level field + `into_request`, and
`wm_augment_continue_as_new` PRESERVES `Some(empty)` — it fills only when `.None`); the gap
was only the CLIENT start path, which this lane closes. The generated proto round-trips the
distinction (`StartWorkflowExecutionRequest.search_attributes` is field 15
`std.Option<SearchAttributes>`; the merger's field-seen state survives a length-0
submessage) — pinned offline by
`client_lib_tests.blood::start_workflow_with_empty_search_attributes_sends_present_empty`.

Divergences (dated 2027-01-02):

- **The leg's search attribute key is `TemporalChangeVersion`, not their `CustomTextField`.**
  Their dev server registers the custom attributes via CLI flags
  (`integ_dev_server_config`: `--search-attribute CustomTextField=Text`); this port's dev
  server is a plain `temporal server start-dev` that registers ONLY the system attributes +
  `TemporalChangeVersion` — empirically, a START with `CustomTextField` is rejected ("Namespace
  default has no mapping defined for search attribute CustomTextField") while
  `TemporalChangeVersion=["v1"]` is accepted and lands on the WES event. The cluster-level
  registration needs the unported operator service (the standing finding in
  `live_feature_matrix_tests.blood`'s upsert-search-attributes leg). The value follows the
  key's type: a list attribute, so the JSON array `["v1"]` — the patch machinery's own shape.
- **`encode_search_attributes` runs the codec pass; theirs does not.** Their
  `build_start_workflow_request` maps `search_attributes` through `SearchAttributes::into_proto`
  PURELY — their payload visitor's `should_transform` skips the
  `SearchAttributes.indexed_fields` path ("search attributes must remain server-readable for
  indexing"), so a FAILING codec would not fail their search attributes. The port runs the
  codec pass for the house pattern's parity (`encode_memo`'s shape); under the default identity
  codec the two are identical.
- **The leg waits for TWO completions** (`run_until_completions(worker, 2)`) where their
  `run_until_done` drains the queue: the CAN'd run's terminal completion first, the continued
  run's second. The leg's observable is the continued run's own in-run assertion (their
  `assert!(ctx.search_attributes().is_empty())`) + its `"cleared"` result.

**Item B — the deferrals re-verified.** `ChildWorkflowOptions.search_attributes` /
`priority` / `versioning_override` / `event_groups`: still no oracle leg reads them (no
`.search_attributes` on a `ChildWorkflowOptions` anywhere in `crates/`) — the deferral HOLDS.
`ContinueAsNewOptions.memo` / `search_attributes` / `initial_versioning_behavior` /
`event_groups`: the ledger's "the options legs don't" was STALE — the fields LANDED at the
proto level in stage 6 (`options.blood` + `into_request` + the core's
`continue_as_new_legs_tests.blood` legs), and `continue_as_new.rs`'s CAN legs
(`sync_workflow_context_continue_as_new_applies_options`,
`continue_as_new_preserves_explicit_empty_search_attributes`) read exactly that mapping. Both
rows re-verified 2027-01-02.

**Item C — `continue_as_new_suggested` + `TimerOptions.summary`.** The lang half:
`WorkflowContext.continue_as_new_suggested` / `target_worker_deployment_version_changed`
fields + accessors, read off the activation BEFORE `apply_jobs` consumes it (the `timestamp`
pattern — their `BaseWorkflowContext` reads `shared.activation.continue_as_new_suggested`) and
threaded through `dispatch_signals` / `dispatch_updates` / `dispatch_queries` /
`workflow_context_from` / `handler_context_from` (the five helpers went `priv fn` — the lint's
bool-param threshold). `TimerOptions.summary` rides the `StartTimer` command's
`user_metadata` (their `command_with_metadata`'s summary leg; their `CancelTimer` is
`push_command_no_metadata`, so START only — the port matches). The legs:
`command_surface_tests.blood::continue_as_new_suggested_flag_exposed` +
`timer_tests.blood::pass_timer_summary_to_metadata`, both offline.

Divergences (dated 2027-01-02):

- **The CAN-suggested leg's asserts are FLAG-GATED, not sequential.** Their leg runs a canned
  `timer_then_continue_as_new` history through the fake-sdk worker, where the workflow's
  future PERSISTS across workflow tasks — each assert pair runs exactly once, on its WFT. The
  port's runner RE-EXECUTES the workflow function from the top on every activation, so the
  port encodes their sequential asserts as a flag-gated pair: the first execution (the flag
  false) asserts both flags false and issues the timer; the continued execution (the flag
  true) asserts both true and continue-as-new. The same two assertions run on the same two
  WFTs; the core half (the WFT-started capture → the activation field) is the core leg
  `wev_history_byte_size_and_can_suggestion_in_activation`'s observable.
- **The timer-summary leg is the DIRECT-DRIVE shape, not the canned-history completion
  asserts.** The port's `CompletionExpect` rows check command TYPES + resource ids only
  (`test_help` is another lane's), so the metadata assertion rides `drive_activation_for` —
  the same observable (the recorded `StartTimer`'s `user_metadata`), the same
  two-completion shape. Their workflow's `()` input has no analogue under the
  one-JSON-argument convention; the port's run takes an unused `str` argument.

**The arithmetic.** Offline 1039 → 1044 passed / 93 → 94 skipped / 1132 → 1138 declared
(+6 legs: three client offline, two sdk offline, one sdk live). Live 1123 → 1129 passed /
9 skipped. The live suite flaked twice under `tools/status.sh` (2 failures, then 1 — the
dev server's ~2400 RPC/s throttle, PR #101) and ran clean in between (1129/9/0) and on the
writing run; the new live leg was green twice in targeted runs (second
`BLOOD_NO_VERDICT_CACHE=1`). Lint back to the 3-warning baseline (the five helpers' bool
counts went `priv`), build 6/6, `status.sh --check` + `count-parity --check --self-test`
green, README's Status block re-measured. The three ledger rows' status cells moved
`deferred` → `different`, so docs/COUNTS.md's canonical lines re-tallied with them
(611 rows: 486 matched · 92 different · 31 deferred · 2 unclassified).
## `worker_heartbeat_sticky_cache_miss` — the flake was the leg's empty replay reply (2027-01-01, branch `feat/sticky-flake`)

Not a port bug in the sticky-cache-miss refetch, and not upstream nondeterminism. Eight isolated
runs at `dc9b017` produced the same activation sequence every time:

`NewWFT prev_started=0 wft_started=3` → eviction activation → `NewWFT prev_started=3 wft_started=8`
(partial history, run not in cache — the miss is counted here, before the refetch, matching
`workflow_stream.rs:315-322`) → replay `InitializeWorkflow` with `history_length=3`.

The leg completed that replay init with **empty commands**. The refetched history's next sequence
contains `TimerStarted` (event 5). `wm_handle_command_event` then raises
`nondeterminism("No command scheduled for event")` (`workflow_machines.blood:1241`), the same empty
pop as upstream `handle_command_event` (`workflow_machines.rs:1198`). `complete_failed_activation`
reports that failure; the `FailWorkflowTask` RPC sometimes does not return inside the 90s test
timeout (2 of those 8 runs). A fast RPC left the leg green — the miss counter was already ≥ 1 —
which is why the gate saw it as a flake rather than a hard failure. No `namespace rate limit
exceeded`.

Upstream's own leg (`worker_heartbeat_tests.rs:711`) does not hand-complete activations: the
registered workflow re-executes `execute_activity` on replay, so the command is re-issued. Our
stand-in must do the same. `cache_miss_ok` already re-issues its timer on a replay init; this leg
now does too (the original 2s timer, seq 1). Fire and eviction are still completed for whichever
job arrives. The refetch path is unchanged. The row stays `matched`.

## Finished-run retention — rejection keeps the run; success-at-cache-0 still drops (2027-01-01, branch `feat/sticky-flake`)

Upstream keeps a completed run in the workflow cache until its eviction activation completes.
`process_post_activation` (`workflow_stream.rs`, the "no more work and we reported workflow
completion" check) requests `WorkflowExecutionEnding` with no cache-size check, and
`request_eviction` (`workflow_stream.rs`) finds that run — or replaces the reason. A rejected
completion never removes the run first: `handle_wft_reporting_errs` (`workflow/mod.rs`) requests
the eviction while the run is still cached.

Two different holes on our side, checked against the named collisions:

- **Rejection path — port bug, fixed.** A successful lang completion that the server rejects
  (UnhandledCommand / NotFound / other) used to drop a finished run at cache 0 *before*
  `wf_handle_wft_reporting_errs`, so the eviction was `NotFound` ("eviction requested for unknown
  run"). The completion now keeps the machines snapshot on any rejection, then requests the
  eviction. `signal_workflow_signal_not_handled_on_workflow_completion` runs at cache 0 again;
  the cache-of-one workaround is gone. This does not touch `complete_failed_activation` (that
  path already retains until eviction) or the sticky counters (PR #99).

- **Success path at cache 0 — deliberate, not changed.** A finished run whose completion the
  server accepts still leaves the cache the moment the completion returns (`keep_finished` is
  false unless `max_cached_workflows > 0` or `evict_finished_at_zero`). The observable that
  differs: `Worker.request_workflow_eviction` after that completion is `NotFound` at cache 0;
  upstream finds the run and queues (or replaces) `WorkflowExecutionEnding`. Collides with the
  M4c pin, not with sticky-cache or the failure path: hello-world and the redelivery legs assert
  `retained == 0` immediately (`hello_world_live_tests.blood`). Turning ending-eviction on by
  default would break that pin. `query_after_execution_complete (evict)` keeps the cache-of-one
  workaround so `keep_finished` retains the run; the reason is written at the leg.

## The RPC surface becomes an inventory — "30 of 123" is re-derived (2027-01-01, branch `feat/client-rpc-surface`)

The README published `WorkflowService RPCs: 30 of 123`. Thirty is the number of distinct
`rpc: "Name"` names the client package's wrappers name — but 123 is the proto's **declaration**
count for the whole `WorkflowService`, including the admin, batch, replication, nexus,
deployment and rule RPCs that no SDK client ever calls. The two numbers measure different
things, and the "24.4 %" they produced read as a coverage claim about a client that a client
cannot actually make.

This lane replaces the guess with a measured inventory, in three parts.

### Part 1 — the real denominator

Upstream's `crates/client/src/grpc.rs` generates a `WorkflowService` trait with one method per
proto declaration (123). The **client layer** calls a subset of those. Measured on the reference
checkout (`~/Projects/sdk-rust` @ `5aee6c9`):

```sh
grep -rhoE '\bWorkflowService::[a-z_]+' crates/client/src crates/sdk-core/src \
  | sed 's/.*:://' | sort -u | wc -l
#   -> 28
```

**28 WorkflowService RPCs are what `WorkflowService::` matches. The port implements 28 of 28
of them.** This paragraph used to call that "100 % of the reachable surface". It is not —
the pattern misses tonic-style sites, and `PollWorkflowTaskQueue` is not in the 28.
Corrected 2027-01-02; see "Three RPC denominators" below. The port also implements RPCs
this pattern does not name (`StartWorkflowExecution` / `PollActivityTaskQueue` /
`RecordWorkerHeartbeat` / `QueryWorkflow`, `GetSystemInfo`, `DescribeWorker` /
`ListWorkers` / `ListScheduleMatchingTimes`).

The two denominators are pinned in code, so they cannot drift apart silently:
`packages/client/client_rpc_surface_tests.blood`'s
`the_proxier_call_site_set_is_28_declared_workflow_service_rpcs` (28 call sites, all of
them WorkflowService RPCs the proto declares, all distinct; renamed 2027-01-02 from
`the_client_layer_denominator_is_the_call_sites_not_the_declarations`) and
`the_ported_set_covers_the_proxier_workflow_service_call_sites` (the port's coverage of
that 28, asserted by the MISSING list, which is empty; renamed the same day from
`the_ported_set_covers_the_upstream_client_layer_calls`).

### Part 2 — the seven pass-throughs ported

Upstream's client layer calls 28 WorkflowService RPCs. The port had 22 of them. The seven
missing ones that need no new infrastructure are ported here; the port now covers **28 of 28**.

| family | RPCs | file |
|---|---|---|
| namespace | `ListNamespaces` | `packages/client/namespace_rpc.blood` |
| activity task-token | `RespondActivityTaskCompleted`, `RespondActivityTaskFailed`, `RespondActivityTaskCanceled` | `packages/client/activity_task_token_rpc.blood` |
| worker shutdown | `ShutdownWorker` | `packages/client/worker_shutdown_rpc.blood` |
| activity visibility | `ListActivityExecutions`, `CountActivityExecutions` | `packages/client/activity_visibility_rpc.blood` |

Each is a faithful port: the method name, the request/response mapping, the `proxier!` tag (which
decides the namespace header and the 30s deadline) and the call site's retry behavior.

**The RPC surface moved 30 → 37** (123 declarations − 37 ported = **86** that are not).

### Part 3 — the ledger of what is NOT ported

`docs/API-AUDIT.md` §0.5 carries the countable list: one row per RPC, one verdict word per row
(`deferred — blocked on X`), grouped by family, with the counts. It is a list of names, not a
paragraph, so the next reader can pick items off it.

### Divergences

- 2027-01-01 — **`ListNamespaces` sends an EMPTY `temporal-namespace` header, not an absent one.** Upstream's `proxier!` entry for this RPC is the one WorkflowService entry with NO `namespaced_request!` closure — it lists every namespace, so no namespace reaches the wire. This port's `Connection.call_metadata` always appends the header, so the value is empty. Same convention as the already-ported `GetSystemInfo` (also non-namespaced upstream).
- 2027-01-01 — **`ShutdownWorker`'s no-retries policy stays at the call site.** Upstream inserts `RetryConfigForCall(RetryOptions::no_retries())` on the request in `crates/sdk-core/src/worker/client.rs` — the `proxier!` entry itself carries only `namespaced_request!`. This port's `CallControls` carries the same override as `RpcOptions.retry_options`, so the caller passes it and the wrapper does not force it. `shutdown_worker_is_not_retried_under_the_no_retries_override` and `shutdown_worker_would_be_retried_without_the_override` pin both sides.
- 2027-01-01 — **The activity visibility wrappers return the raw response.** Upstream's `Client::list_activities` returns a lazy `ListActivitiesStream` that follows pages and `Client::count_activities` returns an `ActivityExecutionCount` built from the aggregation groups (`crates/client/src/activity.rs`). This port returns one page plus the token, and the raw count response — the same substrate the workflow-visibility pair uses. The `ActivityExecutionCount` grouping type is upstream's own and is not ported.
- 2027-01-01 — **The activity task-token completions have no caller yet.** Upstream's `AsyncActivityHandle` (`crates/client/src/async_activity_handle.rs`) picks the task-token path when the activity's identifier is a task token and the by-id path otherwise. That type is not ported, so the wrappers are raw substrate — the same state the by-id wrappers were in when they landed. The ledger names the missing caller.
- 2027-01-01 — **`ShutdownWorker` has no core-side caller yet.** Upstream's `WorkerClient::shutdown_worker` lives in `crates/sdk-core/src/worker/client.rs`; the port's worker lives in `packages/core`, which this lane does not own. The wrapper is landed; the caller that a worker shutdown would use is not. The ledger row names it.
## Query-expired ordering — checked before history apply (2027-01-01, branch `feat/wft-order`)

Verified in the current tree after PR #107 (retention moved; this check had not). Upstream
`_incoming_wft` (`managed_run.rs:254`) AutoFails `Fatal("Query expired")` when
`was_legacy_query && wft_started_id == 0 && previous_wft_started_id < get_last_wft_started_id()`
**before** `new_work_from_server`. We applied first (`wm_new_work_from_server`) and only then
checked, so the id was the post-apply one. A legacy query the run had already moved past, whose
history would not apply, therefore nondeterminism-errored and never reached the short-circuit.

Fixed. The id compared is the cached machines' last started id. Pinned by
`query_expired_short_circuits_before_history_apply`: the query history carries an activity the
run never commanded. With the short-circuit forced off, apply fails (`Timer machine does not
handle this event`) and the query is answered with a nondeterminism cause. With the fix, the
query RPC is `Query expired` / `WorkflowWorkerUnhandledFailure` and no `RespondWorkflowTaskFailed`
is sent.

**The three legs do not land here.** None of them hit the expiry predicate (all three land later
on this branch via the buffer + the AutoFail reason normalization — the RESOLVED note below):

| their leg | why the predicate is false |
|---|---|
| `core_tests/queries.rs::query_replay_with_continue_as_new_doesnt_reply_empty_command` | `queries` map, not a legacy query. `was_legacy_query` is false |
| `core_tests/queries.rs::legacy_query_combined_with_timer_fire_repro` | the legacy task is `ToTaskNum(2)` and does not set `started_event_id = 0`, so `wft_started_id != 0` |
| `core_tests/queries.rs::a_cached_run_takes_the_next_task_after_a_legacy_query_fails_to_catch_up` | `started_event_id = 0`, but AllHistory's `previous_started_event_id` equals the cached run's last started id (the first WFT). `previous < last` is false |

**Remaining blocker, symbol level.** The catch-up query's history includes a timer the cached run
(which scheduled a local activity) did not command. `wm_handle_command_event` raises
`nondeterminism("No command scheduled for event")` (`workflow_machines.blood:1241`, the same empty
pop as `workflow_machines.rs:1198`). `wf_autofail_history_apply` reports reason `.Nondeterminism`.
`is_no_report_query_fail` is true only for `.Unspecified` / `.PaginationOrHistoryFetch`, so the
pending legacy query takes kind `.LegacyQuery` and `respond_legacy_query` answers it. That kind
table is `failed_completion` (`managed_run.rs:698`). **Suppressing the `LegacyQuery` arm would
diverge from that function.** The legs' zero-query-RPC observable is not produced there: upstream
holds the query behind the outstanding LA workflow task (`buffer_wft_if_outstanding_work`) and
drops it on eviction, so `failed_completion` never sees it. Our poll loop supersedes a new task
for a run that still holds work (the `hold` decision in `workflows.blood`) instead of buffering
it. Not fixed here.

**RESOLVED 2027-01-02** (`feat/wft-buffer`), two ways, both dated in the EOF divergence log:
(1) the buffer now ports — a task arriving while the run holds an ACTIVATION buffers into the
per-run `task_buffer` (`tb_buffer`/`tb_take_next`, workflows.blood:3198-3292); (2) the catch-up
leg's zero-query-RPC observable lands via the AutoFail reason normalization — the port now matches
their `is_autocomplete = true` → `Unspecified` → `RetryableLegacyQuery` drop instead of answering
through the `LegacyQuery` arm (17cfbf0). The DoNothing state (an LA hold) keeps the port's
SUPERSEDE path — a deliberate divergence their `wft.is_some()` term would buffer (pinned by
`la_query_reaches_lang_while_the_activity_is_outstanding`).

## `workflow_failure_errors` — the set, not the bool (2027-01-01, branch `feat/wft-order`)

Their `WorkflowErrorType` has one variant, `Nondeterminism` (`worker/mod.rs:1884`).
`WorkerConfig.workflow_failure_errors` is a `HashSet` of that, default empty.
`workflow_types_to_failure_errors` is a `HashMap<String, HashSet<WorkflowErrorType>>`, also
default empty. `should_fail_workflow` is the worker-wide set OR the per-type set
(`worker/mod.rs:321`). The only consult site in the activation path is `failed_completion`'s
convert (`managed_run.rs:709`): `kind == Task && attempt <= 1 && cause == NonDeterministicError`.
A legacy query's kind is `LegacyQuery`, so the set is not consulted for one.

Ported as the enum plus both sets on `WorkerConfig`, copied onto `WorkflowsState` (the stream
is where this port's convert runs) and onto the SDK worker / replayer options. The bool
`fail_workflow_on_nondeterminism` stays as a compatibility alias, OR'd with the sets. Their
default (empty set) is false, which is the bool's default. Existing tests that set the bool
still convert.

Offline proof: `should_fail_workflow_ors_the_worker_set_and_the_per_type_set` and
`workflow_failure_errors_fail_the_workflow_on_nondeterminism` (worker-wide set, matching
per-type set, and a per-type miss that does not convert). Enumeration pinned outside the loop.

**Unlocked 2027-01-02** (`feat/worker-restart`). Both legs are the SDK live tests in
`packages/sdk/worker_restart_live_tests.blood`. The restart was already expressible
(`Worker.run` + stop sink, then a second `Worker.new`). The missing convert was the
machine-error arm. `fail_legacy_query` (`with_nde: true`) does not need the set: their convert requires
`kind == Task`, and that leg's query failure is `LegacyQuery`. **LANDED 2027-01-02**
(`feat/core-seams`): `wm_error_message`'s `Nondeterminism` arm is their Display, so the
query RPC carries `[TMPRL1100]`.

## The live-load class is not a jobs cap (2027-01-02, branch `feat/live-load`)

The gate's third live-failure class was wall-clock load: two consecutive cacheless full
live runs failed 1 and 2 legs, a **different leg each time**, zero `namespace rate limit`
lines, and the first failure text was `workflows.blood:744: error reporting WFT to server:
UnhandledCommand`. Each of those legs passes in isolation. The hypothesis was that
`blood test`'s default parallelism (`BLOOD_JOBS`, from the RAM/cgroup limit) starves a
poller until the server expires the workflow task.

**Not shipped.** A jobs cap does not remove the class, and it is not affordable relative
to the run that is already clean.

The dev server on `127.0.0.1:7233` had **5032 running workflows** (up 7h43m). It was
restarted (`brew services restart temporal`) before the measurement, because that backlog
is a confound for a wall-clock experiment. Then cacheless `TEMPORAL_LIVE=1 blood test`
(`BLOOD_NO_VERDICT_CACHE=1`):

| setting | runs | failures | wall clock | what failed |
|---|---|---|---|---|
| `BLOOD_JOBS=1` | 6 | 2 | 157s cold, then 68 / 99 / 88 / 80 / 99s | both failures: `worker_heartbeat_failure_metrics` `timeout cases=1: case timed out after 30000 ms`. Zero `UnhandledCommand`. Zero rate-limit lines. |
| default `BLOOD_JOBS` (unset) | 3 | 0 | 22 / 22 / 21s | 1151 passed, 9 skipped, every run |

The heartbeat timeout is **not** the parallel-jobs class. Five isolation runs at
`BLOOD_JOBS=1` were 1 timeout (44s) and 4 passes (3–6s). A traced hang
(`--show-output`, 40s timeout) completes every activity attempt, then blocks in
`Worker.poll_workflow_activation`. The poll logs `NewWFT … prev_started=3 wft_started=9`
and a second `NewWFT … prev_started=0 wft_started=3` for the same run, and never returns
an activation. That is inside `Workflows.Stub.next_workflow_activation`
(`packages/core/workflows.blood`), the path whose comment says upstream's
`buffer_wft_if_outstanding_work` is not ported. Raising the runner timeout does not
deliver a swallowed activation. Raising `workflow_task_timeout` does not either — the
task was already received. **Do not edit that production file from this lane**; the
buffer work is in flight there. A test-side wait cannot observe an activation the
machinery does not return.

**RESOLVED 2027-01-02** (`feat/wft-buffer`): the buffer was ported (`tb_buffer` /
`tb_take_next`, `e10b3ce`) and this hang was RE-PROVED 20× — it did NOT fix it. Same
signature, failure rate within noise (branch 13/40 vs baseline 4/20 at the 30s budget;
180s traces: branch 3/3 hang, baseline 1/3; the post-merge re-proof is 5/20, hbm-run-*,
in line with the baseline). The "hang = un-ported buffer path" hypothesis is falsified;
the residual cause is the lazy-extraction gap — their stream extracts continuously with a
10ms `bump_stream` waker (`workflow/mod.rs:815-823`), the port's `bump_stream` is a NO-OP
(`workflows.blood:1366`). The EOF divergence log ("The WFT buffer lane") carries the detail.
The "do not edit that production file" guard held: the buffer landed there without
disturbing this leg.

`BLOOD_JOBS=1` is therefore not wired into `tools/status.sh` or the CI live job. It
makes the measurement 3–7× slower (68–157s vs 21–22s) and still fails the one leg that
fails alone. The rotating-leg `UnhandledCommand` class was not reproduced on the
restarted server at either setting (9 full runs, 0 occurrences). The practical rule
from the rate-limit section still stands for **overlapping** suites. It does not justify
serializing one suite.

## Three RPC denominators, not a reachable 28 (2027-01-02, branch `feat/live-load`)

PR #110 published "37 of 123" and called **28** the reachable denominator, measured by
`grep -rhoE '\bWorkflowService::[a-z_]+'` over upstream `crates/client/src` and
`crates/sdk-core/src`. All 28 are ported. The word "reachable" is wrong:
`PollWorkflowTaskQueue` is not in that 28, and every worker calls it. The pattern only
sees `proxier!` sites. Tonic-style sites (`.poll_workflow_task_queue(request)` at
`crates/sdk-core/src/worker/client.rs:527`, `.get_system_info(...)` in
`crates/client/src/retry.rs`) are invisible.

| tier | count | command |
|---|---:|---|
| proto declarations | 123 | `grep -cE '^\s*rpc ' packages/protos/protos/api_upstream/temporal/api/workflowservice/v1/service.proto` |
| proxier `WorkflowService::` sites | 28 | `grep -rhoE '\bWorkflowService::[a-z_]+' crates/client/src crates/sdk-core/src \| sed 's/.*:://' \| sort -u \| wc -l` (reference checkout) |
| any call site in those two source trees | 54 | the union of that pattern and `.snake(` whose name is a proto RPC; the script is in docs/API-AUDIT.md |

The test that used to be named `the_ported_set_covers_the_upstream_client_layer_calls` is
now `the_ported_set_covers_the_proxier_workflow_service_call_sites`. It proves the 28-tier
only. The Status row's `of 123` is unchanged — that formula did not change.

## Worker restart with a different implementation (2027-01-02, branch `feat/worker-restart`)

The restart was already expressible. `Worker.run` stops when a forked watcher sends on
the stop sink (`packages/sdk/poll_shutdown_live_tests.blood`), and a second `Worker.new`
on the same task queue registers a different `RegisteredWorkflow` under the same type
name. Their "different implementation" is that second registration, not a new worker API.
`packages/core` production was still required: a replayed command that does not match
history is a machine `Nondeterminism` on the completion path (`workflows.blood`, their
`update_to_acts(Err)` at `managed_run.rs:1193`), and that arm called
`complete_failed_activation` directly. Their `failed_completion` (`managed_run.rs:709`)
converts a first-attempt `NonDeterministicError` into `FailWorkflowExecution` when
`should_fail_workflow` says so. The lang-`Failed` path already converted; the machine
path did not, so the server retried the task forever.

**Core hunks** (only these):

- `packages/core/workflows.blood` — the `applied is .Err` arm of activation completion.
  If the error is nondeterminism, attempt ≤ 1, the worker is not `replay_only`, and
  `wf_should_fail_workflow`, re-iterate a single `FailWorkflowExecution` and fall
  through the existing forced-failure send. Otherwise the old WFT-failure report is
  unchanged. `replay_only` is excluded because the replayer's pinned contract
  (`workflow_replayer_returns_every_outcome_in_order`) is that `replay_failure` stays
  `Nondeterminism` even when the set is installed; converting would hide it.

No other core production file changed. `packages/core/workflows.blood` is the file a
concurrent lane is editing for `buffer_wft_if_outstanding_work`; this hunk is the
completion-error arm, not the poll/buffer decision.

**Divergences (dated):**

- 2027-01-02 — **no prometheus scrape.** Their nondeterminism leg asserts
  `temporal_workflow_failed{...} 1`. This port has no prometheus endpoint. The live leg
  asserts `get_result` is `Failed` and history contains `WorkflowExecutionFailed` — the
  counter's cause, not the counter.
- 2027-01-02 — **cache stays 0, so `ResetStickyTaskQueue` is not called.** Their starter
  caches and the dead sticky queue would hide the signal's task. Cache 0 puts that task
  on the normal queue. There is no client wrapper for the RPC, and `packages/client` is
  not this lane.
- 2027-01-02 — **`history_out_of_order_on_restart` stops on `TimerStarted`, not their
  notify.** Stopping on `ActivityTaskCompleted` left the post-activity WFT outstanding.
  The server retried it at attempt > 1, and the convert (attempt ≤ 1, their rule) did
  not fire — measured 9/20 timeouts. `TimerStarted` means that WFT completed. The 5s
  timer then schedules a fresh attempt-1 task. Their notify is a side channel the
  workflow instance holds; our workflow functions cannot capture one.
- 2027-01-02 — **local activities are enabled on the test's worker, not by
  `Worker.new`.** `packages/sdk/worker.blood` hardcodes `enable_local_activities: false`.
  The core poller already serves LAs when the flag is on. The test sets the
  package-visible field. SDK production was not edited.
- 2027-01-02 — **the history waiter does not long-poll.** `wait_new_event` started after
  the event is already the latest history waits for the *next* event (measured hang).
  The waiter polls history without waiting, bounded at 400 RPCs. Their loop sleeps 100ms.

Proof, accumulated dev server (291 running workflows at the start; not restarted):
`nondeterminism_errors_fail_workflow_when_configured_to` 20/20 (both rstest shapes each
run); `history_out_of_order_on_restart` 20/20 after the `TimerStarted` wait (9/20 before
it). Offline: `a_mismatched_replay_command_fails_the_workflow_when_configured`.

## The WFT buffer lane — `buffer_wft_if_outstanding_work` (2027-01-02, branch `feat/wft-buffer`)

This lane ports their `ManagedRun::buffer_wft_if_outstanding_work`
(`managed_run.rs:1000-1017`) and the `BufferedTasks` it feeds (`workflow/mod.rs:1464-1527`),
then lands the query legs that were blocked on it, merges PR #112's convert into the same
completion path, and pins the buffer×convert interaction. Commits, in order: `e10b3ce` (the
per-run `task_buffer`), `5763eba` (the permit leg), `17cfbf0` (the AutoFail reason
normalization + `am_broken` + the catch-up leg), `79e5da8` (the continue-as-new query-replay
leg), `819e7ae` (the combined leg), `2bb061d` (the live leg), `c998778` (the PR #112 merge),
`9255429` (the interaction leg).

**The buffer is a faithful port.** `RunTaskBuffer` / `tb_buffer` / `tb_take_next` /
`tb_has_tasks` / `tb_free` (`packages/core/workflows.blood:3198-3320`) mirror `BufferedTasks`
slot for slot: a query-only task joins `queries` while no real WFT is buffered, else
`queries_for_buffered`; a real WFT takes the `wft` slot, superseding the old one and releasing
its permit plus the cleared `queries_for_buffered` permits (their `let _ = self.wft.insert(task)`
drops the old `PermittedWFT`, `workflow/mod.rs:1503`); `tb_take_next` is their `get_next_wft`'s
order — `queries`, then `queries_for_buffered`, then `wft` (`workflow/mod.rs:1516-1527`). The
buffer serves the FIRST of their two busy terms — `has_activation` (an activation outstanding
to lang) — and the busy predicate is the port's `outstanding` map entry's `activation_outstanding`
flag (`workflows.blood:952-958`).

**Permit accounting is proven, not assumed** — `task_buffer_holds_supersedes_and_returns_slots`
(`packages/core/queries_tests.blood`): a task buffered while its run is busy HOLDS its slot, a
superseding real WFT returns the old task's slot, and delivering + completing the buffered task
returns the last slot — every slot back at baseline (`AllPermitsTracker.all_done`).

### Divergences (dated)

- 2027-01-02 — **Option B busy predicate; the DoNothing state keeps SUPERSEDE.** Their busy
  predicate is `has_activation || about_to_issue_evict || self.wft.is_some() ||
  more_pending_work()` (`managed_run.rs:1000-1017`). The port buffers only on
  `activation_outstanding = true` (their `has_activation` / `more_pending_work()` terms, the
  machines riding the task). Their `wft.is_some()` term would ALSO buffer the DoNothing state —
  a completion held for the run's local activities (`activation_outstanding = false`). The port
  keeps its SUPERSEDE path for that state: a task for an LA-held run is delivered at once, the
  stale completion's permit released as it is superseded. Pinned by
  `la_query_reaches_lang_while_the_activity_is_outstanding` (the LA table's row 9) — the query
  escape hatch reaches lang while the activity is outstanding. The `about_to_issue_evict` term
  likewise keeps the port's cache-slot buffer (`s.buffered` + `evict_hint`, one task per run)
  rather than the run's task buffer; the same observable for the single-task legs M6 L0-b pins.

- 2027-01-02 — **AutoFail normalizes the eviction reason; `complete_failed_activation` gains
  `am_broken`.** Their machines-error completions carry `complete_resp_chan: None`
  (`managed_run.rs:1795-1799`, the `RunUpdateErr` `From`), so an `AutoFail` activation completes
  with `is_autocomplete = true`, which normalizes the eviction reason to `Unspecified`
  (`workflow_stream.rs:373-377`). The port passed `.Nondeterminism` directly, so a pending legacy
  query took kind `.LegacyQuery` and was ANSWERED instead of dropped. `complete_failed_activation`
  gained `am_broken: bool` — only `wf_autofail_history_apply` passes `true` (their broken path,
  `managed_run.rs:1194`) — and the eviction gate is upstream's
  `!(is_no_report_query_fail && !am_broken)` (`managed_run.rs:685`): a broken run evicts even a
  `RetryableLegacyQuery`, so the catch-up leg's query is DROPPED (zero query RPCs) while the run
  still leaves the cache. The wev leg's pin flipped `.Nondeterminism` → `.Unspecified` to match.

- 2027-01-02 — **The CAN leg's three commands (the immediate-cancel divergence, PR #102).**
  Their `query_replay_with_continue_as_new_doesnt_reply_empty_command` records a single
  `ContinueAsNewWorkflowExecution`: their `(ScheduleCommandCreated, .Cancel)` COLLAPSES (the
  schedule command drops, lang resolves `Cancelled(None)`). The port's immediate-cancel machine
  EMITS the `RequestCancelActivityTask` in the same completion and keeps the activity machine
  non-final, so the port's completion carries
  `[ScheduleActivityTask, RequestCancelActivityTask, ContinueAsNewWorkflowExecution]` — the same
  precedent as the cancel_wf family's
  `[StartTimer, ScheduleActivityTask, RequestCancelActivityTask, FailWorkflowExecution]`. The
  leg's point (the query response is NOT replied on an empty-commands completion) holds either
  way; the count pins the port's truth. Landed 79e5da8, verdict `different`.

- 2027-01-02 — **The live leg's choreography (the port extracts LAZILY).**
  `queries_handled_before_next_wft` (`packages/core/live_integ_tail_tests.blood:1879+`) diverges
  from their exact choreography in three measured ways: (1) TOPOLOGY — init completes BEFORE the
  query RPCs, because their continuously-extracting stream lets the first query race the init
  attach while the port extracts a WFT only inside `next_workflow_activation` (driven by lang
  polls); (2) the SIGNAL rides the SECOND query, not the first — a late first-query WFT (~1 run
  in 6) can land behind the signal's WFT under lazy extraction, so with the signal at the second
  query the third WFT is generated only after both query tasks are delivered (deterministic);
  (3) NO sleep — the scan loop's next poll waits for the observable. The kinds assert is
  `[query, query, signal, eviction]` (the eviction included via their `handle_eviction`).

- 2027-01-02 — **The heartbeat hang is NOT the buffer (PR #111's hypothesis falsified).** The
  PR #111 section above ("The live-load class is not a jobs cap") traced
  `worker_heartbeat_failure_metrics`'s 30s timeout to `next_workflow_activation`, "the path whose
  comment says upstream's `buffer_wft_if_outstanding_work` is not ported." The buffer is now
  ported — and the hang persists with the SAME signature (init `prev_started=0 wft_started=3` →
  `NewWFT prev_started=3 wft_started=9` → sometimes a re-instantiation cycle `0/3 → 9` → never
  returns an activation). The residual cause is the lazy-extraction gap, not the buffer: their
  stream extracts continuously and a 10ms waker drives `bump_stream` (`workflow/mod.rs:815-823`),
  while the port's `bump_stream` is a NO-OP (`workflows.blood:1366`) — a blocked channel `recv`
  is not woken by completions. See the 20× data below.

### The buffer×convert interaction (PR #112 heads-up)

When a query is buffered rather than superseded, does buffered delivery ever present a SECOND
activation for the same WFT such that the machine-error arm's `attempt <= 1` convert runs twice?
**No.** `a_buffered_query_after_a_converted_machine_error_is_a_new_activation_not_a_second_pass`
(`packages/core/queries_tests.blood`, 9255429): a query-only task buffers while the outstanding
WFT fails with a first-attempt nondeterminism that converts to `FailWorkflowExecution`; the
buffered query then ships as its OWN activation (its own query job) and the WFT-completion count
stays at 1. What makes the port safe (their `failed_completion` carries the same
`attempt <= 1` guard, `managed_run.rs:709`): `wf_activation_completed` removes the task from
`outstanding` at the top (`workflows.blood:1846-1847`), so a completed task cannot re-enter the
arm; the only same-task re-insert (the multi-sequence replay, `:2236-2239`) is unreachable after
a successful convert — `FailWorkflowExecution` leaves the workflow terminal (no outgoing jobs,
`wm_activation_needed` false) and `forced_failure` skips the page-fetch branch (`:2243`); and a
buffered task pops only when the run is in none of `outstanding`/`evictions`/`pending`
(`:3492-3495`) and then ships as a `.NewWFT` (`:874`) — a fresh task with its own token and
attempt. Theirs is the same shape: `incoming_wft` panics if the run still has a WFT
(`managed_run.rs:196-198`) and the drain pops only `!has_any_pending_work(true)`
(`managed_run.rs:985-996`). The ending eviction is also deferred while the run's task buffer
holds a task (`wf_run_has_queued_followup`, `workflows.blood:3100-3106`), so the buffered query
is applied before the run leaves the cache.

### Proof

Offline canonical (default engine, `BLOOD_NO_VERDICT_CACHE=1`): baseline `0b485e3` was
1066 passed / 1160 picked / 94 skipped / 0 failed / 0 refused; after the PR #112 merge it was
1071 / 1168 / 97 / 0 / 0; after the interaction leg the tree is **1072 passed / 1169 picked /
97 skipped / 0 failed / 0 refused** (+1 leg, +1 picked — no regression). `blood lint` is back at
the baseline 3 (the CAN leg's `needless_clone` fixed). Live legs run against the ACCUMULATED dev
server (one `temporal server start-dev`, not restarted between batches). The heartbeat 20×
batches and the live-leg 20× are in the run logs (`hb-run-*`, `hbb-run-*`, `hbt*-*`, `hbb2-*`,
`qbw2-*`, `hbm-*`): the live leg `queries_handled_before_next_wft` is 20/20 consecutive
(qbw2-run-1..20); `worker_heartbeat_failure_metrics` post-merge is **5/20 timeouts** (hbm-run-*),
in line with the baseline's 4/20 — the buffer did not fix the hang.


## Deferred triage — `wf_completing_with_continue_as_new` (2027-01-02, branch `feat/deferred-triage`)

The leftovers row named a missing leg, not a missing surface. `canned_timer_then_continue_as_new`
and `ContinueAsNewOptions.initial_versioning_behavior` → `into_request` → the CAN machine's
wire copy were already in the tree. The leg is a history-apply, not a live one.

`packages/sdk/command_surface_tests.blood::wf_completing_with_continue_as_new` feeds
`canned_timer_then_continue_as_new("1")` through `fake_sdk_run` (their
`build_fake_sdk_with_options` + `worker.run()`). `CompletionExpect.check_initial_versioning`
reads the `RespondWorkflowTaskCompleted` command's `initial_versioning_behavior` — command-type
rows cannot see the attribute. Offline, no server. One targeted run green.

### Divergence

- 2027-01-02 — **replay-from-the-top, not a persisted future.** Their `WfWithTimer` awaits the
  timer then `continue_as_new` on the same future. The port re-executes; `timer()` returns
  `.Fired` once `apply_jobs` has recorded `FireTimer`, then issues the terminal command. The
  wire pair (StartTimer, then ContinueAsNew with AutoUpgrade) is their assert.

## Deferred triage — `replay_old_patch_format` (2027-01-02, branch `feat/deferred-triage`)

The 2027-01-01 deferral said `apply_jobs` still skips `NotifyHasPatch` and `ctx.patched` was
stage 2e. Both have since landed (`apply_jobs`'s `NotifyHasPatch` arm, `WorkflowContext.patched`,
`decode_change_marker_details`'s legacy `patch_id` / `deprecated` bytes). The fixture
`old_change_marker_format.bin` was the only missing piece.

`packages/sdk/fake_sdk_tests.blood::replay_old_patch_format` replays that history through
`ChangesWf` (`writes_change_markers`, patch id `integ_test_change_name`, the 100/200/100 ms
timer shape). A clean replay is their `worker.run().unwrap()`. Offline, one targeted run green.
The completion payload is an empty `Payload` (their `Ok(())`); the history accepted it.

## Deferred triage — `failed_tasks_from_every_history_page_are_named` (2027-01-02)

The 2026-12-31 note deferred this on `add_wfe_started_with_wft_timeout` (absent) and a paged
mock client. Both are in the tree, and `packages/core/worker_tests.blood` already ports the
leg by name: started id 21, previous 11, `failed_tasks == [8, 16]`, `previous_started_time`
from event 11. The status cell was the stale part. No new test.

## Deferred triage — `shutdown_aborts_actively_blocked_poll` (2027-01-02)

The leftovers row already said the observable is covered at a different layer and then left the
status `deferred`. Verified: `poll_shutdown_live_tests.blood` still parks `Worker.run`, stops it,
and asserts the run returns in under 8s and a later workflow on the same queue completes. Their
`PollError::ShutDown` is that unblock. The core `fail .ShutDown` (`worker.blood`) is the
disabled-poller arm, not a missing leg. Restated `different`. No new test.

## Deferred triage — `wf_completing_with_cancelled` (2027-01-02)

The leftovers row was blocked on a leg NAMED for it. That leg is
`packages/sdk/update_cancel_patch_tests.blood::wf_completing_with_cancelled`: FireTimer then
CancelWorkflow, one `CancelWorkflowExecution`, empty details. Their interceptor reads the jobs
off a canned history; the port constructs the same job order and asserts the same command.
Restated `different`. No new test.

## Deferred triage — the replayer `waiting` query (2027-01-02)

`signal_query_tests.blood::the waiting query reports the wait state and flips as the workflow advances`
already asserts the flip (false, then the signal, then true). The historator still injects no
queries, so the leg cannot ride `replay_sdk_run`. That is a harness difference, not a missing
query dispatch. Restated `different`. No new test.

## `WorkflowContext.wait_condition` + the cancel family's fifth leg (2027-01-02, branch `feat/wait-condition`)

PR #113's triage left the cancel family's fifth leg
(`cancel_wf.rs::workflow_cancellation_propagates_to_operations`) blocked on
`WorkflowContext.wait_condition`. Both LANDED: the lang surface (milestones 1-2) and the SDK
live leg (milestone 3). Offline 1074 → 1079; live 1162 → 1168.

### The surface

Their `WorkflowContext::wait_condition` / `wait_condition_with_options`
(`crates/workflow/src/workflow_context.rs:2923-2959`) — the `poll_fn` waits for a predicate
against the workflow state, inheriting the run's cancellation token by default; the `_with_options`
variant takes a `cancellation_token`. The port
(`packages/workflow/workflow_context.blood`): `WorkflowContext.wait_condition(mut ctx, predicate)`
+ `wait_condition_with_options(mut ctx, predicate, options)` returning
`std.Result<WaitConditionResult, WorkflowYield>`, where
`WaitConditionResult { Satisfied, Cancelled { reason } }` rides the OK slot (the TimerResult
convention — the wait's only `.Err` is `.Pending`). `WaitConditionOptions` carries the
`cancellation_token`. Their second surface is `wait_condition_with_options` — there is NO
`wait_condition_with_timeout` in the current sdk-rust.

### The leg

`packages/sdk/cancel_wf_live_tests.blood::live: workflow_cancellation_propagates_to_operations —
every in-flight operation cancels together`. The parent run: 30s timer → activity → local
activity → child start → `cancelled()?` → `signal_child` + external signal (each catching the
cancelled-before-sent error) → `await_child_result` (catching `.Cancelled`) → `wait_condition`
(catching `.Cancelled`, asserting the reason "propagate") → terminal `.Err(.Cancelled { details })`
carrying the caught activity details. Child run: `cancelled()?` then `.Err(WorkflowYield.cancelled())`.
Cancel BEFORE the worker starts (the family's dated divergence); `run_until_completions(worker, 2)`;
`enable_local_activities = true`. **20/20 consecutive targeted runs green.** The run ends
CANCELLED carrying the activity's `ACTIVITY_ID_NOT_STARTED`; the history carries
`WorkflowExecutionCancelRequested` + `WorkflowExecutionCanceled` + the activity's
`ActivityTaskCancelRequested`/`ActivityTaskCanceled` + the child's `ChildWorkflowExecutionCanceled`.

### Divergences (dated 2027-01-02)

- **wait_condition's park is the replay-from-the-top re-execution, not a waker registry.** Their
  `condition_wakers` (`Vec<Waker>`) is drained by `wake_condition_waiters` (from `state_mut` +
  the last signal handler's `HandlerExecutionGuard::drop`). The port has NO analogue — a stored
  `fn` cannot capture a waker and the context is not structurally `Clone` (the Rng/Atomic fields).
  The re-execution IS the park: every activation re-runs the workflow function, which calls
  `wait_condition` again, re-evaluating the predicate against freshly copied-in state (the delivery
  records ARE the state change — the stage-2a divergence's SET slot). The cancellation leg reads
  the run's cancellation state on the root path, the token's PULL chain on the custom path.
- **The predicate is a plain stored `fn(WorkflowContext) -> bool`, not a capturing closure.**
  Their `impl FnMut(&W) -> bool` reads the workflow struct; the port's predicate reads the
  context's records. The `fn`-not-Shareable cost: a parameterised predicate is a dedicated fn
  (`wait_condition_tests.blood`'s `wc_never` / `wc_always` / `wc_saw_delivery`). Their poll order
  (predicate FIRST, then cancellation) is preserved.
- **Their `tokio::join!` over five futures is the port's SEQUENTIAL body.** Their `join!` polls
  five futures (timer, activity, LA, `child_and_signals`, condition) concurrently. The port's
  replay-from-the-top re-executes every call site; the idempotent `issued_ops` + the resolution
  records make each call site re-evaluated identically each activation, and the first unresolved
  `.Err(.Pending)` propagates — the sequential body IS the join. NO `join!` combinator is needed
  at the lang surface: std's `std.tasks.all_n` / `Task.join` / `race` + the repo's `race_poll_arms`
  (`packages/sdk/worker.blood`) are the FORK model (they need a Tasks service) — the worker poll
  loop's side, not the pure workflow function's.
- **The local activity's cancellation is asserted IN-RUN.** Their
  `local_activity_result.unwrap_err().as_cancelled().is_some()`; the port's
  `.Err(.Cancelled { .. }) => ()` catch IS the assertion. The LA is a same-run task: scheduled +
  cancelled in one completion, the LA machine rips it from the request queue and resolves it with
  the empty cancel ("Activity cancelled" — `la_empty_cancel`); its only server footprint is a
  `MarkerRecorded`. (The remote ACTIVITY gets the `ActivityTaskCancelRequested`/`ActivityTaskCanceled`
  events + the `ACTIVITY_ID_NOT_STARTED` carrier — the family's leg-4 precedent.)
- **The timer COLLAPSES (cancel-before-send); the child DEFERS + cancels through the `.Ok` path.**
  The run's cancellation reaches the timer on the ISSUE side → the timer machine's
  `(StartCommandCreated, .Cancel)` sets `cancelled_before_sent` and DROPS the `StartTimer` → the
  timer leaves NO server event; its cancellation is asserted through the parent's
  `TimerResult::Cancelled` (their actual assertion). Their topology starts the timer first
  (TimerStarted + TimerCanceled). The CHILD is the mirror case: the run's cancellation DEFERS the
  child's cancel (`from_run_cancellation` — the `StartChildWorkflowExecution` must reach the server
  and confirm, or the child machine collapses at `StartCommandCreated` and the child never runs);
  the cancel then rides the `.Ok(handle)` re-execution (the pull analogue of their token-push
  `CancellableID::ChildWorkflow`), so the child starts AND is cancelled
  (`ChildWorkflowExecutionCanceled`). The asymmetry is the LA backoff timer: it is root-inheriting
  and MUST cancel immediately (the `.Cancelled` resolution folds the LA) — deferring it broke
  `local_activity_token_cancels_the_backoff_timer` — so the timer keeps the immediate cancel while
  the child (no such collision) defers.
## The `temporalio-common` surface — classified, ported, and ledgered (2027-01-02, branch `feat/common-surface`)

The `temporalio-common` crate's public-surface coverage read **14 of 89 types (15.7 %)** — the
lowest of the five crates, and the first number a reviewer sees after the headline in
docs/API-AUDIT.md. A low number can be honest (a crate whose surface is mostly
typed-search-attribute and telemetry plumbing that rides other deferrals) or it can be
neglect. "May be right" is not an answer, so this section answers it: **every one of the 89
names is classified**, the cheap majority is ported, and the rest has a counted reason.

The classification is by BUCKET, and the buckets are about *why* a name is not ported, not
about how hard it was:

| bucket | meaning | count |
|---|---|---:|
| **(a) ported** | ported faithfully in this lane; the names, the defaults and the error types are upstream's | **68** |
| **(b) blocked on a Blood collection** | Blood has no type for what the name holds; the port needs one added | **0** |
| **(c) rides a standing deferral** | the name is part of a surface this repo has already deferred as a whole (telemetry/OTel export, the Core→Lang metric buffer) | **10** |
| **(d) not applicable to Blood** | Blood cannot express the name's SHAPE — a trait object, an associated type, a generic type alias over a trait object, a `OnceLock` cell | **11** |

68 + 0 + 10 + 11 = **89** — the denominator the tool measures, unchanged.

Bucket (a) is 68, not 41: the first pass of this lane ported 41 upstream names under their
own names, and nine more became countable when the measurement learned that a Blood
`service` is a public TYPE (the `OURS_TYPE_RE` change below) and the tool's `LOGGED_RENAMES`
recorded the `service` / `layer` renames. The nine are: `AsyncPayloadVisitor`,
`EncodeVisitor`, `DecodeVisitor`, `CoreLogConsumer`, `CoreLogBufferedConsumer`,
`CoreLogStreamConsumer`, `CounterBase`, `GaugeBase`, `GaugeF64Base`, `HistogramBase`,
`HistogramF64Base`, `HistogramDurationBase`, `UpDownCounterBase` — thirteen names, of which
four (`AsyncPayloadVisitor`, `EncodeVisitor`, `DecodeVisitor`, `CoreLogConsumer`) are the
trait-to-service renames and nine are the `*Base`-trait-to-`*Backend`-service renames.
41 + 13 = 54 names ported under new names, plus the 14 the crate already had = **68**.

### The ported families (bucket a) — 41 names ported under their own names

Seven commits, each one family, each with offline legs named from upstream's own tests.

| family | upstream | ported names | legs |
|---|---|---|---:|
| worker configuration | `crates/common/src/worker.rs` + `crates/common-wasm/src/worker.rs` | `VersioningBehavior`, `WorkerTaskTypes`, `WorkerDeploymentVersion`, `WorkerDeploymentOptions` | 13 |
| telemetry configuration | `crates/common/src/telemetry.rs` | `TelemetryOptions`, `TelemetryInstance`, `TaskQueueLabelStrategy`, `Logger`, `LoggerFormat`, `MetricTemporality`, `OtlpProtocol`, `HistogramAggregation`, `Base2ExponentialHistogramOptions`, `HistogramBucketOverrides`, `OtelCollectorOptions`, `PrometheusExporterOptions`, `CoreLog` | 23 |
| payload visitor | `crates/common/src/payload_visitor.rs` | `PayloadField`, `PayloadFieldData`, `PayloadVisitable`, `PayloadFieldCollectable` | 15 |
| state machine | `crates/common/src/fsm_trait.rs` | `MachineError`, `TransitionResult` | 7 |
| metrics values | `crates/common/src/telemetry/metrics.rs` + `.../metrics/core.rs` | `MetricParameters`, `MetricValue`, `MetricKeyValue`, `NewAttributes`, `MetricAttributes`, `OrderedPromLabelSet`, `MetricKind`, `MetricUpdateVal` | 18 |
| log export + external storage | `crates/common/src/telemetry/log_export.rs` + `crates/common/src/external_storage/mod.rs` | `CoreLogBuffer`, `StorageOperationMetrics`, `StoreTarget` | 13 |
| metric instruments | `crates/common/src/telemetry/metrics.rs` | `Counter`, `Gauge`, `GaugeF64`, `Histogram`, `HistogramF64`, `HistogramDuration`, `UpDownCounter`, `TemporalMeter`, `HeartbeatMetric`, `NoOpCoreMeter`, `NoOpInstrument` | 12 |

> **Corrected 2027-01-02 (`feat/name-audit`).** The payload-visitor cell lists
> `PayloadVisitable` and `PayloadFieldCollectable` among the ported names. Those two
> stay `deferred` in §"The ledger — every remaining name (21 of 89)". The free
> functions in `packages/common/payload_visitor.blood` (`encode_payloads` at `:145`,
> `visit_fields` at `:223`) do not walk a message — upstream's defining methods are
> `visit_payloads_mut` (`crates/common/src/payload_visitor.rs:44`) and
> `collect_payload_fields` (`:81`), and neither exists here. Booking the free
> functions as the traits was tried and rejected (the `ActivityExecutionInfoLike`
> rule: a trait whose shape is not expressible stays `deferred` even when a related
> method exists). The 41/68 arithmetic above is the tool's, not this cell's.

### Divergences (dated 2027-01-02)

1. **Blood has no trait objects.** Upstream's telemetry and payload-visitor surface is built
   over `Arc<dyn …>`: `AsyncPayloadVisitor`, `CoreLogConsumer`, `CoreMeter`,
   `MetricAttributable`, the `*Base` instrument traits, `CustomMetricAttributes`. Blood's
   compiler says it outright: *"Blood has no trait objects yet: use a closed `enum` with one
   variant per case, a generic parameter `<T: Trait>` (monomorphized, no vtable), or a
   `service` with one `layer` per implementation."* This port uses the **`service`** — the
   third option — everywhere a trait object was the mechanism:
   `PayloadVisitor` (with the `Encode` / `Decode` layers), `CoreLogConsumer` (with the
   `Buffered` / `Stream` layers), and one `*Backend` service per instrument
   (`CounterBackend`, `HistogramBackend`, `GaugeBackend`, …) with a `NoOp` layer each.
   A Blood `service` is an AMBIENT effect and cannot be stored in a struct field, so a
   service-valued backend travels with the CALL (`needs { CounterBackend }`) rather than
   with the instrument. That is the divergence, and it is a language fact, not a choice.
2. **Blood has no associated types.** Upstream's `StateMachine` trait has six
   (`Error`, `State`, `SharedState`, `Event`, `Command`, plus the `Sized` bound). Blood's
   traits have none — the compiler says *"syntax_error: expected `fn`, found `type`"* — so
   the TRAIT is not portable. Its two DATA types (`MachineError`, `TransitionResult`) are.
   `packages/core` already hand-rolls the FSM (upstream's `fsm!` proc-macro is decomposed
   there into flat `(state, event)` matches), so nothing in the port needs the trait.
3. **Blood has no builders.** Upstream's `bon::Builder` shapes become explicit
   constructors, one argument per upstream field, with upstream's defaults reproduced as
   explicit values.
4. **`OnceLock` and `BTreeMap`.** Upstream's `LazyBoundMetric` caches the bound instrument
   in a `OnceLock` (Blood has none — the CACHE is deferred, the RECORDING semantics are
   not). Upstream's `OrderedPromLabelSet` keeps its labels in a `BTreeMap` (SORTED);
   Blood has no sorted-map type and `std.OrderedMap` keeps INSERTION order, so
   `keys_ordered` returns insertion order. Upstream's dash-to-underscore key rule IS
   ported, because it is about the key's spelling, not the map's ordering.
5. **`Arc<AtomicU64>` → `Shared<Atomic<u64>>`.** Upstream's `HeartbeatMetric` is a shared
   atomic counter; this port uses Blood's `std.sync.Shared<std.sync.Atomic<u64>>` with
   `fetch_add` / `load` — the exact analogue, so a clone points at the same counter.
6. **Ring buffer → bounded channel.** Upstream's `CoreLogBufferedConsumer` is backed by a
   `HeapRb` ring buffer that drops the OLDEST log when full; Blood's bounded channel drops
   the NEWEST. The drain ORDER (oldest first) is preserved.
7. **`Instant` pair → a duration.** Upstream's `StorageOperationMetrics` holds two
   `Instant`s; Blood's clock readings are absolute timestamps, so this port holds the
   DURATION the passes spanned. Upstream's merge rule — "from the earliest pass's start to
   the latest pass's end" — is preserved.
8. **`Url` / `SocketAddr` → `str`.** Upstream's `OtelCollectorOptions::url` is a `url::Url`
   and `PrometheusExporterOptions::socket_addr` is a `std::net::SocketAddr`; this port
   keeps both as `str`, because the only consumer of either is an exporter this port does
   not have.
9. **`build_id_from_current_exe` is NOT ported.** Upstream CRC32s the running executable's
   bytes. Blood's digest is not CRC32, so the build ID would DIFFER from the Rust SDK's for
   the same binary — worse than no build ID at all. Deferred with a reason, not silently
   dropped.
10. **The generated `PayloadVisitable` impls are NOT ported.** Upstream's `build.rs`
    generates a `PayloadVisitable` / `PayloadFieldCollectable` impl for every proto message
    that holds payloads. Blood has no proc macros, so the per-message walker cannot exist;
    the two traits' ROLES are ported as free functions over the payload-bearing shapes this
    port reaches.
11. **A Blood `service` is a public TYPE — the measurement now counts it.** The audit
    tool's `OURS_TYPE_RE` matched `pub struct|enum|trait|type|union` and did NOT match
    `pub shareable service`. A service IS a public type (the compiler names it as the
    substitute for a trait object), so the regex now matches it too. The change is recorded
    here, in the tool's source, and it moves the "ours" column of every package — the
    number a reviewer reads beside the coverage number. The upstream denominator and the
    method are UNCHANGED: `tools/api-audit-count.py --self-test` still reproduces PR #85's
    published upstream figures exactly.

### The ledger — every remaining name (21 of 89)

Each row names the remaining upstream type and says why it is not ported. A cell that
starts with `deferred` names the thing this repo would have to build first; a cell that
starts with `deferred — n/a:` says why BLOOD cannot express the shape (not merely that we
did not).

| upstream name | status |
|---|---|
| `CoreMeter` | deferred — blocked on the OpenTelemetry / Prometheus exporter wiring (Blood's `otel` and `metrics` packages exist in the catalog but are not wired into `packages/common`) |
| `CoreOtelMeter` | deferred — n/a: upstream's struct holds an `opentelemetry::Meter` and an `SdkMeterProvider`, both types from a third-party crate this port does not depend on |
| `CorePrometheusMeter` | deferred — n/a: upstream's struct holds a `prometheus::Registry`, a type from a third-party crate this port does not depend on |
| `CoreTelemetry` | deferred — blocked on the Core→Lang log bridge (upstream's trait method is `fetch_buffered_logs(&self) -> Vec<CoreLog>`; the `CoreLog` value is ported, the `&self`-receiver trait is not) |
| `CustomMetricAttributes` | deferred — n/a: upstream's trait method is `fn as_any(self: Arc<Self>) -> Arc<dyn Any + Send + Sync>` — a trait object plus a downcast, neither of which Blood has |
| `MetricAttributable` | deferred — n/a: upstream's trait is GENERIC over the base instrument (`trait MetricAttributable<Base>`) and its method returns `Result<Base, Box<dyn std::error::Error>>` — a trait-object error. Blood traits cannot be generic over the implementing type in that way, and have no erased error type |
| `MetricCallBufferer` | deferred — n/a: upstream's trait is generic over the instrument reference (`trait MetricCallBufferer<I: BufferInstrumentRef>`) and its `retrieve` returns `Vec<MetricEvent<I>>` — an enum generic over a trait-object-backed type |
| `MetricEvent` | deferred — n/a: upstream's enum is generic over `I: BufferInstrumentRef`, and its `Create` / `Update` variants carry `LazyBufferInstrument<I>` and `BufferAttributes` — the two type aliases over a `OnceLock` cell and a trait object |
| `BufferAttributes` | deferred — n/a: upstream is `type BufferAttributes = LazyRef<Arc<dyn CustomMetricAttributes + 'static>>` — a type alias over a TRAIT OBJECT. Blood has no trait objects and no type aliases over them |
| `BufferInstrumentRef` | deferred — n/a: upstream's marker trait exists only to be the generic parameter of `MetricEvent<I>` and `MetricCallBufferer<I>`; Blood's `service` mechanism needs no such marker |
| `LazyBufferInstrument` | deferred — n/a: upstream is `type LazyBufferInstrument<T> = LazyRef<T>` — a type alias over a `OnceLock`-backed cell, and Blood has no `OnceLock` |
| `LazyRef` | deferred — n/a: upstream's `LazyRef<T>` wraps an `Arc<LazyRefInner<T>>` whose inner holds a `OnceLock<T>` and an `AtomicBool`; `get` PANICS if `set` was not called first. The "hole you must fill before use" contract IS the type, and Blood has no primitive to build it on |
| `CounterImpl` | deferred — n/a: upstream is `type CounterImpl = LazyBoundMetric<Arc<dyn MetricAttributable<Box<dyn CounterBase>> + Send + Sync>, Arc<dyn CounterBase>>` — a type alias over trait objects |
| `GaugeImpl` | deferred — n/a: upstream is a type alias over trait objects (`LazyBoundMetric<Arc<dyn MetricAttributable<…>>, Arc<dyn GaugeBase>>`) |
| `HistogramDurationImpl` | deferred — n/a: upstream is a type alias over trait objects (`LazyBoundMetric<Arc<dyn MetricAttributable<…>>, Arc<dyn HistogramDurationBase>>`) |
| `UpDownCounterImpl` | deferred — n/a: upstream is a type alias over trait objects (`LazyBoundMetric<Arc<dyn MetricAttributable<…>>, Arc<dyn UpDownCounterBase>>`) |
| `LazyBoundMetric` | deferred — n/a: upstream's `LazyBoundMetric<T, B>` caches a `B` in a `OnceLock` and is generic over TWO types, one of which upstream is a trait object. Blood has no `OnceLock` and no trait objects; the caching half is not portable |
| `PayloadVisitable` | deferred — n/a: upstream's trait method is async and takes a `&'a mut (dyn AsyncPayloadVisitor + Send)` TRAIT OBJECT, and upstream's impls for every proto message come from a `build.rs` proc-macro. Blood has no trait objects, no async trait methods and no proc macros |
| `PayloadFieldCollectable` | deferred — n/a: upstream's trait method takes `&'a mut self` and `&'a mut Vec<PayloadField<'a>>` — it hands out borrows of its own fields with the visitor's lifetime — and its impls are generated by upstream's `build.rs`. Blood has no proc macros and no self-borrowing trait methods |
| `StateMachine` | deferred — n/a: Blood's traits have NO ASSOCIATED TYPES (the compiler: *"syntax_error: expected `fn`, found `type`"*), and upstream's trait has six (`Error`, `State`, `SharedState`, `Event`, `Command`, plus `Sized`). A Blood trait cannot parameterize its own state, event and command types. Its two DATA types (`MachineError`, `TransitionResult`) ARE ported |
| `StartedPromServer` | deferred — n/a: upstream's struct holds an `Arc<CorePrometheusMeter>`, a `std::net::SocketAddr` and a `tokio::task::AbortHandle`. Blood has no `AbortHandle` and no `SocketAddr` value type this port can name without an FFI dependency |

### What the number is now

`tools/api-audit-count.py` measures **68 of 89 = 76.4 %** for `temporalio-common`, up from
**14 of 89 = 15.7 %**. The whole-repo total moves **30.3 % → 42.5 %** (137 → 192 of their
452). `temporalio-common-wasm` moves **23 → 24 of 99** on its own account: upstream's
`common-wasm` also declares `WorkerDeploymentVersion`, which this lane ported.

The 21 names the tool still counts as deferred are the (c) and (d) buckets above. **Thirteen
of the 41 names this lane ported are counted under their UPSTREAM names** because they were
ported as Blood `service`s (`PayloadVisitor`, `CoreLogConsumer`, the `*Backend` services);
the tool's `LOGGED_RENAMES` map records each of those renames, so the measurement counts
them as ported rather than as gaps — the same treatment upstream's
`UntypedWorkflowHandle` → `WorkflowHandle` rename already gets.

## The heartbeat hang is the permit wait, not `bump_stream` (2027-01-02, branch `feat/bump-stream`)

PR #114's residual hypothesis — their stream extracts continuously because a 10 ms waker drives
`bump_stream` (`workflow/mod.rs:815-823`), and the port's no-op leaves a follow-up WFT waiting
for a poll — is **falsified**. That loop lives only inside `Workflows::shutdown`, to keep the
processing thread's stream polled while it joins. `BumpStream` itself yields nothing
(`workflow_stream.rs:172-176`). Live extraction is the background `workflow-processing` thread
(`workflow/mod.rs:222-277`), not the waker.

Traced `worker_heartbeat_failure_metrics` in isolation (accumulated dev server, not restarted).
The follow-up WFT is extracted and returned: `reused=true`, `job0=resolve`, `last_processed=9`.
The test sees `s8_has_resolve`, completes with `Failed`, and `RespondWorkflowTaskFailed` returns.
The timeout is after that, inside `Worker.shutdown`, past a successful `ShutdownWorker`. stderr
on timeout is printed twice with identical `wall_ns` values — the "re-instantiation cycle
`0/3 → 9`" in the #114 note is that duplicate, not a second activation.

**The bug.** `Worker.shutdown`'s permit wait (`packages/core/worker.blood`) never incremented
`spins`, so "don't totally hang" was an infinite 10 ms sleep whenever a poller still held a slot.
A long poll in flight at shutdown (or a retried WFT sitting in the poll buffer) made `all_done`
false, and the test died at the runner timeout before `live_stop_pollers` could join.

**What shipped.**

- The wait increments `spins` and stays bounded at `SHUTDOWN_PERMIT_WAIT_MS` (5 s). The bound is
  theirs, not ours: `worker/mod.rs:1241-1244` wraps `all_done()` in
  `tokio::time::timeout(Duration::from_secs(5), all_done)` under the very comment this port
  quotes ("don't totally hang real-world shutdown"), and their `AllPermitsTracker::all_done`
  (`worker/mod.rs:601-605`) is itself unbounded — the 5 s lives in the wrapper. Verified at the
  gate 2027-01-02, so the two waits agree by value and by construction, not by coincidence.
- Ordering is satisfied by construction rather than by a wait: they `spawn` the RPC in
  `initiate_shutdown` and then **await its handle before draining permits**, because "otherwise
  graceful poll shutdown deadlocks" (`worker/mod.rs:1212-1216`). This port sends it synchronously
  inside `initiate_shutdown` (a divergence banked when the shutdown path was ported), so the RPC
  has necessarily completed before the permit wait begins.

- During that wait, `ShutdownWorker` is re-issued at 200 ms, 1 s, and 3 s. Blood cannot cancel an
  in-flight gRPC long poll (measured 2026-12-31), so a poll that starts after the first RPC would
  otherwise sit until the server's 60 s poll timeout and the join would hang. Their 10 ms waker
  drives a cancellable stream; this re-issue is the stand-in that actually unblocks our poller.
  Dated divergence, not a behavior change on the happy path (the first RPC still goes out once
  from `initiate_shutdown`; the extras fire only while a slot is still held).
- `bump_stream` stays a no-op. A pending `next_workflow_activation` blocks on the poll-buffer
  channel, which the poller closes on exit. There is no activation-stream waker to push.

**Proof.** `worker_heartbeat_failure_metrics` 20/20 consecutive after the fix (baseline 4–5/20).
PR #114's four query legs + the interaction leg, 10× each, all green, topology unchanged (this
commit does not touch the poll/extraction path): `a_cached_run_takes_the_next_task_after_a_legacy_query_fails_to_catch_up`,
`query_replay_with_continue_as_new_doesnt_reply_empty_command`,
`legacy_query_combined_with_timer_fire_repro`,
`a_buffered_query_after_a_converted_machine_error_is_a_new_activation_not_a_second_pass` (offline,
10/10), and live `queries_handled_before_next_wft` (10/10). Cacheless full live suite
(`TEMPORAL_LIVE=1 blood test`, `BLOOD_NO_VERDICT_CACHE=1`, accumulated server) **0 failures
twice**: `status.sh --check` measured live and matched README (1162 passed / 9 skipped), and a
second explicit run was picked 1171 / passed 1162 / failed 0 / skipped 9. Offline measurement
in the same `--check` matched README's 1074 passed / 97 skipped. That is the fleet acceptance
bar, met on this server for these two runs — not a claim it cannot flake again under load.

## `[TMPRL1100]` is the `Nondeterminism` Display, not a blanket prefix (2027-01-02, `feat/core-seams`)

Their `WFMachinesError` (`crates/sdk-core/src/worker/workflow/mod.rs`) is `thiserror`:

- `Nondeterminism(String)` displays as `[TMPRL1100] Nondeterminism error: {0}`
- `Fatal(String)` displays as `Fatal error in workflow machines: {0}` — no code

`as_failure` and every `{err}` format use that Display. The port's `wm_error_message`
(`packages/core/workflow_machines.blood`) was returning the raw payload. Only the
`Nondeterminism` arm now carries `[TMPRL1100]`. `Fatal` gets its own prefix and no code.
Other TMPRL codes (`1103` payload limits, `1104` WFT duration, `1105`/`1106` external
storage) are not this enum and were not touched.

**Assertions this moved.** One exact equality on a formatted machine failure:
`qx_query_failure_because_nondeterminism_legacy` (`core_queries_tests.blood`) now expects
`[TMPRL1100] Nondeterminism error: No command scheduled for event`. Machine-level tests that
match `.Nondeterminism { message }` (the payload, e.g. `update_machine_handle_command_and_event`)
are unchanged. `workflow_replayer_returns_every_outcome_in_order` maps the eviction *reason*
onto typed `WorkflowReplayFailure.Nondeterminism` (`rd_replay_failure`); it does not parse
the string, and its asserts are `{ .. }`, so the prefix does not change the typed outcome.

**The leg.** `queries_tests.rs::fail_legacy_query` (`with_nde: true`) is
`live integ: fail_legacy_query (with_nde) — an unmatched timer fails the legacy query with TMPRL1100`.
The closed run's replay completion issues `StartTimer` seq 1 / 1ms (their
`start_timer_cmd(1, Duration::from_millis(1))`). The machines raise
`Nondeterminism("Timer machine does not handle this event")`; the task still holds the
legacy query, so the failure is the query RPC, not `FailWorkflowExecution`. The caller sees
`[TMPRL1100] Nondeterminism error: Timer machine does not handle this event`. 20/20
consecutive targeted live runs. The set is still not consulted — their convert requires
`kind == Task`.

## `deployment_version_for_current_task` — strategy landed, live leg narrowed (2027-01-02, `feat/deployment-based`)

The hard-code is gone. `wm_get_wf_activation` reports `current_wft_deployment_info`
while replaying (a query-only activation is always replaying) and this worker's
`computed_deployment_version()` when live. `WorkerVersioningStrategy.WorkerDeploymentBased`
is the variant; `WorkerOptions.deployment_options` maps to it; poll and completion
send `deployment_options` (`WorkerClientBag::deployment_options`, `Some` only for
that arm). History's `WorkflowTaskCompleted` fields are applied in
`wm_apply_wft_complete_data` (their `apply_wft_complete_data!`). `LegacyBuildIdBased`
is still absent.

`deployment_version_correct_in_wf_info` did not land. Measured on dev server 1.33
(`temporal version 1.11.0 (Server 1.33.0)`): the completion sent
`deployment_options` `deployment-1` / `1.0`, and the next task's
`WorkflowTaskCompleted` carried `worker_deployment_name=deployment-1` and nothing
else — `deployment_version` none, `worker_version` none, `binary_checksum` empty,
deprecated `deployment` none. Their apply reads those fields
(`workflow_machines.rs` `apply_wft_complete_data`). The replaying query then
reports an empty build id. That is the server, not a missing port symbol.
**Reclassification, not a landing.**

There is no `use_worker_deployment_version_for_sticky_query` and no
`worker_versioning_info` on `PollWorkflowTaskQueueRequest`. The poll field is
`deployment_options` (`request_response.proto` field 6; `binary_checksum` and
`worker_version_capabilities` are deprecated aliases). Sticky-query version is
the replay path: `all_query` forces `is_replaying`, so the activation uses
`current_wft_deployment_info` (`workflow_machines.rs` `get_wf_activation`).
`WorkflowInfo` has no `versioning_intent`; lang reads the activation field via
`current_deployment_version` (`workflow_context.rs`). Pinned vs auto-upgrade is
`VersioningBehavior` on `WorkerDeploymentOptions.default_versioning_behavior`,
not a `WorkflowInfo` field. `packages/workflow` was not touched.

## Deferred-leg sweep after the prefix (2027-01-02, `feat/core-seams`)

Re-checked the 19 counted deferred leg rows. One landed (the prefix commit).
One counted cell was stale and is restated `different` — the test already
existed. The other 17 are still blocked; the symbol is what is missing now.

| their leg | verdict |
|---|---|
| `queries_tests.rs::fail_legacy_query` (`with_nde: true`) | **landed** — `live integ: fail_legacy_query (with_nde)` |
| `both_normal_and_sticky_pollers_poll_concurrently` | **dissolved** as a deferral — `gap_sticky_poll_tests.blood` already says `different` (one task per queue). Counted cell restated |
| `wft_poller.rs` `target_change_wakes_balancer`, `small_cache_does_not_starve_nonsticky_poller` | still blocked — no such test; `StickyPollerShared`'s async `watch` is not ported |
| `cancel_nexus_operation_command_is_annotated` | still blocked — no Nexus machine (`NEXUS_*_TRANSITIONS` absent) |
| `tuner_holder_options_nexus_resource_based` | still blocked — `TunerError.ResourceBasedNotImplemented` (`ResourceBasedSlotSupplier` absent; no sysinfo) |
| `tuner_holder_options_nexus_custom` | still blocked — no trait objects (`Arc<dyn SlotSupplier>`) |
| `tuner_holder_options_all_slot_types` | still blocked — `ResourceBasedSlotSupplier` |
| `schedule_updates_do_not_store_a_retained_action_again` | still blocked — `experimental` external storage (not in `packages/client/schedule_tests.blood`) |
| `schedule_update_stores_a_replacement_action` | still blocked — same `experimental` external-storage surface |
| `child_versioning_overrides_map_to_command` | still blocked — `VersioningOverride` is not ported (`ChildWorkflowOptions.versioning_override` absent). `WorkerDeploymentVersion` existing does not supply the override enum; `packages/workflow` owns the field |
| `heartbeat_reports_auto_enroll_after_worker_starts` | still blocked — in-memory poller meter. `activity_poller_info` is filled only from an attached snapshot, not auto-enroll |
| `worker_command_cancel_activity` | still blocked — nexus command poller; `WorkerConfig.validate` still fails `enable_nexus` |
| `docker_worker_heartbeat_basic` | still blocked — heartbeat does not collect `PluginInfo` / `StorageDriverInfo`; no docker OTEL exporter (the live test still skips) |
| `worker_heartbeat_without_exporter` | still blocked — `PluginInfo` / `StorageDriverInfo` not collected |
| `docker_worker_heartbeat_tuner` | still blocked — `ResourceBasedSlotSupplier` |
| `worker_heartbeat_reports_storage_driver_types` | still blocked — `WorkerConfig.storage_drivers` absent (`worker.blood` deferred-config list) |
| `wft_timeout_doesnt_create_unsolvable_autocomplete` | still blocked — remote-activity WFT-timeout heartbeat. `la_heartbeat_deadline_ns` is the local-activity hold |
| `slow_completes_with_small_cache` | still blocked — `WorkerInterceptor.on_workflow_activation_completion` (no trait object; the leg's observable is the sleep) |
| `deployment_version_correct_in_wf_info` | still blocked — **reclassification, not a landing**: server 1.33 does not write the build id their `apply_wft_complete_data` reads (section above). The strategy itself landed |
## `cancel_during_timer` re-done — the `wait_condition` park (2027-01-02, branch `feat/cancel-during-timer`)

PR #119's own report flagged the row: `cancel_during_timer` (the dated divergence at :6524) was
re-doable the sprint after the `wait_condition` seam landed — "their `CancelledWf` waits on a
condition, so the 60 s-timer stand-in could become a `wait_condition` park." The lane that landed
the seam re-does it. **LANDED: the live leg AND the offline drive twin now park on the real seam;
the verdicts do not move (matched / different); the counts do not move (no test added, none
dropped — the tests' BODIES changed).**

### Their leg vs. our stand-in

Their `cancel_during_timer` (`cancel_wf.rs:103`) runs `CancelledWf`, whose ONLY operation is the
`ctx.wait_condition(|_| false).await` park — an external cancel (reason "Dieee") resolves the wait
with the cancellation error (`expect_err("condition wait should inherit workflow cancellation")`),
the run asserts the reason INSIDE the workflow (`assert_eq!(err.reason(), Some("Dieee"))`) and ends
`Err(err.into())` — a Cancellation termination with NO details. The leg's name is historical: there
is NO timer in the workflow (the 500 ms `tokio::sleep` is the test's canceller, not the workflow's
work). The test then asserts the SERVER-side status via `describe()`.

Our stand-in held a 60 s timer so the cancel "truly lands during outstanding work" (the leg's
name) — but under the family's cancel-before-worker-start ordering that timer COLLAPSED at issue
time (`cancelled_before_sent`, no server event). What the stand-in did NOT prove that their leg
proves:

* that the `wait_condition` park resolves under the run's cancellation — leg 5
  (`workflow_cancellation_propagates_to_operations`) proved it as the FIFTH operation of the
  five-operation topology, where the run's TERMINAL carrier is the activity's details;
* that the condition's cancellation ALONE terminates the run (their `Err(err.into())` fold) — no
  port leg proved it;
* the faithful `CancelledWf` topology (the timer was an invented operation their workflow never
  had).

What the stand-in DID cover — the reason asserted inside the run, the CANCELLED-with-no-details
termination, the history events, the describe status — all still ride after the re-do.

### What landed

1. **The live leg's workflow under test is REWRITTEN**
   (`packages/sdk/cancel_wf_live_tests.blood`): `cancel_during_timer_wf_run` parks on
   `WorkflowContext.wait_condition(ctx, cancel_during_timer_never)` — a dedicated predicate fn,
   the `fn`-not-Shareable cost (the PR #119 divergence); the `.Cancelled { reason }` leg asserts
   "Dieee" inside the run and yields `.Err(.Cancelled)` with NO details (their `Err(err.into())`);
   the 60 s timer + the `cancelled_timers`/`issued_ops` plumbing retire (the terminal
   `CancelWorkflowExecution` is the DRIVE's fold — the PR #102 precedent, the
   `cancelled_with_details_wf_erased` shape). The test body's assertions are UNCHANGED:
   `get_result` Cancelled with no details; `WorkflowExecutionCancelRequested` +
   `WorkflowExecutionCanceled` in history; describe status Canceled. **20/20 consecutive targeted
   live runs green** (`TEMPORAL_LIVE=1 blood test -k "cancel_during_timer"`, picked=1 each run).
   Verdict: **matched** (unchanged — the re-do makes the row FAITHFUL, not different).
2. **The offline drive twin is REWRITTEN** (`packages/sdk/update_cancel_patch_tests.blood`):
   `cancelled_wf_run` (the drive-level `CancelledWf`) parks on `wait_condition` instead of the
   hand-rolled `if !ctx.cancelled` park + the `ctx.cancel_reason` read — the reason now rides the
   wait's cancellation leg (their `token.reason()`), not a hand-rolled state read. This is where
   the park-then-wake ACROSS ACTIVATIONS is exercised: the init activation PARKS (the test asserts
   `!first.finished`), the `CancelWorkflow` job's activation re-executes the run and resolves.
   Stage-2d row 6's verdict (**different** — the layer: the server-side `Canceled` status has no
   OFFLINE oracle; the RE-HOMED live leg asserts it) stands. The row's note is RESTATED (its
   "the failure carries the reason" claim was stale since the PR #102 `.Cancelled` fold). **A
   landing of the test body with the verdict held — labeled a RECLASSIFICATION-adjacent landing,
   per the #117 lesson.**

### Divergences (dated 2027-01-02)

- **The wait resolves on the FIRST execution (the cancel-before-send collapse).** The port cancels
  before the worker starts (the family's standing divergence), so the `CancelWorkflow` job is
  already in history at the run's first execution — `wait_condition`'s cancel leg resolves
  immediately; no activation parks. Their workflow parks ~500 ms before the cancel lands (their
  canceller's `tokio::sleep`; the port's NO-sleeps rule forbids the wall-clock handshake). The
  park-then-wake mechanism is exercised by the OFFLINE drive twin (the init activation parks; the
  cancel-job activation resolves) and by `wait_condition_tests.blood`'s mechanism legs.
- **The reason assert rides inside the run** (the family's standing divergence — unchanged): their
  mini-runner copy read the reason off the `CancelWorkflow` job; the SDK runner's observable is the
  workflow's own — the run asserts `err.reason() == "Dieee"` where their test asserts after the
  await.

### The sibling sweep — the other rows the task named

| row | current symbol | state |
|---|---|---|
| the stickyness family (L0-c sticky queues) | `packages/core/sticky.blood` + the sdk sticky fork; the seven "sticky run vs run-retention" legs (`core_tests_workflow_tasks.blood`) | NOT wait_condition-blocked — their blockers are the concurrent poller pool + the run-retention stand-in (the :2456-2457 + :1779 divergences). Unchanged; nothing for the seam to add. |
| `workflow_cancellation_records_details` | `cancelled_with_details_wf_run` (`cancel_wf_live_tests.blood`) | their shape is `ctx.cancelled().await` — the port matches via `WorkflowContext.cancelled()?`. No timer stand-in; nothing for the seam to add. |
| `detached_token_shields_work_after_workflow_cancellation` | `shielded_cancellation_wf_run` (same file) | their shape is `cancelled().await` + a SHIELDED 10 ms timer — the port matches. The shielded surface is the TIMER's (`TimerOptions.cancellation_token`), not the condition wait's; the condition-wait shield (`wait_condition_with_options`) is pinned by `wait_condition_tests.blood`'s detached-token mechanism leg. |
| stage-2d row 6 (`CancelledWf` → the offline twin) | `a cancel job cancels the run and a waiting function observes it` | RE-DONE this lane — the twin parks on the real seam. **RECLASSIFICATION** (the test body changed; the verdict — different, the layer — did not); the row's note is restated. |
| stage-2d row 7 (`cancel_during_timer` → the offline timer leg) | `a cancelled timer resolves TimerResult.Cancelled with a CancelTimer command` (`cancel_timer_wf`) | UNCHANGED — the offline timer leg still asserts the lang-side `CancelTimer` + the "cancelled" resolution; its verdict (**different** — the layer) stands. Its "no server-side oracle" note is stale SINCE PR #102's re-home: the RE-HOMED live leg now asserts the describe status (recorded in the supersession note under stage 2d's divergences). |
| `jobless_activations_do_not_drive_clock_conditions` (the clock-gated condition) | `wait_condition_tests.blood`'s mechanism legs (the park + re-evaluation leg) | the named upstream leg stays an oracle citation, not a ported row — the mechanism it proves (the predicate re-evaluated across activations) is pinned by the seam's own mechanism legs. |

### Core production

None needed — the park is the runner's EXISTING `.Err(.Pending)` suspension and the terminal
`.Cancelled` yield is the PR #102 drive fold; the Grok lane's TMPRL1100/deployment_version edits
to `workflow_machines.blood` / `workflows.blood` / `machines.blood` are untouched by this leg.

### Arithmetic + proof

- Offline: **1180 passed / 0 failed / 98 skipped** (the full suite — unchanged from baseline; the
  tests' bodies changed, none added: `blood test`).
- Live: **1269 passed / 9 skipped** (the README Status block — `tools/status.sh --check` green,
  "the offline-derived live numbers match the measurement exactly"; the re-done leg is one of the
  1269, re-run 20/20).
- Ledger rows: **61 tables / 632 rows = 611 legs + 21 names — UNCHANGED** (the verdicts do not
  move: matched / different / different hold; `count-parity --check` + `--self-test` green; no
  COUNTS.md canonical line moves, so no `status.sh --write`).
- `machine-compare --check` green (the 1 documented ACTIVITY exception); `build-examples.sh`
  **6/6**; `blood check` clean; `blood lint` **3 = baseline (0 new)**.

## SETTLE POLISH #6 — the typed handler surface behind their proc macros (2027-01-02, branch `feat/typed-handlers`)

The remaining half of POLISH #6 / SUBMISSION §3.1: the `#[workflow]` / `#[signal]` / `#[query]` /
`#[update]` macro registration, deferred by the stage-7 "Proc-macro decision" entry. This lane
decided WHICH deferral it is — cosmetic or substantive — with both trees read, then landed the
substantive pockets.

### The verdict: (i) ergonomic — with three substantive pockets, all landed

**Their macro generates** (`~/Projects/sdk-rust`, READ-ONLY; `crates/macros/src/workflow_definitions.rs`):
`WorkflowDefinition`/`HasWorkflowDefinition` impls (typed `Input`/`Output` + `name()`,
`:654-678`); per-handler `SignalDefinition`/`QueryDefinition`/`UpdateDefinition` + the
`Executable*` impls (`:736-964`); the `WorkflowImplementation` impl whose `definition()` returns
the `WorkflowDefinitionDescriptor { workflow_type, has_init, init_takes_input, signals: Vec<String>,
queries: Vec<String>, updates: Vec<UpdateDefinitionDescriptor{name, has_validator}> }`
(`:1390-1399`); the `decode_*_input` arms (typed payload decode via `from_payloads`) + the
`dispatch_*` arms (name match) (`:1030-1377`); and the compile-time rejections (`:188-254`,
`:295-455`): one-attribute-per-method, exactly one `#[run]`, at most one `#[init]`, init
non-async + returns Self, run async, query non-async + `&self` (the trybuild legs
`workflows_trybuild/{sync_run_fail,async_query_fail,mut_query_fail}.stderr`), the signal/update
receiver rules, and the validator-target existence check. **NOT rejected: duplicate handler
names** — `rg 'duplicate' crates/macros/src` hits only `temporal_transfer`/`nexus_handlers`/
`fsm_impl`; the workflow parse just pushes, and the generated decode/dispatch match arms SHADOW
a duplicate (first wins, `:1095-1099` + `:1120-1123`).

**The port's path produces** (`packages/sdk/workflows.blood`): `RegisteredWorkflow {
workflow_type, run, signals/queries/updates (name + erased fn) }` — the registration data IS the
handler (the stage-2a divergence); `WorkflowDefinitions.register/find/all` +
`WorkflowRegistrationError.DuplicateWorkflowType`; the `json_*` adapters (the typed argument
decode — the generic `In: std.Json` + the decode-failure messages, `:328-473`); and the
name-based dispatch (`find_*_handler` + `dispatch_signals/queries/updates` — the `decode_*_input`
+ `dispatch_*` equivalents). The runtime machinery (Lane 8 stages 1–3) already DOES everything
the generated code does — including their descriptor's one runtime-consumed fact: their
`instance.rs:608-619` reads `definition().updates[].has_validator` at dispatch time; the port's
`dispatch_updates` reads `UpdateHandler.validate` at the same point.

**So the deferral is ERGONOMICS** — the name DERIVATION from the type (their macro derives the
descriptor + dispatch from the impl block; the port hand-writes the literal, the dated decision) —
**with three substantive pockets**, verified missing against both trees and landed:

1. **The descriptor projection** — their `WorkflowDefinitionDescriptor` is a NAMED value with
   consumers (`list_workflows`' wasm export, `workflow/src/lib.rs:155-158`; the registry's
   `workflow_definitions()` iterator, `workflow_registry.rs:174-177`; the replayer's
   `.workflow_definitions().count()` leg, `workflow_replayer_tests.rs:627-635`). The port could
   enumerate (`WorkflowDefinitions.all/len` — the replayer leg pins it) but had NO
   descriptor-shaped value, and `has_validator` was never ENUMERATED. Landed:
   `packages/workflow/runtime_types.blood` (their `runtime/types.rs:31-58`) +
   `RegisteredWorkflow.definition` / `WorkflowDefinitions.descriptors`
   (`packages/sdk/workflows.blood`) + the two projection legs.
2. **The registration guards** — the hand-written-literal hazards their name derivation removes:
   a DUPLICATE handler name (their arms shadow; the port REJECTS — `.DuplicateHandlerName`) and
   an EMPTY handler name (their derivation cannot produce one; the port rejects —
   `.EmptyHandlerName`). `WorkflowDefinitions.register` + the replayer's register path both
   carry the guard (`validate_handler_names`). Landed with a leg per rejection.
3. **The input-carrying query adapter** — their macro generates a `decode_query_input` arm for
   EVERY `#[query]` (input-carrying included: `InteractionWorkflow::get_counter_checked`,
   `client_interactions.rs:69-80`); the port had only `json_query_call0` (no-argument). Landed:
   `json_query_call<In, Out>` + the `test_fallible_query` leg (the `is_fallible` path —
   `workflow_definitions.rs:386-394` + `:827-831`).

The TYPED definitions piece: their `WorkflowDefinition` trait's `Input`/`Output` ASSOCIATED types
have no Blood analogue (Blood traits have no associated types — the names ledger's `StateMachine`
row); the typed check lives in the adapters' generics (`In: std.Json`) + the decode-failure
messages — pinned by the two new decode legs. The names are the descriptor's enumerated lists +
the guards.

### Parity — the SETTLE POLISH #6 legs (their name → ours)

| their test | ours | notes | status |
|---|---|---|---|
| `workflow_replayer_tests.rs::workflow_replayer_applies_plugins`'s `.workflow_definitions().count() == 1` (:627-635) | `replay_tests.blood::workflow_replayer_applies_plugins` (the `WorkflowDefinitions.len(registered) == 1` assertion) | the count leg — ALREADY LANDED (Lane 7); this lane adds the descriptor enumeration beside it | matched |
| `workflow_definitions.rs`'s `definition()` codegen — `WorkflowImplementation::definition()` (:1390-1399) | `registration_tests.blood::a registered workflow projects its handler descriptor` | the projection leg — `RegisteredWorkflow.definition`; the full descriptor (the names, `has_validator` true/false, the FALSE init fields) | matched |
| `workflow/src/lib.rs`'s `list_workflows` (:155-158) + `workflow_registry.rs`'s `workflow_definitions()` (:174-177) | `registration_tests.blood::list_workflows enumerates every registered workflow's descriptor` | the enumeration leg — `WorkflowDefinitions.descriptors`, registration order | matched |
| `client_interactions.rs::test_fallible_query` (:429) | `signal_query_tests.blood::a fallible query answers its failure, then its success after the signal` | the fallible query — the input-carrying `json_query_call` adapter (NEW) + the `.Err(.Failed)` → `QueryResult::Failed` path; their driver is the typed handle (client-side), the port drives the executor; the counter is DERIVED from the deliveries (the stage-2a divergence) | matched |
| `instance.rs`'s `decode_signal_input` Err arm — `start_signal_routine` (:554-594) | `signal_query_tests.blood::a signal payload that is not the handler's type fails the workflow task` | the typed signal decode failure — their `InterceptedFuture::ready(Err)` → `fail_wft`; the port's `json_signal_call` decode → `.Err(.Failed)` → `failed_task` | matched |
| `instance.rs`'s `GuestWorkflowInstance::instantiate` — `from_payloads` Err (:378) | `signal_query_tests.blood::a workflow argument that is not the run's type fails the workflow` | the run-input decode failure — their instantiation-time factory failure; the port's run-internal adapter failure (the replay-from-the-start shape — the instantiation IS the first execution) | different — the layer |
| the macro's name derivation — a DUPLICATE handler name SHADOWS in the decode/dispatch arms (:1095-1099 + :1120-1123; NO rejection exists) | `registration_tests.blood::registering the same handler name twice is an error` | the port REJECTS at registration (`.DuplicateHandlerName` — all three kinds, one leg); their arms accept + shadow | different — the guard |
| the macro's name derivation — an EMPTY handler name CANNOT exist (a method ident is non-empty) | `registration_tests.blood::an empty handler name is rejected at registration` | the port guards the literal hazard (`.EmptyHandlerName`) — the descriptor ENUMERATES these names, so an empty name is a broken spec | different — the guard |

### The ledger — the macro-crate legs not expressible without the macro

**Booked (2027-01-02, `feat/unbooked-legs`).** Six of the rows below are **COUNTED `deferred`
leg rows** in "Parity — the 21 legs the blocker tables never counted" (the macro-crate half).
The reason is the asymmetry Job 2 settles: the roll-up counts 80 deferred *names*, so a deferred
*leg* belongs in it too — and these are upstream test legs, the same unit as the 620+ counted
leg rows. The reason they are deferred is not "no macro" but that each pins a **compile-time**
observable (a `trybuild` compile-fail expectation), which is not a runtime behavior at all.
**The rows below remain the detailed ledger; the booked rows are the roll-up's view of them.**
The `workflows_trybuild/*` rows and the `COVERED` rows are NOT booked — they are either not
upstream test legs (trybuild fixtures) or already `different` at the mechanism layer.

| leg | current symbol | state |
|---|---|---|
| `workflows_trybuild/sync_run_fail` ("#[run] methods must be async") | — | DEFERRED — language-forced: Blood has no async; `RegisteredWorkflow.run` is an erased sync fn. The rejection is vacuous. |
| `workflows_trybuild/async_query_fail` ("#[query] methods must not be async") | — | DEFERRED — same: every ported handler is sync (the stage-2a divergence). |
| `workflows_trybuild/mut_query_fail` ("#[query] must use &self") | — | DEFERRED — no receiver in Blood: handlers are free fns + a context arg; the query's read-only shape is the runner's dropped commands (the stage-2b divergence). |
| `typed_signal_with_start/mismatched_signal_fail` (`<S as SignalDefinition>::Workflow == W::Run`) | — | DEFERRED — Blood traits have NO associated types (the names ledger's `StateMachine` row); the marker struct has no Blood analogue. → **BOOKED** `deferred` |
| `macros/src/lib.rs::workflow_attribute_rejects_name_override` | — | DEFERRED — no attributes in Blood: the name IS the `RegisteredWorkflow.workflow_type` field (their `#[run(name = ...)]` override is the literal itself). → **BOOKED** `deferred` |
| `client_interactions.rs::test_typed_signal` / `test_typed_update` / `test_typed_query` / `test_typed_signal_query_update` | the mechanism legs (stage 2a–2c + the fallible-query leg) | the typed-handle driver (`get_workflow_handle::<W>`, `handle.signal(W::method, ...)`) is client-side; the mechanism (signal→counter→completion, update→counter, query→counter) is pinned by the drive legs. → **`test_typed_signal` BOOKED** `deferred` (the typed-handle driver has no port analogue); `test_typed_update` / `test_typed_query` / `test_typed_signal_query_update` stay `COVERED` (the mechanism is ported — a layer difference, not a deferral) |
| `client_interactions.rs::test_async_signal` | — | DEFERRED — the awaiting handler (the stage-2a divergence: the erased handlers are sync). → **BOOKED** `deferred` |
| `client_interactions.rs::test_update_validation` | the stage-2c line-2 leg (`an update whose validator rejects is rejected without running the handler`) | COVERED — the same validator-rejection mechanism via the drive; the typed `execute_update` driver is client-side. → **BOOKED** `deferred` (the typed `execute_update` driver is the leg's driver, and the client-side typed handle has no port analogue) |
| `client_interactions.rs::test_untyped_signal_query_update` | the client's untyped family (`UntypedSignal`/`UntypedQuery`/`RawValue` — the client tests) | the client-side handle API — out of this lane (registration / definitions / worker wiring). → **BOOKED** `deferred` (the client-side untyped handle has no port analogue) |

### Divergences (dated)

- 2027-01-02 — **the descriptor's `has_init` / `init_takes_input` are ALWAYS FALSE.** Their macro
  parses `#[init]` into these fields (their `register_workflow_run_with_factory` rejects
  `HAS_INIT`; the wasm component routes the input on `INIT_TAKES_INPUT`). The port has NO
  `#[init]`/run split — `RegisteredWorkflow.run` is the single entry, the init job's arguments go
  to it. The shape stays (faithful-first); the two fields are inert in the port.
- 2027-01-02 — **the registration REJECTS a duplicate handler name; their arms SHADOW it.** Their
  macro has NO duplicate check (the decode/dispatch match arms take the first); the port's
  `WorkflowDefinitions.register` — and the replayer's register path, which pushes directly — both
  reject `.DuplicateHandlerName { workflow_type, handler, name }`. The hand-written-literal guard
  (the macro-surface divergence's companion): the literal invites the duplicate the name
  derivation would not. Their `FactoryRegistrationWithInit` has NO port counterpart (no factory
  registration exists). The three kinds are independent namespaces (their decode arms are
  separate matches) — a signal and a query sharing a name stays legal.
- 2027-01-02 — **the registration rejects an EMPTY handler name.** Their name derivation cannot
  produce one (a method ident is non-empty); the hand-written literal can — the guard restores
  the invariant (`.EmptyHandlerName { workflow_type, handler }`). The empty WORKFLOW TYPE is NOT
  guarded (the far rarer hazard, no leg) — named here so the omission is a record, not an
  oversight.
- 2027-01-02 — **the projection drops the fns.** Their descriptor is names-only (`Vec<String>`);
  the port's registration carries name + fn (the stage-2a divergence — richer);
  `RegisteredWorkflow.definition` projects the names-only spec their tooling enumerates.

### The deferral restated (the stage-7 "Proc-macro decision" entry, 2027-01-01)

That entry deferred the macro surface with the reasoning "their macro derives the descriptor from
the TYPE; the port's examples/tests hand-write the `RegisteredWorkflow` literal". This lane
verified the reading against both trees: the runtime machinery already does everything the
generated code does (the verdict (i) above), so the deferral stands as ERGONOMICS — the name
DERIVATION stays manual. What the lane CHANGED under that entry: the descriptor projection + the
enumeration + the registration guards + the input-carrying query adapter are no longer part of
the deferral — they were substantive, they are landed. Still deferred with the same reasoning:
the name derivation from the type, and the compile-time signature rejections (vacuous in Blood:
no async, no receiver, no associated types — the ledger above names each).

### Arithmetic + proof

- Offline: **1187 passed / 0 failed / 98 skipped** (baseline 1180 + the 7 new legs; `blood test`).
- Live: **1276 passed / 9 skipped** (the README Status block — `tools/status.sh --write` measured;
  "the offline-derived live numbers match the measurement exactly").
- The 7 new legs re-run **20/20** consecutive targeted rounds (the flaky gate; all offline, no
  sleeps).
- Ledger rows: **62 tables / 640 rows = 619 legs + 21 names** (the new table: 8 rows — 5 matched,
  3 different; `count-parity --check` + `--self-test` green; the COUNTS.md canonical block
  refreshed in the same commit).
- `machine-compare --check` green (the 1 documented ACTIVITY exception); `build-examples.sh`
  **6/6**; `blood check` clean; `blood lint` **3 = baseline (0 new)**.

### Merge update (2027-01-02, origin/main #121 `feat/core-seams` merged in)

The core-seams lane landed underneath: two verdicts `deferred → different`, **no leg rows
added or moved** (§9a union verified — the merged CLONE-MAP leaves the leg rows at 619 = 611
at main + this lane's 8). Post-merge suite: **1188 offline passed / 99 skipped / 0 failed**
and **1278 live passed / 9 skipped** (their lane +1 pass +1 skip; this lane's 7 legs ride
unchanged). The ledger is unchanged at **62 tables / 640 rows = 619 legs + 21 names**; the
post-merge split is **494 matched · 106 different · 17 deferred legs · 21 deferred names ·
2 unclassified** (the two verdicts moved by the core-seams lane, not by this one). The
headline + the canonical block + the README Status block were re-measured at the merge
(`status.sh --write` measured; `count-parity --check` + `--self-test` green).

## Booking — `build_id_set_properly_on_query_on_first_task` was invisible (2027-01-02, `feat/parity-blind`)

**Booking, not a landing.** No new test, no new behavior. PR #124 already landed
the offline leg under upstream's exact name
(`deployment_version_tests.blood::build_id_set_properly_on_query_on_first_task`).
The only copy of the row lived in "Still deferred — with the CURRENT blocker"
(`| their leg | current blocker (2027-01-01) |`), which has no `status` column,
so the roll-up moved zero rows when the test landed. That inventory is left as
an inventory — renaming its header would count 26 prose rows, one of which
happens to start with `different`. This table is the counted row. The inventory
row is not removed and is still not counted, so the leg is not double-booked.

| their leg | ours | status |
|---|---|---|
| `core_tests/queries.rs::build_id_set_properly_on_query_on_first_task` | `deployment_version_tests.blood` same name | different — the layer/mocks |

**Why `different`, not `matched`.** Their leg
(`crates/sdk-core/src/core_tests/queries.rs:1035`, read-only) drives the mock
poll harness: a poll response with query `q` inserted,
`WorkerVersioningStrategy::None { build_id: "1.0" }`, `respond_legacy_query`
expected zero times, and `deployment_version_for_current_task.build_id == "1.0"`
on the live activation and on the following activation, which is completed with
`query_ok`. The port drives `wm_new` / `wm_new_work_from_server` /
`wm_get_wf_activation` and asserts the same build id (plus an empty deployment
name) on a live activation and on a following empty-job replay. It does not
insert the query, does not complete `query_ok`, and does not assert the
legacy-query RPC is absent. The version invariant is the same. The layer and
the query machinery are not.

### The 17 status-less unit tables, classified

Measured before this booking, and unchanged by it (the inventory row stays):
**17 tables, 161 rows, not counted.** Each was read. None lost a `status`
column through an edit — each still has the header it was written with, and
renaming that header would not recover `matched` / `different` / `deferred`
cells the counter can read, except where noted. Left alone.

**Re-measured at the merge of `feat/client-names` + this booking: 19 tables, 167
rows.** The +2 are PR #125's two `| upstream name | the port's counterpart | … |`
cross-check tables — inventories of *how* a name search missed a port, not verdict
tables, so the same rule leaves them out. The leg-row effect of this booking is
separate and real: **619 → 620**.

- **Deferred (blocked)** ×4 (`their leg | blocked on`; 7 + 4 + 15 + 12 rows) — blocker inventories. The cells name the missing seam. A few say LANDED in prose; that word is not a verdict the counter reads, and the column was never `status`.
- **Deferred (blocked)** ×2 (`their test (module) | blocked on`; 23 + 19 rows) — same, the client-crate and Lane 5b blocker lists.
- **Deferred (blocked)** (`their leg | blocked on`; 3 rows) and **Deferred (not this lane)** (3 rows) — blocker inventories for the lane that was not taking them.
- **Still deferred** (`their test | blocker`; 2 rows) — two versioning-override / interceptor blockers. Inventory.
- **Still deferred — with the CURRENT blocker** (`their leg | current blocker (2027-01-01)`; 26 rows) — the harvest's blocker inventory, updated in place as legs landed. One cell starts with `different`; the other 25 are prose. Renaming the header would add 25 unclassified rows. The `build_id_set_properly` row in it is the booking above, not a reason to count the table.
- **ContinueAsNew preservation legs** (`leg | what it pins`; 3 rows) — an explanatory pin list. The word `matched` is in the section prose under the table, not in a cell. Renaming `what it pins` would not produce a verdict.
- **WorkflowHistory JSON round-trip** (`their leg | where | ours`; 3 rows) — a location map (their file, our test). Neither column is a misnamed `status`.
- **What the seam does not unlock** (`their leg | still blocked on`; 7 rows) and **The three query legs** (3 rows) — blocker inventories. Later prose says RESOLVED; the tables themselves are the blocker lists, not verdict tables that lost a column.
- **Query-expired ordering** (`their leg | why the predicate is false`; 3 rows) — an analysis of a predicate, not a verdict.
- **Deferred-leg sweep after the prefix** (`their leg | verdict`; 19 rows) — written as `verdict` in `c096195`, not renamed from `status`. Cells are `landed` / `dissolved` / `still blocked`, which the counter does not read. Renaming it would add 19 unclassified rows.
- **The macro-crate legs** (`leg | current symbol | state`; 9 rows) — a language-forced omission ledger, written as `state` in `3b0ae6d`. Six cells start with `DEFERRED`; three do not (`COVERED`, prose). Counting them would add a deferral population the section says is not expressible (no async, no receiver, no associated types), not recover a lost parity table.
## The `temporalio-client` surface — the 105 unexamined names, ledgered (2027-01-02, branch `feat/client-names`)

`temporalio-client` is the **largest unexamined block in the submission**. `tools/api-audit-count.py`
reads its public surface as **179 types, 74 ported, 105 deferred, 41.3 %** — a number with **no
per-name reason** attached to it. Every other crate's deferrals have been bucketed (PR #117
ledgered `temporalio-common`'s 89 names into four buckets; the useful finding there was that
the "blocked on a Blood collection" bucket was **zero**). This section does the same for the
105, and the finding here is the mirror image of #117's: the "blocked on a Blood collection"
bucket is **not** zero, and — more importantly — **the 105 was never 105**.

**Audited 2027-01-02 (branch `feat/logged-renames`).** The 46 false-absence claims were
re-adversaried name by name — their definition in `~/Projects/sdk-rust` and ours, a file:line
on each side, three tests per name (same observable contract / reachable from the public
surface / no missing capability). Result: **43 logged, 3 partial, 0 rejected** — the partials
are `ListSchedulesStream`, `PayloadLimitsClient` and `WorkflowUpdateWithStartOptions`, and
each says what is missing. The "blocked on a Blood collection" bucket was audited too:
**10 of its 14 were refuted** (9 already expressible — the port's own `WorkflowExecution*`
types are the precedents — and 1 a trait object in disguise); the buckets below are restated.
The tool now logs the 43 (`tools/api-audit-count.py`'s `LOGGED_RENAMES`) and prints the basis
of every credited name, so the coverage figure is never a bare number.

### The enumeration (the command that produces the list)

```sh
python3 tools/api-audit-count.py --json | python3 -c "import json,sys; print(json.load(sys.stdin)['coverage']['client']['missed'])"
#   -> the 105 names, sorted
```

The tool's own method (documented in its docstring and in docs/API-AUDIT.md §0): each upstream
`pub struct|enum|trait|type|union` in `crates/client/src/**/*.rs`, each file **truncated at its
first `#[cfg(test)]` module**, is "ported" if an identically-named type is in our public surface
or the CLONE-MAP logs a rename for it; everything else is "deferred". The denominator is 179 and
the coverage method is **unchanged** by this lane — `tools/api-audit-count.py --self-test` still
reproduces PR #85's published upstream figures exactly.

### The cross-check — 46 of the 105 are FALSE ABSENCES (audited 2027-01-02: 43 logged, 3 partial, 0 rejected)

The tool's match is **name-level**. PR #115's lesson is that an absence claim must be searched
**by scenario, not by name** — a lane once claimed no `RetryPolicy` existed when
`RetryPolicyValue` did. Applying that here, every one of the 105 was re-searched by the role
its upstream definition holds, not by its spelling. **46 of the 105 have a counterpart in the
port under a different name or a different shape**, and the tool scores them as gaps.

**The audit (2027-01-02).** Each of the 46 was then re-tried as a REFUTATION: read their
definition in `~/Projects/sdk-rust/crates/client/src` and ours, cite a file:line on each side,
and apply three tests — (1) same observable contract (what a caller can do with the upstream
type is achievable through our symbol), (2) reachable from our public surface (a private helper
that happens to encode the concept does not count), (3) no missing capability (if their type
carries fields/methods ours lacks, the claim is PARTIAL, stated as a partial, not logged as
matched). **43 survive as logged; 3 are partial** — `ListSchedulesStream` (the eager
`Vec<ScheduleSummary>` has no lazy `Stream::poll_next` and no error-then-end semantics),
`PayloadLimitsClient` (three explicit worker blob sites + a heartbeat warn path, versus their
generated every-request validation over the blob AND memo classes), and
`WorkflowUpdateWithStartOptions` (`UpdateWithStartCall` + `WorkflowStartOptions` carry 16 of
their 20 option fields — `links`, `completion_callbacks`, `priority` and
`versioning_override` are missing). **None was rejected outright** — but the bar was applied:
the two attempts that came closest to breaking a claim (`Slot`'s trait surface — the trait has
exactly ONE method, which `WftSlot.schedule_wft` implements; `ClientConfigEnv` — no type
exists, but the map-or-process env decision is reachable through the public `load_client_config`
family, exactly as upstream's own non-extension path does it) both survived on evidence.
The ledger below carries each verdict with both sides' file:line.

The three clearest false absences — the audit logged two of them and marked the third
**partial** (`WorkflowUpdateWithStartOptions`):

| upstream name | the port's counterpart | why the name search missed it |
|---|---|---|
| `Slot` | `temporalio.core.WftSlot` + `WftSlot.schedule_wft` (`packages/core/slot_provider.blood`) | the port's copy lives in a **different package** (`temporalio.core`, not `temporalio.client`), so a client-namespace search never sees it |
| `CallbackBasedGrpcService` | the `temporalio.client.GrpcCaller` **shareable service** + its `GrpcCaller.Scripted` layer (`packages/client/callback_based.blood`) | upstream's `tower::Service` override became a Blood `service` (the compiler's own substitute for a trait object), so the NAME is gone and the ROLE is intact |
| `WorkflowUpdateWithStartOptions` | `UpdateWithStartCall` (`packages/client/multi_op_rpc.blood`) | upstream's single struct was **split** — the port keeps the existing `WorkflowStartOptions` and adds `update_id` / `update_header` |

And the classic PR-#115 pattern, three times over:

| upstream name | the port's counterpart |
|---|---|
| `RetryConfigForCall` | `RpcOptions.retry_options` (`packages/client/options.blood`) — whose doc comment **names upstream's extension** |
| `IsWorkerTaskLongPoll` | `CallType.TaskLongPoll` (`packages/client/retry.blood`) + `CallControls.task_long_poll()` (`packages/client/call.blood`) |
| `RequestExt` | `RpcOptions.timeout` + `CallControls` → `call_timeout_ms` (`packages/client/options.blood`, `packages/client/call.blood`) |

**35 of the 54 `interceptors.rs` names** are of one kind: upstream's `*Input` / `*Output`
structs exist only to feed the `ClientInterceptor` trait. Their **payload** is served by the
port's own options structs, handles and raw RPC wrappers — `StartWorkflowOutput` →
`WorkflowHandle`, `StartWorkflowUpdateOutput` → `WorkflowUpdateHandle` (**the same four fields**:
`update_id`, `workflow_id`, `run_id`, `known_outcome`), `ListWorkflowsPageOutput` →
`WorkflowListPage` (**the same two fields**), `DescribeScheduleOutput` → `ScheduleDescription`,
`CreateScheduleOutput` → `ScheduleHandle`, `CountWorkflowsOutput` → `WorkflowExecutionCount`.
**Only the 5 traits, the 4 async-activity inputs and the 10 Nexus structs are genuinely absent
from that module** — the interceptor *chain* is the standing divergence, and the chain's absence
does not make its input structs absent.

**The consequence:** the coverage number `41.3 %` is **name-level** (the tool's own §0.1 limit
1: *"a port type that covers the upstream type's role under a different name scores as a GAP
unless the rename is logged"*). The ledger below **logs the 43 audited renames** — the tool's
`LOGGED_RENAMES` now carries them, each with both sides' file:line in the ledger — so the tool
scores them: `temporalio-client` moves **74 / 179 = 41.3 % → 117 / 179 = 65.4 %**, and the
whole-repo total **192 / 452 = 42.5 % → 235 / 452 = 52.0 %**. **59 names are truly absent;
46 are ported under another name or shape — 43 of them fully (logged), 3 partially (stated as
partials, not credited).**

### The four buckets — 105 names, one row each

The same four buckets PR #117 used for `temporalio-common`, so the two crates' ledgers are
readable side by side.

| bucket | meaning | count |
|---|---|---:|
| **(a) ported** | the role is served in the port — under another name (**29**) or inline in an existing type / method / proto (**17**); the two together are the 46. **Audited 2027-01-02: 43 logged in full, 3 PARTIAL** — `ListSchedulesStream`, `PayloadLimitsClient`, `WorkflowUpdateWithStartOptions`: the role is served, a stated capability is missing | **46** |
| **(b) blocked on a Blood capability — NOT a collection** | the port needs a capability or a seam that does not exist: a **std channel seam** (a keep-alive knob, a DNS resolver hook, a CONNECT connector — 3 names) or a **replacement seam** (1 name). The audit refuted the old "collection" label for 10 of the 14: not one of the 14 is a HashMap-of-anything, an `Arc<dyn Any>` or a heterogeneous map | **4** |
| **(c) rides a standing deferral** | the name is part of a surface this repo has already deferred as a whole — the interceptor chain, the standalone-activity surface, the async-activity surface, the Nexus phase, the plugin surface, the operator-service path. **+9 from the refuted bucket (b)**: the client-facing enum wrappers + the activity-visibility option/count types are already expressible — the port's own `WorkflowExecutionStatus` / `WorkflowExecutionCount` / `WorkflowCountAggregationGroup` are the precedents — so they are **unbuilt, not blocked** | **40** |
| **(d) not applicable to Blood** | Blood cannot express the name's SHAPE — a trait object, an `Any` downcast, a boxed trait-object error. **+1 from the refuted bucket (b)**: `ListActivitiesStream` wraps a `Pin<Box<dyn Stream>>` — a trait object in disguise | **15** |

46 + 4 + 40 + 15 = **105** — the denominator the tool measures, unchanged.

Bucket (a) is **46**, not 0: 29 names are ported under a **different** name (`PORTED-AS`) and 17
under an **existing** type or method (`INLINE`). The PR-#117 precedent found bucket (b) was zero
there; here the audit left bucket (b) at **4** (down from 14 — the "collection" label was wrong
for 10 of them: 9 already expressible, 1 a trait object) and bucket (a) at **46**, because the
client crate's surface is mostly *options and request/response structs*, which the port already
serves under other names.

### The families — grouped by cause, with counts

| family | names | what it is | buckets |
|---|---:|---|---|
| **the interceptor input/output structs** | **38** | upstream's `*Input` / `*Output` structs that exist only to feed the `ClientInterceptor` trait — the workflow-visibility, schedule, update and async-activity pairs (35 of them live in `interceptors.rs`; the other 3 — `ScheduleWorkflowInput`, `ListSchedulesStream`, `WorkflowUpdateWithStartOptions` — live in `schedules.rs` / `options_structs.rs` but belong to the same family) | a: 38 |
| **the standalone-activity surface** | **20** | upstream's `ActivityHandle` / `ActivityExecutionInfo` family / activity option structs / activity error enums — a client that can start, describe, cancel and terminate a standalone activity | c: 18, d: 2 |
| **the Nexus surface** | **11** | upstream's 10 Nexus interceptor structs + `NexusRequestIdAlreadyUsed` | c: 11 |
| **the plugin surface** | **11** | upstream's `plugins.rs` (6) + the `envconfig.rs` extension trio (4) + `ClientConfigEnv` (1) | d: 9, c: 1, a: 1 |
| **the async-activity surface** | **8** | upstream's `AsyncActivityHandle` / `ActivityIdentifier` / `ActivityHeartbeatResponse` + the 4 async-activity interceptor inputs | c: 7, a: 1 |
| **the request-extension / call-control seams** | **6** | upstream's `request_extensions.rs` (3) + `PayloadLimitsClient` + `Slot` + `CallbackBasedGrpcService` | a: 6 |
| **the interceptor chain traits** | **5** | `ClientInterceptor`, `HasArgs`, `Next`, `Sealed`, `TemporalClientValue` | c: 1, d: 4 |
| **the channel-options surface** | **3** | `ClientKeepAliveOptions`, `DnsLoadBalancingOptions`, `HttpConnectProxyOptions` | b: 3 |
| **the namespace-admin surface** (mislabeled "operator-service" until 2027-01-02) | **2** | `RegisterNamespaceOptions`, `ArchivalState` | c: 2 |
| **the replaceable-client seam** | **1** | `SharedReplaceableClient` | b: 1 |
| **total** | **105** | | a: 46, b: 4, c: 40, d: 15 |

> **Corrected 2027-01-02 (`feat/name-audit`).** The 2-name family above was labeled
> "the operator-service surface". `RegisterNamespace` / `DescribeNamespace` /
> `UpdateNamespace` / `DeprecateNamespace` are WorkflowService RPCs
> (`workflowservice/v1/service.proto:37` and the three that follow), not OperatorService.
> OperatorService remains 0/15 and is a different service. `ArchivalState`'s own row
> was re-verified and still holds (proto enum only, no `temporalio.client` wrapper).
> The bucket counts do not move. The name-audit of the 61 deferred rows is
> [docs/LEDGER-AUDIT.md](LEDGER-AUDIT.md) §14 — **0 of 61 verdicts flipped**.

### The submission's claim, restated

The old claim was **"105 deferred, no reason given"**. The claim this section supports is:

> **Of the 105, 46 are already ported under a different name or shape** (the tool's name-level
> match cannot see them) — audited 2027-01-02: **43 logged in full, 3 partial** (the role is
> served; a stated capability is missing) — and **59 are genuinely absent**: **40 ride a standing
> deferral** this repo has already recorded (the interceptor chain, the standalone-activity
> surface, the async-activity surface, the Nexus phase, the plugin surface, the operator-service
> path), **4 are blocked on a Blood capability** the port would have to add (a std channel seam
> ×3, a replacement seam ×1 — the audit refuted the "collection" label for 10 of the 14), and
> **15 are not expressible in Blood** (a trait object, an `Any` downcast, a boxed trait-object
> error — including `ListActivitiesStream`'s boxed `Stream`).

### What would move the number — ranked by name-count payoff

Three changes, ranked. Each is scored by **how many of the 105 names it would move**, and each
names the thing that has to exist first.

1. **DONE (2027-01-02, `feat/logged-renames`) — log the renames in the tool's `LOGGED_RENAMES`
   map: 43 names, no code.** The audit logged **43 of the 46** — the 3 partials
   (`ListSchedulesStream`, `PayloadLimitsClient`, `WorkflowUpdateWithStartOptions`) are NOT
   logged: each lacks a capability the upstream type carries (a lazy `Stream`, the every-request
   payload-limit dispatch, four option fields), and a partial is stated as a partial, not
   credited. `Slot` → `WftSlot` (a different package), `CallbackBasedGrpcService` → the
   `GrpcCaller` service, and **35 of the 54 `interceptors.rs` names** → the port's options /
   handle / page types. Logging the 43 moves `temporalio-client` from **74 / 179 = 41.3 %** to
   **117 / 179 = 65.4 %** — the old estimate of **120 / 179 = 67.0 %** counted the 3 partials
   as full. It is a *measurement* change and is logged as one (the divergence log below, as PR
   #117's #11 did for the `service`-is-a-type method change), and the tool now prints the
   **basis** of every credited name (by-name vs by-logged-rename, in the report and in
   `--json`), so the percentage is never a bare number. **Caveat, honoured:** every entry is an
   **explicit** upstream→ours pair with a file:line on both sides (the ledger below), never a
   guess — and the tool's `--self-test` now proves the map and this ledger cannot drift.
2. **The standalone-activity surface — 20 names, one coherent slice.** This is the biggest
   *real* block: upstream's `Client.start_activity` / `ActivityHandle` /
   `ActivityExecutionInfo` family / the activity option structs / the activity error enums, and
   the port already has the **RPC substrate** (`packages/client/activity_rpc.blood`,
   `activity_by_id_rpc.blood`, `activity_task_token_rpc.blood`, `activity_visibility_rpc.blood`).
   What it lacks is the **client-facing layer above them** — the handle, the options structs, the
   client-facing enums, the error enums. **Blocker:** the client-facing enum wrappers are *cheap*
   — the generated proto enums already exist, so the work is a `to_proto` / `from_proto` pair
   per enum; the audit moved them out of bucket (b) — they are **unbuilt, not blocked** (the
   port's own `WorkflowExecutionStatus` is the precedent) and now ride bucket (c) — while the
   handle + the standalone-activity *errors* ride the `ActivityHandle` type itself (`c`, 10
   names).
3. **The channel-options trio — 3 names, but it unblocks the whole connection layer.**
   `ClientKeepAliveOptions` / `DnsLoadBalancingOptions` / `HttpConnectProxyOptions` are small,
   but each needs a **Blood channel seam** that does not exist: a keep-alive knob, a
   re-resolve timer, a CONNECT-tunnel connector. This is the same family as the **mTLS +
   differing-SNI gap** docs/SUBMISSION.md §4.3 already records — a channel-level gap, not a
   client-level one. **Low name-count payoff (3), high leverage:** it is the same gap that
   blocks client certificates and a differing SNI.

**Explicitly NOT on this list, and why:**

- **The 15 "not applicable to Blood" names (bucket d) — do not chase them.** `HasArgs`, `Next`,
  `Sealed`, `TemporalClientValue`, the 6 plugin names, the 3 `envconfig` extension names,
  `ActivityExecutionInfoLike`, and — from the audited bucket (b) — `ListActivitiesStream`:
  each is a **trait object**, an `Any` downcast, or a boxed trait-object error. Blood has none
  of the three, and a Blood `service` does not replace them (a `service` is an *ambient effect*;
  it cannot be stored in a struct field, and it has no `Any`). Porting them would mean a language
  change, not a port. (`ListActivitiesStream`'s ROLE is still reachable — the port's raw page +
  token + the caller loop, the same divergence shape as the workflow list — but its SHAPE, a
  boxed `Stream`, is not.)
- **The 11 Nexus names (bucket c) — phased by decision**, not by effort. docs/NEXUS-SCOPE.md
  owns that decision; a ledger row that re-argues it would be wrong.
- **The 5 interceptor-chain traits — the standing divergence.** The chain's *absence* is
  deliberate and dated. What is worth porting is the **chain's data** (the port already has
  `WorkerInterceptor` as data hooks); the `Arc<dyn ClientInterceptor>` list is not coming.

### The ledger — every one of the 105 names

One row per name. The `status` cell starts with the verdict word (`matched` — or `deferred` —
followed by the reason), which is the shape `tools/count-parity.py` reads as a **name**-unit row
(the header cell is `upstream name`), so the roll-up's per-unit lines stay honest: these are
**names**, not test legs.

| upstream name | status |
|---|---|
| `ActivityExecutionCountAggregationGroup` | different — **partial** (2027-01-02): `count` and raw `group_values` are served (`activity_info.blood`). **Missing:** `get` / `try_get` — they decode through `SearchAttributeValue`, which is not ported (the workflow group's raw-payload reduction, restated for this name) |
| `ActivityExecutionDescription` | different — **partial** (2027-01-02): the accessors are served (`activity_info.blood`), including default-converter decode of input / outcome / heartbeat / summary. **Missing:** `retrieve_external_payloads` and a Failure-tree codec walk — `PayloadCodec` is identity or failing, so the three `activity_handle.rs` tokio tests stay deferred as legs. Not generic over `ActivityDefinition`; `input` / `outcome` are generic at the call |
| `ActivityExecutionInfoLike` | deferred — n/a: upstream's shared trait over `ActivityExecutionInfo` and `ActivityExecutionDescription`. Both types now have the accessors (2027-01-02); the trait shape is still not expressible (no trait objects). Not a service stand-in |
| `ActivityHandle` | different — **partial** (2027-01-02): `result` / `describe` / `cancel` / `terminate` call the RPCs and map `failure_info` (`activity_handle.blood`), tested against the scripted caller. **Missing:** the interceptor chain, `retrieve_external_payloads`, and a transforming codec (the three `activity_handle.rs` tokio tests). No `ActivityDefinition` type parameter — `result` is generic at the call |
| `ActivityHeartbeatResponse` | matched — their `async_activity_handle.rs:504` (a three-field wrapper over both heartbeat protos); ours returns the generated `RecordActivityTaskHeartbeatResponse` from `Client.record_activity_task_heartbeat` (`packages/client/activity_rpc.blood:17`; the by-id variant at `:45`) — the same three fields (`cancel_requested`, `activity_paused`, `activity_reset`) |
| `ActivityIdentifier` | deferred — the async-activity surface: upstream's enum `{ TaskToken, ByIdWorkflow, ByIdStandalone }` is the DISPATCH that picks between the two RPC arms; the port has separate by-id and task-token wrappers and only the `activity_resource_id` helper, so the dispatch has no carrier |
| `ArchivalState` | deferred — blocked on a client-facing enum wrapper: the generated proto enum `temporal.api.enums.v1.ArchivalState` exists, but the port has no `temporalio.client.ArchivalState` and no `to_proto` (contrast the ported `temporalio.client.WorkflowExecutionStatus`) |
| `AsyncActivityError` | deferred — the async-activity surface: upstream's `AsyncActivityHandle` is not ported (`packages/client/activity_task_token_rpc.blood` says so) |
| `AsyncActivityHandle` | deferred — the async-activity surface: upstream's `AsyncActivityHandle` is not ported, so the by-id / task-token RPC wrappers have no caller (`packages/client/activity_task_token_rpc.blood`) |
| `BackfillScheduleInput` | matched — their `interceptors.rs:1132`; ours `ScheduleHandle.backfill(backfills: Vec<ScheduleBackfill>, opts: BackfillScheduleOptions)` (`packages/client/schedule_handle.blood:160`; `ScheduleBackfill` at `packages/client/schedule.blood:356`) |
| `CallbackBasedGrpcService` | matched — their `callback_based.rs:42` (a `tower::Service` over an `Arc<dyn Fn>` callback); ours the `temporalio.client.GrpcCaller` shareable service (`packages/client/callback_based.blood:91`) + its `GrpcCaller.Scripted` layer (`:219`) — the service/layer seam is Blood's substitute for the trait-object service override |
| `CancelNexusOperationInput` | deferred — the Nexus phase decision (docs/NEXUS-SCOPE.md): the port has no Nexus client, so the operation id / run id / reason / rpc options has no carrier |
| `CancelWorkflowInput` | matched — their `interceptors.rs:953`; ours `WorkflowCancelOptions { reason, request_id, rpc_options }` (`packages/client/options.blood:565`), carried by `WorkflowHandle.cancel` (`packages/client/workflow_handle.blood:509`, which also carries `first_execution_run_id` from the handle) |
| `ClientConfigEnv` | matched — their `envconfig.rs:121` (a map-or-process env source); ours threads the same choice as `std.Option<std.Map<str, str>>` through `load_client_config` / `load_client_config_profile` / `apply_env` (`packages/client/envconfig.blood:272`, `:307`, `:371`), the override map winning over `std.sys.Env` (`env_get`, `:216`; the `vars()` prefix scan at `apply_grpc_meta_env`, `:509`). Their consumer is the deferred extension hook; the port's load path matches upstream's own non-extension path (`Option<&HashMap>`) |
| `ClientConfigExtension` | deferred — n/a: upstream's `ClientConfigExtension` is an experimental trait whose `client_plugin` hook returns an `Option<ErasedClientPlugin>` — a trait object; Blood has no trait objects. The port's `ClientConfigProfile.ext` is a raw `std.Map<str, toml.Value>` that nothing consumes |
| `ClientConfigExtensionError` | deferred — n/a: upstream's `{ extension_name, source: ConfigError }` wraps an error from a trait-object hook; only the port's `ConfigError` exists |
| `ClientConfigExtensionRequest` | deferred — n/a: upstream's request is `{ profile: &ClientConfigProfile, env: Option<ClientConfigEnv> }` and it is handed to a trait-object hook; with no hook mechanism the request has no carrier |
| `ClientInterceptor` | deferred — the standing interceptor divergence: upstream's `ClientInterceptor` is a trait with ~40 async hooks held as `Arc<dyn ClientInterceptor>`; Blood has no trait objects and no async trait methods |
| `ClientKeepAliveOptions` | deferred — blocked on Blood's HTTP/2 channel: `std.net.http` has no keep-alive knob, so upstream's HTTP/2 keep-alive ping interval + timeout cannot be expressed (`packages/client/options.blood` logs the deferral) |
| `ClientNewError` | deferred — the plugin surface: upstream's `ClientNewError` has exactly one variant (`Plugin(PluginApplyError)`), and the port has no client plugin, so the variant has no analogue |
| `ClientPlugin` | deferred — n/a: upstream's `ClientPlugin` is a trait with `configure_connection_options` / `configure_client_options` hooks, registered as `Arc<dyn ClientPlugin>`; Blood has no trait objects. (The port's `temporalio.sdk.WorkerPlugin` is the replayer-worker plugin — a different concept, not a counterpart) |
| `CompleteAsyncActivityInput` | deferred — the async-activity surface: upstream's `AsyncActivityHandle` is not ported, so the by-id / task-token RPC wrappers (`packages/client/activity_rpc.blood`, `packages/client/activity_task_token_rpc.blood`) have no caller to carry the activity's identifier + the erased result |
| `CountNexusOperationsInput` | deferred — the Nexus phase decision (docs/NEXUS-SCOPE.md): the port has no Nexus client, so the query + the count options has no carrier |
| `CountWorkflowsInput` | matched — their `interceptors.rs:519`; ours `Client.count_workflow_executions(query, opts: WorkflowCountOptions)` (`packages/client/workflow_list.blood:249`; `WorkflowCountOptions` at `packages/client/options.blood:690`) |
| `CountWorkflowsOutput` | matched — their `interceptors.rs:529` (the raw-response holder); ours `WorkflowExecutionCount { count, groups }` + `WorkflowExecutionCount.from_response` (`packages/client/workflow_list.blood:166`, `:174`) — upstream's own shape (their `WorkflowExecutionCount`, `lib.rs:1855`); the raw response stays reachable via `Client.count_workflow_executions_raw` (`packages/client/workflow_rpc.blood:87`) |
| `CreateScheduleInput` | matched — their `interceptors.rs:981`; ours `Client.create_schedule_handle(schedule_id, opts: CreateScheduleOptions)` (`packages/client/schedule_handle.blood:186`; `CreateScheduleOptions` at `packages/client/schedule.blood:256` — the same field set as theirs) |
| `CreateScheduleOutput` | matched — their `interceptors.rs:991`; ours `ScheduleHandle { client, r#namespace, schedule_id }` + `ScheduleHandle.schedule_id()` (`packages/client/schedule_handle.blood:19`, `:36`) |
| `DeleteScheduleInput` | matched — their `interceptors.rs:1086`; ours `ScheduleHandle.delete(opts: DeleteScheduleOptions)` (`packages/client/schedule_handle.blood:90`; `DeleteScheduleOptions` at `packages/client/schedule.blood:299`) |
| `DescribeNexusOperationInput` | deferred — the Nexus phase decision (docs/NEXUS-SCOPE.md): the port has no Nexus client, so the operation id / run id / rpc options has no carrier |
| `DescribeScheduleInput` | matched — their `interceptors.rs:1040`; ours `ScheduleHandle.describe(rpc_options)` (`packages/client/schedule_handle.blood:46` — the schedule_id is on the handle) |
| `DescribeScheduleOutput` | matched — their `interceptors.rs:1050`; ours `ScheduleDescription` holding the raw `DescribeScheduleResponse`, reachable via `ScheduleDescription.raw` / `into_raw` (`packages/client/schedule.blood:538`, `:720`, `:725`) |
| `DescribeWorkflowInput` | matched — their `interceptors.rs:543`; ours `WorkflowHandle.describe(opts: WorkflowDescribeOptions)` (`packages/client/workflow_handle.blood:886`; `WorkflowDescribeOptions` at `packages/client/options.blood:707`) |
| `DescribeWorkflowOutput` | matched — their `interceptors.rs:555`; ours `WorkflowExecutionDescription` with the pub `raw_description: DescribeWorkflowExecutionResponse` (`packages/client/workflow_handle.blood:639`) |
| `DnsLoadBalancingOptions` | deferred — blocked on Blood's channel: DNS re-resolution needs a channel-level resolver hook and a background re-resolve timer, neither of which `std.net.http` exposes |
| `ErasedClientPlugin` | deferred — n/a: upstream's struct holds `Arc<dyn ClientPlugin>` + `Vec<Arc<dyn WorkerPluginData>>` — two trait objects |
| `FailAsyncActivityInput` | deferred — the async-activity surface: upstream's `AsyncActivityHandle` is not ported, so the by-id / task-token RPC wrappers (`packages/client/activity_rpc.blood`, `packages/client/activity_task_token_rpc.blood`) have no caller to carry the activity's identifier + the `ApplicationFailure` + the erased last-heartbeat details |
| `FetchWorkflowHistoryPageInput` | matched — their `interceptors.rs:569`; ours `WorkflowFetchHistoryOptions` (`packages/client/options.blood:718`) + `WorkflowHandle.fetch_history_for_run` (`packages/client/workflow_handle.blood:268`); the single-page form with an explicit token is the raw RPC `Client.get_workflow_execution_history` (`packages/client/client.blood:346`) |
| `FetchWorkflowHistoryPageOutput` | matched — their `interceptors.rs:583` (`events` + `next_page_token`); ours the raw `GetWorkflowExecutionHistoryResponse` carries both (`Client.get_workflow_execution_history`, `packages/client/client.blood:346`); the high-level `fetch_history_for_run` (`packages/client/workflow_handle.blood:268`) flattens the pages — the token is a loop local there |
| `HasArgs` | deferred — n/a: upstream's `HasArgs` gives type-erased access to an interceptor input's arguments (`args_ref<T: Any>` / `args_mut<T: Any>` / `replace_args<T>`) — a Rust `Any` downcast, which Blood has no analogue for |
| `HeartbeatAsyncActivityInput` | deferred — the async-activity surface: upstream's `AsyncActivityHandle` is not ported, so the by-id / task-token RPC wrappers (`packages/client/activity_rpc.blood`, `packages/client/activity_task_token_rpc.blood`) have no caller to carry the activity's identifier + the erased heartbeat details |
| `HttpConnectProxyOptions` | deferred — blocked on Blood's channel: an HTTP CONNECT tunnel needs a custom connector (upstream's `proxy.rs` drives `hyper` directly); Blood's `http.H2Socket.connect` takes a trust store and a URL, with no proxy seam |
| `IsWorkerTaskLongPoll` | matched — their `request_extensions.rs:12` (a unit marker); ours `CallType.TaskLongPoll` (`packages/client/retry.blood:146`) + `CallControls.task_long_poll()` (`packages/client/call.blood:54`) — the same retry-classification + long-poll-timeout role |
| `ListActivitiesStream` | different — **partial** (2027-01-02): their lazy `Pin<Box<dyn Stream>>` is not expressible. `Client.list_activities` follows pages eagerly and returns `Vec<ActivityExecutionInfo>` (`activity_handle.blood`) — the same eager-vs-lazy gap as `ListSchedulesStream`. The raw one-page RPC remains `Client.list_activity_executions` |
| `ListNexusOperationsPageInput` | deferred — the Nexus phase decision (docs/NEXUS-SCOPE.md): the port has no Nexus client, so the query / next page token / page size / rpc options has no carrier |
| `ListNexusOperationsPageOutput` | deferred — the Nexus phase decision (docs/NEXUS-SCOPE.md): the port has no Nexus client, so the operations + the next page token has no carrier |
| `ListSchedulesPageInput` | matched — their `interceptors.rs:1007`; ours `ListSchedulesOptions` (`packages/client/schedule.blood:284`) + the raw `Client.list_schedules` RPC carries `next_page_token` (`packages/client/schedule_rpc.blood:150`) |
| `ListSchedulesPageOutput` | matched — their `interceptors.rs:1021` (`schedules` + `next_page_token`); ours the raw `ListSchedulesResponse` carries both fields (`Client.list_schedules`, `packages/client/schedule_rpc.blood:150`); the high-level `list_schedule_summaries` collects them into `Vec<ScheduleSummary>` |
| `ListSchedulesStream` | different — **partial** (audited 2027-01-02): their `schedules.rs:445` is a lazy `Stream` yielding `Result<ScheduleSummary, ScheduleError>` per item; ours `Client.list_schedule_summaries` (`packages/client/schedule_handle.blood:253`) follows the pages eagerly and returns `std.Vec<ScheduleSummary>` — all-or-error, no per-item delivery. **Missing:** the lazy async iteration (`Stream::poll_next`) + the error-then-end semantics |
| `ListWorkflowsPageInput` | matched — their `interceptors.rs:488`; ours `WorkflowListOptions { page_size, next_page_token, rpc_options }` (`packages/client/options.blood:657`), the query a separate argument of `Client.list_workflow_executions` (`packages/client/workflow_list.blood:219`) |
| `ListWorkflowsPageOutput` | matched — their `interceptors.rs:500`; ours `WorkflowListPage { executions, next_page_token }` (`packages/client/workflow_list.blood:202`) — the same two fields |
| `Next` | deferred — n/a: upstream's `Next<'a, I, O>` is a continuation holding `Box<dyn FnOnce(I) -> O>`; Blood has no trait objects and no closure-carrying continuation type |
| `NexusRequestIdAlreadyUsed` | deferred — the Nexus phase decision (docs/NEXUS-SCOPE.md): there is no Nexus handler to claim a request id |
| `PauseScheduleInput` | matched — their `interceptors.rs:1096`; ours `ScheduleHandle.pause(note, opts: PauseScheduleOptions)` (`packages/client/schedule_handle.blood:112`; `PauseScheduleOptions` at `packages/client/schedule.blood:310`) |
| `PayloadLimitsClient` | different — **partial** (audited 2027-01-02): their `grpc.rs:417` wraps the worker client so EVERY outbound call is validated — the generated `validate_known_payload_limits` covers every payload-bearing request root, blob AND memo classes; ours `WorkerClient.payload_error_limits` + `WorkerClient.with_payload_error_limits` (`packages/core/worker_client.blood:133`, `:194`) enforce at three explicit worker blob sites (`guard_activity_blob`, `:436`) + the heartbeat warn path (`packages/common/payload_limits.blood:206`, used at `packages/core/activities.blood:493`). **Missing:** the per-request dispatch covering the memo class + every request root — our call sites opt in one at a time, the opposite of their "uniformly across all outbound requests — current and future" |
| `PluginApplyError` | deferred — n/a: upstream's `{ plugin_name, target, source: PluginError }` carries a trait-object source |
| `PluginError` | deferred — n/a: upstream's `PluginError(Box<dyn Error + Send + Sync>)` is a boxed trait-object error; Blood has no erased error type. (The port's `WorkflowReplayWorkerError.Plugin` is the replayer-worker's variant — a different subsystem) |
| `PluginTarget` | deferred — n/a: upstream's enum names the configuration target a plugin failed to modify; it has no role without a plugin mechanism |
| `PollNexusOperationInput` | deferred — the Nexus phase decision (docs/NEXUS-SCOPE.md): the port has no Nexus client, so the operation id / run id / wait stage / rpc options has no carrier |
| `PollNexusOperationOutput` | deferred — the Nexus phase decision (docs/NEXUS-SCOPE.md): the port has no Nexus client, so the run id / wait stage / operation token / outcome has no carrier |
| `PollWorkflowUpdateInput` | matched — their `interceptors.rs:925`; ours the poll loop inside `WorkflowUpdateHandle.get_result` (`packages/client/update_handle.blood:144`) — the handle carries the update_id / workflow_id / run_id, `rpc_options` the argument |
| `PollWorkflowUpdateOutput` | matched — their `interceptors.rs:939`; ours `WorkflowUpdateHandle.known_outcome: std.Option<Outcome>` (`packages/client/update_handle.blood:88`) + the decoded result from `get_result` (`:144`) |
| `QueryWorkflowInput` | matched — their `interceptors.rs:659`; ours `WorkflowHandle.query(query, input, opts: WorkflowQueryOptions)` (`packages/client/workflow_handle.blood:583`; `WorkflowQueryOptions` at `packages/client/options.blood:549`) |
| `QueryWorkflowOutput` | matched — their `interceptors.rs:716` (the raw-response holder); ours `WorkflowHandle.query` returns `temporalio.common.RawValue` over the result payloads (`packages/client/workflow_handle.blood:583`); the raw `QueryWorkflowResponse` stays reachable via `Client.query_workflow` (`packages/client/client.blood:300`) |
| `RegisterNamespaceOptions` | deferred — **stale blocker corrected 2027-01-02** (`feat/name-audit`): this is a WorkflowService helper, not OperatorService. Upstream `RegisterNamespace` is `crates/protos/protos/api_upstream/temporal/api/workflowservice/v1/service.proto:37`; the generated `WorkflowServiceClient.register_namespace` exists (`packages/protos/gen/temporal/api/workflowservice/v1/service.grpc.blood:1746`, excluded from the measured surface). `packages/client` has no `register_namespace` and no options struct — contrast `Client.list_namespaces` (`packages/client/namespace_rpc.blood:24`), the sibling that IS wrapped. The old "all 15 OperatorService RPCs" citation is a different service (still 0/15, docs/API-AUDIT.md §0.5) and does not block this name. Their struct is `crates/client/src/options_structs.rs:913` |
| `ReportAsyncActivityCancellationInput` | deferred — the async-activity surface: upstream's `AsyncActivityHandle` is not ported, so the by-id / task-token RPC wrappers (`packages/client/activity_rpc.blood`, `packages/client/activity_task_token_rpc.blood`) have no caller to carry the activity's identifier + the erased cancellation details |
| `RequestExt` | matched — their `request_extensions.rs:45` (`set_default_timeout` — set unless already present); ours `RpcOptions.timeout` (`packages/client/options.blood:183`) resolved by `call_timeout_ms` (`packages/client/retry.blood:406`) — the per-call value wins, else the call-type default |
| `RetryConfigForCall` | matched — their `request_extensions.rs:31`; ours `RpcOptions.retry_options` (`packages/client/options.blood:186` — the doc comment names upstream's extension), applied per call at `packages/client/retry.blood:444` |
| `ScheduleWorkflowInput` | matched — their `schedules.rs:101` (an `Arc<dyn SerializableScheduleInput>`, encoded at create); ours `ScheduleAction.StartWorkflow.input: std.Option<temporalio.common.RawValue>` (`packages/client/schedule.blood:61`), encoded at action-build time and converted at create (`ScheduleAction.into_proto`, called at `packages/client/schedule_handle.blood:196`) |
| `Sealed` | deferred — n/a: upstream's `Sealed` is a private supertrait gating `TemporalClientValue` (upstream `interceptors.rs:49`, inside `mod temporal_client_value`); it is a sealed-trait pattern Blood has no equivalent for |
| `SendScheduleUpdateInput` | matched — their `interceptors.rs:1074`; ours `ScheduleHandle.send_update(update: ScheduleUpdate, rpc_options)` (`packages/client/schedule_handle.blood:79`; `ScheduleUpdate` at `packages/client/schedule.blood:740`) |
| `SharedReplaceableClient` | deferred — blocked on a replaceable-client wrapper: upstream's struct holds `Arc<RwLock<C>>` + an `AtomicU32` generation counter so a clone's cached client is refreshed when the shared client is replaced; the port's `Client` is a plain value with no replacement seam |
| `SignalWithStartWorkflowInput` | matched — their `interceptors.rs:369`; ours `Client.signal_with_start_workflow(workflow, workflow_input, signal, signal_input, options: WorkflowStartOptions)` (`packages/client/signal_with_start.blood:92`) — the request composed inline |
| `SignalWorkflowInput` | matched — their `interceptors.rs:602`; ours `WorkflowHandle.signal(signal, input, opts: WorkflowSignalOptions)` (`packages/client/workflow_handle.blood:467`; `WorkflowSignalOptions` at `packages/client/options.blood:531`) |
| `Slot` | matched — their `worker.rs:33` (a trait whose surface is ONE method, `schedule_wft`); ours `temporalio.core.WftSlot` + `WftSlot.schedule_wft` (`packages/core/slot_provider.blood:19`, `:44`) — the same consume-and-dispatch role; the audited trait surface has no second method |
| `StartNexusOperationInput` | deferred — the Nexus phase decision (docs/NEXUS-SCOPE.md): the port has no Nexus client, so the endpoint / service / operation / options / headers / erased args has no carrier |
| `StartNexusOperationOutput` | deferred — the Nexus phase decision (docs/NEXUS-SCOPE.md): the port has no Nexus client, so the operation id + the run id has no carrier |
| `StartWorkflowInput` | matched — their `interceptors.rs:169`; ours `Client.start_workflow(workflow: UntypedWorkflow, input: RawValue, options: WorkflowStartOptions)` (`packages/client/client.blood:535`) — the role is served inline; the dedicated wrapper struct is not needed |
| `StartWorkflowOutput` | matched — their `interceptors.rs:469` (`workflow_id` + `run_id`); ours `WorkflowHandle` carrying `WorkflowExecutionInfo { r#namespace, workflow_id, run_id, first_execution_run_id }` (`packages/client/workflow_handle.blood:155`, `:79`) |
| `StartWorkflowUpdateInput` | matched — their `interceptors.rs:730`; ours `WorkflowHandle.start_update(update, input, opts: WorkflowStartUpdateOptions)` (`packages/client/update_handle.blood:213`; `WorkflowStartUpdateOptions` at `packages/client/options.blood:741`) |
| `StartWorkflowUpdateOutput` | matched — their `interceptors.rs:787`; ours `WorkflowUpdateHandle` carries exactly upstream's four fields — `update_id`, `workflow_id`, `run_id`, `known_outcome` (`packages/client/update_handle.blood:77`) |
| `TemporalClientValue` | deferred — n/a: upstream's `TemporalClientValue` is a type-erased payload holder (`Box<dyn TemporalClientValue>` with `as_any` / `as_any_mut`); the port uses a concrete `temporalio.common.RawValue` everywhere, so the ROLE is served but the ERASED shape is not expressible |
| `TerminateNexusOperationInput` | deferred — the Nexus phase decision (docs/NEXUS-SCOPE.md): the port has no Nexus client, so the operation id / run id / reason / rpc options has no carrier |
| `TerminateWorkflowInput` | matched — their `interceptors.rs:967`; ours `WorkflowTerminateOptions { reason, details, rpc_options }` (`packages/client/options.blood:598`), carried by `WorkflowHandle.terminate` (`packages/client/workflow_handle.blood:550`, which also carries `first_execution_run_id`) |
| `TriggerScheduleInput` | matched — their `interceptors.rs:1120`; ours `ScheduleHandle.trigger(overlap_policy, opts: TriggerScheduleOptions)` (`packages/client/schedule_handle.blood:144`; `TriggerScheduleOptions` at `packages/client/schedule.blood:332`) |
| `UnpauseScheduleInput` | matched — their `interceptors.rs:1108`; ours `ScheduleHandle.unpause(note, opts: UnpauseScheduleOptions)` (`packages/client/schedule_handle.blood:129`; `UnpauseScheduleOptions` at `packages/client/schedule.blood:321`) |
| `UpdateScheduleInput` | matched — their `interceptors.rs:1064`; ours `ScheduleHandle.update(rpc_options, updater)` (`packages/client/schedule_handle.blood:65`) — describe, apply, send; their handle method (`schedules.rs:1160`) does the same |
| `UpdateWithStartWorkflowInput` | matched — their `interceptors.rs:817`; ours `UpdateWithStartCall` (`packages/client/multi_op_rpc.blood:92`) — every DECLARED field of their input has a carrier (the workflow/update via the definitions, the args via the inputs, the controls via `start.rpc_options`); the OPTIONS STRUCT's own gap (four fields) is stated on the `WorkflowUpdateWithStartOptions` row |
| `UpdateWithStartWorkflowOutput` | matched — their `interceptors.rs:895`; ours `Client.start_update_with_start_workflow` returns a `WorkflowUpdateHandle` carrying `workflow_id`, `update_id`, `run_id`, `known_outcome` (`packages/client/multi_op_rpc.blood:161`; `packages/client/update_handle.blood:77`) |
| `WorkerPluginData` | deferred — n/a: upstream's `WorkerPluginData` is an opaque `Any + Send + Sync` marker trait for worker-plugin propagation data carried THROUGH the client; Blood has no `Any` and no opaque marker |
| `WorkflowUpdateWithStartOptions` | different — **partial** (audited 2027-01-02): their `options_structs.rs:624` carries 20 fields; ours `UpdateWithStartCall` (`packages/client/multi_op_rpc.blood:92`) + `WorkflowStartOptions` (`packages/client/options.blood:300`) carry 16 of them. **Missing:** `links`, `completion_callbacks`, `priority`, `versioning_override` (the last dated at `packages/client/multi_op_rpc.blood:158`). The split (start options + `update_id` / `update_header`) is right; the option set is not full |

### Divergences (dated 2027-01-02, amended 2027-01-02)

1. **The client crate's "105 deferred" was 46 false absences + 59 real ones.** The audit tool
   matches identifiers; the port serves 46 of those roles under other names. The `interceptors.rs`
   module is the bulk of it — **35 of its 54 names are ported** (24 under another name, 11
   inline), and only the 5 traits, the 4 async-activity inputs and the 10 Nexus structs are
   absent. The port's own docs/API-AUDIT.md §5.1 "Where the client crate's 105 remaining types
   are" table (which reads `interceptors.rs` 54 / 0 ported / 54 deferred) **over-reports
   absence**; it is restated there as a role-level view alongside the name-level one.
2. **A port type in a different package is not a gap.** `Slot` is ported as
   `temporalio.core.WftSlot`, and the tool's "ours" surface is per-namespace, so a client-crate
   search never sees it. The tool's denominator is per-crate while the port's surface is
   per-package (the tool's own §0.1 limit 3) — this is the same limit, seen from the other side.
3. **A `service` can stand in for a trait object, and the name changes with it.** Upstream's
   `CallbackBasedGrpcService` is a `tower::Service` override; the port's `GrpcCaller` is a
   `shareable service` with a `Scripted` layer. The ROLE is preserved; the spelling is not, and
   a name-level audit cannot see it.
4. **The interceptor chain's absence does not make its input structs absent.** Upstream's
   `*Input` / `*Output` structs exist to feed `ClientInterceptor`; the port has no chain, but it
   has the *operations*, with the input carried by an options struct and the output by a typed
   return value. **The chain is deferred (dated, standing); the operations are ported.**
5. **2027-01-02 (branch `feat/logged-renames`) — the audit re-tried all 46 claims, and the
   tool now LOGS 43 of them and prints its basis.** Each of the 46 was read on both sides
   (their definition in `~/Projects/sdk-rust/crates/client/src`, ours at a file:line) against
   three tests: same observable contract / reachable from the public surface / no missing
   capability. Result: **43 logged, 3 partial, 0 rejected** — the partials are
   `ListSchedulesStream` (their `schedules.rs:445` lazy per-item `Stream`; ours eager
   `Vec<ScheduleSummary>`, all-or-error), `PayloadLimitsClient` (their every-request generated
   validation over blob AND memo classes; ours three explicit worker blob sites + a heartbeat
   warn path), and `WorkflowUpdateWithStartOptions` (their 20 fields; ours carries 16 —
   `links`, `completion_callbacks`, `priority`, `versioning_override` missing). `tools/api-audit-count.py`
   gains a `LOGGED_RENAMES` map carrying the 43 (explicit upstream→ours pairs, file:line on
   both sides in the ledger above — never a guess), and its report + `--json` now print the
   **basis** of every credited name (by-name vs by-logged-rename, per crate), so the coverage
   percentage is never a bare number. `--self-test` gains two teeth: a `LOGGED_RENAMES` entry
   with no `matched` ledger row can't be credited, and dropping one entry visibly moves the
   percentage. Figures: client **74 / 179 = 41.3 % → 117 / 179 = 65.4 %**, total
   **192 / 452 = 42.5 % → 235 / 452 = 52.0 %** (the pre-audit 67.0 % estimate counted the 3
   partials as full). Also this date: bucket (b) was audited — **4 verified** (reason
   corrected: a std channel seam ×3 — keep-alive knob / resolver hook / CONNECT connector — and
   a replacement seam ×1; NOT collections: none of the 14 is a HashMap-of-anything, an
   `Arc<dyn Any>` or a heterogeneous map), **10 refuted** (9 already expressible → bucket c,
   `ListActivitiesStream` a boxed-`Stream` trait object → bucket d); buckets restated to
   **46 / 4 / 40 / 15 = 105**.

## Standalone activity surface (2027-01-02, `feat/standalone-activity`)

The client-facing layer over the activity RPCs. Every flip below is a **booking, not a
landing**: the scripted tests pin the request shape and the default-converter decode; they do
not claim the interceptor chain, external storage, or a transforming codec.

### Divergences (dated 2027-01-02)

1. **No `ActivityDefinition` type parameter.** `ActivityHandle` stores the activity id and an
   optional run id. `result` / `input` / `outcome` are generic over `std.Json` at the call.
   `get_activity_handle` and `get_untyped_activity_handle` return the same value. Their split
   exists so a typed handle's `result` returns `ActivityT::Output`.
2. **`ActivityCloseTimeouts` is duplicated in the client package.** Their type lives in
   common-wasm. This port already placed a copy in `temporalio.workflow`. The client does not
   depend on the workflow package, so `activity_options.blood` keeps the client-facing copy.
   Same variants.
3. **`search_attributes` is `Vec<SearchAttributeField>`**, the split `WorkflowStartOptions`
   already uses, not their typed `SearchAttributes`.
4. **Unrepresentable timeouts are clamped**, not reported as `StartActivityError.Other`.
   `duration_to_proto_duration` clamps; their `TryInto` can fail.
5. **`last_worker_identity` returns `Some` when the string is non-empty.** Their method is
   `is_empty().then_some(...)`, which is the inverse of the doc comment and of
   `canceled_reason`. The bug is not copied.
6. **`ListActivitiesStream` is an eager `Vec`.** Their type is `Pin<Box<dyn Stream>>`. Blood
   has no trait-object stream. `Client.list_activities` follows pages. The raw one-page RPC
   stays `Client.list_activity_executions`.
7. **`ActivityExecutionInfoLike` is not a type.** The shared accessors are methods on both
   structs. No service stand-in.
8. **External storage and a transforming codec are not applied.** `retrieve_external_payloads`
   is not ported. `PayloadCodec` is identity or failing, so a Failure-tree codec walk would not
   change bytes. The three `activity_handle.rs` tokio tests are deferred for that reason rather
   than rewritten as weaker identity-codec tests.
9. **`ActivityContext.cancelled` / `record_heartbeat` are not ported**
   (`packages/sdk/activities.blood`). `Worker.run_until_completions` counts workflow completions
   only, and `RegisteredActivity.run` is not Shareable, so the worker cannot be forked beside
   `ActivityHandle.result` (`packages/sdk/worker.blood`, `lang_loop`). That is why
   `get_result` / `describe` / `cancel` / `terminate` stay deferred. `list_and_count` does not
   read the worker; it landed without one (20 consecutive targeted runs, 2027-01-02).
10. **`ActivityHandle.new` is public.** Theirs is `pub(crate)`. Blood has no crate-private
    visibility; `WorkflowHandle.new` is already public.


### Names ported under their own name

These 15 left the 105-name ledger. That ledger's `matched` rows are the logged
renames `tools/api-audit-count.py` equates with `AUDITED_RENAMES`; a by-name
landing cannot sit there without a tools/ edit this lane does not own. The
header below is still a name-unit table (`upstream name` plus a parenthetical),
so `count-parity` counts the rows. Each flip is a booking, not a landing.

| upstream name (ported 2027-01-02) | status |
|---|---|
| `ActivityCancelOptions` | matched — booking, not a landing (2027-01-02): `{ reason }`, their default empty string (`activity_options.blood`); `ActivityHandle.cancel` sends it |
| `ActivityCountOptions` | matched — booking, not a landing (2027-01-02): their empty struct (`activity_options.blood`); `Client.count_activities` takes it. The raw RPC remains `Client.count_activity_executions` |
| `ActivityDescribeOptions` | matched — booking, not a landing (2027-01-02): the four include flags, default false (`activity_options.blood`); `ActivityHandle.describe` copies them onto `DescribeActivityExecutionRequest` |
| `ActivityExecutionCount` | matched — booking, not a landing (2027-01-02): `{ count, groups }` + `from_response` (`activity_info.blood`); `Client.count_activities` returns it. A negative proto count is 0, matching `WorkflowExecutionCount` |
| `ActivityExecutionInfo` | matched — booking, not a landing (2027-01-02): wrapper over `ActivityExecutionListInfo` with the eight accessors (`activity_info.blood`); `Client.list_activities` builds one per execution |
| `ActivityExecutionStatus` | matched — booking, not a landing (2027-01-02): client enum + `from_proto` / `from_raw` (`activity_status.blood`), including proto `Unknown(n)` → unit `Unknown`. Read-only; their `From` has no `to_proto` |
| `ActivityIdConflictPolicy` | matched — booking, not a landing (2027-01-02): `Fail` (default) / `UseExisting` + `to_proto` (`activity_options.blood`); `Client.start_activity` sends it |
| `ActivityIdReusePolicy` | matched — booking, not a landing (2027-01-02): `AllowDuplicate` (default) / `AllowDuplicateFailedOnly` / `RejectDuplicate` + `to_proto` (`activity_options.blood`); `Client.start_activity` sends it |
| `ActivityInteractionError` | matched — booking, not a landing (2027-01-02): `NotFound` / `PayloadConversion` / `Rpc` / `Other` + `from_status` (`errors.blood`). `Other` is a message, not `Box<dyn Error>` — the house reduction. `describe` / `cancel` / `terminate` return it |
| `ActivityListOptions` | matched — booking, not a landing (2027-01-02): their empty struct (`activity_options.blood`); `Client.list_activities` takes it. The page size stays the server default (`0`), matching their request |
| `ActivityResultError` | matched — booking, not a landing (2027-01-02): the variants + `from_status` (`errors.blood`). `result` builds `Cancelled` / `Terminated` / `ActivityFailed`; `TimedOut` is on the enum and, as upstream, `result` does not construct it |
| `ActivityStartOptions` | matched — booking, not a landing (2027-01-02): every field (`activity_options.blood`), defaults matching their builder; `Client.start_activity` sends them. `search_attributes` is the port's `SearchAttributeField` list, not their typed `SearchAttributes` |
| `ActivityTerminateOptions` | matched — booking, not a landing (2027-01-02): `{ reason }`, their default empty string (`activity_options.blood`); `ActivityHandle.terminate` sends it |
| `PendingActivityState` | matched — booking, not a landing (2027-01-02): client enum + `from_proto` / `from_raw` (`activity_status.blood`); `ActivityExecutionDescription.run_state` uses it |
| `StartActivityError` | matched — booking, not a landing (2027-01-02): `AlreadyStarted` only when the `ActivityExecutionAlreadyStartedFailure` detail decodes (`errors.blood`); a bare `AlreadyExists` stays `Rpc`. `Client.start_activity` returns it |

### Legs

| leg | status |
|---|---|
| `activity_start_options_defaults_match_their_builder` | matched — their builder defaults; no upstream `#[test]` name (the `Default` derives are the contract) |
| `activity_close_timeouts_split_both_bounds` | matched — `schedule_to_close` / `start_to_close` |
| `activity_describe_cancel_terminate_options_default_empty` | matched — include flags false, reasons empty |
| `priority_round_trips_and_treats_proto_zero_as_inherit` | matched — their `From` both ways; zero proto field is `.None` |
| `activity_execution_status_maps_every_proto_value_and_unknown` | matched — `From<ProtoActivityExecutionStatus>`, including `Unknown` |
| `pending_activity_state_maps_every_proto_value_and_unknown` | matched — `From<ProtoPendingActivityState>`, including `Unknown` |
| `start_activity_error_decodes_already_started_and_leaves_a_bare_already_exists_as_rpc` | matched — their `From<Status>` for `StartActivityError` |
| `activity_interaction_and_result_errors_map_not_found` | matched — their `From<Status>` for the two handle errors |
| `start_activity_sends_the_options_and_returns_the_run_id` | matched — `StartActivityExecution` field copy, scripted |
| `start_activity_with_an_empty_run_id_leaves_the_handle_unpinned` | matched — empty `run_id` is `.None` |
| `get_activity_handle_and_untyped_handle_do_not_call_the_server` | matched — construction only; their phantom type parameter is not a call |
| `result_polls_again_when_the_outcome_is_none_then_decodes_the_payload` | matched — their poll loop, scripted |
| `result_maps_canceled_terminated_and_failed_and_an_unpinned_run_sends_an_empty_run_id` | matched — `CanceledFailureInfo` to `Cancelled`; empty run id on the wire |
| `result_maps_terminated_and_a_plain_failure_and_not_found` | matched — `Terminated` / `ActivityFailed` / `NotFound` |
| `describe_sends_the_include_flags_and_reads_status_input_and_outcome` | matched — describe request flags and the accessors, default converter |
| `describe_without_info_is_other_and_a_negative_attempt_is_zero` | matched — missing `info` is `Other`; negative attempt is 0 |
| `cancel_and_terminate_send_the_reason_identity_and_a_request_id` | matched — reason, identity, generated request id |
| `list_activities_follows_pages_and_count_activities_wraps_groups` | matched — eager page follow + `ActivityExecutionCount.from_response` |
| `activity_execution_info_status_unknown_and_missing_type_are_the_fallbacks` | matched — unknown status, empty type name |
| `result_decodes_failure_attributes_with_codec` | deferred — `PayloadCodec` has no transforming codec (their `XorCodec`); an identity-codec assertion would pass even if decode were skipped |
| `describe_decodes_failure_attributes_with_codec` | deferred — same `XorCodec` / Failure-tree codec walk |
| `describe_leaves_references_to_the_accessor_that_reads_them` | deferred — `retrieve_external_payloads` / `ExternalStorageError::NotConfigured` not ported |
| `standalone_activity_tests.rs::get_result` | deferred — `Worker.run_until_completions` counts workflow completions only, and `RegisteredActivity.run` is not Shareable (`packages/sdk/worker.blood` `lang_loop`), so the worker cannot run beside `ActivityHandle.result` |
| `standalone_activity_tests.rs::describe` | deferred — same worker gap; the leg asserts `Completed` after the worker finishes the activity |
| `standalone_activity_tests.rs::cancel` | deferred — same worker gap, plus `ActivityContext.cancelled` and `ActivityContext.record_heartbeat` are not ported (`packages/sdk/activities.blood`); `wait_for_cancel` needs both |
| `standalone_activity_tests.rs::terminate` | deferred — same `ActivityContext.cancelled` / `record_heartbeat` |
| `standalone_activity_tests.rs::list_and_count` | matched — 20 consecutive targeted runs, 2027-01-02. Their `run_test` starts a worker; the assertions do not read it, so this leg does not fork one (divergence 9) |

## The `search_attributes` module — the typed collection, keys, updates, `Timestamp` (2027-01-02, branch `feat/search-attributes`)

The 45-leg `search_attributes` cluster (`crates/common-wasm/src/search_attributes.rs` @ 5aee6c9)
lands as a module: **`packages/common/search_attributes.blood`** — the typed `SearchAttributes`
collection, the typed `SearchAttributeKey<T>` (+ its seven constructors), `SearchAttributeUpdate`,
the `SearchAttributeValue` trait (six impls: bool, i64, f64, str, Vec<str>, Timestamp), the
`SearchAttributeError` enum and the SDK-owned `Timestamp` newtype — plus the client's conversion
wiring, **`encode_typed_search_attributes`** (`packages/client/client.blood`: the module owns the
collection → entries pass, the existing `encode_search_attributes` codec pass is unchanged; one
wiring test in `client_lib_tests.blood`).

**The booking arithmetic: 44, not 45.** `decode_garbage_json_data` was ALREADY booked (the
leg-adjudication table's `different` row — the module's decode purely delegates to the JSON
converter, which `payload_tests.blood` asserts), so its row stays and this section books the
other 44. Three rows are RETIRED here (their prose is their history): the leg-inventory cluster
row ("the `search_attributes` legs — 45 fns … deferred — the `SearchAttributes` wire type: the
port carries search attributes only as proto fields (the failure/history_json paths), no module
for these legs to test") and the leg-adjudication named-deferred rows for
`timestamp_to_prost_round_trips` (the `Timestamp` newtype blocker), `search_attribute_keys_have_replay_stable_order`
(the sorted `keys()` blocker), `search_attributes_equality` (the typed wire-type blocker) and
`search_attribute_update_accessors` (the `SearchAttributeUpdate` blocker) — every blocker named
by those rows has now landed. The join takes the FIRST row citing a fn, so the retired rows had
to go or the four fns would stay booked-as-deferred.

### Divergences (dated 2027-01-02)

1. **Their `SearchAttributeValue` is a SEALED trait** (`mod private::Sealed` + impls). Blood
   traits have no supertraits, so `Sealed` has no counterpart name (it stays deferred in
   docs/API-AUDIT.md) and the ported trait is OPEN; the six impls are the contract.
2. **Their `From` impls become free functions.** `From<prost_types::Timestamp>` /
   `From<Timestamp> for prost_types::Timestamp` / `From<SystemTime>` / `TryFrom<Timestamp> for
   SystemTime` are `Timestamp.from_prost` / `Timestamp.to_prost` / `timestamp_from_system_time` /
   `timestamp_to_system_time` — Blood has no `From` trait, and one free function per source type
   is the idiom. The SystemTime role is `std.time.Timestamp` — the same equation `wkt.blood`'s
   `proto_ts_to_system_time` / `system_time_to_proto_ts` make; the house equation for their
   `TryFrom`'s `Err` is `.None`, not `.Err`. The two `SearchAttributes::from_proto` shapes (their
   `&Proto` method and their `From<Proto>`) are `from_proto` / `from_proto_owned`.
3. **Their methods on the key/update are free functions.** Blood has no inherent impl blocks:
   `value_set` / `try_value_set` / `value_unset` / `name` / `indexed_value_type` are
   `SearchAttributeKey.<fn>`, and `name` / `is_unset` are `SearchAttributeUpdate.<fn>` (the
   `RawValue.empty` / `Memo.get` house idiom).
4. **Their `value_set` PANICS where the port FAILS** (`.expect` → `fails { SearchAttributeError }`)
   — the 2027-01-01 panic-to-fail mapping (`EventGroup.with_label`'s precedent). `try_value_set`
   keeps their Result form. The two `value_set_panics_*` legs are the section's only `different`
   verdicts.
5. **Their `Timestamp` Display falls back outside chrono's range; the port's `std.Show` falls back
   against `std.time`'s coverage (1677–2262), which is NARROWER** — a structural difference, not a
   choice: the fallback shape (`Timestamp(seconds, nanos)`) is theirs.
6. **The RFC3339 wire form is nine fractional digits, hand-formatted.** Their chrono
   `SecondsFormat::Nanos` always emits `.000000000`–`.999999999`; `std.time.format_rfc3339` is the
   SHORTEST form that names the instant (`.5`, not `.500000000`), so the port builds the nine-digit
   form from the civil date + time. Out-of-range instants fail with `InvalidTimestamp` — their
   `DateTime::from_timestamp` failure — at `std.time`'s range bound.
7. **Their backing store is a `BTreeMap<String, Payload>`; the port's `fields` is a sorted `Vec`
   of the generated keyed-entry with last-wins deduplication** — the same observables (lexicographic
   `keys()`, order-independent `==`, one entry per key) that the generated proto's own writer
   relies on. `Timestamp` is affine, not `Copy` (their derive is `Clone`, not `Copy`) — recorded
   in `blood-lint.json`.
8. **Their `get` logs a `warn!` on a failed deserialize; the port returns `.None` silently** —
   `try_get` is the explicit-error entry point, and Blood's `std.Log` is a service the collection
   does not need.
9. **Their key names are `&'static str` (const-constructible); the port's is a `view str`** — the
   same lifetime shape (the view borrows the caller's text), and the key is `@derive(Copy)` like
   theirs. Dynamic key names ride `SearchAttributes.raw_payload` as the untyped escape hatch.

### The 44 legs — `crates/common-wasm/src/search_attributes.rs` (42 matched, 2 different)

| their leg | ours | status |
|---|---|---|
| `crates/common-wasm/src/search_attributes.rs::round_trip_bool` | `packages/common/search_attributes_tests.blood::round_trip_bool` | matched — the payload carries `encoding: json/plain` + `type: Bool`; decodes to `true` |
| `crates/common-wasm/src/search_attributes.rs::round_trip_int` | `packages/common/search_attributes_tests.blood::round_trip_int` | matched — `type: Int`; −42 round-trips |
| `crates/common-wasm/src/search_attributes.rs::round_trip_double` | `packages/common/search_attributes_tests.blood::round_trip_double` | matched — `type: Double`; 1.23 within EPSILON |
| `crates/common-wasm/src/search_attributes.rs::round_trip_keyword` | `packages/common/search_attributes_tests.blood::round_trip_keyword` | matched — `type: Keyword`; "hello" round-trips |
| `crates/common-wasm/src/search_attributes.rs::round_trip_text` | `packages/common/search_attributes_tests.blood::round_trip_text` | matched — `type: Text`; the long-text value round-trips |
| `crates/common-wasm/src/search_attributes.rs::round_trip_datetime` | `packages/common/search_attributes_tests.blood::round_trip_datetime` | matched — the wire form is the nine-digit RFC3339 STRING (the JSON text ends `Z`, contains `T`); seconds/nanos survive the payload AND the typed collection's `get` |
| `crates/common-wasm/src/search_attributes.rs::round_trip_datetime_no_nanos` | `packages/common/search_attributes_tests.blood::round_trip_datetime_no_nanos` | matched — the epoch zero round-trips |
| `crates/common-wasm/src/search_attributes.rs::round_trip_keyword_list` | `packages/common/search_attributes_tests.blood::round_trip_keyword_list` | matched — `type: KeywordList`; `["a","b","c"]` round-trips |
| `crates/common-wasm/src/search_attributes.rs::typed_search_attributes_new_and_get` | `packages/common/search_attributes_tests.blood::typed_search_attributes_new_and_get` | matched — six typed attributes; `len` 6, `!is_empty`, each key's typed `get` |
| `crates/common-wasm/src/search_attributes.rs::to_proto_from_proto_round_trip` | `packages/common/search_attributes_tests.blood::to_proto_from_proto_round_trip` | matched — the proto round-trip keeps both typed `get`s |
| `crates/common-wasm/src/search_attributes.rs::value_unset_removes_entry` | `packages/common/search_attributes_tests.blood::value_unset_removes_entry` | matched — a set-then-unset construction is empty; `get` is `.None` |
| `crates/common-wasm/src/search_attributes.rs::keyword_vs_text_disambiguation` | `packages/common/search_attributes_tests.blood::keyword_vs_text_disambiguation` | matched — the `type` metadata separates Keyword from Text on equal values; both keys' `indexed_value_type` pinned |
| `crates/common-wasm/src/search_attributes.rs::get_returns_none_for_missing_key` | `packages/common/search_attributes_tests.blood::get_returns_none_for_missing_key` | matched — a default collection; their `warn!` is divergence 8, the `.None` observable is theirs |
| `crates/common-wasm/src/search_attributes.rs::get_returns_none_for_type_mismatch` | `packages/common/search_attributes_tests.blood::get_returns_none_for_type_mismatch` | matched — a bool payload read through an i64 key degrades to `.None`, no failure |
| `crates/common-wasm/src/search_attributes.rs::updates_to_proto_includes_empty_payload_for_unset` | `packages/common/search_attributes_tests.blood::updates_to_proto_includes_empty_payload_for_unset` | matched — the unset entry carries an EMPTY payload (no data, no metadata) — their `unwrap_or_default()` |
| `crates/common-wasm/src/search_attributes.rs::contains_key_returns_true_when_present` | `packages/common/search_attributes_tests.blood::contains_key_returns_true_when_present` | matched — the present key is contained |
| `crates/common-wasm/src/search_attributes.rs::timestamp_rfc3339_format` | `packages/common/search_attributes_tests.blood::timestamp_rfc3339_format` | matched — the zero-nano case emits NINE fractional digits (`.000000000Z`), not the shortest form: the test pins the full RFC3339 string (the epoch-1.7e9-second instant) and the port's hand-formatted output equals it — divergence 6's hand-formatted form IS chrono's `SecondsFormat::Nanos` output |
| `crates/common-wasm/src/search_attributes.rs::timestamp_rfc3339_with_nanos` | `packages/common/search_attributes_tests.blood::timestamp_rfc3339_with_nanos` | matched — the `.500000000Z` form; the parse round-trips seconds/nanos |
| `crates/common-wasm/src/search_attributes.rs::search_attribute_update_accessors` | `packages/common/search_attributes_tests.blood::search_attribute_update_accessors` | matched — `name` + `is_unset` on both the set and the unset update |
| `crates/common-wasm/src/search_attributes.rs::timestamp_from_prost_types` | `packages/common/search_attributes_tests.blood::timestamp_from_prost_types` | matched — the `From<prost>` pair (divergence 2's free functions); seconds/nanos survive both directions |
| `crates/common-wasm/src/search_attributes.rs::timestamp_from_system_time` | `packages/common/search_attributes_tests.blood::timestamp_from_system_time — std.time.Timestamp is the SystemTime role` | matched — the `From<SystemTime>` + `TryFrom` pair (divergence 2): 1_700_000_000s + 123_456_700ns round-trips through the `std.time` equation |
| `crates/common-wasm/src/search_attributes.rs::timestamp_pre_epoch_normalized` | `packages/common/search_attributes_tests.blood::timestamp_pre_epoch_normalized` | matched — 1.25s before epoch normalizes to `{ seconds: -2, nanos: 750_000_000 }` (the port reuses `wkt.blood`'s `split_nanos`); `TryFrom` returns the instant |
| `crates/common-wasm/src/search_attributes.rs::timestamp_pre_epoch_exact_second` | `packages/common/search_attributes_tests.blood::timestamp_pre_epoch_exact_second` | matched — exactly 5s before epoch is `{ seconds: -5, nanos: 0 }`; the instant returns |
| `crates/common-wasm/src/search_attributes.rs::timestamp_pre_epoch_rfc3339_round_trip` | `packages/common/search_attributes_tests.blood::timestamp_pre_epoch_rfc3339_round_trip` | matched — the pre-epoch instant `{ -2, 750_000_000 }` survives the RFC3339 wire |
| `crates/common-wasm/src/search_attributes.rs::value_set_panics_on_nan` | `packages/common/search_attributes_tests.blood::value_set_panics_on_nan` | different — their `#[should_panic]`; Blood FAILS instead of trapping (divergence 4, the 2027-01-01 panic-to-fail mapping); the test pins the `InvalidPayload` failure and its message head |
| `crates/common-wasm/src/search_attributes.rs::value_set_panics_on_infinity` | `packages/common/search_attributes_tests.blood::value_set_panics_on_infinity` | different — same panic-to-fail mapping; the `Infinity` value fails the same way |
| `crates/common-wasm/src/search_attributes.rs::try_value_set_returns_error_on_nan` | `packages/common/search_attributes_tests.blood::try_value_set_returns_error_on_nan` | matched — the Result form is `.Err` (their leg keeps its shape) |
| `crates/common-wasm/src/search_attributes.rs::try_value_set_returns_error_on_infinity` | `packages/common/search_attributes_tests.blood::try_value_set_returns_error_on_infinity` | matched — `.Err` on `Infinity` |
| `crates/common-wasm/src/search_attributes.rs::round_trip_empty_string` | `packages/common/search_attributes_tests.blood::round_trip_empty_string` | matched — the empty string round-trips through Keyword |
| `crates/common-wasm/src/search_attributes.rs::round_trip_empty_keyword_list` | `packages/common/search_attributes_tests.blood::round_trip_empty_keyword_list` | matched — the empty list round-trips through KeywordList |
| `crates/common-wasm/src/search_attributes.rs::round_trip_large_int_boundaries` | `packages/common/search_attributes_tests.blood::round_trip_large_int_boundaries` | matched — `i64::MAX`, `i64::MIN`, 0 all round-trip |
| `crates/common-wasm/src/search_attributes.rs::decode_missing_encoding_metadata` | `packages/common/search_attributes_tests.blood::decode_missing_encoding_metadata` | matched — a payload with no `encoding` metadata fails the bool decode (the delegated JSON converter's failure) |
| `crates/common-wasm/src/search_attributes.rs::decode_wrong_encoding_metadata` | `packages/common/search_attributes_tests.blood::decode_wrong_encoding_metadata` | matched — `binary/plain` data fails the json/plain decode |
| `crates/common-wasm/src/search_attributes.rs::search_attribute_keys_have_replay_stable_order` | `packages/common/search_attributes_tests.blood::search_attribute_keys_have_replay_stable_order` | matched — a from-proto over a zebra/alpha/middle wire yields lexicographic `keys()` (divergence 7's sorted store is their BTreeMap's order) |
| `crates/common-wasm/src/search_attributes.rs::raw_payload_returns_payload` | `packages/common/search_attributes_tests.blood::raw_payload_returns_payload` | matched — the raw payload is returned for a present key (non-empty data), `.None` for an absent one |
| `crates/common-wasm/src/search_attributes.rs::into_proto_moves_without_clone` | `packages/common/search_attributes_tests.blood::into_proto_moves_without_clone` | matched — the move shape carries the one entry |
| `crates/common-wasm/src/search_attributes.rs::search_attribute_key_is_copy` | `packages/common/search_attributes_tests.blood::search_attribute_key_is_copy` | matched — the ported key is `@derive(Copy)` over a `view str` (divergence 9): a second binding reads the same name |
| `crates/common-wasm/src/search_attributes.rs::timestamp_new_clamps_negative_nanos` | `packages/common/search_attributes_tests.blood::timestamp_new_clamps_negative_nanos` | matched — negative nanos clamp to 0 |
| `crates/common-wasm/src/search_attributes.rs::timestamp_new_clamps_excessive_nanos` | `packages/common/search_attributes_tests.blood::timestamp_new_clamps_excessive_nanos` | matched — 2e9 nanos clamp to `MAX_NANOS` |
| `crates/common-wasm/src/search_attributes.rs::timestamp_to_prost_round_trips` | `packages/common/search_attributes_tests.blood::timestamp_to_prost_round_trips` | matched — `to_prost` pins the wire fields; `from_prost` returns an equal `Timestamp` |
| `crates/common-wasm/src/search_attributes.rs::apply_inserts_and_removes` | `packages/common/search_attributes_tests.blood::apply_inserts_and_removes` | matched — `apply` replaces the value, then the unset removes it (the collection is empty) |
| `crates/common-wasm/src/search_attributes.rs::from_owned_proto_moves_without_clone` | `packages/common/search_attributes_tests.blood::from_owned_proto_moves_without_clone` | matched — the owned-proto shape (divergence 2's `from_proto_owned`) reads the int key back |
| `crates/common-wasm/src/search_attributes.rs::search_attributes_equality` | `packages/common/search_attributes_tests.blood::search_attributes_equality` | matched — equal constructions are `==` under the port's order-independent store; a differing value is `!=` |
| `crates/common-wasm/src/search_attributes.rs::from_proto_trait_matches_from_proto_method` | `packages/common/search_attributes_tests.blood::from_proto_trait_matches_from_proto_method` | matched — the two `from_proto` shapes reconstruct EQUAL collections (divergence 2's two functions carry their two `From` impls' one observable) |

## The `failure_converter` residue — the survey (2027-01-02, branch `feat/failure-converter`)

MILESTONE C2 opens with the survey the cluster row stands for. The upstream file
(`crates/common-wasm/src/data_converters/failure_converter.rs` @ 5aee6c9, 2,474 lines)
declares **37 test fns**; the leg-inventory join confirms **5 are booked** (the decode core —
the `different` row above, carried by `packages/common/failure_tests.blood` under descriptive
names) and **32 are residue** — the cluster row's count is EXACT. None of the 32 is booked
elsewhere: the join gives all 32 bucket (v), and the port carries no test of any of their names
(the §115 name search is empty for them).

**Three survey findings, before any code:**

1. **`decode_garbage_json_data` is C1's, not this file's.** The job names it as a shape to
   verify; it lives in `crates/common-wasm/src/search_attributes.rs:1113` (the search-attributes
   module), and the leg-adjudication table already books it against the `payload_tests.blood`
   carrier (the module's decode purely delegates to the JSON converter). Nothing lands here for
   it; the failure_converter analogue of that error shape is `failed_error_conversion_message`
   ("Failed converting error to failure: …"), which this lane ports.
2. **The booked cause-chain leg is decode-only in substance.**
   `failure_converter_encodes_and_decodes_cause_chain` is one of the 5 decode-core legs, but its
   ENCODE side (`DefaultFailureConverter::new(true)` + `encode_common_attributes` — the
   stack-trace/message attachment into `encoded_attributes`) has no port assertion: the booked
   carrier tests the decode half. This lane lands the encode surface AND pins the round-trip as
   a second carrier under the upstream name; the booked row stays (the join books a fn once).
3. **The blocked leg is the only nexus-rpc-dependent one.** Seven of the eight nexus legs need
   only `NexusOperationError` (a common-wasm error.rs type) + `NexusOperationDecodeHint` (this
   file) + the encode surface — all portable. The eighth,
   `nested_nexus_failures_preserve_context_details_and_encoded_attributes`, needs
   `nexus_rpc::OperationError` / `nexus_rpc::HandlerError` / `OutgoingNexusError` — the
   nexus-rpc crate's typed error surface, which NEXUS-SCOPE phases with the typed SDK half.

**The 32 legs, pre-classified** (31 residue, 1 blocked; 0 landed — nothing in the 32 had landed
under any name):

| their leg | pre-classification | group / note |
|---|---|---|
| `nested_nexus_failures_preserve_context_details_and_encoded_attributes` | blocked — `nexus_rpc::OperationError` / `HandlerError` / `OutgoingNexusError` (NEXUS-SCOPE's phased typed surface) | nexus |
| `nexus_operation_errors_preserve_wrapper_metadata_and_normalized_cause` | residue — needs `NexusOperationError` + `NexusOperationDecodeHint::Failed` + the encode round-trip | nexus |
| `nexus_operation_cancellation_survives_outgoing_conversion` | residue — + `OutgoingWorkflowError::from(NexusOperationError)` + `as_cancelled` | nexus |
| `nexus_bare_failure_preserves_resolution_status` | residue — `NexusOperationDecodeHint::Cancelled` / `TimedOut` synthesize the resolution cause | nexus |
| `nexus_unwrapped_application_failure_retains_its_reason` | residue — the `Failed` hint over a bare application failure | nexus |
| `nexus_wrapped_resolution_retains_details_and_metadata` | residue — cancelled/timeout resolution carrying details | nexus |
| `nexus_payload_conversion_errors_use_generic_application_failure_encoding` | residue — `NexusOperationError::Serialization` → the generic encoding | nexus |
| `application_failures_preserve_nested_nexus_errors` | residue — the source-chain walk over a `NexusOperationError` node | nexus |
| `application_failures_preserve_metadata` | residue — the outgoing `ApplicationFailure` encode (type / non_retryable / category / details) | encode |
| `application_failures_encode_serializable_details_with_payload_converter` | residue — details through the payload converter | encode |
| `application_failures_surface_detail_encoding_errors_with_original_message` | residue — the `failed_error_conversion_message` fallback | encode |
| `application_failures_decode_details_through_payload_converter` | residue — the decoded `details<T>` accessor | encode/decode |
| `nested_application_failures_surface_detail_encoding_errors_in_fallback_failure` | residue — the nested-source fallback | encode |
| `application_failures_do_not_duplicate_their_source_as_cause` | residue — the cause-less source encode | encode |
| `application_failures_keep_special_causes_nested` | residue — a known-kind source encodes as the cause | encode |
| `application_failures_fall_back_to_source_error` | residue — the same walk, cause-before-encode asserted | encode |
| `application_failures_skip_generic_wrappers_around_known_causes` | residue — the generic-wrapper skip in `encode_application_failure_cause` | encode |
| `application_failures_serialize_unknown_nested_causes_as_application_failures` | residue — encode + decode symmetry over a generic inner cause | encode/decode |
| `start_failed_child_workflow_errors_fall_back_to_application_failures` | residue — `ChildWorkflowStartError::StartFailed` → the generic application failure | encode |
| `application_failures_decode_with_normalized_cause` | residue — the decoded app failure keeps its normalized cause | decode |
| `decoded_application_failures_preserve_cause` | residue — decode → re-encode round-trip (their `from_failure` bridge) | encode/decode |
| `application_failures_decode_wrapped_known_causes_without_collapsing_wrapper` | residue — a known-kind cause survives decoding unwrapped | decode |
| `activity_decode_hint_preserves_timeout_reason` | residue — `ActivityExecutionDecodeHint` + the activity failure metadata | hints |
| `activity_cancelled_decode_hint_adapts_expected_shape` | residue — the three cancelled-hint shapes (rstest family — one port test) | hints |
| `child_workflow_decode_hint_preserves_child_failure_proto` | residue — `ChildWorkflowExecutionDecodeHint` + the child proto metadata | hints |
| `child_workflow_execution_decode_hint_adapts_expected_cause` | residue — the two cause shapes (rstest family) | hints |
| `child_workflow_start_decode_hint_preserves_top_level_cancellation` | residue — `ChildWorkflowStartDecodeHint` | hints |
| `workflow_signal_decode_hint_recognizes_not_found` | residue — `WorkflowSignalDecodeHint` + the NotFound cause | hints |
| `cancel_external_workflow_decode_hint_recognizes_not_found` | residue — `CancelExternalWorkflowDecodeHint` + the NotFound cause | hints |
| `child_workflow_signal_decode_hint_preserves_failure_proto` | residue — the default (Failed) signal hint | hints |
| `outgoing_cancelled_activity_errors_encode_to_cancelled_failures` | residue — `OutgoingActivityError::Cancelled` → "Activity cancelled" + `CanceledFailureInfo` | outgoing activity |
| `outgoing_cancelled_activity_errors_encode_serializable_details_with_payload_converter` | residue — the cancellation details round-trip | outgoing activity |

The booking (one row per leg, `matched` / `different` / `deferred`) lands with the port in
§"The `failure_converter` residue — the booking" below; the leg-inventory cluster row
("the `failure_converter.rs` residue — 32 fns … deferred") retires there, prose preserved.
