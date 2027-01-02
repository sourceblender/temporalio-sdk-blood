# The leg inventory — the denominator, measured (2027-01-02, branch `feat/leg-inventory`)

**The question.** "How done is the port?" had no measured answer. `tools/count-parity.py`
books **709 leg rows** (the ledger's own unit) and the upstream SDK declares **1,675 test
functions** — more than twice the ledger's denominator — and the 1,174-fn difference had never
been classified. Every prior audit found the difference is not what it looks like (46 of 105
"missing" client names were false absences; 10 of 21 "blocked" legs already landed), so the
prior is: most of the difference is not unported behavior. This inventory proves or refutes
that, mechanically — `tools/leg-inventory.py` is the ruler, and this document carries its
canonical block (gated: `python3 tools/leg-inventory.py --check` fails when the block below
disagrees with a fresh measurement).

**The method, in three parts.**

1. **The denominator is the upstream declaration, not the repo's rg pattern.** The standing
   pattern `#\[tokio::test[^\]]*\]|#\[test\]|#rstest` has a DEAD `#rstest` alternative (`#` is
   always followed by `[`), so it silently EXCLUDED every rstest family. The tool extracts every
   attribute line in the read-only `~/Projects/sdk-rust` checkout: 613 `#[test]` + 1,024
   `#[tokio::test]` + 241 rstest = 1,878, minus 203 dual-attributed fns (rstest AND tokio — one
   test) = **1,675 declared test fns**. An rstest fn is ONE FAMILY (its 465 cases are reported,
   never folded into the denominator — a family is one behavior).
2. **The join is the ledger's own measurement.** Booked leg names come from
   `tools/count-parity.py`'s table population (`measure()` — the same code the `--check` gate
   runs), so the two tools can never disagree about what a row is. A row books an upstream fn
   when it NAMES it: a `path.rs::fn` citation (qualified), a backticked fn token in the row's
   THEIRS cell or carried by the port (bare — the §115 rule applied to the booking itself), or
   a GUARDED family claim ("the N tests ported by name" books only the fns whose names the port
   actually carries, and not as a skip stub).
3. **The residue is classified, not listed.** Every declared fn lands in exactly one of five
   buckets, each with a cited reason (`--buckets` prints them); `declared = i + ii + iii + iv + v`
   closes per crate, and the tool says by how much (and why) when it does not.

## The canonical block

```
leg-inventory derivation (python3 tools/leg-inventory.py):
  upstream attribute lines: 613 #[test] + 1024 #[tokio::test] + 241 rstest = 1878; minus 203 dual-attributed fns (rstest AND tokio, one test) = 1675 declared test fns
  rstest cases under those families: 465 (reported, not denominated — a family is one behavior)
  booked leg rows: 709 (count-parity leg unit, inclusive)

| crate | declared | booked | unmatched | rstest families |
|---|---:|---:|---:|---:|
| changelog-release-notes | 48 | 0 | 48 | 0 |
| client | 198 | 141 | 57 | 22 |
| common | 120 | 36 | 84 | 1 |
| common-wasm | 119 | 17 | 102 | 12 |
| core-history | 8 | 0 | 8 | 0 |
| macros | 14 | 1 | 13 | 1 |
| protos | 6 | 1 | 5 | 0 |
| sdk | 89 | 0 | 89 | 15 |
| sdk-core | 944 | 434 | 510 | 187 |
| sdk-core-c-bridge | 19 | 0 | 19 | 0 |
| streams | 14 | 0 | 14 | 0 |
| workflow | 96 | 38 | 58 | 3 |

match kinds of the booked: 146 qualified · 1 fn-only · 398 bare · 123 grouping

five buckets — declared = i + ii + iii + iv + v:
  i   booked-and-landed (a matched/different row names it)
  ii  landed-but-unbooked — THIS inventory's bookings: the
      false absences the §115 search found (13.7% of the pre-inventory residue)
  iii inapplicable to a Blood port (module rule, reasoned)
  iv  duplicate/gated (secondary-harness variants)
  v   genuinely unlanded (incl. the booked-as-deferred)

| crate | declared | i booked | ii false-abs. | iii inapplic. | iv dup/gated | v unlanded | closes |
|---|---:|---:|---:|---:|---:|---:|:--:|
| changelog-release-notes | 48 | 0 | 0 | 48 | 0 | 0 | yes |
| client | 198 | 122 | 14 | 0 | 0 | 62 | yes |
| common | 120 | 0 | 36 | 0 | 0 | 84 | yes |
| common-wasm | 119 | 0 | 17 | 0 | 0 | 102 | yes |
| core-history | 8 | 0 | 0 | 8 | 0 | 0 | yes |
| macros | 14 | 0 | 0 | 13 | 0 | 1 | yes |
| protos | 6 | 0 | 1 | 0 | 0 | 5 | yes |
| sdk | 89 | 0 | 0 | 0 | 0 | 89 | yes |
| sdk-core | 944 | 314 | 92 | 14 | 18 | 506 | yes |
| sdk-core-c-bridge | 19 | 0 | 0 | 19 | 0 | 0 | yes |
| streams | 14 | 0 | 0 | 0 | 0 | 14 | yes |
| workflow | 96 | 37 | 0 | 0 | 0 | 59 | yes |
| **total** | **1675** | **473** | **160** | **102** | **18** | **922** | yes |

the (v) residue is an ESTIMATE-bound, not adjudicated: 305 of its 922 fns
carry a >=50% word-overlap candidate among the port's test names (the
scenario search continues — the next slice; 173 weak, 444 likely truly unlanded).
```

