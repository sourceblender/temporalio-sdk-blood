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

<!-- BEGIN generated-status -->
| | count | how |
|---|---|---|
| Offline tests | **1257 passed**, 100 skipped, 0 failed (1357 declared) | `blood test` |
| Live tests | **1348 passed**, 9 skipped, 0 failed | `TEMPORAL_LIVE=1 blood test` (needs `temporal server start-dev`) |
| WorkflowService RPCs | **42** of 123 | `git grep -h -o 'rpc: "[A-Za-z0-9]\+"' -- 'packages/client/*.blood' ':!*_tests.blood' \| sort -u`; proto `rpc ` **declarations** in `service.proto` (the `grep -c` form over-counts — see [docs/API-AUDIT.md](docs/API-AUDIT.md) §7.8 item 5) |
| State machines | **15** `pub const *_TRANSITIONS` tables · **173** coverage rows | `rg -c 'pub const [A-Z_]+_TRANSITIONS' packages/core/machines.blood` · `rg -c '^\s+covered_transition\(' packages/core/machines.blood` — the looser `covered_transition\(` matches the `pub fn` definition at `machines.blood:569` too and reports 174 |
<!-- live numbers: measured -->
<!-- END generated-status -->

The numbers above are **generated** — `tools/status.sh` measures them and rewrites
this block; CI fails if the block and the measurement disagree. Refresh it with
`sh tools/status.sh --write` before opening a PR (see [CONTRIBUTING.md](CONTRIBUTING.md)).

**"42 of 123" is not one coverage claim.** There are three denominators, and only
the first is what the Status row measures. Commands and the counterexample are in
[docs/API-AUDIT.md](docs/API-AUDIT.md) (the RPC-surface note under the headline counts).

| tier | count | what it is |
|---|---:|---|
| declarations | **123** | `rpc` lines in `WorkflowService`'s `service.proto` |
| proxier call sites | **28** | unique `WorkflowService::name` in upstream `crates/client/src` and `crates/sdk-core/src` — the public wrapper methods that pattern sees. The port implements all 28. This is **not** "reachable": `PollWorkflowTaskQueue` is not in the 28, and every worker calls it |
| any call site | **54** | those 28 plus tonic-style `.poll_workflow_task_queue(request)` / `.get_system_info(...)` sites in the same two source trees |

The 42 is how many of the 123 declarations this port's client wrappers name. The
test that pins the 28 is
[`the_ported_set_covers_the_proxier_workflow_service_call_sites`](packages/client/client_rpc_surface_tests.blood).
Every RPC that is not ported has a ledger row naming what blocks it
([docs/API-AUDIT.md](docs/API-AUDIT.md) §0.5).

