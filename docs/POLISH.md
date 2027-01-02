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
   the AUTHORING half arrived with stage 7 (2027-01-01): the typed context/options/handlers/
   cancellation/event-group surface is `packages/workflow` (their `temporalio-workflow` crate
   boundary, CLONE-MAP stage-7 entry). The REMAINING half — their `#[workflow]` proc macro
   deriving the descriptor from the type — is deferred with dated reasoning (Blood has no proc
   macros; the hand-written `RegisteredWorkflow` literal IS the declarative equivalent).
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

2027-01-01: **#6 authoring half CLOSED** (M6 Lane 8 stage 7 — `feat/m6-lane8-stage7-crate-boundary`):
the typed workflow surface is `packages/workflow` (their `temporalio-workflow` crate boundary —
context, options, cancellation, event groups, runtime-model types; `packages/sdk/workflows.blood`
4634 → 1562 lines). Suite unchanged (991/0/46 offline, 1032/0/5 live), build gate 6/6. The
macro-derived registration half stays deferred with dated reasoning (CLONE-MAP stage-7 entry);
#5's facade story is unchanged — the stage-7 move makes the fully-qualified wall bigger and
more honest (every moved type is `temporalio.workflow.X` at the call sites; Blood has no
re-exports).

## Item-by-item verification (2027-01-01, `feat/ci-build-gate`)

Every item above was re-checked **in the tree** before being closed or deferred, per
the standing rule: check before porting AND before deferring. The verdicts below are
the current state; the prose items #1–#10 above are the original statements and are
left as written (they are the historical record of the friction).

