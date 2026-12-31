# Blood-first inventory (gatekeeper checklist)

Every reusable helper must survive `blood pkg search <kw>` + `blood map --sig 'std.*<kw>*'`
before it gets written. Verified against the v0.0.28 registry (2026-12-31, first pass from the
Serum project; extended here for Temporal concerns).

## Temporal port → what Blood already gives us

| sdk-rust depends on (Rust) | Blood already ships |
|---|---|
| `tonic`/`prost` gRPC + protobuf | `grpc` (clients/servers), `proto` + `proto.gen` (encoding + codegen) |
| `rustls`/TLS | `tls.awslc` (audited AWS-LC) + `http.tls` pattern from Serum |
| `tower` retry/backoff | `schedule` (retry/backoff/jitter), `ratelimit` |
| `tracing`/opentelemetry | `std.Log` + `otel`/`metrics`/`log` packages |
| tokio async runtime | `std.tasks` (PoolTasks, scope/fork/all/race, `with_timeout`), `std.sync.Channel`/`Sink`, `std.sim` for deterministic tests |
| futures/async-stream | `std.tasks` + `Channel` (see `crates/streams` eval — likely near-empty) |
| `uuid`, `chrono`, `url`, `hex`, `base64`, `regex` | `std.{time,url,enc}`, `regex` pkg |
| `derive_more`/`thiserror`/`async-trait` | `@derive` + Blood traits/`needs` services |
| `futures-timer` / sleeps | `std.tasks.sleep`, `std.time` |

## Gate rules

1. No hand-rolled gRPC framing, protobuf codec, retry loops, or async executors — registry
   check first, report what was checked and rejected.
2. **Faithful naming still allows Blood internals:** public API mirrors `temporalio_*`; the
   plumbing under it is `grpc`/`proto`/`std.tasks`, not transliterated tonic/prost/tokio.
3. Deterministic tests via `std.sim` (SimClock for timer-heavy workflow code) — Temporal's
   engine is timing-sensitive; this is our biggest testing lever vs Rust.
4. TLS/crypto: `crypto.awslc` + `tls.awslc` provided in `main`, never `Unaudited` outside tests.

## Harvested ownership notes (from Serum, 2026-12-31) — don't re-explore

- A `fork` may borrow an outer `Sink`/`Channel` but must call `.share()` **inside** the fork.
- Linear state in a layer needs a `move` param + `defer` to release.
- `Shared<Mutex<T>>` release needs `release_mutex` (`release_mutex_with` for linear `T`).
- `provide { ... }` works inside helper fns and forks.
- `buf<T>` needs `.view_of()` to iterate.
- `match` on a borrowed enum yields **views** — clone the value or match an owned clone.
- `??` binds looser than `==`.
- A dep's `caps` must stay within the consumer's ceiling; grants are approved at the root
  `workspace.blood` only.
- `http` ships SSE; AWS-LC auto-downloads and links on macOS arm64 with zero clang setup.