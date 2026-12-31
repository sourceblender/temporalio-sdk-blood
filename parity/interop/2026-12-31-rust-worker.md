# Interop: Blood client `get_result` vs the real Rust `hello-world-worker` — 2026-12-31

**Verdict: GREEN.** A Blood starter (`packages/client`) drives the *real* sdk-rust
`hello-world-worker` on a real `temporal server start-dev`, and `WorkflowHandle.get_result`
returns `Hello, Temporal!`. This closes the "Phase-2-pending" gap in
`packages/client/live_tests.blood` (docs/CLONE-MAP.md, 2026-12-31 entry).

| Item | Result |
|---|---|
| Rust worker build (temp copy, `cargo 1.100.1`) | clean — 395 crates, 0 warnings, 0 errors, 1m10s |
| Blood `start_workflow` → Rust worker picks it up | pass (`workflow_type=HelloWorldWorkflow`, `task_queue=hello-world`) |
| Blood `get_result` → `"Hello, Temporal!"` | pass (26–36 ms, one long poll) |
| Blood start payload decoded by the Rust data converter | pass (`start input decoded=Temporal`) |
| `CloseEvent` filter shape on real history | 1 event, `WorkflowExecutionCompleted`, `new_execution_run_id == ""` |
| Channel pool under 8 concurrent long polls | 8 channels opened, all results correct, 23–75 ms |
| Two *parked* long polls, concurrent vs sequential | 3002 ms vs 6003 ms → real overlap |
| Side-by-side with the Rust starter | identical result string |

## Versions

| Thing | Value |
|---|---|
| Blood port | `/Users/ericmey/Projects/temporalio-sdk-blood` — session started at `277f1f8`; the `packages/client/live_tests.blood` change from this run landed in `e0d2762` (a concurrent session committed it), `parity/` is still untracked |
| sdk-rust reference | `5aee6c924f036acff448acb07422745c7e348a95` (2026-12-28), copied to `$TMP/opencode/sdk-rust-build` |
| Temporal dev server | `temporal version 1.11.0 (Server 1.33.0, UI 2.61.0)`, `temporal server start-dev`, h2c `127.0.0.1:7233` |
| Blood toolchain | `blood 0.0.28 (#43475fb3, store vintage #b6a0044a)` |
| Rust toolchain | `rustc 1.100.1 (20ddd0171 2026-11-25)` / `cargo 1.100.1 (3acc79c0c 2026-11-05)` — auto-installed from the repo's `rust-toolchain.toml` (`channel = "1.100"`); the preinstalled default was `stable 1.101.0` |
| Worker deps (from the build log) | `tonic 0.14.9`, `tonic-prost 0.14.9`, `prost 0.14.4`, `tokio 1.54.1`, `hyper 1.12.0`, `rustls 0.23.48`, `aws-lc-rs 1.19.0`, `opentelemetry 0.32.0`, `temporalio-sdk 1.4.0`, `temporalio-sdk-core 0.13.0` |

## Commands

```sh
# 1. Build the Rust worker from a temp copy (never build in the read-only checkout).
rsync -a --exclude target ~/Projects/sdk-rust/ \
  /private/var/folders/4v/ljqmggfx0bbdc6nlr0w1r5fc0000gn/T/opencode/sdk-rust-build/
cd /private/var/folders/4v/ljqmggfx0bbdc6nlr0w1r5fc0000gn/T/opencode/sdk-rust-build
cargo build --features examples --example hello-world-worker      # 1m10s, clean

# 2. Run it (task queue `hello-world`, workflow `HelloWorldWorkflow`).
TEMPORAL_ADDRESS=http://127.0.0.1:7233 \
  cargo run --features examples --example hello-world-worker

# 3. Side-by-side: their starter.
cargo run --features examples --example hello-world-starter

# 4. Our starter, from the Blood port.
cd /Users/ericmey/Projects/temporalio-sdk-blood
TEMPORAL_LIVE=1 TEMPORAL_RUST_WORKER=1 \
  blood test packages/client/live_tests.blood --show-output
```

`TEMPORAL_ADDRESS` is set because the example's envconfig default is `http://localhost:7233`
(`crates/client/src/envconfig.rs:45`) and the dev server listens on IPv4 only.

## Transcript

Rust worker (`rust-worker.log`):

```text
    Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.48s
     Running `target/debug/examples/hello-world-worker`
Worker started on task queue: hello-world
```

Rust starter (`hello-world-starter`), same server, same worker:

```text
Started workflow, run_id: Some("01a2cdb1-39eb-76b2-a011-0322e57438b8")
Workflow result: Hello, Temporal!
```

Blood client (`blood test packages/client/live_tests.blood --show-output`, 5/5 pass):

