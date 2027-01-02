# Parity roll-up

Counted 2027-01-01 from [CLONE-MAP.md](CLONE-MAP.md) at `ecfcc1b`, plus the
lint/README commits on `feat/m7-docs`. Rows were not edited to make the totals
add up. Where a later sprint flipped a row and left the earlier cell alone,
both facts are kept.

**M7 bookkeeping pass (2027-01-01, `main` @ `51d0245`).** This document was
re-checked against the tree at `51d0245` and five inconsistencies were closed
or explained. What changed and what did not:

- The 30 contemporaneous status tables and their 339 rows are **unchanged** — the
  totals below still say `ecfcc1b`, and they still do.
- **One table was added**: the M6 Lane 1 parity table, **reconstructed** on
  2027-01-01 from the PR #31 commits and the CLONE-MAP sections the lane's work
  landed in. It is counted on its own line and in its own total so it never
  contaminates the contemporaneous total.
- The 73 unmarked rows are now **categorized** by *why* they are unmarked, and
  **all 73 carry a `status` cell** in the CLONE-MAP: 59 matched · 13 different ·
  1 deferred. The rows whose marking rests on an inference rather than on the
  CLONE-MAP's own explicit statement are listed in an appendix that asks the
  lane owner, rather than guessed.
- The `~378` vs `386` plan discrepancy is **explained**: the §5 table's column
  sums to 386, the total cell says 378, and the 8-test gap is **lane 4**
  (the table's `~54` vs the subsection's `~46`, where 46 excludes the
  `worker/mod.rs` 8). It was internal to the plan's first commit `d106654` —
  not double-counting, not drift between sprints.
- The PR #16 closed-unmerged fact is **verified** against `gh`, and the merge
  count is restated for `51d0245`.
- The `841 offline` sentence is **explained** — it was a declaration count at
  an earlier commit, not a pass count.

See each section for the detail. The original numbers were not rewritten.

**Drift pass (2027-01-01, `bb24de2`, branch `feat/drift-fixes`).** The
[ledger-audit](../docs/LEDGER-AUDIT.md) (§2 C8, §6a, §6e) flagged four numbers in this
document that read as current but were not. All four were re-derived and fixed here; no
code changed.

- **The status-table total row** (§"Status tables") said **339 rows / 270 / 55 / 13 / 1**
  while the 31 visible body rows summed to **379 / 308 / 57 / 13 / 1** — an internal
  arithmetic contradiction. Both figures were legitimate at their own scope, and the
  document already drew that distinction: the **339** is the **contemporaneous** total
  (the 30 tables that existed at `ecfcc1b`), the **379** is the **inclusive** total (those
  30 plus the reconstructed Lane 1 table). The reconstructed row sat *inside* the 30-row
  body, so the body did not sum to the total. It now has **its own block below the
  total**, and each total sums the rows above it. The two scopes are labelled inline
  and in a table of their own.
- **"924 declarations at HEAD"** (§"Suite arithmetic") → **1037** at `bb24de2`, with
  `blood test` giving **991 passed / 46 skipped / 0 failed**. The `51d0245` figures are
  kept as the dated snapshot they are.
- **"48 `std.test.skip` call sites"** → **50** (the skips are 46 today).
- **"73 PRs, 72 merged, 1 closed-unmerged"** → **84 PRs, 83 merged, 1 closed-unmerged
  (#16)** at `bb24de2`. The *structure* is unchanged. A note now records the **`gh`
  paging trap** — the naive `gh pr list --state merged --json number --jq length`
  returns **30**, not 83, because `--jq length` counts the *page*, not the result set.

## How a row was counted

A **status table** is a CLONE-MAP markdown table whose last cell is
`matched`, `different`, or `deferred` (a leading `**` or `already ` is
stripped; `matched — note` counts as matched). Two rows in those tables are
**unclassified**: they explain an exclusion (`not this slice`, `not
sticky-specific`) and are not a verdict.

### What a row is

A status-table row is not always an upstream test leg. The unit is the
table's **header**, not the prose of the cell. `tools/count-parity.py`
classifies every status table that way:

- **leg** — a header cell is `their leg`, `their test`, or `leg` (a
  parenthetical is the same signal: `their leg (…)`). A leading `#` is an
  index, not a unit; if a later cell carries one of those words, the table
  is a leg table. Every counted status table in the tree except one is a
  leg table.
- **name** — a header cell is `upstream name`. **Three tables** at this measurement:
  CLONE-MAP §"The ledger — every remaining name (21 of 89)"
  (`| upstream name | status |`, **21** rows, every one `deferred`), §"The ledger — every one of
  the 105 names" (**90** rows: 43 `matched`, 7 `different`, 40 `deferred`), and §"Names ported
  under their own name" (**15** rows, all `matched`). **21 + 90 + 15 = 126 name rows.** These are
  public API type names (`CoreMeter`, `CustomMetricAttributes`, …), **not** newly deferred tests.
  The ledger rows themselves were not edited — they are fine. The roll-up was what mixed the units.
  *(The reading of "one table" is the `feat/client-names` lane's, before the 105-name ledger and
  the own-name table landed; the roll-up has counted three name tables since, and the per-unit
  lines in the canonical block above are what the tool measures.)*
- **neither** — a header that matches neither pattern is listed as
  unclassified-unit and is **not** counted as legs. A bare `#` with no unit
  word is ambiguous, defaults to leg, and is listed rather than bucketed
  silently. The current tree has neither exception.

The two aggregate scope lines stay the sum of every counted status table, so
the form CI already quotes does not change meaning underneath a reader. They
are not a leg count. The split at this measurement:

- inclusive **rows are 936 = 810 leg rows + 126 name rows**
- inclusive **deferred is 142 = 81 legs + 61 names**
- contemporaneous is the same split minus the reconstructed Lane 1 table
  (40 leg rows, none of them deferred): **896 = 770 leg rows + 126 name
  rows**, and the same **142 = 81 + 61** deferred

A reviewer who asks why `deferred` is large gets that number: **61 of the 142 are
names**, from **three** tables — CLONE-MAP §"The ledger — every remaining name (21 of
89)" (21 rows, all `deferred`), §"The `temporalio-client` surface — the 105 unexamined
names, ledgered" (**90** rows: 43 `matched`, 7 `different`, 40 `deferred`) and §"Names
ported under their own name" (**15** rows, all `matched`). **21 + 90 + 15 = 126 name
rows, 58 matched + 7 different + 61 deferred.** The 105-name table landed 2027-01-02
(PR #125, `e5a750b`) and it is **not** 105 more deferrals: **46 of its 105 rows are
ported** (43 `matched`, and 3 of the 46 audited as `different` because a stated
capability is missing — the client crate's names the port serves under a different
name or shape) and **40 ride a standing deferral** — a figure later audits cut to 61
net, so the sentence that used to lead with "80 of 120" now leads with 61 of 142. The
remaining **81 deferred legs** are
mostly `feat/leg-adjudication`'s: 34 bookings that name a blocking symbol, added to the
**47** the earlier lanes had already counted (**40** from `feat/leg-inventory` + **7**
from `feat/unbooked-legs`) — **47 + 34 = 81**. The older caveat — rows are sums of rows,
not unique upstream tests — covers a leg cited twice. It does not cover a
mixed unit. `--totals` prints the two aggregate lines and then the per-unit
lines; `--check` rejects a document whose unit sub-counts are wrong even
when their sum still matches the aggregate. That is the failure a mixed-unit
table would otherwise hide.

**The leg denominator, measured (2027-01-02, `feat/leg-inventory` + `feat/leg-adjudication`).**
`tools/leg-inventory.py` joins every declared upstream test fn against the ledger's booked rows:
**1,675 declared · 702 booked (473 landed-by-verdict + 229 booked by this inventory and the
scenario adjudication) · 102 inapplicable · 16 duplicate/gated · 855 genuinely unlanded**.
[docs/LEG-INVENTORY.md](LEG-INVENTORY.md) carries the canonical block and the five-bucket table;
`--check` gates it. The 229 booked-by-this-inventory legs are the §115 search's false absences —
**229 of the 1,134-fn residue = a 20.2 % false-absence rate** (the pre-adjudication reading was
160 of the pre-inventory 1,174 = 13.6 %) — booked in CLONE-MAP §"Parity — the leg-inventory
bookings" + §"Parity — the leg-adjudication bookings" (a booking, not a landing; the adjudication
half worked the ≥70 % word-overlap band WHOLE + a 50–70 % spread sample, 111 fns, and converted
67 of them out of the residue). The **68 deferred legs are the known-unlanded BOOKED set** (each
naming its blocking symbol), but they were never the whole LEG set: the 855 residue is **68
booked-as-deferred + 786 with no port test of that name + 1 §115 false-name-hit ruling**.

**And 855 is an upper bound, not a floor.** The tool bands the residue by best word-overlap
against the port's test names, and the adjudication **tested those bands**: the ≥70 % band
converted **34.9 %** to full landings, the 50–70 % band converted **0 %** — 13 partial, 15
not-landed, **zero** landed, because in 11 of the 13 the carrying test cites a **different**
upstream oracle (the overlap found the neighbour, not the leg). The tool's post-booking bands are
**≥70 % TOP 29 · 50–70 % 209 · 34–50 % 173 · <34 % 444**, of which **238 of the 855** carry a
≥50 % candidate — so **127 are still un-adjudicated**, and the mid band needs a *different*
method (reading the upstream oracle against the port's, side by side), not more overlap. Quoted
from `python3 tools/leg-inventory.py --json`; banked in
[docs/LEDGER-AUDIT.md](LEDGER-AUDIT.md) §11.21.
Before that pass the roll-up said **17 deferred leg rows** while **21 upstream legs named
as blocked or unportable in the non-counted blocker tables appeared in NO counted row**: the
headline was accurate about what it measured and smaller than the honest denominator, in the
flattering direction. Two tables then booked them (CLONE-MAP §"Parity — the 21 legs the blocker
tables never counted"): **22 rows, 10 `matched` / `different` (a booking for behavior the port
already carries) + 12 `deferred` (6 core/queries + 6 macro)**. That pass moved the roll-up from
**620 → 642 leg rows** and **17 → 29 deferred legs**; this one from **642 → 682** and
**29 → 40**.

**A denominator is only honest if the search for its own omissions is
MECHANICAL.** PR #127's report — the tables that carry a leg/name header but no
`status` column, listed with the row count they would add if counted — is what
made these 21 discoverable. That is the argument for **reporting** rather than
silently recounting: a blocker inventory is not a parity table, and folding it in
would change the denominator silently. So the fix is a **booking**, not a
recount, and the booking is what makes the 21 visible. The report line stays
in the canonical block below (`status-less unit tables (not counted): 19 (167
rows would be added)`) so a future lane that adds such a table is forced to
acknowledge it. See [docs/LEDGER-AUDIT.md](LEDGER-AUDIT.md) §9 and §11.

Not folded into that total:

- File-mapping tables (`file | their source`).
- `name | status` rows whose status is `ported` (L0-k builder helpers, 9) and
  the RPC-widening table whose status is `ported` (6 RPCs, already in the
  README's 28).
- The Lane 8 stage 5 **builder field** table (`landed` / `landed subset` /
  `deferred`). It is a field inventory, not a test table. 5 landed (one of
  them `landed subset` — build-id only), 6 deferred.
- Tables headed "Parity" that have **no status cell** (notes column, or no
  status column at all). **None are left**: the 9 marked by the M7 bookkeeping
  (2027-01-01) and the 6 marked by the M3 marking lane (2027-01-02). Listed
  under "Unmarked parity tables" / "Parity tables that were NOT counted".
  Calling them matched would be smoothing.

Deferred **ledgers** (`their leg | blocked on`) are a third list. A cell that
a later sprint rewrote to `closed` / `LANDED` is a flip, not a current
deferral. A cell a later sprint contradicted without editing is a stale cell.
Neither is added on top of the status-table total.

## Status tables

| lane (CLONE-MAP heading) | matched | different | deferred | unclassified |
|---|---:|---:|---:|---:|
| M5b-2a-1 patch + upsert machines | 5 | 0 | 0 | 0 |
| M5b-2a-2 local-activity machine | 6 | 0 | 1 | 0 |
| M5b-2b update protocol | 9 | 0 | 0 | 0 |
| M5b-2b M2 queries | 7 | 0 | 0 | 0 |
| M5b-2b M3 paging carry-over | 1 | 0 | 0 | 0 |
| M5b-2b M4 live update + query | 2 | 0 | 0 | 0 |
| M5b-2b update handle | 4 | 1 | 0 | 0 |
| M6 L0-a mock poll harness | 3 | 0 | 0 | 0 |
| Cancel-workflow command machine | 4 | 0 | 0 | 0 |
| M6 L0-g activity heartbeat machinery | 13 | 0 | 0 | 1 |
| Payload limits | 6 | 0 | 0 | 0 |
| M6 L2 worker-lifecycle | 15 | 1 | 0 | 0 |
| M6 L0-c sticky queues | 3 | 2 | 3 | 0 |
| M6 Lane 1 GAP-3/4/5 | 7 | 0 | 0 | 0 |
| M6 Lane 4 activity-task core_tests | 10 | 1 | 0 | 0 |
| M6 Lane 5 client unit tests | 48 | 15 | 0 | 0 |
| M6 Lane 5b client unit tests | 9 | 16 | 0 | 0 |
| M6 Lane 3b update-protocol core_tests | 16 | 1 | 0 | 0 |
| M6 L0-j event groups | 7 | 2 | 1 | 0 |
| M6 L0-d tuner | 4 | 2 | 3 | 0 |
| M6 Lane 5c live integ | 4 | 6 | 0 | 0 |
| Schedules client surface | 34 | 7 | 2 | 0 |
| M6 Lane 3 local-activity core_tests | 17 | 0 | 0 | 0 |
| M6 Lane 8 live feature matrix | 5 | 0 | 0 | 0 |
| Poll rate limiter | 6 | 0 | 0 | 0 |
| Gap fixes 3 — dropped-completion metadata | 3 | 0 | 0 | 0 |
| Gap fixes 3 — failing-completion seam | 1 | 0 | 0 | 0 |
| Lane 8 stage 4 replay.rs | 12 | 0 | 1 | 0 |
| Lane 8 stage 5 interceptor tests | 7 | 0 | 0 | 0 |
| Worker heartbeat | 2 | 1 | 2 | 0 |
| **Total — the 30 CONTEMPORANEOUS tables** | **270** | **55** | **13** | **1** |
| *(30 tables · 339 rows — the sum of the 30 rows above)* | | | | |

**Plus the reconstructed Lane 1 table** — 1 more table, 40 more rows:

| lane (CLONE-MAP heading) | matched | different | deferred | unclassified |
|---|---:|---:|---:|---:|
| M6 Lane 1 — worker-driven core_tests (RECONSTRUCTED 2027-01-01) | 38 | 2 | 0 | 0 |

**Total — all 31 tables (contemporaneous + reconstructed): 379 rows — 308 matched ·
57 different · 13 deferred · 1 unclassified.**

**Why there are two totals, and which is which.** The two numbers are **both correct
at their own scope**, and neither is a smoothing of the other:

| scope | tables | rows | matched | different | deferred | unclassified |
|---|---:|---:|---:|---:|---:|---:|
| **contemporaneous** — the 30 tables that existed at `ecfcc1b` | 30 | **339** | **270** | **55** | **13** | **1** |
| **inclusive** — those 30 plus the reconstructed Lane 1 table | 31 | **379** | **308** | **57** | **13** | **1** |

The reconstructed Lane 1 table was **added on 2027-01-01** by the M7 bookkeeping pass
(reconstructed from PR #31's own commits + the CLONE-MAP sections the lane's work landed
in). It is **not contemporaneous** — it did not exist when the 339 rows were counted —
so it is kept in its own block, with its own line, and the 30 contemporaneous rows sum
to the contemporaneous total. The difference between the two totals is exactly that
one table: **+40 rows (38 matched + 2 different)**.

*(Re-derived 2027-01-01 at `bb24de2`: the 30 body rows sum to 339 / 270 / 55 / 13 / 1
and the 31 rows sum to 379 / 308 / 57 / 13 / 1 — so the two totals above are the two
scopes' own sums, and each is arithmetically exact. Before this pass the reconstructed
row sat INSIDE the 30-row body, so summing the visible body gave 379 while the total
row said 339 — an internal contradiction, not two scopes. The row has been moved out
of the body so each total row sums the rows above it.)*

**The L0-c row's verdict changed on 2027-01-01** (docs/API-AUDIT.md §7.8 item 2): the
`wft_poller.rs` timeout / shutdown / poll-error row's status cell was a prose note
("not sticky-specific; the existing poller tests cover the same stream behavior"),
so it counted as **unlabeled**. It now carries the verdict **different** — the three
behaviors are covered by named port tests, but upstream's `new_wft_poller` stream
wrapper is not ported. That moves one row from `unclassified` to `different`; the
matched / deferred counts are unchanged. The one remaining `unclassified` row is
L0-g's `per_worker_ratelimit` ("not this slice (rate limiter, not heartbeats)") — an
exclusion note, not a verdict, and not a row to mark.

### The 9 formerly-unmarked tables (marked 2027-01-01, M7 bookkeeping)

These 9 tables were **not** in the 30. On 2027-01-01 each was given a `status`
column in the CLONE-MAP and folded in. They are listed separately so the
contemporaneous total above is never disturbed.

| lane (CLONE-MAP heading) | matched | different | deferred | unclassified |
|---|---:|---:|---:|---:|
| M6 L0-b run cache | 20 | 1 | 0 | 0 |
| M6 L0-i replay worker | 6 | 2 | 0 | 0 |
| M6 Lane 7 WorkflowReplayer | 7 | 1 | 0 | 0 |
| Lane 8 stage 1 timer lang | 4 | 2 | 0 | 0 |
| Lane 8 stage 2a+2b signals + queries | 7 | 1 | 1 | 0 |
| Lane 8 stage 2c updates | 5 | 0 | 0 | 0 |
| Lane 8 stage 2d cancellation | 3 | 6 | 0 | 0 |
| Lane 8 stage 2e patches | 5 | 0 | 0 | 0 |
| Lane 8 stage 2c replay + live | 2 | 0 | 0 | 0 |
| **Total (9 tables, 73 rows)** | **59** | **13** | **1** | **0** |

**Everything the roll-up knows, at `51d0245` + the M7 submission-prep pass: 40 tables,
452 rows — 367 matched · 70 different · 14 deferred · 1 unclassified.**
367 + 70 + 14 + 1 = 452. This is
still a sum of rows, not of unique upstream tests (the same caveat as the
339-row total), and it now includes the 40 reconstruction rows, which are marked
as such in the table above.

270 + 54 + 13 + 2 = 339. This is a sum of rows, not of unique upstream tests.
The same name appears in more than one table (live legs re-cite machine-level
ports; stage 4's `replay_using_wf_function` row is `already matched` from
stage 1 and is inside the 12, not a new port).

Schedules' own sentence ("41 / 43 by name. 34 matched, 7 different, 2
deferred") matches its table: 34 + 7 = 41 named ports, plus 2 deferred rows
with no port name.

Lane 4's heading says "the 11 ported legs". The table has 11 rows (10 matched
+ 1 different). "Ported" there includes the different row.

## Unmarked parity tables — RESOLVED 2027-01-01 (M7 bookkeeping)

These sections call the table parity and port by name, but the last cell was not
a verdict. **All 9 tables now carry a `status` column** (added 2027-01-01 in the
CLONE-MAP). **73 rows: 59 matched · 13 different · 1 deferred · 0 unmarked.**

*(A SECOND wave landed on 2027-01-02: the 6 remaining parity tables with no
`status` column — 39 rows — were marked by the M3 marking lane. See
§"Parity tables that were NOT counted — RESOLVED 2027-01-02".)*

**Why they were unmarked — two distinct causes, and they need different fixes:**

| cause | tables | rows | the fix |
|---|---:|---:|---|
| **No status column at all** — the table's last column is metadata (`rstest cases` / `cases`) | 2 | 29 | a `status` column was added; the verdict came from the section's own heading ("the N ported legs … all by name") plus the section's divergence entries |
| **A status column, but the last cell is prose** — the table has a `notes` column whose cell describes the leg instead of naming a verdict | 7 | 44 | a `status` column was added; the verdict came from the row's own note (a note that says *matched shape*, *the divergence*, *deferred-with-name* …) or from a dated divergence entry that names that exact leg |

| section | rows | unmarked because | marked |
|---|---:|---|---|
| M6 L0-b run cache | 21 | no status column (last col = `rstest cases`) | 20 matched, 1 different |
| M6 L0-i replay worker | 8 | no status column (last col = `cases`) | 6 matched, 2 different |
| M6 Lane 7 WorkflowReplayer | 8 | prose `notes` column | 7 matched, 1 different |
| Lane 8 stage 1 timer lang | 6 | prose `notes` column | 4 matched, 2 different |
| Lane 8 stage 2a+2b signals + queries | 9 | prose `notes` column | 7 matched, 1 different, 1 deferred |
| Lane 8 stage 2c updates | 5 | prose `notes` column | 5 matched |
| Lane 8 stage 2d cancellation | 9 | prose `notes` column | 3 matched, 6 different |
| Lane 8 stage 2e patches | 5 | prose `notes` column | 5 matched |
| Lane 8 stage 2c replay + live | 2 | prose `notes` column | 2 matched |
| **Total** | **73** | | **59 matched · 13 different · 1 deferred** |

**The 13 `different` rows and why** — each one is a divergence the CLONE-MAP
already records; none is a gap:

| row | the divergence the CLONE-MAP records |
|---|---|
| L0-b row 7 `lots_of_workflows` | "runs at `max_cached_workflows = 10` (not their 0) with one sequential loop replacing their five fan-out pollers — the 0-mode auto-eviction (first divergence) makes their exact shape unrepresentable; the churn it proves is the same" |
| L0-i row 5 `replay_matches_live_activations` | "compares job names + resolution identity, not full proto equality — the proto structs carry no `Eq`" |
| L0-i row 8 `local_activity_queued_before_eviction_runs_only_for_rebuilt_run` | the `force_new_wft` divergence — the port's normal report path reduces their `due_to_heartbeat_timeout \|\| (can_report_eviction && outstanding_las)` rule |
| Lane 7 row 2 `workflow_replayer_replays_incomplete_workflow` | "their `waiting` query → the history-polling sync stand-in" |
| stage 1 row 2 `core_tests/workflow_tasks.rs::single_timer` | "their core leg HAND-PLAYS the commands; ours drives the real fn through `drive_activation_for`" — a different assertion strategy, the same observable |
| stage 1 row 4 `workflow_context.rs`'s `random()` | "the random stream is `std.rand`, not their PCG … their `random<T>` is generic over the sealed `WorkflowRandomValue` trait; this slice reduces it to `u64` draws" |
| stage 2a+2b row 6 `non_legacy_query_should_see_state_after_workflow_advances` | "the persisted state is the SIGNAL DELIVERY RECORD … the counter DERIVED from the delivery record" |
| stage 2d rows 1, 5, 6, 7, 8, 9 | the cancellation divergences: "the token propagates by PULL, not PUSH"; "the cancellation termination is a workflow FAILURE" (a `WorkflowYield.Failed` carries the reason message); "the weak-upgrade / dropped-child callback has no analogue"; "the parent's cancellation reaches the child on read, not by callback"; "the explicit `TimerOptions.cancellation_token` REPLACES the root inheritance" |

**The 1 `deferred` row**: stage 2a+2b row 7 — the replayer legs' `waiting`
query. Its own note says "the core replay historator injects no queries into its
poll responses (a CORE gap — deferred-with-name), so the leg rides
`drive_activation_for` directly". The CLONE-MAP's own divergence entry repeats it:
"the `waiting`-query leg rides the executor, not the replay worker".

**Rows whose status was NOT guessed — CONFIRMED 2027-01-02 (the lane-owner
proxy).** Every row in these 9 tables carries a verdict, but the verdict for the
`matched` rows was *inherited from the section's own text* (the heading's "all by
name" / "the N ported legs", or the row's own note), not re-derived from a fresh
upstream diff. The rows where the section text was **thinner** — where no
heading claim and no divergence entry spoke to the row directly — were listed in
the appendix below as "needs lane-owner confirmation".

**On 2027-01-02 the lane-owner proxy read the tree and upstream for each of
them.** The appendix is now a table of *evidence*, not a list of doubts: each
row carries the evidence type and the citation that settles it, or the precise
reason it stays open. **One row's verdict changed** (stage 2d row 2 — see the
table) and the roll-up's totals moved with it.

