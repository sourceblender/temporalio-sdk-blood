# Temporal SDK for Blood

A [Blood](https://github.com/anomalyco/blood) SDK for [Temporal](https://temporal.io), ported
from [temporalio/sdk-rust](https://github.com/temporalio/sdk-rust). Same package boundaries,
same public naming, same wire behavior. This is a faithful port intended for submission to
the Temporal org as the Blood SDK.

**Status: pre-alpha.** APIs and package layout will change until the first hello-world
interop slice is green. See [docs/CLONE-MAP.md](docs/CLONE-MAP.md) for the port plan,
phase order, and divergence log.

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

Phase 1 is a Blood starter talking to a Rust hello-world worker against the same Temporal
server. Codegen and the gRPC spike are in place; the client slice is the current work.

## Requirements

- Blood **0.0.28** (pinned in [`workspace.blood`](workspace.blood))
- macOS 15+ on Apple Silicon, or a [Blood-supported Linux host](https://github.com/anomalyco/blood#get-started)
- [Temporal CLI](https://docs.temporal.io/cli) for live interop tests (`temporal server start-dev`)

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
```

## Development

```sh
blood test     # inner loop
blood check    # type and capability check
blood lint     # lint
```

The behavioral reference is [temporalio/sdk-rust](https://github.com/temporalio/sdk-rust).
Keep a read-only checkout of that repo when porting a slice. Agent and porting rules live in
[AGENTS.md](AGENTS.md). Blood-first reuse notes live in [docs/BLOOD-FIRST.md](docs/BLOOD-FIRST.md).

## License

[MIT](LICENSE.txt), matching temporalio/sdk-rust. Vendored `.proto` trees keep their own
upstream licenses; see the `LICENSE` files under [`packages/protos/protos`](packages/protos/protos).