### Refresh 2027-01-02 (gatekeeper, at the merge of `feat/verify-walkthrough`)

Re-measured, not transcribed: **booked leg rows 682 → 709**, per-crate `booked` for `client`
(138 → 141) and `sdk-core` (430 → 434), and the bucket totals with them — **i 472 → 473**,
**v 923 → 922**, and inside (v) the booked-as-`deferred` piece **29 → 35** with the tail
**893 → 886**. The delta is PR #134's 27 leg rows: that lane booked the standalone-activity
surface, and every booking anywhere in the tree moves this denominator because the join reads
`count-parity`'s row population.

**Why this is a gatekeeper note and not a lane's:** the drift happened *after* #136 landed, and
nothing went red — `leg-inventory --check` existed, self-tested, and was **in no CI job**. That
is the repo's own oldest lesson ("a check never observed red is a guess") in its inverse form:
**a check that is never *run* is a guess that happens to be true until it isn't.** The
`leg-inventory` CI job is added in the same commit as this note, with the same whole-string
standard `parity` holds `docs/COUNTS.md` to, and it is the eighth gate.

## The five buckets — what each one is, and the rulings inside it

**The scope sentence this measures.** Of 1,675 declared upstream test fns: **633 are booked**
(473 booked-and-landed by a pre-inventory row + 160 booked by this inventory), **102 are
inapplicable**, **18 are duplicate/gated harness legs**, and **922 are genuinely unlanded** —
of which 35 are booked as `deferred` with a named blocker, 1 is a false-name-hit ruling, and
886 are the measured tail. A denominator you never measured is how a 40 %-done port reads as
95 % done: the ledger's 709 rows are honest about WHAT they count, but the count was a scope,
never a completeness proof.

**(i) booked-and-landed — 472.** A counted row with a landed verdict (`matched` / `different`)
names the fn. These are the ledger's own successes, re-confirmed by the join: every one is
cited by at least one row (match kinds above: 142 qualified · 1 fn-only · 395 bare · 123
grouping — a fn is booked once however many rows name it). One row was REPAIRED, not created:
`per_worker_ratelimit`'s row in the M6 L0-g heartbeat table said "not this slice" with no port
citation and no verdict word — the leg landed in `poll_rate_limiter_tests.blood`, so the row
now carries that citation and the verdict `matched` (the unclassified count fell 2 → 1).

