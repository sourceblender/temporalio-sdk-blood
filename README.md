# Temporal SDK for Blood

[![CI](https://github.com/sourceblender/temporalio-sdk-blood/actions/workflows/ci.yml/badge.svg)](https://github.com/sourceblender/temporalio-sdk-blood/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE.txt)

Independent faithful port of [temporalio/sdk-rust](https://github.com/temporalio/sdk-rust)
at `5aee6c9` into [Blood](https://github.com/anomalyco/blood). Same package boundaries,
same public naming (`temporalio_*` → `temporalio.*`), same wire behavior. Divergences
are last resorts and are logged, dated, in [docs/CLONE-MAP.md](docs/CLONE-MAP.md).

Blood has no crates.io equivalent. This repository is the distribution point: clone it
and depend on the workspace packages.

## Status

Verified 2027-01-01 on `main` (`afb98c4`), Blood 0.0.28:

| | count | how |
|---|---|---|
| Offline tests | **968 passed**, 45 skipped, 0 failed (1013 declared) | `blood test` |
| Live tests | **1008 passed**, 5 skipped, 0 failed | `TEMPORAL_LIVE=1 blood test` (needs `temporal server start-dev`) |
| WorkflowService RPCs | **28** of 123 | `git grep -h -o 'rpc: "[A-Za-z0-9]\+"' -- 'packages/client/*.blood' ':!*_tests.blood' \| sort -u`; proto `rpc ` lines in `service.proto` |
| State machines | **14** (`*_TRANSITIONS` tables, 167 rows) | `rg '_TRANSITIONS' packages/core/machines.blood` |

The 45 offline skips are live-gated; the 5 live skips are the sdk-rust
`hello-world-worker` interop legs (they need `TEMPORAL_RUST_WORKER=1`). The parity
roll-up is [docs/COUNTS.md](docs/COUNTS.md).

## Packages

| Package | Role |
|---|---|
| [`packages/protos`](packages/protos) | Vendored Temporal schemas and checked-in `bproto` output |
| [`packages/common`](packages/common) | Shared types: payloads, retry policy, task tokens, failure decode |
| [`packages/client`](packages/client) | gRPC client, workflow handles, the 28 ported RPCs |
| [`packages/core`](packages/core) | Worker engine: pollers, the 14 task machines, replay |
| [`packages/workflow`](packages/workflow) | Workflow determinism and the workflow-task runner |
| [`packages/sdk`](packages/sdk) | User-facing SDK layer (worker, lang executor, replayer) |
| [`packages/streams`](packages/streams) | Experimental Temporal Streams protocol (deferred) |

## Requirements

- Blood **0.0.28** (pinned in [`workspace.blood`](workspace.blood))
- macOS 15+ on Apple Silicon, or a [Blood-supported Linux host](https://github.com/anomalyco/blood#get-started)
- [Temporal CLI](https://docs.temporal.io/cli) for live tests (`temporal server start-dev`)

```sh
curl -fsSL https://blood-lang.org/install.sh | sh
export PATH="$HOME/.blood/bin:$PATH"
blood --version   # 0.0.28
```

## Quick start

```sh
git clone https://github.com/sourceblender/temporalio-sdk-blood.git
cd temporalio-sdk-blood
blood test
```

### Run an example

The `examples/` directory holds one runnable program per headline capability of the
lang SDK. Each one starts a workflow, runs a `Worker` against it, and prints the
result — the whole loop, not a fragment.

```sh
temporal server start-dev                       # in another terminal
blood run temporalio.examples.signal_handler.main
```

| example | what it shows |
|---|---|
| [`examples/signal_handler`](examples/signal_handler) | a workflow waits for a signal, then completes |
| [`examples/query`](examples/query) | a running workflow answers a query |
| [`examples/update`](examples/update) | a workflow accepts an update (with a validator) |
| [`examples/timer`](examples/timer) | a workflow waits on a server-side timer |
| [`examples/child_workflow`](examples/child_workflow) | a parent starts a child and awaits its result |

Each program reads `TEMPORAL_ADDRESS` (default `http://localhost:7233`) and
`TEMPORAL_NAMESPACE` (default `default`). To build one as a binary instead:

```sh
blood build temporalio.examples.signal_handler.main -o ./signal-handler
TEMPORAL_ADDRESS=http://127.0.0.1:7233 ./signal-handler
```

The hello-world starter ([examples/README.md](examples/README.md)) is ported from
sdk-rust `crates/sdk/examples/hello_world/starter.rs`; that sample's worker step is
still the Rust `hello-world-worker`, which is the interop acceptance bar.

## Testing

```sh
blood test                                          # offline; live tests skip
TEMPORAL_LIVE=1 blood test                          # dev server on 127.0.0.1:7233
TEMPORAL_LIVE=1 blood test -k live                  # only the live-gated tests
TEMPORAL_LIVE=1 TEMPORAL_RUST_WORKER=1 blood test -k live
```

`TEMPORAL_LIVE=1` runs the live suite against a dev server on `127.0.0.1:7233`
(`temporal server start-dev`); without it those tests skip. `TEMPORAL_RUST_WORKER=1`
is the sdk-rust `hello-world-worker` interop gate. Build that worker from a copy of
the reference checkout. The recorded run is
[parity/interop/2026-12-31-rust-worker.md](parity/interop/2026-12-31-rust-worker.md).

```sh
blood check
blood lint    # 3 intentional advice findings; generated unmarked_copy is excluded
```

## Divergence ledger

Every intentional difference from sdk-rust is a dated entry in
[docs/CLONE-MAP.md](docs/CLONE-MAP.md) (divergence log, plus per-slice notes).
The lane parity roll-up is [docs/COUNTS.md](docs/COUNTS.md). Contributor workflow:
[CONTRIBUTING.md](CONTRIBUTING.md). Agent rules: [AGENTS.md](AGENTS.md).

## Known limitations

- Sends are capped at 4 MiB (`grpc` hardcodes `max_send_body`); Temporal's 128 MiB cap is unreachable — upstream Blood gap ([CLONE-MAP](docs/CLONE-MAP.md) spike results, ENVELOPE BLOCKER).
- No Nexus: no Nexus machine, no Nexus client, worker-command polling stays off ([CLONE-MAP](docs/CLONE-MAP.md) worker-heartbeat divergences; Lane 5 deferred ledger).
- Resource-based slot supplier is not implemented (`blood pkg search sysinfo` is empty); `SlotSupplierOptions.ResourceBased` fails `ResourceBasedNotImplemented` ([CLONE-MAP](docs/CLONE-MAP.md) M6 L0-d).
- Lang polls are sequential: `fn` is not `Portable` in Blood 0.0.28, measured ([CLONE-MAP](docs/CLONE-MAP.md) poll-shutdown section).
- `envconfig` is deferred; only `TEMPORAL_ADDRESS` and `TEMPORAL_NAMESPACE` are read ([CLONE-MAP](docs/CLONE-MAP.md) divergence log, 2026-12-31).
- Plugins are deferred (`ClientPlugin`, `worker_plugin`); the replayer's eager plugin is the only seed ([CLONE-MAP](docs/CLONE-MAP.md) Lane 5 deferred ledger; Lane 8 stage 5 builder table).
- Deployment versioning is the build-id arm only (`WorkerVersioningStrategy::None { build_id }`); `WorkerDeploymentBased` is absent ([CLONE-MAP](docs/CLONE-MAP.md) worker-heartbeat divergences; Lane 8 stage 5 builder table).

## Security

This SDK talks to a Temporal server and runs with the permissions of the user who
starts it. Read [SECURITY.md](SECURITY.md) before reporting a vulnerability. Do not
open a public issue for security reports.

## License

[MIT](LICENSE.txt), matching temporalio/sdk-rust. Vendored `.proto` trees keep their
own upstream licenses. See [NOTICE](NOTICE) and the `LICENSE` files under
[`packages/protos/protos`](packages/protos/protos).