### Appendix — RESOLVED 2027-01-02 (the lane-owner proxy's evidence)

**What "evidence type" means here** — the same four kinds the M3 marking lane
used, now applied to a *named* citation rather than to a table's own prose:

| evidence type | what it is |
|---|---|
| **tree declaration** | the port declares the leg: `test "<name>"` exists in `packages/`, at a cited `file:line` |
| **upstream leg identified** | the upstream test the port ports is *named*, at a cited upstream `file:line` — so the two sides are pinned together |
| **test body** | the upstream body and the port body were READ and their asserted observables compared — the strongest form |
| **dated divergence entry** | a dated CLONE-MAP entry names this leg and states the difference (the M3 lane's `different` test) |

**Stage 2c — the update dispatch (5 rows).** All five are **confirmed `matched`**
on **test body** evidence — the upstream body and the port body were read and the
asserted observables compared.

| row | upstream leg (cited) | port test (cited) | the observable, both sides | evidence type |
|---|---|---|---|---|
| 1 | `update_tests.rs::handle_update` @259 / `::update_workflow` @89 | `packages/sdk/update_cancel_patch_tests.blood:411` | upstream: the `DoUpdate` job yields a `protocol_instance_id`, the worker completes with `UpdateResponse{Accepted}`, the client resolves Ok/Err by variant. port: `commands[0]=UpdateResponse{Accepted}` (pid `upd-1`), `commands[1]=UpdateResponse{Completed(payload="done")}`, `commands[2]=CompleteWorkflowExecution(result="done")`, `state.updates.len()==1` | test body |
| 2 | `update_tests.rs::update_rejection_sdk` @989 | `:470` | upstream: `assert!(res.is_err())` — the client sees an error, the handler never ran, the workflow's timer is unaffected. port: `commands[0]=UpdateResponse{Rejected("rejected")}`, `!rejected.finished`, `state.updates.len()==0` | test body |
| 3 | `update_tests.rs::unknown_update_rejected_sdk` @1225 | `:506` | upstream: the failure message is exactly `"No update handler registered for update name missing_update"`. port: the same template with the port's own update name (`nonexistent`) | test body |
| 4 | `update_tests.rs::update_fail_sdk` @1169 | `:541` | upstream: the handler's `Err("nooooo")` surfaces as a client-side error. port: `commands[0]=Accepted`, `commands[1]=Rejected("nooooo")` — upstream's **exact** handler message | test body |
| 5 | `update_tests.rs::rejected_update_does_not_evaluate_conditions_sdk` @1054 | `:585` | upstream: the condition-evaluation counter stays `1` after the rejected `finish(false)` and the result is `2` after the accepted `finish(true)`. port: the rejected update leaves `!finished` + `state.updates.len()==0`; the accepted one finishes with `"done"` + `state.updates.len()==1` | test body |

*One difference of **assertion strategy**, recorded but not a verdict change:
row 5 counts upstream's condition evaluations; the port's counter analogue is
the delivery record's length. Same claim, different instrument — the same call
the roll-up already made for stage 1 row 2.*

**Stage 2d — the cancellation machinery (rows 2, 3, 4 = the table's numbered 7,
8, 9).** Two confirmed `matched` on **test body** evidence; **one flips to
`different`** on **test body + dated divergence entry** evidence.

| row | upstream leg (cited) | port test (cited) | verdict | evidence type |
|---|---|---|---|---|
| 2 (numbered 7) `cancel_during_timer` | `cancel_wf.rs::cancel_during_timer` @103 — asserts `desc.raw_description.workflow_execution_info.status == WorkflowExecutionStatus::Canceled` (**a SERVER-side status**, read via `describe()`) | `packages/sdk/update_cancel_patch_tests.blood:663` — asserts `commands[0]=CancelTimer{seq==1}` and the result `"cancelled"` (**a LANG-side observable**) | **`different`** — the observable is at a different layer: upstream asserts what the SERVER classified, the port asserts what the LANG resolved. Upstream's assertion has no lang-side oracle in the port. **The CLONE-MAP's own dated divergence says so**: *"the cancellation termination is a workflow FAILURE … the server-side status has no lang-side oracle leg"* (stage 2d, 2027-01-01) | test body + dated divergence entry |
| 3 (numbered 8) `cancelled_timer_accepts_only_one_late_fire` | `workflow_context.rs::cancelled_timer_accepts_only_one_late_fire` @4129 — `maybe_unblock(Timer(1,Cancelled))` is true; a later `unblock(Timer(2,Fired))` is_err; a second `unblock(Timer(1,Fired))` is_err | `:701` — `CancelTimer{seq==1}`; a late `FireTimer` is swallowed (`fired_timers.len()==0`) and the timer stays cancelled (`cancelled_timers.len()==1`) | `matched` — same observable ("a cancelled timer takes exactly one late fire and stays cancelled"), expressed through the lang timer resolution instead of the runtime's `unblock` result codes | test body |
| 4 (numbered 9) `fired_timer_does_not_accept_another_fire_after_cancel` | `workflow_context.rs::fired_timer_does_not_accept_another_fire_after_cancel` @4154 — `unblock(Timer(1,Fired))` is Ok; `maybe_unblock(Timer(1,Cancelled))` is **false** | `:743` — the fire ships no command; the later cancel job ships **no** `CancelTimer` (`cancelled.commands.len()==0`); `fired_timers.len()==1`, `cancelled_timers.len()==0` | `matched` — same observable ("a fired timer refuses the cancellation"), the port asserting the **absence** of the `CancelTimer` command, which is the lang-level equivalent of upstream's `maybe_unblock(...) == false` | test body |

**Why row 2 flipped.** The row's own note — *"stage 1's divergence RESOLVES —
`TimerResult.Cancelled` is reachable; the `CancelTimer` command ships"* — is a
**port-side capability** statement, not an upstream-observable one. The M3 lane's
`different` test is *"a dated divergence entry in that section names the leg, or
the assertion level / scenario / name differs"*, and the stage-2d entry names
exactly this: the upstream leg's observable is the server's `Canceled`
classification, and the port has no server-side oracle leg for it. The
neighbouring rows of the same table were already marked `different` for the same
reason (row 6, the `CancelledWf` leg; row 10, the shield leg) — row 2 was the
odd one out. **The roll-up moves one row from `matched` to `different`.**

**Stage 2e — the patch dispatch (5 rows).** All five are **confirmed `matched`**
on **test body** evidence.

| row | upstream leg (cited) | port test (cited) | the observable, both sides | evidence type |
|---|---|---|---|---|
| 15 | `workflow_context.rs::patch_activation_callback_activates_and_memoizes` @4698 | `packages/sdk/update_cancel_patch_tests.blood:1010` | upstream: `patched("my-patch")` true twice, `calls == 1`, one `SetPatchMarker`, and the callback's input carries the identity triple. port: `patched("my-patch")` true twice, `patch_callback_calls == 1`, one `SetPatchMarker{patch_id=="my-patch"}`, and the identity triple rides the callback's **decision** (so a wrong input makes `patched` false) | test body |
| 16 | `workflow_context.rs::patch_activation_callback_can_decline_and_memoizes` @4730 | `:1028` | upstream: `patched` false twice, `calls == 1`, `commands` empty. port: `patched` false twice, `patch_callback_calls == 1`, `ctx.commands.len()==0` | test body |
| 17 | `workflow_context.rs::patch_activation_callback_bypasses_history_and_deprecation` @4746 | `:1041` | upstream: the callback is `panic!("callback must not run")`; the leg asserts replay+not-notified ⇒ not patched, replay+notified ⇒ patched with one marker, deprecated ⇒ patched with one marker. port: the same three cases with `patch_callback_calls == 0` standing in for the `panic!` — a strictly equivalent "must not run" witness | test body |
| 18 | `workflow_context.rs::patch_activation_defaults_to_active` @4778 | `:1071` | upstream: with no callback, `patched("my-patch")` is true and one command ships. port: identical | test body |
| 19 | `workflow_context.rs::notify_patch` @612 (the `base.notify_patch("existing-patch")` call @4768) | `:1082` | upstream: the notified patch resolves as **present** without consulting the callback. port: the `NotifyHasPatch` job ⇒ `SetPatchMarker{"my-patch"}`, the re-executed `patched` reads it as present, `state.notified_patches.len()==1` | test body |

*One sub-assertion is dropped and is **logged**: upstream's row 15 also asserts
the callback's input carries a **named random stream**
(`random_stream("plugin").source == System(_)`); the port's `PatchActivationInput`
has no named random streams. The CLONE-MAP's stage-2e "Deferred-with-reason"
list names it — *"`PatchActivationInput` carries the identity triple only (their
`workflow_info.random_stream` has no analogue until the named random streams
land)"* — and the port's own `packages/workflow/workflow_context.blood:1749-1753`
records it. The **core** observable (activate + memoize + one invocation + one
marker + the identity triple) is the same, so the verdict stays `matched`; the
drop is recorded, not folded into the verdict.*

**Stage 1 row 3 — `workflow_context.rs`'s `workflow_time()` API.** **Confirmed
`matched`, and NOT a port-only row.** The row's own cell said *"(no dedicated
test)"* — that claim was about a *dedicated unit test*, and it was true of the
`workflow_context.rs` unit module. But `workflow_time()` is exercised upstream
by **five live integ legs**, so the row has upstream tests to be matched to
after all:

| upstream leg (cited) | what it asserts about `workflow_time()` |
|---|---|
| `crates/sdk-core/tests/integ_tests/workflow_tests/local_activities.rs:101,108` (`OneLocalActivityWf::run`) | `ctx.workflow_time()` is `Some`; and `initial_workflow_time < ctx.workflow_time().unwrap()` — **the clock ADVANCES** |
| `crates/sdk/src/workflow_future.rs:775` (`ClockConditionWorkflow::run`) | the workflow-time clock gates a `wait_condition` |
| `.../workflow_tests/chunking.rs:72,75` | the clock gates a wait |
| `.../workflow_tests/rejected_update_persistence.rs:57,61,70` | the clock gates a wait and names an activity |