| # | verdict | evidence in-tree | closed by |
|---|---|---|---|
| 1 | **CLOSED** | `Client.connect_live` — `packages/client/client.blood:53`; `Transport.Live` — `packages/client/transport.blood` | PR #19 (`8d158a4`, commit `03ed44a`) |
| 2 | **CLOSED** | `impl std.Show for ClientConnectError` and 9 more — `packages/client/errors.blood:379-487` | PR #7 (`97077ca`, commit `5b57104`) |
| 3 | **CLOSED** | `WorkflowHandle.get_result_json<T: std.Json>` — `packages/client/workflow_handle.blood:410` | PR #19 (`8d158a4`) |
| 4 | **CLOSED** | `Client.start_workflow_borrowed` — `packages/client/client.blood:556` | PR #19 (`8d158a4`) |
| 5 | **CLOSED** (docs-only) | the convention is now written down: one `temporalio.<crate>` namespace per package (`package.blood`'s `name:`), the packages table in README.md, and the per-call-site `ActivityRef<In, Out>` (`packages/sdk/activities.blood:84`) hides the stringly activity type. The wall is Blood's, and the convention is documented rather than fought. | PR #15 (`f72f043`, commit `9d2899c`) + README.md |
| 6 | **PARTIAL** | `ActivityRef` hides the stringly *activity* type (PR #15). **The authoring half CLOSED 2027-01-01** (M6 Lane 8 stage 7 — `feat/m6-lane8-stage7-crate-boundary`): the typed workflow surface is `packages/workflow` — their `temporalio-workflow` crate boundary, **3,784 LOC across 8 files** (`workflow_context.blood` 2,071 · `options.blood` 778 · `runtime_model.blood` 305 · `event_groups.blood` 290 · `cancellation.blood` 189 · `event_groups_tests.blood` 98 · `package.blood` 24 · `workflow.blood` 29). (`packages/workflow/workflow.blood` is a 29-line crate-name stub, but it is one of eight files, not the whole package.) What still holds is the **macro-derived registration half** — `start_workflow` still takes a stringly `UntypedWorkflow` (`packages/client/workflow_handle.blood:111`), because Blood has no proc macros; the descriptor is hand-written registration data (CLONE-MAP §"Phase-2 step 5 (M5b-2a-1/Lang)" 2026-12-31 · §"Proc-macro decision" 2027-01-01). | PR #15 (`f72f043`) for `ActivityRef`; M6 Lane 8 stage 7 (2027-01-01) for the authoring half |
| 7 | **CLOSED** | `ClientOptions.load_from_config` — `packages/client/envconfig.blood:1099`; reads `TEMPORAL_CONFIG_FILE`/`TEMPORAL_PROFILE`/TOML profiles plus `TEMPORAL_ADDRESS`, `TEMPORAL_NAMESPACE`, `TEMPORAL_API_KEY` and 9 `TEMPORAL_TLS_*` vars (`packages/client/envconfig.blood:373-396`) | PR #72 (`d661c01`, commit `cda355e`) |
| 8 | **PARTIAL** | Expressible half is live (`feat/gap-fixes-6`): `Connection.channel_config` opens `grpc.ChannelConfig.tls_url` when the target is `https://` or `tls_options` is set. Field status below. Still not expressible: client certs, a SNI that differs from the connect host, disabling host verification. | this pass |
| 9 | **CLOSED** (docs-only) | `allow_private_ips` defaults to `true` (`packages/client/connection.blood:176`) and is a deliberate divergence (CLONE-MAP divergence log, 2026-12-31). It is now **called out in the submission README** — a new `### allow_private_ips defaults to true` subsection under Security, with the consequence (a private/loopback target is reachable by default) and the mitigation (`allow_private_ips: false`). | this pass (README.md) |
| 10 | **CLOSED** (docs-only) | the runnable commands are documented where a reviewer looks: README.md's "Run an example" table + `examples/README.md` both give `blood run temporalio.examples.<name>.main` and `blood build … -o ./<name>`. The two remaining sub-claims are Blood-language facts, not defects: `blood build` has no `--example` shorthand (`blood help build` lists none), and examples must be workspace members for host authority (documented in `examples/package.blood`). | this pass + PR #77 (`9ad41b7`) |

### What this pass changed

Only docs and CI — no `packages/*` code was touched, so every item that needs a code
change is left as a **named follow-up** for the owning lane:

- **#6 typed workflows** → the **authoring half is CLOSED** (M6 Lane 8 stage 7, 2027-01-01):
  `packages/workflow` is the typed workflow surface (their `temporalio-workflow` crate
  boundary — context, options, cancellation, event groups, runtime-model types). What is
  still deferred is the **macro-derived registration half**: Blood has no proc macros, so
  `start_workflow` still takes a stringly `UntypedWorkflow` and the descriptor is hand-written
  registration data (CLONE-MAP §"Proc-macro decision" 2027-01-01).
- **#8 TLS at connect** → the expressible half landed (`feat/gap-fixes-6`). Remaining gaps are
  Blood's: no client-certificate slot on `grpc.ChannelConfig` / `tls.ClientConfig`, no SNI
  separate from `url.host`, host verification cannot be disabled. See the field table below.
- **memo()/search_attributes() typed wrappers** (carried over from the converter-seam note)
  → still open: `packages/client` raw-proto accessors + `memo_view`.

### #8 field status (2027-01-01, `feat/gap-fixes-6`)

Their `add_tls_to_channel` (`crates/client/src/lib.rs`) applies tonic TLS when `tls_options` is
`Some`: custom CA or native roots, optional `domain_name`, optional client identity. Blood's
`grpc.ChannelConfig.tls_url` takes a `tls.TrustStore`, requires `https://`, and verifies
`url.host`. `http.H2Socket.connect` takes that store and no client certificate.
`tls.ClientConfig` has no identity field (`tls.ServerIdentity` is server-only).

| field | status |
|---|---|
| scheme `https` / `tls_options` present | **consumed** — `tls_url` instead of `cleartext_url`. An `http://` target with `tls_options` is rewritten to `https` keeping host and port (their `tls_config` upgrades the endpoint). Proven: private-CA handshake in `tls_connect_tests.blood`, and a live spot-check that `https://127.0.0.1:7233` does not fall back to cleartext against the dev server |
| `server_root_ca_cert` | **consumed** — PEM → `tls.TrustStore.from_pem`, the only roots passed to `tls_url`. Empty or unparseable fails with their "none could be parsed" / "Failed to parse CA certificate PEM" texts |
| no CA (TLS on) | **consumed** — `tls.TrustStore.system()` (their `with_native_roots`). Needs `std.sys.TlsRoots`, which `std.sys.Host` already provides |
| `domain` | **consumed when it equals the connect host** (case-insensitive, brackets ignored) — that is the name `tls_url` already verifies. **Refused when it differs**: no separate SNI / origin override, so connecting would verify the wrong name |
| `client_tls_options` (cert + key) | **refused** — no client-certificate slot. Connecting without the cert would silently drop mTLS. Their `Identity::from_pem` path has no Blood equivalent on the client channel |
| `disable_host_verification` | **still dropped** at `build_tls_options`, matching their drop. Not expressible anyway: `tls_url` always verifies `url.host` |
| `server_cert_verifier` | **not ported** (not on our `TlsOptions`; their custom rustls verifier) |
| `client_cert_resolver` | **not ported** (`dynamic-tls` feature; tonic cannot do it either without a custom connector) |

### The CI build gate (new, 2027-01-01)

Item 10's "the README's quickstart command was broken" had a second half that the polish
list never tracked: **CI never built a binary**. `blood check`, `blood test` and `blood lint`
all pass on a tree whose `blood build` is broken — Blood excludes a `*_tests.blood` file from
a build but includes it in `check` — so a helper defined in a test file can be out of the
build's scope while the file that calls it is in it. That is how `main` @ `791a27f` carried
27 `unbound_name` rejections into the README's quickstart.

Fixed instance: `e8af8c8` (PR #77) renamed four `core_tests_*.blood` files to
`core_*_tests.blood`. **The class was unguarded**, so this pass adds the gate:
`tools/build-examples.sh` builds every entry point in the workspace, and a dedicated
`build` job in CI runs it. Teeth observed, not assumed — at `d3bc64e` (the direct parent of
the fix, all six example packages present) `check` is ok, `test` is 968/0, `lint` is 3, and
the build gate **fails with 162 `unbound_name` rejections**; at `main` (`9ad41b7`) the same
command list passes 6 of 6.

