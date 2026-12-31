# Temporal SDK for Blood

[![CI](https://github.com/sourceblender/temporalio-sdk-blood/actions/workflows/ci.yml/badge.svg)](https://github.com/sourceblender/temporalio-sdk-blood/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE.txt)

A [Blood](https://github.com/anomalyco/blood) SDK for [Temporal](https://temporal.io).
It is a faithful port of [temporalio/sdk-rust](https://github.com/temporalio/sdk-rust):
same package boundaries, same public naming, same wire behavior.

Blood has no crates.io or npm equivalent. This Git repository is the distribution
point: clone it, depend on the workspace packages, and follow `main`.

**Status: pre-alpha.** APIs will change. The Phase 1 client slice is in place:
a Blood starter can start a workflow, signal it, and read `get_result` from a
real Rust `hello-world-worker` on `temporal server start-dev`. The worker engine
(`packages/core`) is the current work. See [docs/CLONE-MAP.md](docs/CLONE-MAP.md)
for the port plan, phase order, and divergence log.

## What you can do today

- Connect to a Temporal server over gRPC
- Start, signal, query, describe, and wait on a workflow
- Exchange JSON payloads with other Temporal SDKs
- Run the unit suite, and the live suite against a local dev server

A Blood worker that executes workflow and activity code is not ready yet.

## Packages

| Package | Role |
|---|---|
| [`packages/protos`](packages/protos) | Vendored Temporal schemas and checked-in `bproto` output |
| [`packages/common`](packages/common) | Shared types: payloads, retry policy, task tokens, failure decode |
| [`packages/client`](packages/client) | gRPC client, workflow handles, start / signal / query / result |
| [`packages/core`](packages/core) | Worker engine: pollers, task machines, replay |
| [`packages/workflow`](packages/workflow) | Workflow determinism and the workflow-task runner |
| [`packages/sdk`](packages/sdk) | User-facing SDK layer |
| [`packages/streams`](packages/streams) | Experimental Temporal Streams protocol (deferred) |

## Requirements

- Blood **0.0.28** (pinned in [`workspace.blood`](workspace.blood))
- macOS 15+ on Apple Silicon, or a [Blood-supported Linux host](https://github.com/anomalyco/blood#get-started)
- [Temporal CLI](https://docs.temporal.io/cli) for live tests (`temporal server start-dev`)

Install Blood:

```sh
curl -fsSL https://blood-lang.org/install.sh | sh
export PATH="$HOME/.blood/bin:$PATH"
blood --version   # should print 0.0.28
```

## Quick start

```sh
git clone https://github.com/sourceblender/temporalio-sdk-blood.git
cd temporalio-sdk-blood
blood test
blood check
blood lint
```

Live interop tests need a local Temporal server:

```sh
temporal server start-dev
TEMPORAL_LIVE=1 blood test -k live
```

The hello-world acceptance check also needs the Rust worker from
[temporalio/sdk-rust](https://github.com/temporalio/sdk-rust). Build that worker
from a copy of the checkout, not in a tree you treat as read-only. The recorded
run is in [parity/interop/2026-12-31-rust-worker.md](parity/interop/2026-12-31-rust-worker.md).

## Development

```sh
blood test     # inner loop
blood check    # type and capability check
blood lint     # lint
```

The behavioral reference is [temporalio/sdk-rust](https://github.com/temporalio/sdk-rust)
at `5aee6c9`. Contributor workflow lives in [CONTRIBUTING.md](CONTRIBUTING.md).
Agent and porting rules live in [AGENTS.md](AGENTS.md). Blood-first reuse notes
live in [docs/BLOOD-FIRST.md](docs/BLOOD-FIRST.md). The docs index is
[docs/README.md](docs/README.md).

## Security

This SDK talks to a Temporal server and runs with the permissions of the user
who starts it. Read [SECURITY.md](SECURITY.md) before reporting a vulnerability,
and do not open a public issue for security reports.

## License

[MIT](LICENSE.txt), matching temporalio/sdk-rust. Vendored `.proto` trees keep
their own upstream licenses. See [NOTICE](NOTICE) and the `LICENSE` files under
[`packages/protos/protos`](packages/protos/protos).
