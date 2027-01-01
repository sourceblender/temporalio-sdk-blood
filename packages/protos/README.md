# `temporalio.protos` ← `temporalio-protos`

Vendored Temporal `.proto` trees plus the **checked-in `bproto` output** for the Phase-1
WorkflowService closure, the Phase-2 `coresdk` closure (core↔lang messages) and the gRPC
`Health` service. Ported from `temporalio/sdk-rust` `crates/protos` — see
[docs/CLONE-MAP.md](../../docs/CLONE-MAP.md) and
[docs/protos-grpc-evaluation.md](../../docs/protos-grpc-evaluation.md).

## Layout

| Path | What |
|---|---|
| `protos/` | 103 `.proto` files from `sdk-rust/crates/protos/protos`, **byte-identical** (six trees: `api_upstream`, `api_cloud_upstream`, `local`, `testsrv_upstream`, `grpc`, `google`, `protoc-gen-openapiv2`), plus the two upstream `LICENSE`/`README.md` files |
| `patches/` | 3 shadowed annotation schemas + 1 added `field_mask.proto` — see [patches/README.md](patches/README.md) |
| `tools/generate.sh` | stages a merged `--proto-path` root, overlays `patches/`, runs `bproto` into a work root, applies the namespace rewrite, installs/diffs `gen/` |
| `tools/closure.txt` | the 68 schemas `bproto` is asked to emit (WorkflowService closure + `coresdk` + `grpc.health.v1` + `google.rpc.Status` + `temporal.api.errordetails.v1`). **One relative path per line, no comments** — it is passed to `bproto` verbatim |
| `gen/` | **generated, DO NOT EDIT** — 68 `.pb.blood` + 2 `.grpc.blood` + `bproto.manifest` |
| `protos.blood` | hand-written glue for this package. Phase 1 WKT bridges, `TaskToken`, and payload-key constants currently live in `temporalio.common`; proto-JSON, oneof constructors, and `sdk_helpers` are still to land here |
| `protos_tests.blood` | smoke tests over the generated types |

Only `.proto` files (plus upstream `LICENSE`/`README.md`) were vendored; sdk-rust's copies of the
upstream Go tooling, CI workflows, WIT and generated OpenAPI documents were not.

## Pipeline

```sh
# one-time: bproto is an app in the Blood repo, not a package
git clone --depth 1 --branch v0.0.28 https://github.com/anomalyco/blood blood-src
cd blood-src && blood build bproto.main -o /path/to/bproto      # ~6 s

BPROTO=/path/to/bproto tools/generate.sh          # regenerate gen/
BPROTO=/path/to/bproto tools/generate.sh --check  # CI gate: verify gen/ byte for byte
```

`bproto 0.1.0`, built from blood `v0.0.28` (`c3b7430d145e`). No `blood load` is needed — building
from inside the checkout is enough. `protoc`/`buf` are not required (see `patches/README.md` for
why the descriptor-set route was not taken).

Two things changed in the script versus the first pipeline, both forced by Blood:

1. **A work root (`.work/`, gitignored).** `bproto` refuses to write into an `--out` directory
   whose manifest belongs to a different schema set, and the outputs now need a post-generation
   rewrite, so `bproto generate` always targets `.work/`; the result is then installed into
   `gen/` (generate mode) or `diff -r`'d against it (`--check`).
2. **`--check` no longer shells out to `bproto check`.** It regenerates from the staged protos,
   applies the rewrite and byte-compares with `gen/` — a strict superset of what `bproto check`
   did (it also covers the rewrite). `bproto check` still passes on `gen/` with the two health
   namespace rewrites reverted, which is how the rewrite was verified.

## What is generated

* Closure: 68 schemas = 57 (the WorkflowService closure: 58 vendored minus
  `google/protobuf/descriptor.proto` and `google/api/http.proto`, which are unreachable once the
  `extend` blocks are shadowed, plus the added `google/protobuf/field_mask.proto`) **+ 8 `coresdk`
  schemas + `grpc/health/v1/health.proto` + `google/rpc/status.proto` +
  `temporal/api/errordetails/v1/message.proto`** (both were already vendored; added to the closure
  2027-01-01).
