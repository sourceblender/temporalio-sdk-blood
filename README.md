# Temporal SDK for Blood

A [Blood](https://github.com/anomalyco/blood) language SDK for [Temporal](https://temporal.io),
ported from [temporalio/sdk-rust](https://github.com/temporalio/sdk-rust) (Apache-2.0, ©
Temporal Technologies). Same architecture, same crate boundaries, same public naming — a
faithful port intended for submission to the Temporal org as the Blood SDK.

> Status: early port in progress. See [docs/CLONE-MAP.md](docs/CLONE-MAP.md) for crate-by-crate
> plan and phases.

## Why Blood

Blood compiles natively (no C-bridge needed), ships gRPC/protobuf/TLS in its package registry,
and its `needs { ... }` effect system and deterministic `std.sim` test host map cleanly onto
Temporal's worker/task-machine model.

## Development

- `blood test` / `blood check` / `blood lint`
- Reference checkout: `~/Projects/sdk-rust` (read-only)
- Integration: `temporal server start-dev` (Temporal CLI) for live interop tests
- Agent working notes: [AGENTS.md](AGENTS.md)

Licensed under Apache-2.0, matching temporalio/sdk-rust.