The port's test (`packages/sdk/timer_tests.blood:212`, *"workflow_time is the
activation's workflow-time clock"*) asserts the **source** of the clock — the
activation's timestamp, not the wall clock: the proto round-trip
(`1767225600`) and `.None` before the first WFT start. That is the **same claim
upstream's `workflow_time()` makes** (its body reads the activation's
`timestamp`, `workflow_context.rs:551-558`) — and it is a *stronger* one than
upstream's, because upstream's legs assert the clock's *value* but not its
*source*. **Verdict stays `matched`**; the "port-only surface row" framing was
based on the absence of a dedicated unit test, and the upstream live legs
supply the counterpart.

> **2027-01-01 (the counterpart-harvest lane) — the list above is INCOMPLETE, and it was
> incomplete for the same reason the absence claim was.** The five legs above are all
> **`workflow_time()` CALLERS** — they were found by searching for the API *name*. The
> port's row asserts the clock's **SOURCE** (the activation's `timestamp`), and the legs
> that assert **that** are found by searching for the *observable*:
>
> | upstream leg (cited) | what it asserts about the activation's timestamp | the port's counterpart |
> |---|---|---|
> | `crates/sdk-core/src/core_tests/workers.rs::unchunked_history_skips_jobless_tasks` @74 (the assert @117-123) | `activation.timestamp == Some(Timestamp { seconds: 100 + final_started_id })` — the activation's timestamp IS the WFT-started event's time | `packages/core/core_tests_workers.blood:954` — the CLONE-MAP's **row 13** of the 16-leg worker-lifecycle table (`matched`) |
> | `crates/sdk-core/src/core_tests/workers.rs::signals_in_separate_heartbeat_tasks_preserve_live_clocks` @139 (the observed tuple @188-192) | each activation's `timestamp` is the WFT-started event's time | `packages/core/core_tests_workers.blood:1068` — the CLONE-MAP's **row 14** (`matched`) |
> | `crates/sdk-core/tests/integ_tests/workflow_tests/local_activities.rs::legacy_query_must_not_execute_local_activity` @3026 (the asserts @3106, @3132, @3160) | the activation's timestamp is the **history's last-event time**, and it **persists unchanged** across a legacy-query activation | **LANDED** — `packages/core/legacy_query_la_tests.blood:189` (the leg by name; the parity row is `matched`) |
>
> **The verdict does not move** (`matched`) — the port's leg is a *stronger* claim than any of
> upstream's. **The annotation moves**: the row no longer says "(no dedicated test)"; it names
> the upstream legs it is matched against. The **third leg was a new gap** this lane found —
> `legacy_query_must_not_execute_local_activity` (4 rstest cases) — and it has since **landed**
> (`packages/core/legacy_query_la_tests.blood:189`, 2027-01-02). The searches are recorded in
> [docs/LEDGER-AUDIT.md](LEDGER-AUDIT.md)
> §"Absence claims must be searched by scenario, not by our strings" (2027-01-01).

**Lane 1 — the GAP-9 "seven-name list".** **The list is now derived from the
tree, and it is SIX, not seven.** The CLONE-MAP's GAP-9 entry claims "7 legs run
against run-retention, not `max_cached_workflows = 1`", and the reconstruction
recorded that it "does not re-derive which seven from the tree". The upstream
side is now read directly — the six upstream Lane-1 legs that set
`max_cached_workflows = 1` are:

| upstream leg (cited) | the port's counterpart (cited) | the port's own comment |
|---|---|---|
| `core_tests/workflow_tasks.rs::signal_activation_has_originating_event_id` @931 (the setting @942) | `packages/core/core_tests_workflow_tasks.blood:740` `wt_signal_activation_has_origining_event_id` | *"Their test sets `max_cached_workflows = 1` (a sticky run); our harness's run retention is the `WorkflowsState.retained` stand-in"* |
| `...::completions_carry_workflow_resource_id` @1303 (the setting @1314) | `...:2140` `wt_completions_carry_workflow_resource_id` | *(no comment — the divergence is recorded only in the CLONE-MAP)* |
| `...::tries_cancel_of_completed_activity` @2807 (the setting @2819) | `...:1573` `wt_tries_cancel_of_completed_activity` | the same "sticky run" comment |
| `...::lang_internal_flags` @3916 (the setting @3939) | `...:1769` `wt_lang_internal_flags` | *(no comment)* |
| `...::core_internal_flags` @4020 (the setting @4054) | `...:1819` `wt_core_internal_flags` | *(no comment)* |
| `...::jobs_are_in_appropriate_order` @4715 (the setting @4736) | `...:1618` `wt_jobs_are_in_appropriate_order` | the same "sticky run" comment |

**The seventh is `lang_internal_flag_with_update`** (@3916's sibling @3961,
`max_cached_workflows = 1` @3982) — it is upstream, it IS ported
(`packages/core/core_updates_tests.blood:883`, `ux_lang_internal_flag_with_update`;
the CLONE-MAP's own parity table lists it at CLONE-MAP:3284 as `matched`), but it
is **not in Lane 1's 40-row reconstructed table** — it landed in a later lane's
table. So the "7" is the CLONE-MAP's count of *upstream legs that set
`max_cached_workflows = 1`* across the ported surface, while the reconstruction
covers only the **six of them that are Lane 1's own legs**.

**This does not change any verdict.** The GAP-9 divergence is a **SETUP**
divergence ("their SETUP differs; their assertions do not"), recorded in the
CLONE-MAP's dated divergence entry and deliberately **not** folded into a row's
status. All six legs are `matched` on the reconstruction's own terms, and the
seventh is `matched` in the table that owns it. **Evidence type: tree
declaration + upstream leg identified**, with the GAP-9 divergence entry doing
the SETUP half.

### Appendix — what is STILL open after the 2027-01-02 lane-owner pass

**Nothing in the 9 tables' 73 rows, and nothing in Lane 1's 40, is left
unmarked.** The rows that were "needs lane-owner confirmation" are now resolved
by evidence, and one of them (stage 2d row 2) changed its verdict — a
`matched` → `different` flip, recorded above and reflected in the totals.

**Two questions remain, and they are questions about the RULE, not about a
row:**

| open question | what would settle it |
|---|---|
| **Should a port-only surface row carry a verdict at all?** Stage 1 row 3 was filed as one ("no dedicated test" upstream) and turned out not to be — upstream's live legs exercise `workflow_time()`. **2027-01-01 (the counterpart-harvest lane): the L0-j candidate is NOT port-only either** — upstream's `managed_run.rs::each_local_activity_marker_records_its_position` @3275 exists (it asserts each LA marker's `(seq, activation_index, activation_sub_index)`) and **has since LANDED** — `packages/core/gap_la_marker_tests.blood:145` (the leg by name), with the parity row `matched`. *(Corrected by audit #5, re-verified 2027-01-02 at `13aecb6`: the "already tracked as deferred at `CLONE-MAP.md:2622`" pointer was stale — `:2622` no longer holds that row.)* **The category is empty**, and the two "it turned out not to be" findings share a cause: both absences were established by searching for the PORT's own strings rather than for the SCENARIO. | a lane-owner ruling on the category: either a port-only row carries `matched` against the **upstream surface** it ports (not a test), or it is excluded from the parity count. The rule must be written down before another row needs it — and per [docs/LEDGER-AUDIT.md](LEDGER-AUDIT.md) §"Absence claims must be searched by scenario, not by our strings" (2027-01-01), an absence claim must be searched by scenario **before** it is filed. |
| **Is a `different` verdict's reason required to be a *dated divergence entry*, or is a test-body comparison enough?** This pass used the test body to **flip** a row that had **no** divergence entry naming it (stage 2d row 2), on the ground that the dated entry for the *observable kind* ("the server-side status has no lang-side oracle leg") covers it. | a lane-owner ruling. If the rule stays as the M3 lane wrote it (*"a dated divergence entry in that section names the leg, OR the assertion level / scenario / name differs"*), the flip stands — the assertion level differs, and it differs **in the tree and in the upstream source**, which is the M3 lane's own test. |

**Neither open question moves a number.** They are recorded so the next lane
does not re-derive them.

### M6 Lane 1 (PR #31) — RECONSTRUCTED 2027-01-01

The Lane 1 section had no parity table; it was prose plus a gap ledger, and the plan's
~30 worker-driven tests were not in the 339. A table was **reconstructed** on 2027-01-01
(M7 bookkeeping) from the merge's own six commits, the CLONE-MAP sections the lane's work
landed in (the GAP-3/4/5 table, the cancel-workflow machine table, the deferred-ledger
harvest) and the test names in the tree. It is now the
`M6 Lane 1 — worker-driven core_tests` row of the status table: **40 rows, 38 matched,
2 different, 0 deferred**, over 38 upstream tests.

**This is a reconstruction, and it is counted separately from the 30 contemporaneous
tables.** The 38 matched rows are inherited verdicts, not a fresh upstream diff; two of
them carry caveats the table spells out (the GAP-9 run-retention setup on 7 legs, and
`use_compatible_version_flag` being a partial port). The 7 GAP-3/4/5 rows remain a
**separate, contemporaneous** table — they are a later sprint's verdict on 7 legs Lane 1
never gave a status cell, so they are not a second count of the reconstruction. See
[CLONE-MAP.md](CLONE-MAP.md) §"M6 Lane 1 — worker-driven core_tests via the mock harness"
for the row-by-row evidence and the open caveat (the GAP-9 seven-name list).

## different → matched flips

Each flip once, attributed to the sprint that changed the verdict. The earlier
cell was **not** edited unless the note says so. The status-table totals above
still count the old cell, so a flip is not added again to the 270.

| upstream name | was | fixing sprint | earlier cell updated? |
|---|---|---|---|
| `received_request_not_sent_again_when_retries_disabled` | different (Lane 5) | gap-fixes, PR #45 | no — Lane 5 row still says different |
| `unsent_request_retried_when_retries_disabled` | different (Lane 5) | gap-fixes, PR #45 | no |
| `activity_not_found_returns_ok` | deferred (Lane 4 ledger, gap 3) | gap-fixes, PR #45 | no |
| `max_tq_acts_set_passed_to_poll_properly` | deferred (Lane 4 ledger, gap 4) | gap-fixes, PR #45 | no |
| `cant_complete_activity_with_unset_result_payload` | deferred (Lane 4 ledger, gap 6) | gap-fixes, PR #45 | no |
| `max_worker_acts_per_second_respected` | deferred (Lane 4 ledger, "deferred with the tuner") | poll rate limiter, PR #58 | no — rate-limiter table says matched |
| `patch_after_discarded_first_task_rejection_replays` | different (Lane 3b row 15, replay half) and deferred (Lane 3b ledger) | gap-fixes 3, PR #62 | no — both earlier cells remain |
| `lang_flag_selection_after_discarded_first_task_rejection_matches_replay` | deferred (Lane 3b ledger) | gap-fixes 3, PR #62 | no |
| `cached_replay_of_other_workers_task_ignores_discarded_lang_flags` | deferred (Lane 3b ledger) | gap-fixes 3, PR #62 | no |
| `la_resolution_after_wft_not_found_during_eviction` | deferred (L0-b ledger and Lane 3 ledger) | gap-fixes 3, PR #62 | no |
| `update_with_start_error_attributes_start_already_started` | deferred (Lane 5 ledger) | proto status-details, PR #66 | yes — cell rewritten `closed` |
| `update_with_start_error_attributes_update_failure` | deferred (Lane 5 ledger) | proto status-details, PR #66 | yes |
| `update_with_start_error_skips_successful_start` | deferred (Lane 5 ledger) | proto status-details, PR #66 | yes |
| `histories_without_activation_indices_replay_unchanged` + continue sibling | deferred (L0-i ledger, one row, two gold tests) | Lane 7 (`0167ed4`) | yes — cell rewritten LANDED |
| `local_activity_fanout_replay` | deferred (L0-i ledger) | Lane 7 (`0167ed4`) | yes |
| `chunking_mode_is_chosen_only_on_first_completion` | deferred (L0-i ledger) | Lane 7 (`b533a55` + `0167ed4`) | yes |
| `HistoryFeeder` / `HistoryFeederStream` | deferred (L0-i ledger; a surface, not a test) | Lane 7 (`3783a3d` + `0167ed4`) | yes |
| `sends_appropriate_sticky_task_queue_responses` | deferred (L0-b ledger) | L0-c | yes — cell rewritten "landed in L0-c"; L0-c table says matched |

18 rows. The three `update_with_start_error_*` names are also bundled as one
"closed" row in the Lane 5b ledger; that bundle is the same flip, not a second.

Not counted as flips:

- `start_workflow_reports_memo_serialization_errors` — gap-fixes says matched
  for the failure path only, and pins it under a new name
  (`gf_start_workflow_reports_memo_serialization_errors`) because the Lane 5
  name was already taken. The Lane 5 row still says different. Partial.
- `activity_poll_timeout_retries` — Lane 4 already said matched. Gap-fixes
  removed the four-slot workaround and re-matched it at cap 1. Same verdict.
- GAP-3/4/5's seven matched rows — Lane 1 never gave them a status cell, so
  there is no different-cell to flip. The section says the workaround steps
  were removed.
- Lane 5's "~43 `schedules.rs` tests" ledger row still says the schedule RPCs
  are unported. The schedules table is the current verdict (34 / 7 / 2). The
  ledger is stale; it is not a second count of those 43.

## Suite arithmetic

**At `main` @ `51d0245` (re-measured 2027-01-01, M7 bookkeeping): `blood test`
gives 880 passed, 44 skipped, 0 failed, 924 executed.** `git grep -c '^test "'`
is 924 declarations, and `blood test --list` lists 924 — one declaration per
executed test, in both directions. The 44 skips are the live gates
(`TEMPORAL_LIVE`, and for the Rust-worker interop also `TEMPORAL_RUST_WORKER`).
This pass did not re-run live.

*Re-measured 2027-01-01 at `bb24de2`:* **`blood test` gives 991 passed, 46 skipped,
0 failed, 1037 executed** (1037 declarations; `blood test --list` lists 1037). The 46
skips are the live gates — **45 live-gated legs** (23 `temporalio.client.live` /
.live integ, 15 `temporalio.core.live`, 8 `temporalio.sdk.live`) plus the **1**
`TODO(envelope)` leg (the 4 MiB h2 send cap). With `TEMPORAL_LIVE=1` against a dev
server: **1035 passed, 5 skipped** (4 Rust-worker-gated + the same envelope leg), 0
failed.

The numbers this section originally quoted — **858 passed, 43 skipped, 901
executed** — were the tree at `ecfcc1b` (PR #68), not at HEAD. They are correct
for `ecfcc1b` and are left in place; the 924 / 880 / 44 above is the `51d0245`
figure, and the 1037 / 991 / 46 is the `bb24de2` one.

### The `~378` vs `386` plan discrepancy — RESOLVED 2027-01-01

[M6-PLAN.md](M6-PLAN.md) §5 says **~378** planned parity ports for lanes 0–7.
That column is `0 + 30 + 55 + 27 + 54 + 160 + 54 + 6` = **386**, not 378.

**386 is the number the plan's own column sums to; 378 is what the plan's total
cell says. The 8-test difference is lane 4, and it is neither double-counting nor
estimate drift — it is two different numbers for the same lane inside one
document, and it was wrong in the plan's very first commit.** The §5 table gives
lane 4 as **~54**; lane 4's own subsection (§3, "Lane 4 — the activity worker")
says **"Value: ~46 tests"**, and its own file table sums to 29 + 5 + 7 + 5 + 8 =
54 — the last row (`worker/mod.rs`, "the 8 unported config legs") is listed under
"**Also in this lane:**", i.e. *outside* the 46. So `30 + 55 + 27 + **46** + 160 +
54 + 6` = **378** (the subsection values) while `30 + 55 + 27 + **54** + 160 + 54 +
6` = **386** (the §5 table's cells): the author summed the subsection "Value:"
lines, wrote the result into the table's total row, and then wrote a different
number in the table's lane-4 cell. **The §5 table is the more accurate of the
two** — it carries lane 4's `worker/mod.rs` 8 legs — and the total row is the one
that is off by 8.

**Not double-counting, and not drift between sprints.** The plan table was written
once, in `d106654` ("docs/M6-PLAN: the parity-sweep worklist"), and §5's lane cells
were never edited afterwards — the only later M6-PLAN commits (`3fd10e3`,
`54e3a61`) touch the L0-k fixture counts, not §5. So the 8-test disagreement was
**internal to the original commit** and has been there since the plan landed. A
"fix the number" edit would be a change to the plan's own historical estimate;
this section records the discrepancy and its cause instead.

Lane 8 is outside that figure ("94 + ~300 unblocked").

858 is not a recount of 378.

- The 378/386 is an estimate of **upstream tests** in lanes 0–7. The status
  tables are rows that were actually written, including lanes the plan put
  outside M6 (lane 8, schedules, heartbeat, gap-fix follow-ups) and excluding
  Lane 1's missing table.
- **Machinery tests** are in the 901 and were never in that column: transition
  coverage, history-builder helpers, mock-poll harness, codec and retry unit
  tests, the proto round-trips. L0-k's nine `ported` builder helpers are this
  kind of row.
- **Multi-case legs** move the counts both ways. One upstream rstest becomes
  one Blood test that loops the cases (`workflow_replayer_returns_every_outcome_in_order`
  folds 3; `replay_flag_is_correct` runs both timer counts in one test; L0-b
  records `1/2`, `3/3`, `2/2` inside a single test). The other direction also
  happens: `update_waits_for_acceptance` is four Blood tests, one per rstest
  case. Folding makes the suite smaller than the upstream case count; splitting
  makes it larger. Neither is the main reason 858 exceeds ~378. The main reason
  is machinery plus the lanes the plan did not put in the 378.

### Footnote — "841 offline" vs 891 declarations (Lane 8 stage 2c)

The Lane 8 stage 2c section (PR #67, `21724d0`) says **841 offline / 42
skipped**. That commit has **891** `test "` declarations, and `blood test` at
`22f5733` (the branch tip it merged) gives **849 passed + 42 skipped = 891
executed**. 891 − 42 = 849, not 841.

**The 841 is not a pass count at all — it is the declaration count at an
earlier commit, and it was labelled "offline".** The stage 2c branch's own
history:

| commit | what it is | declarations | `blood test` |
|---|---|---:|---|
| `dc870e1` | the stage 2c+2d+2e **dispatch** (before the proof legs) | **841** | 841 executed, 800 passed, 41 skipped |
| `ee99b13` | + the **proof legs** (the 20 update/cancel/patch legs) | 861 | — |
| `22f5733` | + `origin/main` merged in (PR #66's proto closure) | **891** | **849 passed, 42 skipped** |

`blood test` at `dc870e1` reports `picked=841 executed=841 passed=800
skipped=41` — so **841 is that commit's declaration count**, and the section's
sentence "841 offline / 42 skipped" mixed that number with the *later* commit's
skip count (42, which is the `22f5733` figure). The two halves of the sentence
are from two different commits.

**Why declarations ≠ passes.** A `test "..." { … }` declaration is one test
*block*; it may contain several assertions and may run a loop over several
upstream cases. The offline pass count is the declarations **minus the
live-gated skips**, and the skips are gated at runtime, not at declaration time:

- `std.test.skip` fires when `TEMPORAL_LIVE` is unset (and, for the Rust-worker
  interop legs, when `TEMPORAL_RUST_WORKER` is unset too). A block that skips is
  still **executed** — it is counted in `executed`, not in `passed`.
- The skips are also **per-package scoped**: the live legs live in
  `packages/core`, `packages/client` and `packages/sdk`, and
  `blood test packages/core` counts only that package's declarations and
  skips.
- A single block can carry more than one skip site (the `TEMPORAL_LIVE` gate and
  the `TEMPORAL_RUST_WORKER` gate), but it reports **one** skip.

At `22f5733` there are 46 `std.test.skip` call sites and 42 skipped tests —
the difference is blocks whose skip site is behind a branch that does not run
(the Rust-worker interop legs are skipped for the *other* reason first).

**The verified arithmetic**, one command each:

```
blood test --list            # at 22f5733: listed=891 picked=891 executed=0
blood test                   # at 22f5733: picked=891 executed=891 passed=849 skipped=42
```

`listed == picked == executed` and `passed + skipped == executed`, so
**declarations = executed = passes + skips**, with no third quantity. The
"841 offline" of the stage 2c sentence is a stale declaration count, and 42 is
a skip count from a later commit; neither number is wrong on its own, but the
sentence pairs them as if they came from one run.

**At HEAD the same identity holds**, with the live gates still closed:

```
git grep -c '^test "' -- '*.blood'   # 924 declarations
blood test --list                    # listed=924 picked=924 executed=0
blood test                           # picked=924 executed=924 passed=880 skipped=44
```

924 = 880 + 44. There are 48 `std.test.skip` call sites in the tree against 44
skipped tests, for the same reason as at `22f5733`.

*Re-derived 2027-01-01 at `bb24de2`.* The block above is the `51d0245` measurement; the
identity still holds, with new figures:

```
git grep -c '^test "' -- '*.blood'   # 1037 declarations
blood test --list                    # listed=1037 picked=1037 executed=0
blood test                           # picked=1037 executed=1037 passed=991 skipped=46
```

1037 = 991 + 46. There are **50** `std.test.skip` call sites in the tree against the 46
skipped tests, for the same reason as at `22f5733` (a site can gate several cases, and a
looping test can gate one case for several upstream cases).

*(This branch — `feat/drift-fixes` — adds the three ContinueAsNew preservation legs, so
its own tree is **1040 declarations / 994 passed / 46 skipped**.)*

## Git cross-check — RE-VERIFIED 2027-01-01 against `gh`

**PR #16 is closed and was never merged.** `gh pr view 16` reports
`state: CLOSED`, `mergedAt: null`, `closedAt: 2027-01-01T02:36:30Z`, title
"Docs: lang-slice divergences + audit refresh". The same title was **re-submitted
as PR #17 and merged** 51 seconds later (`mergedAt: 2027-01-01T02:37:21Z`) — so
#16's work IS in the tree, under a different PR number.

**The merge count, restated.** The counts below are **per tree**, because
`origin/main` moves:

| tree | first-parent `Merge pull request #N` commits | PR numbers |
|---|---:|---|
| `ecfcc1b` (PR #68) — what the original text measured | **67** | 1–68 except #16 |
| `51d0245` (PR #71) — this branch's base | **70** | 1–71 except #16 |
| `9536927` (PR #73) — `origin/main` as of that pass | **72** | 1–73 except #16 |
| `bb24de2` (PR #84) — `origin/main` as of 2027-01-01 | **83** | 1–84 except #16 |

The "67" in the original text was correct for `ecfcc1b`; PRs #69–#71 landed
since, and #72–#73 after that. **At every one of those trees the PR numbers run
1..N with exactly one gap, #16.** **A "68 PRs" count is the highest number, not
the number of merges** — that sentence in the original text is right and is kept.

`gh pr list --state all` confirms it: **#16 is the only PR in the repository that
is not merged**.

**The current count (re-verified 2027-01-01 at `bb24de2`): 84 PRs, 83 merged, 1
closed-unmerged (#16).** The *structure* has held at every tree — the PR numbers run
1..N with exactly one gap, #16 — so only the total moves.

```sh
gh pr list --state all --limit 300 --json number,state,mergedAt --jq 'length'   # -> 84
gh pr list --state merged --limit 300 --json number --jq 'length'                 # -> 83
gh pr list --state closed --limit 300 --json number,mergedAt \
  --jq '[.[] | select(.mergedAt == null)]'                                       # -> [#16]
```

> **A paging trap worth a footnote.** The naive `gh pr list --state merged --json number
> --jq length` returns **30**, not 83. `gh`'s default page size is 30 and `--jq length`
> counts the rows of the **page**, not of the whole result set. Passing `--limit 300`
> fixes it. A "30 merged PRs" figure read off the default call is an artifact of paging,
> not a count — and it is easy to mistake for one because 30 is a plausible-looking
> number. The same trap applies to `--state all` (the default call returns 30 there
> too). Always check `--limit`.

**The root README carries no PR count.** It was checked: `README.md` and
`docs/README.md` mention no PR number and no merge count, so there is no
"68 PRs" claim to correct there. The claim this item refers to lives in this
document's "Git cross-check" section, and it is corrected above.

**PR numbers the map cites — re-verified against `gh`, all match:**

| cited | `gh` state | `gh` title |
|---|---|---|
| #7 | MERGED | Harden the client/common public surface (API-AUDIT polish pass) |
| #15 | MERGED | Lang SDK: temporalio.sdk hello-world slice (their crates/sdk) |
| #31 | MERGED | M6 Lane 1: 38 worker-driven core_tests through the mock harness |
| #45 | MERGED | Gap-fix sprint: all 6 production gaps fixed, 6 deferred tests matched |
| #58 | MERGED | PollRateLimiter: both rate paths, 3 legs un-deferred (769 tests) |
| #62 | MERGED | Gap sprint 3: completion seams — 4 legs, 1 dissolved finding (792 tests) |
| #64 | MERGED | Lane 8 stage 4: fake-sdk harness — 11 replay.rs legs, reusable drive (811 tests) |
| #65 | MERGED | Lane 8 stage 5: builder breadth + interceptors-as-data — 821 tests |
| #66 | MERGED | Proto closure: google.rpc + errordetails — 8 legs, 2 named gaps closed (829) |
| #67 | MERGED | Lane 8 stages 2c-2e: lang updates, cancellation, patches — 21 legs (849 tests) |
| #68 | MERGED | Worker heartbeat + schedules LIVE proof — 858 tests, executor question closed |

Suite sentences that do not match the tree they were committed with:

- Lane 8 stage 2c (PR #67, `21724d0`) says **841 offline / 42 skipped** —
  **explained in the "Suite arithmetic" section above**: 841 is `dc870e1`'s
  declaration count (before the proof legs), not a pass count, and 42 is
  `22f5733`'s skip count; the two halves of the sentence come from two
  different commits.
- Worker-heartbeat divergence says "the 849 suite does not grow an RPC."
  The suite on that commit is 901 declarations / 858 passes. The sentence is
  about poll paths not sending the new RPC, which is still true; the number
  is not.

Stale ledgers (verdict moved, cell not):

- Lane 5 deferred ledger: five schedule RPCs "have no client wrapper" — RPC
  widening 2 and the schedules surface landed them. `SignalWithStart` "is not
  ported" — RPC widening 2 ported it. The test `signal_with_start_workflow_encodes_memo`
  can still be blocked on interceptors; the RPC sentence cannot.
- Lane 4, L0-b, Lane 3, and Lane 3b ledgers still list the flip-table names
  above as blocked.
- L0-i's heading is still "Deferred (blocked)" after four cells were rewritten
  LANDED.

## Machine count — 15 tables / 170 rows (2027-01-01, `feat/modify-workflow-properties`)

`ModifyWorkflowPropertiesMachine` is the 15th live machine (Nexus still phased). The README
how-commands reproduce the new numbers: `rg -c 'pub const [A-Z_]+_TRANSITIONS'
packages/core/machines.blood` → 15, `rg -c 'covered_transition\(' packages/core/machines.blood`
→ 170 (the function definition is included, the same way 168 included it). The historical
tables above are not rewritten.

---

## Roll-up refresh (2027-01-01, `feat/counts-refresh`, base `68694f4`)

This section is the **current** roll-up. It supersedes nothing above: every
historical figure in this document is left as it was written, because each is
correct *at its own scope and date*. What follows is the recomputation.

**The previous roll-up was not stale because lanes landed. It was stale because
it never counted 5 of the 45 parity tables that were already in the tree.** The
arithmetic in the "40 tables, 452 rows" line above was exactly right; the
*population* was 5 tables short. That is the whole delta, and it is a smaller
delta than a dozen new lanes would suggest.

### The headline

> **768 parity rows across 66 parity tables: 545 matched · 112 different · 109
> deferred · 2 unclassified.** Those rows are **two different units**, and since
> PR #118 the tool reports them separately: **642 rows are upstream *test legs*
> (502 matched · 109 different · 29 deferred · 2 unclassified)** and **126 rows
> are *public API type names* in two deferral ledgers (46 matched · 80
> deferred)** — the 46 matched are names ported under another shape, not 46
> newly-passing tests.** The **contemporaneous** scope — the 63 tables that are not the
> reconstructed Lane 1 table — is **622 rows: 464 matched · 107 different · 51
> deferred · 2 unclassified** (legs only: 602 rows, 464 matched · 107 different ·
> 29 deferred); the **inclusive** scope adds the reconstructed table's 40 rows
> (38 matched · 2 different). 120 PRs merged (122 opened, #16 closed-unmerged,
> #122 this lane).
> The suite is **1188 offline passed / 99 skipped** and **1278 live passed / 9
> skipped**, 0 failed in both. The port
> has **15 of upstream's 16 live state machines** (173 coverage rows, 14 of the
> 15 tables exact leg-for-leg and `ACTIVITY` carrying 4 port-only rows for the
> immediate-cancel divergence); the 16th
> is the Nexus machine, which is **phased** for the submission
> ([docs/NEXUS-SCOPE.md](NEXUS-SCOPE.md), and the scope decision in
> [CLONE-MAP.md](CLONE-MAP.md) §"Scope decision — Nexus is PHASED for the
> submission"). Two capabilities upstream has and this port does not:
> **client mTLS** (no client-cert slot in Blood's channel) and **a SNI that
> differs from the connect host** (the channel always verifies `url.host`).
> One blocker bounds payload work: **grpc's 4 MiB hardcoded send cap**, against
> Temporal's 128 MiB decode limit, so any payload over 4 MiB cannot be sent
> end-to-end.
>
> **Re-measured 2027-01-02 at `bc1b8b8` (audit #5's second pass).** The headline above
> was stale in five places and now reads the current measurement: **113 PRs merged**
> (114 opened), **1074 offline passed / 97 skipped** and **1162 live passed**, with the
> parity split at **488 / 100 / 21** (inclusive) and **450 / 98 / 21** (contemporaneous).
> The commands: `gh pr list --state all --limit 300 --json number,state,mergedAt
> --jq 'length'` → **114** opened, `--state merged` → **113**; `blood test` →
> **1074 passed / 97 skipped / 0 failed** (1171 declared); `tools/status.sh --print` →
> the live row **1162 passed / 9 skipped**; `tools/count-parity.py --totals` → the two
> canonical lines above.
>
> **What moved, and why it is not new work.** The `deferred` count fell **29 → 21**
> while `matched` moved only **486 → 488**. **#113 (the deferred triage) re-read seven
> ledgers whose coverage already existed** — each of its commits says *"Restated
> `different`. No new test."* — and **#114 (the `buffer_wft_if_outstanding_work` lane)
> flipped `queries_handled_before_next_wft` `deferred → different`** with its live leg.
> The two genuinely new rows are #113's two new legs. **So `deferred` fell by eight
> because eight ledgers were re-read, not because eight porting gaps closed.** A reader
> comparing the two roll-ups should read `different` +6 and `deferred` −8 as *the same
> eight rows moving one column right*, with two new rows added.
>
> *(The `13aecb6` reading — 111 PRs merged / 112 opened, 1067 offline / 96 skipped,
> 1154 live, and the parity split at 94 / 29 — is the prior snapshot.)*

> **Re-verified 2027-01-02 (the lane-owner proxy's appendix pass).** The
> headline above is unchanged **except** for the verdict split, which moved by
> **two rows**:
>
> - **stage 2d row 2** (`cancel_during_timer`) flips **matched → different** —
>   upstream's observable is the **server-side** `Canceled` status, the port's
>   is the **lang-side** `CancelTimer` command.
> - **stage 3 fake-sdk row 26** (the live parent/child chain) flips
>   **unclassified → different** — the upstream leg **does** exist
>   (`child_workflows.rs::child_workflow_happy_path` @88); the M3 lane's
>   "no upstream leg at all" came from searching for the port's own result
>   string instead of for the scenario.
>
> Net: **444 → 443 matched, 85 → 87 different, 2 → 1 unclassified.** The scope
> totals (52/53 tables, 506/546 rows) and the deferred count are unchanged.
> An earlier snapshot of this headline read "3 unclassified"; the canonical
> `tools/count-parity.py --totals` line is the one that binds, and it now
> reads **1 unclassified** — the L0-g `per_worker_ratelimit` exclusion note,
> which is not a row to mark.

Every number in that paragraph is measured; the reproduction commands are in
§"How to recompute" below, and the script is the source of truth.

**The delta since the previous roll-up (445 → 506 rows) is two lanes, not one.**
PR #91 (the live-integration sweep) added **2 tables / 22 rows** to the
CLONE-MAP and did **not** re-tally this document — that drift was already
there when this lane started, and the `--check` gate was failing on `main`
because of it. The M3 marking lane (this one) added the **6 tables / 39 rows**
that had no `status` column. Together: **+8 tables / +61 rows**
(445 → 506; 360 → 405 matched, 69 → 83 different, 14 → 15 deferred, 2 → 3
unclassified). The two are kept apart here so a reader can see which is which.

### Deliverable 1 — the recomputation

**The parsing method, stated so it can be checked.**

1. **Enumerate the tables mechanically.** The CLONE-MAP's markdown tables are
   found by scanning for contiguous runs of lines beginning with `|`. The
   second line of a block is the `|---|---|` separator; the rows are the rest.
   The headings are enumerated with `rg -n '^#{2,4} ' docs/CLONE-MAP.md`
   (**236** headings in the current tree).
2. **A table is a *status table* iff its header row contains a `status`
   column.** That single rule finds **56** tables with a `status` column;
   **3** are excluded by an explicit, named rule (below), leaving **53** —
   **52 contemporaneous + 1 reconstructed**. (The 6 tables the M3 marking
   lane marked on 2027-01-02 joined that population: they had no `status`
   column before, so at `origin/main` this count was 50 / 47 / 46 + 1 —
   which already includes the 2 tables PR #91's live-integration sweep
   added.)
3. **A row's verdict is that table's `status` cell**, normalized:
   - leading `**`, `✓`, `` ` ``, bullets are stripped;
   - the verdict is the first verdict word (`matched` / `different` /
     `deferred`) at the front of the cell, with an optional `already` /
     `still` / `not yet` / `now` qualifier in front of it — so
     `already matched (stage 1, …)` counts as **matched**;
   - `ported` / `already-had` / `already ported` name a **port surface**, not a
     verdict, and do not count;
   - a cell whose prose explains an **exclusion** (`not this slice (rate
     limiter, not heartbeats)`) is **unclassified**, not a verdict.
4. **Rows that resist classification are reported, never dropped.** Two rows
   do; both are listed below.

**The three excluded tables** (each has a `status` column but is not a test
table; the rule is named so a reader can check it):

| table | why it is excluded |
|---|---|
| L0-k history-fixture builder helpers (`name \| status`) | a **surface inventory** — the helper names, not upstream tests |
| Client RPC widening (`RPC \| status \| proxier tag`) | an **RPC surface** — the 6 widened RPCs, already in the README's 28 |
| Lane 8 stage 5 builder fields (`field \| status`) | a **field inventory** — 5 landed (one a subset), 6 deferred |

**The per-table counts.** Reproduce with `tools/count-parity.py`; the table
below is its output verbatim.

| lane (CLONE-MAP heading) | rows | matched | different | deferred | unclassified |
|---|---:|---:|---:|---:|---:|
| Phase-2 step 5, M5b-2a-1 — the patch + upsert-search-attributes machines | 5 | 5 | 0 | 0 | 0 |
| Phase-2 step 5, M5b-2a-2 — the local-activity machine + manager | 7 | 6 | 0 | 1 | 0 |
| Phase-2 step 5, M5b-2b — the update protocol + legacy queries | 9 | 9 | 0 | 0 | 0 |
| Phase-2 step 5, M5b-2b M2 — the query machinery + the queries.rs ports | 7 | 7 | 0 | 0 | 0 |
| Phase-2 step 5, M5b-2b M3 — the paging carry-over test | 1 | 1 | 0 | 0 | 0 |
| Phase-2 step 5, M5b-2b M4 — LIVE acceptance: the update + legacy-query round-trip | 2 | 2 | 0 | 0 | 0 |
| Phase-2 step 5, M5b-2b Follow-up #1 — the handle-level update API | 5 | 4 | 1 | 0 | 0 |
| M6 L0-a — mock poll harness | 3 | 3 | 0 | 0 | 0 |
| **M6 Lane 1 — worker-driven core_tests (RECONSTRUCTED 2027-01-01)** | **40** | **38** | **2** | **0** | **0** |
| M6 — the cancel-workflow command machine | 4 | 4 | 0 | 0 | 0 |
| M6 L0-g — activity heartbeat machinery | 14 | 13 | 0 | 0 | 1 |
| M6 L0-b — run cache + eviction (the 21 ported legs) | 21 | 20 | 1 | 0 | 0 |
| Payload limits | 6 | 6 | 0 | 0 | 0 |
| M6 L2 — the worker-lifecycle core_tests (the 16 ported legs) | 16 | 15 | 1 | 0 | 0 |
| M6 L0-c — sticky queues | 8 | 3 | 2 | 3 | 0 |
| M6 Lane 1 — GAP-3/4/5 (the newly-unblocked tests) | 7 | 7 | 0 | 0 | 0 |
| M6 L0-i — the replay worker machinery (the 8 ported legs) | 8 | 6 | 2 | 0 | 0 |
| M6 Lane 4 — activity heartbeat core_tests (the 11 ported legs) | 11 | 10 | 1 | 0 | 0 |
| M6 Lane 5 — the client crate's unit tests (the 55 ported tests) | 63 | 48 | 15 | 0 | 0 |
| M6 Lane 5b — more of the client crate's unit tests (the 25 ported tests) | 25 | 9 | 16 | 0 | 0 |
| M6 Lane 7 — the lang-level `WorkflowReplayer` (the 8 ported legs) | 8 | 7 | 1 | 0 | 0 |
| M6 Lane 3b — the update-protocol core_tests (the 17 ported legs) | 17 | 16 | 1 | 0 | 0 |
| M6 L0-j — event groups | 10 | 7 | 2 | 1 | 0 |
| M6 L0-d — worker tuner / slot suppliers | 9 | 4 | 2 | 3 | 0 |
| M6 Lane 5c — the client-side integ legs, live (the 10 ported legs) | 10 | 4 | 6 | 0 | 0 |
| Schedules client surface (`schedules.rs` `mod tests`) | 43 | 34 | 7 | 2 | 0 |
| M6 Lane 3 — the local-activity core_tests (the 14 legs) | 17 | 17 | 0 | 0 | 0 |
| M6 Lane 8 — the LIVE feature matrix | 5 | 5 | 0 | 0 | 0 |
| Poll rate limiter | 6 | 6 | 0 | 0 | 0 |
| Gap fixes 3 — dropped-completion metadata | 3 | 3 | 0 | 0 | 0 |
| Gap fixes 3 — failing-completion seam | 1 | 1 | 0 | 0 | 0 |
| Lane 8 stage 1 — timer lang support | 6 | 4 | 2 | 0 | 0 |
| Lane 8 stage 4 — the replay.rs legs | 13 | 12 | 0 | 1 | 0 |
| Lane 8 stage 2a+2b — signals + queries | 9 | 7 | 1 | 1 | 0 |
| Lane 8 stage 5 — interceptor surfaces (the 7 legs) | 7 | 7 | 0 | 0 | 0 |
| Lane 8 stage 2c — the update dispatch | 5 | 5 | 0 | 0 | 0 |
| Lane 8 stage 2d — the cancellation machinery | 9 | 3 | 6 | 0 | 0 |
| Lane 8 stage 2e — the patch dispatch | 5 | 5 | 0 | 0 | 0 |
| Lane 8 stage 2c — replay + live | 2 | 2 | 0 | 0 | 0 |
| **Lane 8 stage 3 — the options.rs legs (10 of 11 by name)** | **11** | **10** | **0** | **1** | **0** |
| **Lane 8 stage 3 — the child-workflow legs** | **7** | **5** | **2** | **0** | **0** |
| **Lane 8 stage 3 — the signal / cancel-external legs** | **4** | **4** | **0** | **0** | **0** |
| **Lane 8 stage 3 — the continue-as-new legs (sdk side)** | **2** | **0** | **2** | **0** | **0** |
| **Lane 8 stage 3 — fake-sdk + live** | **2** | **0** | **1** | **0** | **1** |
| Worker heartbeat (`heartbeat.rs` `mod tests`) | 5 | 2 | 1 | 2 | 0 |
| **Worker registry + eager activities** | **6** | **6** | **0** | **0** | **0** |
| **envconfig — client `mod tests`** | **13** | **12** | **1** | **0** | **0** |
| **The deferred-ledger harvest — the module-level stragglers** | **7** | **7** | **0** | **0** | **0** |
| **Lane 8 stage 6 — the stage-6 legs (their name → ours)** | **13** | **5** | **8** | **0** | **0** |
| **Mock streaming — query alongside an outstanding WFT** | **3** | **3** | **0** | **0** | **0** |
| **ModifyWorkflowPropertiesMachine** | **4** | **4** | **0** | **0** | **0** |

**The two scopes.** They are NOT merged, for the reason PR #85 documented: the
reconstructed Lane 1 table was **not contemporaneous** — it did not exist when
the original rows were counted — so it gets its own line and its own total.

| scope | tables | rows | matched | different | deferred | unclassified |
|---|---:|---:|---:|---:|---:|---:|
| **contemporaneous** — every status table except the reconstructed Lane 1 one | 59 | **571** | **450** | **98** | **21** | **2** |
| **inclusive** — contemporaneous + the reconstructed Lane 1 table | 60 | **611** | **488** | **100** | **21** | **2** |

571 = 450 + 98 + 21 + 2. 611 = 488 + 100 + 21 + 2. Both are sums of rows, not
of unique upstream tests: the same name appears in more than one table (live
legs re-cite machine-level ports; stage 4's `replay_using_wf_function` row is
`already matched` from stage 1 and is inside the 12, not a new port). That
caveat covers a leg cited twice. It does not cover a row that is not a leg
at all — see §"What a row is". These two figures are today's **leg**
sub-counts; the aggregate also counts the 21 name rows.

*The `different` / `deferred` split in this table was stale (it read 90 / 31 and
92 / 31) until audit #5 re-measured it at `13aecb6` on 2027-01-02, and was re-measured
again at `bc1b8b8` after #113 and #114. The
`tools/count-parity.py --check` gate reads the two canonical lines at the end of
this document, not this table — so the table could drift without failing the
gate. It now carries the measurement's own split.*

### Three tables verified by hand against their lane's own text

The parser is only trustworthy if it agrees with the prose on the same page.
Three were checked by reading the table and the section that introduces it.

1. **Schedules client surface** — 43 rows, **34 matched · 7 different · 2
   deferred**. The section's own sentence is *"**41 / 43 by name. 34 matched, 7
   different, 2 deferred.**"* — an exact match on all three verdict counts.
2. **Worker heartbeat** (`heartbeat.rs` `mod tests`) — 5 rows, **2 matched · 1
   different · 2 deferred**. Read row by row: `heartbeat_only_includes_started_workers`
   matched, `worker_heartbeat_basic` different (host/pid are the slot
   snapshot), `heartbeat_reports_auto_enroll_after_worker_starts` deferred
   (no in-memory meter), `worker_commands_not_polled_when_capability_disabled`
   matched, `worker_command_cancel_activity` deferred (no nexus command
   poller). The parser's split equals the table's.
3. **M6 L0-c — sticky queues** — 8 rows, **3 matched · 2 different · 3
   deferred**. Read row by row: `max_polls_calculated_properly` matched,
   `sticky_priority_respects_poller_target` different, `sends_appropriate_sticky_task_queue_responses`
   matched, `incremental wft_from_complete` matched, then `both_normal_and_sticky_pollers_poll_concurrently`
   deferred, `target_change_wakes_balancer` deferred, the `wft_poller.rs`
   timeout/shutdown/poll-error legs **different** (the API-AUDIT §7.8 item-2
   reclassification), `stickyness.rs` deferred. 3 / 2 / 3.

**The parser reproduces the published baseline.** Run against the CLONE-MAP at
`ecfcc1b` (the commit the previous roll-up measured), `tools/count-parity.py`
reports **30 tables / 339 rows** — the published contemporaneous figure — and
against the CLONE-MAP at `bb24de2` (PR #84) it reports **44 tables / 445 rows
/ 360 matched / 69 different / 14 deferred / 2 unclassified**, which is
**identical** to the current tree. The parser does not lie about the history
it was checked against.

### The delta vs the previous roll-up — and what caused it

| scope | previous roll-up | this roll-up | delta |
|---|---:|---:|---|
| tables | 40 | 45 | **+5** |
| rows | 452 | 485 | **+33** |
| matched | 367 | 398 | **+31** |
| different | 70 | 71 | **+1** |
| deferred | 14 | 14 | **0** |
| unclassified | 1 | 2 | **+1** |

**The cause is not new lanes. It is 5 tables that were already in the tree and
were never counted.** Machine-checked: the previous roll-up's 40 tables are
still present, at the same CLONE-MAP line numbers, with the same row counts and
the same verdicts. The five that were missed:

| table | CLONE-MAP line | rows | matched | different | deferred | unclassified | landed in |
|---|---:|---:|---:|---:|---:|---:|---|
| Worker registry + eager activities | 4865 | 6 | 6 | 0 | 0 | 0 | PR #70 (`feat/worker-registry`) |
| envconfig — client `mod tests` | 4936 | 13 | 12 | 1 | 0 | 0 | PR #72 (`feat/envconfig`) |
| The deferred-ledger harvest — the module-level stragglers | 4985 | 7 | 7 | 0 | 0 | 0 | PR #71 (`feat/m3-hard-harvest`) |
| Mock streaming — query alongside an outstanding WFT | 5349 | 3 | 3 | 0 | 0 | 0 | PR #76 (`feat/mock-streaming`) |
| ModifyWorkflowPropertiesMachine | 5494 | 4 | 3 | 0 | 0 | 1 | PR #82 (`feat/modify-workflow-properties`) |
| **total** | | **33** | **31** | **1** | **0** | **1** | |

Two smaller movements are inside that:

- The **Lane 8 stage 4 `replay.rs`** table's `already matched (stage 1,
  WorkflowReplayer)` row was counted **unclassified** by the previous roll-up
  (it read the `already` prefix as carrying no verdict). It is **matched** —
  the leg was matched by stage 1 and the row says so. That is the **1
  unclassified → 0** move inside the stage-4 table, and the stage-4 table's
  split is now **12 matched · 0 different · 1 deferred · 0 unclassified**
  (13 rows), where the previous roll-up had 11 matched · 1 deferred · 1
  unclassified.
- The **ModifyWorkflowPropertiesMachine** table's last row
  (`sends_modify_wf_props`) is a **malformed markdown row** (2 cells against a
  3-cell header — the `port` cell is missing), and its verdict cell reads
  `✓ **LANDED** (feat/gap-fixes-7) — …`. The script counts it as
  **unclassified** and reports it, because `LANDED` is not one of the three
  verdict words. Its status *is* matched — the section's own table cell says
  LANDED — but the cell does not carry a verdict word, so the script does not
  guess. The row is the one `unclassified` row the delta adds.

### Rows that resisted classification

**Two rows were unclassified; on 2027-01-02 the lane-owner proxy adjudicated
BOTH.** One was adjudicated by the M3 marking lane (the
`ModifyWorkflowPropertiesMachine` row); the other — the fake-sdk live row — is
adjudicated by this appendix pass. **One row is now unclassified, and it is
unclassified on purpose.**

| table | CLONE-MAP line | the cell | why it is unclassified |
|---|---:|---|---|
| M6 L0-g — activity heartbeat machinery | 2103 | `not this slice (rate limiter, not heartbeats)` | an **exclusion note**, not a verdict. It says the row is *out of scope for this lane* — the `per_worker_ratelimit` leg belongs to the rate limiter, which has its own matched row (`per_worker_ratelimit` in the **Poll rate limiter** table, at CLONE-MAP:4023). **It is legitimately NOT a parity row** — a cross-reference to a leg another table owns — and it stays unclassified on purpose: marking it `matched` or `deferred` would double-count a leg already counted where it belongs, and inventing either verdict would be wrong. **Judged 2027-01-02; recorded in CLONE-MAP so nobody re-litigates it.** |
| ~~Fake-sdk + live — the stage-3 live requirement~~ | ~~4753~~ | ~~`—` (the port-only live requirement)~~ | **RESOLVED 2027-01-02 → `different`.** The premise "no upstream counterpart" was wrong: the upstream leg is `child_workflows.rs::child_workflow_happy_path` @88. The row now carries a verdict and **is counted**. See §"Appendix — the M3 marking lane's rows needing lane-owner confirmation — RESOLVED 2027-01-02". |

**Adjudicated 2027-01-02 — the malformed 2-cell row is now a 3-cell row with a
verdict.** The `ModifyWorkflowPropertiesMachine` table's last row
(`sends_modify_wf_props`) had **2 cells against the table's 3-cell header** (the
port cell and the status cell had been merged into one) and its status cell read
`✓ **LANDED** (feat/gap-fixes-7)`, which is not one of the three verdict words.
The script counted it unclassified and reported the malformation. **Its verdict
is knowable from the tree, so it is now `matched` — tree-proven:**
`packages/core/modify_wf_props_live_tests.blood` carries
`test "live: sends_modify_wf_props — describe and history show the upserted memo"`,
asserting the same observables upstream asserts (`cat_name=enchi`, `cute_level=9001`,
`temporary` removed, `WorkflowPropertiesModified` in the history). That is the
**405 → 406 matched / 3 → 2 unclassified** move, and it is the only change the
totals above carry.

**One malformation is reported but NOT a miscount.** The Lane 8 stage-2c row 4
(`update_tests.rs::update_fail_sdk`, CLONE-MAP:4437) has a literal `|` inside a
code span in its `notes` cell (`should_poll_routines \|= update_accepted`), so
the row splits into 6 cells against a 5-cell header. The verdict is still the
**last** cell and still reads `matched`, so the row **counts correctly**; the
script reports the malformation and moves on. It is not one of the two
unclassified rows above.

One row was **read past a malformation** rather than dropped: the Lane 8
stage-2c row 4 (`update_tests.rs::update_fail_sdk`) has a literal `|` inside
its `notes` cell (`should_poll_routines |= update_accepted`), so the row
splits into 6 cells against a 5-cell header. The verdict cell is still the last
cell and still reads `matched`, so it counts as matched; the script reports
the malformation.

### Parity tables that were NOT counted — RESOLVED 2027-01-02 (the M3 marking lane)

**Six** parity tables in the CLONE-MAP had **no `status` column**, so they were
not status tables and contributed **0 rows** to the totals above. **All six now
carry a `status` column** (added 2027-01-02 in the CLONE-MAP by the M3 marking
lane) and are folded into the totals: **39 rows — 24 matched · 13 different ·
1 deferred · 1 unclassified.**

*(Re-derived 2027-01-02 by the lane-owner proxy: the 39 rows are now **24
matched · 14 different · 1 deferred · 0 unclassified** — the fake-sdk table's
live row moved from `unclassified` to `different` when the upstream leg was
found. The line above is the M3 marking lane's own 2027-01-02 figure and is
left as it was written.)*

The sibling roll-up that found these (PR #90) left them UNCOUNTED because its
own rule was append-only: adding a column to an existing table is a rewrite,
not an append. This lane's whole job was to make that rewrite.

| table | CLONE-MAP line (2027-01-02) | rows | unmarked because | marked |
|---|---:|---:|---|---|
| Lane 8 stage 3 — the options.rs legs (10 of 11 by name) | 4598 | 11 | prose `notes` column | 10 matched, 1 deferred |
| Lane 8 stage 3 — the child-workflow legs | 4614 | 7 | prose `notes` column | 5 matched, 2 different |
| Lane 8 stage 3 — the signal / cancel-external legs | 4626 | 4 | prose `notes` column | 4 matched |
| Lane 8 stage 3 — the continue-as-new legs (sdk side) | 4635 | 2 | prose `notes` column | 2 different |
| Lane 8 stage 3 — fake-sdk + live | 4642 | 2 | prose `notes` column | 1 different, 1 **unclassified** |
| Lane 8 stage 6 — the stage-6 legs | 5130 | 13 | prose `notes` column | 5 matched, 8 different |
| **total (6 tables)** | | **39** | | **24 matched · 13 different · 1 deferred · 1 unclassified** |

**The rule the M3 marking lane applied** (the M7 bookkeeping's discipline, kept):

| verdict | the evidence it rests on |
|---|---|
| `matched` | the TREE declares the leg (`test "<name>"` in `packages/`) AND the upstream leg/surface it ports is identified — by the same name, or by the tree's own doc comment naming it. The observable must be the one upstream asserts. |
| `different` | a **dated divergence entry** in that section names the leg, or the assertion level / scenario / name differs — and the difference is visible in the tree or in the upstream source. |
| `deferred` | the tree has NO declaration for the leg AND the section's own "Deferred-with-reason" list names it. |
| *appendix* | the verdict would rest on an **inference** — the row is NOT counted, and it is listed below for the lane owner. |

**One row was in the appendix** (the fake-sdk table's live row), on the premise
that it was a port-only LIVE requirement with **no upstream leg at all**, so
there was nothing to be matched TO. It carried no status cell, and the roll-up
reported it as `unclassified` rather than dropping it. **That premise was
wrong** — the upstream leg exists — and the row is now marked `different` and
counted. See the appendix below.

### Appendix — the M3 marking lane's rows needing lane-owner confirmation — RESOLVED 2027-01-02 (the lane-owner proxy)

**The one row the M3 lane left open: stage 3 fake-sdk row 26** (`live: a parent
workflow starts a child and proves the chain`).

**The M3 lane's claim was "there is no upstream leg at all". That claim was
based on a string search — `rg "parent saw child says hi"` over
`~/Projects/sdk-rust` — which finds nothing because that phrase is the PORT's
own result value, not an upstream identifier. Searching upstream for the
*scenario* instead of the *string* finds the leg.**

| | upstream | port |
|---|---|---|
| leg | `crates/sdk-core/tests/integ_tests/workflow_tests/child_workflows.rs::child_workflow_happy_path` @88 | `packages/sdk/command_surface_tests.blood:1063` — `test "live: a parent workflow starts a child and proves the chain"` |
| kind | **live** — `CoreWfStarter::new("child-workflows")`, `worker.run_until_done()` | **live** — `Worker.run_until_completions(2)` against the dev server, gated on `TEMPORAL_LIVE=1` |
| the parent | `HappyParent::run` @77 — `start_child_workflow(ChildWf::run, …)` then `started.result().await?` | `cs_live_parent_run` @1029 — `WorkflowContext.start_child_workflow(…)` then `WorkflowContext.await_child_result<str>(…)` |
| the child | `ChildWf::run` @60 — asserts `info.parent().workflow_id() == info.root().workflow_id()` | `cs_live_child_workflow` — returns the payload `"hi"` |
| the assert | the fetched history **replays with no nondeterminism** (`fetch_history_and_replay` @1094, `FailOnNondeterminismInterceptor`); the parent returns `()` — **no result VALUE is asserted** | `assert outcome == "parent saw child says hi"` — the parent's **result VALUE** carries the child's decoded result; **no replay-without-nondeterminism assert** |

**Verdict: `different` — and the row now CARRIES a status cell.** The two legs
are the same *scenario* (a parent starts a child, awaits its result, and the
chain completes on a live server), so this is **not** a port-only row and the
M3 lane's "no upstream leg at all" premise was wrong. But the **assertions are
different in kind**:

- upstream asserts the child's **parent/root workflow-id identity** and that the
  run's history **replays without a nondeterminism failure**;
- the port asserts the parent's **result payload** carries the child's decoded
  value.

Neither side asserts what the other does. That is the M3 lane's own
`different` test — *"the assertion level / scenario / name differs — and the
difference is visible in the tree or in the upstream source"* — satisfied here
by the tree (`command_surface_tests.blood:1063-1107`) and the upstream source
(`child_workflows.rs:88-108`).

**Two consequences, stated plainly:**

1. **The row moves from `unclassified` to `different`.** The roll-up's totals
   move by one row in each direction. The counts are recomputed below.
2. **The CLONE-MAP's own cell for row 26 changes.** It currently reads `—` (no
   status) and the note below it says *"there is NO upstream leg behind it … so
   any verdict for it would rest on INFERENCE"*. Both statements are now
   **superseded**: the leg exists (`child_workflow_happy_path` @88), and the
   verdict rests on a **test-body comparison**, not an inference. The
   "port-only LIVE requirement" framing is **withdrawn**.

**What would have to change for this to be `matched`**: the port's leg would
have to assert the child's parent/root identity (upstream's `ChildWf::run`
assert) and replay the fetched history without a nondeterminism failure — and
the upstream's parent would have to assert a result value. Neither is a
porting gap; they are two different ways of proving "the chain works".

**The 14 `different` rows and why** — each rests on a dated divergence the
CLONE-MAP already records, or on a difference the tree/upstream source shows.
*(Was 13 before 2027-01-02: the lane-owner proxy's appendix pass added the
fake-sdk row 26 — see the appendix below.)*:

| table | row | why it is `different` |
|---|---|---|
| stage 3 child-workflow | 17 `random_is_deterministic_for_supported_numeric_types`'s `uuid4` | "the uuid4 draw is two `u64`s" (2027-01-01) — upstream draws ONE `u128` and builds a UUID from it (`workflow_context.rs` @493); the port draws two `u64`s |
| stage 3 child-workflow | 18 `custom_token_cancels_command_backed_operations` | "an ALREADY-CANCELLED token reads as an immediate cancel (the stage-2c PULL divergence's child/signal legs)" (2027-01-01) — the divergence NAMES this leg; the SCENARIO differs (upstream starts the child with a LIVE token and cancels it AFTER, @4421; ours cancels BEFORE) |
| stage 3 continue-as-new | 23 `WorkflowContext::continue_as_new` | "continue-as-new is a YIELD" (2027-01-01) — upstream always returns `Err(WorkflowTermination::continue_as_new)`; the port folds it into `WorkflowYield.ContinueAsNew { attributes }` |
| stage 3 continue-as-new | 24 the runner's terminal-command arm | the same dated divergence names the port side: "`drive_activation_for`'s arm emits the terminal `ContinueAsNewWorkflowExecution` command + `finished: true`" |
| stage 3 fake-sdk | 25 `child_workflows.rs::single_child_workflow` | the port is NARROWER: upstream's `single_child_workflow_until_completion` (`child_workflows.rs` @1125) is an `#[rstest]` with TWO cases (success + failure) and asserts PER-WFT command counts; ours drives one path and asserts three replaying activations. Same observable, different assertion strategy + a narrower case set — the call the M7 bookkeeping made for stage 1 row 2 |
| stage 3 fake-sdk | 26 the stage-3 LIVE parent/child chain | **assertion level** (adjudicated 2027-01-02): the upstream leg **does** exist — `child_workflows.rs::child_workflow_happy_path` @88, a LIVE `CoreWfStarter` leg with the same scenario (a parent starts a child and awaits its result) — but the assertions differ: upstream's `ChildWf::run` @60 asserts the child's `info.parent() == info.root()` identity and the leg replays the fetched history with no nondeterminism failure, asserting **no result value**; the port asserts the parent's **result payload** carries the child's decoded value and asserts neither the identity nor the replay |
| stage 6 | 1–4 `pass_event_group_markers_on_*` | **name**: upstream's legs are `pass_event_group_markers_on_schedule_activity` (and three siblings); ours are `event_groups_markers_on_*` (`packages/sdk/event_groups_tests.blood` @205, @287, @357, @430) — the `pass_` prefix is dropped, and the file's own header says so. The Lane 1 table already records this shape as `different (name)` |
| stage 6 | 5 `event_groups_labels_scopes_and_aggregation`'s scoped/explicit family | **assertion level**: upstream asserts on HISTORY (the label ids and the label payload BYTES); ours asserts MARKER IDS on the COMMAND (the tree's own comment says "COMMAND-LEVEL"). The table's note claimed the history-level legs "stay matched at the CORE" — that does NOT hold in the tree: the core's file covers `crates/workflow/src/event_groups.rs`'s UNIT tests plus the `core_tests/event_groups.rs` worker-driven legs (the cancel/annotate family), and the SDK integ labels/scopes/aggregation/codec legs are not ported by name anywhere in `packages/` |
| stage 6 | 11 `local_activity_token_cancels_retry_backoff_timer` | TWO dated divergences name it: "the LA backoff timer's command shape" (their leg asserts BOTH `StartTimer` and `CancelTimer`; ours records ONE) and "the per-call LA token does not survive activations" (upstream holds the resolved token across the chain; ours cancels via the `CancelWorkflow` job) |
| stage 6 | 12 `event_groups_implicit_signal_and_update_handlers`'s signal half | **assertion level**: upstream asserts on HISTORY (the scheduled activity's `inbound_event_id` and the scoped activity's label set); ours asserts the marker ids on the COMMAND |
| stage 6 | 13 `event_group_markers_persist_to_history_events`'s activity half | the dated "the label codec" divergence (upstream asserts the FULL marker equality including the label bytes; ours decodes the label as one-JSON) + the leg's own scope — the LA half is not live-ported (this section's "submission boundary" item 2) |

**The 1 `deferred` row**: stage 3 options.rs row 11 —
`child_versioning_overrides_map_to_command`. The tree has no declaration for it
(the file's own header: "10 legs ported BY NAME; `child_versioning_overrides_map_to_command`
is deferred"), and the section's "Deferred-with-reason" list names it
explicitly ("experimental — the `WorkerDeploymentVersion` type has no analogue
(the standing deferral)"). The row's own cell already said **DEFERRED**; the
column now says it in the parser's vocabulary.

### Appendix — the M3 marking lane's rows needing lane-owner confirmation

**38 of the 39 rows carry a status cell.** The one that does not is listed here
so a lane owner can confirm or correct it without re-reading the whole table.

| table | row | why it needs confirmation |
|---|---|---|
| ~~Lane 8 stage 3 — fake-sdk + live~~ | ~~26 (`live: a parent workflow starts a child and proves the chain`)~~ | **RESOLVED 2027-01-02 → `different` (now counted).** The row's premise — "a port-only LIVE requirement with no upstream leg" — was **wrong**, and it came from searching upstream for the PORT's own result string (`rg "parent saw child says hi"`) instead of for the **scenario**. The upstream leg exists: `crates/sdk-core/tests/integ_tests/workflow_tests/child_workflows.rs::child_workflow_happy_path` @88, a LIVE `CoreWfStarter` leg whose `HappyParent::run` @77 starts a child and awaits `started.result()`. The scenario is the same; the **assertions differ in kind** — upstream's `ChildWf::run` @60 asserts the child's `info.parent() == info.root()` identity and the leg replays the fetched history with no nondeterminism failure, and asserts **no result value**; the port asserts the parent's **result payload** carries the child's decoded value and asserts neither the identity nor the replay. The M3 lane's `different` test (*"the assertion level / scenario / name differs — and the difference is visible in the tree or in the upstream source"*) is satisfied by the tree (`command_surface_tests.blood:1063-1107`) and the upstream source (`child_workflows.rs:88-108`). The **port-only framing is withdrawn**; API-AUDIT §7.6 item 3's port-only question now has **no live row** attached to it. |

### The 6 tables' per-table counts (the roll-up's output, verbatim)

| lane (CLONE-MAP heading) | rows | matched | different | deferred | unclassified |
|---|---:|---:|---:|---:|---:|
| The options.rs legs (10 of 11 by name) | 11 | 10 | 0 | 1 | 0 |
| The child-workflow legs | 7 | 5 | 2 | 0 | 0 |
| The signal / cancel-external legs | 4 | 4 | 0 | 0 | 0 |
| The continue-as-new legs (sdk side) | 2 | 0 | 2 | 0 | 0 |
| Fake-sdk + live | 2 | 0 | 2 | 0 | 0 |
| Parity — the stage-6 legs (their name → ours) | 13 | 5 | 8 | 0 | 0 |
| **Total (6 tables)** | **39** | **24** | **14** | **1** | **0** |

*(Re-derived 2027-01-02 after the lane-owner appendix pass: the fake-sdk table
is **2 different** — row 26 moved from `unclassified` to `different` when the
upstream leg was found. The 6 tables' total is **39 rows · 24 matched · 14
different · 1 deferred · 0 unclassified**.)*

**Also not counted**: deferred **ledgers** (`their leg | blocked on`). A cell a
later sprint rewrote to `closed` / `LANDED` is a flip, not a current
deferral; a cell a later sprint contradicted without editing is a stale cell.
Neither is added on top of the status-table total.

### Deliverable 2 — the flip ledger, continued

The ledger above ("different → matched flips", 18 rows) is the state as of the
M7 bookkeeping pass. The flips below were found by **diffing the CLONE-MAP
cell-by-cell between the previous roll-up's baseline (`d99e089`, PR #85) and
this tree** — a mechanical diff of every table row's last cell, plus a
`git log -L` trace of each candidate row's history. Each is counted **once**.

| upstream name | was | fixing sprint | the assertion that changed | earlier cell updated? |
|---|---|---|---|---|
| `workflow_client_tests.rs::already_started_error_contains_run_id` | **different** (Lane 5c live integ, CLONE-MAP:3469) | **PR #66** (proto status-details, `ec9d04c`) | the assertion changed from *"the run id rides in the message"* (`assert status.message.contains(first_run_id)`) to upstream's own assertion: `if run_id is .Some(id) { assert id == first_run_id } else { assert false }`. `WorkflowStartError.from_status` now reads the id out of the `WorkflowExecutionAlreadyStartedFailure` detail, so the port asserts the **same thing upstream asserts**. | **no** — the Lane 5c cell still reads `different` (added with it in `326f375`, never edited) |
| `core_tests/query_eviction.rs::preserves_queries_buffered_during_same_run_eviction` | **different / LANDED partial** — *"12 of 36: counts 1–3 × cache 1 and 10 × both fetch flags"* | **PR #88** (gap-fixes-7, `bd79666`) | 12/36 → **36 of 36**. Two production changes closed it: `WorkflowsState.evict_finished_at_zero` retains a finished run at cache 0 so the ending-eviction path is expressible, and `workflows_enqueue_query_alongside` takes the slot permit **at enqueue** (`InboxQuery`) instead of at delivery, matching upstream's `initiate_shutdown` (which does **not** close the WFT semaphore). The mock-streaming table's cell went from *"matched for 12 of 36"* to *"matched for 36 of 36"*. | **yes** — the cell was rewritten in both places (the ledger row and the mock-streaming parity table) |
| `integ_tests/workflow_tests/modify_wf_properties.rs::sends_modify_wf_props` | **not ported** (the cell read *"the live describe-API memo. Needs the server and a lang worker."*) | **PR #88** (gap-fixes-7, `bd79666`) | the leg now runs **against the dev server**: `modify_wf_props_live_tests.blood` asserts Describe shows `cat_name=enchi`, `cute_level=9001`, no `temporary`, and that the history carries `WorkflowPropertiesModified`. The test plays lang; no `packages/workflow` edit was needed. | **yes** — the cell was rewritten to `✓ **LANDED** (feat/gap-fixes-7)` |
| `unchunked_local_activity_heartbeats_do_not_activate_lang` | **deferred** (*"the LA heartbeat timeout … + the Fanout driver"*) | **PR #87** (gap-fixes-6, `cf2a0fe`) | the deferral was **stale**: the Fanout driver (`RdFanoutWorkflow`) and `ReplayManager` were already in the tree (Lane 7). Both `legacy_query_before_heartbeat` values now run; the leg is matched. | **yes** — the cell was rewritten to `✓ **LANDED** (feat/gap-fixes-6)` |
| the `StartHeartbeatTimeout` (LA heartbeat) legs | **deferred** | **PR #85** (gap-fixes-5) | the manager records the deadline and emits `HeartbeatTimeout`; an eviction boundary aborts it; `after_heartbeat_deadline` does not report. | **yes** — rewritten to `✓ **LANDED** (feat/gap-fixes-5)` |

**Stale cells found by the same diff — a flip whose cell was not updated.**
These are *not* counted as matched rows (the cell still says otherwise), but
they are the ones a reader should not quote:

| upstream name | the stale cell says | the current verdict | fixing sprint |
|---|---|---|---|
| `core_tests/workflow_tasks.rs::both_normal_and_sticky_pollers_poll_concurrently` | `deferred (concurrent pool + mock that records sticky_queue_name)` (CLONE-MAP:2421, and the L0-c ledger at :2238 says *"still blocked"*) | **different** — *"both queues polled with two slots outstanding. Not their ratio balancer; one task per queue"* (CLONE-MAP:5029, PR #85's gap-fixes-5) | **PR #85** (`feat/gap-fixes-5`) |
| `envconfig`'s `tls_enablement` | `matched (on the carried field; **connect does not apply it**)` (CLONE-MAP:4944) | the verdict is still `matched`, but the **note is stale**: PR #87 applied `tls_options` at channel open (`https` scheme or `tls_options` present → `tls_url`; the server CA is consumed as a trust store). | **PR #87** (`feat/gap-fixes-6`) |
| `core_tests/queries.rs::query_replay_with_continue_as_new_doesnt_reply_empty_command`, `legacy_query_combined_with_timer_fire_repro`, `a_cached_run_takes_the_next_task_after_a_legacy_query_fails_to_catch_up` | *"**sub-blockers dissolved** (feat/gap-fixes-5, checked, not re-ported)"* | *"**narrowed** (feat/gap-fixes-7)"* — the poll-stream gap was stale; the catch-up leg now drives and its two asserts match. The **third** assert (zero query RPCs) does not, and the CLONE-MAP documents why rather than diverging from upstream. | **PR #88** (`feat/gap-fixes-7`) |
| the LA `payloads_too_large` sibling | *"the LA heartbeat timeout … + the Fanout driver"* (a blocker) | **DISSOLVED** — *"their `complete_local_act` only records a resolution; `local_activities.rs` has no `PayloadsTooLarge` check"*. There is no local-activity completion analogue to port. | **PR #87** (`feat/gap-fixes-6`) |

**The L0-c poller row's verdict change** — the one the previous roll-up
already documented in prose but did not put in the ledger — is here for
completeness, because it is a **verdict change** even though it is not a
different→matched flip: the `wft_poller.rs` timeout / shutdown / poll-error
row's cell was a prose note (*"not sticky-specific; the existing poller tests
cover the same stream behavior"*), so the roll-up counted it **unclassified**.
It now carries the verdict **different** (PR #84's ledger audit, recorded in
[docs/API-AUDIT.md](API-AUDIT.md) §7.8 item 2 and §7.8's resolution table):
the three behaviours are covered by named port tests
(`parked empty buffer poll returns promptly when the sink closes`,
`empty_response_after_shutdown_terminates_stream`,
`parked buffer poll keeps a task when shutdown closes the sink`), but
upstream's `new_wft_poller` **stream wrapper** is not ported. The cell was
edited; the roll-up's own prose already explained it.

### Deliverable 3 — how to recompute (the script is the source of truth)

**`tools/count-parity.py` is the source of truth for these totals from now
on.** `docs/COUNTS.md`'s numbers are a rendering of the script's output; if
they disagree with the script, the script is right and this document is stale.

<!-- The lines below are the MACHINE-CHECKED totals. `tools/count-parity.py
     --check` requires each of them verbatim: the two aggregate scope lines
     (the form CI has always quoted) AND the per-unit lines. A doc whose unit
     sub-counts are wrong but sum to the aggregate fails — that is the failure
     a mixed-unit table would otherwise hide. Edit them by re-running
     `tools/count-parity.py --totals` at the merged state, never by hand.
     Do not copy these lines anywhere else in this file: `--self-test` mutates
     one occurrence. The status-less unit line IS part of this block: a lane
     that adds a unit table with no `status` column does not move the
     aggregate (the row is not counted), so only this line can go red. The
     other two exception-count lines `--totals` prints (`unclassified-unit
     tables`, `ambiguous-unit tables`) are not part of this block; both are
     0 on this tree. -->
contemporaneous: 72 tables, 935 rows, 622 matched, 175 different, 137 deferred, 1 unclassified
inclusive: 73 tables, 975 rows, 660 matched, 177 different, 137 deferred, 1 unclassified
contemporaneous (legs): 69 tables, 809 rows, 564 matched, 168 different, 76 deferred, 1 unclassified
contemporaneous (names): 3 tables, 126 rows, 58 matched, 7 different, 61 deferred, 0 unclassified
contemporaneous (unclassified-unit): 0 tables, 0 rows, 0 matched, 0 different, 0 deferred, 0 unclassified
inclusive (legs): 70 tables, 849 rows, 602 matched, 170 different, 76 deferred, 1 unclassified
inclusive (names): 3 tables, 126 rows, 58 matched, 7 different, 61 deferred, 0 unclassified
inclusive (unclassified-unit): 0 tables, 0 rows, 0 matched, 0 different, 0 deferred, 0 unclassified
status-less unit tables (not counted): 19 (167 rows would be added)
     one occurrence. The two exception-count lines `--totals` prints after
     these (`unclassified-unit tables`, `ambiguous-unit tables`) are not part
     of this block; both are 0 on this tree. -->

> **Refresh (2027-01-02, branch `feat/leg-adjudication`).** These totals are re-measured at the
> merged tip after the leg-adjudication bookings: the leg unit grew 709 → 810 rows (the scenario
> adjudication booked 67 landed legs + 34 deferred legs into it) and the inclusive aggregate
> 835 → 936 rows / 70 → 72 tables (the two new booking tables). Reproduce with
> `tools/count-parity.py --totals`; `--check` is green.
>
> **Re-measured 2027-01-02 (`feat/name-audit`, `7d885da`).** The 61 deferred name rows were
> audited and **no verdict flipped**, so this block did not move: names stay **58 matched /
> 7 different / 61 deferred**, inclusive **936 = 810 legs + 126 names**. The one ledger edit
> in that pass corrected a blocker citation (`RegisterNamespaceOptions`) and left the verdict
> word `deferred`. Reproduce with `tools/count-parity.py --totals`.

> **Refresh (2027-01-02, branch `feat/search-attributes`).** The leg unit grew 810 → 849 rows:
> this lane's ONE new table (the 44-leg `search_attributes` module booking, CLONE-MAP §"The
> `search_attributes` module") plus the FIVE retired rows it supersedes (the leg-inventory
> `search_attributes` cluster row + the four leg-adjudication named-deferred rows whose blockers
> landed — a retired row leaves the population, so the aggregates move twice). Verdict movement:
> +42 matched, +2 different (the two `value_set_panics_*` legs — their `.expect` is the port's
> `fails`, the 2027-01-01 panic-to-fail mapping), −5 deferred. The inclusive aggregate follows:
> 936 → 975 rows / 72 → 73 tables. Tree state at this roll-up: offline **1257 passed / 100
> skipped** (1357 declared — the 45 new tests: 44 module legs + 1 client wiring test), lint at
> the 3-advice baseline, build 6/6. Reproduce with `tools/count-parity.py --totals`; `--check`
> is green.

```sh
# the whole roll-up, as a markdown table (this is what COUNTS.md quotes)
tools/count-parity.py

# the two scope totals, then the per-unit lines
tools/count-parity.py --totals

# machine-readable
tools/count-parity.py --json

# every row with its unit and its verdict cell
tools/count-parity.py --verbose

# fail if this document's stated totals disagree with the measurement
tools/count-parity.py --check

# prove the --check gate has teeth: break one number at a time and assert
# the check rejects each one (the standard tools/status.sh --self-test holds
# itself to)
tools/count-parity.py --self-test

# count a different CLONE-MAP (e.g. to reproduce a historical figure)
git show ecfcc1b:docs/CLONE-MAP.md > /tmp/cm.md
tools/count-parity.py --clone-map /tmp/cm.md
```

`--check` matches the two aggregate lines, the per-unit lines, **and** the
status-less unit exception line **verbatim** — it does not accept "the
number 99 appears somewhere", because a loose match would pass on a doc
that says 399, which is the drift the gate exists to catch. It also rejects
a document whose unit sub-counts are wrong while their sum still matches
the aggregate: that is how a name ledger can double `deferred` without a
new deferral. And it rejects a document that does not acknowledge a unit
table with no `status` column, even when the aggregate did not move: that
is how a blocker inventory can hide a landed leg.
`--self-test` breaks each of the 12 aggregate numbers in turn, then breaks
the unit sub-counts in a sum-preserving way, and asserts the check rejects
every one. It also measures a scratch document with one leg table and one
name table (reported separately) and a header that matches no known pattern
(reported as unclassified-unit, not counted as legs). It passes on this tree.

The script has no dependencies beyond Python 3 (no `blood`, no network, no
dev server), so it is cheap enough to run on every lane that adds a table.
**It IS wired into CI now** (2027-01-02, branch `feat/parity-ci-gate`): a
separate `parity` job in `.github/workflows/ci.yml` runs `--check` and
`--self-test`, and the job installs **no** Blood toolchain — the script reads
only the two checked-in docs, so the job costs ~0.1s. It is its own job so a
stale roll-up reports as **`parity` failing**, not as a confusing `test`
failure. **When you add or edit a parity table, refresh this document's totals
in the same commit** — `tools/count-parity.py --check` will fail otherwise, and
that is the point.

**What the script does NOT count**, stated so a reader knows the boundary:
the 3 excluded surface tables (L0-k helpers, RPC widening, the builder-field
inventory); the deferred **ledgers**; and the file-mapping tables
(`file | their source`). **The 6 parity tables that had no `status` column
(39 rows) were marked on 2027-01-02 by the M3 marking lane and ARE counted
now** — they are the ones listed in §"Parity tables that were NOT counted —
RESOLVED".

### Deliverable 4 — the headline, restated with its sources

| claim | value | where it comes from |
|---|---|---|
| parity rows | **546** across **53** tables | `tools/count-parity.py` |
| matched / different / deferred | **444 · 85 · 15** (+2 unclassified) | `tools/count-parity.py` |
| PRs | **89 opened, 88 merged**, #16 closed-unmerged | `gh pr list --state all --limit 300 --json number,state,mergedAt --jq 'length'` (and `--state merged`); the `--limit` is not optional — `gh`'s default page size is 30 |
| tests | **1003 offline passed / 48 skipped / 0 failed** (1051 declared) · **1046 live passed / 5 skipped / 0 failed** | `blood test` and `TEMPORAL_LIVE=1 blood test`; the README's Status block, which `tools/status.sh` generates and `--check` gates |
| state machines | **15** of upstream's **16** live; **169** coverage rows | `rg -c 'pub const [A-Z_]+_TRANSITIONS' packages/core/machines.blood` (15) and `rg -c '^\s+covered_transition\(' packages/core/machines.blood` (169 — the looser pattern also matches the `pub fn` definition and reports 170) |
| the 16th machine | the **Nexus** machine — **phased** for the submission | [docs/NEXUS-SCOPE.md](NEXUS-SCOPE.md) (the sizing report) and [CLONE-MAP.md](CLONE-MAP.md) §"Scope decision — Nexus is PHASED for the submission" (the decision record) |
| the >4 MiB blocker | grpc hardcodes `max_send_body` at **4 MiB**; Temporal's decode cap is 128 MiB, so the port cannot send a payload over 4 MiB end-to-end | [CLONE-MAP.md](CLONE-MAP.md) spike results / "ENVELOPE BLOCKER"; README's Limitations |
| capability gap 1 | **client mTLS** — Blood's channel has no client-cert slot, so `client_tls_options.client_cert` / `client_private_key` are **refused at channel open** rather than silently dropped | [CLONE-MAP.md](CLONE-MAP.md) §"TLS fields (POLISH #8)"; README's Limitations |
| capability gap 2 | **a SNI that differs from the connect host** — `tls_options.domain` is consumed only when it equals the connect host; `tls_url` always verifies `url.host` | same |

### The tree state at this roll-up

Measured on this branch, `main` @ `68694f4` (PR #89):

```
blood check                 # ok: check
blood test                  # picked=1051 executed=1051 passed=1003 failed=0 skipped=48
blood lint                  # 3 advice (the baseline; 0 new)
sh tools/status.sh --check  # green — README's Status block matches the measurement
```

The live row was **measured**, not derived: a dev server answered on
127.0.0.1:7233 during this pass.

### Machine count — correction (2027-01-01, `feat/counts-refresh`)

The section above says **170** coverage rows. The current tree has **169**:
`rg -c '^\s+covered_transition\(' packages/core/machines.blood` → 169. The
looser `rg -c 'covered_transition('` reports **170** because it also matches
the `pub fn covered_transition` **definition** at `packages/core/machines.blood:569`.
The 170 was correct for its own commit and is left in place; the ledger-audit
pass recorded the same correction in [CLONE-MAP.md](CLONE-MAP.md) §"the '170
coverage rows' figure is one too many" and PR #84 fixed the README's row to
169. `tools/status.sh` now generates the README's row with the anchored
pattern, so the number cannot drift again.

---

## Roll-up refresh (2027-01-02, `feat/parity-ci-gate`, base `6ac5c3a`)

**The totals moved by exactly one row, and the CI gate moved in.** Everything
above is a dated snapshot and is left as it was written; what follows is this
pass's recomputation.

### The totals

**The canonical total lines live in ONE place only** — the machine-checked block
in §"Deliverable 3 — how to recompute" above, aggregate lines and per-unit
lines together. They are not repeated here on
purpose: `tools/count-parity.py --check` looks for the canonical form
*anywhere* in this document, so a second copy would leave a stale one behind
and the self-test — which breaks ONE number at a time in a scratch copy and
mutates a SINGLE occurrence — would no longer see its own mutation. One copy,
one number, one edit. The split those lines report is stated in §"What a row
is", in words, not as a second copy of the lines.

The movement against PR #92's figures (52/506/405/83/15/3) is
**405 → 406 matched** and **3 → 2 unclassified**: the `ModifyWorkflowPropertiesMachine`
table's last row (`sends_modify_wf_props`) was the **malformed 2-cell row** — 2
cells against the table's 3-cell header, with the status cell reading
`✓ **LANDED** (feat/gap-fixes-7)`, which is not one of the three verdict words.
The script counted it unclassified and reported the malformation.

**Its verdict is knowable from the tree, so the row was fixed** — a 3-cell row
reading `matched`, with the evidence type: **tree-proven**,
`packages/core/modify_wf_props_live_tests.blood` carries
`test "live: sends_modify_wf_props — describe and history show the upserted memo"`,
asserting the same observables upstream asserts (`cat_name=enchi`,
`cute_level=9001`, `temporary` removed, `WorkflowPropertiesModified` in the
history). The reasoning is recorded in
[CLONE-MAP.md](CLONE-MAP.md) §"The two unclassified parity rows — adjudicated".

### The second unclassified row is unclassified ON PURPOSE

L0-g's `per_worker_ratelimit` row is a **cross-reference, not a parity row**: its
port cell is `—` and its status cell says *"not this slice (rate limiter, not
heartbeats)"*. The leg **is** ported and **is** a parity row — in the **Poll
rate limiter** table, where it reads `matched`. Marking the L0-g row `matched`
or `deferred` would **double-count a leg already counted where it belongs**, and
inventing either verdict would be wrong: it is neither ported by this lane nor
deferred by it. It stays unclassified. **Judged 2027-01-02** and recorded in the
CLONE-MAP so nobody re-litigates it.

### The gate

`tools/count-parity.py` is now **wired into CI**: a separate `parity` job in
`.github/workflows/ci.yml` runs `--check` and `--self-test`. It installs **no**
Blood toolchain — the script is stdlib-only Python 3 and reads only the two
checked-in docs — so the job costs **~0.1s** and needs no dependency fetch. It
is its own job so a stale roll-up reports as **`parity` failing**, not as a
confusing `test` failure. The job was **observed failing** on a deliberately
stale total before it was allowed to pass.

### The tree state at this roll-up

Measured on this branch, `main` @ `6ac5c3a`:

```
blood check                 # ok: check
blood test                  # picked=1005 executed=1005 passed=1005 failed=0 skipped=0
blood lint                  # 3 advice (the baseline; 0 new)
sh tools/status.sh --check  # green — README's Status block matches the measurement
tools/count-parity.py --check    # green — the roll-up matches the tree
tools/count-parity.py --self-test # green — the check rejects every wrong number
```

### Refresh 2027-01-02 (gatekeeper, at the merge of `feat/appendix-close`)

Three things moved the totals since the paragraph above was written, and one
internal contradiction was found while doing it:

1. **This lane's appendix work** resolved 12 inference-based rows (see the
   `Net:` block), flipping two verdicts.
2. **PR #95** added a 9-row parity table (the worker-descriptor heartbeat legs),
   which is why the table count is 53/54 rather than 52/53.
3. **Vocabulary fix.** Six of those nine rows read `blocked on <symbol>` in the
   `status` cell. The parser reads the first *verdict word*, so they counted as
   **unclassified** — six rows of drift created by prose, not by missing work.
   They are now `deferred — blocked on <symbol>`, which is what they are: legs
   with a named blocker, not rows without a verdict. Unclassified is back to 1
   (the L0-g `per_worker_ratelimit` exclusion note that PR #94 judged as not a
   parity row).
4. **The contradiction:** this document's own headline said `405 matched / 1
   unclassified` while its summary table said `406 / 2` — both were stale
   snapshots of different commits. The canonical `tools/count-parity.py
   --totals` line binds, as PR #92's note already said; the prose and the table
   now agree with it at `ccc8550` + this lane.

### Refresh 2027-01-02 (gatekeeper, at the merge of `feat/gap-fixes-8`)

Re-measured at the merged state, because two lanes moved the same rows and the
second one's numbers were its own pre-merge view: sprint #8 landed 5 heartbeat/
sticky legs (3 of them flipping from `deferred` to `matched`, which is why
deferred is 21 → 18 while rows only grew +3) and PR #98's salvaged
legacy-query LA leg added the 55th table row. Canonical lines, the headline and
the summary table now all agree with `tools/count-parity.py --totals` at
`b63b409` + this lane.

The merge also produced the first **conflict inside the generated Status block**
— both lanes ran `tools/status.sh --write`, so both rewrote the same lines. The
resolution is mechanical: take either side and re-run `--write` at the merged
state. Never hand-merge a generated block.

## Roll-up refresh (2027-01-02, `feat/integ-tail-2`, base `2536161`)

**Two tables added, both by the INTEG-TAIL lane; the canonical total lines moved
once.** Everything above is a dated snapshot and is left as it was written.

### The two new tables

| table | rows | matched | different | deferred | what it is |
|---|---:|---:|---:|---:|---|
| *Parity — the 8 ported legs (their name → ours)* | 8 | 7 | 1 | 0 | the INTEG-TAIL lane's live legs in `packages/core/live_integ_tail_tests.blood` |
| *Parity — the leftovers that stay blocked (re-verified, with the CURRENT symbol)* | 15 | 0 | 0 | 15 | the sweep's leftovers, re-checked against the tree, each with its CURRENT blocker and owning lane |

The second table is new in KIND for this document: a **deferred row that names the
symbol it waits on**. The sweep (PR #91) classified 472 leftovers in prose; this
lane re-checked **every** one of the four named groups and wrote the surviving
blockers as ROWS, so the count is machine-measured like the rest and a reader can
see the blocker without reading prose.

### The movement

The two new tables carry **8 + 15 = 23 rows**, of which 7 are `matched`, 1 is
`different` and 15 are `deferred`. The lane's own movement, against the state it
branched from (`2536161`):

| | tables | rows | matched | different | deferred | unclassified |
|---|---:|---:|---:|---:|---:|---:|
| before (`2536161`) | 56 | 561 | 455 | 87 | 18 | 1 |
| this lane, merged onto `0037750` | 59 | 590 | 465 | 89 | 34 | 2 |

The merged figures include the two sibling lanes' own tables (PR #101's
rate-limit hardening and PR #102's cancel lang surface), so the movement is the
SUM of three lanes, not this lane's alone. The canonical lines are measured, not
hand-added.

### Why 15 deferrals is not a regression

A `deferred` row is **not** a lost row — it is a leg whose blocker is **named at
the symbol level**, so the next lane can check it in one `rg`. Before this pass
those 15 blockers lived only in the sweep's prose (or in nothing at all, which is
what PR #97's absence sweep found). The count of deferred rows went UP because
the deferrals became **countable**, not because more legs were abandoned.

The **TEN blockers that dissolved** are in the CLONE-MAP's §"The blockers that
DID dissolve" list, and the two **absence claims that were half-stale** (the
search-attribute carry-over and the continue-as-new suggestion) are in its §"What
the re-verification found on the ABSENCE side". Both halves of the standing rule —
check before porting AND before deferring — are recorded there.

### The tree state at this roll-up

Measured on this branch, at the merged state (`0037750` + this lane):

```
offline:  1017 passed / 92 skipped   (1109 declared)
live:     the "live integ:" family  38/38 green against the dev server
lint:     3 advice (the baseline; 0 new)
build:    6/6 examples
```

The offline pass count is **1017**, not 1015: the two sibling lanes added two
offline legs. This lane's own contribution is **+8 live-gated skips** (the eight
`TEMPORAL_LIVE` skips its new file carries) — the declarations and the skips move
together, and the PASS count is unchanged by this lane.

### Refresh 2027-01-02 (gatekeeper, at the merge of `feat/multi-worker-registry`)

Re-measured at the merged state. Three lanes moved the same roll-up since the
last refresh: the registry lane's 18 `worker.rs` legs + 5 lifecycle legs, PR
#103's 15 survivor rows (which is why `deferred` is 18 → 34 — those are rows the
tail sweep *made countable*, not rows that regressed), and PR #102's 4
port-only `ACTIVITY` rows. Canonical lines, the headline and the summary table
now agree with `tools/count-parity.py --totals`.

The machine row is corrected too: **173 coverage rows**, not 169 — PR #102 added
13 transition rows for the immediate-cancel machine, and the inventory's "all 15
tables match leg for leg" claim was stale (14 exact + 4 port-only `ACTIVITY`
rows). `tools/machine-compare.py` (PR #104) is the paren-balanced scanner that
now enforces that comparison; the 2027-01-01 parser it replaced under-counted
upstream legs whose event carries a payload type.

### Refresh 2027-01-02 (gatekeeper, at the merge of `feat/wft-buffer`)

Re-measured at the merged state, and the reason this section keeps growing is
worth naming: **three of the numbers in this document disagreed with each other
before I touched it** — the headline said 94 different / 29 deferred, the summary
table said 90 / 31, and the canonical lines said 97 / 22, because each landing
updated the lines it cared about and left the others at its own pre-merge view.
`tools/count-parity.py --totals` is the only source of truth; all three sites now
carry its output (575 / 450 / 98 / 25 / 2 contemporaneous, 615 / 488 / 100 / 25 /
2 inclusive).

Two landings moved it since the last refresh: PR #113 reclassified seven rows
from `deferred` to coverage that already existed, and the buffer seam flipped
`queries_handled_before_next_wft` `deferred → different`. Net: rows unchanged at
611, matched unchanged at 488, different 99 → 100, deferred 22 → 21.

**And a gatekeeper error worth recording, because it is the kind a tool exists to
catch.** Resolving the CLONE-MAP conflict by *union* — the right move for an
append-only prose section — was the wrong move for a **table**: concatenating both
sides left three copies of the `shutdown_aborts_actively_blocked_poll` row and
three of the `queries_handled_before_next_wft` row, which `count-parity.py`
happily counted as four real rows. The first measurement after my merge therefore
reported 615 rows / 25 deferred, and I had already written a plausible-sounding
explanation for the +4 ("newly-countable deferrals") before the dedupe showed the
truth: the ledger grew because **I** duplicated it. Rule adopted: union resolves
prose, **dedupe by key** resolves table rows, and any merge that moves a parity
count gets re-measured twice — once as merged, once after checking for duplicated
keys.

## Roll-up units (2027-01-02, `feat/parity-units`)

PR #117 added a status table of public API type names. The roll-up counted
its 21 `deferred` rows as test legs, so inclusive `deferred` read 42 and the
row total grew by 21 with no new behavior deferred. The ledger table was not
edited — the rows are fine. The roll-up now classifies each table by its
header and reports legs and names separately. The rule and the current split
are in §"What a row is"; the machine-checked lines are in §"Deliverable 3".
A header that matches neither pattern is listed, not silently counted as
legs. A conflict inside a parity table is still resolved the way §9a of
[LEDGER-AUDIT.md](LEDGER-AUDIT.md) says: union for prose, dedupe by key for
rows, then re-run `--totals` — and copy the per-unit lines with the
aggregate, because a sum that survived the merge can still be the wrong unit.

### Refresh 2027-01-02 (gatekeeper, at the merge of `feat/wait-condition`)

Re-measured at the merged state, and the first refresh done under the unit-aware
roll-up (PR #118), which changes what "40 deferred" means: **19 are upstream test
legs, 21 are public API names** in PR #117's deferral ledger. The leg rows stayed
at 611 across that landing — the unit split is what proves the ledger didn't
inflate the coverage story, and it is why `matched` never moved when `deferred`
doubled.

This lane's own delta is two leg rows, `deferred → different`
(`workflow_cancellation_propagates_to_operations` and one sibling), which is why
legs' `different` is 100 → 102 and `deferred` 21 → 19 with rows unchanged.

Two gatekeeper notes on the mechanics: (1) pasting `--totals` output verbatim
into the canonical block also pulled in the two **exception-count** lines the
block's own comment says are not part of it — removed, and `--check` still green;
(2) the CLONE-MAP conflict was unioned per §9a, and the unit-aware `--totals`
confirmed no table row was duplicated (leg rows 611, unchanged), which is the
check §9a asks for.

### Refresh 2027-01-02 (SETTLE POLISH #6, branch `feat/typed-handlers`)

The typed-handler-surface lane added **one parity table / 8 leg rows**
(`registration_tests.blood`'s descriptor + enumeration + the two registration-guard
legs; `signal_query_tests.blood`'s fallible-query + the two decode-failure legs):
**494 matched · 106 different · 17 deferred legs · 21 deferred names · 2
unclassified** — re-measured at `b0f0f3a` with `count-parity --clone-map`, not transcribed. The 8 rows are 5 matched + 3 different (the two registration
guards + the run-input decode leg are the `different`s — each dated in
CLONE-MAP's SETTLE POLISH #6 entry).

The suite moved with them: **1180 → 1187 offline passed** (the 7 new legs — the
guard legs each cover three kinds in one leg) and **1269 → 1276 live passed**
(no new live legs; the offline legs ride the live suite). **120 PRs merged**
(121 opened). The canonical block + the headline were refreshed in the same
commit per the standing rule; `count-parity --check` + `--self-test` green.

### Refresh 2027-01-02 (gatekeeper, at the merge of `feat/core-seams`)

Leg rows unchanged at 611 — this landing moved **verdicts**, not coverage:
`fail_legacy_query` (`with_nde`) landed `matched` via the faithful `[TMPRL1100]`
prefix, and `both_normal_and_sticky_pollers_poll_concurrently` **dissolved** (it
already existed as `different`; the row was stale, not the code). Deferred legs
19 → 17. The §9a check was run and passed: the CLONE-MAP union left the leg-row
count exactly where main had it, so nothing was double-counted.

The remaining 17 are now each named at a symbol (a `StickyPollerShared` watch,
no Nexus machine, `ResourceBasedSlotSupplier`, no trait objects, experimental
external storage, `VersioningOverride` / `WorkerDeploymentBased`, an in-memory
poller meter, `PluginInfo` / `StorageDriverInfo`, `WorkerConfig.storage_drivers`,
the remote-activity WFT-timeout heartbeat, `WorkerInterceptor
.on_workflow_activation_completion`) — which is the state a submission wants:
a queue with reasons, not a percentage.

### Merge re-measurement 2027-01-02 (origin/main #121 `feat/core-seams` into `feat/typed-handlers`)

The core-seams lane landed underneath: two verdicts `deferred → different`, no
new leg rows (their refresh note above; §9a union verified — the merged
CLONE-MAP leaves leg rows at **619 = 611 at main + this lane's 8**, nothing
double-counted). Post-merge suite: **1188 offline passed / 99 skipped** and
**1278 live passed / 9 skipped**, 0 failed in both. The headline + the
canonical block were re-pasted from `--totals` at the merged state (the
comment above's rule: never by hand).

### Refresh 2027-01-02 (`feat/parity-blind`) — the silent skip, reported

Wiring the status-less exception line into `--check` forced this edit. The
line was not in the block, and the check went red until it was. What it
revealed, measured, not estimated: **19 unit tables with no `status` column,
167 rows, not counted.** A blocker inventory is not a verdict table, so the
rows were not folded into the denominator. The canonical aggregate lines
above did not move. The decision — which of those 17 are inventories and
which lost a column — is the next commit, not this one.
### Refresh 2027-01-02 (`feat/parity-blind`) — the booking
Re-measured after the booking, by re-running `--totals`, not by hand. The
17 status-less tables were each read. None had lost a `status` column: the
headers are the ones they were written with, and the cells are blocker
prose, pin lists, location maps, or `landed` / `dissolved` / `still blocked`
— not `matched` / `different` / `deferred`, except six `DEFERRED` cells in
the macro-omission ledger, which is not a parity table. They stay
un-counted. The exception line does not move.
What moved is one booked row, not a landing. `build_id_set_properly_on_query_on_first_task`
was already an offline pass (PR #124) and lived only in the harvest's
blocker inventory. It is now a counted leg row, `different — the layer/mocks`.
Inclusive **63 tables / 745 rows → 64 / 746**; leg rows **619 → 620**;
`different` **106 → 107**. Deferred legs stay **17**. Name rows stay **126**
(two tables) — this booking is in the leg unit, so it moved nothing there.
No test was added.

### Refresh 2027-01-02 (`feat/unbooked-legs`) — the 21 legs the roll-up never counted

PR #127 made `count-parity.py` **report** the tables that carry a leg/name
header but no `status` column (19 tables, 167 rows, not counted). Running that
report against the ledger showed what nobody had seen: **21 distinct upstream
legs are named as blocked or unportable in those tables and appear in NO counted
row.** The "17 deferred leg rows" headline was accurate about what it measured
and **smaller than the honest denominator** — in the flattering direction, which
is the one a reviewer checks.

Each of the 21 was adjudicated against the port by the §115 rule (**search by
scenario, not by name**) and against the READ-ONLY reference at
`~/Projects/sdk-rust` @ `5aee6c9`, and **booked** in a counted row (a booking,
not a landing — PR #117's rule, no new test). Two new tables in
[CLONE-MAP.md](CLONE-MAP.md) §"Parity — the 21 legs the blocker tables never
counted":

- **16 distinct core/queries legs** (the 21 names dedupe to 16 by upstream
  function name — several rows spell the same leg with two path prefixes).
  **10 landed under another name** (8 `matched`, 2 `different`) — the port
  already carries each one by its own upstream name in `packages/`:
  `continue_as_new_legs_tests.blood::continue_as_new_preserves_some_values`,
  `gap_wft_limits_tests.blood::{payloads_too_large_doesnt_spam_task_fails,
  grpc_message_too_large_doesnt_spam_task_fails}`,
  `gap_cache_cap_tests.blood::slot_provider_cant_hand_out_more_permits_than_cache_size`,
  `gap_wft_heartbeat_tests.blood::wft_heartbeat_carries_lang_versioning_behavior`,
  `gap_hung_rpc_tests.blood::worker_shutdown_awaits_activity_completion_flushing_result`,
  `core_activity_tasks_tests.blood::graceful_shutdown`,
  `queries_tests.blood::{query_replay_with_continue_as_new_doesnt_reply_empty_command,
  legacy_query_combined_with_timer_fire_repro}`, and
  `core_updates_tests.blood::ux_persisted_update_completion_replays_deterministically`.
  **6 genuinely blocked** (each names its blocking symbol): the page-fetch gate
  (`jobless_replay_autocompletions_resume_in_fetch_completion_order`), the
  spinning poller (`buffered_work_drained_on_shutdown`), the permit-accounting
  race (`no_race_acquiring_permits`), the late-successful-reload discard
  (`ignores_reload_for_timed_out_task_after_retry_advances_cache`), production
  GAP 5 (`retryable_net_error_exhaustion_is_nonfatal`), and Nexus
  (`test_task_type_combinations_unified`).
- **6 macro-crate legs** — booked `deferred`, language-forced (Job 2's symmetry
  ruling: the roll-up counts 80 deferred NAMES, so a deferred LEG belongs in it
  too; each of these pins a **compile-time** observable, which is not a runtime
  behavior at all).

**One path correction.** `replay_persisted_update_completion` was booked under
`core_tests/workflow_tasks.rs`; upstream it is a **HELPER** in
`crates/sdk-core/src/core_tests/updates.rs:569`, not a `workflow_tasks.rs` test
(`rg -n "replay_persisted_update_completion" crates/` → `updates.rs` only). The
verdict is `different` (the port pins the update half; their patch half is a
production gap).

**The arithmetic.** Inclusive **64 → 66 tables**, **746 → 768 rows**; leg rows
**620 → 642**; `matched` **494 → 502**; `different` **107 → 109**; deferred legs
**17 → 29**; deferred names **80** (unchanged — both new tables are in the leg
unit). Contemporaneous: **63 → 65 tables**, **706 → 728 rows**, leg rows
**580 → 602**, `matched` **456 → 464**, `different` **105 → 107**, deferred legs
**17 → 29**. **The status-less exception line does not move** (19 tables / 167
rows) — the fix was a **booking**, not a recount. No test was added; the
offline suite is unchanged at **1193**.

### Refresh 2027-01-02 (the `feat/client-names` lane — the 105 `temporalio-client` names)
**Leg rows UNCHANGED at 619. No leg row was added, moved or flipped by this lane** — the
§9a check: the lane appends one table, and it is a **name** table, so the leg unit does not
move. The proof is in the **per-unit lines of the canonical block above** — read the
`inclusive (legs)` line (unchanged) against the `inclusive (names)` line (1 table → 2 tables,
21 rows → 126 rows). *Those lines are quoted only in the canonical block, by the file's own
rule: the `--self-test` mutates one occurrence of each, so a second copy elsewhere in this file
would let a stale doc pass the gate.*
**What moved:** the roll-up gained **one table** — CLONE-MAP §"The `temporalio-client` surface —
the 105 unexamined names, ledgered" (`| upstream name | status |`, 105 rows) — and the name unit
gained **105 rows**: **46 `matched`** (the names the port serves under a different name or
shape) and **59 `deferred`** (the names that are genuinely absent). The aggregate deferred count
therefore reads **97**, of which **17 are legs and 80 are names** — the same category error
PR #118 fixed for `temporalio-common`, now closed for the client crate as well.
The **canonical block above** was re-pasted from `--totals` at the merged state (the comment
above's rule: never by hand). `tools/count-parity.py --check` is green and `--self-test` is
green.
**This lane is docs-only.** No package changed, so the offline count stays **1188** and the
lint count stays at the **3** baseline. The live suite was **not run** (a sibling lane owns the
dev server).
