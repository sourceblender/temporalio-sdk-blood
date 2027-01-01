# Examples

Runnable programs that double as this port's acceptance scripts. Each one is its
own workspace member (Blood allows one `pub fn main` per package) and runs the
whole loop: connect, start a workflow, run a `Worker` against it, read the result.

| example | what it shows | upstream oracle |
|---|---|---|
| [`signal_handler/`](signal_handler) | a workflow waits for a signal, then completes | `crates/sdk-core/tests/integ_tests/workflow_tests/signals.rs` |
| [`query/`](query) | a running workflow answers a query | `crates/sdk-core/tests/integ_tests/workflow_tests/queries.rs` |
| [`update/`](update) | a workflow accepts an update (with a validator) | `crates/sdk-core/tests/integ_tests/workflow_tests/updates.rs` |
| [`timer/`](timer) | a workflow waits on a server-side timer | `crates/sdk-core/src/replay.rs` |
| [`child_workflow/`](child_workflow) | a parent starts a child and awaits its result | `crates/sdk/src/workflow.rs` |

Each program reads `TEMPORAL_ADDRESS` (default `http://localhost:7233`) and
`TEMPORAL_NAMESPACE` (default `default`):

```sh
temporal server start-dev                       # in another terminal
blood run temporalio.examples.signal_handler.main
```

or build one as a binary:

```sh
blood build temporalio.examples.signal_handler.main -o ./signal-handler
TEMPORAL_ADDRESS=http://127.0.0.1:7233 ./signal-handler
```

Every example has an offline test that drives its workflow definition through the
lang executor directly (no server), so `blood test` proves the example's shape:

```sh
blood test examples
```

`shared/` holds the plumbing the programs share (the env-var config, the uuid
helpers, the print helper).

---

# Hello World

This sample shows a basic workflow that calls a single activity and returns the result.

Ported from temporalio/sdk-rust `crates/sdk/examples/hello_world/starter.rs` @ `5aee6c9`
(MIT, © Temporal Technologies). Their starter starts `HelloWorldWorkflow` on the `hello-world`
task queue with the argument `"Temporal"` and prints the result their `workflows.rs` produces
(`format!("Hello, {}!", name)`).

Only the **starter** side is ported so far: `packages/sdk` (the worker) is not landed yet, so the
worker in step 2 is the reference Rust `hello-world-worker`. The Blood starter talks to it over the
wire — same server, same task queue, same payloads — which is the interop acceptance bar
(AGENTS.md, "Definition of done" #2).

### Running this sample

1. `temporal server start-dev` to start the Temporal server.

2. In another terminal, start the worker. The reference checkout is read-only, so build from a copy
   (`cargo` writes `target/`):

   ```bash
   rsync -a --exclude target ~/Projects/sdk-rust/ "$TMP/sdk-rust-build/"
   cd "$TMP/sdk-rust-build"
   TEMPORAL_ADDRESS=http://127.0.0.1:7233 \
     cargo run --features examples --example hello-world-worker
   ```

   `TEMPORAL_ADDRESS` is required here: the example's envconfig default is
   `http://localhost:7233` (`crates/client/src/envconfig.rs:45`) and the dev server listens on
   IPv4 only.

3. In another terminal, run the workflow:

   ```bash
   cd /Users/ericmey/Projects/temporalio-sdk-blood
   TEMPORAL_ADDRESS=http://127.0.0.1:7233 blood run temporalio.examples.main
   ```

   or build a binary once and run it:

   ```bash
   blood build temporalio.examples.main -o ./hello-world-starter
   TEMPORAL_ADDRESS=http://127.0.0.1:7233 ./hello-world-starter
   ```

The starter should print:

    Started workflow, run_id: Some("01a2cddc-3446-7465-b803-1dfc7c47d4a0")
    Workflow result: Hello, Temporal!

### Environment

| Variable | Default | Used for |
|---|---|---|
| `TEMPORAL_ADDRESS` | `http://localhost:7233` | server URL (`ConnectionOptions`) |
| `TEMPORAL_NAMESPACE` | `default` | namespace (`ClientOptions`) |
| `TEMPORAL_MAX_INCOMING_GRPC_BYTES` | 134217728 | inbound message cap |

These are the two variables their `ClientOptions::load_from_config` reads; `envconfig` itself
(TOML profiles, TLS, API keys, `grpc_meta`) is deferred, so `starter_connection_options` /
`starter_client_options` read them directly (docs/CLONE-MAP.md).

### Tests

`hello_world_starter_tests.blood` drives the same starter through the client package's scripted
call layer (`temporalio.client.GrpcCaller.Scripted`) — no server needed — and asserts the start
request (`HelloWorldWorkflow` / `hello-world` / `"Temporal"`), the `get_result` long poll and the
printed transcript:

```bash
blood test examples
```

### What differs from their starter

Everything below is forced by what the port has today; each is logged in docs/CLONE-MAP.md.

- `HelloWorldWorkflow::run` (a typed workflow fn) is `UntypedWorkflow.new("HelloWorldWorkflow")`;
  typed handles arrive with `temporalio.workflow`.
- `main` provides the transport explicitly — `std.sys.Host`, `std.tasks.PoolTasks`,
  `http.DnsLookup`, `tls.Disabled` (h2c dev server; use `tls.awslc` for Temporal Cloud) and the
  `ChannelPool.Live` + `GrpcCaller.Network` call layer — because Blood has no ambient runtime.
- Errors propagate out of `main` instead of being rendered: the ported error enums have no
  `Show`/`Display` yet, so an uncaught failure prints `blood failure: <type>`.
