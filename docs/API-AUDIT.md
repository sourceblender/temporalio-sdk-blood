# Public-API audit — `temporalio-sdk-blood` vs `temporalio/sdk-rust`

**Date:** 2026-12-31 (original) · **refreshed 2027-01-01** (M7-prep) · **refreshed 2027-01-02**
(the API-audit refresh) · **refreshed 2027-01-01** (the submission refresh) · **refreshed
2027-01-01** (the multi-worker refresh) · **RPC-surface refresh 2027-01-01**
(`feat/client-rpc-surface`) · **refreshed 2027-01-02** (the `temporalio-common` surface
refresh, `feat/common-surface`) — *the 2027-01-02 figures are verified at
`feat/common-surface` on 2027-01-02; the RPC-surface figures are verified at
`feat/client-rpc-surface` on 2027-01-01; the 2027-01-01 multi-worker figures are verified at
`dc9b017` on 2027-01-01; the 2027-01-01 figures are verified at `f2c81bf` on 2027-01-01; the
2027-01-02 figures are verified at `ad0c057` on 2027-01-02; the 2027-01-01 figures are
verified at `bb24de2` on 2027-01-01; the 2026-12-31 figures are the original snapshot*
**Ours:** `/Users/ericmey/Projects/temporalio-sdk-blood` @ `feat/common-surface` (2027-01-02)
**Theirs:** `~/Projects/sdk-rust` @ `5aee6c9` (temporalio/sdk-rust 1.4.0) — READ-ONLY
**Question:** what will a Temporal reviewer see when they diff our public surface against
sdk-rust's, and where does that diff read as *sloppy* rather than *idiomatic translation*?

Read alongside [CLONE-MAP.md](CLONE-MAP.md) (the divergence log) — every "unlogged" verdict
below means "not in the CLONE-MAP divergence log as of `a37658e`".

