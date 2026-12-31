# `temporalio.protos` ← `temporalio-protos`

Vendored Temporal `.proto` trees plus the **checked-in `bproto` output** for the Phase-1
WorkflowService closure. Ported from `temporalio/sdk-rust` `crates/protos` — see
[docs/CLONE-MAP.md](../../docs/CLONE-MAP.md) and
[docs/protos-grpc-evaluation.md](../../docs/protos-grpc-evaluation.md).

## Layout

| Path | What |
|---|---|
| `protos/` | 103 `.proto` files from `sdk-rust/crates/protos/protos`, **byte-identical** (six trees: `api_upstream`, `api_cloud_upstream`, `local`, `testsrv_upstream`, `grpc`, `google`, `protoc-gen-openapiv2`), plus the two upstream `LICENSE`/`README.md` files |
| `patches/` | 3 shadowed annotation schemas + 1 added `field_mask.proto` — see [patches/README.md](patches/README.md) |
| `tools/generate.sh` | stages a merged `--proto-path` root, overlays `patches/`, runs `bproto` |
| `tools/closure.txt` | the 57 schemas `bproto` is asked to emit (the WorkflowService import closure) |
| `gen/` | **generated, DO NOT EDIT** — 57 `.pb.blood` + 1 `.grpc.blood` + `bproto.manifest` |
| `protos.blood` | hand-written glue for this crate (still a skeleton) |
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

## What is generated

* Closure: 57 schemas = 58 in the vendored WorkflowService closure, minus
  `google/protobuf/descriptor.proto` and `google/api/http.proto` (unreachable once the `extend`
  blocks are shadowed), plus the added `google/protobuf/field_mask.proto`.
* **86,933 LOC**: 68,258 `.pb.blood` + 18,675 `.grpc.blood`, 4.5 MB, 58 manifest rows.
* 847 `pub struct` / 129 `pub enum` / 957 distinct type names / 31 namespaces / 4,557 `pub fn`.
* `WorkflowService`: 123 RPCs → `WORKFLOW_SERVICE_METHODS: [proto.MethodDesc; 123]`,
  495 `WorkflowServiceClient.*` functions (`<m>`, `<m>_with`, `<m>_reply`, `<m>_reply_with`,
  plus `new`/`close`/`into_channel`), a `WorkflowServiceServer` trait and a
  `WorkflowServiceDispatcher<H>`.
* `bproto` reported **zero diagnostics** on the real tree — in particular **0 `E04`
  BloodNameCollision**.

## Generated shape (what callers see)

* namespace = proto package (`temporal.api.workflowservice.v1`, `google.protobuf`, …)
* enums are open: `pub enum X { …, Unknown(i32) }` + `X.to_i32` / `X.from_i32` + `impl std.Default`
* structs are `@derive(std.Eq, std.Show, std.Default)` with `pub unknown: proto.UnknownFields`
  and free functions `encoded_len` / `write` / `encode` / `decode` / `merge_reader` (+ `X.Merger`)
* scalars → `i32/i64/u32/u64/f32/f64/bool/str/std.Vec<u8>`; message field → `std.Option<T>`;
  recursive → `std.Box<T>`; oneof → `pub enum Msg_Oneof`; map → synthetic `Msg_KEntry` +
  `std.Vec<Entry>`
* every client method `needs { std.sys.Net, std.sys.Poll, std.sys.Clock, tls.Tls }` and
  `fails { grpc.Status }`

## Naming deviations from the proto names (wire-identical)

1. **Namespace segment escape:** `temporal.api.namespace.v1` → `temporal.api.r#namespace.v1`
   (61 references, all consistent).
2. **Field escapes:** `namespace` → `r#namespace` (920), `type` → `r#type` (96),
   `service` → `r#service` (66).
3. **Enum variants lose the proto prefix:** `WORKFLOW_ID_REUSE_POLICY_ALLOW_DUPLICATE` →
   `AllowDuplicate`; `*_UNSPECIFIED` → `Unspecified`.
4. **Not observed in this closure:** no `Unknown_` variants and no `V`-prefixed digit-leading
   variants (both are `proto.gen` rules that may fire in the not-yet-generated trees).
5. RPC methods are `snake_case` (`WorkflowServiceClient.start_workflow_execution`).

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

| Command | Wall |
|---|---|
| `blood check packages/protos` (cold, fresh `--db`) | 2.9 s |
| `blood check packages/protos` (warm) | 0.8 s |
| `blood check` (whole workspace, 7 packages) | 3.2 s |
| `blood test packages/protos` (cold, fresh `--db`) | 2.2 s |
| `blood test packages/protos` (warm) | 1.5 s |

`blood lint packages/protos` exits 0 with 124 **advice**-level `unmarked_copy` notes
(123 `*ResponseDecoder` structs in `service.grpc.blood` + the `Message_SequencingId` oneof enum
in `protocol/v1`). They come from the generator not emitting `@derive(Copy)`; generated code is
DO-NOT-EDIT, so the fix belongs upstream in `proto.gen`, not here.

## Not here yet (hand-written glue, see docs/protos-grpc-evaluation.md §5)

WKT bridges (`google.protobuf.Timestamp`/`Duration`/`Any` ↔ `std.time`), `TaskToken`,
`constants.rs` + payload-key statics, `Payload`/`Payloads` proto-JSON codec via `std.json`,
`from_variant` constructors for the 12 oneof wrappers, and the ~25 `sdk_helpers` modules
(payload ext traits, `Failure` ctors, history-event predicates, response unwraps).
The `coresdk` tree (`local/temporal/sdk/core/*`) is vendored but not yet in `tools/closure.txt` —
it belongs to Phase 2.
