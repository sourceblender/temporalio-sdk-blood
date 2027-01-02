# Submission — a Blood port of `temporalio/sdk-rust`

**What this is.** An independent, faithful port of [temporalio/sdk-rust](https://github.com/temporalio/sdk-rust)
at **`5aee6c9`** (v1.4.0) into [Blood](https://github.com/anomalyco/blood) **0.0.28**. Same crate
boundaries, same public naming (`temporalio_*` → `temporalio.*`), same wire behavior. MIT
attribution is preserved per file ("Ported from temporalio/sdk-rust `<path>` @ `<commit>`");
the vendored `.proto` trees keep their own upstream licenses.

**This document's rule:** every number is either **mechanically reproducible** (the command
is given) or **points at a ledger section**. A *snapshot* says so and carries the SHA it
was verified at. Nothing here is marketing.

**State as of** `a397abc` (`main`, the tree this refresh ships with),
**2027-01-02**. **143 PRs opened, 142 merged** before this branch's own landing. #16 is
the one closed-unmerged PR.

*Re-measured 2027-01-02 at `a397abc`. The header previously read `946d8f9` / 136 PRs
opened / 135 merged, and before that `bd37437` / 124 PRs opened / 123 merged; **both were
stale** — the PR figures move with every landing. The current reading is **143 opened, 142
merged, 1 closed**, from `gh pr list --state all --limit 300 --json number,state`. The
headline test counts, the parity roll-up, the API-audit coverage and the PR figures in this
document were **re-measured by re-running the tool, not by editing the previous reading** —
see [docs/LEDGER-AUDIT.md](LEDGER-AUDIT.md) §11.10 ("measure at the merge, not at the
draft"). The walkthrough in §2 was **executed end-to-end in a fresh clone** by a reviewer
who had not seen the repo; the transcript is [`docs/VERIFY-LOG.md`](VERIFY-LOG.md).*

> **PR #105 (the multi-worker registry) landed while this document was being written,**
> so every number here is re-measured at the merged state — not at the state this branch
> was cut from. The registry is **multi-worker**: it ports their
> `slot_providers`/`all_workers` map as one registration-ordered `Vec<ClientWorkerEntry>`,
> the registration lifecycle (`Worker.register_on` … `finalize_shutdown`), the N-worker
> eager-start selection, and **18 of their `worker.rs` legs by name** + 5 lifecycle legs +
> a live two-workers-on-one-queue leg (CLONE-MAP §"Client worker registry — multi-worker",
> 2027-01-01). The single-worker reading this document previously carried is **gone**.
>
> **`worker_heartbeat_sticky_cache_miss` is fixed (PR #107).** It was a leg bug: the fake
> lang did not re-issue the timer on replay init. A two-run sample was not proof — the gate's
> tooling fix is what made the failure legible. 20/20 clean after the fix. See §5.

---

## 1. Evidence

### 1.1 The test suite

| | count | command |
|---|---:|---|
| offline passes | **1212** | `blood test` → `passed=1212` |
| offline skips | **100** | 99 live-gated legs + 1 `TODO(envelope)` leg |
| offline failures | **0** | every run, on every machine |
| declared | **1312** | `blood test --list` |
| live passes | **1303** | `TEMPORAL_LIVE=1 blood test` — a *clean* run; see §1.5 |
| live skips | **9** | 4 Rust-worker-gated + 4 deferred-heartbeat + 1 envelope |

*Re-measured 2027-01-02 at `946d8f9`, **in a fresh clone, by a reviewer who had not seen the
repo** — the transcript is [`docs/VERIFY-LOG.md`](VERIFY-LOG.md) §1. The table previously read
1181 offline passes / 99 skips / 1280 declared / 1271 live (the `8904f75` figures), and then
1193 / 99 / 1292 / 1283 (the `bd37437` reading); **both were stale**. The measurements now in the
table are `picked=1312 executed=1312 passed=1212 failed=0 skipped=100` offline and
`picked=1312 executed=1312 passed=1303 failed=0 skipped=9` live (cacheless), with
`tools/status.sh --check` matching the README's generated block both times. The live suite ran
against a dev server **a sibling lane was also using**; it still came back clean.
The 99 live-gated legs break down as 13 `temporalio.client.live` + 10 `temporalio.client.live integ` + 17 `temporalio.core.live` + 30 `temporalio.core.live integ` +
16 `temporalio.sdk.live` + 12 further `temporalio.core.*` legs (the 8 `core.worker_heartbeat*`
arms, `core.timer` 2, `core.docker` 2, `core.cache` 1).*

> **The two landings moved the counters differently, and the difference is the point.**
> **#120 (`cancel_during_timer` re-do) added ZERO tests and moved ZERO verdicts.** It
> re-implemented the leg so the run parks on the real `WorkflowContext.wait_condition` seam
> (their `CancelledWf`'s actual condition wait) and retired a fabricated 60 s-timer
> stand-in — the verdict stays `matched`, because the re-do makes the row *faithful*, not
> `different` — the re-do makes the row *faithful*, not `different`. **#121
> (`feat/core-seams`) added 1 test and moved 2 verdicts** — it restricted `[TMPRL1100]` to
> `Nondeterminism` only and swept the deferred leg rows (its own commit says *"The other 17
> counted deferrals still name a missing symbol. No new tests."*). A totals-only refresh would
> read both as "work landed"; the honest account says one was a fidelity rewrite with no
> counter movement and the other was a real test plus a ledger sweep. This is the same
> distinction §1.3's clause protects.

*(The `a37cff1` reading — 1180 offline / 98 skips / 1278 declared / 1269 live, with 97
live-gated legs — the `bc1b8b8` one before it — 1074 / 97 / 1171 / 1162, with 96 — the
`13aecb6` one before that — 1067 / 96 / 1163 / 1154, with 95 — and the `dc9b017` one before
that — 1039 / 93 / 1132 / 1123 — are the prior snapshots.)*

**The offline row is the reliable one.** The **client** live subset — the one CI's
`live-client` job runs — is stable too: `TEMPORAL_LIVE=1 blood test packages/client -k live`
→ **23 picked, 19 passed, 4 skipped, 0 failed**.

### 1.2 The enforced gates, and the bug each one was born from

Each gate is a CI job with its own required check name, and each exists because a specific
real defect reached `main` while that class of defect was unguarded.

| gate | protects against | born from |
|---|---|---|
| `blood check` · `blood test` · `blood lint` | type errors, behavioural regressions, lint drift | the standing gates. `blood lint`'s baseline is **3** intentional advice findings (two `bool_param_flag`, one `swappable_str_params`), kept for faithful upstream signatures |
| [`tools/build-examples.sh`](../tools/build-examples.sh) | **a tree that compiles under `check` but fails under `build`** | `main` @ `791a27f` shipped **27 `unbound_name` rejections**: Blood excludes a `*_tests.blood` file from a *build* but includes it in *check*, so a helper defined in a test file was out of the build's scope while its callers were in scope — and `check`/`test`/`lint` all passed on that broken tree. Fixed in `e8af8c8`. It also checks the executable **count**: a `blood build` that reports success while emitting nothing (a wrong target name silently builds the package's default entry) fails |
| [`tools/status.sh`](../tools/status.sh) | **README Status-block drift** | the block carried five numbers every landing invalidated; three lanes hand-refreshed it and the gatekeeper corrected it twice — once for an off-by-one from a loose `rg` pattern (the `covered_transition(` pattern also matches the `pub fn` *definition*), once for a half-updated block (the offline row updated, the live row left behind). `--check` measures and compares; `--self-test` breaks one number at a time and asserts the check *rejects* each. **Then #142: the gate itself was red for two merges because the offline measurement did not clear `TEMPORAL_LIVE`, so CI's `live-client` runner (which exports it) measured 1303/9 where the README's offline row says 1212/100 — the README was right and the gate was wrong.** The gate now measures the offline suite under `env -u TEMPORAL_LIVE`, and its self-test proves an exported `TEMPORAL_LIVE` cannot leak into the offline row |
| [`tools/count-parity.py`](../tools/count-parity.py) | **a stale parity roll-up** | PR #91 added tables and the roll-up stayed at 44/445 while the tree measured 46/467 — nothing failed for a full landing. `--check` measures the CLONE-MAP and fails when `docs/COUNTS.md`'s aggregate lines **or** its per-unit lines disagree, including when the unit sub-counts are wrong but their sum is right, and when a unit table with no `status` column is not acknowledged; `--self-test` proves the gate has teeth |
| [`tools/api-audit-count.py`](../tools/api-audit-count.py) | **method drift, and a coverage block the measurement has left behind** | the coverage percentage was recomputed by hand, so a regex or path change could silently restate it, and a landing that credited a name could move the total while the doc stayed at the old figure. `--self-test` measures the upstream tree at the **pinned** sdk-rust ref and asserts the figures are byte-for-byte PR #85's published ones; it also proves `--check` rejects a wrong total, a per-crate row moved without the total, a percentage that disagrees with its own ported/deferred fraction, and a doc left at the old figure after a ported name is added. `--check` compares `docs/API-AUDIT.md`'s canonical coverage block whole-string against the measurement — one home; the other docs quote derived prose, not a second copy. **Then #143: the job claimed it needed no toolchain while `--self-test` calls `blood map --sig`, so on a runner with no `blood` the job died in `FileNotFoundError` before either flag ran** — a gate that cannot start enforces nothing. The job now installs the pinned toolchain before either step |
| [`tools/doc-dates.py`](../tools/doc-dates.py) | **divergence stamps that run ahead of the commits they describe** | PR #130's sweep moved **220 date tokens on 197 lines**: every commit in this repo is dated `2026-12-31`…`2027-01-02`, yet docs/ carried stamps up to four days later — including one line stamped four days ahead of every commit in the history and "amended" one day before that stamp, an amendment dated before the thing it amends. Dated entries exist so a later session can tell a port bug from a chosen difference; stamps outside the history destroy the ordering that is their entire use. Its first real catch was the gatekeeper's own merge, not a lane's. `--check` prints the scope it scanned (`docs/**/*.md`, root `*.md`, and emitted strings in `tools/**/*.py`), how many markdown files it left outside that scope (`UNCHECKED`, not a clean result), and how many dates in `tools/**/*.py` it saw and did not emit (`NOT-EMITTED`, not a clean result). A printed report line is a doc in disguise — the markdown scan missed future stamps in `tools/*.py`, one of them a line a doc had been quoting — and a comment is not that route. The output says which is which.
| [`tools/machine-compare.py`](../tools/machine-compare.py) | **an undocumented machine-table divergence** | `docs/MACHINE-INV.md`'s "leg for leg" claim was hand-parsed, and the parser **under-counted upstream** (a non-greedy `.*?` stops at the first `)`, dropping every leg whose event carries a payload type). The comparison is now a tool with a paren-balanced scanner, and it found that the `ACTIVITY` table carries **4 port-only rows** the document never mentioned. **`--check` is the gate**: it fails when a table's verdict is not `exact` and the divergence is not documented in MACHINE-INV.md's §3 — so the 4 rows pass *because they are logged*, and an undocumented new row fails the build. `--self-test` proves it has teeth |
| [`tools/leg-inventory.py`](../tools/leg-inventory.py) | **a stale leg denominator** | PR #136 shipped the tool with a working `--check` and **no CI job**. Two landings later `docs/LEG-INVENTORY.md` still said 682 booked rows while the tree measured 709, and nothing went red. #139 wired `leg-inventory` as its own required check |
| [`tools/gate-inventory.py`](../tools/gate-inventory.py) | **a check that exists and is never run** | the same hole, one level up. #136's `--check` was decorative until a human noticed, and #131 had already found the documented gate list drifted from CI — six gates written down, seven jobs. `--check` fails when a `tools/*.{py,sh}` tool exposes `--check` or `--self-test` and no CI step runs that flag, when a usage block cannot be classified, or when CI names a tool that is not there. `--self-test` proves each of those red, and green when the step exists. The job runs the tool, so the inventory finds itself. Required check name: `gate-inventory (tools --check is a CI step)` |

*(`blood check`/`test`/`lint` are three steps of the `test` job; the other gates are their own jobs — `build`, `status`, `parity`, `doc-dates`, `api-audit`, `machine-compare`, `leg-inventory`, `gate-inventory`. **Nine ledger gates in all** — the `test` job's three standing steps plus the eight jobs above — each with its own required check name, so a failure reports as that gate failing, not as a confusing `test` failure. CI additionally runs `codegen-reproducible`, a `live-client` job and an `interop-rust` job, which are build and integration steps rather than ledger gates; with the `changes` filter and the `test` matrix's two OS rows, **`.github/workflows/ci.yml` declares 13 jobs and expands to 14 job instances**. `leg-inventory` is its own required check as of #139 — not a step in `parity`. `gate-inventory` is the meta-gate over the others, and it is the ninth.)*

*The nine-gate list above is **enumerated from `.github/workflows/ci.yml`, not from memory** — the count had drifted twice before the meta-gate landed (#131 found six gates written down while seven jobs existed). The job ids are `changes`, `test`, `build`, `status`, `parity`, `doc-dates`, `leg-inventory`, `api-audit`, `machine-compare`, `gate-inventory`, `codegen-reproducible`, `live-client`, `interop-rust`; the ledger gates among them are `test`, `build`, `status`, `parity`, `doc-dates`, `leg-inventory`, `api-audit`, `machine-compare`, `gate-inventory`. `tools/gate-inventory.py --check` is what keeps that second list honest — it fails when a `tools/*.{py,sh}` tool exposes `--check` or `--self-test` and no CI step runs that flag.*

### 1.3 The parity roll-up — two scopes, both measured, each split by unit

```
contemporaneous: 71 tables, 896 rows, 580 matched, 173 different, 142 deferred, 1 unclassified
inclusive: 72 tables, 936 rows, 618 matched, 175 different, 142 deferred, 1 unclassified
contemporaneous (legs): 68 tables, 770 rows, 522 matched, 166 different, 81 deferred, 1 unclassified
contemporaneous (names): 3 tables, 126 rows, 58 matched, 7 different, 61 deferred, 0 unclassified
contemporaneous (unclassified-unit): 0 tables, 0 rows, 0 matched, 0 different, 0 deferred, 0 unclassified
inclusive (legs): 69 tables, 810 rows, 560 matched, 168 different, 81 deferred, 1 unclassified
inclusive (names): 3 tables, 126 rows, 58 matched, 7 different, 61 deferred, 0 unclassified
inclusive (unclassified-unit): 0 tables, 0 rows, 0 matched, 0 different, 0 deferred, 0 unclassified
status-less unit tables (not counted): 19 (167 rows would be added)
```

`python3 tools/count-parity.py --totals`. The first two lines are the aggregate.
They are not a leg count: **142 deferred = 81 legs + 61 names**, and **936 rows =
810 leg rows + 126 name rows** (560 of the matched and 168 of the different are
legs; 58 matched are names). The names are **three** tables, CLONE-MAP §"The ledger
— every remaining name (21 of 89)" and §"The `temporalio-client` surface — the 105
unexamined names, ledgered" (both `| upstream name | status |`) — public API
type names (`CoreMeter`, `CustomMetricAttributes`, `Slot`, `StartWorkflowInput`, …),
not newly deferred tests. Every other counted status table is a leg table. The two scopes are
**not merged**: `contemporaneous` excludes the reconstructed Lane 1 table (its
40 rows are legs); `inclusive` adds it back. The 1 `unclassified` figure is a
verdict cell with no verdict word, reported **by name**, never dropped. A
header that matches neither unit pattern is listed as unclassified-unit and not
counted as legs; the current tree has none. The status-less line is unit tables
with no `status` column — 19 such tables, 167 rows, not in the
denominator; `tools/count-parity.py --totals` lists them by heading and header. `--check` requires that line. The multi-worker registry lane
(#105) added its 18-leg parity table, so both scopes moved.

*Re-measured 2027-01-02 at `946d8f9` (the verify-walkthrough lane's fresh-clone run). The block
above is `tools/count-parity.py --totals` verbatim at that commit, and `tools/count-parity.py
--check` passes against `docs/COUNTS.md`. The roll-up moved since the `feat/unbooked-legs`
reading — **63/641 → 70/835**, leg rows **620 → 709**, matched **502 → 606**, different
**109 → 120**, deferred legs **29 → 47** — by the `feat/leg-inventory` lane's bookings: the
**11 cluster rows** (external_storage, payload_limits, metrics, Nexus, streams,
search_attributes, the failure_converter residue, the workflow_context residue, the sdk driver
surface, the sdk remaining surfaces, the integ_tests residue) each book a **cluster** of
upstream legs and name their blocker. **Deferred NAMES fell 80 → 61** in the same move — the
name unit now spans **three** tables with **7** `different` rows, not two with none. The
`1,675 declared / 702 booked` leg-inventory denominator is the Qwen lanes'
(`docs/LEG-INVENTORY.md`); it is quoted as that document's canonical block and gated by
`tools/leg-inventory.py --check`, the **eighth** ledger gate (PR #139; `gate-inventory` is the
ninth).

**The leg denominator is measured: 1,675 declared, 702 booked, 102 inapplicable, 16 duplicates,
855 genuinely unlanded.** `tools/leg-inventory.py` joins every declared upstream test fn
(**1,675** — the standing rg pattern's dead `#rstest` alternative had been silently excluding
all 241 rstest families) against the ledger's booked rows and classifies the residue into five
buckets (docs/LEG-INVENTORY.md carries the canonical block; `--check` gates it). Of the 702
booked, **229 are §115-search false absences** — landed-but-unbooked — booked by the inventory
itself (160, a **13.6 %** rate over the **pre-inventory** 1,174-fn residue) and by the scenario
adjudication that followed it (69 more, at a **34.9 %** full-landing conversion in the ≥70 %
word-overlap band that fell to **0 %** in the 50–70 % band; see docs/LEG-INVENTORY.md). Every
one is a booking, not a landing. The combined false-absence rate is **229 of the 1,134-fn
residue = 20.2 %** — the ledger's absence claims were wrong about 1 time in 5. The **68 deferred
legs are the known-unlanded BOOKED set** — each naming its blocking symbol — but they were never
the whole LEG set: the 855 residue is **68 booked-as-deferred + 786 with no port test of that
name + 1 §115 false-name-hit ruling**, and 102 + 16 of the declared fns are inapplicable or
gated rather than open work.
Before 2027-01-02 the roll-up read **17 deferred leg rows** while **21 upstream legs named as
blocked or unportable in the non-counted blocker tables appeared in NO counted row** — the
headline was accurate about what it measured and **smaller than the honest denominator**, in the
flattering direction, which is the one a reviewer checks. Those 21 are now booked: **10 of them
were already carried by the port under another name** (a booking, not a landing — no test was
added) and **12 are genuinely unlanded**, each naming its blocking symbol.
**A denominator is only honest if the search for its own omissions is MECHANICAL** — PR #127's
report of the status-less tables is what made the 21 discoverable, which is the argument for
**reporting** rather than silently recounting. The status-less exception line does not move: a
blocker inventory is not a parity table, so the fix was a **booking**, not a recount.

> **The adjudication finding — why 855 is an UPPER BOUND, and why the next slice needs a
> different method.** The 855 above is the number the tool measures, and it is the number the
> gate enforces; it is **not** a claim that 855 fns are open work. `tools/leg-inventory.py`
> bands every unlanded fn by its best **word overlap** against the port's test names, and the
> scenario adjudication (`feat/leg-adjudication`) **tested those bands** by ruling each fn on
> **both** sides — the upstream test body in the read-only sdk-rust and the port's test. The
> measured conversion rates, quoted from `python3 tools/leg-inventory.py --json`:
>
> | band | adjudicated | matched | different | partial | not-landed | **full-landing** | booked |
> |---|---:|---:|---:|---:|---:|---:|---:|
> | ≥70 % TOP | 83 | 12 | 17 | 25 | 29 | **34.9 %** | 65.1 % |
> | 50–70 % (28-fn sample) | 28 | 0 | 0 | 13 | 15 | **0 %** | 46.4 % |
>
> "full-landing" = (matched + different) / adjudicated. **The ≥70 % band converted 34.9 %; the
> 50–70 % band converted 0 %** — and not one of its 28 adjudicated fns was even partially
> landed: 13 partials, 15 not-landed, **zero** landed. The reason is named in the ledger: in
> **11 of the 13** mid-band partials, the carrying test cites a **different** upstream oracle.
> **The overlap found the NEIGHBOUR, not the leg.** Below ~70 % the shared vocabulary is no
> longer evidence about the shared subject.
>
> **Two consequences, and the second is the uncomfortable one.** (1) The tool's post-booking
> bands are **≥70 % TOP 29 · 50–70 % 209 · 34–50 % 173 · <34 % 444**, of which **238 of the
> 855** carry a ≥50 % candidate — so **111 of those 238 fns have been adjudicated** and **127
> have not**. (2) **Because the mid band is un-adjudicated and its heuristic converts at 0 %,
> G = 855 remains an UPPER bound on the unlanded set, not a floor** — the 34.9 % TOP-band
> conversion is what makes the number *smaller*, and the 0 % mid-band conversion is what says
> it cannot yet be called *honest*. **The next slice needs a different method** — reading the
> upstream test's oracle against the port's, side by side — not more of the same overlap
> heuristic. Banked in [docs/LEDGER-AUDIT.md](LEDGER-AUDIT.md) §11.21.

*Re-measured 2027-01-02 at `bd37437`. The previous reading was `8904f75`: inclusive
61 tables / 632 rows / 489 matched / 103 different / 38 deferred, leg unit 60 / 611 /
17 deferred. Since then, and only these moves: **#122** added one parity table of **8**
leg rows (5 matched, 3 different) — 61/632 → 62/640, leg rows 611 → 619, matched
489 → 494, different 103 → 106. **#123** moved nothing. **#124** moved **0 rows** —
the five new tests include `build_id_set_properly_on_query_on_first_task`, which lived
only in a blocker inventory the roll-up does not count, so the headline did not move;
`deployment_version_correct_in_wf_info` stayed deferred, its blocker restated as the
server not writing the build id (the strategy itself landed). **This lane** booked that
invisible leg as one counted row, `different — the layer/mocks`: 62/640 → **63/641**,
leg rows 619 → **620**, different 106 → **107**. Deferred legs stay **17**. Names stay
**21**. No test was added. The `8904f75` note below is the prior snapshot, not the
current split.*

*Re-measured 2027-01-02 at `feat/unbooked-legs`: the roll-up moved **63/641 → 66/768**,
leg rows **620 → 642**, matched **494 → 502**, different **107 → 109**, deferred legs
**17 → 29**. **Two new tables, 22 rows: 10 `matched` / `different` (bookings for behavior
the port already carries) + 12 `deferred`.** Names stay **126** (both new tables are in the
leg unit). Deferred NAMES stay **80**. No test was added — the offline suite is unchanged
at **1193**. The status-less exception line does not move (19 tables / 167 rows): the fix
was a **booking**, not a recount.*

*The `8904f75` reading, kept: previous to it was `a37cff1`: 100 different / 40 deferred
(contemporaneous) and 102 / 40 (inclusive). **`deferred` fell 19 → 17 and `different` rose
100 → 101 (contemporaneous) and 102 → 103 (inclusive) — and that is reclassification, not
new work.** #121 moved **two** rows: `both_normal_and_sticky_pollers_poll_concurrently`
**already existed as `different`** (a stale deferral that named a gap the tree did not have
— *dissolved*, per its own commit), and `fail_legacy_query` became **matched**. A third row,
`deployment_version_correct_in_wf_info`, stayed **deferred** — its blocker at that commit
was restated as `WorkerVersioningStrategy.WorkerDeploymentBased`. **#120 moved nothing at
all.** Read that fall in `deferred` as "two ledgers were re-read and restated", not as
"two porting gaps closed".*

*PR #117, at the `8904f75` re-measurement, added the name ledger. It did not move
the leg counts of that commit — 59 / 571 and 60 / 611 were that commit's **leg**
lines, not today's. The aggregate moved by exactly that table: +1 table, +21 rows,
+21 deferred, all names. `docs/COUNTS.md` carries the same lines the tool prints,
including the zero unclassified-unit lines and the status-less exception line.*

*(The `13aecb6` reading — 92 / 29 and 94 / 29 deferred — and the one before it — 87 / 34
and 89 / 34 — are the prior snapshots.)*

### 1.4 The machine inventory

**15 of upstream's 16 live workflow state machines**, **173 coverage rows**, and **14 of the
15 tables match upstream leg for leg, in both directions** — no upstream leg missing, no
row of ours extra. The comparison is mechanical: each upstream `fsm!` leg's
`(from_state, event, to_state)` triple is compared against every `covered_transition(...)`
row after normalising the event name (upstream carries a payload type and a handler; the
port carries the bare name). `python3 tools/machine-compare.py` re-derives every verdict;
`docs/MACHINE-INV.md` §4a–§4d give the method and the reproduction commands.

**The 15th table (`ACTIVITY`) has 4 port-only rows** — a deliberate, dated divergence, not
an error: upstream's `(ScheduleCommandCreated, .Cancel)` *collapses*, while the port's
immediate-cancel behaviour needs the activity to run and be cancelled with its own
details, so the port emits the `RequestCancelActivityTask` with a predicted event id and
absorbs the same completion's schedule command and the confirmation event. Logged in the
CLONE-MAP §"The cancel lang surface — integ-sweep finding (4) closed" (2027-01-02) and
marked `PORT DIVERGENCE` in the source.

The one live upstream machine we do not have is `NexusOperationMachine` (43 upstream legs)
— **deferred by decision**, not overlooked (§3.3). Upstream's 17th file,
`cancel_nexus_op_state_machine.rs`, is **commented out of upstream's own build** — a machine
upstream has *written and parked*, not one it ships. Upstream's live leg count is **169**
(214 written, minus the 43 Nexus legs and the 2 parked ones).

```sh
python3 tools/machine-compare.py           # the per-table verdicts
rg -c 'pub const [A-Z_]+_TRANSITIONS' packages/core/machines.blood   # -> 15
rg -c '^\s+covered_transition\(' packages/core/machines.blood        # -> 173
```

The *looser* pattern `covered_transition\(` reports **174** because it also matches the
`pub fn covered_transition` **definition** — the trap the README documents. The per-table
breakdown is in `docs/MACHINE-INV.md` §4b.

### 1.5 Interop with Temporal's own Rust SDK

**CI runs the real sdk-rust `hello-world-worker` against the Blood client.** The
`interop-rust` job checks out `temporalio/sdk-rust` at the pinned ref `5aee6c9…`, builds
`cargo build --release --features examples --example hello-world-worker`, starts it, then
(1) runs `blood test packages/client -k live` against it — **failing the job if any test
skips**, because in that job nothing should; (2) runs the Blood starter against the Rust
worker and asserts the exact output line `Workflow result: Hello, Temporal!`.

The recorded run is
[`parity/interop/2026-12-31-rust-worker.md`](../parity/interop/2026-12-31-rust-worker.md):

| | |
|---|---|
| Blood `start_workflow` → Rust worker picks it up | pass (`workflow_type=HelloWorldWorkflow`, `task_queue=hello-world`) |
| Blood `get_result` → `"Hello, Temporal!"` | **pass in 32 ms**, one long poll (CLONE-MAP §"M6 Lane 8 stage 7" → "Proof", 2027-01-01; the recorded transcript shows the same run at **36 ms**) |
| Blood start payload decoded by the Rust data converter | pass (`start input decoded=Temporal`) |
| 8 concurrent `get_result` long polls on one channel pool | 8 channels opened, all results correct |
| two *parked* long polls, concurrent vs sequential | 3002 ms vs 6003 ms → real overlap |
| the full history | 11 events — two workflow tasks and one activity, `history_length=11` |

**The live feature matrix** (5 legs, `packages/core/live_feature_matrix_tests.blood`) — one
real-server leg per landed capability, each asserting through the recorded **history**
rather than a list/status enum. All 5 are **matched** against their upstream oracle:

| leg | upstream oracle |
|---|---|
| child workflow — a parent starts a child, the child completes, the parent resolves | `integ_tests/workflow_tests/child_workflows.rs` + `core_tests/child_workflows.rs` |
| external signal to a child — the parent's signal reaches the child's history | `integ_tests/workflow_tests/signals.rs::sends_signal_to_other_wf` |
| external cancel of a child — the parent's cancel reaches the child's history | `integ_tests/workflow_tests/cancel_external.rs::sends_cancel_to_other_wf` |
| timer chain — two timers across three workflow tasks, each fire advancing the history | `integ_tests/workflow_tests/timers.rs` |
| upsert-search-attributes — the patch machinery's upsert lands in the history | `integ_tests/workflow_tests/patches.rs::writes_change_markers` |

**The live suite's flakiness, stated rather than hidden.** `1303 live / 0 failed` is what a
**clean** run reports now, and `tools/status.sh --check` matched the README's measured
block. **Re-run independently on 2027-01-02 at `946d8f9`**: the cacheless full suite came back
`picked=1312 passed=1303 failed=0 skipped=9` in 28 s — against a dev server **a sibling lane
was also using** — and `tools/status.sh --check` matched the README's block at the same commit
([`docs/VERIFY-LOG.md`](VERIFY-LOG.md) §5). The four-run sample below was taken when that clean
figure was 1271. But four consecutive
`TEMPORAL_LIVE=1 blood test packages/core` runs on the same dev server gave **2 clean runs
and 2 runs with a failure**, and the failing leg was **different each time**
(`continue_as_new_multiple_concurrent`, `fail_wf_task`, `pause_and_unpause_schedule`, and
one 30 s timeout in a worker-heartbeat leg). A green run and a red run of *different* legs
was read as a resource ceiling: the dev server's `default` namespace admits **2400 RPC/s**
(`frontend.namespaceRPS` default; CLONE-MAP's rate-limit section banks the probe). That
ceiling is real. It is **not** what the 2027-01-02 full-suite experiment reproduced.

**Re-measured 2027-01-02 (cacheless `TEMPORAL_LIVE=1 blood test`, server restarted first —
it had 5032 running workflows).** Default `BLOOD_JOBS`: 3/3 clean, 21–22s, 1151 passed /
9 skipped. `BLOOD_JOBS=1`: 4/6 clean, 68–157s; the two failures were both
`worker_heartbeat_failure_metrics` timing out at 30s, which also fails in isolation
(~1/5). Zero `UnhandledCommand`, zero `namespace rate limit exceeded`. A jobs cap does
not remove the class and costs 3–7×. **The offline suite is unaffected.**

> **`worker_heartbeat_failure_metrics` is fixed (PR #116).** The experiment above is the
> *before* picture; the hang it found was a **port bug, not a flake** — `Worker.shutdown`'s
> permit wait never incremented its `spins` counter, so "don't totally hang" was an infinite
> 10 ms sleep whenever a poller still held a slot, and the test died at the runner timeout
> before the pollers could be joined. The fix increments `spins` and bounds the wait at
> `SHUTDOWN_PERMIT_WAIT_MS` (5 s) — a bound that is *upstream's*, not ours
> (`worker/mod.rs:1241-1244` wraps `all_done()` in a 5 s `tokio::time::timeout` under the
> very comment this port quotes). **Proof: 20/20 consecutive after the fix** against a
> baseline of 4–5/20 timeouts, plus the PR's four query legs 10× each. A reviewer running
> the live suite twice may still see a *different* leg fail — that is the 2400/s ceiling —
> but not this one.

**`worker_heartbeat_sticky_cache_miss` is fixed (PR #107)**, which is a different thing from
the order-sensitive flakiness above. It was a leg bug (the fake lang did not re-issue the
timer on replay init), not a port bug in the sticky-cache-miss refetch. A two-run sample was
not proof; the gate's tooling fix is what made that failure legible. 20/20 clean after the
fix. Named in §5.

### 1.6 The public-API audit

`python3 tools/api-audit-count.py` — the coverage figures are **measured**, and the method's
self-test still reproduces PR #85's published upstream figures exactly.

| | types | fns | consts | total |
|---|---:|---:|---:|---:|
| **their** public surface (sdk-rust `5aee6c9`, 4 crates) | 452 | 662 | 24 | 1138 |
| **our** `temporalio.client` | 136 | 495 | 18 | 649 |
| **our** `temporalio.common` | 87 | 289 | 17 | 393 |
| **our** `temporalio.core` *(out of scope upstream)* | 294 | 900 | 51 | 1245 |
| **our** `temporalio.sdk` | 51 | 80 | 6 | 137 |
| **our** `temporalio.workflow` *(out of scope upstream)* | 58 | 91 | 0 | 149 |

**Type-level coverage: 56.2 %** — 254 of their 452 public types have a counterpart
(`temporalio-client` 135/179 = 75.4 %, `temporalio-common` 68/89 = 76.4 %,
`temporalio-common-wasm` 25/99 = 25.3 %, `temporalio-sdk` 26/85 = 30.6 %). The 43-name
increase is **audited renaming, not new code** — see the note below.
**Ported RPCs: 42 of 241** (42 of 123 `WorkflowService` declarations). The other two
denominators are 28 proxier-style `WorkflowService::` sites (all ported; not "reachable" —
`PollWorkflowTaskQueue` is missing from that 28) and 54 any-call-site names in upstream
client+core source. Commands: [docs/API-AUDIT.md](docs/API-AUDIT.md).
The metric's **limits are stated in the audit** (`docs/API-AUDIT.md` §0.0) and summarised
in §5.

*Re-measured 2027-01-02 at `946d8f9` (the verify-walkthrough lane's fresh-clone run). The
figures above were read straight off `python3 tools/api-audit-count.py`; the coverage line
**moved 52.0 % → 56.2 % (235 → 254 of their 452)** since the `feat/logged-renames` reading, and
the **RPC count moved 37 → 42 of 123** — both because lanes landed after that reading. The
earlier readings are kept below as the dated snapshots they are.*

*Re-measured 2027-01-02 at `8904f75` (the upstream-PR lane's second cross-check). **The coverage
figure moved 30.3 % → 42.5 % (137 → 192 of their 452)** since the `bc1b8b8` reading, and the
move is real porting, not a measurement change: the `feat/common-surface` lane (#117)
classified all 89 of upstream's `temporalio-common` public names (68 ported, 21 deferred with
a counted reason) and ported the cheap majority in seven families — the metrics value types,
the metric instruments, the core-log consumers, the external-storage value types, the state-machine
error and transition-result types, the payload-visitor seam, and the worker-facing configuration
types. `temporalio-common` alone went **15.7 % → 76.4 %**; `temporalio-client` and
`temporalio-sdk` are unchanged. The `core` row grew 283 → 294 types. The RPC figures are
unchanged. **#120 and #121 did not move the coverage at all** — re-verified at `8904f75`:
still **42.5 %** (192 of 452), because neither landing added a *mapped* public type name. The
current figures come from `python3 tools/api-audit-count.py`, whose `--self-test` still
reproduces PR #85's published upstream figures exactly.*

*Re-measured 2027-01-02 at `feat/logged-renames`. **Coverage moved 42.5 % → 52.0 %
(192 → 235 of 452) with zero new code**, and the honest description of the move is
*bookkeeping that had to be audited first*: PR #125 found 46 of `temporalio-client`'s
105 apparent gaps were **false absences** — the type is ported under another name or
folded inline — and this lane re-tried each of the 46 as a refutation. **43 survive and
are logged; 3 are partial** and are booked as `different`, not `matched`, which is why
client is **117/179 = 65.4 %** and not the pre-audit 67.0 %. The three partials are named
with what's missing (`ListSchedulesStream` lazy-vs-eager, `PayloadLimitsClient`
validation breadth, `WorkflowUpdateWithStartOptions`'s four absent option fields). The
same audit **refuted 10 of the 14 "blocked on a Blood collection" labels** — bucket (b)
is 4, not 14 — so the client story is now "15 not expressible in Blood, 40 riding a standing
deferral, 4 a real std seam", not one vague container excuse. `tools/api-audit-count.py`
prints the **basis** of every credited name (identifier match vs logged rename, carrier
kind), and its `--self-test` proves the map and the ledger agree both ways and that
deleting one entry moves client 117 → 116.*

*(The `bc1b8b8` reading — client 113/392/18/**523**, common 31/167/15/**213**, core
283/896/51/**1230**, workflow 54/89/0/**143**, **30.3 %** coverage (137 of 452) — and the
`13aecb6` one before it — client 112/383/18/**513**, core 281/890/51/**1222**, workflow
54/86/0/**140**, **30.1 %** (136 of 452) — are the prior snapshots.)*

---

## 2. How to verify in 10 minutes

**Executed end-to-end on 2027-01-02 at `946d8f9`, in a fresh clone, by someone who had not seen
this repo before.** The full transcript — every command, every result, every wall-clock time, and
every step that failed as written — is [`docs/VERIFY-LOG.md`](VERIFY-LOG.md). Two of the steps below
**failed as first written**; both fixes are in the block. **The gate list has grown since that
run** (`api-audit-count.py --check`, `leg-inventory.py --check` and `gate-inventory.py --check`
landed after it), so the transcript's step list is shorter than the block below; the three
added commands are the same ones CI runs, and all nine gates are green at this commit.

```sh
git clone https://github.com/sourceblender/temporalio-sdk-blood.git
cd temporalio-sdk-blood

# 0. the toolchain. Blood 0.0.28 is pinned in workspace.blood, and `curl ... | sh`
#    installs the LATEST Blood -- which now REFUSES a checkout pinned below its
#    minimum allowed checkout pin ("pins Blood 0.0.28, which is older than the
#    minimum allowed checkout pin 0.0.30"). Use the repo's own script: it reads
#    the pin out of workspace.blood and installs THAT version from the matching
#    tag. Needs Clang 16+.
sh tools/ci-setup.sh blood
export PATH="$HOME/.blood/bin:$PATH"
blood --version          # -> blood 0.0.28

# 0b. the upstream reference checkout, for the two gates that measure UPSTREAM's
#     tree. READ-ONLY. CI checks out the same pinned ref; if yours is elsewhere,
#     point the tools at it (API_AUDIT_UPSTREAM_ROOT / --upstream-dir).
git clone https://github.com/temporalio/sdk-rust.git ~/Projects/sdk-rust
git -C ~/Projects/sdk-rust checkout 5aee6c924f036acff448acb07422745c7e348a95

# 1. the offline suite — ~35s, no server needed
blood test
#    -> picked=1312 executed=1312 passed=1212 failed=0 skipped=100

# 2. the gates that need no server
blood check
blood lint                                    # -> 3 intentional advice findings
sh tools/build-examples.sh                    # -> 6/6 build targets
python3 tools/count-parity.py --check         # -> the parity roll-up is current
python3 tools/count-parity.py --self-test     # -> the gate above has teeth
python3 tools/api-audit-count.py --check      # -> docs/API-AUDIT.md's coverage block is current
python3 tools/api-audit-count.py --self-test  # -> the API-audit method did not drift
python3 tools/machine-compare.py --check      # -> every machine-table divergence is documented
python3 tools/machine-compare.py --self-test  # -> the gate above has teeth
sh tools/status.sh --check                    # -> the README's Status block is current
python3 tools/doc-dates.py --check            # -> no doc date outside [2026-12-31, 2027-01-02]
python3 tools/leg-inventory.py --check        # -> docs/LEG-INVENTORY.md's denominator is current
python3 tools/gate-inventory.py --check       # -> every tools/ --check and --self-test is a CI step

# 3. the live suite — needs a dev server
temporal server start-dev &                   # in another terminal
TEMPORAL_LIVE=1 blood test
#    -> picked=1312 executed=1312 passed=1303 failed=0 skipped=9
```

**All nine ledger gates are in that block** — `blood check`/`test`/`lint` (the `test` job),
`build`, `status`, `parity`, `api-audit`, `machine-compare`, `doc-dates`, `leg-inventory` and
`gate-inventory`. `leg-inventory` and `gate-inventory` are the two that landed after the
walkthrough transcript was recorded, so the transcript's step list is shorter than the current
gate list; the two commands are the same ones CI runs, and their `--check` flags are green at
this commit.

**Do not clone with `--depth 1`.** `doc-dates.py` measures against the repository's *first*
commit, and on a shallow clone it refuses ("shallow repository; … Fetch the full history").
The `git clone` above is full-depth, so it passes.

**Timing, measured:** ~2 min 30 s for a reviewer who already has Blood 0.0.28 installed and a dev
server up; ~3 min cold (adding the toolchain download). The 10 minutes is honest — the margin is
spent on the interop proof below.

**The dev server is optional for the gates** — steps 1–2 need no server and cover the
whole offline suite; step 3 is the live half. **Three things to know first:**

* **The dev server must be *yours*.** Check whether 127.0.0.1:7233 already answers
  (`temporal operator namespace describe --namespace default --address 127.0.0.1:7233`) before
  starting one, and stop the other one rather than sharing the bucket — a sibling lane's server is
  the common case, and the ceiling below is what a shared bucket costs.
* **The dev server's `default` namespace is capped at ~2400 RPC/s** (measured; the CLONE-MAP
  banks the probe). Two full suites, or a suite plus a re-run, sit on the same bucket and
  the next `ShutdownWorker` (no retries) and the next first poll both lose. **Run one live
  suite at a time.**
* **The live suite is not a jobs problem** (§1.5). On a restarted dev server the
  cacheless full suite was 3/3 clean at the default `BLOOD_JOBS` (21–22s). Do not
  set `BLOOD_JOBS=1` to "fix" it — that run is 68–157s and still loses
  `worker_heartbeat_failure_metrics` to a 30s hang that also fails in isolation.

**The interop proof needs Rust** and is the one thing that takes longer than 10 minutes (a
cold `cargo build --release --features examples --example hello-world-worker`):

```sh
git clone https://github.com/temporalio/sdk-rust.git && cd sdk-rust
git checkout 5aee6c924f036acff448acb07422745c7e348a95
cargo build --release --features examples --example hello-world-worker
TEMPORAL_ADDRESS=http://127.0.0.1:7233 ./target/release/examples/hello-world-worker &
# then, in the port:
TEMPORAL_LIVE=1 TEMPORAL_RUST_WORKER=1 blood test packages/client -k live
#    -> picked=24 executed=24 passed=24 failed=0 skipped=0
# and the Blood starter against the same Rust worker:
TEMPORAL_ADDRESS=http://127.0.0.1:7233 blood run temporalio.examples.main
#    -> "Workflow result: Hello, Temporal!"
```

---

## 3. Divergences

Every intentional difference is a **dated entry** in
[`docs/CLONE-MAP.md`](CLONE-MAP.md). The three groups below are the three *reasons* a
divergence exists.

### 3.1 Language-forced — Blood cannot do what Rust can

| divergence | what Blood forces | CLONE-MAP |
|---|---|---|
| **No proc macros** → declarative registration | upstream's `crates/macros` is **4,166 LOC** (**3,893** of it under `src/`, the rest under `tests/`; the largest single file, `workflow_definitions.rs`, is **1,424**) and it expands `#[workflow]` / `#[signal]` / `#[query]` / `#[update]` into descriptors; Blood has no proc macros, so the port's `RegisteredWorkflow` / `SignalHandler` / `QueryHandler` / `UpdateHandler` **are** the registration data and the name-based dispatch is hand-written. The **macro surface itself is deferred** — their macro derives the descriptor from the *type*; the port hand-writes the literal with the type name as a string | §"Phase-2 step 5 (M5b-2a-1/Lang)" 2026-12-31 · §"Proc-macro decision" 2027-01-01 |
| **No `Drop` guard** → shared-cell cancellation chain | upstream returns a slot permit in `Drop`; a Blood permit is plain data and the slot is freed by an explicit idempotent `release`. For cancellation, upstream's child token registers *push* callbacks on the parent; Blood stores no capturing closure, so the child's cell holds a **share of the parent's live cell** and propagation is observed **on read** | §"Phase-2 step 1 — core skeleton" 2026-12-31 · §"M6 Lane 8 stage 2c+2d+2e" 2027-01-01 |
| **`fn` is not `Portable`** → sequential lang polls | a Blood function value is neither `Shareable` nor `Portable`, so a poll cannot be raced against another poll — **measured**: racing the workflow poll against the activity poll cancels the loser's `Channel.recv`. Polls stay sequential, one task per queue | §"Poll shutdown + client RPC widening" 2027-01-01 · §"Phase-2 step 5 (M5b-2a-1/Lang)" 2026-12-31 |
| **No `sysinfo`** → the resource-based tuner is deferred | Blood has no CPU/memory sampler (`blood pkg search sysinfo` is empty), so `SlotSupplierOptions.ResourceBased` exists only so the validation rule is real; `build_tuner_holder` fails `ResourceBasedNotImplemented` rather than substituting fixed slots. **14 named upstream legs** are deferred on it (CLONE-MAP §"Resource-based verdict" lists them by name) | §"M6 L0-d — worker tuner / slot suppliers" → "Resource-based verdict" 2027-01-01 |
| **>4 MiB send envelope** — an **upstream Blood** gap | grpc 0.0.28 hardcodes `http.H2Config.streaming().max_send_body = 4_259_840`; Temporal's 128 MiB cap is unreachable. A gap in **Blood**, not in the port — and it is the evidence for the upstream Blood PR that exposes an h2 `max_send_body` setter | §"Spike results" → "ENVELOPE BLOCKER (open)" 2026-12-31 |

### 3.2 Design-chosen — the port's architecture

| divergence | the choice | CLONE-MAP |
|---|---|---|
| **Effects over globals** | Rust's ambient runtime becomes Blood's `needs { … }` / `provide { … }`: the `Worker` is configuration, the runtime is `provide` + `fork`, and `provide` is **lexical**, so the transport is a caller-provided layer rather than part of the connection | §"Phase-2 step 1 — core skeleton" 2026-12-31 · §"Client ergonomics" 2027-01-01 |
| **Services over trait objects** | upstream's `Arc<dyn WorkerClient>`, `Box<dyn Poller<T>>`, `Arc<dyn SlotSupplier>` become `shareable service`s (`SlotDealer`, `Shutdown`, `PollScaler`, `WorkflowTaskPollSource`, …). Two Blood facts force it: no trait objects, and any struct holding a `Shared`/`Channel`/`Mutex` is **linear**, so a value cannot be copied into a permit the way an `Arc` is cloned | §"Phase-2 step 1 — core skeleton" 2026-12-31 · §"DataConverter seam" 2027-01-01 |
| **Interceptors as data** | upstream's `WorkerInterceptor` is a `Box<dyn WorkerInterceptor>`; Blood cannot store that, so the three structs the legs assert through are **data** (expected `is_replaying` flags, completion run ids, shutdown task queues) and the drive loop is the hook point. The chain is a `Vec<str>` of names | §"M6 Lane 8 stage 4" 2027-01-01 · §"M6 Lane 8 stage 5" 2027-01-01 |
| **Capability-gated heartbeat** | the heartbeat loop starts only when the server advertises `worker_heartbeats`, and stops on `Unimplemented`; a deployment version is a field on the payload, **not** a gate. Nexus worker-command polling is **not** started (the capability is recorded and the queue left off) | §"Worker heartbeat loop" 2027-01-01 |
| **Registration-ordered worker selection** | upstream's `worker_ids_in_selection_order` returns registration order in a `cfg!(test)` build and a **shuffle** in production; the port is **always** registration-ordered, so the retry legs are deterministic exactly where their test arm is. The production shuffle is the **only** remaining deferral in the registry, and it only reorders which same-queue worker answers an eager reservation | §"Client worker registry — multi-worker" 2027-01-01 |

### 3.3 Phased by decision — Nexus

**Nexus is a chosen difference, not a port bug.** A future reader finding Nexus absent
should stop here, not start porting it.

| | |
|---|---|
| **decision** | CLONE-MAP §"Scope decision — Nexus is PHASED for the submission", 2027-01-01 |
| **sizing report** | [`docs/NEXUS-SCOPE.md`](NEXUS-SCOPE.md) — 1 live machine, 11 RPCs, 2 activation jobs, 2 commands, **54 Nexus-named upstream tests** |
| **what ships** | everything except Nexus: 15 of upstream's 16 live machines, 42 of 123 `WorkflowService` declarations (28 of 28 proxier sites; not 54 of 54 call sites), and the `apply_jobs` skip list keeps exactly the two Nexus resolve jobs |
| **what is deferred, by name** | the 54 Nexus-named tests, plus the ledger rows `cancel_nexus_operation_command_is_annotated`, `nexus_start_claims_the_request_id_for_starts_and_signals`, `test_task_type_combinations_unified`, and the 4 `core_tests/nexus_operations.rs` + 13 `workers.rs` legs |
| **cost to reverse** | measured: the core slice is 4–5 bounded lanes (~2,650–4,200 LOC); the typed-SDK half is ~4,000–7,000 LOC and is a **proc-macro/codegen** problem, not a porting one. Substrate already in the tree: 4,027 LOC of generated Nexus protos, all 9 history event types, all 11 typed gRPC stubs |
| **known coupling — named, not dropped** | upstream delivers server-initiated activity cancellation over the **Nexus task queue**, so `worker_command_cancel_activity` is blocked by this decision even though it is not a Nexus feature |
| **the counter-argument, recorded** | the typed Nexus SDK sits behind upstream's `experimental` Cargo feature, but the **core machinery is not gated** — the strongest argument against the decision, kept so it survives the decision it loses to |

---

## 4. What is **not** done

### 4.1 The 15 survivor rows (PR #103's re-verified ledger)

Each row names the **symbol it waits on**, so the next lane can check it in one `rg` instead
of reading prose. Source: CLONE-MAP §"INTEG-TAIL — the live-integration sweep's leftovers,
re-verified" → "Parity — the leftovers that stay blocked" (2027-01-02).

| their leg | blocked on |
|---|---|
| `continue_as_new.rs::clear_search_attributes_on_continue_as_new` | **LANDED** (`feat/start-options`, 2027-01-02): `WorkflowStartOptions.search_attributes` (`packages/client`) + the SDK live leg `packages/sdk/clear_search_attrs_live_tests.blood`. Different: the dev-server key divergence (their `CustomTextField` needs the unported operator service) is dated in the leg's doc |
| `continue_as_new.rs::continue_as_new_suggested_flag_exposed` | **LANDED** (`feat/start-options`, 2027-01-02): `WorkflowContext.continue_as_new_suggested` (`packages/workflow`) — the core half was already there; the lang half landed too. Different: their persistent-future vs the port's replay-from-the-top encoding is dated in the leg's doc |
| `continue_as_new.rs::wf_completing_with_continue_as_new` | **LANDED** (`packages/sdk/command_surface_tests.blood::wf_completing_with_continue_as_new`): the canned `canned_timer_then_continue_as_new("1")` through `fake_sdk_run`, with the mock's completion assert checking `StartTimer` then `ContinueAsNewWorkflowExecution` carrying `initial_versioning_behavior == AutoUpgrade` |
| `workflow_tests.rs::nondeterminism_errors_fail_workflow_when_configured_to` | **LANDED** (`feat/worker-restart`): SDK live leg, both rstest shapes. Different: no prometheus scrape; cache 0 so no sticky reset |
| `workflow_tests.rs::wft_timeout_doesnt_create_unsolvable_autocomplete` | the remote-activity WFT-timeout heartbeat |
| `workflow_tests.rs::slow_completes_with_small_cache` | the worker-interceptor seam |
| `workflow_tests.rs::deployment_version_correct_in_wf_info` | still deferred — #124 landed the strategy; dev server 1.33 does not write the build id their `apply_wft_complete_data` reads. Reclassification, not a row move |
| `workflow_tests.rs::history_out_of_order_on_restart` | **LANDED** (`feat/worker-restart`): SDK live leg, `get_result` is `Failed`. Different: stop on `TimerStarted`; LA flag set in the test |
| `queries_tests.rs::fail_legacy_query` (`with_nde: true` case) | the live closed-workflow query replay (`TMPRL1100`) — their convert does not consult the set for a legacy query (`kind == Task`) |
| `workflow_tests.rs::pass_timer_summary_to_metadata` | **LANDED** (`feat/start-options`, 2027-01-02): `TimerOptions.summary` (`packages/workflow`) + the offline leg `packages/sdk/timer_tests.blood`. Different: the port's leg is the direct-drive shape — dated in the leg's doc |
| `workflow_tests.rs::shutdown_aborts_actively_blocked_poll` | covered AT A DIFFERENT LAYER (verified 2027-01-01): `packages/sdk/poll_shutdown_live_tests.blood::live: stop during a parked poll exits promptly and the queue still completes` proves a parked long poll unblocks on the stop request (`elapsed_ms < 8000`), then a new run on the same queue completes. Different: the SDK layer, not the core-level `PollError::ShutDown` leg |
| `queries_tests.rs::queries_handled_before_next_wft` | **LANDED** (`feat/wft-buffer`, PR #114): the poll loop now buffers a NEW task when the run holds an ACTIVATION (`tb_buffer` / `tb_take_next` mirror `BufferedTasks`). Different: the leg's choreography — init completes before the query RPCs, the signal rides the SECOND query, and no sleep; the kinds assert `[query, query, signal, eviction]` |
| `cancel_wf.rs::workflow_cancellation_propagates_to_operations` | **LANDED** (`feat/wait-condition`, 2027-01-02): `WorkflowContext.wait_condition`/`wait_condition_with_options` (`packages/workflow`) + the SDK live leg `packages/sdk/cancel_wf_live_tests.blood`. Different: their `tokio::join!` over five futures is the port's SEQUENTIAL body (replay-from-the-top re-executes every call site — the first unresolved `.Err(.Pending)` propagates); the timer collapses (cancel-before-send — asserted via the parent's `TimerResult::Cancelled`); the child cancels through the `.Ok`-path re-execution |
| `cancel_wf.rs::wf_completing_with_cancelled` | **LANDED** — the leg is **named** for it: `packages/sdk/update_cancel_patch_tests.blood::wf_completing_with_cancelled` (the fired timer then the cancel request end the run with `CancelWorkflowExecution`). Different: the mini-runner was replaced by the real lang runner |
| `cancel_wf.rs::workflow_cancellation_records_details` + 3 siblings | **covered by the SDK-level cancel surface** (PR #102) — re-homed, mini-runner replaced by the real lang runner |

*(The table groups 15 rows into 14 lines: the four re-homed `cancel_wf.rs` rows share a
blocker. The failure-error set is ported; those two live legs no longer share it.)*

*Re-verified 2027-01-02 at `8904f75` (the upstream-PR lane's second cross-check). Four more
rows had drifted: `wf_completing_with_continue_as_new`,
`shutdown_aborts_actively_blocked_poll`, `queries_handled_before_next_wft` and
`wf_completing_with_cancelled` all read "blocked on X" here while the CLONE-MAP's own ledger
records them as **LANDED / covered at a different layer**. **Eleven of the 15 rows are
`different`, three are still `deferred`, and one is now `matched`** — the ledger's own split
at `8904f75` (`tools/count-parity.py`: 15 rows, 1 matched / 11 different / 3 deferred), up
from 11 different / 4 deferred / 0 matched at `a37cff1`. Two landings moved it: **#121**
landed the leg `fail_legacy_query` was deferred on (its `[TMPRL1100]`-on-`Nondeterminism`-only
change), making that row **matched**; **#120** re-did `cancel_during_timer` so the run parks
on the real `wait_condition` seam — a body rewrite that **kept** its verdict (its row is the
four-siblings line, still `different`). The CLONE-MAP is the source of truth for these
verdicts; this table is a summary of it.*

### 4.2 The deferred parity rows, in total

**81 deferred leg rows** across the roll-up's leg unit (inclusive scope), every one naming the
symbol it waits on. The table below maps the **individually-named** ones; the rest are cluster
rows, each booking a family of upstream legs under one blocker.

**The derivation, so the reader can close the arithmetic.** The 81 are **47 + 34**: the 47 rows
the table below maps, plus **34 rows** the `feat/leg-adjudication` lane booked (each naming a
blocking symbol, in CLONE-MAP §"Parity — the leg-adjudication deferred bookings"). The 47
themselves are **40 + 7**: the 40 the `feat/leg-inventory` lane booked (**11 leg-inventory
cluster rows** + the standalone-activity and codec rows booked with it) plus the **7** the
`feat/unbooked-legs` lane booked. Within the 47, **11 are CLUSTER rows** (external_storage,
payload_limits, metrics, Nexus, streams, search_attributes, the failure_converter residue, the
workflow_context residue, the sdk driver surface, the sdk remaining surfaces, the integ_tests
residue — each naming its blocking cluster/symbol), so the table below maps the other **36**.

*Re-measured 2027-01-02 at `a397abc`. The figure was **47** at `946d8f9` (the
verify-walkthrough reading), **40** at the `feat/unbooked-legs` reading and **17** before
that — the "17 deferred leg rows" headline was accurate about what it measured and **smaller
than the honest denominator**, in the flattering direction, which is the one a reviewer checks.
`tools/count-parity.py --totals` reads **81 deferred legs** (inclusive and contemporaneous
alike) at this commit.*

The table below maps the **47** individually-namable rows the way `tools/count-parity.py
--verbose` reports them: **47 ledger rows** are shown as **38 table lines** — of the 47, **11
are CLUSTER rows** (each books a family of upstream legs and names the family's blocker), and
the other **36 are individually named**, shown as **38 lines** because **6** of those lines
each group **two or more** rows that share **one** blocker
(the tuner's two resource-based rows, the two `schedules.rs` external-storage rows, the two
heartbeat `PluginInfo`/`StorageDriverInfo` rows — the last pair carries different trailing
notes, the same blocker — the two macro-crate compile-time rows, the four
`standalone_activity_tests.rs` rows, and the three codec rows) — the other **32** lines
carry **one** row each. The rows name **48** upstream legs, because **one** ledger row (the
`wft_poller.rs` one) names **two** upstream legs in a single row. *38 lines, 47 rows, 48 legs —
and every one of the 48 leg names is in the ledger, with none invented.*

| their leg | waits on |
|---|---|
| `wft_poller.rs::target_change_wakes_balancer`, `small_cache_does_not_starve_nonsticky_poller` | the `StickyPollerShared` watch (Blood has no async watch; the permit-starvation race needs one) |
| `cancel_nexus_operation_command_is_annotated` | the Nexus machine — no Nexus, by decision (§3.3) |
| `tuner_holder_options_nexus_resource_based`, `tuner_holder_options_all_slot_types` | `ResourceBasedSlotSupplier` (absent; `TunerError.ResourceBasedNotImplemented` is the stand-in) |
| `tuner_holder_options_nexus_custom` | trait objects — Blood has none, so a custom supplier is not representable |
| `schedule_updates_do_not_store_a_retained_action_again`, `schedule_update_stores_a_replacement_action` | `experimental` external storage |
| `options.rs::child_versioning_overrides_map_to_command` | `VersioningOverride` is not ported. `WorkerDeploymentBased` landed in #124 and does not supply the override enum |
| `heartbeat_reports_auto_enroll_after_worker_starts` | an in-memory poller meter (their `activity_poller_info` is filled only when one exists; the port has none) |
| `worker_command_cancel_activity` | the Nexus command poller — `WorkerConfig.validate` still rejects `enable_nexus` |
| `docker_worker_heartbeat_basic`, `worker_heartbeat_without_exporter` | heartbeat collection of `PluginInfo` / `StorageDriverInfo` (the proto types exist; they are not copied onto the heartbeat) |
| `docker_worker_heartbeat_tuner` | `ResourceBasedSlotSupplier` (as above) |
| `worker_heartbeat_reports_storage_driver_types` | `WorkerConfig.storage_drivers` (absent; `StorageDriverInfo` is a proto type, not collected) |
| `workflow_tests.rs::wft_timeout_doesnt_create_unsolvable_autocomplete` | the remote-activity WFT-timeout heartbeat |
| `workflow_tests.rs::slow_completes_with_small_cache` | `WorkerInterceptor.on_workflow_activation_completion` — Blood has no trait objects, and the leg's observable *is* the interceptor's 100 ms sleep |
| `workflow_tests.rs::deployment_version_correct_in_wf_info` | the server recording the build id their `apply_wft_complete_data` reads — #124 landed the strategy; dev server 1.33 writes the deployment name only. Reclassification, not a row move |
| `core_tests/workflow_tasks.rs::jobless_replay_autocompletions_resume_in_fetch_completion_order` | the replay worker's PAGE-FETCH interaction — the port fetches every page eagerly (the `WorkflowHistory` divergence), so the "GATED second page" seam the leg needs does not exist |
| `core_tests/workflow_tasks.rs::buffered_work_drained_on_shutdown` | the SPINNING poller — the port polls only when lang asks for the next activation, so the 50 tasks stay gated on the outstanding token and are never buffered for shutdown to drain |
| `core_tests/workflow_tasks.rs::no_race_acquiring_permits` | the permit-ACCOUNTING race — the port's pull buffer acquires the permit BEFORE the poll RPC returns, so two polls cannot observe "two tasks, one permit" |
| `core_tests/workflow_tasks.rs::ignores_reload_for_timed_out_task_after_retry_advances_cache` | the DISCARD of a late successful reload — `reload_is_superseded` drops a *failed* fetch only |
| `core_tests/activity_tasks.rs::retryable_net_error_exhaustion_is_nonfatal` | production GAP 5 — the port's retryable `Internal` on an activity completion is retried by the CLIENT's retry layer, so the completion never exhausts |
| `core_tests/workers.rs::test_task_type_combinations_unified` | the Nexus machinery (not ported, by decision) — `WorkerConfig.validate` still rejects `enable_nexus` |
| `typed_signal_with_start/mismatched_signal_fail`, `macros/src/lib.rs::workflow_attribute_rejects_name_override` | language-forced — Blood traits have NO associated types, and there are NO attributes. Both pin a **compile-time** observable (a `trybuild` compile-fail expectation), which is not a runtime behavior at all |
| `client_interactions.rs::test_typed_signal`, `test_async_signal`, `test_update_validation`, `test_untyped_signal_query_update` | the CLIENT-side typed handle — `get_workflow_handle::<W>()` + `handle.signal(W::method, …)` have no port analogue; `test_async_signal` additionally needs `async` (the stage-2a divergence). The MECHANISMS are ported (`signal_query_tests.blood`, `update_cancel_patch_tests.blood`) — the driver is what is missing |
| `standalone_activity_tests.rs::get_result`, `::describe`, `::cancel`, `::terminate` | the standalone-activity surface — `Worker.run_until_completions` counts workflow completions only, and `RegisteredActivity.run` is not `Shareable` (`packages/sdk/worker.blood` `lang_loop`), so the worker cannot run beside `ActivityHandle.result`; `ActivityContext.cancelled` and `ActivityContext.record_heartbeat` are not ported (`packages/sdk/activities.blood`) |
| `result_decodes_failure_attributes_with_codec`, `describe_decodes_failure_attributes_with_codec`, `describe_leaves_references_to_the_accessor_that_reads_them` | `PayloadCodec` has no transforming codec (their `XorCodec`) — an identity-codec assertion would pass even if decode were skipped; `retrieve_external_payloads` / `ExternalStorageError::NotConfigured` are not ported |

The roll-up's inclusive `deferred` reads **142**, not 81. The other 61 are public
API **type names** in CLONE-MAP §"The ledger — every remaining name (21 of 89)"
and §"The `temporalio-client` surface — the 105 unexamined names, ledgered"
— a different unit, not 61 more unported tests. The split is in §5.

**The 12 rows booked on 2027-01-02 (the 21 legs the roll-up never counted).** PR #127 made
`tools/count-parity.py` **report** the tables that carry a leg/name header but no `status`
column (19 tables, 167 rows, not counted). Running that report against the ledger showed what
nobody had seen: **21 distinct upstream legs are named as blocked or unportable in those tables
and appear in NO counted row.** The "17 deferred leg rows" headline was accurate about what it
measured and **smaller than the honest denominator** — in the flattering direction, which is the
one a reviewer checks. Each of the 21 was adjudicated by the §115 rule (**search by scenario,
not by name**) against the port and against the READ-ONLY reference, and **booked**: **10 were
already carried by the port under another name** (`continue_as_new_preserves_some_values`,
`payloads_too_large_doesnt_spam_task_fails` + `grpc_message_too_large_doesnt_spam_task_fails`,
`slot_provider_cant_hand_out_more_permits_than_cache_size`,
`wft_heartbeat_carries_lang_versioning_behavior`,
`worker_shutdown_awaits_activity_completion_flushing_result`, `graceful_shutdown`,
`query_replay_with_continue_as_new_doesnt_reply_empty_command`,
`legacy_query_combined_with_timer_fire_repro`,
`replay_persisted_update_completion`) — **a booking, not a landing: no test was added** — and
**12 are genuinely unlanded** (the six core/queries rows and the six macro rows in the table
above). **A denominator is only honest if the search for its own omissions is MECHANICAL** —
PR #127's report is what made this discoverable, which is the argument for **reporting** rather
than silently recounting: a blocker inventory is not a parity table, so the fix was a **booking**,
not a recount. The status-less exception line did not move.

*Re-measured 2027-01-02 at `feat/unbooked-legs`. The deferred-leg family is **29**, up from
**17** — **12 new deferrals**, all of them bookings of legs that were already named as blocked in
the non-counted tables (no new gap was found; 9 of the 21 became `matched` / `different`
bookings and 12 stayed deferred). #124
restated `deployment_version_correct_in_wf_info`'s blocker — the strategy landed, the
server does not write the build id their apply reads — and moved **0** rows. The previous
lane's booking is `different`, not a new deferral, so the family did not move then. The `8904f75`
reading said **17**, down from **19**: #121 dissolved
`both_normal_and_sticky_pollers_poll_concurrently` (it already existed as `different`)
and matched `fail_legacy_query`. That was reclassification, not new work. The per-table
split above is `tools/count-parity.py --json`'s own `deferred` count per table, not a
hand tally.*

*(The `a37cff1` reading said 21, then 19 deferred; the 21 was itself the product of eight
`deferred → different` flips by #113 and #114 — and #119's two — and the `13aecb6` one before
it said 34.)*

### 4.3 The known gaps

| gap | state |
|---|---|
| **client mTLS** | **partial** — an `https://` target or a set `tls_options` opens `grpc.ChannelConfig.tls_url` (custom CA or the system roots), and a `domain` equal to the connect host is what gets verified. **Client certificates and a differing SNI are not expressible** — `tls.ClientConfig` has no client identity and `http.H2Socket.connect` takes only a trust store — so those options **fail the connect** rather than being silently dropped. `disable_host_verification` stays dropped, matching upstream's `build_tls_options`. A Temporal Cloud target with a public CA and no mTLS is reachable; **mTLS is not** |
| **SNI differers** | same gap, same reason: a `domain` differing from the connect host is refused, because Blood's channel always verifies `url.host` |
| **plugins** | deferred — `ClientPlugin` / `worker_plugin`; upstream's `crates/sdk/src/plugins.rs` is a proc-macro configure surface, so **no oracle runs without it**. The replayer's eager plugin is the only seed |
| **deployment versioning** | `WorkerDeploymentBased` **landed (#124)** — poll and completion send `deployment_options`. The live `deployment_version_correct_in_wf_info` assert stays deferred: dev server 1.33 writes the deployment name and not the build id their apply reads. `LegacyBuildIdBased` is still absent. The query-on-first-task build id is booked `different — the layer/mocks` (this lane; already an offline pass) |
| **ephemeral server / operator surface** | all 15 `OperatorService` RPCs are absent, so a custom search attribute cannot be registered on a stock dev server — which is why the lang-issued `UpsertWorkflowSearchAttributes` cannot be proven live there: the server rejects a custom key, and a direct version upsert sends an empty `indexed_fields` map — **upstream does the same** |
| **resource-based tuner** | deferred — no `sysinfo` in Blood; `ResourceBasedNotImplemented` is the stand-in (§3.1) |
| **multi-worker registry** | **LANDED (PR #105) and no longer a gap.** The registry is **multi-worker**: their `slot_providers` + `all_workers` map is ported as one registration-ordered `Vec<ClientWorkerEntry>`, the registration lifecycle (`Worker.register_on` … `finalize_shutdown`) and the N-worker eager-start selection are ported, and **18 of their `worker.rs` legs pass by name** + 5 lifecycle legs + a live two-workers-on-one-queue leg (CLONE-MAP §"Client worker registry — multi-worker", 2027-01-01). **What remains is only the production shuffle order** — upstream's `worker_ids_in_selection_order` returns registration order in a `cfg!(test)` build and a *shuffle* in production; the port is always registration-ordered, which only reorders which same-queue worker answers an eager reservation |
| **`worker_heartbeat_sticky_cache_miss` is fixed (PR #107)** | was a **leg bug**, not a port bug in the sticky-cache-miss refetch: the fake lang did not re-issue the timer on replay init, so `wm_handle_command_event` raised `No command scheduled for event`. A two-run sample was not proof (1 in 5 at `f2c81bf`, 0 in 4 at `0037750`); the gate's tooling fix is what made the failure legible. **20/20 clean** after the fix. The live row's "0 failed" is still a clean-run figure for the *other* order-sensitive legs (§1.5) |
| **`worker_heartbeat_failure_metrics` is fixed (PR #116)** | was a **port bug**, not a flake: `Worker.shutdown`'s permit wait never incremented its `spins` counter, so "don't totally hang" was an infinite 10 ms sleep whenever a poller still held a slot, and the test died at the runner timeout before the pollers could be joined. The fix increments `spins` and bounds the wait at `SHUTDOWN_PERMIT_WAIT_MS` (5 s) — upstream's own bound (`worker/mod.rs:1241-1244`). **20/20 consecutive** after the fix against a baseline of 4–5/20 timeouts (§1.5) |
| **Nexus** | phased by decision (§3.3) |
| **the >4 MiB envelope** | an upstream Blood gap (§3.1) |

### 4.4 The upstream surface not ported, by area

`docs/API-AUDIT.md` §1 and §5 name it per crate. The largest deferred areas: upstream's
`interceptors` module (54 types, wholly deferred), the pluggable-codec half of
`data_converters` (12), the outgoing error types (17), `external_storage` (16, doc-hidden and
experimental upstream), the `telemetry` tree (61), `testing` (13), `opentelemetry` (4), and
the whole `experimental` surface (0 of ~70 — correct, it is gated upstream).

*The `telemetry` figure was stale (it read 49) until audit #5 re-measured it on
2027-01-02 at `13aecb6`: upstream's `telemetry` tree is **61** public types —
`common`'s `telemetry/metrics.rs` 31, `telemetry.rs` 15, `telemetry/metrics/core.rs` 9,
`telemetry/log_export.rs` 3, `telemetry/otel.rs` 1, `telemetry/prometheus_meter.rs` 1,
`telemetry/prometheus_server.rs` 1 — plus `sdk`'s `opentelemetry.rs` 4. The other
figures here are measured with `tools/api-audit-count.py`'s own upstream regexes
(`pub struct|enum|trait|type|union`, each file truncated at its first `#[cfg(test)]`).*

#### 4.4.1 The `temporalio-client` 105 — the largest unexamined block, now ledgered

**Read this before reading "41.3 %".** `temporalio-client` is the **biggest deferred block in
the submission** — **179 upstream public types, 74 ported, 105 deferred, 41.3 %** — and until
2027-01-02 that **105 had no per-name reason** attached to it. It is now **ledgered, one row per
name**, in **CLONE-MAP §"The `temporalio-client` surface — the 105 unexamined names, ledgered"**
(`| upstream name | status |`, 105 rows — the same rows the parity roll-up counts as its
**name** unit, not as test legs).

**The finding is that the 105 was never 105.** Re-searching every name **by scenario, not by
name** (PR #115's lesson) found that **46 of the 105 are already ported** under a different name
or a different shape — the audit tool matches *identifiers*, so it cannot see them:

- `Slot` → `temporalio.core.WftSlot` (a **different package** — a client-namespace search never
  sees it), `CallbackBasedGrpcService` → the `GrpcCaller` **shareable service**,
  `WorkflowUpdateWithStartOptions` → `UpdateWithStartCall`, `RetryConfigForCall` →
  `RpcOptions.retry_options`, `IsWorkerTaskLongPoll` → `CallType.TaskLongPoll`;
- and **35 of the 54 `interceptors.rs` names** — upstream's `*Input` / `*Output` structs exist
  only to feed the deferred `ClientInterceptor` chain, while the port serves the *operations*
  through its own options structs and handles (`StartWorkflowUpdateOutput` →
  `WorkflowUpdateHandle`, **the same four fields**; `ListWorkflowsPageOutput` →
  `WorkflowListPage`, **the same two fields**).

**59 of the 105 are genuinely absent**, bucketed the way PR #117 bucketed `temporalio-common`:

| bucket | count | what it is |
|---|---:|---|
| **(a) ported** | **46** | the role is served — 29 under another name, 17 inline in an existing type/method/proto |
| **(b) blocked on a Blood capability — NOT a collection** | **4** | a **std channel seam** (a keep-alive knob, a DNS resolver hook, a CONNECT connector — 3 names) or a **replacement seam** (1 name) |
| **(c) rides a standing deferral** | **40** | the interceptor chain, the standalone-activity surface, the async-activity surface, the Nexus phase, the plugin surface, the operator-service path |
| **(d) not applicable to Blood** | **15** | a trait object, an `Any` downcast, a boxed trait-object error |

**46 + 4 + 40 + 15 = 105.** By family: the interceptor input/output structs **38**, the
standalone-activity surface **20**, the Nexus surface **11**, the plugin surface **11**, the
async-activity surface **8**, the request-extension / call-control seams **6**, the interceptor
chain traits **5**, the channel-options trio **3**, the operator-service pair **2**, the
replaceable-client seam **1**.

*(This table is the **audited** split (CLONE-MAP §"The `temporalio-client` surface — the 105
unexamined names, ledgered" → "The enumeration"). The previous reading here — **(b) 14,
(c) 31, (d) 14** — was the **pre-audit** labelling, and the audit **refuted 10 of the (b) 14**
("not one of them is a HashMap-of-anything, an `Arc<dyn Any>` or a heterogeneous map"): 9 were
already expressible and moved to (c), and 1 (`ListActivitiesStream`, a `Pin<Box<dyn Stream>>`)
was a trait object in disguise and moved to (d). The **59 genuinely absent** figure is unchanged
either way — 4 + 40 + 15 = 59 — so the headline never moved; only the reasons did. The family
counts and the 105 denominator are unchanged too.)*

**What would move the number, ranked:** (1) **log the 46 renames in the tool's
`LOGGED_RENAMES` map — 46 names, zero new code**, taking `temporalio-client` from
**74 / 179 = 41.3 %** to **120 / 179 = 67.0 %** (a *measurement* change, logged as one);
(2) **the standalone-activity surface — 20 names**, one coherent slice, with the RPC substrate
already landed and the client-facing layer above it missing; (3) **the channel-options trio** —
3 names, but the same channel-level gap as the mTLS / differing-SNI items in §4.3 above.

**The coverage number in `docs/API-AUDIT.md` §5.1 is unchanged by this ledger** — the tool
cannot score a rename that is not in its map, and this lane did not change the tool. The
ledger's own **role-level** view reads **120 of 179 = 67.0 %**; the tool's **name-level**
figure remains the reproducible one and still reads **41.3 %**.

---

## 5. Numbers we are least sure about

Listed because a submission that hides its weak numbers is not reviewable.

1. **Parity rows are not all the same unit, and leg rows are not unique upstream tests.**
   The inclusive aggregate is **936 rows = 810 leg rows + 126 name rows**, and
   **142 deferred = 81 legs + 61 names**. The 126 name rows are three tables — CLONE-MAP
   §"The ledger — every remaining name (21 of 89)" and §"The `temporalio-client` surface
   — the 105 unexamined names, ledgered" (both `| upstream name | status |`) —
   public API type names (`CoreMeter`, `CustomMetricAttributes`, `Slot`,
   `StartWorkflowInput`, …), not 126 unported tests. Every other counted status table is
   a **leg** table (`their leg`, `their test`, `leg`, or a `#` index plus one of those).

   The 810 leg rows are still not 810 distinct upstream tests. One upstream test can
   carry several rows (different *legs* — the roll-up keys on *(upstream name, leg)*);
   **122** leg rows are **grouping rows** whose "ours" cell reads "same name" and
   stands for a family of legs; **3** more carry a behavioural description rather
   than a name. **810 is a leg-row count, not a test count.** The older caveat
   ("rows are sums of rows, not unique tests") covers that duplication. It does not
   cover the 126 name rows, which are a different unit.
   *The grouping-row figures were measured 2027-01-02 at `bc1b8b8` (audit #5's
   second pass), on the population that is now the **leg** unit — the name table
   did not exist yet. The previous reading said 124 grouping rows and 40
   behavioural ones; #114's landed leg added one more "same name" row. (Two
   readings ago it said 143 and 41.) The counts come from
   `tools/count-parity.py --json`'s own table population (the 3 excluded surface
   tables dropped), with the "ours" cell read as the cell before the `status`
   column: 610 well-formed leg rows, of which 125 contain "same name" (115 exactly
   "same name", 10 variants such as `` `gap_la_marker_tests.blood` same name ``)
   and 40 carry a prose description instead of a name. The 21 name rows have no
   "ours" cell; they are not in that 125.*
   *Re-derived 2027-01-02 at `bd37437`: 62 leg tables, 619 well-formed, 126 "same name" (the +1 is this lane's booking). The `8904f75` confirmation was: the leg population is unchanged (60 leg
   tables, 610 well-formed leg rows, 125 "same name"), which is why that confirmation left the `bc1b8b8` grouping figures in place. The 40-prose count is the audit's own hand-rule and is not
   re-derivable from the tool alone; it is carried forward unchanged and flagged
   here for that reason.*
   *Re-measured 2027-01-02 (the `feat/client-names` lane): the **leg** unit is
   **unchanged at 619 rows / 17 deferred** — the lane's table is a **name** table, so it
   moves the name unit only (21 → 126 rows). The grouping-row and prose figures above are
   therefore carried forward unchanged: the leg population did not move.*
   *Re-measured 2027-01-02 (the `feat/parity-blind` booking): the **leg** unit moved
   **619 → 620 rows** — one row that had been invisible (a `their leg | current
   blocker` table with no `status` column) is now booked, `different`. Deferred legs
   are unchanged at 17. The grouping-row split is as-of `bd37437` (619 well-formed /
   126 "same name"); the +1 well-formed row is this booking, and the grouping
   sub-counts were **not** re-derived here rather than transcribed forward.*
   *Re-measured 2027-01-02 (the `feat/unbooked-legs` booking): the **leg** unit moved
   **620 → 642 rows**, deferred legs **17 → 29** — **22 new rows** (10 `matched` /
   `different` bookings + 12 `deferred`). The grouping-row split is carried forward
   unchanged: the 22 new rows are 22 well-formed leg rows (each names its own upstream
   leg), and the +22 are not "same name" grouping rows.*
   *Re-measured 2027-01-02 (the `feat/leg-inventory` booking): the **leg** unit moved
   **642 → 682 rows**, deferred legs **29 → 40** — **40 new rows** in CLONE-MAP §"Parity —
   the leg-inventory bookings" + §"The leg-inventory deferred bookings" (25 `matched` +
   4 `different` bookings of the 160 false-absence legs + 11 cluster `deferred` rows), and
   the `per_worker_ratelimit` row REPAIRED from `unclassified` to `matched` (the leg had
   landed; the row now cites it — the unclassified figure fell 2 → 1). The grouping-row
   split is carried forward unchanged: the 40 new rows are 40 well-formed leg rows (29 of
   them name their fns; the 11 cluster rows name a cluster, like the 21-legs table's rows),
   and none is a "same name" grouping row. The leg denominator itself is measured by
   `tools/leg-inventory.py` — docs/LEG-INVENTORY.md.*
   *Re-measured 2027-01-02 (the `feat/leg-adjudication` bookings): the **leg** unit moved
   **682 → 810 rows**, deferred legs **40 → 81** — 101 new rows in CLONE-MAP §"Parity — the
   leg-adjudication bookings" (67 landed bookings + 34 `deferred` naming a blocker). The
   match-kind split is re-derived from `tools/leg-inventory.py`, not carried forward:
   **248 qualified · 3 fn-only · 397 bare · 122 grouping** — that is 770 classified rows, the
   **contemporaneous** leg population: the join does not classify the 40 reconstructed Lane 1
   rows, so the 810 − 770 difference is that table, not missing data. Against the `bc1b8b8`
   reading (126 grouping / 40 behavioural, measured over the then-619-row population) grouping
   fell to 122 and behavioural to 3 because the new rows name their upstream fns — every new
   row is well-formed and none is a "same name" grouping row.*
2. **The leg denominator's residue is an UPPER BOUND, and the reason is a measured
   conversion rate, not a caveat.** The headline **1,675 declared / 702 booked / 102
   inapplicable / 16 duplicate / 855 genuinely unlanded** is what `tools/leg-inventory.py`
   measures and what `docs/LEG-INVENTORY.md`'s gated block carries. **855 is not a claim that
   855 fns are open work.** The tool bands the residue by best word-overlap against the port's
   test names; the scenario adjudication **tested those bands** and the measured conversion
   rates are uneven:
   **≥70 % TOP → 34.9 % full-landing (83 adjudicated); 50–70 % → 0 % (28 adjudicated, zero
   landed, 13 partial, 15 not-landed).** In 11 of those 13 partials the carrying test cites a
   **different** upstream oracle — **the overlap found the neighbour, not the leg**. So the
   heuristic is a strong positive predictor above 70 % and **not a predictor at all below it**,
   and **127 of the 238 ≥50 %-candidate fns are still un-adjudicated**. Two consequences a
   reviewer should hold onto: the number is **still an upper bound** (the mid band is
   un-adjudicated and its heuristic converts at 0 %), and **the next slice needs a different
   method** — reading the upstream oracle against the port's, side by side — not more overlap.
   Quoted from `python3 tools/leg-inventory.py --json`; banked in
   [docs/LEDGER-AUDIT.md](LEDGER-AUDIT.md) §11.21, and §1.3 above carries the table.
3. **The API coverage is name-level, not shape-level.** A port type that covers an upstream
   type's role under a different name scores as a *gap* unless the rename is logged; a port
   type that merely shares a name scores as a *port* even if its shape is a strict subset.
   **56.2 % is a name-matching figure.** `docs/API-AUDIT.md` §3's mapping tables are the
   shape-accurate view, and the two do not agree row-for-row.
   **The `temporalio-client` crate is the sharpest instance of this** — §4.4.1 above:
   **46 of its 105 "deferred" names are ported under a different name or shape**, and the
   ledger's role-level view reads **120 / 179 = 67.0 %** against the tool's name-level
   **74 / 179 = 41.3 %**. The tool's number is the reproducible one and is the one that
   binds; the ledger's is the shape-accurate one.
   *(Re-measured 2027-01-02 at `946d8f9`: the tool's name-level figure has since moved to
   **135 / 179 = 75.4 %** for client and **254 / 452 = 56.2 %** overall, because the
   `feat/logged-renames` lane put the renames in the tool's `LOGGED_RENAMES` map — 56 logged
   renames, 198 identifier matches. The 41.3 % above is the pre-rename reading, kept as the
   dated snapshot it is.)*
4. **Two scopes, and within each scope two units.** Quote both. `contemporaneous`
   excludes the reconstructed Lane 1 table (40 leg rows); `inclusive` adds it back.
   The inclusive aggregate is **936 rows / 142 deferred**; the leg unit is **810 rows /
   81 deferred** (770 / 81 contemporaneous). The 126 name rows sit in both scopes —
   neither name table is the reconstructed one. **Neither the aggregate nor the leg
   sub-count is "the" number** — say which unit and which scope.
5. **Type coverage has a per-crate denominator; the port's surface is per-package.** The port
   has packages with **no upstream crate** (`temporalio.core` — 294 types,
   `temporalio.workflow` — 56). Those port-side types cannot raise the coverage number; they
   appear in the "ours" column only.
6. **Generic specialisations collapse.** Upstream has `WorkflowHandle<CT,W>` **and**
   `UntypedWorkflowHandle<CT>` as two types; the port has one non-generic `WorkflowHandle`.
   The identifier match counts the first and misses the second (via a reviewed, logged
   rename — not a guess).
7. **The live figure is a clean-run figure, not a guarantee.** A clean run reports 0
   failed; the suite still flakes on *other* legs (§1.5) when the dev server is busy.
   `worker_heartbeat_sticky_cache_miss` is **not** one of those anymore:

   > **`worker_heartbeat_sticky_cache_miss` is fixed (PR #107).** It was a leg bug: the fake
   > lang did not re-issue the timer on replay init, so completion raised `No command
   > scheduled for event`. A two-run sample was not proof — measured **1 failure in 5 at
   > `f2c81bf`** and **0 in 4 at `0037750`**, which is why it looked intermittent and
   > predated PR #105. The gate's tooling fix is what made that failure legible. **20/20
   > clean** after the fix. A reviewer who runs the live suite twice may still see a
   > *different* leg fail on the 2400/s ceiling. They should not see this one.
   >
   > **`worker_heartbeat_failure_metrics` is also fixed (PR #116).** It was the leg the
   > 2027-01-02 experiment kept losing: a **port bug**, not a flake — `Worker.shutdown`'s
   > permit wait never incremented its `spins` counter, so "don't totally hang" was an
   > infinite 10 ms sleep whenever a poller still held a slot, and the test died at the
   > runner timeout before the pollers could be joined. The fix increments `spins` and
   > bounds the wait at `SHUTDOWN_PERMIT_WAIT_MS` (5 s) — upstream's own bound
   > (`worker/mod.rs:1241-1244` wraps `all_done()` in a 5 s `tokio::time::timeout` under
   > the very comment this port quotes). Measured **4–5/20 timeouts before, 20/20 clean
   > after**.

   **The offline row is the reliable number.**
8. **The machine inventory claims the *tables* match, not that the machines behave
   identically.** And it is **14 of 15** that match exactly: the `ACTIVITY` table carries
   **4 port-only rows** for the immediate-cancel divergence (§1.4). `docs/MACHINE-INV.md`
   §6 says so explicitly. Behaviour parity lives in the machine implementations and the
   CLONE-MAP's parity tables.
9. **The interop proof is one reference commit and one dev server.** The recorded run is
   sdk-rust `5aee6c9` on server 1.33.0 / CLI 1.11.0. It proves the wire, the payloads and the
   close-event semantics match *that* worker; it is not a matrix of Temporal versions.

---

## 6. Where the detail lives

**[docs/UPSTREAM-PR.md](UPSTREAM-PR.md)** — the postable upstream PR description: the shorter
cover letter, aimed at a Temporal maintainer who has never seen Blood. ·
`docs/CLONE-MAP.md` — the **divergence log** (every dated entry, per-slice, plus the per-lane
parity tables and the deferred ledgers) · `docs/COUNTS.md` — the parity roll-up's home
(measured by `tools/count-parity.py`) · `docs/API-AUDIT.md` — the public-API diff against
sdk-rust, per crate and per item kind, with the method's limits stated ·
`docs/MACHINE-INV.md` — the machine inventory, with the leg-for-leg comparison and its
reproduction commands · `docs/NEXUS-SCOPE.md` — the Nexus sizing report behind §3.3's
decision · `docs/LEDGER-AUDIT.md` — the overstatement sweep: what the ledgers claimed and
what was true · `docs/POLISH.md` — the ergonomics backlog (numbered; the TLS field table is
#8) · `parity/interop/2026-12-31-rust-worker.md` — the recorded interop transcript ·
`CONTRIBUTING.md` — the contributor workflow and the gates · `AGENTS.md` — the porting rules
this repo was built under.
