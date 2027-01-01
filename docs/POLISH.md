# Polish backlog (from the examples friction report, 2026-12-31)

Collected while porting `hello-world-starter` — the papercuts a starter author meets in the
first 30 lines. Full context: docs/API-AUDIT.md + this list; each item gets a CLONE-MAP entry
when actually changed. Ordered by submission impact.

## UX (cheap, high signal)
1. **`Client.connect_live`** (or pool-providing `Connection.connect`): transport wiring is
   manual + order-sensitive today — two nested `provide`s over 7 layers, and
   `Connection.from_options` must run BEFORE connect (invisible runtime constraint). Erases
   ~10 lines vs their one-liner `Connection::connect(opts).await?`.
2. **Error messages**: client error enums have no `Show` — a refused connection prints exactly
   `blood failure: temporalio.client.ClientConnectError` where theirs prints the tonic status.
   (Surface-hardening pass is adding these now — tracked in API-AUDIT fix #3.)
3. **`get_result_json<T>()`** to hide `RawValue` + turbofish in the hello-world case.
4. **Non-consuming `start_workflow`** (theirs `&self`; ours `move c` forces `client.clone()`
   for a second call) — evaluate `needs`-style reborrow or clone-cheap wrapper.
5. **A facade/alias story** for the fully-qualified-everything wall (Blood language fact —
   document the convention rather than fight it).

## Structural (phase-scoped)
6. **Typed workflows** (`HelloWorldWorkflow::run` vs stringly `UntypedWorkflow.new("...")`) —
   arrives with `temporalio.workflow` (machines phase).
7. **envconfig** (TOML profiles, TLS, api_key, grpc_meta) — deferred Phase-1 divergence;
   examples hand-roll `TEMPORAL_ADDRESS`/`TEMPORAL_NAMESPACE` meanwhile.
8. **TLS opt-in footgun**: h2c needs explicit `provide { tls.Disabled }`; Temporal Cloud needs
   `tls.awslc` + `allow_ffi`; `ConnectionOptions` has no TLS field yet — pair with the
   envelope/`ChannelConfig` upstream work.
9. **`allow_private_ips = true` default** — deliberate for dev-server h2c, but security-
   relevant and no upstream counterpart: must be called out in submission README.
10. **Examples ergonomics**: `blood run temporalio.examples.main` (no `--example` shorthand,
    no per-example binary names); examples must be a workspace member for host authority.

## Known-good (keep, note in submission docs)
- `ConnectionOptions.new(target)` is simpler than their `#[builder(start_fn, into)]`.
- Our faithful `http://localhost:7233` default worked against the IPv4-only dev server where
  THEIR worker needed `TEMPORAL_ADDRESS=http://127.0.0.1:7233` (see parity/interop/).

## Status
Live proof achieved 2026-12-31: Blood starter → real Rust `hello-world-worker` →
`Workflow result: Hello, Temporal!` (identical to their binary's output; transcript in
examples/README.md + git history of PR landing examples/).

2027-01-01 progress: **#2 closed** (PR #7 — error enums carry their `#[error]` texts).
**#5/#6 partially closed** (PR #15 lang slice — `ActivityRef<In,Out>` hides the stringly type +
`RawValue` turbofish at activity call sites; typed workflow *handles* ride with
`packages/workflow`). **#1, #3, #4** still open. New core follow-ups from PR #15: cancellable
poll wait (racing `Channel.recv` drops the loser — measured), and `Worker` shareability for
concurrent workflow+activity lang loops (polls are sequential today: correct for hello-world,
wrong when a second WFT arrives during an activity).
2027-01-01: **#1, #3, #4 CLOSED** (M3 lane): `Client.connect_live` + `Transport.Live` (one
provide, ordering trap impossible), `get_result_json<T>()`, `start_workflow_borrowed`. Live
proof: transport → connect_live → borrowed start → `get_result_json=Hello, Temporal!` in 16 ms
against the real Rust worker. Divergences logged in CLONE-MAP §"Client ergonomics".

2027-01-01: **#7 CLOSED** (`feat/envconfig`): TOML profiles, env precedence, api_key, grpc_meta, and
the address scheme are live via `ClientOptions.load_from_config`. TLS cert/CA/SNI bytes are
parsed and carried on `ConnectionOptions.tls_options` and are inert at connect (still #8).
Examples still hand-roll `TEMPORAL_ADDRESS`/`TEMPORAL_NAMESPACE` — not switched, to avoid
changing hello-world when a `temporal.toml` or `TEMPORAL_API_KEY` is present.

2027-01-01: converter seam LANDED (additive DataConverter value type + ClientOptions field) —
get_result_json's "tied to deferred seam" wording now points at the existing type. Audit
"runner-up" fix done; memo()/search_attributes() typed wrappers remain a follow-up (raw-proto
accessors + memo_view). Additivity proved: `packages/core`, `packages/sdk` and `examples` are
untouched; the seam's patch applies onto the concurrent `packages/core` branch (`b2c4b22`) with
`blood check` clean and 321/321 offline tests green.