* **99,449 LOC**: 80,377 `.pb.blood` + 19,072 `.grpc.blood`, 70 manifest rows.
* 1,107 `pub struct` / 154 `pub enum` / 1,228 distinct type names / 40 namespaces / 5,158 `pub fn`.
* `WorkflowService`: 123 RPCs → `WORKFLOW_SERVICE_METHODS: [proto.MethodDesc; 123]`,
  495 `WorkflowServiceClient.*` functions (`<m>`, `<m>_with`, `<m>_reply`, `<m>_reply_with`,
  plus `new`/`close`/`into_channel`), a `WorkflowServiceServer` trait and a
  `WorkflowServiceDispatcher<H>`.
* `Health`: 2 RPCs → `HEALTH_METHODS: [proto.MethodDesc; 2]`, `HealthClient.check` (unary) and
  `HealthClient.watch` → `HealthWatchStream` (`grpc.Channel.server_stream`; the first
  server-streaming RPC in this closure), a `HealthServer` trait and `HealthDispatcher<H>`.
* `bproto` reported **zero diagnostics** on the real tree — in particular **0 `E04`
  BloodNameCollision**.

### The `coresdk` closure (Phase 2)

`local/temporal/sdk/core/*` — all clean `proto3`, no `extend`, no shadow needed:

| Schema | Blood namespace | LOC |
|---|---|---|
| `workflow_activation/workflow_activation.proto` | `coresdk.workflow_activation` | 3,223 |
| `workflow_commands/workflow_commands.proto` | `coresdk.workflow_commands` | 4,368 |
| `workflow_completion/workflow_completion.proto` | `coresdk.workflow_completion` | 317 |
| `activity_task/activity_task.proto` | `coresdk.activity_task` | 852 |
| `activity_result/activity_result.proto` | `coresdk.activity_result` | 781 |
| `common/common.proto` | `coresdk.common` | 235 |
| `child_workflow/child_workflow.proto` | `coresdk.child_workflow` | 536 |
| `nexus/nexus.proto` | `coresdk.nexus` | 629 |

`child_workflow` and `nexus` are **not** optional even though
[docs/core-evaluation.md](../../docs/core-evaluation.md) §3 lists them as skippable:
`workflow_activation.proto` and `workflow_commands.proto` reference them by name
(`child_workflow.ChildWorkflowResult`, `child_workflow.StartChildWorkflowExecutionFailedCause`,
`child_workflow.ParentClosePolicy`, `child_workflow.ChildWorkflowCancellationType`,
`nexus.NexusOperationResult`, `nexus.NexusOperationCancellationType`). Generated references are
fully qualified, so omitting the two schemas leaves 6 dangling type names and `blood check`
rejects the package. `external_data` and `core_interface` **are** skipped: nothing in the closure
imports them (`core_interface.proto` is the C-bridge service definition — this port has no FFI
boundary, per docs/CLONE-MAP.md).

## Generated shape (what callers see)

* namespace = proto package (`temporal.api.workflowservice.v1`, `google.protobuf`, …)
* enums are open: `pub enum X { …, Unknown(i32) }` + `X.to_i32` / `X.from_i32` + `impl std.Default`
* structs are `@derive(std.Eq, std.Show, std.Default)` with `pub unknown: proto.UnknownFields`
  and free functions `encoded_len` / `write` / `encode` / `decode` / `merge_reader` (+ `X.Merger`)
* scalars → `i32/i64/u32/u64/f32/f64/bool/str/std.Vec<u8>`; message field → `std.Option<T>`;
  recursive → `std.Box<T>`; oneof → `pub enum Msg_<OneofName>` (PascalCase: `variant` →
  `Msg_Variant`, `status` → `Msg_Status`, `target` → `Msg_Target`, `response` → `Msg_Response`);
  map → synthetic `Msg_KEntry` + `std.Vec<Entry>`
* every client method `needs { std.sys.Net, std.sys.Poll, std.sys.Clock, tls.Tls }` and
  `fails { grpc.Status }`

## Naming deviations from the proto names (wire-identical)

1. **Namespace segment escape:** `temporal.api.namespace.v1` → `temporal.api.r#namespace.v1`
   (62 references, all consistent).
2. **Field escapes:** `namespace` → `r#namespace` (932), `type` → `r#type` (96),
   `service` → `r#service` (78).
