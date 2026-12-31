# `crates/protos` + `grpc` — codegen evaluation

**2026-12-31.** `temporalio-protos` → Blood via `proto.gen`/`proto`/`grpc` v0.1.0 (blood v0.0.28, rev `c3b7430d145e`). Reference `~/Projects/sdk-rust`, read-only. Verified in a scratch app (`/private/var/.../opencode/proto-eval`) plus the pkg cache; no project files touched.

## Verdict: **codegen, not port** — hybrid only for ~1.2k LOC of hand-written glue

`proto.gen` is a real pure-Blood proto3 front end + deterministic generator, and `grpc` consumes its output natively, so the 103 vendored `.proto` files stay verbatim. **Correction to CLONE-MAP's "3.6k LOC generated-ish Rust":** `temporalio-protos/src` = 3,426 LOC, *all hand-written* (`protos/mod.rs` 3,260 = ~113 `impl` blocks in ~25 `sdk_helpers` submodules; `task_token.rs` 94; `utilities.rs` 54; `constants.rs` 11; `lib.rs` 11). **No generated Rust is checked in** — it lives in `OUT_DIR` behind `tonic::include_proto!`. Port target = ~3.4k LOC of glue, not generated code.

## 1. What sdk-rust does

`build.rs` (213 LOC): `tonic_prost_build` (prost+tonic), `build_server(false)`, `build_client` gated on feature `grpc-clients`, 13 root protos / 6 include roots, `pbjson_build` proto-JSON for `.temporal.api.{failure,common,enums,sdk}`, `derive_more::From` on 12 oneof wrappers + `Display` on 3 enums, serde derives on 32 package prefixes, `skip_debug` on `Payload`, optional `protox` → `descriptors.bin`.

`protos/` is six trees, **not submodules**: `api_upstream/` (a temporalio/api checkout with its own LICENSE/buf.yaml/cmd/openapi), `api_cloud_upstream/`, `testsrv_upstream/`, `local/temporal/sdk/core/*` (10 sdk-core `coresdk` files), `grpc/health/v1`, `google/rpc/status.proto`, `protoc-gen-openapiv2/options/*` — 103 files, 25,139 LOC, 1,195 messages, 131 enums, 5 services / 241 RPCs (WorkflowService 123, CloudService 95, OperatorService 15, TestService 6, Health 2). Exposed: `protos::{coresdk, temporal::api::*, google::rpc, grpc::health::v1}`, `TaskToken`, `constants`, `utilities`, 4 payload-key statics, and the `sdk_helpers` (payload ext traits, `Failure` ctors, history-event predicates, `sched_to_start`, `camel_case_to_screaming_snake`, `proto_ts_to_system_time`).

## 2. Blood's `proto.gen` surface

- **Entry points:** `build_schema{,_grpc}` / `build_one{,_grpc}` over `Vec<SourceFile>` (`.proto` text), `build_schema_from_descriptor(bytes)` over a binary `FileDescriptorSet` (so `protox`/`protoc` output is an alternative input), `generate_all{,_grpc}` / `generate_selected{,_grpc}` / `render_manifest`, plus `emit_proto_*`, `encode_descriptor_set`, `build_lock`/`check_breaking`. `caps: []`, dep `proto`. The CLI is **`bproto`, an app in the Blood repo (`apps/bproto`), not a package** — `blood build bproto.main -o target/bproto`, present at tag `v0.0.28`. Step 0 of the port.
- **Generated shape** (from `apps/bproto/tests/generated/`): open enums `Unknown(i32)` + `to_i32`/`from_i32` + `impl std.Default`; structs `@derive(std.Eq, std.Show, std.Default)` with `pub unknown: proto.UnknownFields` and free fns `encoded_len`/`write`/`encode`/`decode`/`merge_reader`; scalars → `i32/i64/u32/u64/f32/f64/bool/str/std.Vec<u8>`; message field → `std.Option<T>`; recursive → `std.Box<T>`; oneof → nested `pub enum Msg_Oneof`; map → synthetic `Msg_KEntry` + `std.Vec<Entry>` (+ lazy `std.BTreeMap` `Merger`).
- **`.grpc.blood` sidecar:** `<Msg>Decoder` + `impl grpc.Decoder<T>`, `pub trait <Svc>Server` with `rpc_*` / `_open` / `_message` / `_end` / `_close`, `pub struct <Svc>Client { pub channel }` with `<m>`, `<m>_with`, `<m>_reply`, `<m>_reply_with`, `<Svc>Dispatcher`; every method `needs { std.sys.Net, std.sys.Poll, std.sys.Clock, tls.Tls }`. Ratio: 60-LOC `buildlog.proto` → 608 `.pb.blood` + 857 `.grpc.blood`.

