# The leg inventory — the denominator, measured (2027-01-02, branches `feat/leg-inventory` + `feat/leg-adjudication`)

> **Refresh note (2027-01-02, branch `feat/leg-adjudication`).** The scenario half of §115 is
> now adjudicated, not estimate-bound: this lane worked the ≥70% TOP band whole (83 fns) plus a
> deterministic every-8th spread sample of the 50–70% band (28 of its 222) — **111 of the 305**
> ≥50%-candidate fns — and booked every outcome as a counted CLONE-MAP row (§"Parity — the
> leg-adjudication bookings" + its deferred sibling). The canonical block, the bucket table, the
> (v) breakdown and the G figure below are re-measured at the merged tip; the per-band conversion
> rates are in the (v) section. `leg-inventory.py --check` is green again.

**The question.** "How done is the port?" had no measured answer. `tools/count-parity.py`
books **849 leg rows** (the ledger's own unit — 810 when this inventory started) and the
upstream SDK declares **1,675 test functions** — nearly twice the ledger's denominator — and
the ~826-fn difference had never been classified. Every prior audit found the difference is not what it looks like (46 of 105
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
  booked leg rows: 849 (count-parity leg unit, inclusive)

| crate | declared | booked | unmatched | rstest families |
|---|---:|---:|---:|---:|
| changelog-release-notes | 48 | 0 | 48 | 0 |
| client | 198 | 144 | 54 | 22 |
| common | 120 | 40 | 80 | 1 |
| common-wasm | 119 | 66 | 53 | 12 |
| core-history | 8 | 0 | 8 | 0 |
| macros | 14 | 1 | 13 | 1 |
| protos | 6 | 1 | 5 | 0 |
| sdk | 89 | 1 | 88 | 15 |
| sdk-core | 944 | 516 | 428 | 187 |
| sdk-core-c-bridge | 19 | 0 | 19 | 0 |
| streams | 14 | 0 | 14 | 0 |
| workflow | 96 | 41 | 55 | 3 |

match kinds of the booked: 288 qualified · 3 fn-only · 397 bare · 122 grouping

five buckets — declared = i + ii + iii + iv + v:
  i   booked-and-landed (a matched/different row names it)
  ii  landed-but-unbooked — THIS inventory's bookings: the
      false absences the §115 search found (20.9% of the pre-inventory residue)
  iii inapplicable to a Blood port (module rule, reasoned)
  iv  duplicate/gated (secondary-harness variants)
  v   genuinely unlanded (incl. the booked-as-deferred)

| crate | declared | i booked | ii false-abs. | iii inapplic. | iv dup/gated | v unlanded | closes |
|---|---:|---:|---:|---:|---:|---:|:--:|
| changelog-release-notes | 48 | 0 | 0 | 48 | 0 | 0 | yes |
| client | 198 | 122 | 16 | 0 | 0 | 60 | yes |
| common | 120 | 0 | 40 | 0 | 0 | 80 | yes |
| common-wasm | 119 | 44 | 19 | 0 | 0 | 56 | yes |
| core-history | 8 | 0 | 0 | 8 | 0 | 0 | yes |
| macros | 14 | 0 | 0 | 13 | 0 | 1 | yes |
| protos | 6 | 0 | 1 | 0 | 0 | 5 | yes |
| sdk | 89 | 0 | 0 | 0 | 0 | 89 | yes |
| sdk-core | 944 | 314 | 152 | 14 | 16 | 448 | yes |
| sdk-core-c-bridge | 19 | 0 | 0 | 19 | 0 | 0 | yes |
| streams | 14 | 0 | 0 | 0 | 0 | 14 | yes |
| workflow | 96 | 37 | 1 | 0 | 0 | 58 | yes |
| **total** | **1675** | **517** | **229** | **102** | **16** | **811** | yes |

the (v) residue is an ESTIMATE-bound, banded by best word-overlap against the port's test names:
  >=70% TOP band: 28 · 50-70% strong: 187 · 34-50% weak: 167 · <34%: 429
  (215 of 811 carry a >=50% candidate — the scenario half of §115, adjudicated top-band-first)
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

### Refresh 2027-01-02 (branch `feat/search-attributes`)

Re-measured, not transcribed: **booked leg rows 810 → 849** — this lane adds the 44 counted
legs of the `search_attributes` module (CLONE-MAP §"The `search_attributes` module") and
retires the FIVE stale rows they supersede (the leg-inventory `search_attributes` cluster row
+ the four leg-adjudication named-deferred rows whose blockers landed). Per-crate `booked`
for `common-wasm` moves **26 → 66** and `unmatched` **93 → 53**.

The bucket totals with them — **i 473 → 517**, **v 855 → 811**, (ii) steady at **229**: the
44 landed legs are booked by this lane's rows, which carry NO inventory marker, so they land
in (i) — booked-and-landed by a counted row — not in (ii); and inside (v) the
booked-as-`deferred` piece falls **68 → 64** (the four named-deferred rows retire with their
blockers) with the measured tail **786 → 746**. The (v) file table loses
`search_attributes.rs` (0 of its 45 fns remain in (v) — 44 booked-and-landed here, and
`decode_garbage_json_data` sits in (ii) by the standing leg-adjudication row); the
"remaining … across … more files" figure is unchanged at 549 / 107 because the 44 left the
LISTED rows, not the tail's shape. G's post-booking bands: ≥70% TOP **28**, 50–70% **187**,
34–50% **167**, <34% **429** (215 of 811 carry a ≥50% candidate).

## The five buckets — what each one is, and the rulings inside it

**The scope sentence this measures.** Of 1,675 declared upstream test fns: **746 are booked**
(517 booked-and-landed by a counted row with a landed verdict + 229 booked as false absences by
this inventory and the scenario adjudication), **102 are inapplicable**, **16 are duplicate/gated
harness legs**, and **811 are genuinely unlanded** — of which 64 are booked as `deferred` with a
named blocker, 1 is a false-name-hit ruling, and 746 are the measured tail. A denominator you never
measured is how a 40 %-done port reads as 95 % done: the ledger's rows are honest about WHAT
they count, but the count was a scope, never a completeness proof.


**(i) booked-and-landed — 517.** A counted row with a landed verdict (`matched` / `different`)
names the fn. These are the ledger's own successes, re-confirmed by the join: every one is
cited by at least one row (match kinds above: 288 qualified · 3 fn-only · 397 bare · 122
grouping — a fn is booked once however many rows name it). The 44 `search_attributes` legs are
the newest members — booked by their own lane's counted rows (no inventory marker), the (i)
shape a lane's own bookings take. One row was REPAIRED, not created:
`per_worker_ratelimit`'s row in the M6 L0-g heartbeat table said "not this slice" with no port
citation and no verdict word — the leg landed in `poll_rate_limiter_tests.blood`, so the row
now carries that citation and the verdict `matched` (the unclassified count fell 2 → 1).

**(ii) landed-but-unbooked — 229, the false absences.** The §115 search (search by scenario,
not by name) found 160 fns the port CARRIES that no pre-inventory row named: 143 by name (the
port's convention is "ported by name") + 17 adjudicated by scenario (the two clusters below).
The scenario adjudication (`feat/leg-adjudication`) then added **69 more**: 67 fns the
top+mid-band bookings moved out of (v) — every one a counted row in CLONE-MAP §"Parity — the
leg-adjudication bookings" — plus 2 namesakes (the cloud_tests variants of `grpc_compression`
+ `grpc_message_too_large_test`) that the fn-only join moved from (iv) to (ii). All 229 are
booked by the leg-inventory / leg-adjudication sections (every row a **booking, not a landing**
— PR #117 rule). The rows carry the inventory marker (the section heading), so the bucket
survives the booking: these fns stay visible as (ii) instead of silently joining (i). The
false-absence rate: **229 of the 1,094-fn residue (20.9 %)** — the ledger's absence claims were
wrong about 1 time in 5, up from 13.6 % because the scenario adjudication found 69 more. (The
rate ROSE 20.2 % → 20.9 % in the search-attributes lane without a single new false absence:
the 44 booked legs shrank the denominator — (ii) stayed 229.)

  The prior audits' rate, for comparison: 46/105 client NAMES were false absences (44 %); 10 of
  21 "blocked" LEGS were landed (48 %). The leg denominator's false-absence rate — 20.2 % after the scenario adjudication,
  13.6 % before it — is still below the NAMES ledger's 44 %: the legs' booking rule (name
  the port test) was already half-decent, and the NAMES ledger was where absences lied. The
  adjudication closed much of that gap — the scenario search is where the remaining false
  absences (the renamed / re-homed legs) were found. The rate now stands at 20.9 % (the
  denominator shrank under the search-attributes bookings; the numerator did not move).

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

**(iv) duplicate/gated — 16.** Secondary-harness legs whose behaviors the ledger already
counts: `cloud_tests.rs` (5 — three are thin wrappers re-running the shared_tests bodies of
booked integ legs against a cloud server; the other 2 are the cloud client's TLS/gzip defaults.
The two grpc wrappers — `grpc_compression` + `grpc_message_too_large_test` — were booked
fn-only into (ii) by the scenario adjudication, so this bucket fell 18 → 16), `heavy_tests`
(6 — load/fuzz variants), `manual_tests.rs` (3 — their header: "expensive and meant to be run
manually"), `global_metric_tests.rs` (1 — the global-metric capture harness), `fuzzy_workflow.rs`
(1 — the fuzzy harness). A faithful one-row-per-behavior ledger collapses each to the row it
duplicates.

**(v) genuinely unlanded — 811.** The residue, in three pieces:

  * **64 booked-as-`deferred`** — a counted row names the leg AND its blocking symbol. The
    inventory's standing deferred ledger (the 21-legs table + the earlier deferred rows + the
    leg-inventory deferred bookings) plus this lane's 33 net-new leg-adjudication deferrals —
    among them the docker-heartbeat stubs whose port tests skip with the blocker recorded, and
    the named-symbol deferrals (the Nexus machine, the client `reset_workflow_execution`, the
    DNS-LB / SharedReplaceable / transfer-types / plugin / ephemeral-server surfaces). These are
    not absences; they are deferrals with names.
  * **1 false-name-hit ruling** — the workflow-execution `setters_update_raw_proto` above.
  * **746 the measured tail** — no port test of the name, no machinery or gated module rule.
    The clusters whose blocking symbol is NAMED are booked as counted `deferred` rows in
    CLONE-MAP §"The leg-inventory deferred bookings" + §"The leg-adjudication deferred bookings"
    (external_storage, metrics, Nexus, streams, failure_converter residue, workflow_context
    residue, sdk driver surface, the integ_tests residue, and the named-symbol deferrals —
    `search_attributes` LEFT this list in the search-attributes lane: its cluster row is
    retired and its 44 legs are booked-and-landed). The rest is the file-level tail — the top
    of it:

| (v) fns | file |
|---:|---|
| 51 | `crates/sdk-core/tests/integ_tests/workflow_tests/local_activities.rs` |
| 32 | `crates/common-wasm/src/data_converters/failure_converter.rs` (the residue — the decode core is booked) |
| 31 | `crates/workflow/src/workflow_context.rs` (the named-random / memo-upsert / async-context / interceptor slices) |
| 26 | `crates/client/src/lib.rs` (the `add_tls_*` resolver/verifier family + the interceptor legs — the standing interceptor deferral) |
| 26 | `crates/sdk-core/tests/integ_tests/metrics_tests.rs` |
| 25 | `crates/sdk/src/lib.rs` (the driver surface) |
| 24 | `crates/sdk/src/nexus.rs` |
| 24 | `crates/sdk-core/tests/integ_tests/workflow_tests/activities.rs` |
| 23 | `crates/sdk-core/tests/integ_tests/external_storage_tests.rs` |
| … | the remaining 549 across 107 more files (`--unmatched` lists them) |

  **One trap worth naming, because it caught the gatekeeper.** Bucket (v) still contains **56
  `common-wasm` legs** (100 before the search-attributes lane), and a reader who knows the repo
  will object: CLONE-MAP's crate map says
  *"wasm deferred."* Those are different claims. That divergence is about the **wasm target** —
  the component model, `wasm-bindgen` glue, the browser runtime — while `crates/common-wasm`'s
  **content** was *promoted into scope* on 2026-12-31 precisely because Phase 1 needed its wire
  types (`RetryPolicy` and friends), and it is ported into `packages/common`. A crate named for a
  platform we don't target is not thereby out of scope, and **19 common-wasm legs turned out to
  be already landed under other names** once the scenario search + adjudication was run (they
  sit in bucket (ii), not here). Naming a platform is not the same as making a scope decision —
  worth saying because the inference is easy and wrong.

  **The scenario half — adjudicated (feat/leg-adjudication).** The name search is the
  MECHANICAL half of §115; the scenario half is now adjudicated for the top of the bands. The
  tool's `--candidates` / `--json` report, for every (v) fn, its best word-overlap against the
  port's test names, banded: ≥70% TOP / 50–70% strong / 34–50% weak / <34%. This lane
  worked the bands TOP-FIRST: the whole ≥70% band (**83 fns** at the merged tip) plus a
  deterministic every-8th spread sample of the 50–70% band (**28 of its 222**) — **111 fns
  adjudicated**, each ruled landed-matched / landed-different / partial / not-landed on BOTH
  sides (the upstream test body in the read-only sdk-rust and the port test), and booked as a
  counted CLONE-MAP row (§"Parity — the leg-adjudication bookings" + its deferred sibling):

  | band | adjudicated | matched | different | partial | not-landed | full-landing | booked |
  |---|---:|---:|---:|---:|---:|---:|---:|
  | ≥70% TOP | 83 | 12 | 17 | 25 | 29 | 34.9 % | 65.1 % |
  | 50–70% (28-fn sample) | 28 | 0 | 0 | 13 | 15 | 0 % | 46.4 % |

  "full-landing" = (matched + different) / adjudicated; "booked" = (matched + different +
  partial) / adjudicated — a partial books as a `different` row (the port carries the scenario,
  partially, under a renamed / re-homed / layer-shifted test) and leaves (v). The headline:
  **the word-overlap heuristic is a strong POSITIVE predictor at ≥70% (65 % of top-band
  candidates have a port carrier) and degrades sharply at 50–70% (46 %, and 0 % full)** — in
  11 of the 13 mid-band partials the carrying test cites a DIFFERENT upstream oracle (the
  overlap found the NEIGHBOUR, not the leg). The false-friend shape is real even at the top:
  short upstream names hit 1.00 overlap with an unrelated port name, and several top-band
  "candidates" were the port test of ANOTHER upstream file's fn.

  G (the genuinely-unlanded residue) fell **922 → 855**: 67 fns landed-booked out of (v), and a
  further 33 moved tail → booked-as-deferred. The search-attributes lane fell it further,
  **855 → 811** (the 44 module legs). The remaining (v) is estimate-bound again — the
  tool's POST-booking bands: ≥70% TOP **28**, 50–70% **187**, 34–50% **167**, <34% **429**
  (215 of 811 carry a ≥50% candidate). The top band's 28 ARE the not-landed rulings above; the
  next slice's work is the 50–70% band's full adjudication (187 fns, of which the adjudication
  lane sampled 28).

## How to reproduce

```sh
python3 tools/leg-inventory.py             # the canonical block (paste into this file)
python3 tools/leg-inventory.py --buckets   # ... with the (iii)/(iv) reasons
python3 tools/leg-inventory.py --unmatched # the residue, by crate and module
python3 tools/leg-inventory.py --candidates    # the (v) residue's scenario candidates,
                                               #   descending, banded (N caps; -1 all)
python3 tools/leg-inventory.py --json      # machine-readable, incl. scenario_candidates
python3 tools/leg-inventory.py --check     # this file's canonical block vs a fresh measurement
python3 tools/leg-inventory.py --self-test # the join can fail: a renamed booking goes red,
                                           # a skip stub is not a landing, a family row books
                                           # only port-carried fns, a ruling overrides the name
                                           # search, the candidate banding can fail
python3 tools/leg-inventory.py --upstream ~/Projects/sdk-rust  # the read-only checkout
```

§11.11 holds: every count above carries its printed derivation (attribute-kind totals, case
totals, match-kind totals, bucket reasons). The tool's self-test is the join's teeth: a scratch
ledger where a booked name is renamed must go red — a join that cannot fail measures nothing.