The 100 offline skips are live-gated (99 live legs + the `TODO(envelope)` leg, which is
capped by grpc 0.0.28's 4 MiB h2 send limit); the 9 live skips are the sdk-rust
`hello-world-worker` interop legs (4 of them need `TEMPORAL_RUST_WORKER=1`), the four
deferred worker-heartbeat legs, and that same envelope leg. The parity roll-up is
[docs/COUNTS.md](docs/COUNTS.md).

The live row is a **clean-run** figure, not a guarantee. A 2027-01-02 load experiment
([CLONE-MAP](docs/CLONE-MAP.md), "The live-load class is not a jobs cap") restarted a
dev server that had 5032 running workflows, then ran the cacheless full suite.
Default `BLOOD_JOBS` was **3/3 clean in 21–22s**. `BLOOD_JOBS=1` was 4/6 clean in
68–157s, and both failures were the same leg (`worker_heartbeat_failure_metrics`, a
30s runner timeout) — a leg that also times out in isolation. Zero `UnhandledCommand`
and zero `namespace rate limit` lines in all nine runs. A jobs cap is slower and does
not remove that flake; do not ship one. The hang is inside
`Workflows.Stub.next_workflow_activation` and needs the production
`buffer_wft_if_outstanding_work` path, not a longer test timeout.
`worker_heartbeat_sticky_cache_miss` was a different bug and is fixed (PR #107, 20/20).
The **offline** row is 0-failed on every run ([docs/SUBMISSION.md](docs/SUBMISSION.md) §5).

## Packages

| Package | Role |
|---|---|
| [`packages/protos`](packages/protos) | Vendored Temporal schemas and checked-in `bproto` output |
| [`packages/common`](packages/common) | Shared types: payloads, retry policy, task tokens, failure decode |
| [`packages/client`](packages/client) | gRPC client, workflow handles, the 37 ported RPCs |
| [`packages/core`](packages/core) | Worker engine: pollers, the 15 task machines, replay |
| [`packages/workflow`](packages/workflow) | The typed workflow authoring surface: context, options, cancellation, event groups (their `temporalio-workflow` crate) |
| [`packages/sdk`](packages/sdk) | User-facing SDK layer (worker, lang executor, replayer) |
| [`packages/streams`](packages/streams) | Experimental Temporal Streams protocol (deferred) |

## Requirements

- Blood **0.0.28** (pinned in [`workspace.blood`](workspace.blood))
- macOS 15+ on Apple Silicon, or a [Blood-supported Linux host](https://github.com/anomalyco/blood#get-started)
- [Temporal CLI](https://docs.temporal.io/cli) for live tests (`temporal server start-dev`)

**Install the *pinned* toolchain, not the latest one.** `curl … | sh` installs the
latest Blood, and Blood refuses a checkout pinned below its minimum allowed checkout
pin — so the floating installer gets you a hard error on the first command
(`pins Blood 0.0.28, which is older than the minimum allowed checkout pin 0.0.30`).
The repo's own script reads the pin out of `workspace.blood` and installs **that**
version from the matching tag; it is what every CI job runs. It needs Clang 16+
(macOS: `xcode-select --install`; Linux: `apt install clang`).

```sh
git clone https://github.com/sourceblender/temporalio-sdk-blood.git
cd temporalio-sdk-blood
sh tools/ci-setup.sh blood
export PATH="$HOME/.blood/bin:$PATH"
blood --version   # blood 0.0.28
```

## Quick start

```sh
git clone https://github.com/sourceblender/temporalio-sdk-blood.git
cd temporalio-sdk-blood
sh tools/ci-setup.sh blood      # the PINNED toolchain (see Requirements)
export PATH="$HOME/.blood/bin:$PATH"
blood test
```

The full verify walkthrough — every gate, the live suite and the interop proof —
is in [`docs/SUBMISSION.md`](docs/SUBMISSION.md) §2, and the transcript of someone
actually running it is in [`docs/VERIFY-LOG.md`](docs/VERIFY-LOG.md).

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

**The dev server must be *yours*.** Check whether 127.0.0.1:7233 already answers
(`temporal operator namespace describe --namespace default --address 127.0.0.1:7233`)
before starting one, and stop the other one rather than sharing it — the dev server's
`default` namespace is capped at ~2400 RPC/s, and a shared bucket costs the next
`ShutdownWorker` and the next first poll. Run one live suite at a time.

```sh
blood check
blood lint    # 3 intentional advice findings; generated unmarked_copy is excluded
```

The **ledger gates** are Python 3 only — no toolchain, no server. **There are nine**, and each
is a CI job with its own required check name:

```sh
sh tools/status.sh --check                    # the README's Status block is current
python3 tools/count-parity.py --check         # the parity roll-up is current
python3 tools/api-audit-count.py --check      # docs/API-AUDIT.md's coverage block is current
python3 tools/api-audit-count.py --self-test  # the API-audit method did not drift
python3 tools/machine-compare.py --check      # every machine-table divergence is documented
python3 tools/doc-dates.py --check            # no doc date outside [first commit, HEAD]
python3 tools/leg-inventory.py --check        # docs/LEG-INVENTORY.md's denominator is current
python3 tools/gate-inventory.py --check       # every tools/ --check and --self-test is a CI step
```

(The ninth is the meta-gate: `gate-inventory.py` fails when a `tools/*.{py,sh}` tool exposes
`--check` or `--self-test` and no CI step runs that flag — so the gate list above cannot drift
from CI's actual job list again. The nine are the `test` job's three standing steps plus the
eight ledger jobs `build`, `status`, `parity`, `doc-dates`, `leg-inventory`, `api-audit`,
`machine-compare`, `gate-inventory`; `.github/workflows/ci.yml` declares 13 jobs and expands to
14 job instances, the other four being `changes`, `codegen-reproducible`, `live-client` and
`interop-rust`.)

`api-audit-count`, `machine-compare` and `leg-inventory` measure **upstream's** tree and need a
read-only checkout of `temporalio/sdk-rust` at the pinned ref
`5aee6c924f036acff448acb07422745c7e348a95`; they look for it at `~/Projects/sdk-rust`
and take `API_AUDIT_UPSTREAM_ROOT` / `--upstream-dir` / `--upstream` to point elsewhere.
`doc-dates` needs the **full** history — a `--depth 1` clone makes it refuse.

CI also **builds** every entry point — `blood check`, `blood test` and `blood lint`
all pass on a tree whose `blood build` is broken, because Blood excludes a
`*_tests.blood` file from a build but includes it in `check`. The gate is
[`tools/build-examples.sh`](tools/build-examples.sh):

```sh
tools/build-examples.sh          # builds all six example programs
tools/build-examples.sh --list-targets
```

## Divergence ledger

Every intentional difference from sdk-rust is a dated entry in
[docs/CLONE-MAP.md](docs/CLONE-MAP.md) (divergence log, plus per-slice notes).
The lane parity roll-up is [docs/COUNTS.md](docs/COUNTS.md). The public-API diff against
sdk-rust is [docs/API-AUDIT.md](docs/API-AUDIT.md), and the state machine inventory is
[docs/MACHINE-INV.md](docs/MACHINE-INV.md). **[docs/SUBMISSION.md](docs/SUBMISSION.md)**
is the summary a reviewer reads first — the evidence, how to verify it in ten minutes, the
divergences grouped by why they exist, what is *not* done, and the numbers we are least
sure about. **[docs/UPSTREAM-PR.md](docs/UPSTREAM-PR.md)** is the postable upstream PR
description — the shorter cover letter aimed at a Temporal maintainer. Contributor
workflow: [CONTRIBUTING.md](CONTRIBUTING.md). Agent rules: [AGENTS.md](AGENTS.md).

## Known limitations

Each bullet is one limitation and the CLONE-MAP section that records it.

- Sends are capped at 4 MiB (`grpc` hardcodes `max_send_body`); Temporal's 128 MiB cap is unreachable — upstream Blood gap ([CLONE-MAP](docs/CLONE-MAP.md) §"Spike results" → "ENVELOPE BLOCKER (open)", 2026-12-31).
- No Nexus: no Nexus machine, no Nexus client, worker-command polling stays off. This is a **phasing decision**,
  dated and costed in [CLONE-MAP §"Scope decision — Nexus is PHASED for the submission"](docs/CLONE-MAP.md) (2027-01-01) and sized in [docs/NEXUS-SCOPE.md](docs/NEXUS-SCOPE.md)
  (54 named tests, core slice 4-5 lanes); it also holds back server-initiated activity cancellation, which rides
  the Nexus task queue upstream and is named rather than quietly dropped.
- Resource-based slot supplier is not implemented (`blood pkg search sysinfo` is empty); `SlotSupplierOptions.ResourceBased` fails `ResourceBasedNotImplemented` ([CLONE-MAP](docs/CLONE-MAP.md) §"M6 L0-d — worker tuner / slot suppliers" → "Resource-based verdict", 2027-01-01).
- Lang polls are sequential: `fn` is not `Portable` in Blood 0.0.28, measured ([CLONE-MAP](docs/CLONE-MAP.md) §"Poll shutdown + client RPC widening", 2027-01-01).
- `envconfig` is ported: `ClientOptions.load_from_config` reads `TEMPORAL_CONFIG_FILE` / `TEMPORAL_PROFILE` and a TOML profile, plus `TEMPORAL_ADDRESS`, `TEMPORAL_NAMESPACE`, `TEMPORAL_API_KEY` and the `TEMPORAL_TLS_*` family from the environment. TLS-on (scheme / `tls_options`) and the server CA are applied at channel open; client certificates and a differing SNI are refused (see the TLS bullet). The examples still read `TEMPORAL_ADDRESS` / `TEMPORAL_NAMESPACE` directly, so a stray `temporal.toml` cannot change the hello-world ([CLONE-MAP](docs/CLONE-MAP.md) §"envconfig", 2027-01-01 — PR #72; the divergence log's 2026-12-31 `envconfig` entry was superseded by it).
- Plugins are deferred (`ClientPlugin`, `worker_plugin`); the replayer's eager plugin is the only seed ([CLONE-MAP](docs/CLONE-MAP.md) §"M6 Lane 8 stage 5" → "Builder surface" and "Divergences", 2027-01-01; §"M6 Lane 5" → "Deferred (blocked)").
- Deployment versioning is the build-id arm only (`WorkerVersioningStrategy::None { build_id }`); `WorkerDeploymentBased` is absent ([CLONE-MAP](docs/CLONE-MAP.md) §"Worker heartbeat loop" → "Divergences", 2027-01-01; §"M6 Lane 8 stage 5" → "Builder surface").
- TLS at connect is partial: an `https://` target or a set `tls_options` opens `grpc.ChannelConfig.tls_url` (custom CA, or the system roots). A matching `domain` is the connect host, which is what gets verified. Client certificates, a SNI that differs from the connect host, and disabling host verification are not expressible — Blood's channel takes a trust store and always verifies `url.host` — so those options fail the connect rather than being silently dropped. A Temporal Cloud target with a public CA and no mTLS is reachable; mTLS is not ([CLONE-MAP](docs/CLONE-MAP.md) §"envconfig" → "TLS fields (POLISH #8 — updated 2027-01-01)", 2027-01-01 — the TLS lane landed in PR #87; [POLISH](docs/POLISH.md) #8).
- The client worker registry is **multi-worker** and ported: their `slot_providers` + `all_workers` map becomes one registration-ordered `Vec<ClientWorkerEntry>`, with the registration lifecycle (`Worker.register_on` … `finalize_shutdown`), the N-worker eager-start selection, and **18 of their `worker.rs` legs passing by name** + 5 lifecycle legs + a live two-workers-on-one-queue leg ([CLONE-MAP](docs/CLONE-MAP.md) §"Client worker registry — multi-worker", 2027-01-01). **What is deferred is only the production shuffle order** — upstream shuffles the selection order in production builds, the port is always registration-ordered; it only reorders which same-queue worker answers an eager reservation.
- A finished run leaves the cache at cache 0 before the eviction's activation completes, so a server-side `UnhandledCommand` rejection is not mapped to an eviction reason the way upstream's core maps it ([CLONE-MAP](docs/CLONE-MAP.md) §"INTEG-TAIL — the live-integration sweep's leftovers, re-verified" → "Divergences", 2027-01-02).

## Security

This SDK talks to a Temporal server and runs with the permissions of the user who
starts it. Read [SECURITY.md](SECURITY.md) before reporting a vulnerability. Do not
open a public issue for security reports.

### `allow_private_ips` defaults to `true`

`ConnectionOptions.allow_private_ips` defaults to `true`. It has **no upstream
counterpart** (sdk-rust reaches the same behavior through `ChannelConfig`, not through
an option), and it is deliberate here: the dev server listens on loopback and the
`grpc` stack refuses loopback/private-IP targets unless they are opted in, so a
plain `http://localhost:7233` would otherwise be rejected.

The consequence is that by default this SDK will open a channel to a private or
loopback address. Set `allow_private_ips: false` for a target that is a public
address, and treat a target URL as untrusted input if it comes from configuration
you did not write. The divergence is logged in
[docs/CLONE-MAP.md](docs/CLONE-MAP.md) (divergence log, 2026-12-31) and is tracked as
POLISH #9.

## License

[MIT](LICENSE.txt), matching temporalio/sdk-rust. Vendored `.proto` trees keep their
own upstream licenses. See [NOTICE](NOTICE) and the `LICENSE` files under
[`packages/protos/protos`](packages/protos/protos).
