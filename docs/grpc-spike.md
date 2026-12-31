# `grpc` behavioral spike — 2026-12-31

Scratch app `/private/var/folders/4v/.../T/opencode/grpc-spike/app` (Blood **0.0.28**; deps `grpc`, `proto`, `http`, `tls`).
Target: the user's `temporal server start-dev`, h2c `127.0.0.1:7233`, service `grpc.health.v1.Health` (`Check` unary +
`Watch` server-streaming), messages hand-written over `proto.Writer`/`proto.Reader` — no generated code.
`main` provides `{ std.sys.Host, std.tasks.PoolTasks, http.DnsLookup, tls.Disabled }` (`tls.Disabled` suffices for h2c).

## Verdict

| # | Item | Verdict | Measured |
|---|---|---|---|
| 1 | Unary round-trip | **PASS** | `Check` → `SERVING`, 2 B payload, <1 ms |
| 2 | Metadata + deadline | **PASS** | 4 headers (incl. `-bin`) accepted; 1.5 s `Watch` → `DeadlineExceeded` @1501 ms; default 30 s @30000 ms; `without_default_timeout()` never expires |
| 3 | Channel concurrency | **PARTIAL** | interleaved-recv on one channel 2–3× fastest for short calls; `Shared<Mutex<Channel>>` serializes (10 s vs 5 s) |
| 4 | Envelope limits | **BLOCKER** | `with_envelope_limits` works, but `http.H2Config.streaming()` caps one message at **4 259 840 B**; `ChannelConfig` has no `h2` knob |
| 5 | Sticky failure / reconnect | **PASS** | `failure()` sticky, 3rd call fails in 0 ms; a new channel recovers |
| 6 | Long-poll shape | **PASS + caveat** | 70 s deadline encodes (`"70S"`), cancel works, but `recv` is per-call blocking → head-of-line stall |

## 1. Unary round-trip — PASS

```blood
let url: http.Url = try { http.parse_url("http://127.0.0.1:7233/")? } catch { _ => fail grpc.Status.invalid_argument("bad url") }
let cfg = grpc.ChannelConfig.cleartext_url(move url)?.with_private_ips()
let ch = grpc.Channel.open(move cfg)?      // needs Net, Poll, Clock, Random, http.HostLookup, tls.Tls
defer grpc.Channel.close(move ch)
let reply: grpc.UnaryReply = grpc.Channel.unary(
    mut ch, "/grpc.health.v1.Health/Check", body.view_of(), grpc.CallOptions.default())?
```

`app-headers=0 app-trailers=0` is **correct**, not a bug: `grpc.Metadata` strips `:status`, `content-type`, `grpc-*`
and hop-by-hop names, so `grpc-status` folds into the `Status` (non-Ok fails the call) instead of appearing as
metadata. `Metadata.append` *rejects* those keys (`InvalidArgument: reserved metadata key`).

## 2. Metadata + deadline — PASS

```blood
let m = grpc.Metadata.new()
m.append("temporal-namespace", "default")?
m.append("client-name", "blood-spike")?
m.append_bytes("x-spike-bin", [1u8, 2u8, 3u8])?
let opts = grpc.CallOptions.default().with_metadata(move m).with_timeout_ms(5_000)
let rx = grpc.Channel.server_stream(mut ch, "/grpc.health.v1.Health/Watch", body.view_of(), opts)?
loop { let next = grpc.Channel.recv(mut ch, rx)?; if next is .None { break } }
grpc.Channel.release(mut ch, rx)
```

`Watch` delivers the current status immediately, then parks; the deadline fires at 1501 ms and kills **only that
call** (a sibling `Check` still returned `SERVING`). Default 30 s confirmed: `CallOptions.default()` on a default
channel → `DeadlineExceeded` at exactly 30000 ms. `without_default_timeout()` sends no `grpc-timeout` — the same
`Watch` was still blocked when `timeout 8` killed it. `format_timeout_wire(70 s)` = `"70S"`, `(30 s)` = `"30S"`.

## 3. Channel concurrency — PARTIAL (8 calls, loopback, `PoolTasks`)

| Pattern | Elapsed |
|---|---|
| (a) sequential on one `Channel` | 1218–1952 µs |
| (b) 8 forks over `Shared<Mutex<Channel>>` | 1270–1591 µs (**no speedup — serialized**) |
| (c) 8 forks, one fresh `Channel` each | 1038–1303 µs |
| (d) one channel, 8 calls opened up front then interleaved `recv` | **541–675 µs** |

(d) is real multiplexing on one connection and the ergonomic winner for batches of short calls:

```blood
let pair = grpc.Channel.open_call(mut ch, path, grpc.CallOptions.default(), .Open)?
grpc.Channel.send_last(mut ch, pair.0, body.view_of())?
receivers.push(pair.1)                        // open all, then drain
for i in 0..receivers.len() { let rx = receivers[i]; let next = grpc.Channel.recv(mut ch, rx)?; grpc.Channel.release(mut ch, rx) }
```

(b) compiles, but the mutex makes it a queue, not a multiplexer: two 5 s long polls in 2 forks over one
`Shared<Mutex<Channel>>` took **10002 ms**; the same two polls on two channels took **5001 ms**. Traps in (b):
`Shared.release_mutex` is **rejected** because `grpc.Channel` owns a linear `std.os.Fd` — use
`release_mutex_with<grpc.Channel>(move s) { move v => grpc.Channel.close(move v) }` (only the last release runs the
drop closure, so outer + per-fork releases are both safe). `.share()` must be called **inside** the `fork` body; a
linear outer `Shared` cannot be captured by move. And `with_mutex`'s closure must swallow its own failure
(`try { one_check(mut c)? } catch { … }` *inside* it) — `?` in the closure body plus an outer `?` is rejected.

