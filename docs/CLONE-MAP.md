# temporalio-sdk-blood — port map

Source: `~/Projects/sdk-rust` (temporalio/sdk-rust @ HEAD cloned 2026-12-31, read-only).
LOC are their `crates/*/src/**/*.rs`, for scale. Faithful-port project: naming and boundaries
follow theirs; see AGENTS.md.

| Crate (rust) | LOC | Blood crate | Plan |
|---|---|---|---|
| `temporalio-protos` | 103 .proto (25.1k) + 3.5k hand glue | `packages/protos` | **Decided 2026-12-31: codegen via `proto.gen`/`bproto --grpc`, not a port.** Generated code checked in + `bproto check` in CI. ~1.2k LOC hand glue (WKT bridges, `TaskToken`, `sdk_helpers`, proto-JSON). Blockers + workarounds in docs/protos-grpc-evaluation.md. |
| `temporalio-common` | 10,975 | `packages/common` | Mostly re-exports from `common-wasm` (below). Telemetry → `std.Log`+`metrics` (~80 shim). envconfig/external_storage/payload_limits deferred. |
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

- 2026-12-31 — Initial: no C-bridge crate (Blood compiles natively); `macros` → hand-rolled flat
  FSMs (faithful *behavior*, not syntax); wasm deferred.
- 2026-12-31 — tonic request extensions (`IsUserLongPoll` etc.) → explicit per-call options struct.
- 2026-12-31 — `service_override`/`callback_based` test seam → Blood `needs { }` service at the
  call layer (not pushed down into `grpc`).
- 2026-12-31 — High-level interceptor chain deferred (or reduced to 4 hooks) pending an `Any`
  erasure story; header injection maps to plain `grpc.CallOptions.with_metadata`.
- 2026-12-31 — `envconfig` deferred; Phase 1 reads `TEMPORAL_ADDRESS`/`TEMPORAL_NAMESPACE` via
  `std.sys.Env`.
- 2026-12-31 — gRPC retry/interceptor/reconnect/envelope-limit policy lives in `temporalio.client`
  (on `schedule`), not in the `grpc` package — `grpc` has no retry/reconnect (sticky
  `Channel.failure()` → retry loop must open a new Channel).
- 2026-12-31 — `tokio::time::advance` test idiom → `std.sim` / `std.sys.Clock.{Test,Fixed}`.- 2026-12-31 — generated protos are **wire-identical but name-shifted** (proto.gen rules):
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
- **Lint noise upstream:** 124 `unmarked_copy` advisories on generated decoders — belongs to
  `proto.gen`, not our tree; don't hand-edit `gen/`.
- 2026-12-31 — codegen: `grpc.health.v1` namespace collides with Blood's `grpc` package →
  post-generation rewrite to `grpc_health.v1` for Blood namespaces ONLY; wire paths
  (`/grpc.health.v1.Health/Check`) and proto package names unchanged. `--check` = generate →
  rewrite → diff (superset of `bproto check`).
- 2026-12-31 — codegen: coresdk `child_workflow` + `nexus` schemas CANNOT be skipped —
  `workflow_activation`/`workflow_commands` reference 6 of their types; fully-qualified
  generated refs would dangle. `external_data` + `core_interface` are skipped (unused; the
  latter is the C-bridge service).
