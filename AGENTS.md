# temporalio-sdk-blood — agent working notes

**Mission:** port [temporalio/sdk-rust](https://github.com/temporalio/sdk-rust) to the
[Blood](https://github.com/anomalyco/blood) language as a **faithful port** — same crate
boundaries, same public naming (`temporalio_*` → `temporalio.*`), same docs and Temporal
references — intended as an upstream submission to Temporal as the SDK they don't have yet.
This is NOT a Serum-style reshape: divergences are last resorts, each logged with a date and
reason in docs/CLONE-MAP.md.

## First steps for a fresh session

1. Load the `blood` skill (global, `~/.config/opencode/skills/blood`).
2. `blood --version` must print 0.0.28 (pinned in `workspace.blood`).
3. `blood test` — packages other than an in-flight slice should pass.
4. Read [docs/CLONE-MAP.md](docs/CLONE-MAP.md) before porting a crate.
5. Reference checkout: `~/Projects/sdk-rust` — READ-ONLY, never edit.

## Layout (Blood packages; mirrors sdk-rust crates 1:1 — `temporalio-X` crate → `temporalio.X` package)

- `packages/protos` ← `temporalio-protos` crate (103 vendored .proto files + generated code)
- `packages/common` ← `temporalio-common` crate (shared types, retry policy, telemetry)
- `packages/client` ← `temporalio-client` crate (gRPC service client, workflows, schedules, Nexus)
- `packages/core` ← `temporalio-sdk-core` crate (the engine: workers, task machines, replay — 110k LOC)
- `packages/workflow` ← `temporalio-workflow` crate (workflow determinism, wft runner)
- `packages/sdk` ← `temporalio-sdk` crate (user-facing ergonomic layer)
- `packages/streams` ← `temporalio-streams` crate
- NOT ported (decide per docs/CLONE-MAP.md): `sdk-core-c-bridge` (Blood needs no C FFI bridge —
  it compiles natively), `common-wasm`, `macros` (→ Blood `@derive`), `contrib/*`, examples.

## Rules of the house

- **Faithful first.** Match their public API names and module docs; keep their doc comments'
  Temporal concept explanations (with links to docs.temporal.io). When Blood idiom forces a
  change, log it in the CLONE-MAP divergence section with a dated entry.
- **Attribution stays.** MIT license file (`LICENSE.txt`, matching sdk-rust), credit to
  temporalio in README and in each ported file's doc header
  ("Ported from temporalio/sdk-rust `<path>` @ `<commit>`").
- **Before writing any reusable helper:** `blood pkg search <kw>` + `blood map --sig 'std.*<kw>*'`
  — see docs/BLOOD-FIRST.md; `grpc`, `proto`/`proto.gen`, `tls`, `schedule` (retry/backoff) may
  erase whole source modules.
- **Inner loop:** edit → `blood test`. **Finish:** `blood check` + `blood lint`; `blood build`
  for demos.
- **Format:** before final checks/commits, run `bloodstack-lint --write <files>` on the `.blood`
  files you changed (the `blood-format` skill; per-file args only, never
  `packages/protos/gen` or `packages/protos/.work`, re-read a file after formatting before
  editing it further). Repo-wide formatting belongs in a commit of its own.
- **Port in vertical slices**: a user-visible behavior end-to-end (e.g. "start-a-workflow via
  client against a dev server"), failing test first, mirroring the sdk-rust test/example that
  proves it (their `hello-world-starter`/`-worker` pairs and `integ_tests` are the parity oracle).
- **Effects over globals:** Rust traits/async services map to Blood `needs { ... }` +
  `provide { ... }` in tests. TLS/crypto: `crypto.awslc` + `tls.awslc` in `main` (allow_ffi).
- **gRPC/protos:** check `blood pkg add grpc` + `proto.gen` codegen against their build.rs
  pipeline BEFORE hand-porting generated code.

## Definition of done (per slice)

1. Mirrors the assertions of the corresponding sdk-rust tests (parity oracle = their test suite).
2. Runs against a real `temporal server start-dev` at least once, side by side with the Rust SDK
   doing the same workflow (interoperability is the acceptance bar — Temporal's server is the
   same server; our client/worker must speak identical wire behavior).
3. Divergences (if any) logged dated in docs/CLONE-MAP.md.