> **Refresh 2027-01-02 (the `temporalio-common` surface refresh) — verified at
> `feat/common-surface` on 2027-01-02.** The `temporalio-common` crate read **14 of 89 =
> 15.7 %** — the lowest of the five crates, and the first number a reviewer sees after the
> headline. The `feat/common-surface` lane CLASSIFIED all 89 of that crate's public names
> (68 ported, 21 deferred with a counted reason) and ported the cheap majority in seven
> families. Those 21 names are the parity roll-up's **name** unit (§7.2) — not 21
> additional test-leg deferrals. **The upstream denominator is unchanged** (89 types, pinned at sdk-rust
> `5aee6c9`) and **the coverage method is unchanged** — `--self-test` still reproduces
> PR #85's published upstream figures exactly (CI's `api-audit` job checks it).
>
> **What moved:** `temporalio.common` moves **14 / 89 = 15.7 % → 68 / 89 = 76.4 %** and
> the whole-repo total moves **30.3 % → 42.5 %** (137 → 192 of their 452). The
> `temporalio-client`, `temporalio-common-wasm` and `temporalio-sdk` per-crate COVERAGE
> figures are unchanged.
>
> **The lane also changed the METHOD's "ours" column.** A Blood `shareable service` IS a
> public type — the compiler names it as the substitute for a trait object ("use a closed
> `enum` with one variant per case, a generic parameter `<T: Trait>` (monomorphized, no
> vtable), or a `service` with one `layer` per implementation") — but
> `tools/api-audit-count.py`'s `OURS_TYPE_RE` matched only
> `pub struct|enum|trait|type|union`. It now matches a `service` too. The consequence is
> that the *ours*-side type count of every package moves (`temporalio.common` 31 → 87,
> `temporalio.core` 282 → 294, `temporalio.client` 113 → 116); the per-crate COVERAGE
> numbers move only where a crate's names were ported as services. The change is recorded
> in docs/CLONE-MAP.md's "The `temporalio-common` surface" section (divergence 11) and in
> the tool's own source.
>
> **The 21 names that remain deferred are LEDGERED, one row each**, in docs/CLONE-MAP.md's
> "The `temporalio-common` surface" section: each row says `deferred — blocked on X` (the
> thing this repo would have to build first) or `deferred — n/a: …` (why BLOOD cannot
> express the shape — a trait object, an associated type, a `OnceLock` cell, a third-party
> SDK type). The old snapshots below are kept as dated snapshots.

> **Refresh 2027-01-01 (M7-prep).** The 2026-12-31 snapshot predates the M3 / M4 / M5 / M6
> lanes, so its headline counts, its per-file surface tables and its coverage percentages
> were stale. This refresh recomputes **every number** in §0, §5 and §7 mechanically from
> `origin/main` @ `a37658e` — the *method* is unchanged (same regexes, same exclusions),
> so the two snapshots are directly comparable. The narrative findings (§1, §2, §3, §4, §6)
> are the 2026-12-31 reading and are **not** re-verified item by item; where a refresh
> number contradicts one of them, the refresh number wins and the stale claim is called
> out. The delta is summarised in §0.1.

> **Refresh 2027-01-02 (the API-audit refresh) — verified at `ad0c057` on 2027-01-02.**
> The 2027-01-01 headline was recomputed at PR #85's `bb24de2`. Since then the
> **envconfig (#72)**, **registry (#70)**, **proto closure (#66)**, **heartbeat (#68)**,
> **TLS (#87)** and **ListWorkers** lanes grew the public surface, so the headline
> coverage was stale again. This refresh recomputes **every number** in §0 and §5
> mechanically, with the **same method** — the counting regexes and the exclusions are
> unchanged, so the three snapshots are directly comparable.
>
> **The numbers are now produced by a script**, the same way the parity roll-up is
> ([tools/count-parity.py](../tools/count-parity.py)): **`tools/api-audit-count.py`** is
> the source of truth, and it reproduces PR #85's upstream figures *exactly*
> (179 / 232 / 4, 89 / 85 / 10, 99 / 211 / 8, 85 / 134 / 2 — total 452 / 662 / 24),
> which is the check that the method did not drift.
>
> **The headline moved: type coverage 25.2 % → 30.1 %** (114 → 136 of their 452 public
> types). The per-crate movement is in §5.1; the *ours*-side surface is in §0.2's
> headline table. The old numbers are kept visible as dated snapshots — §0.1's table
> still carries the 2026-12-31 and 2027-01-01 columns, and §5.1 keeps its 2027-01-01
> column.

> **Refresh 2027-01-01 (the submission refresh) — verified at `f2c81bf` on 2027-01-01.**
> The 2027-01-02 snapshot was taken at `ad0c057`. Since then the **INTEG-TAIL (#103)**,
> **cancel-lang-surface (#102)** and **live-ratelimit (#101)** lanes landed, so the
> *ours*-side surface and the test counts moved again. This refresh re-runs the same
> script (`tools/api-audit-count.py`) and the same `blood test` / `tools/status.sh`
> measurement, so the three snapshots stay comparable.
>
> **The METHOD did not drift** — `python3 tools/api-audit-count.py --self-test` still
> reproduces PR #85's published upstream figures **exactly** (179 / 232 / 4,
> 89 / 85 / 10, 99 / 211 / 8, 85 / 134 / 2 — total 452 / 662 / 24 / 1138). That
> self-test is CI's `api-audit` job; the figures below are therefore comparable with
> every earlier snapshot in this document.
>
> **What moved:** the *ours*-side public surface grew by **18 items**
> (`temporalio.client` 494 → **496**, `temporalio.core` 1209 → **1219**,
> `temporalio.sdk` 131 → **132**, `temporalio.workflow` 137 → **140**;
> `temporalio.common` **213** unchanged). The **upstream** side is unchanged — it is
> pinned at sdk-rust `5aee6c9`. **Type coverage is unchanged at 30.1 %** (136 of their
> 452 public types): the lanes that landed added *implementations*, not new public
> types on our side that map to upstream names.
>
> **What moved in the RPC surface:** the ported RPC count is now **30**, not 28 — the
> worker-descriptor lane (`RecordWorkerHeartbeat`, `DescribeWorker`,
> `ListWorkers`) landed after the 2027-01-02 snapshot. The upstream denominator is
> unchanged (239 proto declarations + 2 `HealthService` RPCs = **241**).
>
> **What moved in the test counts:** the tree now runs **1017 offline passes / 92
> skips / 0 failures (1109 declared)** and **1100 live passes / 9 skips** against a dev
> server. The live figure is measured, but see the **live-flakiness caveat** in §7.1
> — the live suite is not reliably green on every run.

> **Refresh 2027-01-01 (the multi-worker refresh) — verified at `dc9b017` on 2027-01-01.**
> **PR #105 (the multi-worker registry) landed** after the 2027-01-01 snapshot, so the
> *ours*-side surface and the test counts moved again. This refresh re-runs the same
> script and the same `blood test` / `tools/status.sh` measurement, so the four snapshots
> stay comparable. **The METHOD did not drift** — `--self-test` still reproduces PR #85's
> published upstream figures exactly (CI's `api-audit` job checks it).
>
> **What moved:** `temporalio.client` 496 → **513** (the registry's 3 new types +
> its methods), `temporalio.core` 1219 → **1222**, `temporalio.sdk` 132 → **134**,
> `temporalio.workflow` **140** unchanged, `temporalio.common` **213** unchanged. The
> **upstream** side is unchanged (pinned at sdk-rust `5aee6c9`), so **type coverage is
> unchanged at 30.1 %** (136 of their 452) and **ported RPCs are unchanged at 30 of 241**.
> The test counts moved to **1039 offline passes / 93 skips / 0 failures (1132 declared)**
> and **1123 live passes / 9 skips**.
>
> **The convention this document uses throughout:** every figure carries the **SHA it was
> verified at** and the **date it was verified on**, in the form *"verified at `<SHA>` on
> `<YYYY-MM-DD>`"*. A number without that pair is a *snapshot*, not a current measurement.
>
> **Refresh 2027-01-02 (audit #5, second pass) — verified at `bc1b8b8` on 2027-01-02.**
> Two more landings moved the tree since the `13aecb6` reading: #113 (the deferred
> triage — 2 new legs + 7 reclassifications) and #114 (the
> `buffer_wft_if_outstanding_work` lane). **The METHOD did not drift** —
> `--self-test` still reproduces PR #85's published upstream figures exactly.
>
> **What moved:** `temporalio.core` 1225 → **1230** (283 types / 896 fns / 51 consts —
> the WFT-buffer lane's `tb_buffer` / `tb_take_next` and the triage's legs);
> `temporalio.client` **523**, `temporalio.workflow` **143**, `temporalio.sdk` **134**
> and `temporalio.common` **213** are unchanged. The **upstream** side is unchanged
> (pinned at sdk-rust `5aee6c9`), so **type coverage is unchanged at 30.3 %**
> (137 of their 452); the per-crate figures are unchanged too
> (`temporalio-client` 74/179 = 41.3 %, `temporalio-common` 14/89 = 15.7 %,
> `temporalio-common-wasm` 23/99 = 23.2 %, `temporalio-sdk` 26/85 = 30.6 %).
> **Ported RPCs are unchanged at 37 of 241.** The test counts moved to **1074
> offline passes / 97 skips / 0 failures (1171 declared)** and **1162 live passes /
> 9 skips**; the live-gated leg count moved 95 → **96**.
>
> **The `13aecb6` reading below is kept as a dated snapshot** — it is one landing
> pair behind, and the gap is exactly the two landings named here.
>
> **Refresh 2027-01-02 (audit #5, first pass) — verified at `13aecb6` on 2027-01-02.**
> Six landings moved the tree since the `dc9b017` snapshot: #107 (the sticky-cache-miss
> leg fix), #109 (`feat/wft-order` — the `workflow_failure_errors` **set**), #110
> (`feat/client-rpc-surface` — the RPC widening), #111 (`feat/live-load` — the
> three-denominator RPC framing), #112 (`feat/worker-restart` — the `failed_completion`
> convert arm) and the intervening merges. **The METHOD did not drift** —
> `--self-test` still reproduces PR #85's published upstream figures exactly.
>
> **What moved:** `temporalio.client` 513 → **523**, `temporalio.core` 1222 → **1225**,
> `temporalio.workflow` 140 → **143**, `temporalio.sdk` **134** unchanged,
> `temporalio.common` **213** unchanged. The **upstream** side is unchanged (pinned at
> sdk-rust `5aee6c9`), so **type coverage moved to 30.3 %** (137 of their 452 — one
> more mapped type in `temporalio-sdk`, now 26 of 85 = 30.6 %); the other crates are
> unchanged (`temporalio-client` 74/179 = 41.3 %, `temporalio-common` 14/89 = 15.7 %,
> `temporalio-common-wasm` 23/99 = 23.2 %). **Ported RPCs are unchanged at 37 of 241**,
> and the three denominators are unchanged (123 declarations / 28 proxier call sites /
> 54 any-call sites). The test counts moved to **1067 offline passes / 96 skips /
> 0 failures (1163 declared)** and **1154 live passes / 9 skips**.
>
> **A convention this document now uses throughout:** every figure carries the
> **SHA it was verified at** and the **date it was verified on**, in the form
> *"verified at `<SHA>` on `<YYYY-MM-DD>`"*. A number without that pair is a
> *snapshot*, not a current measurement.

---

## 0. Method

* **Theirs:** `rg` over `crates/{client,common,common-wasm,sdk}/src/**/*.rs`, truncated at each
  file's first `#[cfg(test)]` module so test-only items are excluded. Counts are
  `pub struct|enum|trait|type|union`, `pub fn` (incl. `async`/`const`), `pub const|static`.
  The five gRPC service traits in `crates/client/src/grpc.rs` are macro-generated
  (`proxier!`) and are counted separately because their methods are the RPC surface.
* **Ours:** `blood map --sig --in packages/<pkg>` (blood 0.0.28) — the authoritative public
  namespace surface, cross-checked with `rg` over `packages/*/**.blood` excluding
  `*_tests.blood` and the generated `packages/protos/gen/` tree. The two agree exactly.
* **Coverage metric (§5):** *type-level* — for each of their public types, is there an
  ours-side counterpart? A counterpart is either an identifier match in our public type
  surface (excluding the generated `packages/protos` tree, whose names are Temporal's
  protobuf message names and not a ported API) or a rename the CLONE-MAP divergence log
  records. Anything else is a gap. This is a stricter, mechanical metric than the
  2026-12-31 audit's judgement-call tally, and it is reproducible.
* **RPC surface:** counted from the vendored upstream protos under
  `packages/protos/protos/` — the same files `packages/client/client_rpc_surface_tests.blood`
  reads — so the denominator is the protos' own RPC declarations, not a hand-kept list.
* **Status vocabulary:** `matched` (same name, same role, same shape) · `renamed` (same role,
  different spelling — reason given) · `subset` (ours exists but is missing named members) ·
  `absent` (no counterpart; phase given) · `added` (ours has no counterpart in sdk-rust).
* Doc-comment retention is judged against AGENTS.md's rule: *"keep their doc comments' Temporal
  concept explanations (with links to docs.temporal.io)"*.

### 0.0 The script — `tools/api-audit-count.py` (2027-01-02; `--ours-column` added 2027-01-01)

**The numbers in this document are produced by a script, not by hand.** That is the
same discipline [tools/count-parity.py](../tools/count-parity.py) applies to the parity
roll-up: a number nobody can re-run drifts.

```sh
python3 tools/api-audit-count.py                  # the tables, as markdown
python3 tools/api-audit-count.py --json           # machine-readable
python3 tools/api-audit-count.py --ours-only      # just OUR public surface counts
python3 tools/api-audit-count.py --ours-column    # §7.5's "ours"-column census
python3 tools/api-audit-count.py --check          # the §5.1 block must match the measurement
python3 tools/api-audit-count.py --self-test      # the method, and the proof that --check has teeth
```

**The check that the method did not drift:** the script reproduces PR #85's *upstream*
figures **exactly** — `temporalio-client` 179 / 232 / 4, `temporalio-common` 89 / 85 / 10,
`temporalio-common-wasm` 99 / 211 / 8, `temporalio-sdk` 85 / 134 / 2, total
**452 / 662 / 24 / 1138**. If a future edit to the script breaks that reproduction, the
script is wrong, not the older document. **This self-test is CI's `api-audit` job** — it
checks the upstream tree at the *pinned* sdk-rust ref, so a moved ref fails the gate
rather than quietly restating the coverage percentage. **`--check` is the other half of
that job.** It compares §5.1's canonical block, whole-string, against a fresh
measurement. The self-test proves the method; it does not prove the docs still quote it.

**The `--ours-column` mode (added 2027-01-01)** measures §7.5's census — how many
parity rows point at a test that exists in the tree. It was **hand-tallied** before, and
it had drifted (the 2027-01-01 snapshot said 339 rows; the tree measures **482** across
**48** tables). The mode classifies each row's `ours` cell and **reports** the rows it
cannot resolve; it never changes a verdict.

**One quirk is reproduced deliberately.** PR #85 counted a `pub const fn` in **both** the
fns column and the consts column (the real `pub const`/`pub static` items are
3 / 9 / 0 / 2 and the `pub const fn`s are 1 / 1 / 8 / 0; the published figures are
4 / 10 / 8 / 2 and 232 / 85 / 211 / 134). The script reproduces that double-count so the
snapshots stay comparable, and calls it out in the source. It is a quirk of the
*published baseline*, not a new finding.

**The method's limits — read these before quoting a percentage:**

1. **It is NAME-level, not shape-level.** A port type that covers an upstream type's role
   under a different name scores as a *gap* unless the rename is logged; a port type that
   merely shares a name scores as a *port* even if its shape is a strict subset. §3's
   mapping tables are the shape-accurate view; this is the reproducible one, and PR #85
   says the two "are not directly comparable row-for-row".
2. **Generic specialisations collapse.** Upstream has `WorkflowHandle<CT,W>` **and**
   `UntypedWorkflowHandle<CT>` as two types; the port has ONE non-generic
   `WorkflowHandle`. The identifier match counts the first and misses the second (the
   script's `LOGGED_RENAMES` maps it back — an explicit, reviewed entry, not a guess).
3. **The upstream denominator is per-CRATE; the port's surface is per-PACKAGE**, and the
   port has packages with **no upstream crate** (`temporalio.core` — 279 types — and
   `temporalio.workflow` — 54). Those port-side types cannot raise the coverage number;
   they appear in the "ours" column only.
4. **Three of our namespaces are excluded from the coverage metric** because they are not
   a ported API surface: `temporalio.examples` (the acceptance-program package),
   `temporalio.protos` (the vendored protobuf glue; the generated `packages/protos/gen/`
   tree is bproto output whose names are Temporal's protobuf message names), and
   `temporalio.streams` (a placeholder stub — one `crate_name()` fn).
5. **The upstream tree is READ-ONLY and pinned** at `5aee6c9`; the numbers carry the SHA
   they were verified at.

### 0.1 What the refresh changed

**Read every column as a dated snapshot.** It was true at the SHA in its header; it is
not a current figure. The current figures are in the "headline counts" table below, and
each of them carries the SHA it was verified at.

| quantity | 2026-12-31 | 2027-01-01 (`a37658e`) | 2027-01-02 (`ad0c057`) | 2027-01-01 (`f2c81bf`) | 2027-01-02 (`dc9b017`) | 2027-01-02 (`13aecb6`) | 2027-01-02 (`bc1b8b8`) | **2027-01-02 (`feat/common-surface`)** | **2027-01-02 (`feat/logged-renames`)** | why |
|---|---:|---:|---:|---:|---:|---:|---:|---:| ---: |---|
| our `temporalio.client` public items | 216 | **425** | **494** | **496** | **513** | **523** | **523** | **526** | **526** | the M3/M5/M6 client lanes (updates, schedules, the RPC widening) landed ~209 items; then the TLS (#87), envconfig (#72) and ListWorkers lanes grew it further; +2 in the INTEG-TAIL (#103) lane; **+17 in the multi-worker registry (#105)**; **+10 in the client RPC-surface lane (#110)**; **+3 in the `feat/common-surface` lane — the "ours" column now counts Blood `service`s as types** |
| our `temporalio.common` public items | 85 | **208** | **213** | **213** | **213** | **213** | **213** | **393** | **393** | the `DataConverter` seam + payload-limits slice landed; **the `feat/common-surface` lane ported 41 upstream names under their own names and added the `service` types the method now counts (+180 items)** |
| our `temporalio.sdk` public items | ~63 | **76** | **131** | **132** | **134** | **134** | **134** | **134** | **134** | the lang slice grew (worker options, activity definitions); the count is now `temporalio.sdk` + `temporalio.workflow` |
| ported RPCs | 6 / 241 | **28 / 241** | **28 / 241** | **30 / 241** | **37 / 241** | **37 / 241** | **37 / 241** | **37 / 241** | **37 / 241** | the worker-descriptor lane (`RecordWorkerHeartbeat`, `DescribeWorker`, `ListWorkers`) landed; the multi-worker lane adds no RPC; **the `feat/client-rpc-surface` lane added seven pass-throughs (the namespace family, the three activity task-token completions, `ShutdownWorker`, and the two activity-visibility calls) and re-derived the denominator** — unchanged since |
| overall type coverage | 19.0 % | **25.2 %** | **30.1 %** | **30.1 %** | **30.1 %** | **30.3 %** | **30.3 %** | **42.5 %** | **52.0 %** | **192** of their 452 public types have a counterpart — **+55 in the `feat/common-surface` lane, all in `temporalio-common`**; **+43 in the `feat/logged-renames` audit — the tool's `LOGGED_RENAMES` now carries the 43 logged renames, zero code** |
| `temporalio-client` coverage | 22.8 % | **39.1 %** | **41.3 %** | **41.3 %** | **41.3 %** | **41.3 %** | **41.3 %** | **41.3 %** | **65.4 %** | **117** of 179 (was 74) — **+43 in the `feat/logged-renames` audit: the logged renames, zero code; the 3 audited partials are NOT credited** |
| `temporalio-sdk` coverage | 27.1 % | **20.0 %** | **29.4 %** | **29.4 %** | **29.4 %** | **30.6 %** | **30.6 %** | **30.6 %** | **30.6 %** | **26** of 85 (was 17, then 25) — the lang slice's own surface grew |
| `temporalio-common` + `-wasm` | 11.7 % | **14.4 %** | **19.5 %** | **19.5 %** | **19.5 %** | **19.5 %** | **19.5 %** | **48.9 %** | **48.9 %** | **92** of 188 (was 37) — `common` **68/89** (was 14) + `common-wasm` 24/99 (was 23) — the `feat/common-surface` lane classified all 89 of `common`'s names, and it ported `WorkerDeploymentVersion`, which upstream's `common-wasm` also declares, so the `common-wasm` denominator gains one too |
| offline tests | 758 | **761** | **1005** | **1017** | **1039** | **1067** | **1074** | see §7.1 for the current figures and their scope | see §7.1 — **unchanged: the `feat/logged-renames` lane is docs + tool, no code** | the `feat/logged-renames` lane is docs + tool — it adds no tests |
| live-gated legs (skip without a dev server) | (not separately counted) | **45** | **69** | **91** | **92** | **95** | **96** | **23** `temporalio.client.live` + **46** `temporalio.core.live` + **15** `temporalio.sdk.live` + **12** other `temporalio.core.*` live-gated legs (`core.worker` 7, `core.timer` 2, `core.docker` 2, `core.cache` 1) | **unchanged** — no new legs (docs + tool lane) | the `feat/logged-renames` lane adds no legs |
| total green with `TEMPORAL_LIVE=1` | — | **795** | **1070** | **1100** | **1123** | **1154** | **1162** | 1074 offline + the live-gated legs that ran (9 skipped) — but see the **live-flakiness caveat** in §7.1 | unchanged from the previous column — **no code in this lane**; see §7.1 for the current offline figure | the `feat/logged-renames` lane is docs + tool — no code, so no live total moves |

*(The 2027-01-01 column was measured with `tools/api-audit-count.py` and `blood test` at
`f2c81bf` on 2027-01-01; the test-count row was read from `blood test --format=json` and
`tools/status.sh` on the same tree. The 2026-12-31, 2027-01-01 and 2027-01-02 columns are
left as they were written.)*

*Current (2027-01-02 at `feat/common-surface`):* **1175 offline green** (1272 declared, 97
skipped, 0 failed) and **1263 live green** (9 skipped) *in a clean run* — the
`feat/common-surface` lane added **101 offline legs** (the seven families' legs:
13 + 23 + 15 + 7 + 18 + 13 + 12) and the live-gated legs are unchanged at 96. See §7.1 for the per-lane split, the commands, and the
caveat that the live suite does not reach 0-failed on every
run.

*(The previous current readings — 1067 offline green / 1163 declared / 96 skipped and
1154 live green at `13aecb6`, and 1039 / 1132 / 93 and 1123 at `dc9b017` — are kept in
§0.1's table above as dated columns.)*

The `temporalio-sdk` coverage *fell* while the port grew: the 2026-12-31 denominator counted
only the lang slice's own crate, whereas the refresh measures the same upstream crate
(`crates/sdk`, 85 types) against every counterpart we ship — including the ones that live in
`temporalio.core` (`PollerBehavior`, `TunerHolder`, `FixedSizeSlotSupplier`). The upstream
crate's own surface is dominated by `nexus` (15), `testing` (13), `interceptors` (11),
`worker_tuner` (10) and `workflow_replayer` (7) — 56 of its 85 types — and none of those
five modules is ported yet.

### Headline counts

*Theirs* are the upstream figures, unchanged by this pass — the script reproduces them
exactly (§0.0). *Ours* were re-derived on **2027-01-02 at `bc1b8b8`** with
`tools/api-audit-count.py` (`blood map --sig`, blood 0.0.28) — the command is in §0's
method above. The `protos` (generated) row and the `examples` / `streams` rows are
excluded from every coverage number, as §0.0's limits say.

| | types | fns | consts | total |
|---|---:|---:|---:|---:|
| their `temporalio-client` | 179 (+5 macro service traits) | 232 (+241 RPC methods) | 4 | **415** (+246) |
| their `temporalio-common` | 89 | 85 | 10 | **184** |
| their `temporalio-common-wasm` | 99 | 211 | 8 | **318** |
| their `temporalio-sdk` | 85 | 134 | 2 | **221** |
| **their total** | **452** (+5) | **662** (+241) | **24** | **1138** (+246) |
| our `temporalio.client` | 113 | 392 | 18 | **523** |
| our `temporalio.common` | 31 | 167 | 15 | **213** |
| our `temporalio.core` (the worker engine — out of scope upstream) | 283 | 896 | 51 | **1230** |
| our `temporalio.sdk` (lang slice) | 51 | 77 | 6 | **134** |
| our `temporalio.workflow` (the lang authoring surface — out of scope upstream) | 54 | 89 | 0 | **143** |
| our `temporalio.protos` / `.examples` / `.streams` *(excluded — not a ported API surface)* | 0 | 1 / 47 / 1 | 0 / 14 / 0 | **63** |
| our `temporalio.protos` (generated, for scale) | 1263 | 5159 | 129 | **6551** |

**The client row's own split** (the numbers §5.2 quotes): **84 `pub struct` + 29 `pub enum`
= 113 types**, **392 `pub fn`**, **18 `pub const`**. Verified at `13aecb6` on 2027-01-02 with

```sh
python3 tools/api-audit-count.py --ours-only   # the authoritative form
#   -> client      types=113  fns=392  consts=18  total=523
```

(the per-kind split above is the same measurement, read off `blood map --sig` by the
script's own regexes: `pub struct temporalio\.client` → 84, `pub enum` → 29, `pub fn` →
392, `pub const` → 18.)

(The `dc9b017` snapshot of this table read **83 / 29 / 112 types, 383 `pub fn`, 513
total** — verified at `dc9b017` on 2027-01-02; the RPC-surface lane (#110) added one
client type and nine fns since.)

(The 2027-01-01 snapshot of this table read **109 / 369 / 18 / 496** — verified at
`f2c81bf` on 2027-01-01 — the 2027-01-02 snapshot read **109 / 367 / 18 / 494** — verified
at `ad0c057` on 2027-01-02 — the 2027-01-01 snapshot read **108 / 364 / 18 / 490** — verified
at `bb24de2` on 2027-01-01 — and the `a37658e` snapshot read **89 / 322 / 14 / 425**. The
growth is the envconfig (#72), registry (#70), proto closure (#66), heartbeat (#68), TLS
(#87) and ListWorkers lanes, then the INTEG-TAIL (#103) lane, then the **multi-worker
registry (#105)** — which added **3 client types** (`ClientWorkerEntry`,
`RegisteredClientWorker`, `RegisteredDeployment`) and the registry's methods — and the
**client RPC-surface lane (#110)** — and the **WFT-buffer lane (#114)**, which added the
`tb_buffer` / `tb_take_next` pair to the core. The
`temporalio.core` row moved 279 → 281 → 281 → 282 → **283** and the `sdk` row 102 → 51 → 51 because
**`temporalio.workflow` is now its own package**: the 2027-01-01 "lang slice" row was
`temporalio.sdk` + `temporalio.workflow` combined, and the two are reported separately now.
`sdk` + `workflow` is 105 types / 166 fns / 6 consts / **277** — so the lang authoring
surface grew 247 → 268 → 272 → **277**.)

`packages/streams` is still a **placeholder stub** (one `crate_name()` fn); `packages/protos`
hand-glue is one `crate_name()`; the generated tree under `packages/protos/gen/` is `bproto`
output (1,263 types / 5,159 fns) and is excluded from every coverage number here — its
names are Temporal's protobuf message names, not ported API. `temporalio.examples` is the
acceptance-program package (`examples/`), not a port of an upstream crate.

**RPC surface** (from the vendored upstream protos — the same files the port's
`client_rpc_surface_tests.blood` reads):

| service | RPCs | ported |
|---|---:|---:|
| `WorkflowService` | 123 | **37** |
| `OperatorService` | 15 | 0 |
| `CloudService` | 95 | 0 |
| `TestService` | 6 | 0 |
| `HealthService` (`Health`) | 2 | 0 |
| **total** | **241** | **37** (15.4 %; 30.1 % of `WorkflowService`) |

**But "37 of 123" is not a coverage claim — there are three denominators, not two.**
Measured on the reference checkout (`~/Projects/sdk-rust` @ `5aee6c9`) and the vendored proto:

```sh
# tier 1 — proto declarations
grep -cE '^\s*rpc ' packages/protos/protos/api_upstream/temporal/api/workflowservice/v1/service.proto
#   -> 123

# tier 2 — proxier-style public wrapper call sites (NOT the reachable set)
# run in ~/Projects/sdk-rust
grep -rhoE '\bWorkflowService::[a-z_]+' crates/client/src crates/sdk-core/src \
  | sed 's/.*:://' | sort -u | wc -l
#   -> 28
```

The 28 is what `WorkflowService::name` matches. That pattern only sees `proxier!` call
sites. Tonic-style sites are invisible to it — `.poll_workflow_task_queue(request)` at
`crates/sdk-core/src/worker/client.rs:527`, `.get_system_info(...)` in
`crates/client/src/retry.rs`. **`PollWorkflowTaskQueue` is not in the 28, and every worker
calls it.** Calling the 28 "reachable" is wrong.

```sh
# tier 3 — any call site in client+core *source* (not tests): the 28, plus a
# `.snake(` whose name is a proto RPC. Same checkout.
python3 - <<'PY'
import os, re
proto = open("crates/protos/protos/api_upstream/temporal/api/workflowservice/v1/service.proto").read()
rpcs = re.findall(r"^\s*rpc\s+([A-Za-z0-9]+)\s*\(", proto, re.M)
def snake(name):
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", s)
    return s.lower()
known = {snake(n) for n in rpcs}
ws = set(); dot = set()
ws_pat = re.compile(r"\bWorkflowService::([a-z][a-z0-9_]*)")
dot_pat = re.compile(r"\.([a-z][a-z0-9_]*)\s*\(")
for base in ("crates/client/src", "crates/sdk-core/src"):
    for dirpath, _, files in os.walk(base):
        for f in files:
            if not f.endswith(".rs"):
                continue
            text = open(os.path.join(dirpath, f), errors="replace").read()
            ws.update(ws_pat.findall(text))
            dot.update(n for n in dot_pat.findall(text) if n in known)
print(len(ws | dot))
PY
#   -> 54
```

**The port implements 28 of 28 of the proxier tier, and 37 of 123 declarations. It does
not implement 54 of 54 call sites.** `PollWorkflowTaskQueue`, `RespondWorkflowTaskCompleted`,
`RespondWorkflowTaskFailed` and `RespondQueryTaskCompleted` are in the 54 and are still
deferred on the core-side worker caller (§0.5).

The 28-tier is pinned in code, so it cannot drift silently:
`packages/client/client_rpc_surface_tests.blood`'s
`the_proxier_call_site_set_is_28_declared_workflow_service_rpcs` (28 names, all declared,
all distinct) and `the_ported_set_covers_the_proxier_workflow_service_call_sites` (the
port covers that 28, asserted by the MISSING list, which is empty). The test name is the
claim: the proxier set, not the reachable surface.

**Verified at `f2c81bf` on 2027-01-01** — the RPC surface **moved**: 28 → **30**. The
worker-descriptor lane landed two more `WorkflowService` RPCs (`DescribeWorker` and
`ListWorkers`); `RecordWorkerHeartbeat` was already counted at 2027-01-02. The upstream
denominator is **unchanged**: 239 proto declarations + 2 `HealthService` RPCs = **241**.
The commands:

```sh
# the ported RPCs (the `rpc:` field each wrapper names)
git grep -h -o 'rpc: "[A-Za-z0-9]\+"' -- 'packages/client/*.blood' ':!*_tests.blood' | sort -u | wc -l
#   -> 37

# the upstream RPC total — DECLARATIONS, not lines containing "rpc "
grep -rE '^\s*rpc ' packages/protos/protos --include=service.proto | wc -l
#   -> 239   (workflowservice 123, cloudservice 95, operatorservice 15, testservice 6)
#   + the 2 HealthService RPCs  ->  241

# the WorkflowService share
grep -cE '^\s*rpc ' packages/protos/protos/api_upstream/temporal/api/workflowservice/v1/service.proto
#   -> 123

# tier 2 — proxier-style WorkflowService:: sites, NOT the reachable set
# (run in the reference checkout, ~/Projects/sdk-rust). PollWorkflowTaskQueue
# is not in this 28. The any-call-site tier is 54; command is above.
grep -rhoE '\bWorkflowService::[a-z_]+' crates/client/src crates/sdk-core/src \
  | sed 's/.*:://' | sort -u | wc -l
#   -> 28
```

The 37 ported RPCs are the list in `packages/client/client_rpc_surface_tests.blood::crst_ported_rpc_names`:
`CountActivityExecutions` · `CountWorkflowExecutions` · `CreateSchedule` · `DeleteSchedule` ·
`DescribeSchedule` · `DescribeWorker` · `DescribeWorkflowExecution` · `ExecuteMultiOperation` ·
`GetSystemInfo` · `GetWorkflowExecutionHistory` · `ListActivityExecutions` · `ListNamespaces` ·
`ListScheduleMatchingTimes` · `ListSchedules` · `ListWorkers` · `ListWorkflowExecutions` ·
`PatchSchedule` · `PollActivityTaskQueue` · `PollWorkflowExecutionUpdate` · `QueryWorkflow` ·
`RecordActivityTaskHeartbeat` · `RecordActivityTaskHeartbeatById` · `RecordWorkerHeartbeat` ·
`RequestCancelWorkflowExecution` · `RespondActivityTaskCanceled` ·
`RespondActivityTaskCanceledById` · `RespondActivityTaskCompleted` ·
`RespondActivityTaskCompletedById` · `RespondActivityTaskFailed` ·
`RespondActivityTaskFailedById` · `ShutdownWorker` · `SignalWithStartWorkflowExecution` ·
`SignalWorkflowExecution` · `StartWorkflowExecution` · `TerminateWorkflowExecution` ·
`UpdateSchedule` · `UpdateWorkflowExecution`.

**Re-derived 2027-01-01 at `feat/client-rpc-surface`** — the count moved **30 → 37**. Seven
pass-through RPCs landed (the namespace family, the three activity task-token completions, the
worker's `ShutdownWorker` and the two activity-visibility calls); the port now covers **28 of
28** of the RPCs upstream's client layer calls. See §0.5 for the 86 that remain and what each
is blocked on.

*Re-derived 2027-01-01 at `bb24de2`.* The count was **27** in this table and **28** in
§7.8 item 5 (which had it right); the code asserts `ported.len() == 28u64`
(`packages/client/client_rpc_surface_tests.blood:179`) and the name list above had **27
entries** — it was missing `RecordWorkerHeartbeat`, the RPC the worker-heartbeat lane
landed (`packages/client/worker_heartbeat_rpc.blood:12`). The command:

```sh
git grep -h -o 'rpc: "[A-Za-z0-9]\+"' -- 'packages/client/*.blood' ':!*_tests.blood' | sort -u | wc -l
#   -> 28
```

(The `\+` matters — git's default is a *basic* regex, where `+` is a literal; the broken
`'rpc: "[A-Za-z0-9]+"'` form matches nothing and returns 0. See §7.8's second trap.)

*Re-derived 2027-01-02 at `ad0c057` — the count was STILL 28, and the name list was
unchanged.* The ListWorkers work landing then was a lang/worker lane, not a client RPC, so
the RPC surface did not move. The upstream denominator was also unchanged: 239 proto
declarations + 2 `HealthService` RPCs = **241**.

*Re-derived 2027-01-01 at `f2c81bf` — the count is **30**.* The worker-descriptor lane
(`packages/client/worker_descriptor_rpc.blood`, PR #95's `feat/list-workers`) added
`DescribeWorker` and `ListWorkers` as client RPCs, so the surface grew by two.

---

## 0.5 The RPC ledger — every WorkflowService RPC that is NOT ported

**86 rows.** One row per RPC, one verdict word per row: `deferred — blocked on X`, where `X` is
the symbol, the service, or the collection type that stands between the port and the RPC. The
next reader can pick items off this list; nothing here is a paragraph.

The counts: 123 WorkflowService declarations − 37 ported = **86**. Those 86 are **not**
"uncalled". The proxier pattern (§ above) sees 28 call sites and the port implements all
28 of those, but the any-call-site tier is **54**, and several of the 86 are in that 54.
`PollWorkflowTaskQueue` is the one-line counterexample: not in the 28, called by every
worker (`crates/sdk-core/src/worker/client.rs`), still unported. Rows that used to say
"upstream calls it from no layer" for an RPC the 54-tier names have been corrected. A row
that says "blocked on the Nexus phase" can still be a real porting blocker and also be
called upstream — the blocker is why it is not ported, not a claim that nobody calls it.

Two of the rows name a caller rather than a surface, and they are the two families this lane
touched: the worker's task RPCs are blocked on the core-side worker caller (`packages/core`,
which this lane does not own), and the namespace-admin family is unwrapped WorkflowService
RPCs (not OperatorService — corrected 2027-01-02, `feat/name-audit`; upstream reaches
`RegisterNamespace` from its integration tests, not from the client layer). `ListNamespaces`,
the sibling, is wrapped (`Client.list_namespaces`).


**activity-admin** (14)

| RPC | verdict |
|---|---|
| `DeleteActivityExecution` | deferred — blocked on the activity-execution surface (upstream calls it from no layer) |
| `DescribeActivityExecution` | deferred — blocked on the activity-execution surface (upstream calls it, tonic-style, from `crates/client/src/activity/activity_handle.rs`; not in the 28) |
| `PauseActivity` | deferred — blocked on the activity-options surface (upstream calls it from no layer) |
| `PauseActivityExecution` | deferred — blocked on the activity-execution surface (upstream calls it from no layer) |
| `PollActivityExecution` | deferred — blocked on the activity-execution surface (upstream calls it, tonic-style, from `crates/client/src/activity/activity_handle.rs`; not in the 28) |
| `RequestCancelActivityExecution` | deferred — blocked on the activity-execution surface (upstream calls it, tonic-style, from `crates/client/src/activity/activity_handle.rs`; not in the 28) |
| `ResetActivity` | deferred — blocked on the activity-options surface (upstream calls it from no layer) |
| `ResetActivityExecution` | deferred — blocked on the activity-execution surface (upstream calls it from no layer) |
| `StartActivityExecution` | deferred — blocked on the activity-execution surface (upstream calls it, tonic-style, from `crates/client/src/lib.rs`; not in the 28) |
| `TerminateActivityExecution` | deferred — blocked on the activity-execution surface (upstream calls it, tonic-style, from `crates/client/src/activity/activity_handle.rs`; not in the 28) |
| `UnpauseActivity` | deferred — blocked on the activity-options surface (upstream calls it from no layer) |
| `UnpauseActivityExecution` | deferred — blocked on the activity-execution surface (upstream calls it from no layer) |
| `UpdateActivityExecutionOptions` | deferred — blocked on the activity-execution surface (upstream calls it from no layer) |
| `UpdateActivityOptions` | deferred — blocked on the activity-options surface (upstream calls it from no layer) |

**batch** (4)

| RPC | verdict |
|---|---|
| `DescribeBatchOperation` | deferred — blocked on the batch-operation surface (upstream calls it from no layer) |
| `ListBatchOperations` | deferred — blocked on the batch-operation surface (upstream calls it from no layer) |
| `StartBatchOperation` | deferred — blocked on the batch-operation surface (upstream calls it from no layer) |
| `StopBatchOperation` | deferred — blocked on the batch-operation surface (upstream calls it from no layer) |

**namespace-admin** (4)

| RPC | verdict |
|---|---|
| `DeprecateNamespace` | deferred — WorkflowService RPC (`service.proto`), not OperatorService (stale-blocker correction 2027-01-02). No client wrapper. Upstream calls it from `integ_tests`, not the client layer |
| `DescribeNamespace` | deferred — WorkflowService RPC, not OperatorService (stale-blocker correction 2027-01-02). No client wrapper. Upstream also calls it from `crates/sdk-core/src/worker/client.rs`, `heartbeat.rs` and `worker/mod.rs`; the proxier pattern misses it |
| `RegisterNamespace` | deferred — WorkflowService RPC (`service.proto:37`), not OperatorService (stale-blocker correction 2027-01-02, `feat/name-audit`). Generated `WorkflowServiceClient.register_namespace` exists and is excluded from the measured surface; `packages/client` has no wrapper and no `RegisterNamespaceOptions`. Upstream calls it from `integ_tests`, not the client layer. The sibling `ListNamespaces` IS wrapped |
| `UpdateNamespace` | deferred — WorkflowService RPC, not OperatorService (stale-blocker correction 2027-01-02). No client wrapper. Upstream calls it from `integ_tests`, not the client layer |

**nexus** (11)

| RPC | verdict |
|---|---|
| `CountNexusOperationExecutions` | deferred — blocked on the Nexus phase decision (docs/NEXUS-SCOPE.md) |
| `DeleteNexusOperationExecution` | deferred — blocked on the Nexus phase decision (docs/NEXUS-SCOPE.md) |
| `DescribeNexusOperationExecution` | deferred — blocked on the Nexus phase decision (docs/NEXUS-SCOPE.md) |
| `ListNexusOperationExecutions` | deferred — blocked on the Nexus phase decision (docs/NEXUS-SCOPE.md) |
| `PollNexusOperationExecution` | deferred — blocked on the Nexus phase decision (docs/NEXUS-SCOPE.md) |
| `PollNexusTaskQueue` | deferred — blocked on the Nexus phase decision (docs/NEXUS-SCOPE.md) |
| `RequestCancelNexusOperationExecution` | deferred — blocked on the Nexus phase decision (docs/NEXUS-SCOPE.md) |
| `RespondNexusTaskCompleted` | deferred — blocked on the Nexus phase decision (docs/NEXUS-SCOPE.md) |
| `RespondNexusTaskFailed` | deferred — blocked on the Nexus phase decision (docs/NEXUS-SCOPE.md) |
| `StartNexusOperationExecution` | deferred — blocked on the Nexus phase decision (docs/NEXUS-SCOPE.md) |
| `TerminateNexusOperationExecution` | deferred — blocked on the Nexus phase decision (docs/NEXUS-SCOPE.md) |

**rules** (5)

| RPC | verdict |
|---|---|
| `CreateWorkflowRule` | deferred — blocked on the workflow-rule surface (upstream calls it from no layer) |
| `DeleteWorkflowRule` | deferred — blocked on the workflow-rule surface (upstream calls it from no layer) |
| `DescribeWorkflowRule` | deferred — blocked on the workflow-rule surface (upstream calls it from no layer) |
| `ListWorkflowRules` | deferred — blocked on the workflow-rule surface (upstream calls it from no layer) |
| `TriggerWorkflowRule` | deferred — blocked on the workflow-rule surface (upstream calls it from no layer) |

**schedule** (1)

| RPC | verdict |
|---|---|
| `CountSchedules` | deferred — blocked on the schedule count shape (upstream calls it from no layer) |

**task-queue** (4)

| RPC | verdict |
|---|---|
| `DescribeTaskQueue` | deferred — blocked on the task-queue stats shape (upstream calls it from no layer) |
| `GetClusterInfo` | deferred — blocked on the cluster-info shape (upstream calls it from no layer) |
| `ListTaskQueuePartitions` | deferred — blocked on the task-queue partition shape (upstream calls it from no layer) |
| `UpdateTaskQueueConfig` | deferred — blocked on the task-queue config shape (upstream calls it from no layer) |

**visibility** (4)

| RPC | verdict |
|---|---|
| `GetSearchAttributes` | deferred — WorkflowService RPC (`service.proto:622`), not OperatorService (stale-blocker correction 2027-01-02). Not the `SearchAttributeValue` name (that row is not in the name tables; left for the search-attributes lane). Upstream calls it from no layer |
| `ListArchivedWorkflowExecutions` | deferred — blocked on the legacy visibility list shape (upstream calls it from no layer) |
| `ListClosedWorkflowExecutions` | deferred — blocked on the legacy visibility list shape (upstream calls it from no layer) |
| `ListOpenWorkflowExecutions` | deferred — blocked on the legacy visibility list shape (upstream calls it from no layer) |

**worker-config** (3)

| RPC | verdict |
|---|---|
| `CountWorkers` | deferred — blocked on the worker-count shape (upstream calls it from no layer) |
| `FetchWorkerConfig` | deferred — blocked on the worker-config surface (upstream calls it from no layer) |
| `UpdateWorkerConfig` | deferred — blocked on the worker-config surface (upstream calls it from no layer) |

**worker-deployment** (18)

| RPC | verdict |
|---|---|
| `CreateWorkerDeployment` | deferred — blocked on the worker-deployment surface (upstream calls it from no layer) |
| `CreateWorkerDeploymentVersion` | deferred — blocked on the worker-deployment surface (upstream calls it from no layer) |
| `DeleteWorkerDeployment` | deferred — blocked on the worker-deployment surface (upstream calls it from no layer) |
| `DeleteWorkerDeploymentVersion` | deferred — blocked on the worker-deployment surface (upstream calls it from no layer) |
| `DescribeDeployment` | deferred — blocked on the worker-deployment surface (upstream calls it from no layer) |
| `DescribeWorkerDeployment` | deferred — blocked on the worker-deployment surface (upstream calls it from no layer) |
| `DescribeWorkerDeploymentVersion` | deferred — blocked on the worker-deployment surface (upstream calls it from no layer) |
| `GetCurrentDeployment` | deferred — blocked on the worker-deployment surface (upstream calls it from no layer) |
| `GetDeploymentReachability` | deferred — blocked on the worker-deployment surface (upstream calls it from no layer) |
| `ListDeployments` | deferred — blocked on the worker-deployment surface (upstream calls it from no layer) |
| `ListWorkerDeployments` | deferred — blocked on the worker-deployment surface (upstream calls it from no layer) |
| `SetCurrentDeployment` | deferred — blocked on the worker-deployment surface (upstream calls it from no layer) |
| `SetWorkerDeploymentCurrentVersion` | deferred — blocked on the worker-deployment surface (upstream calls it from no layer) |
| `SetWorkerDeploymentManager` | deferred — blocked on the worker-deployment surface (upstream calls it from no layer) |
| `SetWorkerDeploymentRampingVersion` | deferred — blocked on the worker-deployment surface (upstream calls it from no layer) |
| `UpdateWorkerDeploymentVersionComputeConfig` | deferred — blocked on the worker-deployment surface (upstream calls it from no layer) |
| `UpdateWorkerDeploymentVersionMetadata` | deferred — blocked on the worker-deployment surface (upstream calls it from no layer) |
| `ValidateWorkerDeploymentVersionComputeConfig` | deferred — blocked on the worker-deployment surface (upstream calls it from no layer) |

**worker-versioning** (5)

| RPC | verdict |
|---|---|
| `GetWorkerBuildIdCompatibility` | deferred — blocked on the worker-versioning surface (upstream calls it from no layer) |
| `GetWorkerTaskReachability` | deferred — blocked on the worker-versioning surface (upstream calls it from no layer) |
| `GetWorkerVersioningRules` | deferred — blocked on the worker-versioning surface (upstream calls it from no layer) |
| `UpdateWorkerBuildIdCompatibility` | deferred — blocked on the worker-versioning surface (upstream calls it from no layer) |
| `UpdateWorkerVersioningRules` | deferred — blocked on the worker-versioning surface (upstream calls it from no layer) |

**workflow-admin** (6)

| RPC | verdict |
|---|---|
| `DeleteWorkflowExecution` | deferred — blocked on the core-side worker caller (upstream calls it from no layer) |
| `PauseWorkflowExecution` | deferred — blocked on the core-side worker caller (upstream calls it from no layer) |
| `ResetWorkflowExecution` | deferred — blocked on the core-side worker caller (upstream calls it from no layer) |
| `ScanWorkflowExecutions` | deferred — blocked on a scan/visibility collection type (upstream calls it from no layer) |
| `UnpauseWorkflowExecution` | deferred — blocked on the core-side worker caller (upstream calls it from no layer) |
| `UpdateWorkflowExecutionOptions` | deferred — blocked on the core-side worker caller (upstream calls it from no layer) |

**workflow-task** (7)

| RPC | verdict |
|---|---|
| `GetWorkflowExecutionHistoryReverse` | deferred — blocked on a reverse-history reader (upstream calls it from no layer) |
| `PollWorkflowExecutionTimeSkipping` | deferred — blocked on the time-skipping RPC shape (upstream calls it from no layer) |
| `PollWorkflowTaskQueue` | deferred — blocked on the core-side worker caller (`packages/core` owns the poller) |
| `ResetStickyTaskQueue` | deferred — blocked on the core-side worker caller (upstream calls it from no layer) |
| `RespondQueryTaskCompleted` | deferred — blocked on the core-side worker caller (`packages/core` owns the completion) |
| `RespondWorkflowTaskCompleted` | deferred — blocked on the core-side worker caller (`packages/core` owns the completion) |
| `RespondWorkflowTaskFailed` | deferred — blocked on the core-side worker caller (`packages/core` owns the completion) |

---

## 1. Their public API — the surface a reviewer will diff

### 1.1 `temporalio-client` (26,561 LOC, 29 files)

Root re-exports (`crates/client/src/lib.rs`):

```
Connection · Client · NamespacedClient (trait) · Namespace (enum: Name | Id)
WorkflowExecution · ListWorkflowsStream · WorkflowExecutionCount · WorkflowCountAggregationGroup
WorkflowHandle<CT,W> · UntypedWorkflowHandle<CT> · UntypedSignal · UntypedQuery · UntypedUpdate
WorkflowExecutionInfo · WorkflowExecutionResult<T> · WorkflowExecutionDescription
WorkflowHistory · WorkflowHistoryError · WorkflowResultDetails · WorkflowUpdateHandle
WorkflowExecutionStatus · RetryOptions · RpcOptions · RpcMetadata · RpcMetadataError
HttpConnectProxyOptions · PayloadErrorLimits · SharedReplaceableClient
Memo · RetryPolicy · VersioningOverride (re-exported from temporalio-common) · Url · tonic
danger::ServerCertVerifier
metrics::{LONG_REQUEST_LATENCY_HISTOGRAM_NAME, REQUEST_LATENCY_HISTOGRAM_NAME}
pub mod: callback_based · errors · grpc · interceptors · request_extensions · schedules · worker
```

Feature-gated:

| gate | default? | items |
|---|---|---|
| `experimental` | no | `pub mod nexus` (10 types), `pub mod plugins` (6 types), `NexusRequestIdAlreadyUsed`, `NexusOperationStartOptions` / `NexusOperationListOptions` / `NexusOperationCountOptions`, `PayloadLimitsOptions`, `ClientConnectError::Plugin`, `WorkflowStartError::NexusRequestIdAlreadyUsed`, `WorkflowInteractionError::NexusRequestIdAlreadyUsed`, `ClientNewError::Plugin`, `pub mod __internal` (doc-hidden) |
| `envconfig` | **yes** | `pub mod envconfig` — `ClientConfigEnv`, `ClientConfigExtension`, `ClientConfigExtensionRequest`, `ClientConfigExtensionError` |
| `dynamic-tls` | no | `SignatureScheme`, `ResolvesClientCert`, `CertifiedKey` re-exports |
| `core-based-sdk` | no | `ConnectionOptions::{set_skip_get_system_info, get_skip_get_system_info, get_client_name, get_client_version}` |
| `telemetry` | no | `opentelemetry` metrics meter on `ConnectionOptions` |

**RPC surface** (`crates/client/src/grpc.rs`, `proxier!` macro-generated traits):

| trait | RPCs |
|---|---:|
| `WorkflowService` | **123** |
| `OperatorService` | 15 |
| `CloudService` | 95 |
| `TestService` | 6 |
| `HealthService` | 2 |
| **total** | **241** |

**Options structs** (`options_structs.rs`, 35 types): `ConnectionOptions` (20 fields),
`ClientOptions` (namespace + `data_converter` + `client_interceptors`), `GrpcCompression`,
`TlsOptions`, `ClientTlsOptions`, `ClientKeepAliveOptions`, `DnsLoadBalancingOptions`,
`PayloadLimitsOptions`¹, `WorkflowIdReusePolicy`, `WorkflowIdConflictPolicy`,
`WorkflowStartOptions` (20 fields), `WorkflowUpdateWithStartOptions`, `WorkflowGetResultOptions`,
`WorkflowExecuteUpdateOptions`, `WorkflowSignalOptions`, `QueryRejectCondition`,
`WorkflowQueryOptions`, `WorkflowCancelOptions`, `WorkflowTerminateOptions`,
`WorkflowDescribeOptions`, `ArchivalState`, `RegisterNamespaceOptions`, `HistoryEventFilterType`,
`WorkflowFetchHistoryOptions`, `WorkflowStartUpdateOptions`, `WorkflowListOptions`,
`WorkflowCountOptions`, `ActivityStartOptions`, `ActivityIdReusePolicy`,
`ActivityIdConflictPolicy`, `ActivityListOptions`, `ActivityCountOptions`,
`ActivityDescribeOptions`, `ActivityCancelOptions`, `ActivityTerminateOptions`.
(¹ = `experimental`.)

**Errors** (`errors.rs`, 15 types): `ClientConnectError` (7 variants), `InvalidHeaderError` (3),
`NexusRequestIdAlreadyUsed`¹, `WorkflowStartError` (4), `WorkflowQueryError` (5),
`WorkflowUpdateError` (5), `WorkflowUpdateWithStartError` (5), `WorkflowGetResultError` (9),
`ClientError` (2), `WorkflowInteractionError` (5), `AsyncActivityError` (3), `ClientNewError` (1),
`ActivityInteractionError` (5), `StartActivityError` (4), `ActivityResultError` (8).

**`WorkflowHandle<CT,W>` public methods (15):** `new`, `info`, `client`, `run_id`, `get_result`,
`signal`, `query`, `start_update`, `execute_update`, `get_update_handle`, `cancel`, `terminate`,
`describe`, `fetch_history` (+ private `fetch_history_for_run`, `get_result_raw`).

**`WorkflowExecutionDescription` public accessors (17):** `id`, `run_id`, `workflow_type`,
`status`, `start_time`, `execution_time`, `close_time`, `task_queue`, `history_length`, `memo`,
`parent_id`, `parent_run_id`, `search_attributes`, `static_summary`, `static_details`, `raw`,
`into_raw`.

**`Connection` public methods (15):** `connect`, `set_api_key`, `set_headers`,
`set_binary_headers`, `client_name`, `client_version`, `capabilities`, `retry_options_mut`,
`identity`, `identity_mut`, `workers`, `worker_grouping_key`, `workflow_service`,
`operator_service`, `cloud_service`, `test_service`, `health_service`.

**`Client` public methods (17):** `from_services`, `workflow_service`, `operator_service`,
`cloud_service`, `test_service`, `health_service`, `connect`, `new`, `options`, `options_mut`,
`connection`, `connection_mut`, `start_workflow`, `signal_with_start_workflow`,
`start_update_with_start_workflow`, `execute_update_with_start_workflow`, `get_workflow_handle`,
`list_workflows`, `count_workflows`, `get_async_activity_handle`, `start_activity`,
`get_activity_handle`, `get_untyped_activity_handle`, `list_activities`, `count_activities`.

**Other modules:** `interceptors` (53 public items — `ClientInterceptor` with ~40 hooks,
`Next`, `HasArgs`, `TemporalClientValue`, 49 `*Input`/`*Output` structs), `schedules` (24 types),
`worker` (9), `activity` + `activity/*` (9), `async_activity_handle` (3), `nexus`¹ (10),
`plugins`¹ (6), `callback_based` (3), `request_extensions` (5), `proxy` (1), `replaceable` (1),
`rpc_options` (3), `retry` (1 + doc-hidden `jittered`), `workflow_status` (1).

### 1.2 `temporalio-common` (10,975 LOC) + `temporalio-common-wasm` (9,006 LOC)

`common/src/lib.rs` re-exports 19 items from `common-wasm`:
`ActivityCloseTimeouts · ActivityDefinition · ActivityError · HasWorkflowDefinition · Memo ·
MemoValue · MemoValues · Priority · QueryDefinition · RetryPolicy · SignalDefinition ·
UntypedActivity · UntypedWorkflow · UpdateDefinition · VersioningOverride ·
WorkerDeploymentVersion · WorkflowDefinition · WorkflowExecution · data_converters · error ·
search_attributes`.

`common` modules: `envconfig` (feature), `external_storage` (doc-hidden, experimental),
`fsm_trait` (doc-hidden), `payload_limits` (doc-hidden), `payload_visitor`, `protos`, `telemetry`,
`worker`.

`common-wasm` public types (99): `data_converters` (17 — `DataConverter`, `PayloadConverter`,
`CompositePayloadConverter`, `DefaultPayloadCodec`, `PayloadCodec`, `GenericPayloadConverter`,
`ErasedSerdePayloadConverter`, `SerializationContext`, `SerializationContextData`,
`WorkflowSerializationContext`, `ActivitySerializationContext`, `NexusSerializationContext`,
`DecodablePayloads`, `ProstSerializable`, `RawValue`, `PayloadConversionError`,
`ExternalStorageError`); `data_converters/failure_converter` (13 — `FailureConverter`,
`FailureDecodeHint`, `DefaultFailureConverter`, `CommonAttributes`, 8 `*DecodeHint`,
`NexusOperationDecodeHint`); `data_converters/transfer_types` (3); `error` (25);
`external_storage` (16); `memo` (3); `priority` (1); `retry_policy` (1);
`search_attributes` (7); `versioning_override` (1); `worker` (1);
`workflow_definition` (5); `workflow_execution` (1); `activity_definition` (3);
`lib` (`ActivityCloseTimeouts`).

`common` own public types (89): `telemetry` (16), `payload_visitor` (8), `payload_limits` (4),
`worker` (3), plus `envconfig`/`external_storage`/`fsm_trait`.

### 1.3 `temporalio-sdk` (16.5k LOC)

85 public types, 134 public fns. Root re-exports: `Runtime`, `Worker`, `WorkerOptions`,
`WorkflowDefinitions`, `Namespace` (from client), and 18 error types
(`ActivityExecutionError`, `ApplicationFailure`, `CancelExternalWorkflowError`,
`ChildWorkflowExecutionError`, `ChildWorkflowStartError`, `OutgoingActivityError`, `OutgoingError`,
`OutgoingWorkflowError`, `RetryState`, `RuntimeError`, `TimeoutType`, `WorkerCreateError`,
`WorkerRunError`, `WorkerValidationError`, `WorkflowRegistrationError`, `WorkflowSignalError`)
plus ~45 re-exports from `temporalio-workflow` (contexts, options, cancellation tokens,
`WorkflowResult`, …). Modules: `activities`, `error`, `interceptors`, `runtime`,
`workflow_interceptors`, `workflow_replayer`, `workflows`, plus feature-gated `nexus`¹,
`plugins`¹, `opentelemetry`¹, `testing`, `workflow_wasm`.

---

## 2. Our public surface

> **This section is the 2026-12-31 per-file inventory**, kept as written — it is a
> *narrative* view (which file owns which type), and rewriting it per-lane would be
> churn without a new finding. **The 2027-01-02 measured surface is in §0.2's "Headline
> counts" table** (`temporalio.client` **523** items, `temporalio.common` **213**,
> `temporalio.core` **1230**, `temporalio.sdk` **134**, `temporalio.workflow` **143** —
> measured at `bc1b8b8`).
> The inventory below has *not* been extended for the envconfig (#72), registry (#70),
> proto closure (#66), heartbeat (#68), TLS (#87), ListWorkers or INTEG-TAIL (#103) lanes
> — where a lane added a file or a type, §0.2's counts move and this list does not. A
> reader diffing a specific type should use `blood map --sig` (authoritative) rather than
> this list.

### 2.1 `temporalio.client` — 216 items *(the 2026-12-31 inventory; 496 as of 2027-01-01)*

| file | public items |
|---|---|
| `connection.blood` | `Connection` (+`connect`, `from_options`, `set_api_key`, `set_headers`, `set_binary_headers`, `set_retry_options`, `call_metadata`, `channel_config`), `ConnectionOptions` (+`new`, 10 setters, `validate_headers`, `with_compression`), `GrpcCompression` (+`to_grpc`), `HeaderPair`, `BinaryHeaderPair`, `AttemptOutcome`, `ChannelPool` (shareable service) + `ChannelPool.Live` (layer), `GrpcCaller.Network` (layer), 9 consts (`CLIENT_NAME_HEADER_KEY`, `CLIENT_VERSION_HEADER_KEY`, `TEMPORAL_NAMESPACE_HEADER_KEY`, `AUTHORIZATION_HEADER_KEY`, `LONG_POLL_TIMEOUT_MS`, `OTHER_CALL_TIMEOUT_MS`, `VERSION`, `DEFAULT_MAX_INCOMING_GRPC_BYTES`, `MAX_INCOMING_GRPC_BYTES_ENV`), `get_decode_max_size`, `is_missing_method` |
| `client.blood` | `Client` (+`new`, `connect`, `options`, `connection`, `namespace`, `identity`, 6 typed RPC wrappers; 8 as of 2027-01-01 — + `update_workflow_execution` (M4), + `poll_workflow_execution_update` (Follow-up #1)), `build_start_workflow_request`, `encode_memo`, `encode_user_metadata`, `response_decode_options`, `new_uuid_v4` |
| `options.blood` | `ClientOptions` (+`new`), `RpcOptions` (+`default`), `RpcMetadata` (+8 methods), `RpcMetadataError`, `MetadataEntry`, `BinaryMetadataEntry`, `MemoField`, `WorkflowStartOptions` (+`new`, 13 `with_*`), `WorkflowGetResultOptions`, `WorkflowSignalOptions`, `WorkflowQueryOptions`, `WorkflowDescribeOptions`, `WorkflowFetchHistoryOptions`, `WorkflowIdReusePolicy`, `WorkflowIdConflictPolicy`, `QueryRejectCondition`, `HistoryEventFilterType` (+3 `to_proto`), `is_valid_ascii_metadata_key`, `is_valid_ascii_metadata_value`, `is_valid_binary_metadata_key`. 2027-01-01 (Follow-up #1): + `WorkflowStartUpdateOptions` / `WorkflowExecuteUpdateOptions` (+`default`, 3 `with_*` each) + `WorkflowExecuteUpdateOptions.into_start_update` (their `From`) |
| `errors.blood` | `ClientConnectError` (5), `InvalidHeaderError` (3), `WorkflowStartError` (3), `WorkflowQueryError` (5), `WorkflowInteractionError` (4), `WorkflowGetResultError` (9), `ClientError` (2), + `from_status` ×3, `from_interaction`, `is_workflow_outcome`. 2027-01-01 (Follow-up #1): + `WorkflowUpdateError` (5) + its `from_status` + `Show` |
| `workflow_handle.blood` | `WorkflowHandle` (+10 methods; 17 as of 2027-01-01 — + `start_update` / `execute_update` / `get_update_handle`, Follow-up #1; `cancel` / `terminate` / `describe` were already present), `WorkflowExecutionInfo` (+`new`), `WorkflowExecutionResult` (6), `WorkflowResultDetails` (+4), `WorkflowExecutionDescription` (+4), `WorkflowHistory` (+2), `UntypedWorkflow`, `UntypedSignal`, `UntypedQuery`, `UntypedUpdate` (2027-01-01, Follow-up #1), `history_workflow_id` |
| `update_handle.blood` (2027-01-01, Follow-up #1) | `WorkflowUpdateHandle` (+`new`, `id`, `workflow_id`, `workflow_run_id`, `get_result`), `WorkflowHandle.start_update` / `.execute_update` / `.get_update_handle` (priv: `start_update_at_stage`, `build_update_workflow_request`) |
| `workflow_status.blood` | `WorkflowExecutionStatus` (11 variants) + `from_raw`, `from_proto` |
| `retry.blood` | `RetryOptions` (+`default`, `no_retries`, `task_poll_retry_policy`, `throttle_retry_policy`, `get_call_info`, `jittered_backoff`), `RetryHandler` (+4), `CallInfo`, `CallType` (+`is_long`), `RetryDecision`, `JitteredBackoff` (+`next_backoff`), `NoRetryOnMatching`, 5 consts, `jittered`, `is_retryable_code`, `is_message_too_large` |
| `call.blood` | `CallControls` (+4), `RpcTarget`, `WORKFLOW_SERVICE`, `call_bytes`, `call_timeout_ms` |
| `callback_based.blood` | `GrpcRequest`, `GrpcSuccessResponse`, `GrpcCaller` (shareable service), `CallFailure` (+3), `CallFailureKind`, `Script`, `ScriptEntry`, `ScriptStep`, `GrpcCaller.Scripted` (layer) |

**Doc-comment coverage: 100%.** Every `pub` item in `packages/client` and `packages/common`
carries a `///` doc comment (the 24 apparent gaps from a naive "previous line" scan all have a
`@derive(...)` attribute between the doc comment and the item). The single
`docs.temporal.io` link in their client crate
(`WorkflowStartOptions::execution_timeout`) is preserved verbatim in
`packages/client/options.blood:299`. `RetryPolicy`'s "Durations longer than 10,000 years are
clamped…" and "Zero means unlimited attempts" sentences are preserved.

### 2.2 `temporalio.common` — 85 items *(the 2026-12-31 inventory; 213 as of 2027-01-01)*

`RetryPolicy` (+13 methods, `@derive(std.Eq, std.Show)`) · `RawValue` (+7) ·
`PayloadConversionError` (2 variants) · 8 payload helpers · 6 payload-key consts ·
`TaskToken` (+6, `@derive(std.Eq, std.Hash)`) · `format_task_token` · `scheduled_event_id` ·
`IncomingError` (10 variants, +10 accessors) · `FailureDetail` · 10 per-kind failure structs ·
`to_incoming_error` · 9 WKT bridges + 3 consts · `crate_name`.

---

## 3. Mapping table

### 3.1 `temporalio-client` — connection / client / handles (the Phase-1 core)

| theirs | ours | status |
|---|---|---|
| `Connection` (Arc-cloneable, 15 methods) | `temporalio.client.Connection` (config-only value, 8 methods) | **subset** — logged (CLONE-MAP 162-165). Missing: `identity`, `identity_mut`, `client_name()`, `client_version()`, `capabilities()`, `retry_options_mut()`, `workers()`, `worker_grouping_key()`, `workflow_service()`, `operator_service()`, `cloud_service()`, `test_service()`, `health_service()`. `client_name`/`client_version`/`capabilities`/`identity`/`retry_options` exist as **public fields**, not accessors. |
| `Connection::connect` | `Connection.connect` | **matched** (incl. the gzip→`Unimplemented` fallback and the `get_system_info` "missing method" tolerance) |
| `Connection::set_api_key` / `set_headers` / `set_binary_headers` (`&mut self`) | `Connection.set_api_key` / `.set_headers` / `.set_binary_headers` (return a new `Connection`) | **renamed** — value semantics; logged (CLONE-MAP 162-165) |
| `Connection::retry_options_mut` | `Connection.set_retry_options` | **renamed** — Blood has no `&mut` out-param return; **unlogged** as a rename |
| `ConnectionOptions` (20 fields) | `ConnectionOptions` (16 fields) | **subset + added** — missing `metrics_meter`, `tls_options`, `override_origin`, `keep_alive`, `http_connect_proxy`, `dns_load_balancing`, `disable_error_code_metric_tags`, `service_override`, `payload_limits`¹. **Added (no counterpart):** `max_incoming_grpc_bytes`, `max_outgoing_grpc_bytes`, `queue_max_messages`, `queue_max_bytes`, `allow_private_ips`. Deferred-with-reason in `options.blood` header; the *additions* are **unlogged**. |
| `ClientOptions` (namespace + `data_converter` + `client_interceptors`) | `ClientOptions` (`r#namespace` + `data_converter`) | **subset** — 2 of 3 fields. `data_converter` added 2027-01-01 as `std.Option<DataConverter> = .None` (upstream's plain `DataConverter` with `#[builder(default)]`; the Option shape keeps every existing constructor compiling). `client_interceptors` deferred (logged). |
| `Client` (Arc-cloneable, 25 methods) | `Client` (plain value, 12 methods) | **subset** — logged. Missing: `from_services`, `options_mut`, `connection_mut`, `signal_with_start_workflow`, `start_update_with_start_workflow`, `execute_update_with_start_workflow`, `get_workflow_handle`, `list_workflows`, `count_workflows`, `get_async_activity_handle`, `start_activity`, `get_activity_handle`, `get_untyped_activity_handle`, `list_activities`, `count_activities`, and the 5 service accessors. |
| `NamespacedClient` (trait: `namespace`, `identity`, `data_converter`, `client_interceptors`) | `Client.namespace` / `Client.identity` / `Client.data_converter` (free fns) | **renamed** — trait → free functions; `client_interceptors()` absent. `data_converter()` added 2027-01-01 (resolves the client's own converter → the connection's → `DataConverter.default()`). **Unlogged** as a shape change. |
| `Namespace` (enum `Name`/`Id`) | — | **absent** — deferred, phase unstated. **Unlogged.** |
| `WorkflowHandle<CT,W>` (generic, 15 methods) | `WorkflowHandle` (untyped, 17 methods) | **all 15 of their methods present** (2027-01-01: `start_update` / `execute_update` / `get_update_handle` landed — M5b-2b Follow-up #1, untyped per the Phase-1 divergence; `start_update`/`execute_update` take an `UntypedUpdate` + `RawValue`). Present extra: `get_result_json`; `fetch_history_for_run` + `get_result_raw` public here (theirs are private). |
| `WorkflowExecutionInfo` (4 fields) | `WorkflowExecutionInfo` (4 fields) | **matched** — `namespace` → `r#namespace` (logged, CLONE-MAP 121-122). Doc comment on `first_execution_run_id` **truncated**: theirs has a 3-line explanation ("Run ID used for cancellation and termination to ensure they happen on a workflow starting with this run ID. This can be set when getting a workflow handle. When starting a workflow, this is set as the resulting run ID if no start signal was provided."); ours keeps 1 line. |
| `WorkflowExecutionResult<T>` | `WorkflowExecutionResult` (non-generic, `RawValue`) | **renamed** — `T` → `RawValue`; logged (CLONE-MAP 154-155). All 6 variants matched. |
| `WorkflowResultDetails` (4 methods) | `WorkflowResultDetails` (4 methods) | **subset** — `into_raw` returns `Vec<Payload>` where theirs returns `RawValue`; `deserialize<T>` reads `payloads[0]` only (theirs goes through `DecodablePayloads`). **Unlogged.** |
| `WorkflowExecutionDescription` (17 accessors) | `WorkflowExecutionDescription` (18: their 17 — `id`, `run_id`, `workflow_type`, `status`, `start_time`, `execution_time`, `close_time`, `task_queue`, `history_length`, `memo`, `parent_id`, `parent_run_id`, `search_attributes`, `static_summary`, `static_details`, `raw`, `into_raw` — plus the port's `memo_view`) | **matched (2027-01-01)** — the 13 accessors §4 R2 called missing were restored by the surface-hardening pass (see §"Surface hardening landed"); `memo()` returns the raw proto and `memo_view()` is the port's addition, returning their `Memo` shape. **R2's "no log entry" claim is closed**: the CLONE-MAP's surface-hardening and data-converter entries record the shape. Two residual differences: ours **validates** `history_length >= 0` and fails with `PayloadConversionError.EncodingError` (theirs does not), and ours has the extra `memo_view`. |
| `WorkflowHistory` (lazy `Stream`, 4 methods) | `WorkflowHistory` (eager `Vec`, 2 methods) | **subset** — lazy→eager logged (CLONE-MAP 153-154). Missing: `from_json`, `to_json`, and `WorkflowHistoryError`. **Unlogged** as a gap. |
| `WorkflowHistoryError` (2 variants) | — | **absent** — unlogged |
| `UntypedSignal<W>` / `UntypedQuery<W>` | `UntypedSignal` / `UntypedQuery` | **matched** (non-generic; `PhantomData<W>` dropped) |
| `UntypedWorkflow` — **in `temporalio-common`** | `UntypedWorkflow` — in **`temporalio.client`** | **renamed (namespace placement), UNLOGGED.** A reviewer diffing `temporalio_common::UntypedWorkflow` will not find it. |
| `UntypedUpdate`, `WorkflowUpdateHandle` | `UntypedUpdate` + `WorkflowUpdateHandle` (non-generic) | **matched** (2027-01-01 — M5b-2b Follow-up #1): generics dropped per the untyped-handle divergence — the handle carries the client by value, results are `RawValue`; their `get_update_handle(update, id)` drops the update-definition param (their body is `let _ = update;`); their `pub(crate) new` is `pub` here (Blood's package boundary is the crate boundary). |
| `WorkflowExecutionStatus` (11 variants) | `WorkflowExecutionStatus` (11 variants) | **matched** — all 11 variants + `from_raw` + `from_proto` |
| `WorkflowExecution` (list-workflows, 13 accessors), `ListWorkflowsStream`, `WorkflowExecutionCount`, `WorkflowCountAggregationGroup` | — | **absent** — deferred with list/count (logged at crate level) |
| `WorkflowService` (123 RPCs) / `OperatorService` (15) / `CloudService` (95) / `TestService` (6) | **37 hand-written `Client.*` RPC wrappers** (the 2026-12-31 reading said 12; recomputed 2027-01-01 at 28, 2027-01-01 at 30, 2027-01-01 at 37) | **subset — 37 / 241 RPCs (15.4 %); 37 / 123 WorkflowService declarations (30.1 %), and 28 / 28 of the proxier-style `WorkflowService::` call sites — not 100 % of a reachable surface.** Deferred (logged, `call.blood` header + `client-evaluation.md` §4; the per-RPC ledger is §0.5). The count is the number of distinct `rpc:` names the client package's wrappers name: `git grep -h -o 'rpc: "[A-Za-z0-9]\+"' -- 'packages/client/*.blood' ':!*_tests.blood' \| sort -u \| wc -l` → 37 (verified 2027-01-01 at `feat/client-rpc-surface`). The upstream total is the five vendored `service.proto` files' `rpc ` **declarations** (123 + 15 + 95 + 6 = 239) plus the 2 `HealthService` RPCs = **241**. The 28 is `grep -rhoE '\bWorkflowService::[a-z_]+' crates/client/src crates/sdk-core/src \| sed 's/.*:://' \| sort -u` in the reference checkout; the port implements all 28. That pattern misses tonic-style sites, so the any-call-site tier in the same two source trees is **54** (command in the headline RPC note). `PollWorkflowTaskQueue` is in the 54 and not the 28. Note the `Client.*` **function** count is 56 — the extra 19 are accessors (`namespace`, `identity`, `options`, `connection`, `data_converter`), constructors (`new`, `connect`, `connect_live`) or convenience wrappers over the same RPC (`start_workflow` / `start_workflow_execution`, `list_workflow_executions` / `..._raw`, `signal_with_start_workflow` / `signal_with_start_workflow_execution`). See §7.8 item 5. |
| `ServiceCallInterceptor`, `TemporalServiceClient`, `PayloadLimitsClient` | `Connection.call_metadata`, `call_bytes`, `ChannelPool` | **renamed** — internal in theirs (`ServiceCallInterceptor` is `pub` but not re-exported); logged for the interceptor part. |
| `CallbackBasedGrpcService` + `service_override` | `GrpcCaller` service + `GrpcCaller.Scripted` layer | **renamed** — logged (CLONE-MAP 65-66) |
| `GrpcRequest`, `GrpcSuccessResponse` (in `pub mod callback_based`) | `GrpcRequest`, `GrpcSuccessResponse` (in `temporalio.client` root) | **matched name, module flattened — UNLOGGED** |
| `IsWorkerTaskLongPoll`, `RetryConfigForCall`, `NoRetryOnMatching`, `PayloadErrorLimits`, `RequestExt` (trait) | `CallType.TaskLongPoll`, `RpcOptions.retry_options`, `NoRetryOnMatching`, —, — | **renamed / absent** — the extension→struct move is logged (CLONE-MAP 64). `PayloadErrorLimits` + `RequestExt` absent, unlogged. |

### 3.2 `temporalio-client` — options / retry / rpc / errors

| theirs | ours | status |
|---|---|---|
| `GrpcCompression` (`None`, `Gzip`) | `GrpcCompression` | **matched** |
| `WorkflowIdReusePolicy` (4) | `WorkflowIdReusePolicy` (4) | **matched** |
| `WorkflowIdConflictPolicy` (4) | `WorkflowIdConflictPolicy` (4) | **matched** |
| `QueryRejectCondition` (4) | `QueryRejectCondition` (4) | **matched** |
| `HistoryEventFilterType` | `HistoryEventFilterType` | **matched** |
| `WorkflowStartOptions` (20 fields) | `WorkflowStartOptions` (14 fields) | **subset** — missing `search_attributes`, `links`, `completion_callbacks`, `priority`, `versioning_override`¹, and `memo` is **retyped**: theirs `Option<MemoValues>` (converted by `DataConverter`), ours `Option<Vec<MemoField>>` (already-encoded). Deferred-with-reason in `options.blood` header; the `MemoField` **addition** is unlogged. *(The converter seam landed 2027-01-01, so the memo *read* side is ported (`Memo`, `memo_view()`); `MemoValues` — the memo *write* side — remains deferred with the typed-value wrappers.)* |
| `WorkflowGetResultOptions` (2) | `WorkflowGetResultOptions` (2) | **matched** |
| `WorkflowSignalOptions` (3) | `WorkflowSignalOptions` (3) | **matched** — doc comment on `request_id` **truncated**: theirs adds "A Nexus handler's Temporal client uses the Nexus request ID by default if no earlier call has used it. Set a distinct ID to send a signal after the implicit ID has been used."; ours drops it (Nexus is deferred, so the omission is defensible but should be marked). |
| `WorkflowQueryOptions` (3) | `WorkflowQueryOptions` (3) | **matched** |
| `WorkflowDescribeOptions` (1) | `WorkflowDescribeOptions` (1) | **matched** |
| `WorkflowFetchHistoryOptions` (4) | `WorkflowFetchHistoryOptions` (4) | **matched** |
| `WorkflowCancelOptions`, `WorkflowTerminateOptions`, `WorkflowListOptions`, `WorkflowCountOptions`, `WorkflowStartUpdateOptions`, `WorkflowExecuteUpdateOptions`, `WorkflowUpdateWithStartOptions`¹, `ArchivalState`, `RegisterNamespaceOptions` | — | **absent** — deferred with cancel/terminate/update/list/count (logged at crate level) |
| `TlsOptions`, `ClientTlsOptions`, `ClientKeepAliveOptions`, `DnsLoadBalancingOptions`, `PayloadLimitsOptions`¹, `HttpConnectProxyOptions` | — | **absent** — logged (`options.blood` header) |
| `RetryOptions` (6 fields) + `default` / `no_retries` / `task_poll_retry_policy` / `throttle_retry_policy` / `get_call_info` / `jittered_backoff` | `RetryOptions` (6 fields) + all 6 | **matched**, with one **widening**: theirs `task_poll_retry_policy` / `throttle_retry_policy` / `get_call_info` are `pub(crate)`; ours are `pub`. **Unlogged.** |
| `retry::CallInfo`, `CallType`, `JitteredBackoff`, `TonicErrorHandler`, `futures_retry::RetryPolicy` (all in a **private** `mod retry`) | `CallInfo`, `CallType`, `JitteredBackoff`, `RetryHandler`, `RetryDecision` — all **`pub`** | **added to the public surface, UNLOGGED.** Theirs exposes only `RetryOptions` + `#[doc(hidden)] jittered`. |
| `MESSAGE_TOO_LARGE_KEY`, `ERROR_RETURNED_DUE_TO_SHORT_CIRCUIT` (`#[doc(hidden)] pub static`) | same names, `pub const` | **matched** — but ours are *documented* rather than doc-hidden. |
| `RpcOptions` (3 fields) | `RpcOptions` (3 fields) | **matched** |
| `RpcMetadata` (private `inner: MetadataMap`, 8 methods) | `RpcMetadata` (public `ascii`/`binary` `Vec`s, 8 methods) | **subset/renamed** — methods matched 8/8; the private field became two public fields plus two **added** public types `MetadataEntry`, `BinaryMetadataEntry`. **Unlogged.** |
| `RpcMetadataError` (3) | `RpcMetadataError` (3) | **matched** |
| `ClientConnectError` (7 variants) | `ClientConnectError` (5) | **subset** — missing `Plugin`¹, `DnsResolutionError`. Logged at crate level. |
| `InvalidHeaderError` (3) | `InvalidHeaderError` (3) | **matched** |
| `WorkflowStartError` (4) | `WorkflowStartError` (3) | **subset** — missing `NexusRequestIdAlreadyUsed`¹. `AlreadyStarted.run_id` is always `.None` (logged, CLONE-MAP 150-152). |
| `WorkflowQueryError` (5) | `WorkflowQueryError` (5) | **matched** |
| `WorkflowGetResultError` (9) | `WorkflowGetResultError` (9) | **matched** — incl. `is_workflow_outcome` |
| `ClientError` (2) | `ClientError` (2) | **matched** |
| `WorkflowInteractionError` (5) | `WorkflowInteractionError` (4) | **subset** — missing `NexusRequestIdAlreadyUsed`¹ |
| `WorkflowUpdateError` (5) | `WorkflowUpdateError` (5) | **matched** (2027-01-01 — Follow-up #1); the `Failed` variant's `Show` uses `temporalio.common.failure_to_str` (logged) |
| `WorkflowUpdateWithStartError`, `AsyncActivityError`, `ClientNewError`, `ActivityInteractionError`, `StartActivityError`, `ActivityResultError`, `NexusRequestIdAlreadyUsed`¹ | — | **absent** — logged (`errors.blood` header) |
| `interceptors` (53 items) | — | **absent** — logged (CLONE-MAP 67-68) |
| `schedules` (24 types) | — | **absent** — deferred Phase 4 (logged) |
| `worker` (9), `activity*` (9), `async_activity_handle` (3) | — | **absent** — deferred (logged) |
| `nexus`¹ (10), `plugins`¹ (6) | — | **absent** — experimental, deferred (logged) |
| `envconfig` (4, **default feature**) | — | **absent** — logged (CLONE-MAP 69-70). Note: theirs ships this **on by default**; a reviewer may treat it as baseline, not experimental. |
| `proxy::HttpConnectProxyOptions`, `replaceable::SharedReplaceableClient` | — | **absent** — deferred (logged) |
| `metrics::{REQUEST_LATENCY_HISTOGRAM_NAME, LONG_REQUEST_LATENCY_HISTOGRAM_NAME}`, `ConnectionOptions.metrics_meter`, `disable_error_code_metric_tags` | — | **absent** — deferred to `std.Log`/`metrics` (logged) |

### 3.3 `temporalio-common` / `temporalio-common-wasm`

| theirs | ours | status |
|---|---|---|
| `RetryPolicy` (wire type, 13 methods) | `temporalio.common.RetryPolicy` (13 methods) | **matched** — all fields, all accessors/setters, `raw`/`into_raw`/`from_raw`, the 10,000-year clamp, `Zero means unlimited attempts`. Best-matched item in the port. |
| `data_converters::RawValue` (6 methods) | `RawValue` (7 methods) | **subset + renamed** — `from_value` → `from_json`, `to_value` → `to_json`; `to_payload`/`to_payloads` **consume** instead of `&self` (logged, CLONE-MAP 160-161). No `TemporalSerializable`/`TemporalDeserializable` trait impls. |
| `data_converters::PayloadConversionError` (3 variants) | `PayloadConversionError` (2) | **subset** — missing `ExternalStorage` (logged with external_storage deferral). `EncodingError(Box<dyn Error>)` → `EncodingError { message: str }`. |
| `error::IncomingError` (10 variants, 6 accessors) | `IncomingError` (10 variants, 10 accessors) | **matched variants**; accessors are a *different set*: ours adds `detail`, `message`, `stack_trace`, `source`, `is_non_retryable`, `application_details`, `application_type_name`, `cancelled_details`; **missing `cause()` and `into_failure()`** (reachable only via the public `FailureDetail.cause` field). **Unlogged.** |
| `ApplicationFailure`, `TimeoutError`, `CancelledError`, `TerminatedError`, `ServerError`, `ResetWorkflowError`, `ActivityFailureError`, `ChildWorkflowFailureError`, `NexusOperationFailureError`, `IncomingNexusHandlerError` (private fields + ~50 accessors) | same 10 structs, **all fields public, zero accessors** | **renamed shape — UNLOGGED.** Specific losses: `ChildWorkflowFailureError.workflow_execution() -> Option<&WorkflowExecution>` flattened to `workflow_id`/`run_id` strings; `NexusOperationFailureError.operation_token()` → our field is named **`operation_id`** (theirs has no `operation_id`); `scheduled_event_id() -> Option<i64>` → our non-optional `i64`; `ApplicationFailure::{new, non_retryable, source_error, category, details<T>, raw_details, failure, into_failure, cause, as_timeout, as_cancelled}` all absent; every wrapper's `as_timeout()` / `as_cancelled()` / `into_failure()` / `into_parts()` absent. |
| `protos::TaskToken` (in `temporalio-protos`) | `temporalio.common.TaskToken` | **renamed (package placement)** — logged (CLONE-MAP 105-108) |
| `protos::{proto_ts_to_system_time, duration_to_proto}` | `temporalio.common.{proto_ts_to_system_time, duration_to_proto_duration, …}` | **renamed** — `duration_to_proto` → `duration_to_proto_duration`; logged (CLONE-MAP 123-126) |
| `DataConverter`, `PayloadConverter`, `CompositePayloadConverter`, `DefaultPayloadCodec`, `PayloadCodec`, `GenericPayloadConverter`, `ErasedSerdePayloadConverter`, `SerializationContext`, `SerializationContextData`, `WorkflowSerializationContext`, `ActivitySerializationContext`, `NexusSerializationContext`, `DecodablePayloads`, `ProstSerializable` | `DataConverter`, `PayloadConverter`, `PayloadCodec`, `FailureConverter`, `SerializationContextData`, `DecodablePayloads` (2027-01-01) | **reduced (was: absent — the single largest architectural gap).** The seam landed as **value types**: blood has no trait objects, so `GenericPayloadConverter` / `PayloadCodec` / `FailureConverter` / `TemporalSerializable` reduce to by-value components; `CompositePayloadConverter` and the `UseWrappers` variant reduce to the single JSON converter; `ErasedSerdePayloadConverter` and `ProstSerializable` are absent (no trait objects / no prost wrapper); `SerializationContext` is absent (its `converter` field is the converter itself); `Workflow/Activity/NexusSerializationContext` reduce to the `SerializationContextData` variants (upstream's are empty structs). `ClientOptions.data_converter` (defaulted), `Client.data_converter()`, `WorkflowExecutionDescription.memo_view()` and `WorkflowResultDetails::deserialize` through the converter are now reachable. Still unreachable: a *pluggable* codec, `WorkflowStartOptions.memo: MemoValues`, `WorkflowHistory` codec decoding (`SearchAttributes` LEFT this list on 2027-01-02 — `feat/search-attributes`). |
| `failure_converter` (13: `FailureConverter`, `FailureDecodeHint`, `DefaultFailureConverter`, `CommonAttributes`, 8 `*DecodeHint`, `NexusOperationDecodeHint`) | — | **absent** — logged (CLONE-MAP 157-159) |
| `error` outgoing types (`ActivityExecutionError`, `ApplicationErrorCategory`, `OutgoingError`, `OutgoingActivityError`, `OutgoingWorkflowError`, `OutgoingNexusError`, `RetryState`, `TimeoutType`, `WorkflowSignalError`, `CancelExternalWorkflowError`, `ChildWorkflowExecutionError`, `ChildWorkflowStartError`, `NexusOperationError`, `StartChildWorkflowExecutionFailedCause`, `FailurePayloads`, `WorkflowCancelFailureError`, `WorkflowSignalFailureError`, `ActivityFailureError` ctors) | — | **absent** — deferred to Phase 3+ (worker side). Not individually logged. |
| `Memo`, `MemoValue`, `MemoValues` | `Memo` (in `temporalio.common`) | **half-ported** — `Memo` **is** ported (`packages/common/data_converter.blood:333`, with `from_raw` / `get<T>` / `contains_key` / `len` / `is_empty` / `keys` / `raw_value` / `into_raw`), and the client accessor `WorkflowExecutionDescription.memo_view` (`packages/client/workflow_handle.blood:816`) hands it back. **`MemoValue` / `MemoValues` are still absent** — the typed *write* side (upstream's `common-wasm/src/memo.rs:112` / `:138`) has no counterpart |
| `Priority`, `VersioningOverride`, `WorkerDeploymentVersion`, `WorkflowExecution`, `ActivityCloseTimeouts` | — | **absent** — deferred. `VersioningOverride` is re-exported at the **client crate root** in theirs, so it is a Phase-1-visible gap. |
| `search_attributes` (7: `SearchAttributes`, `SearchAttributeKey`, `SearchAttributeUpdate`, `SearchAttributeValue`, `SearchAttributeError`, `Timestamp`, `Sealed`) | `SearchAttributes`, `SearchAttributeKey`, `SearchAttributeUpdate`, `SearchAttributeValue` (an OPEN trait), `SearchAttributeError`, `Timestamp` — all in `temporalio.common` (`packages/common/search_attributes.blood`) | **6 of 7 ported** (2027-01-02, `feat/search-attributes` — the 44-leg module + the client's `encode_typed_search_attributes` wiring; the 44 legs are booked by name in CLONE-MAP). Divergences: their SEALED trait's `Sealed` supertrait has no Blood analogue (traits have no supertraits) — the ported trait is OPEN and the six impls are the contract; their `From` impls are free functions (`Timestamp.from_prost` / `to_prost` / `timestamp_from_system_time` / `timestamp_to_system_time`); their panicking `value_set` FAILS (the 2027-01-01 panic-to-fail mapping). **`Sealed` stays deferred.** The client's OPTIONS surface still carries the split `Vec<SearchAttributeField>` shape (`options.blood` header) — the typed collection rides the module + the wiring fn. |
| `workflow_definition` (`WorkflowDefinition`, `HasWorkflowDefinition`, `SignalDefinition`, `QueryDefinition`, `UpdateDefinition`, `UntypedWorkflow`, `UntypedActivity`) | `UntypedWorkflow` only, and in the wrong package | **subset + misplaced** — see §3.1. The 5 traits are absent (typed handles deferred, logged). |
| `activity_definition` (`ActivityDefinition`, `ActivityError`, `UntypedActivity`) | — | **absent** — deferred |
| `telemetry` (16), `payload_visitor` (8), `payload_limits` (4), `external_storage` (16, doc-hidden+experimental), `envconfig`, `fsm_trait` (doc-hidden), `worker` (`VersioningBehavior`, `WorkerTaskTypes`, `WorkerDeploymentOptions`) | `packages/common/telemetry_options.blood` (13), `payload_visitor.blood` (4 + 3 services), `fsm.blood` (2), `worker.blood` (4), `log_export.blood` (3 + 1 service), `metrics.blood` (8), `metric_instruments.blood` (11) | **matched for 68 of 89** — the `feat/common-surface` lane (2027-01-02) ported the whole `worker`, `telemetry`, `payload_visitor`, `fsm_trait`, `metrics` and `log_export` surface, reduced where Blood has no trait objects (the `*Base` traits and `AsyncPayloadVisitor` became `service`s) and deferred where Blood cannot express the shape (`StateMachine`'s associated types, the `*Impl` aliases over trait objects). The per-name ledger of the 21 remaining names is docs/CLONE-MAP.md's "The `temporalio-common` surface" section. |
| `transfer_types` (`TransferDecoder`, `TransferValue`, `HasTransferType`) | — | **absent** — unlogged |

### 3.4 `temporalio-sdk`

| theirs | ours | status |
|---|---|---|
| 85 public types, 134 public fns (`Runtime`, `Worker`, `WorkerOptions`, `WorkflowDefinitions`, 18 error types, ~45 `temporalio-workflow` re-exports, `activities`, `error`, `interceptors`, `runtime`, `workflow_interceptors`, `workflow_replayer`, `workflows`, + gated `nexus`¹ / `plugins`¹ / `opentelemetry`¹ / `testing` / `workflow_wasm`) | `packages/sdk/` lang slice (PR #15, 1,904 LOC): `workflows.blood`/`worker.blood`/`activities.blood`/`error.blood`/`runtime.blood` | **26 of 85 types (4 matched / 16 subset / 3 renamed + 3 newly matched after `packages/workflow` landed), 59 deferred** — deferred = the 11 outgoing error re-exports, the `temporalio-workflow` re-exports that have no counterpart yet, interceptors, replayer, tuner, testing, WASM. **The `~45 \`temporalio-workflow\` re-exports` are no longer "until `packages/workflow` lands" — it LANDED** (M6 Lane 8 stage 7, 2027-01-01: `packages/workflow` is 3,784 LOC across 8 files); what is still deferred is the **macro-derived registration half** (no proc macros), so the *re-export* surface is not restored one-for-one. Renamed: `PollerBehavior`→`temporalio.core`, `CoreWorker`/`WorkerConfig`→`temporalio.core.Worker`, `WorkflowResult<T>`→`Result<T, WorkflowYield>`. No proc macros → registration data + `json_*_call` adapters; polls sequential (measured: racing poll drops the loser's `Channel.recv`). Attribution header present (added PR #7). Full table: CLONE-MAP §"Lang". |

---

## 4. Submission risks

### R1 — Module layout is flattened; sdk-rust's `pub mod` tree is gone (UNLOGGED)

Theirs exposes `temporalio_client::{errors, grpc, interceptors, request_extensions, schedules,
worker, callback_based, nexus, plugins, envconfig}` as **public modules**. Ours is a single flat
`temporalio.client` namespace: `temporalio.client.ClientError` where theirs is
`temporalio_client::errors::ClientError`. **Blood demonstrably supports nested namespaces** —
`packages/protos/gen/` uses `temporal.api.workflowservice.v1`, `coresdk.child_workflow`,
`grpc_health.v1`. So this is a choice, not a language limit, and there is **no divergence-log
entry** for it. A reviewer diffing module paths will read it as "they didn't bother", and it is
also the change that makes the whole diff harder to review. Same for
`temporalio_common::{data_converters, error, search_attributes, telemetry, worker,
payload_visitor, payload_limits}` → flat `temporalio.common`.

### R2 — `WorkflowExecutionDescription` is 4/17 of theirs, with no log entry (UNLOGGED)

`describe` is the one "read path" a starter uses, and 13 accessors (`id`, `run_id`,
`workflow_type`, `status`, `start_time`, `execution_time`, `close_time`, `task_queue`, `memo`,
`parent_id`, `parent_run_id`, `search_attributes`, `static_summary`, `static_details`) are
missing. Worse, `docs/client-evaluation.md:29` still says "`describe` deferred", so the code, the
eval doc, and the divergence log all disagree. Cheap to fix (pure proto reads + `std.time`
bridges, no new wire behavior) and high reviewer value.

### R3 — Internal plumbing and a test double are in the shipping public API (UNLOGGED)

Their `mod retry` is **private**; `pub use retry::RetryOptions` is the only export (plus
`#[doc(hidden)] jittered`). Ours makes `CallInfo`, `CallType`, `JitteredBackoff`, `RetryHandler`,
`RetryDecision`, `is_retryable_code`, `is_message_too_large`, `RETRYABLE_ERROR_CODES`,
`LONG_POLL_FATAL_GRACE_NS`, `MAX_UNSENT_REQUEST_RETRIES` all `pub`. On top of that,
`Script` / `ScriptEntry` / `ScriptStep` / `GrpcCaller.Scripted` — a **canned-reply test double** —
ship in a non-test file (`packages/client/callback_based.blood`). Their equivalent test seam is
`CallbackBasedGrpcService` (a real, documented extension point); their canned-reply machinery
lives in `#[cfg(test)] mod test_helpers`. This is the item most likely to read as sloppy.

### R4 — The `DataConverter` seam is gone, not deferred (UNLOGGED) — **RESOLVED 2027-01-01**

Their payload pipeline is `DataConverter { payload_converter, failure_converter, codec,
external_storage }` behind four traits. Ours is 8 free functions hardwired to `std.json`. This is
not just a missing feature: it makes `ClientOptions.data_converter`, `MemoValues`,
`WorkflowExecutionDescription.memo()`, `WorkflowResultDetails::deserialize`-through-a-codec, and
codec decode of history all structurally unreachable, and it is the reason `WorkflowStartOptions.memo`
had to be retyped to `Option<Vec<MemoField>>` (a type that does not exist upstream). The
CLONE-MAP has **no entry** saying "the pluggable converter seam is replaced by free functions".

**Resolved 2027-01-01** by the converter-seam slice: `temporalio.common.DataConverter` now exists
as a value type (`packages/common/data_converter.blood`), with `PayloadConverter` /
`PayloadCodec` / `FailureConverter` as its by-value components, `ClientOptions.data_converter`
(defaulted), `Client.data_converter()` (their `NamespacedClient::data_converter`), and
`WorkflowExecutionDescription.memo_view()` (their `Memo`-shaped read accessor). The free functions
remain and the converter composes them, so the wire bytes are unchanged. **Still deferred:**
upstream's trait objects (so `Composite` / `UseWrappers` payload-converter variants and
user-supplied codecs), `MemoValues` (the memo *write* side), `SearchAttributes`, and the
external-storage leg. See docs/CLONE-MAP.md §"DataConverter seam". *(The `SearchAttributes`
entry LEFT this list on 2027-01-02 — `feat/search-attributes` landed the module; `MemoValues`
and the trait-object variants still wait.)

### R5 — Error coverage gaps beyond the logged Nexus/activity deferrals

Logged: update / update-with-start / activity / async-activity error enums, `decode_status_detail`
(so `WorkflowStartError.AlreadyStarted.run_id` is always `.None`).
**Unlogged:** `ClientConnectError::DnsResolutionError` and `::Plugin`; `IncomingError::cause()` and
`::into_failure()`; every per-variant `as_timeout()` / `as_cancelled()` / `into_failure()` /
`into_parts()` on the 10 failure wrappers; `WorkflowHistoryError`; the ~50 accessor methods
replaced by public fields on the failure structs; `ApplicationFailure`'s constructors
(`new`, `non_retryable`) and `source_error()` / `category()` / `details<T>()` / `raw_details()`.
Note also that error *variants* carry no `Display`/`Show` strings — theirs has a `#[error("…")]`
message per variant (e.g. `"Workflow already started with run ID: {run_id:?}"`,
`"Invalid client configuration: {0}"`); ours has doc comments only. A reviewer checking
"does the error tell the user what happened" will find nothing.

### R6 — Naming that reads as sloppy rather than idiomatic

| ours | theirs | verdict |
|---|---|---|
| `NexusOperationFailureError.operation_id` | `operation_token()` | **wrong name** — upstream has no `operation_id`; this will look like a port bug, not a translation. **CORRECTED 2027-01-02 (audit #5): the port half of this row was already fixed** — the port has `operation_token()`, not an `operation_id` field (`packages/common/failure.blood:680`), so the row described a pre-rename state. The upstream half still holds (`crates/common-wasm/src/error.rs:1032` has only `failure` + `cause`; `operation_token()` @1103 reads it out of the retained proto). This is a **stale row**, not an absence error — `docs/LEDGER-AUDIT.md` §10 flagged it on 2027-01-02 and it was never edited |
| `WorkflowStartOptions.memo: Option<Vec<MemoField>>` + `MemoField` | `memo: Option<MemoValues>` | new type with no upstream counterpart; pushes encoding onto the caller. |
| `RpcMetadata.ascii` / `.binary` public `Vec<MetadataEntry>` / `Vec<BinaryMetadataEntry>` | private `inner: MetadataMap` | leaks the representation; two new public types. |
| `ConnectionOptions.allow_private_ips: bool = true` | — | **security-relevant default with no upstream counterpart.** Needed for the h2c dev server, but defaulting it to `true` in a submitted SDK will be questioned. |
| `Connection.set_retry_options` | `Connection::retry_options_mut` | defensible (no `&mut` out-param), but unlogged. |
| `encode_memo` / `encode_user_metadata` / `build_start_workflow_request` as **free functions** | `WorkflowStartOptions::encoded_memo` / `::encoded_user_metadata` (pub(crate)) / `build_start_workflow_request` | free-function spelling is fine; the two `encoded_*` were `pub(crate)` upstream and are now `pub`. |
| `VERSION: str = "0.1.0"` + `client_name = "temporal-blood"` | `env!("CARGO_PKG_VERSION")` + `"temporal-rust"` | hardcoded duplicate of `package.blood`'s `version: "0.1.0"`; will drift. `client-name` is a **server-observable** header — worth an explicit note. |
| `duration_to_proto_duration` | `duration_to_proto` | verbose but clear; logged. |
| `r#namespace` / `r#service` / `r#type` | `namespace` / `service` / `type` | **correct and logged** (CLONE-MAP 76-78, 121-122). This is the good kind of divergence. |
| `temporalio.client.UntypedWorkflow` | `temporalio_common::UntypedWorkflow` | misplaced package; unlogged. |

### R7 — Doc-comment fidelity is high but three explanations were dropped

Coverage is 100% and the `docs.temporal.io` link is preserved, which is the good news. Three
upstream explanations were silently shortened:
`WorkflowExecutionInfo.first_execution_run_id` (3 lines → 1), `WorkflowSignalOptions.request_id`
(the Nexus-request-ID paragraph), and `WorkflowHistory`'s "Events and their containing pages are
fetched lazily as this stream is polled" (replaced by our eager-fetch divergence note — correct,
but the original sentence is gone). `RetryPolicy` and `WorkflowStartOptions` are faithful.

### R8 — `packages/{sdk,workflow,streams}/package.blood` lack the attribution header

AGENTS.md: *"credit to temporalio in README and in each ported file's doc header."* The three
stub `.blood` files have it; their `package.blood` manifests do not. `packages/{client,common,
core,protos}/package.blood` do. Trivial, but it is exactly the kind of thing a license check
flags.

### R9 — `envconfig` is a **default** feature upstream, not experimental

Theirs: `default = ["envconfig"]`. Ours defers it (logged). A reviewer reading "deferred" next to
`envconfig` may consider it baseline surface, so the deferral should be re-stated as
"default-feature gap" rather than "experimental gap".

> **2027-01-02 — the deferral is LIFTED for the TYPE surface.** The envconfig lane (#72)
> landed, and `crates/common/src/envconfig.rs`'s **9 public types are now 9/9 ported**
> (§5.1's per-file table, verified at `ad0c057`). The *risk* this item named was
> "deferred baseline surface reads as an experimental gap" — the deferral is gone, so the
> risk is closed for the types. **What has NOT been re-verified** is whether the port's
> `envconfig` is a **default** feature the way upstream's is (Blood has no Cargo-style
> feature flags — the question is whether the port's envconfig is always-on or
> opt-in), and whether `crates/client/src/envconfig.rs`'s **4 client-side types** are
> ported: the per-file table says **`envconfig.rs` 0/4 deferred** in the client crate
> (that is the client crate's own `envconfig.rs`, a different file from the common
> crate's). **Both** are left open here — this pass is docs-only and did not read the
> feature semantics.

### R10 — `docs/client-evaluation.md` is stale relative to the code

Line 29 lists `describe` as deferred; `describe` is implemented (partially). Line 68 says Phase 1
needs `WorkflowExecution` and `UntypedWorkflow/Signal/Query`; `WorkflowExecution` was not ported
and `UntypedWorkflow` landed in the wrong package. The eval doc is cited from `package.blood`
doc headers, so a reviewer will read it.

---

## 5. Coverage

**Refreshed 2027-01-01 at `dc9b017`** (the multi-worker refresh; the 2027-01-01,
2027-01-02 and 2027-01-01 snapshots are kept below as dated columns). Denominator = their public items in
`crates/{client,common,common-wasm,sdk}/src`, test modules excluded — mechanically counted
by **`tools/api-audit-count.py`**, whose upstream figures are byte-for-byte identical to
the 2027-01-01 denominator (the counting regexes are unchanged; see §0 and §0.0 — and the
script's `--self-test` still reproduces them). "Ported" =
a Blood item with the same role exists (matched / renamed / subset), even if some members
are missing. "Deferred" = absent.

The 2026-12-31 §5 was a **judgement-call tally** over the §3 mapping tables. This refresh
replaces it with a **mechanical type-level** measure: an upstream public type is ported when
an identically-named type is in our public surface (the generated `packages/protos` tree is
excluded — its names are Temporal's protobuf message names), or when the CLONE-MAP logs a
rename for it. The two numbers are not directly comparable row-for-row; the refresh is the
reproducible one.

### 5.1 By crate

The block below is the canonical coverage table. `tools/api-audit-count.py --check`
requires it **verbatim** — crate, their public types, ported, deferred, coverage, and
the total. Re-run `python3 tools/api-audit-count.py` and paste that table when the
measurement moves. The wide table under it is history (snapshot columns). It is not a
second copy of the block, and a digit it shares with this one does not satisfy the check.
`docs/SUBMISSION.md` and `docs/UPSTREAM-PR.md` quote the percentage in prose; they do
not carry the block. A second verbatim copy would survive `--self-test`'s
one-occurrence mutation.

| crate | their public types | ported | deferred | coverage |
|---|---:|---:|---:|---:|
| `temporalio-client` | 179 | 135 | 44 | **75.4 %** |
| `temporalio-common` | 89 | 68 | 21 | **76.4 %** |
| `temporalio-common-wasm` | 99 | 31 | 68 | **31.3 %** |
| `temporalio-sdk` | 85 | 26 | 59 | **30.6 %** |
| **total** | **452** | **260** | **192** | **57.5 %** |

The columns to the right of `coverage` below are dated snapshots, not the current measurement.

| crate | their public types | ported | deferred | coverage | *2027-01-02 snapshot* | *2027-01-02 snapshot* | *2027-01-02 snapshot* | *2027-01-01 snapshot* | *2027-01-01 snapshot* | *2027-01-01 snapshot* |
|---|---:|---:|---:|---:|---|---|---|---|---|---|
| `temporalio-client` | 179 | **135** | **44** | **75.4 %** | 117 / 62 = 65.4 % | 74 / 105 = 41.3 % | 74 / 105 = 41.3 % | 74 / 105 = 41.3 % | 74 / 105 = 41.3 % | 70 / 109 = 39.1 % |
| `temporalio-common` | 89 | **68** | **21** | **76.4 %** | 68 / 21 = 76.4 % | 68 / 21 = 76.4 % | 68 / 21 = 76.4 % | 14 / 75 = 15.7 % | — | — |
| `temporalio-common-wasm` | 99 | **25** | **74** | **25.3 %** | 24 / 75 = 24.2 % | 24 / 75 = 24.2 % | 24 / 75 = 24.2 % | 23 / 76 = 23.2 % | — | — |
| `temporalio-common` + `-wasm` | 188 | **93** | **95** | **49.5 %** | 92 / 96 = 48.9 % | 92 / 96 = 48.9 % | 92 / 96 = 48.9 % | 37 / 151 = 19.7 % | 37 / 151 = 19.7 % | 27 / 161 = 14.4 % |
| `temporalio-sdk` | 85 | **26** | **59** | **30.6 %** | 26 / 59 = 30.6 % | 26 / 59 = 30.6 % | 26 / 59 = 30.6 % | 25 / 60 = 29.4 % | 25 / 60 = 29.4 % | 17 / 68 = 20.0 % |
| **total** | **452** | **254** | **198** | **56.2 %** | 235 / 217 = 52.0 % | 192 / 260 = 42.5 % | 192 / 260 = 42.5 % | 136 / 316 = 30.1 % | 136 / 316 = 30.1 % | 114 / 338 = 25.2 % |

**The 2027-01-02 snapshot — the standalone-activity surface, and a jump that is HALF
bookkeeping.** `temporalio-client` moves **117 → 135 of 179 = 75.4 %** and the whole-repo total
**235 → 254 of 452 = 56.2 %**. Of the 19 names credited, **15 are bookings, not landings** — the
types already existed in `packages/client` (`activity_info.blood`, `activity_options.blood`,
`errors.blood`) and PR #125's ledger had them filed under "rides a standing deferral" because nobody
had looked at the slice from that angle. The real surface is **19 new offline legs** (defaults,
proto↔enum mapping, error decoding, scripted RPC shape) and **1 live integ leg**
(`list_and_count`). Four names are credited as `different`, not `matched` — `ActivityHandle` and
`ActivityExecutionDescription` (no interceptor, no `retrieve_external_payloads`, no transforming
codec), `ActivityExecutionCountAggregationGroup` (needs `SearchAttributeValue`), `ListActivitiesStream`
(eager `Vec`, not a lazy `Stream`) — and **`ActivityExecutionInfoLike` stayed `deferred` outright**:
the methods exist on both types, the *trait shape* is not expressible. Deferred legs also rose
**29 → 36**: the same close read that found 19 ported names found 7 legs nobody had named.

**The 2027-01-02 snapshot — the audit LOGGED 43 of the 46, and the tool prints its
basis.** The `feat/logged-renames` lane re-adversaried all 46 false-absence claims name by
name — their definition in `~/Projects/sdk-rust` and ours, a file:line on each side, three
tests per name (same observable contract / reachable from the public surface / no missing
capability). **43 logged, 3 partial, 0 rejected**: the partials are `ListSchedulesStream`
(their lazy per-item `Stream` vs our eager `Vec<ScheduleSummary>`, all-or-error),
`PayloadLimitsClient` (their every-request generated validation over the blob AND memo
classes vs our three explicit worker blob sites + a heartbeat warn path), and
`WorkflowUpdateWithStartOptions` (our carrier lacks `links`, `completion_callbacks`,
`priority`, `versioning_override`). The tool's `LOGGED_RENAMES` now carries the 43 — 38
type-carried, 5 method-carried, the judgment made visible by the report's new **basis**
table — and `temporalio-client` moves **74 / 179 = 41.3 % → 117 / 179 = 65.4 %**, the
whole-repo total **192 / 452 = 42.5 % → 235 / 452 = 52.0 %**, with **zero new code**. The
pre-audit estimate of 67.0 % counted the 3 partials as full. The "blocked on a Blood
collection" bucket was audited too: **4 verified** (a std channel seam ×3, a replacement
seam ×1 — NOT collections), **10 refuted** (9 already expressible → the standing-deferral
bucket, 1 a trait object) — the buckets are restated **46 / 4 / 40 / 15** in
docs/CLONE-MAP.md (dated divergence entry 5). The ledger (docs/CLONE-MAP.md) carries every
verdict with both sides' file:line.

**The 2027-01-02 snapshot — the `temporalio-client` names are ledgered, and the 105 was
never 105.** This lane classified all **105** of the client crate's deferred names, one row
each, into the same four buckets PR #117 used for `temporalio-common` — **the ledger is
docs/CLONE-MAP.md §"The `temporalio-client` surface — the 105 unexamined names, ledgered"**
(`| upstream name | status |`, 105 rows), the same rows the parity roll-up counts as its
**name** unit rather than as test legs (see §7.2).

**The COVERAGE numbers above did not move, and that is the finding.** The tool's match is
**name-level** (§0.1 limit 1: *"a port type that covers the upstream type's role under a
different name scores as a GAP unless the rename is logged"*), and re-searching the 105 **by
scenario, not by name** (PR #115's lesson) found that **46 of them are already ported** under a
different name or a different shape — `Slot` → `temporalio.core.WftSlot`,
`CallbackBasedGrpcService` → the `GrpcCaller` **service**, `WorkflowUpdateWithStartOptions` →
`UpdateWithStartCall`, `RetryConfigForCall` → `RpcOptions.retry_options`,
`IsWorkerTaskLongPoll` → `CallType.TaskLongPoll`, and **35 of the 54 `interceptors.rs` names**,
whose `*Input` / `*Output` structs exist only to feed the (deferred) `ClientInterceptor` chain
while the port serves the *operations* through its own options structs and handles.

**59 of the 105 are genuinely absent**, and they bucket as **40 riding a standing deferral**
(the interceptor chain, the standalone-activity surface, the async-activity surface, the Nexus
phase, the plugin surface, the operator-service path) + **15 not expressible in Blood** (a trait
object, an `Any` downcast, a boxed trait-object error) + **4 blocked on a Blood capability** (a
std channel seam ×3, a replacement seam ×1). **46 + 4 + 40 + 15 = 105.**

*(This is the **audited** split. The pre-audit reading, which the `feat/logged-renames` audit
superseded, was **31 + 14 + 14** — and its own arithmetic did not close ("59 + 14 + 31 + 14 =
105"). The audit **refuted 10 of the old bucket (b)'s 14**: not one of them was a
HashMap-of-anything, an `Arc<dyn Any>` or a heterogeneous map — 9 were already expressible and
moved to (c), and 1 (`ListActivitiesStream`, a `Pin<Box<dyn Stream>>`) was a trait object in
disguise and moved to (d). The **59 genuinely absent** figure never moved — 4 + 40 + 15 = 59 —
so only the reasons changed. The authority is
[docs/CLONE-MAP.md](CLONE-MAP.md) §"The `temporalio-client` surface — the 105 unexamined names,
ledgered" → "The enumeration".)*

The coverage figure stays **41.3 %** because the tool cannot see a rename that is not in its
`LOGGED_RENAMES` map, and **this lane does not change the tool** (tools/ is not this lane's).
Logging the 46 would move `temporalio-client` to **120 / 179 = 67.0 %** with **zero new
code** — that is the top-ranked item in the ledger's "what would move the number" section, and
it is a **measurement** change to be logged as one (as PR #117's divergence 11 was for the
`service`-is-a-type method change). *(Done 2027-01-02 — and at **43, not 46**: the audit
logged 43 and marked 3 partial; the move is **117 / 179 = 65.4 %**, the 2027-01-02 snapshot
above. The bucket arithmetic at 31 + 14 + 14 is likewise restated 40 + 4 + 15.)*

**The 2027-01-02 snapshot** was measured with `tools/api-audit-count.py` on
`feat/common-surface` at `7f909fb`. `temporalio-common` moves **14 / 89 = 15.7 % → 68 / 89
= 76.4 %**: the `feat/common-surface` lane classified all 89 of the crate's public names
(68 ported, 21 deferred with a counted reason — the ledger is docs/CLONE-MAP.md's
"The ledger — every remaining name (21 of 89)", the same 21 the parity roll-up
counts as its **name** unit rather than as test legs; see §7.2). The lane also changed the METHOD's "ours"
column: a Blood `shareable service` IS a public type (the compiler names it as the
substitute for a trait object), so `tools/api-audit-count.py`'s `OURS_TYPE_RE` now matches
it. The upstream denominator and the coverage method are UNCHANGED —
`tools/api-audit-count.py --self-test` still reproduces PR #85's published upstream
figures exactly. The "ours" column of every package therefore moves (common 31 → 87
types, core 282 → 294, client 113 → 116); the per-crate COVERAGE numbers move only where
a crate's names were ported as services.

*(The previous current-column was measured with `tools/api-audit-count.py` at `bc1b8b8` on
2027-01-02 (audit #5's second pass); the `13aecb6` reading gave the same coverage
figures — #113 and #114 added *implementations*, not new mapped type names, so **137 of
452** is unchanged; the 2027-01-01 column was measured at `dc9b017` on
2027-01-02; the 2027-01-02 column was measured at `f2c81bf` on 2027-01-01; the 2027-01-02 column was measured at `ad0c057` on 2027-01-02; the 2027-01-01
column is the M7-prep snapshot, left as it was written; the `common` / `common-wasm` split
is shown separately because the script counts per crate while the 2027-01-01 table combined
them. The headline moved **25.2 % → 30.1 %** on 2027-01-02, held at
**30.1 %** through 2027-01-02, and moved to **30.3 %** on 2027-01-02 at `13aecb6` — the
`feat/wft-order` (#109) lane added one more mapped type in `temporalio-sdk` — where it has
stayed since.)*

(The 2026-12-31 tally read 87 / 457 = 19.0 % — a *different* method on a slightly larger
denominator: it counted the 5 macro-generated service traits as upstream types and scored
the §3 rows by hand. The refresh's denominator is 452 — the plain `pub` type count — and
its 136 are identifier-verified.)

**What moved, and why** — the growth since 2027-01-01 is in the port's own surface, not in
the denominator (their 452 types are unchanged; their crate is still at `5aee6c9`):

| crate | 2027-01-01 | 2027-01-02 | 2027-01-01 | what landed |
|---|---:|---:|---:|---|
| `temporalio-client` | 70 | **74** | **74** | the **TLS (#87)** and **envconfig (#72)** option/error types, the **registry (#70)** surface, the **ListWorkers** client types — none of them changed the *count*; the worker's own surface grew |
| `temporalio-common` + `-wasm` | 27 | **37** | **37** | the **proto closure (#66)**'s common types, the payload-limits / data-converter surface |
| `temporalio-sdk` | 17 | **25** | **25** | the **heartbeat (#68)** surface + the lang slice's own `temporalio.workflow` types (the `workflow` crate became its own package, so its types now count against the `sdk` denominator — upstream `crates/sdk` re-exports the workflow crate) |
| **total** | **114** | **136** | **136** | **+22**, then **no change** — the INTEG-TAIL (#103), cancel-lang-surface (#102) and live-ratelimit (#101) lanes added *implementations and tests*, not new mapped public type names |

**Where the client crate's 105 remaining types are** (by their upstream file —
**verified at `f2c81bf` on 2027-01-01**; the per-file counts are unchanged from
`ad0c057`):

| upstream file | their types | ported | deferred | note |
|---|---:|---:|---:|---|
| `interceptors.rs` | 54 | 0 | 54 | the whole `interceptors` module is deferred (logged, CLONE-MAP 67-68) |
| `options_structs.rs` | 35 | 22 | 13 | the keep-alive / DNS / proxy option structs are absent; the TLS set landed (#87) |
| `schedules.rs` | 24 | 22 | 2 | the schedules *surface* landed (M6) |
| `errors.rs` | 15 | 9 | 6 | the Nexus / activity / update-with-start error enums are absent |
| `workflow_handle.rs` | 12 | 11 | 1 | upstream's `UntypedWorkflowHandle<CT>` collapses into the port's one non-generic `WorkflowHandle` (§0.0's limit 2) |
| `plugins.rs` | 6 | 0 | 6 | experimental upstream — correctly deferred |
| `request_extensions.rs` | 5 | 2 | 3 | the rest absorbed into `RpcOptions` (logged) |
| `activity/activity_execution_info.rs` | 5 | 0 | 5 | the standalone-activity surface is deferred |
| `envconfig.rs` | 4 | 0 | 4 | deferred — note it is a **default** feature upstream (R9) |
| `activity.rs` | 3 | 0 | 3 | |
| `async_activity_handle.rs` | 3 | 0 | 3 | |
| `callback_based.rs` | 3 | 2 | 1 | |
| `rpc_options.rs` | 3 | 3 | 0 | fully ported |
| everything else | 10 | 3 | 7 | one each in `grpc.rs` / `proxy.rs` / `replaceable.rs` / `retry.rs` / `worker.rs` / `workflow_status.rs` / `activity/activity_handle.rs` |
| **total** | **179** | **74** | **105** | |

**The table above is NAME-level, and it OVER-REPORTS ABSENCE — restated 2027-01-02**
(`feat/client-names`). It reads `interceptors.rs` as **0 ported / 54 deferred**, but the
port serves **35 of those 54 roles** under other names: upstream's `*Input` / `*Output`
structs exist only to feed the deferred `ClientInterceptor` chain, while the port serves the
*operations* through its own options structs, handles and raw RPC wrappers
(`StartWorkflowOutput` → `WorkflowHandle`; `StartWorkflowUpdateOutput` → `WorkflowUpdateHandle`,
the same four fields; `ListWorkflowsPageOutput` → `WorkflowListPage`, the same two fields;
`DescribeScheduleOutput` → `ScheduleDescription`; `CreateScheduleOutput` → `ScheduleHandle`;
`CountWorkflowsOutput` → `WorkflowExecutionCount`).

**The ROLE-level view — the same 105 names, re-searched by scenario, not by name** (PR #115's
lesson). "Ported" here means the **role** is served in the port, under this name, under another
name, or inline in an existing type/method/proto:

| upstream file | their types | ported (role) | absent | note |
|---|---:|---:|---:|---|
| `interceptors.rs` | 54 | **35** | 19 | the 5 chain traits + the 4 async-activity inputs + 10 Nexus structs are absent; the other 35 are ported |
| `options_structs.rs` | 35 | 23 | 12 | the keep-alive / DNS / proxy option structs are absent; the TLS set landed (#87) |
| `schedules.rs` | 24 | 24 | 0 | the schedules *surface* landed (M6), and `ScheduleWorkflowInput` / `ListSchedulesStream` are ported as a `RawValue` / an eager `Vec` |
| `errors.rs` | 15 | 9 | 6 | the Nexus / activity / update-with-start error enums are absent |
| `workflow_handle.rs` | 12 | 12 | 0 | upstream's `UntypedWorkflowHandle<CT>` collapses into the port's one non-generic `WorkflowHandle` (§0.0's limit 2) |
| `plugins.rs` | 6 | 0 | 6 | experimental upstream — correctly deferred |
| `request_extensions.rs` | 5 | 5 | 0 | absorbed into `RpcOptions` / `CallType` / `CallControls` (logged) |
| `activity/activity_execution_info.rs` | 5 | 0 | 5 | the standalone-activity surface is deferred |
| `envconfig.rs` | 4 | 1 | 3 | `ClientConfigEnv` is ported as a plain `std.Map`; the extension trio is not |
| `activity.rs` | 3 | 0 | 3 | |
| `async_activity_handle.rs` | 3 | 1 | 2 | `ActivityHeartbeatResponse` is the generated proto response; the handle and the identifier are not |
| `callback_based.rs` | 3 | 3 | 0 | `CallbackBasedGrpcService` is the `GrpcCaller` **service** + its `Scripted` layer |
| `rpc_options.rs` | 3 | 3 | 0 | fully ported |
| everything else | 7 | 4 | 3 | `Slot` → `temporalio.core.WftSlot`; `PayloadLimitsClient` → the explicit `validate_request_payload_limits` check; `HttpConnectProxyOptions` / `SharedReplaceableClient` absent |
| **total** | **179** | **120** | **59** | |

**"120 of 179 = 67.0 %" is the ROLE-level coverage; "74 of 179 = 41.3 %" was the NAME-level
coverage the tool measured until 2027-01-02.** The two are not directly comparable
row-for-row (§0.1 limit 1) — this table's "ported (role)" column is a **hand-classified**
view, one row per name, from the ledger in docs/CLONE-MAP.md §"The `temporalio-client`
surface — the 105 unexamined names, ledgered"; the tool's column is the **reproducible**
one. **The 2027-01-02 audit (`feat/logged-renames`) resolved the condition this paragraph
left open:** 43 of the 46 are now logged in the tool's `LOGGED_RENAMES` map, so the
NAME-level number is **117 / 179 = 65.4 %** — and the 3 partials (`ListSchedulesStream`,
`PayloadLimitsClient`, `WorkflowUpdateWithStartOptions`) count at the ROLE level, their
role being served, but are NOT credited by the tool: a stated capability is missing (a lazy
`Stream`, the every-request payload-limit dispatch, four option fields), and a partial is
stated as a partial. The 67.0 % vs 65.4 % gap IS the 3 partials.

**Where the common crates' remaining types are** — **re-derived at `feat/common-surface` on
2027-01-02** (the previous reading is kept below as a dated snapshot):

In `temporalio-common`, **21 of 89 remain deferred**, and every one is ledgered with a
counted reason in docs/CLONE-MAP.md's "The `temporalio-common` surface" section:
`telemetry/metrics.rs` 10 (`CoreMeter`, `CoreOtelMeter`, `CorePrometheusMeter`,
`CoreTelemetry`, `CustomMetricAttributes`, `MetricAttributable`, `MetricCallBufferer`,
`MetricEvent` and the two `*Impl` aliases), `telemetry/metrics/core.rs` 4
(`BufferAttributes`, `BufferInstrumentRef`, `LazyBufferInstrument`, `LazyRef`),
`telemetry.rs` 1 (`StartedPromServer`), `payload_visitor.rs` 2 (`PayloadVisitable`,
`PayloadFieldCollectable`), `fsm_trait.rs` 1 (`StateMachine`), `telemetry/metrics.rs` 3 more
(`LazyBoundMetric`, `CounterImpl`'s siblings). **`envconfig.rs` is 9/9 ported** (the
envconfig lane #72), **`payload_limits.rs` is 4/4 ported**, and the `worker.rs` 3,
`telemetry.rs` 13, `payload_visitor.rs` 4, `fsm_trait.rs` 2, `telemetry/log_export.rs` 3 and
`telemetry/metrics.rs` 11 families are all ported by the `feat/common-surface` lane.

In `temporalio-common-wasm`, **70 of 99 remain deferred**: `external_storage.rs` 16
(doc-hidden + experimental upstream), `error.rs` 17 (the outgoing error types),
`data_converters.rs` 12 (the pluggable codec / `Composite` variants /
`ErasedSerdePayloadConverter` / `ProstSerializable`),
`data_converters/failure_converter.rs` 10 (the decode-hint family),
`search_attributes.rs` 1 (`Sealed` only — the other 6 landed 2027-01-02,
`feat/search-attributes`; Blood traits have no supertraits, so the ported
`SearchAttributeValue` is open),
`workflow_definition.rs` 5 (the 4 typed-definition traits), `memo.rs` 2 (`MemoValue` /
`MemoValues`), `priority.rs` 1. The `common-wasm` crate is a SEPARATE denominator and was
not in this lane's scope.

*(The previous reading — verified at `f2c81bf` on 2027-01-01, the per-module counts
unchanged from `ad0c057` — said: in `temporalio-common`, `telemetry/metrics.rs` 31,
`telemetry.rs` 15, `payload_visitor.rs` 7, `fsm_trait.rs` 3 and `telemetry/log_export.rs` 3
were wholly deferred, and `worker.rs` 2 of 3.)*

**Where `temporalio-sdk`'s 60 remaining types are** (verified at `f2c81bf` on 2027-01-01;
the per-module counts are unchanged from `ad0c057`):
`nexus.rs` 15, `testing.rs` 13, `interceptors.rs` 11, `runtime/worker_tuner.rs` 8,
`opentelemetry.rs` 4, `plugins.rs` 3, `runtime.rs` 3, `activities.rs` 2.
**`workflow_replayer.rs` is now 7/7 ported** (the Lane 7 lane) — it was 0/7 in the
2027-01-01 snapshot.

### 5.2 By item kind (client, the Phase-1 crate)

| kind | theirs | ours | note |
|---|---:|---:|---|
| public types | 179 | **74 mapped** | our client has 84 `pub struct` + 29 `pub enum` (113 total), of which several are additions with no upstream counterpart |
| public fns (non-RPC) | 232 | 134 name-equal | our client has **392** `pub fn` (verified at `13aecb6` on 2027-01-02; it was 383 at `dc9b017`, 369 at `f2c81bf` and 367 at `ad0c057`); the surplus is the call layer, the channel pool, the script seam and the validators — additions, not ports |
| gRPC RPCs | 241 | **37** | **15.4 %** overall; **30.1 %** of `WorkflowService`'s 123 *declarations* (37/123); **28 / 28** of the proxier `WorkflowService::` sites, which is not the reachable set — any call site in client+core src is **54** (see the headline RPC note and §0.5) |
| error types | 15 | 8 | the 7 deferred are `ActivityInteractionError`, `ActivityResultError`, `AsyncActivityError`, `ClientNewError`, `NexusRequestIdAlreadyUsed`¹, `StartActivityError`, `WorkflowUpdateWithStartError` |
| options structs | 35 | 20 | the TLS / keep-alive / DNS / proxy / payload-limit set is absent |

### 5.3 Phase-1-relevant vs experimental

Splitting their surface by whether a Phase-1 starter/worker user touches it. The 2026-12-31
split is kept (its slice boundaries are a judgement call and still describe the same
surface); the "ported" column is restated with the refresh's mechanical method where the
slice's members are name-identifiable.

| slice | their types | ported | coverage |
|---|---:|---:|---:|
| **Phase-1-relevant baseline** (connect / start / signal / query / describe / get_result / history / retry / rpc options / errors / `RetryPolicy` / `RawValue` / failure decode) | ~62 | 41 | **66 %** |
| **Baseline but deferred** (`DataConverter` + codec + failure-converter traits, `Memo`/`MemoValues`, `SearchAttributes`, `Priority`, `VersioningOverride`, `WorkflowExecution`, the 5 `*Definition` traits, `Namespace`, `envconfig` (default feature), TLS/keep-alive/DNS/proxy/payload-limit options, `interceptors` (53), list/count, cancel/terminate, updates, `payload_visitor`, `payload_limits`, `telemetry`) | ~245 | 27 | **~11 %** (the converter seam landed as value types — `DataConverter` / `PayloadConverter` / `PayloadCodec` / `FailureConverter` / `SerializationContextData` / `DecodablePayloads` / `Memo` — so the *pluggable* codec and `MemoValues` still wait; the search-attributes module landed 2027-01-02, `feat/search-attributes`) |
| **Experimental / feature-gated** (`nexus` 10, `plugins` 6, `NexusRequestIdAlreadyUsed`, `PayloadLimitsOptions`, `external_storage` 16, `sdk::nexus` / `sdk::plugins` / `sdk::opentelemetry`, `workflow` experimental re-exports ~15, `dynamic-tls`, `wasm-workflows`, `testing`, `otel`/`prometheus`) | ~70 | 0 | **0 %** |
| **Worker-side baseline** (`temporalio-sdk` 85 types + `temporalio-workflow` re-exports, `common::worker`, `activity_definition`, outgoing `error` types) | ~120 | 17 | **~14 %** (the lang slice; the `temporalio-core` engine — which upstream is a *separate* crate — is **not** ported in full, but it is not in this crate's denominator either) |
| **Schedules / standalone activities / async activities** (`schedules` 24, `activity*` 9, `async_activity_handle` 3) | 36 | 0 | **0 %** for the standalone-activity and async-activity sets; the schedules *surface* landed (7 of `schedules.rs`'s 24 types), the schedules *client* was ported in M6 |

**Headline (refreshed 2027-01-02 at `feat/logged-renames`):** **52.0 %** of their total public
type surface; **65.4 %** of `temporalio-client` (117/179 — 74 by identifier match, 43 by
audited logged rename, 3 more credited only as `different`);
**Previously, at `feat/common-surface`:** **42.5 %** of their total public type surface; **41.3 %** of `temporalio-client`; **48.9 %** of `temporalio-common` +
`-wasm`; **76.4 %** of `temporalio-common` alone; **30.6 %** of `temporalio-sdk`; **15.4 %**
of their RPC surface (37/241) — and **28 / 28** of the proxier `WorkflowService::` sites,
which is not "every call" (§0.5; the any-call-site tier is 54). Zero of the
`experimental` surface is ported (correct — it is gated upstream and deferred here).

**The `temporalio-common` figure moved from 15.7 % to 76.4 %** in the
`feat/common-surface` lane: that lane classified all 89 of that crate's public names (68
ported, 21 deferred with a counted reason — the per-name ledger is docs/CLONE-MAP.md's
"The ledger — every remaining name (21 of 89)", the parity roll-up's name unit,
not 21 extra test legs; see §7.2) and ported the cheap majority in seven
families. The RPC figures are unchanged.

*(The previous headline, refreshed 2027-01-02 at `bc1b8b8`, read **30.3 %** overall and
**19.7 %** of `temporalio-common` + `-wasm`; it was unchanged since the `13aecb6` reading
because #113 and #114 added implementations, not new mapped type names.)*

*(The previous headline, refreshed 2027-01-01 at `f2c81bf` and held at `dc9b017`, read
**30.1 %** overall and **29.4 %** of `temporalio-sdk`; the `feat/wft-order` (#109) lane
added one more mapped type in `temporalio-sdk`, taking it to 26 of 85 = **30.6 %**.)*

*(The 2027-01-01 headline read **25.2 %** overall, **39.1 %** of `temporalio-client`,
**14.4 %** of `temporalio-common` + `-wasm`, **20.0 %** of `temporalio-sdk`, and **66 %**
of the narrow Phase-1 starter slice. The Phase-1 slice figure was **not** re-derived by
the 2027-01-02 pass — that split is a judgement call about which surface a starter user
touches, and re-deriving it would have changed the *method*, not just the numbers. The
"66 %" is therefore left as the 2027-01-01 reading, and the four **mechanical** figures
above are the ones that moved.)*

**The rows in this table are the 2026-12-31 / 2027-01-01 reading** — they are a
*judgement-call* split of the upstream surface into baseline / experimental / worker-side /
schedules, and the per-row numbers in them are the M7-prep ones. The **mechanical**
per-crate figures are in §5.1 (recomputed 2027-01-02); this table is kept for the
*categorisation*, which has not changed.

**What the `temporalio-core` engine does NOT have (2027-01-01, at `bb24de2`).** The
worker-side row's note used to read "the `temporalio-core` engine … is ported in full". It
is not. Upstream's `crates/sdk-core/src/` carries surfaces with no counterpart in our
`packages/core/`:

| upstream | ours |
|---|---|
| `worker/workflow/machines/nexus_operation_state_machine.rs` (877 LOC, 43 legs) | none — `ls packages/core/ \| rg -i nexus` → empty |
| `worker/nexus.rs` | none — no `packages/core/nexus.blood` |
| `worker/tuner/resource_based.rs` | `SlotSupplierOptions.ResourceBased` fails `ResourceBasedNotImplemented` (`packages/core/tuner.blood:192`) |
| `ephemeral_server/mod.rs` | none — `rg -l 'ephemeral' packages/core/ packages/sdk/` → only `packages/sdk/sdk.blood` |

`modify_workflow_properties_state_machine.rs` WAS on that list when the claim was checked;
**PR #82 landed it** (`packages/core/machines.blood:781`,
`MODIFY_WORKFLOW_PROPERTIES_TRANSITIONS`), so it is no longer missing. The Nexus half is a
**scope decision**, not an oversight — see
[docs/NEXUS-SCOPE.md](NEXUS-SCOPE.md) and the "Scope decision — Nexus is PHASED" entry at the
tail of [docs/CLONE-MAP.md](CLONE-MAP.md). The resource-based slot supplier and the
ephemeral server have **no owner recorded** — flagged as a gap in the ledger itself.

---

## 6. Cheapest high-impact fixes for the polish phase

1. **Restore `WorkflowExecutionDescription`'s 13 missing accessors** (~150 LOC, pure proto reads
   plus the existing `temporalio.common` WKT bridges; no new wire behavior, no new tests beyond
   one describe assertion). Turns the worst unlogged subset into a matched type and removes the
   eval-doc contradiction. **Also delete the invented `history_length < 0` validation** or log it.
2. **Move `Script` / `ScriptEntry` / `ScriptStep` / `GrpcCaller.Scripted` out of the public
   surface** — either `priv` them and give tests a `provide`-only path, or gate them behind a
   `test` capability. Then `priv` `CallInfo` / `RetryHandler` / `RetryDecision` / `JitteredBackoff`
   / `CallType` (or mark them `@internal`) so the public surface matches their private `mod retry`.
   ~30 lines of visibility edits; removes the single most "sloppy-looking" finding.
3. **Add the missing divergence-log entries** — a dated block covering: module flattening (R1);
   the `DataConverter` → free-function replacement (R4); the failure structs' public-fields-instead-
   of-accessors shape (R5); `UntypedWorkflow` package placement; `MemoField`; `MetadataEntry` /
   `BinaryMetadataEntry`; `ConnectionOptions`' five added fields incl. `allow_private_ips = true`;
   `RetryOptions`' three widened methods; `RpcMetadata`'s public fields; `VERSION` / `client_name`
   hardcoding; `Operation_id` → `operation_token`. Zero code, highest reviewer-trust payoff —
   undocumented drift is the finding that costs the most.
4. **Fix `NexusOperationFailureError.operation_id` → `operation_token`, and add `IncomingError.cause()` / `into_failure()` plus the four `as_timeout()` / `as_cancelled()` / `into_failure()` / `into_parts()` wrappers** (~60 LOC). Also give every error variant a `Show`/message string so errors say what happened the way their `#[error("…")]` attributes do. Removes a "port bug" reading and closes the largest error-coverage gap.
5. **Restore the three truncated doc comments and add the attribution headers to
   `packages/{sdk,workflow,streams}/package.blood`** (`WorkflowExecutionInfo.first_execution_run_id`,
   `WorkflowSignalOptions.request_id`, `WorkflowHistory`'s lazy-stream sentence — mark the last as
   superseded by the logged eager-fetch divergence). ~10 lines. Also refresh
   `docs/client-evaluation.md:29` and `:68` so the eval doc matches the code.

**Runner-up (bigger, still cheap-ish):** introduce a `temporalio.common.DataConverter` value type
with `to_payload` / `from_payload` / `to_payloads` / `from_payloads` / `payload_converter()` /
`codec()` — even JSON-only — so `ClientOptions.data_converter`, `MemoValues`, and
`WorkflowExecutionDescription.memo()` become reachable and the `MemoField` workaround can be
retired. This is the one fix that changes the *shape* of the port rather than patching it, and it
is what a Temporal reviewer will look for first.

**DONE 2027-01-01** (the converter-seam slice, `packages/common/data_converter.blood` +
`packages/client`): `DataConverter` / `PayloadConverter` / `PayloadCodec` / `FailureConverter` /
`DecodablePayloads` / `Memo` exist as value types, `ClientOptions.data_converter` is defaulted,
`Client.data_converter()` resolves it, and `WorkflowExecutionDescription.memo_view()` returns
their `Memo`-shaped view. `MemoValues` (the write side) and `SearchAttributes` remain deferred —
they need typed value wrappers, a separate slice. *(The `SearchAttributes` slice landed
2027-01-02 — `feat/search-attributes`, `packages/common/search_attributes.blood`; `MemoValues`
still waits.)

---

## 7. Test-count ledger — 2027-01-01 (M7-prep)

Added by the M7-prep pass. Two things: **how many tests we have** (the honest count, with
the lane that owns each group), and **what the parity tables add up to** (the roll-up the
CLONE-MAP's per-lane tables imply when aggregated and de-duplicated).

### 7.1 Our test count

`blood test` (offline) and `TEMPORAL_LIVE=1 blood test` (against `temporal server start-dev`)
at `a37658e`:

| lane | offline | live | total | notes |
|---|---:|---:|---:|---|
| `temporalio.core` | 445 | 14 | **459** | the worker engine: pollers, task machines, replay, tuners, local activities |
| `temporalio.client` | 243 | 21 | **264** | the gRPC client, workflow handles, updates, schedules |
| `temporalio.common` | 57 | 0 | **57** | payloads, retry policy, failure decode, the data converter |
| `temporalio.sdk` | 6 | 3 | **9** | the user-facing lang slice |
| `temporalio.protos` | 7 | 0 | **7** | the generated codec round-trips |
| `temporalio.workflow` | 1 | 0 | **1** | the placeholder stub |
| `temporalio.streams` | 1 | 0 | **1** | the placeholder stub |
| `examples` | 1 | 0 | **1** | the hello-world starter's own test |
| **total** | **761** | **38** | **799** | |

**761 offline green** (0 failed) and **795 live green** (761 offline + 34 live legs that ran,
0 failed).

**Re-derived 2027-01-01 at `bb24de2`.** The table above is the `a37658e` snapshot; these
are today's:

| lane | offline (pass) | live (pass) | total | notes |
|---|---:|---:|---:|---|
| `temporalio.core` | 506 | 15 | **521** | the worker engine: pollers, task machines, replay, tuners, local activities |
| `temporalio.client` | 302 | 18 | **325** | the gRPC client, workflow handles, updates, schedules |
| `temporalio.common` | 57 | 0 | **57** | payloads, retry policy, failure decode, the data converter |
| `temporalio.sdk` | 104 | 8 | **112** | the user-facing lang slice |
| `temporalio.protos` | 7 | 0 | **7** | the generated codec round-trips |
| `temporalio.workflow` | 1 | 0 | **1** | the placeholder stub |
| `temporalio.streams` | 1 | 0 | **1** | the placeholder stub |
| `examples` | 16 | 0 | **16** | the per-capability example programs' own tests |
| **total** | **994** | **41** | **1040** | |

**994 offline green** (0 failed, 46 skipped) and **1035 live green** (994 offline + the 41
live legs that ran, 0 failed, 5 skipped).

**Re-derived 2027-01-02 at `bc1b8b8`** (audit #5, re-measured after #113 and #114) — the
tables below it are the `13aecb6`, `dc9b017`, `bb24de2`, `ad0c057` and `f2c81bf` snapshots;
this is today's:

| lane | declared | offline (pass) | skipped | live-gated legs | notes |
|---|---:|---:|---:|---:|---|
| `temporalio.client` | 377 | 353 | 24 | 23 | the gRPC client, workflow handles, updates, schedules, TLS, envconfig, the multi-worker registry |
| `temporalio.common` | 57 | 57 | 0 | 0 | payloads, retry policy, failure decode, the data converter, envconfig |
| `temporalio.core` | 582 | 524 | 58 | 57 | the worker engine: pollers, task machines, replay, tuners, local activities |
| `temporalio.sdk` | 124 | 109 | 15 | 15 | the user-facing lang slice |
| `temporalio.examples` | 16 | 16 | 0 | 0 | the per-capability example programs' own tests |
| `temporalio.protos` | 7 | 7 | 0 | 0 | the generated codec round-trips |
| `temporalio.workflow` | 7 | 7 | 0 | 0 | the lang authoring surface (no longer a stub) |
| `temporalio.streams` | 1 | 1 | 0 | 0 | the placeholder stub |
| **total** | **1171** | **1074** | **97** | **96** | |

**1074 offline green** (0 failed, 97 skipped) and **1162 live green** (1074 offline + the
live-gated legs that ran, 9 skipped). The per-lane split is the declared count
(`blood test --list`) minus the lane's live-gated skips, and it reconciles exactly:
**377 + 57 + 582 + 124 + 16 + 7 + 7 + 1 = 1171 declared**, and
**353 + 57 + 524 + 109 + 16 + 7 + 7 + 1 = 1074 offline passed**. The **97 offline skips**
are the **96 live-gated legs** (**23 `temporalio.client.live`**, **46
`temporalio.core.live`**, **15 `temporalio.sdk.live`**, plus **12** further
`temporalio.core.*` legs that are live-gated too — the `core.worker` (7),
`core.timer` (2), `core.docker` (2) and `core.cache` (1) families) plus **1** the
`TODO(envelope)` leg
(the 4 MiB h2 send cap — §8). The **9 live skips** are **4** `temporalio.client.live` legs
that need `TEMPORAL_RUST_WORKER=1`, **4** deferred heartbeat legs (the `PluginInfo` /
`StorageDriverInfo` / docker-OTEL / resource-based-supplier blockers), and the **same 1**
envelope leg.

**What moved since `13aecb6`** — two landings: #113 (the deferred triage) and #114 (the
`buffer_wft_if_outstanding_work` lane). The **offline** row grew by **7 tests** (1067 →
1074): #113 added **2 new legs** and #114 added the live
`queries_handled_before_next_wft` leg plus its neighbours. The **live-gated** count grew
95 → 96 (one more `temporalio.core.live` leg).

**The commands** (all measured at `bc1b8b8` on 2027-01-02):

```sh
blood test --format=json                       # -> picked=1171 passed=1074 skipped=97  failed=0
TEMPORAL_LIVE=1 blood test --format=json       # -> picked=1171 passed=1162 skipped=9   failed=0
blood test --list | sed 's/ (depth.*//' | awk -F. '{print $1"."$2}' | sort | uniq -c
```

**Re-derived 2027-01-02 at `13aecb6`** (audit #5, before #113 and #114) — kept as a dated
snapshot:

| lane | declared | offline (pass) | skipped | live-gated legs | notes |
|---|---:|---:|---:|---:|---|
| `temporalio.client` | 377 | 353 | 24 | 23 | the gRPC client, workflow handles, updates, schedules, TLS, envconfig, the multi-worker registry |
| `temporalio.common` | 57 | 57 | 0 | 0 | payloads, retry policy, failure decode, the data converter, envconfig |
| `temporalio.core` | 576 | 519 | 57 | 56 | the worker engine: pollers, task machines, replay, tuners, local activities |
| `temporalio.sdk` | 122 | 107 | 15 | 15 | the user-facing lang slice |
| `temporalio.examples` | 16 | 16 | 0 | 0 | the per-capability example programs' own tests |
| `temporalio.protos` | 7 | 7 | 0 | 0 | the generated codec round-trips |
| `temporalio.workflow` | 7 | 7 | 0 | 0 | the lang authoring surface (no longer a stub) |
| `temporalio.streams` | 1 | 1 | 0 | 0 | the placeholder stub |
| **total** | **1163** | **1067** | **96** | **95** | |

**1067 offline green** (0 failed, 96 skipped) and **1154 live green** (1067 offline + the
live-gated legs that ran, 9 skipped). The per-lane split is the declared count
(`blood test --list`) minus the lane's live-gated skips, and it reconciles exactly:
**377 + 57 + 576 + 122 + 16 + 7 + 7 + 1 = 1163 declared**, and
**353 + 57 + 519 + 107 + 16 + 7 + 7 + 1 = 1067 offline passed**. The **96 offline skips**
are the **95 live-gated legs** (**23 `temporalio.client.live`**, **45
`temporalio.core.live`**, **15 `temporalio.sdk.live`**, plus **12** further
`temporalio.core.*` legs that are live-gated too — the `core.worker` (7),
`core.timer` (2), `core.docker` (2) and `core.cache` (1) families) plus **1** the
`TODO(envelope)` leg
(the 4 MiB h2 send cap — §8). The **9 live skips** are **4** `temporalio.client.live` legs
that need `TEMPORAL_RUST_WORKER=1`, **4** deferred heartbeat legs (the `PluginInfo` /
`StorageDriverInfo` / docker-OTEL / resource-based-supplier blockers), and the **same 1**
envelope leg.

**The commands** (all measured at `13aecb6` on 2027-01-02):

```sh
blood test --format=json                       # -> picked=1163 passed=1067 skipped=96  failed=0
TEMPORAL_LIVE=1 blood test --format=json       # -> picked=1163 passed=1154 skipped=9   failed=0
blood test --list | sed 's/ (depth.*//' | awk -F. '{print $1"."$2}' | sort | uniq -c
```

**Re-derived 2027-01-01 at `dc9b017`** (the multi-worker refresh) — kept as a dated snapshot:

| lane | declared | offline (pass) | skipped | live-gated legs | notes |
|---|---:|---:|---:|---:|---|
| `temporalio.client` | 355 | 331 | 24 | 23 | the gRPC client, workflow handles, updates, schedules, TLS, envconfig, the multi-worker registry |
| `temporalio.common` | 57 | 57 | 0 | 0 | payloads, retry policy, failure decode, the data converter, envconfig |
| `temporalio.core` | 572 | 515 | 57 | 56 | the worker engine: pollers, task machines, replay, tuners, local activities |
| `temporalio.sdk` | 117 | 105 | 12 | 12 | the user-facing lang slice |
| `temporalio.examples` | 16 | 16 | 0 | 0 | the per-capability example programs' own tests |
| `temporalio.protos` | 7 | 7 | 0 | 0 | the generated codec round-trips |
| `temporalio.workflow` | 7 | 7 | 0 | 0 | the lang authoring surface (no longer a stub) |
| `temporalio.streams` | 1 | 1 | 0 | 0 | the placeholder stub |
| **total** | **1132** | **1039** | **93** | **92** | |

**Re-derived 2027-01-01 at `f2c81bf`** (the submission refresh) — kept as a dated snapshot:

| lane | declared | offline (pass) | skipped | live-gated legs | notes |
|---|---:|---:|---:|---:|---|
| `temporalio.client` | 337 | 314 | 23 | 23 | the gRPC client, workflow handles, updates, schedules, TLS, envconfig |
| `temporalio.common` | 57 | 57 | 0 | 0 | payloads, retry policy, failure decode, the data converter, envconfig |
| `temporalio.core` | 567 | 503 | 64 | 64 | the worker engine: pollers, task machines, replay, tuners, local activities |
| `temporalio.sdk` | 117 | 105 | 12 | 12 | the user-facing lang slice |
| `temporalio.examples` | 16 | 16 | 0 | 0 | the per-capability example programs' own tests |
| `temporalio.protos` | 7 | 7 | 0 | 0 | the generated codec round-trips |
| `temporalio.workflow` | 7 | 7 | 0 | 0 | the lang authoring surface (no longer a stub) |
| `temporalio.streams` | 1 | 1 | 0 | 0 | the placeholder stub |
| **total** | **1109** | **1017** | **92** | **91** | |

**Re-derived 2027-01-02 at `ad0c057`** (the API-audit refresh) — kept as a dated snapshot:

| lane | declared | offline (pass) | skipped | live-only legs | notes |
|---|---:|---:|---:|---:|---|
| `temporalio.client` | 335 | 311 | 24 | 23 | the gRPC client, workflow handles, updates, schedules, TLS, envconfig |
| `temporalio.common` | 57 | 57 | 0 | 0 | payloads, retry policy, failure decode, the data converter, envconfig |
| `temporalio.core` | 540 | 502 | 38 | 38 | the worker engine: pollers, task machines, replay, tuners, local activities |
| `temporalio.sdk` | 112 | 104 | 8 | 8 | the user-facing lang slice |
| `temporalio.examples` | 16 | 16 | 0 | 0 | the per-capability example programs' own tests |
| `temporalio.protos` | 7 | 7 | 0 | 0 | the generated codec round-trips |
| `temporalio.workflow` | 7 | 7 | 0 | 0 | the lang authoring surface (no longer a stub) |
| `temporalio.streams` | 1 | 1 | 0 | 0 | the placeholder stub |
| **total** | **1075** | **1005** | **70** | **69** | |

**1005 offline green** (0 failed, 70 skipped) and **1070 live green** (1005 offline + the
live-gated legs that ran, 0 failed, 5 skipped). The per-lane split is the declared count
(`blood test --list`) minus the lane's live-gated skips, and it reconciles exactly:
**335 + 57 + 540 + 112 + 16 + 7 + 7 + 1 = 1075 declared**, and
**311 + 57 + 502 + 104 + 16 + 7 + 7 + 1 = 1005 offline passed**. The **70 offline skips**
are the **69 live-gated legs** (**23 `temporalio.client.live`**, **38
`temporalio.core.live`**, **8 `temporalio.sdk.live`**) plus **1** the `TODO(envelope)` leg
(the 4 MiB h2 send cap — §8). The **5 live skips** are **4** `temporalio.client.live` legs
that need `TEMPORAL_RUST_WORKER=1` and the **same 1** envelope leg.

**Two notes on the two tables above.** (a) `temporalio.workflow` was **1** in the
`a37658e` snapshot ("the placeholder stub") and is **7** now — the stage-7 lane made it a
real package, and `temporalio.sdk` moved 104 → 112 for the same reason. (b) The
`a37658e` snapshot's `temporalio.protos` row (7) and `temporalio.streams` row (1) are
unchanged.

The commands:

```sh
blood test                                        # -> picked=1040 passed=994 skipped=46 failed=0
TEMPORAL_LIVE=1 blood test                        # -> picked=1040 passed=1035 skipped=5  failed=0
blood test --list | sed 's/ (depth.*//' | awk -F. '{print $1"."$2}' | sort | uniq -c
```

The **46 offline skips** are the **45 live-gated legs** (**22 `temporalio.client.live` /
.live integ**, **15 `temporalio.core.live`**, **8 `temporalio.sdk.live`**) plus **1** the
`TODO(envelope)` leg (the 4 MiB h2 send cap — §8). The **5 live skips** are **4**
`temporalio.client.live` legs that need `TEMPORAL_RUST_WORKER=1` (the Rust
`hello-world-worker` polling alongside) and the **same 1** envelope leg.

The 38 live legs (the `a37658e` snapshot) are **21 `temporalio.client.live`** (11 `live` +
10 `live integ`) **+ 14 `temporalio.core.live` + 3 `temporalio.sdk.live`**. Of the 38, **four
self-skip** without `TEMPORAL_RUST_WORKER=1` (they need the Rust `hello-world-worker` polling
alongside) and **one** — the `TODO(envelope)` leg — self-skips because of the upstream 4 MiB h2
send cap (see §8).

*Re-derived 2027-01-01 at `bb24de2`:* the live-gated legs are now **45** — **22
`temporalio.client.live`** (12 `live` + 10 `live integ`) **+ 15 `temporalio.core.live` + 8
`temporalio.sdk.live`** — and the **46th** skip is the `TODO(envelope)` leg (not live-gated;
it self-skips on the h2 cap in both runs). So `blood test` picks
**1040** tests: **994 pass offline**, **46 self-skip** without `TEMPORAL_LIVE`; with
`TEMPORAL_LIVE=1` against a dev server, **1035 pass** and **5 skip** (4 Rust-worker + 1
envelope). The 5 skipped are environment-gated, not failing.

> **Live-suite flakiness note (2027-01-01).** `temporalio.core.live: external signal to a
> child` failed once in a full-suite run at `a37658e` and passed 3/3 in isolation and on two
> subsequent full-suite runs. The failure is at
> `packages/core/live_feature_matrix_tests.blood:524` (`assert false` — the parent's WFT
> carried a job that is not `SignalWorkflow(go)`), which is the re-send ordering the
> CLONE-MAP's "three dev-server orderings" § documents (ordering 2: the parent's next
> workflow task can be scheduled by the *child's* completion instead of the parent's own, so
> the parent's history lacks the external command's events and the command is re-sent). The
> leg's own `SignalWorkflow(go)` had already been delivered and asserted, so the re-sent
> activation arrives with the *external* command still queued. Not a code change in this
> pass — flagged here and left to the M7 lane.

> **RESOLVED (2027-01-01, `feat/m3-hard-harvest`).** The external-signal and external-cancel
> legs failed the MERGE GATE three times since `a37658e` for exactly this reason. They are
> fixed: the legs now WAIT FOR THE OBSERVABLE — each activation's jobs are SCANNED for the one
> the leg is waiting for (new `packages/core/live_job_helpers.blood`), an activation that
> carries neither is completed with zero commands, and the resolution jobs are recorded
> wherever they land. The loop is bounded by a POLL BUDGET (no sleeps — the `sleep_in_test`
> lint). Proven by SIX CONSECUTIVE full `TEMPORAL_LIVE=1 blood test packages/core` runs with
> 0 failures. See the CLONE-MAP's "The live legs WAIT FOR THE OBSERVABLE" section.

> **Live-suite flakiness — STILL OPEN, and it is a caveat on the live numbers above
> (measured 2027-01-01 at `f2c81bf`; re-observed 2027-01-02 at `feat/common-surface`).**
> The `1100 live green / 0 failed` figure is what a
> *clean* run reports, and `tools/status.sh` measured exactly that. But the live suite is
> **not reliably green on every run**: four consecutive `TEMPORAL_LIVE=1 blood test
> packages/core` runs on the same dev server produced **2 clean runs and 2 runs with a
> failure**, and the failing leg was **different each time** —
>
> **Re-observed 2027-01-02** on the `feat/common-surface` tree (which changes ONLY
> `packages/common` — pure data / codec types, no live behaviour): eight consecutive
> `TEMPORAL_LIVE=1 blood test` runs gave **six clean runs and two runs with 1–2 failures**,
> with the failing leg different each time, exactly as before. The flakiness is therefore
> **unchanged by this lane** — it is the dev server's namespace rate limit (below), not a
> regression from the `common` surface work. The `1263 live green / 0 failed` figure is a
> *clean* run's reading.
> `live integ: continue_as_new_multiple_concurrent`,
> `live integ: fail_wf_task`,
> `live integ: pause_and_unpause_schedule`, and one 30 s timeout in
> `temporalio.core.worker_heartbeat_*`. The two full-suite runs measured the same way gave
> **1097–1098 passed with 1–3 failures** instead of 1100/0.
>
> **The offline suite is not affected** — it is **1017 passed / 0 failed / 92 skipped** on
> every run, and that is the number a reviewer should rely on.
>
> **What the evidence points at.** The dev server's namespace rate limit is the measured
> ceiling the CLONE-MAP's rate-limit section banks: **2400 RPC/s** on the `default`
> namespace (`frontend.namespaceRPS` default), and the CLONE-MAP's practical rule is
> **"one live suite at a time against this dev server's `default` namespace"** — two full
> suites, or a suite plus a re-run, sit on the same 2400/s bucket and the next
> `ShutdownWorker` (no retries) and the next first poll both lose. A *single* suite that
> races itself against a tight success-loop (the continue-as-new / schedule legs poll with
> no sleep) can also lose. So the failures are consistent with **dev-server throttling
> under the port's own polling**, not with a code regression: a green run and a red run
> of *different* legs is the signature of a resource ceiling, not of a deterministic bug.
>
> **What a reviewer should do.** Treat the live row as **"1100 in a clean run, with
> known flakiness in `temporalio.core.live`"** rather than as a hard guarantee. The
> CI `live-client` job runs only `packages/client -k live`, which was **green in every
> measurement** (90 passed / 4 skipped / 0 failed) — the flakiness is confined to the
> `packages/core` live legs. This is stated here rather than hidden because a reviewer
> who runs the full live suite twice will see it.

### 7.2 The parity roll-up

The CLONE-MAP carries a per-lane parity table per lane (13 lanes). Aggregating them:

| | rows |
|---|---:|
| raw parity rows across all lanes | **248** |
| distinct parity items after leg-splitting | **208** |
| rows removed as duplicates | **40** |

*The counts above are the M7-prep snapshot.* The parity roll-up's **current** home is
**[docs/COUNTS.md](COUNTS.md)** — it is re-derived over the CLONE-MAP's status tables
(the 30 contemporaneous tables → 339 rows, the reconstructed Lane 1 table → 40 more, and
the 9 formerly-unmarked tables → 73 more). This section's per-lane table below was **not**
recomputed by the drift pass; COUNTS.md's is the one to read for today's figures.

> **2027-01-01 (the submission refresh) — the roll-up's current figures, for the reader who
> lands here first.** The roll-up is **measured** by
> [tools/count-parity.py](../tools/count-parity.py) (the source of truth, gated in CI by
> PR #94), and the canonical line at `dc9b017` is:
>
> ```
> contemporaneous: 59 tables, 571 rows, 450 matched, 98 different, 21 deferred, 2 unclassified
> inclusive:       60 tables, 611 rows, 488 matched, 100 different, 21 deferred, 2 unclassified
> ```
>
> **Unit split (2027-01-02, after PR #117 and the `feat/client-names` lane).** Those two
> lines are today's **leg** sub-counts, not the aggregate. PR #117 added one status table
> whose 21 rows are public API type names (`| upstream name | status |`, CLONE-MAP §"The
> ledger — every remaining name (21 of 89)" — `CoreMeter`, `CustomMetricAttributes`, …),
> every one `deferred`. The `feat/client-names` lane added a second one — **105 rows**, the
> `temporalio-client` crate's deferred names (CLONE-MAP §"The `temporalio-client` surface —
> the 105 unexamined names, ledgered"), of which **46 are `matched`** and **59 are
> `deferred`** — amended 2027-01-02 (`feat/logged-renames`): the audit re-tried all 46
> claims name by name and the ledger now reads **43 `matched`**, **3 `different`** (the
> audited PARTIALS `ListSchedulesStream`, `PayloadLimitsClient`,
> `WorkflowUpdateWithStartOptions` — **reclassification, not new work**) and **59
> `deferred`**. Counting them as legs made inclusive `deferred` read **97** and rows read
> **746** with no new behavior deferred. The split:
> **97 deferred = 17 legs + 80 names**, **746 rows = 620 leg rows + 126 name
> rows**. The two name tables are those ledgers; every other counted status table is a
> leg table (`their leg` / `their test` / `leg`, or a `#` index plus one of
> those). `tools/count-parity.py --totals` prints both, and `--check` rejects a
> document whose unit sub-counts are wrong even when their sum matches the
> aggregate.
>
> *Re-measured 2027-01-02 at `feat/unbooked-legs`: inclusive **746 → 768 rows**,
> leg rows **620 → 642**, deferred legs **17 → 29**, deferred names **80** (unchanged).
> The move is **bookings, not new deferrals of behavior** — 21 upstream legs that were
> named as blocked or unportable in the NON-counted blocker tables (and therefore
> appeared in no counted row) were adjudicated and booked: **10 were already carried by
> the port under another name** (`matched` / `different`), **12 stayed `deferred`**, each
> naming its blocking symbol. The status-less exception line does not move (19 tables /
> 167 rows) — a blocker inventory is not a verdict table, so the fix was a booking, not a
> recount. See [docs/LEDGER-AUDIT.md](LEDGER-AUDIT.md) §12.*
>
> *Re-measured 2027-01-02 at `feat/leg-inventory` (the leg denominator, measured).
> Inclusive **768 → 808 rows**, leg rows **642 → 682**, deferred legs **29 → 40**
> (25 `matched` + 4 `different` bookings + 11 cluster `deferred` rows in CLONE-MAP
> §"Parity — the leg-inventory bookings" and §"The leg-inventory deferred bookings"),
> and the `per_worker_ratelimit` row REPAIRED from `unclassified` to `matched`. The new
> scope sentence, measured by `tools/leg-inventory.py` against every declared upstream
> test fn: **1,675 declared · 702 booked (473 landed-by-verdict + 229 booked by the
> inventory and the scenario adjudication) · 102 inapplicable · 16 duplicate/gated ·
> 855 genuinely unlanded** — [docs/LEG-INVENTORY.md](LEG-INVENTORY.md) carries the
> canonical block and `--check` gates it as the **eighth** of the nine ledger gates (PR #139;
> `gate-inventory` is the ninth). Of the 229 booked false absences, 160 came from the
> inventory's §115 name search (**13.6 %** of the **pre-inventory** 1,174-fn residue) and 69
> from the follow-up adjudication, whose ≥70 % word-overlap band converted **34.9 %** to full
> landings and whose 50–70 % band converted **0 %** — so **855 remains an UPPER bound** on the
> unlanded set, not a floor, and the mid band needs a different method. The combined rate is
> **229 of the 1,134-fn residue = 20.2 %**. See [docs/LEDGER-AUDIT.md](LEDGER-AUDIT.md)
> §11.21 and §13.*
>
> *Re-measured 2027-01-02 at `bc1b8b8` (audit #5's second pass, after #113 and #114).
> The `deferred` count fell **29 → 21** and `different` rose **94 → 100**. That is
> **reclassification, not new work**: #113 (the deferred triage) moved **seven** rows
> from `deferred` to a verdict the coverage already had — each of its commits says
> *"Restated `different`. No new test."* — and #114 flipped
> `queries_handled_before_next_wft` `deferred → different` with the WFT-buffer lane's
> live leg. `matched` moved only **486 → 488**, because the two *new* legs
> (#113's) are new rows, not reclassified ones. **The table and row counts
> (59 / 571 and 60 / 611) are unchanged.** The `13aecb6` reading below is kept as a
> dated snapshot.*
>
> *The previous reading, re-measured 2027-01-02 at `13aecb6` (audit #5's first pass).
> The `different` / `deferred` split
> moved — the reading before it said 87 / 34 and 89 / 34; the measurement then said
> **92 / 29** and **94 / 29**. Five rows moved from `deferred` to `different` as
> the `feat/wft-order` (#109) and `feat/worker-restart` (#112) lanes landed. The
> table and row counts (59 / 571 and 60 / 611) are unchanged.*
>
> **Two scopes, and they are not merged** — `contemporaneous` excludes the reconstructed
> Lane 1 table (its rows come from a reconstruction, not from a contemporaneous lane), and
> `inclusive` adds it back. The two lines are kept separate deliberately; the difference
> is 1 table and 40 rows.
>
> **The 2027-01-02 lane-owner appendix pass moved two rows** (both documented in
> [docs/COUNTS.md](COUNTS.md)): stage 2d row 2 (`cancel_during_timer`) flips
> **matched → different** (upstream's observable is the *server-side* `Canceled` status;
> the port's is the *lang-side* `CancelTimer` command), and stage 3 fake-sdk row 26 (the
> live parent/child chain) flips **unclassified → different** (the upstream leg **does**
> exist — `child_workflows.rs::child_workflow_happy_path` @88).
>
> **One open question is recorded for the lane owner** (it moves no number): **should a
> port-only surface row carry a verdict at all?** Stage 1 row 3 was filed as one and turned
> out not to be — upstream's live integ legs exercise `workflow_time()`. **2027-01-01 (the
> counterpart-harvest lane): the L0-j candidate turned out NOT to be port-only either** —
> upstream's `managed_run.rs::each_local_activity_marker_records_its_position` @3275 exists and
> **has since LANDED** — `packages/core/gap_la_marker_tests.blood:145` `test "each_local_activity_marker_records_its_position"`
> (the leg by name), so **the category is empty**. *(Corrected by audit #5, re-verified
> 2027-01-02 at `13aecb6`: the "tracked as deferred at `CLONE-MAP.md:2622`" pointer was stale
> twice — `:2622` no longer holds the row, and the leg landed.)*
> **A rule must be written down before another row needs it** — and per
> [docs/LEDGER-AUDIT.md](LEDGER-AUDIT.md) §"Absence claims must be searched by scenario, not by
> our strings" (2027-01-01), an absence claim must be searched **by scenario** before it is
> filed: both of these absences came from searching for the PORT's own strings.

The 40 removed rows are **not** all errors. Two distinct causes, both real:

1. **One upstream test split into legs across two lanes.** Lane 5 (63 rows) and Lane 5b
   (25 rows) both carry rows for the same upstream test names, but with different *leg*
   qualifiers — e.g. `workflow_result_details_support_typed_decoding` in Lane 5 (the base
   leg, **matched**) and `workflow_result_details_support_typed_decoding`, codec leg in
   Lane 5b (**different**). Those are two parity items, not one counted twice. The
   roll-up keys each row by *(upstream name, leg discriminator)* so they stay distinct.
2. **Genuine same-item repeats.** `verify_all_workflow_service_methods_implemented` appears
   in Lane 5 **and** Lane 5b, both **different** — the same upstream test, ported once and
   described twice. `count_aggregation_group_gets_typed_value` likewise. These are counted
   **once**.

### 7.3 Roll-up by lane (de-duplicated)

| lane | parity items | matched | different | deferred (in-table) | deferred (ledger) |
|---|---:|---:|---:|---:|---:|
| M6 L0-b — run cache + eviction | 21 | 21 | 0 | 0 | 8 |
| M6 L2 — the worker-lifecycle core_tests | 16 | 15 | 1 | 0 | 5 |
| M6 L0-c — sticky queues | 6 | 3 | 1 | 2 | 0 |
| M6 Lane 1 — GAP-3/4/5 production fixes | 5 | 5 | 0 | 0 | 0 |
| M6 L0-i — the replay worker machinery | 8 | 8 | 0 | 0 | 10 |
| M6 Lane 4 — activity heartbeat core_tests | 11 | 10 | 1 | 0 | 13 |
| M6 Lane 5 — the client crate's unit tests | 42 | 30 | 12 | 0 | 24 |
| M6 Lane 5b — more of the client crate's unit tests | 18 | 5 | 13 | 0 | 20 |
| M6 Lane 3b — the update-protocol core_tests | 10 | 9 | 1 | 0 | 0 |
| M6 L0-j — event groups | 10 | 7 | 2 | 1 | 0 |
| M6 L0-d — worker tuner / slot suppliers | 9 | 4 | 2 | 3 | 0 |
| M6 Lane 5c — the client-side integ legs, live | 9 | 4 | 5 | 0 | 0 |
| Schedules client surface | 43 | 34 | 7 | 2 | 0 |
| **total** | **208** | **155** | **45** | **8** | **80** |

**Roll-up totals: 155 matched · 45 different · 8 deferred-in-table · 80 deferred-ledger.**

The **45 "different"** rows are ported upstream tests whose *behaviour* diverges — a
different assertion strategy, a different error shape, a lazy-vs-eager fetch. Each carries
a reason in its CLONE-MAP row. They are not gaps; they are divergences that need a reviewer.

The **88 deferred** items (8 in-table + 80 in the ledgers) are upstream tests the port has
not ported yet. The ledgers name the blocker for each.

### 7.4 The flip-ledger

An upstream item that was `different` (or deferred) in an earlier lane and `matched` in a
later one is a **flip**: a gap sprint closed it. Each flipped item is counted **once**, in
its latest state.

The CLONE-MAP is append-only — a lane's parity table is written once and never edited — so
a flip is visible only as *"this name was in lane A's deferred ledger and is a matched row
in lane B"*. Scanning the deferred ledgers against the later lanes' parity tables finds
**4 flips**:

| upstream item | deferred in | matched in |
|---|---|---|
| `sends_appropriate_sticky_task_queue_responses` | M6 L0-b — run cache + eviction | M6 L0-c — sticky queues |
| `local_activity_queued_before_eviction_runs_only_for_rebuilt_run` | M6 L0-b — run cache + eviction | M6 L0-i — the replay worker machinery |
| `rejected_update_with_deferred_la_result` | M6 L0-i — the replay worker machinery | M6 Lane 3b — the update-protocol core_tests |
| `max_worker_acts_per_second_respected` | M6 Lane 4 — activity heartbeat core_tests | Poll rate limiter — `PollRateLimiter` |

All four are already counted once, in the lane that matched them — **no double-count
adjustment is needed**. The 40 rows removed in §7.2 are the leg-splitting and the
same-item repeats described there, not flips.

Two items deserve a note because they are *not* flips and could be mistaken for them:

* `workflow_result_details_support_typed_decoding` — Lane 5 says **matched**, Lane 5b says
  **different**. These are two *legs* of one upstream test (the base leg and the codec leg);
  the codec leg genuinely diverges (the identity codec leaves the payloads unchanged). Both
  are counted, once each.
* `verify_all_workflow_service_methods_implemented` — **different** in both Lane 5 and
  Lane 5b. It is the same upstream test described twice, and it stays **different**: the
  port implements 37 of the 123 `WorkflowService` RPCs (and all 28 that upstream's client
  layer actually calls), so upstream's "every RPC is implemented" assertion is inverted in
  the port (the ported names must be a *subset* of the proto's). One item, one count.

### 7.5 Do the parity rows exist in the tree?

Every parity row's "ours" column names the Blood test that implements it. Checking those
names against `git ls-files` (the tracked `.blood` files, `test "name" { ... }` blocks and
`fn` helpers):

| | rows |
|---|---:|
| parity rows checked | **246** |
| resolved to a test in the tree | **245** |
| deferred rows (the "ours" cell is `—`) | 10 |
| **resolved to no test in the tree** | **1** |

*Re-derived 2027-01-01 at `bb24de2`.* The table above is the M7-prep snapshot.

**Re-derived 2027-01-01 at `f2c81bf`** — and now **measured**, not hand-tallied. The census
is a mode of the same script:

```sh
python3 tools/api-audit-count.py --ours-column
```

| | rows |
|---|---:|
| tables with an `ours` column | **48** |
| rows in those tables | **482** |
| — the "ours" cell names a test in the tree | **302** |
| — the "ours" cell is a "same name" / "same" grouping row | **127** |
| — the "ours" cell is a behavioural description, not a name | **41** |
| — the "ours" cell is a deferral (an em-dash, or `**DEFERRED**`) | **11** |
| — the "ours" cell names a file in the tree (a prose reference) | **0** |
| **resolved to no test and no file in the tree** | **1** |

**The one row that resolves to nothing is a MALFORMED row**, not a missing test:
`CLONE-MAP.md:4533` carries a literal `|` inside a cell (the stage-2c `notes` cell's
`should_poll_routines |= update_accepted`), so the row has 6 cells against a 5-cell
header and the cell the census reads is the LAST one — the word `matched`. The same
malformation is reported by `tools/count-parity.py` (its §"Unclassified rows"), and
`tools/count-parity.py` reads the same way (the verdict is the last cell). **No parity row
points at a test that never landed.**

**The 127 grouping rows** are the Lane 1 and client-table rows whose "ours" cell reads
"same name" / "same" — a row that stands for a family of legs rather than one test (the
20 `SkipOutstanding` legs below is one of them). They are counted as resolved because the
legs they stand for are in the tree, which is what the grouping row asserts.

**The 41 behavioural-description rows** are the Lane-8 stage tables (2c / 2d / 2e / 3 / 6),
whose "ours" cell names the port's leg by **describing** it ("a cancel job cancels the run
and a waiting function observes it") rather than by naming a test. They are real parity
rows; the row simply carries no identifier to check against the tree.

**The 2027-01-01 snapshot of this table** (the CLONE-MAP's `"ours"`-column tables, before
the INTEG-TAIL / cancel-lang-surface / live-ratelimit lanes added their own):

| | rows |
|---|---:|
| rows in the `"ours"`-column tables | **339** |
| — the "ours" cell names a test in the tree | 134 |
| — the "ours" cell names a file in the tree (a prose reference) | 33 |
| — the "ours" cell is a "same name" / "same" grouping row | 149 |
| — one "ours" cell is a description ("new, pins the builder sink") | 1 |
| deferred rows (the "ours" cell is `—`) | **10** |
| **resolved to no test and no file in the tree** | **0** |

The count **339** here and the **341** in the ledger-audit's §6d are the same measurement
counted over a slightly different table set (the audit's sweep covered the whole
document's status tables, not only the `"ours"`-column ones); neither is a count of
distinct parity *items* — that is §7.3's roll-up, and it is a different number.

The one unmatched row is **CLONE-MAP:2358** — Lane 1's summary row *"the 20 `SkipOutstanding`
legs (activity/timer-cancel + timeout + repro families across
`core_tests_workflow_tasks.blood` / `core_tests_workflow_cancels.blood`)"*, whose "ours"
cell is "same names". It is a **grouping row**, not a single test; all 20 legs are in the
tree (the `wt_*_cancellation_*`, `wt_*_timeout` and `wt_*_repro` families across the two
files). **No parity row claims a test that never landed.**

### 7.6 Inconsistencies flagged (not fixed — this pass is docs-only)

> **Line numbers in this list were re-anchored on 2027-01-01** (the M7 bookkeeping pass
> added a table to the CLONE-MAP, so every line below shifted). The line numbers are
> current as of `51d0245` + the M7 bookkeeping branch; the **section names** are the
> durable reference.
>
> **Items 1, 2, 5 and 6 were closed on 2027-01-01** by the M7 submission-prep pass
> (§7.8). The text below is left as it was written, so a reader can see what was
> flagged and then read §7.8 for what was done about it.

1. **CLONE-MAP:2461** (M6 Lane 1 GAP-3/4/5) — the Lane 1 summary row claims "same names"
   for 20 legs but names none of them. Verifiable by hand; not by name. **Fix:** list the
   20 names.
2. **CLONE-MAP:2388, 2389** (M6 L0-c — sticky queues, `### Parity`) — two deferred rows
   whose "ours" cell is `—`. The row at 2392 (`wft_poller.rs` timeout / shutdown /
   poll-error legs) has a *status* cell that is a prose note, not a `matched` / `different`
   / `deferred` verdict, so it is counted as **unlabeled** in the roll-up. **Fix:** give it
   a verdict.
3. **CLONE-MAP:3324** (M6 L0-j — event groups, `### Parity`) —
   `local_activity_marker_records_activation_index` is marked **different (not one of
   their names)**: a port-only test, correctly labelled. No fix needed; noted so the
   roll-up's "different" bucket is read correctly (it mixes "ported but diverges" with
   "ours-only").
   > **2027-01-01 (the counterpart-harvest lane) — the "port-only" reading was a FALSE
   > absence.** Upstream's leg for this scenario exists:
   > `crates/sdk-core/src/worker/workflow/managed_run.rs::each_local_activity_marker_records_its_position`
   > @3275 (the assert @3345-3353 pins each marker's `(seq, activation_index, activation_sub_index)`).
   > It **LANDED** — `packages/core/gap_la_marker_tests.blood:145`
   > `test "each_local_activity_marker_records_its_position"` (the leg by name) — so the upstream
   > counterpart is neither missing nor untracked. *(Corrected by audit #5, re-verified
   > 2027-01-02 at `13aecb6`: the "tracked as **deferred** at `CLONE-MAP.md:2622`" pointer was
   > stale — `:2622` no longer holds that row, and the leg landed.)* The row's `different` verdict still stands (the port's
   > leg pins the builder sink; upstream's pins the machine's behaviour — different assertion
   > levels), but the "port-only" framing is withdrawn and **the port-only category is empty**.

   > **2027-01-02 — the port-only question is now the OPEN RULE, and this row is the one
   > that still needs it.** The lane-owner appendix pass found that the other port-only
   > candidate — stage 3 fake-sdk row 26, the live parent/child chain — turned out **not**
   > to be port-only: the upstream leg is `child_workflows.rs::child_workflow_happy_path`
   > @88, and the row now carries a `different` verdict (the assertions differ in kind).
   > **So the category has exactly ONE member left: this row.** The question the
   > appendix pass could not settle is the rule itself:
   >
   > **should a port-only surface row carry a verdict at all?** Either a port-only row
   > carries `matched` against the **upstream surface** it ports (not a test), or it is
   > **excluded** from the parity count. Until a lane owner rules, the row keeps its
   > `different (not one of their names)` label — which is *accurate* under either rule
   > (it is not `matched`, and it is not `deferred`), so **nothing is broken while the
   > question is open**. But the rule must be written down before another row needs it.
   >
   > **2027-01-01 (the counterpart-harvest lane) — this row is NOT port-only; the
   > "port-only" label rested on a FALSE absence.** Searching upstream by the **scenario**
   > ("a local activity marker records the position it was delivered in") finds the leg:
   > `crates/sdk-core/src/worker/workflow/managed_run.rs::each_local_activity_marker_records_its_position`
   > @3275, which asserts each marker's `(seq, activation_index, activation_sub_index)` —
   > the assert @3345-3353 pins
   > `[(1, Some(2), Some(0)), (2, Some(1), Some(0)), (3, Some(1), Some(1)), (4, Some(2), Some(1))]`.
   > That upstream leg **LANDED** — `packages/core/gap_la_marker_tests.blood:145`
   > `test "each_local_activity_marker_records_its_position"` (the leg by name) — so the upstream
   > counterpart is neither missing nor untracked. *(Corrected by audit #5, re-verified
   > 2027-01-02 at `13aecb6`: the "already **tracked as deferred** at `CLONE-MAP.md:2622` (the
   > L0-i table)" pointer was stale — `:2622` no longer holds that row, and the leg landed.)*
   >
   > **Consequence for the open rule: the port-only category is EMPTY again.** The
   > port's leg pins the **builder sink** (`add_local_activity_marker_at`), where upstream's
   > pins the **machine's behaviour** — different assertion levels, so `different` is still
   > right — but the two are the same SCENARIO, and the port's leg is the substrate the
   > upstream leg needs. **A rule is still needed before another row needs it**, but it is
   > no longer blocked on this row: the category has no members.
   >
   > **Also corrected:** the L0-i deferred rows' stated blocker ("the marker's
   > `activation_index` … is `.None`") was **stale** — L0-j shipped that sink itself. The
   > remaining blocker is the **branching responder** (upstream's `respond` closure matches
   > on the activation's job names; the port's `RdReplayMode::Respond { on_first }` is a fixed
   > three-variant enum). See the 2027-01-01 entries in `docs/CLONE-MAP.md` (the L0-j
   > Divergences and the L0-i deferred table).
4. **CLONE-MAP:3442 and :3443** (M6 Lane 5c — the client-side integ legs, live) — the same
   upstream test (`client_tests.rs::non_retryable_errors`) appears twice, the second
   labelled "(the control)". Two distinct legs, so both count — but the two rows share an
   upstream name and differ only by the trailing qualifier, which is why the roll-up keys
   on *(name, leg)*.
5. **§3.1 of this document** still says the client port implements *"12 hand-written
   `Client.*` wrappers"* and *"12 / 241 RPCs (5.0 %)"*. The refresh's count is **28 / 241
   (11.6 %)**. **The §3 narrative was not re-verified item by item** — the refresh fixes the
   numbers in §0 and §5; §1-§4 and §6 remain the 2026-12-31 reading and may carry other
   stale claims of the same kind. *(§3.1's own table was corrected on 2027-01-01 at
   `bb24de2` — 28 ported RPCs, 11.6 % overall / 22.8 % of `WorkflowService`; see the note
   under the table. The §1–§4 narrative itself is still the 2026-12-31 reading.)*
   *(The "28" in this item is the **2027-01-02** refresh's figure, recorded as history.
   The **current** figure is **37 / 241 (15.4 %)** — **30.1 %** of `WorkflowService`'s 123
   *declarations*, and **28 / 28** of the proxier `WorkflowService::` sites, not a reachable surface (any call site is 54) —
   verified on 2027-01-01 at `feat/client-rpc-surface`; see §0.2's RPC surface table and
   §0.5's ledger.)*
6. **§4 R2** says `WorkflowExecutionDescription` is *"4/17 of theirs, with no log entry"*.
   The refresh's census shows our `WorkflowExecutionDescription` is present (it is among the
   70 ported client types), but the 13-accessor question is a *shape* question the
   type-level metric cannot answer. **Unverified by this pass.**

### 7.7 The M7 bookkeeping pass (2027-01-01, `main` @ `51d0245`)

A docs-only pass that closed the five inconsistencies the parity roll-up flagged.
**Nothing in §0–§7.6 was rewritten**; this subsection records what the pass did, so
a reader of the older sections knows what has since been settled. The full detail
lives in [COUNTS.md](COUNTS.md), which is the parity roll-up's home.

| # | flagged inconsistency | resolution |
|---|---|---|
| 1 | Lane 1 (PR #31) has no parity table | **Reconstructed** on 2027-01-01 from the merge's own six commits + the CLONE-MAP sections the lane's work landed in. 40 rows over 38 upstream tests: 38 matched, 2 different, 0 deferred. Marked `RECONSTRUCTED` and counted on its own line so it never contaminates the contemporaneous total |
| 2 | 73 unmarked parity rows | **All 73 now carry a `status` cell** in the CLONE-MAP: 59 matched, 13 different, 1 deferred. Categorized by *why* they were unmarked (2 tables had no status column; 7 had a prose `notes` column). The rows whose marking rests on an inference are listed in a COUNTS.md appendix asking the lane owner |
| 3 | plan says ~378, the column sums to 386 | **Explained.** 386 is the §5 table's column sum; 378 is what the total cell says. The 8-test gap is **lane 4** (table `~54` vs the subsection's `~46`, where 46 excludes the `worker/mod.rs` 8). It was internal to the plan's original commit `d106654` — not double-counting, not sprint drift |
| 4 | PR #16 closed-not-merged | **Verified** via `gh`: `state: CLOSED`, `mergedAt: null`, closed `2027-01-01T02:36:30Z`. The same title was re-submitted as **#17** and merged 51 s later, so #16's work IS in the tree. 71 PRs, 70 merged. The root README carries no PR count |
| 5 | stage 2c "841 offline" vs 891 declarations | **Explained.** 841 is `dc870e1`'s **declaration count** (before the proof legs), not a pass count; the sentence paired it with `22f5733`'s skip count (42). At `22f5733`: 891 declared = 891 executed = 849 passed + 42 skipped. `blood test --list` at HEAD: 924 listed = 924 executed = 880 passed + 44 skipped |

**Items 1 and 2 also close the §7.5 question.** §7.5 said "no parity row claims a
test that never landed" — one unmatched row (the Lane 1 grouping row) was flagged
as unverifiable by name. The reconstructed Lane 1 table now names all 38 legs, so
the grouping row is resolved by the table that replaces it. **§7.5's other counts
(246 checked / 245 resolved) are NOT recomputed** — that is a separate mechanical
pass over the status tables, and this pass did not re-run it.

**Still open after this pass** (unchanged, and listed so nothing looks closed that
isn't): §7.6 item 1 (the 20 `SkipOutstanding` names), §7.6 item 2 (the L0-c
`wft_poller.rs` prose cell), §7.6 items 5 and 6 (the §1–§4 narrative and the
`WorkflowExecutionDescription` shape question), and the COUNTS.md appendix's
lane-owner list.

**All four of those §7.6 items were closed on 2027-01-01** by the M7 submission-prep
pass — see §7.8. The COUNTS.md appendix's lane-owner list is still open: it asks
lane owners to confirm the rows whose status rests on an inference, and that is
their call, not a mechanical recomputation.

---

### 7.8 The M7 submission-prep pass (2027-01-01, branch `feat/m7-verify`)

§7.7 closed five inconsistencies the parity roll-up flagged. This pass closes the
**four §7.6 items that were still open** — items 1, 2, 5 and 6 — plus one that
§7.7 did not list: the README's quickstart was not runnable (see the last row).

Items 3 and 4 of §7.6 were already settled (they are "no fix needed" notes, and
the "(name, leg)" keying the roll-up uses). **Item 3 is the only §7.6 item left
open** — it never needed a fix.

| # | §7.6 item | resolution |
|---|---|---|
| 1 | the 20 `SkipOutstanding` names | **RESOLVED** — the 20 names are listed below, and the CLONE-MAP's summary row now names them |
| 2 | the L0-c `wft_poller.rs` prose cell | **RESOLVED** — the cell now carries a verdict (`different`), and the CLONE-MAP says which two port tests cover the legs |
| 5 | the §3.1 "12 wrappers / 12 of 241 RPCs" | **RESOLVED** — the numbers are recomputed against the tree (§3.1 is edited); the recomputation is below |
| 6 | the `WorkflowExecutionDescription` shape question | **RESOLVED** — the 13 accessors ARE present; §3.1's cell is edited and the "no log entry" claim is closed |
| — | the README's quickstart | **RESOLVED** — `blood build` was broken (a `blood build` failure, fixed in `e8af8c8`); the README's counts were stale and its quickstart pointed at no runnable program. Both are fixed and every command in the README was run |

#### Item 1 — the 20 `SkipOutstanding` names

`SkipOutstanding` is a **port-invented** marker, not an upstream identifier: upstream's
sdk-rust @ `5aee6c9` has no such name anywhere (`grep -rni skipoutstanding` over the
reference checkout returns nothing). It was the port's own way of saying "skip the
closing 'no outstanding workflow tasks' assertion" for the tests whose histories end in
a terminal event — their `complete_wft`'s `saw_final` branch (workflow_stream.rs:549)
was not ported, so the port's engine left the task outstanding where upstream cleared
it.

**GAP-5** (`957fd90`) ported `saw_final` and removed the marker, flipping the 20 call
sites to the plain driver. The names are recoverable from that commit's diff:

```sh
git show 957fd90 -- packages/core/core_tests_workflow_tasks.blood \
                  packages/core/core_tests_workflow_cancels.blood \
  | awk '/^@@/{ctx=$0} /SkipOutstanding/{print ctx}' \
  | grep -o 'test "[a-z_0-9]*"' | sed 's/test "//;s/"//' | uniq
```

(That yields exactly 20 names; `git show 957fd90` is the authoritative source. The
two `core_tests_*.blood` files were renamed on 2027-01-01 — see the note below — so
the paths in the command are now `core_workflow_tasks_tests.blood` and
`core_workflow_cancels_tests.blood`.)

The 20 names:

1. `wt_timer_then_cancel_req`
2. `wt_timer_then_cancel_req_replay`
3. `wt_timer_then_cancel_req_then_timer_then_cancelled`
4. `wt_signal_activation_has_origining_event_id`
5. `wt_scheduled_activity_cancellation_try_cancel`
6. `wt_scheduled_activity_cancellation_abandon`
7. `wt_started_activity_cancellation_abandon`
8. `wt_scheduled_activity_timeout`
9. `wt_started_activity_timeout`
10. `wt_cancelled_activity_timeout`
11. `wt_scheduled_activity_cancellation_try_cancel_task_canceled`
12. `wt_started_activity_cancellation_try_cancel_task_canceled`
13. `wt_scheduled_activity_cancellation_wait_for_cancellation`
14. `wt_started_activity_cancellation_wait_for_cancellation`
15. `wt_abandoned_activity_ignores_late_events`
16. `wt_activity_not_canceled_when_also_completed_repro`
17. `wt_activity_not_canceled_on_replay_repro`
18. `wt_tries_cancel_of_completed_activity`
19. `wt_wft_timeout_repro`
20. `wt_completions_carry_workflow_resource_id`

All 20 are present in the tree today (verified by `grep -c 'test "<name>"'` against
the two files). They are the "activity/timer-cancel + timeout + repro families" the
summary row names — so the row's "same names" claim is now checkable by name.

**A note on the file names.** Two of the files named in the command above were
renamed on 2027-01-01 by the M7 submission-prep pass: `core_tests_activity_tasks.blood`
→ `core_activity_tasks_tests.blood`, `core_tests_queries.blood` →
`core_queries_tests.blood`, `core_tests_updates.blood` →
`core_updates_tests.blood`, `core_tests_workflow_tasks_ledger.blood` →
`core_workflow_tasks_ledger_tests.blood`. Blood excludes a `*_tests.blood` file from a
build, and those four were named `core_tests_*.blood` — which does **not** match
`*_tests.blood` — so they were built, and their `test` blocks referenced helpers
defined in real `*_tests.blood` files. That made `blood build` fail outright (27
`unbound_name` rejections). The rename is a pure file move; no test body changed.
The other seven `core_tests_*.blood` files do not break the build and were left alone.

#### Item 2 — the L0-c `wft_poller.rs` prose cell

The row's status cell was a prose note ("not sticky-specific; the existing poller
tests cover the same stream behavior"), which is why the roll-up counted it as
**unlabeled**. It now carries the verdict **different**, with the evidence:

The upstream legs are `crates/sdk-core/src/worker/workflow/wft_poller.rs`'s
`poll_timeouts_do_not_produce_responses`, `poller_returning_none_terminates_wft_stream`
and `poll_errors_do_produce_responses` — all three drive upstream's `new_wft_poller`
**stream wrapper**. The port has no such wrapper: its poller is a task feeding a
`std.sync.Sink` channel (`packages/core/pollers.blood`'s `run_workflow_task_poller` /
`wft_poll_step`), so there is no `Stream::next()` to assert on.

The **behaviors** are ported, in `wft_poll_step` (`packages/core/pollers.blood`):

| upstream leg | the port's behavior | the port's test |
|---|---|---|
| `poller_returning_none_terminates_wft_stream` | a poll that returns `.None` (shutdown) sets `forward: false` → the stream ends | `parked empty buffer poll returns promptly when the sink closes` (`pollers_tests.blood`) |
| `poll_timeouts_do_not_produce_responses` | an empty response after shutdown is not forwarded (`empty_after_shutdown`) | `empty_response_after_shutdown_terminates_stream` (`pollers_tests.blood`) |
| `poll_errors_do_produce_responses` | a poll that returns `.Some(.Err(f))` IS forwarded | `parked buffer poll keeps a task when shutdown closes the sink` (`pollers_tests.blood`) |

So the verdict is **different**: the behaviors are covered by named port tests, but the
upstream legs' own `new_wft_poller` shape is not ported, and there is no same-named
test. The CLONE-MAP's cell now says so.

#### Item 5 — the §3.1 numbers

§3.1 said *"12 hand-written `Client.*` wrappers"* and *"12 / 241 RPCs (5.0 %)"*. Both
were stale. Recomputed against the tree on 2027-01-01:

```sh
# the ported RPCs (the `rpc:` field each wrapper names)
git grep -h -o 'rpc: "[A-Za-z0-9]\+"' -- 'packages/client/*.blood' ':!*_tests.blood' | sort -u | wc -l
#   -> 28

# the upstream RPC total — DECLARATIONS, not lines containing "rpc "
grep -rE '^\s*rpc ' packages/protos/protos --include=service.proto | wc -l
#   -> 239   (workflowservice 123, cloudservice 95, operatorservice 15, testservice 6)
#   + the 2 HealthService RPCs  ->  241

# the WorkflowService share
grep -cE '^\s*rpc ' packages/protos/protos/api_upstream/temporal/api/workflowservice/v1/service.proto
#   -> 123
```

So the numbers are **28 ported RPCs** (not 12, and not 27), out of **241** across the
five services, and **28 of 123** WorkflowService RPCs (22.8 %). §3.1's cell is edited to
carry these.

*(The **28** here is the **2027-01-01** figure, recorded as history. The current figure is
**37 / 241 (15.4 %)**, **37 of 123** WorkflowService *declarations* (**30.1 %**), and
**28 / 28** of the proxier-style `WorkflowService::` sites — verified on 2027-01-01 at
`feat/client-rpc-surface`. That 28 is not the reachable surface: tonic-style call sites
in the same trees bring the any-call-site tier to **54** (2027-01-02, `feat/live-load`).
The `git grep` command, re-run, prints `37`.)*

**Three traps worth recording.** (a) The `git grep` above must use `\+` or `*`, not
`+`: git's default is a *basic* regex, where `+` is a literal. The pattern
`'rpc: "[A-Za-z0-9]+"'` matches nothing and returns **0** — the README quoted that
broken form's output, which is how the drift survived. (b) The `Client.*` **function**
count is 47, not 28: many are accessors (`Client.namespace`, `Client.identity`,
`Client.options`, `Client.connection`) or convenience wrappers over the same RPC
(`Client.start_workflow` / `Client.start_workflow_execution`,
`Client.list_workflow_executions` / `Client.list_workflow_executions_raw`). The
`rpc:`-named count (28) is the one that measures ported RPCs. (c) **The `grep -c "rpc "`
form over-counts.** `grep -c` counts *lines*, and
`packages/protos/protos/testsrv_upstream/temporal/api/testservice/v1/service.proto` has
**4 comment lines** that contain the text `"rpc "` (lines 58, 79, 80, 81) — so it reports
**10** where the file declares **6** RPCs. Summing that form gives **243**, not 241. The
**241** is right: 239 real declarations (123 + 95 + 15 + 6) plus 2 `HealthService` RPCs.
(Re-derived 2027-01-01 at `bb24de2`; the earlier text here said "243 … not 241 — the
proto sum is 243", which pointed the correction the wrong way.)

#### Item 6 — the `WorkflowExecutionDescription` shape question

§4 R2 said the type is *"4/17 of theirs, with no log entry"*. The 13-accessor question
is now answerable from the tree — **they are present**. §3.1's cell already carries
the correction in parentheses; this pass rewrites it as the cell's own status (rather
than a parenthetical), and closes R2's "no log entry" claim by pointing at the
CLONE-MAP entries that do log the shape.

#### The README's quickstart (not a §7.6 item)

§7.6's list is about the parity roll-up. The submission-prep pass found one more
thing that matters more than any of them: **`blood build` did not work.** The README's
quickstart says `blood build temporalio.examples.main -o ./hello-world-starter`; on
`main` @ `791a27f` that command produced **no binary** and printed 27
`unbound_name` rejections. The cause and the fix are in CLONE-MAP §"M7
submission-prep — `blood build` unblocked" (`e8af8c8`).

The README's counts were also stale (it quoted `ecfcc1b`'s 858 / 43 / 901; the tree
runs 962 / 45 / 1007, and 1002 pass live), and its `git grep` command was the broken
basic-regex form above. All three are fixed, and every command the README shows was
run end to end.

### 7.9 The coverage block is gated (2027-01-02)

§5.1's per-crate table is the canonical block `tools/api-audit-count.py --check`
requires verbatim. The wide table under it is history — extra snapshot columns, not a
second copy. `docs/SUBMISSION.md` and `docs/UPSTREAM-PR.md` quote the percentage in
prose and do not carry the block: `--self-test` mutates one occurrence, and a second
verbatim copy would survive that mutation. A tool whose self-test proves the method
and whose check is missing proves the method is sound and the docs are not. CI's
`api-audit` job runs both.

### 7.10 The 61 deferred names, re-audited (2027-01-02, `feat/name-audit`)

The name-audit re-measured this block at `7d885da` and it **held**: **254 / 452 = 56.2 %**.
Zero `LOGGED_RENAMES` entries were added — every candidate flip was rejected, so the
tool's missed lists did not move (client 44, of which 40 are ledger-`deferred` and 4 are
the standing `different` partials; common 21, all ledger-`deferred`). The canonical table
above is unchanged. The conversion rate, the 61, and the rejected flips are
[docs/LEDGER-AUDIT.md](LEDGER-AUDIT.md) §14. `SearchAttributeValue` is not a name-table
row; it was not touched.

---

## 8. Known limitations — 2027-01-01 · **re-checked 2027-01-01** at `f2c81bf`

Each line is one limitation and the CLONE-MAP section that records it. Nothing here is
marketing; every item is a real gap with a real reason.

> **The 2027-01-01 re-check.** Every limitation below was re-verified against the tree at
> `f2c81bf` — the envelope blocker (`http.H2Config.streaming()` still hardcodes
> `max_send_body = 4_259_840` in Blood 0.0.28), the Nexus absence (still no Nexus
> machine, no Nexus client, no Nexus RPC), the resource-based tuner (still no `sysinfo`),
> the sequential lang polls (still one poll task per queue), and the envconfig split
> (still split). **Nothing in this list was lifted between 2027-01-01 and 2027-01-01.**
> The one entry that moved is the *envconfig* one, which is noted below.

* **>4 MiB send envelope.** A payload above ~4 MiB cannot be sent: grpc 0.0.28 hardcodes
  `http.H2Config.streaming().max_send_body = 4_259_840`. This is an **upstream Blood gap**,
  not a port bug — the banked finding is in CLONE-MAP §"ENVELOPE BLOCKER (open)", and the
  leg that would prove it is pinned as `TODO(envelope)` in
  `packages/client/envelope_tests.blood`. **(Re-verified at `f2c81bf` on 2027-01-01 —
  still true; the CLONE-MAP's "Skip-reason sweep" (2027-01-01) re-checked the wording.)**
* **No Nexus.** The Nexus machinery is not ported: no `temporalio.common.nexus`, no
  `sdk::nexus`, no Nexus machine in the core, and the eight Nexus legs of upstream's
  `workers.rs` are deferred. CLONE-MAP: the `nexus` deferral entry and the L0-f / Lane 6
  references. **This is a *decision*, not an oversight** — CLONE-MAP §"Scope decision —
  Nexus is PHASED for the submission" (2027-01-01) with the sizing report in
  [NEXUS-SCOPE.md](NEXUS-SCOPE.md).
* **The resource-based tuner is deferred.** `tuner_holder_options_nexus_resource_based` is
  deferred and `resource_based_supplier_is_not_implemented` is the port's own negative test —
  Blood has no `sysinfo`, so there is no CPU/memory reading to drive the supplier. CLONE-MAP
  §M6 L0-d ("Resource-based verdict").
* **Sequential language polls.** The port polls the workflow task queue sequentially rather
  than concurrently — `fn` is not `Portable`, so the racing poll drops the loser's
  `Channel.recv`. This is measured, not assumed: `both_normal_and_sticky_pollers_poll_concurrently`
  is deferred on exactly this, and the port's poller is one task per queue. CLONE-MAP §M6 L0-c.
* **`envconfig` is deferred.** Upstream ships it as a **default** feature
  (`default = ["envconfig"]`), so this is a default-feature gap rather than an
  experimental one — the deferral should be read that way. CLONE-MAP: the `envconfig`
  entry (CLONE-MAP 69-70) and this document's §4 R9.

  > **2027-01-02 — the envconfig lane (#72) landed, and this limitation is now SPLIT.**
  > The **common** crate's `envconfig.rs` is **9/9 ported** (§5.1's per-file table,
  > verified at `ad0c057`) — so the *common* half of the deferral is closed. The
  > **client** crate's own `envconfig.rs` is still **0/4 deferred** (§5.1). Two things
  > are therefore still open, and neither is a type-count question:
  > **(a)** whether the port's envconfig is **always-on** the way upstream's
  > `default = ["envconfig"]` makes it (Blood has no Cargo-style feature flags, so the
  > analogue is "is it opt-in at runtime?"); **(b)** the client crate's 4 types.
  > This pass is docs-only and did not read the feature semantics, so the limitation
  > stands — **narrowed**, not lifted.
  >
  > **2027-01-01 — re-checked at `f2c81bf`: the split is unchanged, and the four
  > deferred client types are now NAMED.** The client's config *loader* is in the tree
  > (`packages/client/envconfig.blood`: `ClientConfig`, `ClientConfigProfile`,
  > `ClientConfigTLS`, `ClientConfigCodec`, `LoadClientConfigOptions`,
  > `load_client_config`, `load_client_config_profile`, and
  > `ClientOptions.load_from_config` / `load_from_config_with_env`) — so the *loader*
  > is ported. What is **still absent** is upstream's **extension** mechanism, whose
  > four public types the coverage metric names:
  > `ClientConfigEnv` · `ClientConfigExtension` · `ClientConfigExtensionRequest` ·
  > `ClientConfigExtensionError`. Those are the `ClientConfigExtension` **trait** and
  > the request/error types around it — the "a caller may supply their own config
  > source" seam. **Blood has no trait objects**, so this is a language-forced gap,
  > not an oversight. The limitation therefore stands as the *extension* seam, and
  > the *always-on* question (a) is still open — the port reads `TEMPORAL_CONFIG_FILE`
  > / `TEMPORAL_PROFILE` / `TEMPORAL_ADDRESS` / `TEMPORAL_NAMESPACE` /
  > `TEMPORAL_API_KEY` / the `TEMPORAL_TLS_*` family, and the examples still read
  > `TEMPORAL_ADDRESS` / `TEMPORAL_NAMESPACE` directly.
  >
  > **Command:** `rg -n "pub (struct|enum|trait)" packages/client/envconfig.blood` for
  > what is present; `python3 tools/api-audit-count.py --json | python3 -c "import json,sys;
  > print(json.load(sys.stdin)['coverage']['client']['missed'])"` for the four names
  > still absent.

---