```text
temporalio.client.live: get_result against the real Rust hello-world worker (depth 0, Direct) native
  pass cases=1
live_tests.blood:260: blood-client: started workflow_id=blood-rust-interop-e5bf68ff-4a22-4df6-81e3-d9ac21a29f94 run_id=01a2cdb1-b00d-7733-ba1b-5cda71a1e2bb
live_tests.blood:268: blood-client: get_result=Hello, Temporal! after 36 ms
live_tests.blood:283: blood-client: CloseEvent filter returned 1 event(s): EventType.WorkflowExecutionCompleted
live_tests.blood:296: blood-client: close event result payload decoded=Hello, Temporal!
live_tests.blood:313: blood-client: full history=EventType.WorkflowExecutionStarted, EventType.WorkflowTaskScheduled, EventType.WorkflowTaskStarted, EventType.WorkflowTaskCompleted, EventType.ActivityTaskScheduled, EventType.ActivityTaskStarted, EventType.ActivityTaskCompleted, EventType.WorkflowTaskScheduled, EventType.WorkflowTaskStarted, EventType.WorkflowTaskCompleted, EventType.WorkflowExecutionCompleted
live_tests.blood:329: blood-client: workflow_type=HelloWorldWorkflow
live_tests.blood:335: blood-client: task_queue=hello-world
live_tests.blood:344: blood-client: start input decoded=Temporal
live_tests.blood:360: blood-client: describe status=Completed history_length=11

temporalio.client.live: concurrent get_result long polls on one channel pool (depth 0, Direct) native
  pass cases=1
live_tests.blood:402: blood-client: started 8 runs, awaiting all results at once
live_tests.blood:426: blood-client: 8 concurrent get_result long polls took 75 ms, all results correct
live_tests.blood:440: blood-client: sequential get_result after the burst took 99 ms

temporalio.client.live: two parked long polls overlap on one channel pool (depth 0, Direct) native
  pass cases=1
live_tests.blood:522: blood-client: started unpolled workflow_id=blood-parked-1a9c50b5-e487-47fb-a176-571f151ae0f8 run_id=01a2cdb1-b00d-731c-b461-054310f73cc0
live_tests.blood:554: blood-client: two sequential parked long polls took 6003 ms
live_tests.blood:572: blood-client: two concurrent parked long polls took 3002 ms

ok listed=0 picked=5 executed=5 passed=5 failed=0 skipped=0 refused=0
```

The full history is the proof that a real worker ran it: two workflow tasks (one to schedule the
activity, one to complete) and one activity, `history_length=11`.

## What `get_result`'s close-event matching saw on real history (vs the fake)

Real server, real worker:

* the `CloseEvent` + `wait_new_event` request returns **exactly one** event —
  `WorkflowExecutionCompleted` — so the ported `match` takes the same arm the fake drives in
  `workflow_handle_tests.blood`;
* `new_execution_run_id == ""`, so `follow_runs` stops instead of looping;
* `result` is one `json/plain` payload (`encoding: json/plain`) that decodes to
  `"Hello, Temporal!"` — our JSON-only converter reads the Rust worker's `serde` output verbatim;
* the start payload round-tripped the other way too: the `WorkflowExecutionStarted` event carries
  one `json/plain` payload decoding to `"Temporal"`, i.e. the Rust worker's data converter
  accepted what `RawValue.from_json("Temporal")` wrote.

No divergence from the fake-driven behavior: same event, same attributes, same payload shape. The
only real-server difference is *how* the wait happens (next section).

## Server long-poll semantics measured here (server 1.33.0)

Probes against an open run with no worker (`blood-live-tq`), one raw
`GetWorkflowExecutionHistory` call each:

| Call | Deadline | Elapsed | Events | `next_page_token` |
|---|---|---|---|---|
| `AllEvent`, empty token | 4 s | 2 ms | 2 | 130 B |
| `AllEvent`, position token | 4 s | 3000 ms | 0 | 130 B |
| `CloseEvent`, empty token | 4 s | 3001 ms | 0 | 130 B |
| `CloseEvent`, position token | 4 s | 3001 ms | 0 | 130 B |
| `AllEvent`, position token | 2 s | 1001 ms | 0 | 130 B |

Two consequences worth knowing:

1. **The park is `deadline − ~1 s`**, not a fixed server constant: 2 s → 1001 ms, 4 s → 3000 ms.
   With our `LONG_POLL_TIMEOUT_MS = 70_000` a single `get_result` poll therefore parks ~69 s and
   pins one pooled channel for that long.