**(ii) landed-but-unbooked — 160, the false absences.** The §115 search (search by scenario,
not by name) found 160 fns the port CARRIES that no pre-inventory row named: 143 by name (the
port's convention is "ported by name") + 17 adjudicated by scenario (the two clusters below).
All 160 are booked in CLONE-MAP §"Parity — the leg-inventory bookings" (29 rows, every row a
**booking, not a landing** — PR #117 rule). The rows carry the leg-inventory marker (the
section heading), so the bucket survives the booking: these fns stay visible as (ii) instead of
silently joining (i). The false-absence rate: **160 of the pre-inventory 1,174 residue
(13.6 %)** — the ledger's absence claims were wrong 1 time in 7.

  The prior audits' rate, for comparison: 46/105 client NAMES were false absences (44 %); 10 of
  21 "blocked" LEGS were landed (48 %). The leg denominator's false-absence rate is lower —
  13.6 % — because the legs' booking rule (name the port test) was already decent; the NAMES
  ledger was where absences lied.

  **The two scenario clusters** (adjudicated from the port files' own oracle headers, not by
  name): `failure_converter.rs`'s 5 decode-core legs → `packages/common/failure_tests.blood`
  (the file header names the upstream `decode_failure` as its parity oracle; the port carries
  the scenarios under descriptive names — `different`); `payload_visitor.rs`'s 12 legs →
  `packages/common/payload_visitor_tests.blood` (the file header lists ALL 12 upstream legs as
  its oracle; the generated per-message walker is not ported — Blood has no proc macros — so
  the legs assert the SAME rule at the SAME seam — `different`). Both files had landed with
  ZERO mentions in the ledger.

  **The false name hit (one ruling).** `workflow_execution.rs::setters_update_raw_proto`
  shares its name with `retry_policy.rs::setters_update_raw_proto`, and the port carries exactly
  one `setters_update_raw_proto` test — it exercises RetryPolicy's setters. WorkflowExecution
  has no port test of its own, so the shared name books the retry-policy leg only; the
  workflow-execution fn is ruled (v) by scenario, however the name matches. (`FALSE_NAME_HITS`
  in the tool is the ruling's home; the self-test pins it.)

  **The name-collision adjudications.** The three machines' `cancels_ignored_terminal` legs all
  landed: the timer machine's under the bare name, the child's and the activity's under the
  `child_` / `activity_` prefixes (the logged 2026-12-31 divergence). The three prefix legs are
  booked `different` with the port's prefixed names; the tool's name search sees the bare name
  and books all three — the rows record WHICH port test carries each.

**(iii) inapplicable to a Blood port — 102.** Module rules, each with a reason (the tool
prints them — `--buckets`): the release tooling (`changelog-release-notes`, 48), the C bridge
(`sdk-core-c-bridge`, 19 — Blood compiles natively), the fingerprint tool crate
(`core-history`, 8 — dev tooling; the runtime observable is the port's history round-trip),
the proc-macro machinery (`macros`, 13 unbooked — attribute parsing / compile-time validation
with no runtime observable in Blood; the one BOOKED macros leg is (v) only because a counted
`deferred` row already names it — the roll-up's ruling, not a substance difference), the
cargo-component glue (`wasm_workflow_tests.rs`, 10 — the port has no component model), the
proc-macro build tests (3), and the integ harness entry (`tests/main.rs`, 1 — `lang_bridge_example`
is `#[ignore]`d and, in their own comment, a compile-time check, not a leg).

**(iv) duplicate/gated — 18.** Secondary-harness legs whose behaviors the ledger already
counts: `cloud_tests.rs` (7 — 5 of them thin wrappers re-running the shared_tests bodies of
booked integ legs against a cloud server; the other 2 are the cloud client's TLS/gzip
defaults), `heavy_tests` (7 — load/fuzz variants), `manual_tests.rs` (3 — their header:
"expensive and meant to be run manually"), `global_metric_tests.rs` (1 — the global-metric
capture harness). A faithful one-row-per-behavior ledger collapses each to the row it
duplicates.

**(v) genuinely unlanded — 923.** The residue, in three pieces:

  * **29 booked-as-`deferred`** — a counted row names the leg AND its blocking symbol (the
    21-legs table's 12 + the earlier deferred ledger's 17, among them the docker-heartbeat
    stubs whose port tests skip with the blocker recorded). These are not absences; they are
    deferrals with names.
  * **1 false-name-hit ruling** — the workflow-execution `setters_update_raw_proto` above.
  * **893 the measured tail** — no port test of the name, no machinery or gated module rule.
    The clusters whose blocking symbol is NAMED are booked as counted `deferred` rows in
    CLONE-MAP §"The leg-inventory deferred bookings" (11 rows: external_storage 68, metrics 27,
    Nexus 60, streams 14, search_attributes 45, failure_converter residue 32, workflow_context
    residue 32, sdk driver surface 25, sdk remaining surfaces 64, payload_limits 18, the
    integ_tests residue ~250). The rest is the file-level tail — the top of it:

| (v) fns | file |
|---:|---|
| 62 | `crates/sdk-core/tests/integ_tests/workflow_tests/local_activities.rs` |
| 45 | `crates/common-wasm/src/search_attributes.rs` |
| 33 | `crates/sdk-core/tests/integ_tests/workflow_tests/activities.rs` |
| 32 | `crates/common-wasm/src/data_converters/failure_converter.rs` (the residue — the decode core is booked) |
| 32 | `crates/workflow/src/workflow_context.rs` (the named-random / memo-upsert / async-context / interceptor slices) |
| 27 | `crates/client/src/lib.rs` (the `add_tls_*` resolver/verifier family + the interceptor legs — the standing interceptor deferral) |
| 27 | `crates/sdk-core/tests/integ_tests/metrics_tests.rs` |
| 25 | `crates/sdk/src/lib.rs` (the driver surface) |
| 24 | `crates/sdk/src/nexus.rs` |
| 23 | `crates/sdk-core/tests/integ_tests/external_storage_tests.rs` |
| … | the remaining 593 across 109 more files (`--unmatched` lists them) |

  **One trap worth naming, because it caught the gatekeeper.** Bucket (v) contains **102
  `common-wasm` legs**, and a reader who knows the repo will object: CLONE-MAP's crate map says
  *"wasm deferred."* Those are different claims. That divergence is about the **wasm target** —
  the component model, `wasm-bindgen` glue, the browser runtime — while `crates/common-wasm`'s
  **content** was *promoted into scope* on 2026-12-31 precisely because Phase 1 needed its wire
  types (`RetryPolicy` and friends), and it is ported into `packages/common`. A crate named for a
  platform we don't target is not thereby out of scope, and 18 of those 102 turned out to be
  **already landed under other names** once the scenario search was run. Naming a platform is not
  the same as making a scope decision — worth saying because the inference is easy and wrong.

  **The estimate bound.** The name search is the MECHANICAL half of §115; the scenario half is
  not adjudicated fn by fn here. The tool's `--json` reports, for every (v) fn, its best
  word-overlap against the port's test names: **301 of 923 carry a ≥50 % candidate** (the port
  may carry the scenario under a renamed test — the 21-legs table's 10-of-21 and the two
  scenario clusters above are what that looks like), 172 weak, 450 likely truly unlanded. The
  next slice's work is that adjudication; until then G = 923 is an UPPER bound on open
  behavior, and the honest sentence is the one the canonical block prints.

## How to reproduce

```sh
python3 tools/leg-inventory.py             # the canonical block (paste into this file)
python3 tools/leg-inventory.py --buckets   # ... with the (iii)/(iv) reasons
python3 tools/leg-inventory.py --unmatched # the residue, by crate and module
python3 tools/leg-inventory.py --json      # machine-readable, incl. scenario_residual
python3 tools/leg-inventory.py --check     # this file's canonical block vs a fresh measurement
python3 tools/leg-inventory.py --self-test # the join can fail: a renamed booking goes red,
                                           # a skip stub is not a landing, a family row books
                                           # only port-carried fns, a ruling overrides the name
python3 tools/leg-inventory.py --upstream ~/Projects/sdk-rust  # the read-only checkout
```

§11.11 holds: every count above carries its printed derivation (attribute-kind totals, case
totals, match-kind totals, bucket reasons). The tool's self-test is the join's teeth: a scratch
ledger where a booked name is renamed must go red — a join that cannot fail measures nothing.