## 4. Envelope limits — BLOCKER for the 128 MiB cap

`with_envelope_limits` does exactly what it says at the gRPC layer: `frame_message(5 MiB, default limits)` →
`ResourceExhausted: message exceeds send limit`; `Deframer(5 MiB frame, default 4 MiB recv cap)` → `received message
exceeds limit`; `Deframer(…, 128 MiB recv cap)` → `decoded 1 msg, 5 242 880 B`.

End-to-end it is capped far lower. `Channel.open` hardcodes `http.H2Config.streaming()`, whose
`max_send_body = http.H2_STREAM_WINDOW = 4_259_840`, and `ChannelConfig` exposes **no** `h2` setter (only
`with_private_ips` / `with_connect_timeout_ms` / `with_default_timeout_ms` / `without_default_timeout` /
`with_envelope_limits` / `with_queue_limits`). On a 128 MiB-envelope channel:

```
1 048 576 B and 4 194 304 B payloads -> on the wire (server answered)
4 259 835 B payload -> on the wire; server: ResourceExhausted: received message larger than max (4259835 vs. 4194304)
4 259 836 B and 5 242 880 B payloads -> ResourceExhausted: http/2 send buffer limit exceeded  <-- local H2 EnhanceYourCalm
```

The outbound wall is `payload + 5 <= 4_259_840`. A locally refused send leaves the channel usable (`unary` releases
the stream; the next `Check` returned `SERVING`). **`TEMPORAL_MAX_INCOMING_GRPC_BYTES` = 128 MiB is unreachable with
grpc 0.0.28 as shipped** — it needs an upstream `ChannelConfig.with_h2_config(...)` / `http.H2Config` override.
Raise `with_queue_limits(max_messages, max_bytes)` (default 64 / 8 MiB) alongside.

## 5. Sticky failure / reconnect — PASS

```
Channel.open to dead 127.0.0.1:7298   -> Unavailable: network: 127.0.0.1:7298: Connection refused
call 1 through a TCP relay            -> SERVING
relay drops the connection; call 2    -> Internal: http/2 protocol error
grpc.Channel.failure(ch)              -> .Some(Internal: http/2 protocol error)
call 3 on the same (dead) channel     -> same status in 0 ms   (no socket wait = sticky)
NEW Channel.open to 127.0.0.1:7233    -> SERVING               (recovery)
```

The retry-loop-opens-a-new-channel design is validated. **Gotcha:** transport death does not always map to
`Unavailable` — a hard peer reset surfaced as `Internal`. Classify on `Channel.failure()` being `.Some(_)` (any code),
not on the code alone, and discard + reopen.

## 6. Long-poll shape — PASS, one caveat

- `cancel` on a live 70 s-deadline stream → next `recv` fails `Cancelled: client cancelled`; channel stays usable.
- Sibling **deadlines** fire on time even while another `recv` is parked: two 5 s long polls on one channel both
  expired at 5001 ms.
- **Head-of-line blocking on response-driven completion**: a fast unary sent at 0 ms was only *observable* at
  5001 ms because `recv` on the long poll was parked (queued, not lost). There is no non-blocking / poll-style receive
  in the public API, and a parked `recv` monopolises the channel — from that thread no other call can be opened, sent
  or received. So 70 s workflow-task long polls work, but **one in-flight long poll per Channel per thread**; two
  pollers ⇒ two Channels. A single connection's `Arc`-cloneable concurrency has no single-Channel equivalent.

## Recommended `temporalio.client.Connection` ownership model

1. `Connection` holds **config, not a channel**: URL, envelope + queue limits, default timeout, metadata template
   (`temporal-namespace`, `client-name`, `client-version`, `authorization`).
2. A **channel pool keyed by call lane** — one `grpc.Channel` per concurrent in-flight call (and per poller), created
   lazily, cached in a `Shared<Mutex<Vec<Channel>>>` free-list. A call checks one out, runs, returns it; if
   `Channel.failure()` is `.Some(_)` it is discarded instead of returned.
3. **Never** one `Shared<Mutex<Channel>>` behind forks for long polls (10 s vs 5 s), and **never** several long polls
   on one channel from one thread (measured 5 s stall).
4. Batch short unary calls with open-all-then-interleave-`recv` (3d, 2–3× faster) only when all complete promptly.
5. Retry: cold `Channel.open` failure is `Unavailable` (retryable); mid-life failure is sticky and any code — reopen.
6. Every fn touching a channel declares `needs { std.sys.Net, std.sys.Poll, std.sys.Clock, std.sys.Random,
   http.HostLookup, tls.Tls }`; `main` provides `std.sys.Host, std.tasks.PoolTasks, http.DnsLookup` plus
   `tls.Disabled` (h2c) or `tls.awslc.Sys` + `tls.awslc.Live` (TLS, `allow_ffi: true`).

## Blood 0.0.28 gotchas hit

- `std.os.args()[0]` is the **first argument**, not argv[0] (`args[1]` silently falls through to the default).
- `try { … }` only catches failures raised with `?` / `fail` (`try { f() }` is rejected). `Task.join_ok(move t) -> T`
  (not `Result`), so `??` is rejected; `CallReceiver`/`CallSender` fields are private (index the `Vec`). Struct errors
  in `catch`: `grpc.Status { code, message }` / `{ .. }`; `Code` shows as `Code.DeadlineExceeded`.
- `package.blood` needs explicit `Dep`s for `http` **and** `tls` plus `Grant { via: ["grpc","http","schedule"] }` and
  `Grant { via: ["grpc","http","tls.io"] }` (grants for *direct* deps are rejected). `blood run main.blood` drops
  package deps — use `blood run <entry>` / `blood build <entry> -o bin`. `blood check` clean, `blood lint` advice-only.