**Hard limits** (`parse.blood` / `validate.blood`): proto3 only (`:783`); `extend` (`:747`), `group`, `required`, explicit `default` all rejected. **Every `import` must resolve** (`resolve.blood:404` `E03 invalid_import`) and **unknown type refs are hard errors** (`:666`, `:719`) — **zero `google.protobuf` special-casing**, so well-known types must be supplied as ordinary `.proto` sources. Parenthesized / custom options *are* skipped (`parse_option_body` → brace-aware `skip_to_semicolon`): all 207 `(google.api.http)` + 96 openapiv2 + 88 `(temporal.api.protometa.v1.request_header)` parse fine, including the 103 aggregates containing inner semicolons. Caps: 8,192 files, depth 100.

## 3. `grpc` interop — the interceptor gap

`grpc` (`caps: [.Clock,.Fs,.Net,.Process,.Random,.Scheduler]`, deps `http`/`proto`/`tls`) is a full HTTP/2 stack: unary + all three streaming shapes, `Channel`, `ServerConnection`, `CallOptions` (`with_timeout_ms`, `with_deadline_unix_ns`, `with_compression`, `with_metadata`), `Metadata` (`append`, `append_bytes`, `get`, `get_bin`), `Status` (17 codes, `details()`/`with_details_bin` over `google.rpc.Status` + `Any`), gzip/deflate/zstd, h2c via `ChannelConfig.cleartext(host, port)` + `.with_private_ips()`, TLS 1.3 ALPN `h2` via `ChannelConfig.tls(host, port, roots)`.

Its README lists as **not supported**: *interceptors, retry, reconnect, connection pool, load balancing, health checking, reflection, per-call worker threads*; `Channel.failure()` is sticky and one connection multiplexes calls on caller poll turns. Temporal's client leans on tonic interceptors (`client-name`, `client-version`, `temporal-namespace`, `authorization`, long-poll timeouts) + `RawGrpcCaller` retry → a Blood wrapper fn assembling `Metadata` + `CallOptions` and calling `<method>_with`, wrapped in `schedule` retry, plus a channel-reopen policy. Design task, not a blocker.

## 4. Pipeline

```
sdk-rust/crates/protos/protos/**   copied verbatim (sdk-rust is MIT; vendored trees keep their own upstream licenses)
  + 6 patched/added .proto files   annotations + descriptor + field_mask (~165 LOC, §5)
      ↓ bproto generate --grpc --proto-path <staged-root> --out crates/protos/gen
  crates/protos/gen/**.pb.blood, **.grpc.blood, bproto.manifest   (checked in, DO NOT EDIT)
      ↓ blood check / blood test ; bproto check in CI
  crates/protos (hand-written: consts, task_token, utilities, payload ext, WKT helpers)
      ↓
  crates/client → temporal.api.workflowservice.v1.WorkflowServiceClient
```

`bproto` takes **one** `--proto-path`; sdk-rust uses six, so stage a merged root — the trees do not collide (`api_upstream/temporal/api/**` vs `local/temporal/sdk/core/**`, `grpc/health/v1`, `google/rpc/status.proto`).

## 5. Gap list

**Blockers for `bproto`** (all option/annotation files — zero wire impact), ~165 LOC total: `google/protobuf/descriptor.proto` (proto2 → `E05`; proto3 stub, ~60) · `google/api/annotations.proto` (`extend MethodOptions`; drop it, ~15) · `nexusannotations/v1/options.proto` (2× `extend`; ~20) · `temporal/api/protometa/v1/annotations.proto` (`extend`; ~15) · `protoc-gen-openapiv2/options/annotations.proto` (6× `extend`, cloudservice only; ~25) · `google/protobuf/field_mask.proto` (**not vendored**, 4 importers; add upstream proto3, ~30).

