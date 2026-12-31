# `packages/protos/patches` — build-time schema patches

`tools/generate.sh` copies every vendored `.proto` tree into a throwaway staging root, then
overlays the files in this directory at the same relative paths before running `bproto`.
**Nothing under `../protos/` is ever modified** — the vendored originals stay byte-identical to
`temporalio/sdk-rust/crates/protos/protos` (verified with `cmp`).

## Why patches instead of a `FileDescriptorSet`

`proto.gen` (Blood's protobuf front end) is proto3-only:

* `extend` is rejected — `E05 illegal_type_or_label: proto3 does not support extend`
* `google/protobuf/descriptor.proto` is proto2 and fails to parse — `E00 syntax_error`

`docs/protos-grpc-evaluation.md` lists two escape hatches: feed a `FileDescriptorSet`
(`protoc --include_imports` / `buf build -o -`) or shadow the offending schemas. Neither
`protoc` nor `buf` is installed in this environment, and installing a system toolchain just to
generate annotations that carry **no wire data** is not worth the dependency, so this port takes
the shadow route — with one refinement: instead of pruning `workflowservice/v1/service.proto`
(the eval's fallback), the **annotation schemas themselves** are shadowed. That keeps
`service.proto` — the file that defines all 123 RPCs — byte-identical in the staging root, so
the generated service surface cannot drift because of an edit to a generated input.

## The four files

| File | Kind | Change | Wire impact |
|---|---|---|---|
| `google/api/annotations.proto` | shadow | drops `extend google.protobuf.MethodOptions { HttpRule http = 72295728; }` + the `descriptor.proto` / `http.proto` imports | none — `option (google.api.http) = {...}` bodies are annotation metadata, skipped by the generator |
| `nexusannotations/v1/options.proto` | shadow | drops both `extend` blocks + the `descriptor.proto` import; both messages kept | none — no field/RPC references them |
| `temporal/api/protometa/v1/annotations.proto` | shadow | drops `extend ... request_header = 7234001` + the `descriptor.proto` import; `RequestHeaderAnnotation` kept | none |
| `google/protobuf/field_mask.proto` | **added** | upstream `protocolbuffers/protobuf` v29.3 file, verbatim | none — well-known type, frozen wire format |

Each file carries a provenance header naming its source and the exact change.

## What needed **no** patch

* **`local/temporal/sdk/core/*` (the Phase-2 `coresdk` closure)** — all eight schemas are plain
  `proto3` with no `extend` and no `descriptor.proto` import, so they go through `proto.gen`
  untouched. Only `google/protobuf/{timestamp,duration,empty}.proto` and already-closed
  `temporal/api/**` schemas are imported.
* **`grpc/health/v1/health.proto`** — clean `proto3`, **zero imports**, no `extend`. It needs no
  shadow at all; what it does need is a *Blood-side* namespace rename
  (`grpc.health.v1` → `grpc_health.v1`) applied to bproto's output by `tools/generate.sh`, because
  Blood refuses a namespace whose root segment collides with an external package name and this
  package depends on `grpc`. Wire-facing strings are untouched — see the package
  [README](../README.md) § "Naming deviations" #6.

## Consequences

* `google/protobuf/descriptor.proto` and `google/api/http.proto` drop out of the closure
  (nothing imports them once the `extend` blocks are gone), which is what removes the proto2
  parse error.
* `google/protobuf/field_mask.proto` is **not vendored by sdk-rust** (`protoc` supplies it), but
  `bproto` resolves every import from `--proto-path`, so it has to exist in the staging root.
  Four closure schemas import it.
* The `bproto.manifest` records the SHA-256 of the *staged* sources, so the patches are part of
  the reproducible-input set: `tools/generate.sh --check` re-stages and re-verifies them.