2. **An open run never yields an empty `next_page_token`** — the server answers a parked poll with
   zero events *and* a 130-byte position token. `fetch_history_for_run` only stops when the token
   is empty, so on an open run it keeps long-polling inside its page loop until the close event
   arrives with an empty token; that is how `get_result` terminates here. `get_result_raw`'s
   "long poll returned nothing → poll again" branch (proven against the fake) is therefore not
   reached against this server version. sdk-rust's `stream::unfold` uses the identical
   `exhausted = output.next_page_token.is_empty()` rule (`crates/client/src/workflow_handle.rs`,
   `fetch_history_for_run`), so this is inherited behavior, not a port bug — but it does mean
   `WorkflowHandle.fetch_history(wait_new_event: true)` on an *open* run never returns in either
   SDK.

## Channel pool under long-poll + concurrency

`ChannelPool` (one `grpc.Channel` per concurrent call lane, free-list reuse, discard on sticky
`failure()`) held up:

* **8 concurrent `get_result` long polls** through one pool via `std.tasks.par_map`: all 8 results
  correct, 23–75 ms for the whole burst (a single sequential `get_result` afterwards took
  97–112 ms). A sequential run afterwards still worked, i.e. channels went back to the free list.
* **Two genuinely parked polls**: 6003 ms sequential vs **3002 ms concurrent** — they overlap, so
  each got its own channel (`grpc`'s `recv` is blocking per call; one shared channel would
  serialize, docs/grpc-spike.md §3).
* External confirmation from `lsof -nP -iTCP:7233 -sTCP:ESTABLISHED` sampled every 50 ms during a
  full live run (the Blood test process is the `cohort.bin`/`selected.bin` temp binary, truncated
  by `lsof`):

  ```text
   83  1 hello-wor| 5 temporal|          # idle baseline: worker + server side
   61  1 cohort.bi| 1 hello-wor| 6 temporal|
   31  2 cohort.bi| 1 hello-wor| 7 temporal|
    1  4 cohort.bi| 1 hello-wor| 9 temporal|
    1  9 cohort.bi| 1 hello-wor| 14 temporal|   # peak: 8 concurrent lanes + the connect
  ```

  The pool opened 9 TCP connections at peak (8 in-flight `get_result` lanes + the connect) and the
  server side mirrored them (5 → 14). No sticky-failure churn was observed; deadline-exceeded
  paths were exercised only with `max_retries: 1` overrides.

## Divergences / notes for docs/CLONE-MAP.md (dated 2026-12-31)

Not applied here (this session owns `packages/client` + `parity/` only):

1. **Replace** the 2026-12-31 "`get_result` live interop is Phase-2-pending: no `cargo`/`rustc`"
   entry: the toolchain exists (rustup, `1.100.1` from `rust-toolchain.toml`) and the interop is
   green — `packages/client/live_tests.blood` now has `get_result against the real Rust
   hello-world worker` and `concurrent get_result long polls on one channel pool`, gated on
   `TEMPORAL_LIVE=1` **and** `TEMPORAL_RUST_WORKER=1`.
2. **Add** (observation, inherited from sdk-rust, not a divergence): a parked
   `GetWorkflowExecutionHistory` on an *open* run answers with 0 events **and** a non-empty
   position token (measured 130 B, server 1.33.0), so `fetch_history_for_run` never exhausts while
   the run is open — `WorkflowHandle.fetch_history(wait_new_event: true)` never returns for an open
   run, in both SDKs. `get_result` is unaffected (CloseEvent filter, and the closed run answers
   with an empty token).
3. **Add** (measurement): the dev server parks a history long poll until ~1 s before the client's
   deadline (2 s → 1001 ms, 4 s → 3000 ms), so our 70 s `LONG_POLL_TIMEOUT_MS` parks ~69 s per
   poll and holds one pooled channel for that long — worth remembering when sizing pool lanes.
4. No divergence surfaced in close-event matching: real history matched the ported arms exactly.

## Suite status after this change

* `blood test` (no env): **0 failed**, 6 skipped — the 3 pre-existing skips plus the 3 new
  live-gated tests (`concurrent get_result long polls`, `get_result against the real Rust
  hello-world worker`, `two parked long polls overlap`). The pass count moved 98 → 114 because
  another session added `packages/core` tests during this run; `packages/client`'s own count is
  unchanged.
* `blood check packages/client` — ok; `blood lint packages/client/live_tests.blood` — 0 findings.
* `blood check` (workspace) was ok when run; `packages/core` is being written concurrently by
  another session and has since shown in-flight type errors that are not from this change.

## Files touched

* `packages/client/live_tests.blood` — `live_find_event`, `rust_worker_enabled`,
  `ParkedPollTarget` + `live_parked_poll`, and three new gated tests (no behavior changes to the
  client itself).
* `parity/interop/2026-12-31-rust-worker.md` — this file (new directory).