3. **Enum variants lose the proto prefix:** `WORKFLOW_ID_REUSE_POLICY_ALLOW_DUPLICATE` →
   `AllowDuplicate`; `*_UNSPECIFIED` → `Unspecified`;
   `PARENT_CLOSE_POLICY_TERMINATE` → `.Terminate`.
4. **`Unknown_` variants** (proto.gen escapes a variant that would collide with the open-enum
   fallback `Unknown(i32)`): exactly one in this closure —
   `HealthCheckResponse_ServingStatus.UNKNOWN` → `.Unknown_`. No `V`-prefixed digit-leading
   variants were observed.
5. RPC methods are `snake_case` (`WorkflowServiceClient.start_workflow_execution`).
6. **Blood namespace rename for the health service:** `grpc.health.v1` → `grpc_health.v1`.
   Blood refuses to load a file whose namespace root segment collides with an external package
   name (`[load] rejected syntax_error: external package 'grpc' overlaps namespace
   'grpc.health.v1'` — 48 of them, one per item), and this package must depend on `grpc` for the
   generated sidecars. `tools/generate.sh` therefore rewrites the *Blood* namespace of the two
   health outputs after generation; **nothing wire-facing moves** — `MethodDesc.path`
   (`/grpc.health.v1.Health/Check`), `input_proto` / `output_proto` and `HEALTH_SERVICE` keep the
   real proto package, and only `input_blood` / `output_blood` are repointed at `grpc_health.v1`.
   No shadow `.proto` is needed: `health.proto` has no imports and no `extend`.

## Phase-2 import paths (`coresdk`)

Everything Phase 2's worker needs is reachable under these names (all verified by the round-trip
tests in `protos_tests.blood`):

| What | Blood path |
|---|---|
| activation | `coresdk.workflow_activation.WorkflowActivation` |
| activation job (oneof) | `coresdk.workflow_activation.WorkflowActivationJob` + `…WorkflowActivationJob_Variant` |
| job payloads | `coresdk.workflow_activation.{InitializeWorkflow, FireTimer, ResolveActivity, UpdateRandomSeed, QueryWorkflow, CancelWorkflow, SignalWorkflow, NotifyHasPatch, ResolveChildWorkflowExecutionStart, ResolveChildWorkflowExecution, ResolveSignalExternalWorkflow, ResolveRequestCancelExternalWorkflow, DoUpdate, ResolveNexusOperationStart, ResolveNexusOperation, RemoveFromCache}` |
| command | `coresdk.workflow_commands.WorkflowCommand` + `…WorkflowCommand_Variant` |
| command payloads | `coresdk.workflow_commands.{StartTimer, CancelTimer, ScheduleActivity, ScheduleLocalActivity, RequestCancelActivity, RequestCancelLocalActivity, QueryResult, QuerySuccess, CompleteWorkflowExecution, FailWorkflowExecution, ContinueAsNewWorkflowExecution, CancelWorkflowExecution, SetPatchMarker, StartChildWorkflowExecution, CancelChildWorkflowExecution, RequestCancelExternalWorkflowExecution, SignalExternalWorkflowExecution, CancelSignalWorkflow, UpsertWorkflowSearchAttributes, ModifyWorkflowProperties, UpdateResponse, ScheduleNexusOperation, RequestCancelNexusOperation}` + `…ActivityCancellationType` |
| completion | `coresdk.workflow_completion.WorkflowActivationCompletion` + `…WorkflowActivationCompletion_Status` (`.Successful(coresdk.workflow_completion.Success { commands, used_internal_flags, versioning_behavior })`) |
| activity task | `coresdk.activity_task.ActivityTask` + `…ActivityTask_Variant` (`.Start(…)` / `.Cancel(…)`), `…WorkflowTaskAttempt`, `…ActivityCancelReason`, `…ActivityCancellationDetails` |
| activity result | `coresdk.activity_result.{ActivityExecutionResult, ActivityResolution}` (+ `…_Status`), `{Success, Failure, Cancellation, WillCompleteAsync, DoBackoff}` |
| shared | `coresdk.common.{NamespacedWorkflowExecution, LocalActivityOrigin, WorkerDeploymentVersion, ExternalStorageMetrics, VersioningIntent}` |
| child / nexus (pulled in by activation + commands) | `coresdk.child_workflow.*`, `coresdk.nexus.*` |
| health (CI probes) | `grpc_health.v1.{HealthCheckRequest, HealthCheckResponse, HealthClient, HealthServer, HEALTH_CHECK, HEALTH_WATCH, HEALTH_METHODS}` |