**Hand-port even with codegen** (~1.2k LOC Phase 1, ~3.8k full parity): WKT ergonomics — `prost_types::{Timestamp,Duration,Any}`, `proto_ts_to_system_time`, `opt_timestamp`/`opt_duration` → generated `google.protobuf.Timestamp {seconds,nanos}` + `std.time` bridges (~200) · `TaskToken` + `scheduled_event_id`, server-private token field 4 (~110, Phase 2+) · `utilities.rs` — `grpc.Status.details()` covers `decode_status_detail`/`encode_status_details`, `pack_any` needs a hand `Any` (~80) · `constants.rs` + 4 payload-key statics (~30) · proto-JSON (pbjson) is **not in `proto.gen`**; Phase 1 needs only a `Payload` `json/plain` codec via `std.json` (~150; full ~1,000) · `derive_more::From` on 12 oneof wrappers + `Display` on 3 enums → Blood has no `From`, add `from_variant` ctors (~200) · the ~25 `sdk_helpers` modules (113 impls, 3,260 LOC) are mostly core/worker-side; Phase 1 needs payload ext + `Failure` ctors + response unwraps (~400).

**Naming divergences to log** (wire-identical, 0 LOC): enum variants lose the proto prefix (`WORKFLOW_EXECUTION_STATUS_RUNNING` → `Running`); digit-leading variants get a `V` prefix; `UNKNOWN`→`Unknown_`; fields named `enum`/`in`/`self`/`type` emit as `r#enum`/`r#in`/`r#self`/`r#type`. Checked: 0 type-name and 0 enum-value collisions across all 1,250 distinct names.

## 6. What Phase 1 concretely needs

Scope: **58 files** (WorkflowService import closure) = 681 messages, 92 enums, 16.3k proto LOC → est. **70–85k generated `.pb.blood` + ~18k `.grpc.blood`** (123 methods). Full set: 103 files, 1,195 messages, 241 RPCs → est. 130–150k generated LOC.

1. Clone blood @ `v0.0.28`, `blood build bproto.main -o target/bproto` (no local checkout today).
2. Stage merged proto root + the 6 patches; `bproto generate --grpc`; commit `gen/` + `bproto.manifest`.
3. `crates/protos/package.blood`: `Dep { name: "proto", caps: [] }`, `Dep { name: "grpc", caps: [.Clock,.Fs,.Net,.Process,.Random,.Scheduler] }`, `Dep { name: "tls", caps: [.Fs] }`; `Grant`s at `workspace.blood` only.
4. Hand-write: payload-key consts, `Payload`/`Payloads` `json/plain` codec, `Timestamp`↔`std.time`.
5. `crates/client`: `ChannelConfig.cleartext("127.0.0.1", 7233).with_private_ips()`, `WorkflowServiceClient.new(channel)`, metadata `client-name` / `client-version` / `temporal-namespace` / optional `authorization`, `CallOptions.with_timeout_ms`.
6. Retry wrapper on `schedule` — sdk-rust's 7 retryable codes (DataLoss, Internal, Unknown, ResourceExhausted, Aborted, OutOfRange, Unavailable), 100 ms initial, ×1.7, jitter 0.2, 5 s max interval, 10 attempts / 10 s — plus channel reopen on sticky `Channel.failure()`.
7. Calls, all unary (no streaming in Phase 1): `StartWorkflowExecution`, `SignalWorkflowExecution`, `QueryWorkflowExecution`, plus `DescribeWorkflowExecution` / `GetWorkflowExecutionHistory` to observe completion. `PollWorkflowTaskQueue` long-poll is Phase 2.
8. Acceptance: `temporal server start-dev`, side by side with the Rust SDK.

**Measure first (risks):** (a) `blood check` wall-clock on ~85k generated LOC; (b) `bproto` diagnostics on the real tree (`E04 BloodNameCollision` predicted clean but unverified end-to-end); (c) `grpc`'s 4 MiB default envelope cap vs Temporal payload limits (sdk-rust ships `PayloadErrorLimits`) — raise via `with_envelope_limits`; (d) no reconnect in `grpc`, so `start-dev` restarts need explicit re-open.
