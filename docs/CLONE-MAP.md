# temporalio-sdk-blood — port map

Source: `~/Projects/sdk-rust` (temporalio/sdk-rust @ HEAD cloned 2026-12-31, read-only).
LOC are their `crates/*/src/**/*.rs`, for scale. Faithful-port project: naming and boundaries
follow theirs; see AGENTS.md.

| Crate (rust) | LOC | Blood crate | Plan |
|---|---|---|---|
| `temporalio-protos` | 3.6k + 103 .proto | `crates/protos` | **Evaluate `proto.gen` codegen first** — may be build-time generation, not a port. Vendored .proto files copied verbatim (they're Temporal API's). |
| `temporalio-common` | 12.4k | `crates/common` | Types, RetryPolicy (`schedule` pkg may cover backoff), telemetry (`std.Log`), Nexus types. |
| `temporalio-client` | 26.6k | `crates/client` | **Port first (slice: start/signal/query a workflow vs dev server).** gRPC over Blood `grpc` + `tls.awslc`. Their client = service stubs + interceptors + long-poll-free calls. |
| `temporalio-sdk-core` | 110k | `crates/core` | The engine. Port in slices: worker poll loop → workflow task machine (their FSM macros → Blood `@derive`?) → activity task machine → replay/history (`core-history`) → Nexus → schedules. Biggest unknown; eval pass must sequence it. |
| `temporalio-workflow` | 14.7k | `crates/workflow` | Deterministic workflow runtime + wft runner; pairs with core's task machine. |
| `temporalio-sdk` | 16.5k | `crates/sdk` | Ergonomic lang layer (Worker/LazyWorker, workflow lifecycle). In Rust this sits ON TOP of core via C-bridge; Blood has no FFI boundary — **open decision: keep crate split for submission-friendliness vs collapse** (logged below once decided). |
| `temporalio-streams` | 2.4k | `crates/streams` | Async stream helpers — likely mostly `std.tasks`/`Channel`; eval first. |
| `temporalio-macros` | 4.2k | — | proc-macros (fsm, workflow-replay helpers) → Blood `@derive`; no crate needed unless submission demands parity of surface. |
| `sdk-core-c-bridge` | — | — | **Not ported.** Blood compiles native; the C bridge exists for other langs. Note in submission README. |
| `common-wasm`, `contrib/*`, `core-history` (543) | — | — | Deferred; revisit per phase. |

## Phases

1. **Wire hello-world.** protos via codegen + `client` slice: `serum`-style vertical — start a
   workflow on `temporal server start-dev`, signal it, query it, see it complete. Proves gRPC,
   TLS, auth, retry plumbing end-to-end.
2. **Worker loop.** core's poll + task machine basics; hello-world WORKER in Blood (their
   `hello-world-worker` example is the acceptance script).
3. **Workflow engine.** determinism, replay, timers, side effects (`workflow` crate + core's
   wft machinery).
4. **Parity sweep.** their `integ_tests` + starter/worker example pairs, run against dev server;
   interop tests (Blood worker + Rust starter and vice versa).
5. **Surface polish for submission:** docs, naming audit vs their public API, examples/ port.

## Open decisions (to resolve in the eval pass)

- `proto.gen` codegen vs vendored generated port for `protos`.
- FSM proc-macro equivalent: `@derive`? hand-rolled state machines?
- Collapse `sdk`-on-top-of-`core` (the C-bridge boundary doesn't exist in Blood) — keep two
  crates for familiarity, or one?
- `temporal server start-dev` availability for CI (Go binary; download in workflow).

## Divergence log

- 2026-12-31 — Initial: no C-bridge crate (Blood compiles natively); `macros` → `@derive`;
  wasm deferred. All faithful-port exceptions, to be re-examined at submission time.