Codec entry points are the same as everywhere else in `gen/`:
`X.encode(msg) -> std.Vec<u8>`, `X.decode(data: [u8], opts: proto.Options) -> X fails { proto.Error }`,
plus `X.encoded_len` / `X.write` / `X.merge_reader` / `X.Merger`.

## Consuming this package (verified with a scratch probe package)

```blood
Package {
    name: "temporalio.client"
    deps: [
        // workspace member: no `source`, but caps must cover this package's `caps`
        Dep { name: "temporalio.protos", caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
        Dep { name: "grpc", source: .Blood, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
        Dep { name: "tls", source: .Blood, caps: [.Fs] }
        Dep { name: "proto", source: .Blood, caps: [] }
    ]
}
```

plus the root `workspace.blood` grants already committed for `grpc -> http -> {schedule, tls.io}`.

Two things the client slice must know, both verified by compiling a probe package against
`gen/`:

1. **`WorkflowServiceClient` is a `linear` value** (it owns a `grpc.Channel`). Every exit path
   has to consume it — `close(move c)` or `into_channel(move c)` — so a call site looks like:
   ```blood
   let out = try { WorkflowServiceClient.start_workflow_execution(mut c, req)? }
   catch { e => { WorkflowServiceClient.close(move c); fail e } }
   WorkflowServiceClient.close(move c)
   out
   ```
   This is the concrete answer to spike #2 (Channel concurrency): the generated client is
   single-owner, not `Arc`-cloneable.
2. **Namespace escape:** `temporal.api.namespace.v1` is `temporal.api.r#namespace.v1`.

## Measured cost (2026-12-31, blood 0.0.28, Apple Silicon)

Both columns re-measured today the same way — **cold** = fresh `--db` directory, **warm** = same
`--db` again (content-hash hit) — so the delta is the Phase-2 closure's real cost:

| Command | 57-schema closure (HEAD) | 66-schema closure (now) | Δ |
|---|---|---|---|
| `blood check packages/protos` (cold) | 2.93 / 2.93 / 2.88 s | 3.08 / 3.15 / 3.08 s | **+0.2 s** |
| `blood check packages/protos` (warm) | 0.03 s | 0.03 s | ~0 |
| `blood test packages/protos` (cold) | 1.94 s | 2.91 s | +0.97 s |
| `blood test packages/protos` (warm) | 0.03 s | 0.03 s | ~0 |
| `blood check` (whole workspace, 7 packages, cold) | 3.70 s | 3.72 s | +0.02 s |

**+11,483 generated LOC (+13.2 %) costs ≈ +0.2 s of cold package check.** The cold `blood test`
delta is the four new round-trip tests executing real codecs, not check time. (The first pipeline
run recorded 2.9 / 0.8 / 3.2 / 2.2 / 1.5 s for the same five commands; its "warm" figures came from
a different cache regime than today's 0.03 s content-hash hits.)

`blood lint packages/protos` is clean. The generator still emits 127 copy-shaped
declarations without `@derive(Copy)` (125 empty `*Decoder` structs, `HealthWatchStream`,
and `Message_SequencingId`). Those names are listed under `affine` in the repo-root
`blood-lint.json` so `unmarked_copy` does not advise on them. Generated code stays
DO-NOT-EDIT; the marker belongs upstream in `proto.gen`. After `tools/generate.sh`,
regenerate the list with `tools/regen-lint-affine.py` (it reads `gen/`; `--check`
fails if `blood-lint.json` drifted).

## Not here yet (hand-written glue, see docs/protos-grpc-evaluation.md §5)

WKT bridges (`google.protobuf.Timestamp`/`Duration`/`Any` ↔ `std.time`), `TaskToken`,
`constants.rs` + payload-key statics, `Payload`/`Payloads` proto-JSON codec via `std.json`,
`from_variant` constructors for the oneof wrappers, and the ~25 `sdk_helpers` modules
(payload ext traits, `Failure` ctors, history-event predicates, response unwraps).
