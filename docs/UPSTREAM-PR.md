# An independent Blood-language port of `temporalio/sdk-rust`

**What this is.** An independent, from-scratch port of
[`temporalio/sdk-rust`](https://github.com/temporalio/sdk-rust) at commit **`5aee6c9`** (v1.4.0)
into the [Blood](https://github.com/anomalyco/blood) language (0.0.28). **No code is shared with the
Rust SDK** — a re-implementation against the same wire protocol and the same behavioural oracle, not
a translation, binding or wrapper. MIT attribution is preserved per file (each names its upstream
path and commit); the vendored `.proto` trees keep their own upstream licenses.

I am asking whether an independent-language port of this SDK is in scope for this repository, and if
so, what a good home for it looks like.

*(Everything below was measured at the tip of this merge — **143 PRs opened, 142 merged** before this
branch's own landing; #16 is the one closed-unmerged PR — by re-running the tools named
beside each figure. The counts since the `8904f75` reading are in
[`docs/SUBMISSION.md`](SUBMISSION.md) §1; the headline figures here were **re-measured on
2027-01-02 at `a397abc`**, not carried forward. The longer audit
trail is in [`docs/SUBMISSION.md`](SUBMISSION.md), measured at the same commit.)*

## What is demonstrated

**The suite.** `blood test` — **1212 passed, 100 skipped, 0 failed** (1312 declared). With a dev
server: `TEMPORAL_LIVE=1 blood test` — **1303 passed, 9 skipped, 0 failed**. *(`tools/status.sh
--check` at this tip, verdict cache bypassed; the live row is the README's measured figure.
Both numbers were **re-run in a fresh clone on 2027-01-02** — the offline suite as
`picked=1312 passed=1212 skipped=100 failed=0`, the live suite cacheless as
`picked=1312 passed=1303 skipped=9 failed=0`; see
[`docs/VERIFY-LOG.md`](VERIFY-LOG.md) §1.)*

**The interop proof.** CI runs Temporal's *own* Rust `hello-world-worker` — built from sdk-rust at
the pinned ref — against this client, failing the job if any test skips. From the recorded
transcript ([`parity/interop/2026-12-31-rust-worker.md`](../parity/interop/2026-12-31-rust-worker.md)):
Blood `start_workflow` → the Rust worker picks it up; Blood `get_result` → `"Hello, Temporal!"` in
**36 ms** (the CI re-measure in the CLONE-MAP reads **32 ms**) on one long poll; the Rust data
converter decodes our start payload; 8 concurrent `get_result` long polls on one channel pool all
succeed; two *parked* long polls overlap for real (3002 ms vs 6003 ms sequential); the history is 11
events — two workflow tasks and one activity.

**The machine inventory.** **15 of upstream's 16 live workflow state machines** are ported, covering
**173 rows**, and **14 of the 15 tables match upstream leg for leg in both directions** — no
upstream leg missing, no row of ours extra. The comparison is mechanical: each upstream `fsm!` leg's
`(from_state, event, to_state)` triple is checked against every `covered_transition(...)` row after
normalising the event name, and `python3 tools/machine-compare.py` re-derives every verdict from
scratch. The one divergent table (`ACTIVITY`, 4 port-only rows) is a dated, deliberate divergence
([`docs/MACHINE-INV.md`](MACHINE-INV.md)). Upstream's live leg count is 169 — 214 written, minus the
43 Nexus legs and the 2 in a machine upstream has *written and parked*.

**The parity roll-up — two scopes, two units, both stated.** *(`python3 tools/count-parity.py
--totals`.)*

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

**Do not blur these.** `contemporaneous` excludes the reconstructed Lane 1 table; `inclusive` adds it
back. Within each scope **810 leg rows ≠ 936 rows**: the extra 126 are public API *type names* in three
tables (`CoreMeter`, `CustomMetricAttributes`, `Slot`, `StartWorkflowInput`, …) — a different unit,
not 126 unported tests. So **deferred is 81 legs + 61 names = 142**, neither 142 legs nor 81. The 1 `unclassified` figure is a
verdict cell with no verdict word; it is reported by name, never dropped. The status-less line
is unit tables with no `status` column — blocker inventories, not verdicts, and not in the
denominator. Leg rows are also not unique upstream tests — the roll-up keys on *(upstream name, leg)*.

**The leg denominator is measured: 1,675 declared, 702 booked, 102 inapplicable, 16 duplicates,
855 genuinely unlanded.** `tools/leg-inventory.py` joins every declared upstream test fn against the
ledger's booked rows and classifies the residue into five buckets ([docs/LEG-INVENTORY.md](LEG-INVENTORY.md)
carries the canonical block; `--check` gates it, as the **eighth** of the nine ledger gates since
PR #139). Of the 702 booked, **229 are §115-search false absences** — landed-but-unbooked — booked
by the inventory itself (160, a **13.6 %** rate over the **pre-inventory** 1,174-fn residue) and
by the scenario adjudication that followed (69 more; the ≥70 % word-overlap band converted
**34.9 %** to full landings, the 50–70 % band **0 %**). Every one is a booking, not a landing. The
combined rate is **229 of the 1,134-fn residue = 20.2 %**. The **68 deferred legs are the
known-unlanded BOOKED set** (each naming its blocking symbol), but they were never the whole LEG
set: the 855 residue is **68 + 786 with no port test of that name + 1 §115 false-name-hit
ruling**. Before 2027-01-02 the roll-up said **17 deferred leg
rows** while **21 upstream legs named as blocked or unportable in the non-counted blocker tables
appeared in NO counted row** — the headline was accurate about what it measured and smaller than
the honest denominator, in the flattering direction. Those 21 are now booked (10 of them were
already carried by the port under another name; 12 are genuinely unlanded). **A denominator is only
honest if the search for its own omissions is mechanical** — PR #127's report of the status-less
tables is what made them discoverable, which is the argument for **reporting** rather than silently
recounting. The status-less exception line does not move: a blocker inventory is not a parity table.

**And 855 is an upper bound, not a floor.** The tool bands the residue by best word-overlap
against the port's test names; the scenario adjudication **tested those bands** by ruling each
fn on both sides. The ≥70 % band converted **34.9 %** to full landings; the 50–70 % band
converted **0 %** — 13 partial, 15 not-landed, **zero** landed — because in 11 of those 13 the
carrying test cites a **different** upstream oracle. **The overlap found the neighbour, not the
leg.** So **127 of the 238 ≥50 %-candidate fns are still un-adjudicated**, the mid band needs a
*different* method (reading the upstream oracle against the port's, side by side), and the number
cannot yet be called honest. The measured rates are in
[docs/SUBMISSION.md](SUBMISSION.md) §1.3 and
[docs/LEDGER-AUDIT.md](LEDGER-AUDIT.md) §11.21.

## How to verify in 10 minutes

**Executed end-to-end on 2027-01-02 at `946d8f9`, in a fresh clone, by someone
who had not seen this repo before.** The transcript — every command, every
result, every wall-clock time, and every step that failed as written — is
[`docs/VERIFY-LOG.md`](VERIFY-LOG.md). Read it if you want the receipts; this
is the short version. **The gate list has grown since that run** (`api-audit-count.py
--check`, `leg-inventory.py --check` and `gate-inventory.py --check` landed after
it), so the transcript's step list is shorter than the block below; the added
commands are the same ones CI runs, and **all nine gates are green at `a397abc`**.

**Two prerequisites, both stated up front because a stranger cannot guess
them:**

```sh
# 1. the PINNED Blood toolchain. `curl ... | sh` installs the LATEST Blood, and
#    Blood refuses a checkout pinned below its minimum allowed checkout pin --
#    so the floating installer gets you a hard error on the first command.
#    `tools/ci-setup.sh blood` reads the pin out of workspace.blood and installs
#    THAT version from the matching tag. It is what every CI job runs.
#    Needs Clang 16+ (macOS: `xcode-select --install`; Linux: `apt install clang`).
sh tools/ci-setup.sh blood
export PATH="$HOME/.blood/bin:$PATH"
blood --version          # -> blood 0.0.28

# 2. the upstream reference checkout, for the three gates that measure UPSTREAM's
#    tree (api-audit, machine-compare, leg-inventory). READ-ONLY; point the tools
#    at it if it is not at ~/Projects/sdk-rust. CI checks out the same pinned ref.
git clone https://github.com/temporalio/sdk-rust.git ~/Projects/sdk-rust
git -C ~/Projects/sdk-rust checkout 5aee6c924f036acff448acb07422745c7e348a95
```

Then:

```sh
git clone https://github.com/sourceblender/temporalio-sdk-blood.git && cd temporalio-sdk-blood

blood test                                        # -> picked=1312 passed=1212 skipped=100 failed=0
blood check && blood lint                        # -> ok; 3 intentional advice findings
sh tools/build-examples.sh                        # -> 6/6 build targets
sh tools/status.sh --check                        # -> the README's Status block is current
python3 tools/count-parity.py --check             # -> the parity roll-up is current
python3 tools/count-parity.py --self-test         # -> the gate above has teeth
python3 tools/api-audit-count.py --check         # -> docs/API-AUDIT.md's coverage block is current
python3 tools/api-audit-count.py --self-test      # -> the method did not drift, and the check above has teeth
python3 tools/machine-compare.py --check          # -> every machine-table divergence is documented
python3 tools/machine-compare.py --self-test      # -> the gate above has teeth
python3 tools/doc-dates.py --check                # -> no doc date is outside [2026-12-31, 2027-01-02]
python3 tools/leg-inventory.py --check            # -> docs/LEG-INVENTORY.md's denominator is current
python3 tools/gate-inventory.py --check           # -> every tools/ --check and --self-test is a CI step
python3 tools/gate-inventory.py --self-test       # -> an unwired check is red; an unclassifiable usage block is not a clean result
```

**Two notes on the clone.** Do **not** use `--depth 1`: `doc-dates.py` measures
against the repository's *first* commit, and on a shallow clone it refuses
("shallow repository; … Fetch the full history"). And the three upstream-measuring
gates read `~/Projects/sdk-rust` by default; if your checkout is elsewhere, set
`API_AUDIT_UPSTREAM_ROOT=<path>/crates`, pass
`--upstream-dir <path>/crates/sdk-core/src/worker/workflow/machines`, and give
`leg-inventory.py` `--upstream <path>`.

**Timing, measured:** ~2 min 30 s for a reviewer who already has Blood 0.0.28
installed and a dev server up; ~3 min cold (adding the toolchain download).
The 10 minutes is honest — the margin is spent on the interop proof below.

The live half needs a server (`temporal server start-dev`) and is optional for every gate above.
**One caveat:** the dev server's `default` namespace is capped at **~2400 RPC/s** (measured;
`frontend.namespaceRPS` default). Two full suites, or a suite plus a re-run, share that bucket and the
next `ShutdownWorker` and the next first poll both lose. **Run one live suite at a time.** A
`BLOOD_JOBS=1` cap does *not* fix it — that run is 3–7× slower and still loses the same leg.
**And the server must be *yours*:** check whether 127.0.0.1:7233 already answers before
starting one (`temporal operator namespace describe --namespace default --address 127.0.0.1:7233`),
and stop the other one rather than sharing the bucket — the whole point of the ceiling.

**The nine enforced gates, and the bug each was born from.** Each is a CI job with its own required
check name, so a failure reports as *that gate* failing, not as a confusing `test` failure. The count
here had drifted twice (six written down while seven jobs existed; then seven written down while eight
ran) — that drift is what the meta-gate exists to make visible. **Nine** = the `test` job's three
standing steps (`blood check` · `blood test` · `blood lint`) plus the eight ledger jobs `build`,
`status`, `parity`, `doc-dates`, `leg-inventory`, `api-audit`, `machine-compare`, `gate-inventory`.
CI also runs `codegen-reproducible`, `live-client` and `interop-rust`, which are build and
integration steps rather than ledger gates; with the `changes` filter and the `test` matrix's two
OS rows, **`.github/workflows/ci.yml` declares 13 jobs and expands to 14 job instances**.

| gate | protects against | born from |
|---|---|---|
| `blood check` · `blood test` · `blood lint` | type errors, behavioural regressions, lint drift | the standing gates. `blood lint`'s baseline is **3** intentional advice findings (two `bool_param_flag`, one `swappable_str_params`) |
| `blood build` (`tools/build-examples.sh`) | compiles under `check`, fails under `build` | `main` shipped **27 `unbound_name` rejections** — a `*_tests.blood` file is excluded from a *build* but included in *check*, so a helper defined in a test file was out of the build's scope while its callers were in; `check`/`test`/`lint` all passed. CI had never run `blood build` |
| `status.sh --check` | README Status-block drift | five numbers every landing invalidated; three lanes hand-refreshed the block and the gatekeeper corrected it twice — once for an off-by-one from a loose `rg` pattern, once for a half-updated block. Two further teeth live in the same job: a `set -e` exit used to hide a failing suite before the diagnostic ran, and the verdict cache used to serve a tally computed *before* a merge (`BLOOD_NO_VERDICT_CACHE=1`; `--self-test` breaks one number at a time). **Then #142: the gate itself was red for two merges because its offline measurement did not clear `TEMPORAL_LIVE`, so CI's `live-client` runner — which exports it — measured 1303/9 where the README's offline row says 1212/100. The README was right and the gate was wrong** |
| `count-parity.py --check` | a stale parity roll-up | a lane added tables and the roll-up stayed at 44/445 while the tree measured 46/467 — nothing failed for a full landing. It fails when `docs/COUNTS.md`'s aggregate lines *or* its per-unit lines disagree, including when the unit sub-counts are wrong but their sum is right. The unit is read from the header: PR #117's name-rows had been counted as legs, and `deferred` read 42 where 21 were legs and 21 were names |
| `api-audit-count.py --check` and `--self-test` | method drift, and a coverage block left behind | the coverage percentage was recomputed by hand. `--self-test` measures the upstream tree at the pinned sdk-rust ref and asserts the figures are byte-for-byte PR #85's published ones, and proves `--check` rejects a stale block. `--check` compares the canonical coverage table in `docs/API-AUDIT.md` whole-string against the measurement. This doc quotes the percentage in prose; it does not carry a second copy of that block. **Then #143: the job claimed it needed no toolchain while `--self-test` calls `blood map --sig`, so on a runner with no `blood` the job died in `FileNotFoundError` before either flag ran** — a gate that cannot start enforces nothing |
| `doc-dates.py --check` | divergence stamps outside the repo's own history | PR #130's sweep moved **220 date tokens on 197 lines**: every commit here is dated `2026-12-31`…`2027-01-02` while the docs ran up to four days ahead — one line was stamped four days ahead of every commit and "amended" a day before that stamp, an amendment dated before what it amends. Dated entries are how a reader tells a port bug from a chosen difference; stamps outside the history make the ordering fiction. Its first catch was the gatekeeper's own merge. |
| `machine-compare.py --check` | an undocumented machine-table divergence | the "leg for leg" claim was hand-parsed, and a non-greedy `.*?` dropped every leg whose event carries a payload type. The paren-balanced scanner found **4 port-only `ACTIVITY` rows** the document never mentioned. `--check` fails when a divergence is not in MACHINE-INV.md §3 |
| `leg-inventory.py --check` | a stale leg denominator | PR #136 shipped the tool with a working `--check` and **no CI job**. Two landings later the doc still said 682 booked rows while the tree measured 709, and nothing went red. #139 wired it as its own required check |
| `gate-inventory.py --check` | a check that exists and is never run | the same hole, one level up — the meta-gate. #136's `--check` was decorative until a human noticed, and the gate list in this section had already drifted from the jobs that run. `--check` fails when a `tools/*.{py,sh}` tool exposes `--check` or `--self-test` and no CI step runs that flag, when a usage block cannot be classified, or when CI names a tool that is not there. The job runs the tool, so the inventory finds itself. Required check name: `gate-inventory (tools --check is a CI step)` |

## Divergences, grouped

Every intentional difference is a dated entry in [`docs/CLONE-MAP.md`](CLONE-MAP.md) — 15 live
entries in the top-level divergence log (2 more marked STALE and superseded) plus **46** per-lane
"Divergences" lists inside the slice sections. The full tables, with CLONE-MAP citations, are in
[`docs/SUBMISSION.md`](SUBMISSION.md) §3.

*(The counts above are re-derived from `docs/CLONE-MAP.md` at `a397abc`: the top-level
"## Divergence log" carries **17** `- ` entries, of which **2** are marked `STALE`, leaving
**15 live**; and the per-lane lists are the **46** `Divergences` headings (32 `### Divergences`
+ 14 `Divergences:`), spread over 45 sections — §"Parity 3" carries two. The previous reading of
"52 per-lane" was a hand count that had drifted.)*

**Language-forced (5) — Blood cannot do what Rust can.** **No proc macros → declarative
registration**: upstream's `crates/macros` is **4,166 LOC** (**3,893** of it under `src/`, the
rest under `tests/`; the largest single file, `workflow_definitions.rs`, is **1,424**), and it
expands `#[workflow]`/`#[signal]`/`#[query]`/`#[update]` into descriptors, so in the port
`RegisteredWorkflow`/`SignalHandler`/`QueryHandler`/`UpdateHandler` **are** the registration data
and dispatch is hand-written. **No `Drop` → shared-cell cancellation chain**: upstream frees a slot
permit in `Drop`; a Blood permit is plain data freed by an explicit idempotent `release`, and a child
token cannot register *push* callbacks on the parent, so the child's cell holds a **share of the
parent's live cell** and propagation is observed **on read**. **`fn` is not `Portable` → sequential
lang polls and named predicates**: a poll cannot be raced against another poll (**measured**: racing
the workflow poll against the activity poll cancels the loser's `Channel.recv`), and a stored `fn`
cannot capture a waker, so `wait_condition`'s park is the replay-from-the-top re-execution and a
parameterised predicate is a dedicated named fn. Also: **the >4 MiB send envelope is an upstream
*Blood* gap, not a port gap** — grpc 0.0.28 hardcodes `max_send_body = 4_259_840`, so Temporal's
128 MiB cap is unreachable; it is the evidence for an upstream Blood PR exposing an h2
`max_send_body` setter.

**Design-chosen (3+) — the port's architecture.** **Effects over globals**: Rust's ambient runtime
becomes `needs { … }` / `provide { … }`, so the `Worker` is configuration and the transport is a
caller-provided layer. **Services over trait objects**: `Arc<dyn WorkerClient>`,
`Box<dyn Poller<T>>` and `Arc<dyn SlotSupplier>` become `shareable service`s — Blood has no trait
objects, and any struct holding a `Shared`/`Channel`/`Mutex` is **linear**, so a value cannot be
copied into a permit the way an `Arc` is cloned. **Interceptors as data**: upstream's
`Box<dyn WorkerInterceptor>` cannot be stored, so the structs the legs assert through are data and
the drive loop is the hook point.

**Phased by decision (1) — Nexus.** Nexus is a **chosen** difference, not a port bug, and the most
consequential one. [`docs/NEXUS-SCOPE.md`](NEXUS-SCOPE.md) sizes it: **one** live machine (upstream
has two machine *files*, but `cancel_nexus_op_state_machine.rs` is commented out of upstream's own
build), 11 RPCs, 2 activation jobs, 2 commands, **54 Nexus-named upstream tests**. The core slice is
4–5 bounded lanes (~2,650–4,200 LOC); the typed-SDK half is ~4,000–7,000 LOC and is a
**proc-macro/codegen** problem, not a porting one. Substrate is already in the tree: 4,027 LOC of
generated Nexus protos, all 9 history event types, all 11 typed gRPC stubs. The strongest argument
*against* the decision — upstream gates only the typed SDK behind `experimental`, not the core
machinery — is recorded so it survives the decision it loses to. One coupling is named rather than
dropped: upstream delivers server-initiated activity cancellation over the **Nexus** task queue, so
`worker_command_cancel_activity` is blocked by it even though it is not a Nexus feature.

## What is **not** done

- **81 deferred leg rows** *(from `tools/count-parity.py --totals`, the leg unit of the
  inclusive scope)*. Every one names the symbol it waits on — no folklore, no bare "not yet".
  *(Re-measured 2027-01-02 at the `feat/leg-adjudication` merge: 47 → 81 — the inventory's
  cluster bookings took it to 40, #134's standalone-activity bookings and the adjudication's
  34 named-symbol deferrals took it to 81. The line-by-line mapping below is the 47-row
  derivation, kept as the dated reading it is; the 34 new rows are individually named in
  CLONE-MAP §"Parity — the leg-adjudication deferred bookings".)*
  **The mapping to the table below, measured:** **47 ledger rows** are shown as **38 table
  lines** — of the 47, **11 are CLUSTER rows** (each books a family of upstream legs and names
  the family's blocker; they are listed as a group below, not one line each), and the other
  **36 are individually named**, shown as **38 lines** because **6** of those lines each group
  **two or more** rows that share **one** blocker — the tuner's two resource-based rows, the two
  `schedules.rs` external-storage rows, the two heartbeat `PluginInfo`/`StorageDriverInfo` rows
  (the last pair carries different trailing notes, the same blocker), the two macro-crate
  compile-time rows, the four `standalone_activity_tests.rs` rows (one worker gap), and the three
  codec rows (one `PayloadCodec` gap) — the other **32** lines carry **one** row each. The rows
  name **48** upstream legs, because **one** ledger row (the `wft_poller.rs` one) names **two**
  upstream legs in a single row. *38 lines, 47 rows, 48 legs — and every one of the 48 leg names
  is in the ledger, with none invented.*

  **Eleven of the 47 rows are CLUSTERS, not individual legs** (booked 2027-01-02, the
  `feat/leg-inventory` lane): `external_storage` (68 fns), `payload_limits` (18),
  `metrics_tests.rs` (27), the Nexus legs (60), `streams` (14), `search_attributes` (45), the
  `failure_converter.rs` residue (32), the `workflow_context.rs` residue (32), the sdk driver
  surface (25), the sdk package's remaining surfaces (64), and the `integ_tests` residue (~250).
  Each names the **cluster** and its blocker, which is why the table below lists the *individually
  named* legs and the clusters are accounted for by count.

  **The 12 rows booked on 2027-01-02** (the 21 legs the roll-up never counted) are the ones a
  reviewer is most likely to check, so they are named here rather than left in the CLONE-MAP:
  **10 were already carried by the port under another name** — `continue_as_new_preserves_some_values`
  (`continue_as_new_legs_tests.blood`), `payloads_too_large_doesnt_spam_task_fails` +
  `grpc_message_too_large_doesnt_spam_task_fails` (`gap_wft_limits_tests.blood`),
  `slot_provider_cant_hand_out_more_permits_than_cache_size` (`gap_cache_cap_tests.blood`),
  `wft_heartbeat_carries_lang_versioning_behavior` (`gap_wft_heartbeat_tests.blood`),
  `worker_shutdown_awaits_activity_completion_flushing_result` (`gap_hung_rpc_tests.blood`),
  `graceful_shutdown` (`core_activity_tasks_tests.blood`),
  `query_replay_with_continue_as_new_doesnt_reply_empty_command` +
  `legacy_query_combined_with_timer_fire_repro` (`queries_tests.blood`), and
  `replay_persisted_update_completion` (`core_updates_tests.blood::ux_persisted_update_completion_replays_deterministically`)
  — **a booking, not a landing: no test was added.** **12 are genuinely unlanded** and are listed
  with their blockers below.

  | their leg | waits on |
  |---|---|
  | `wft_poller.rs::target_change_wakes_balancer`, `small_cache_does_not_starve_nonsticky_poller` | the `StickyPollerShared` watch (Blood has no async watch, and the permit-starvation race needs one) |
  | `cancel_nexus_operation_command_is_annotated` | the Nexus machine — no Nexus, by decision (below) |
  | `tuner_holder_options_nexus_resource_based`, `tuner_holder_options_all_slot_types` | `ResourceBasedSlotSupplier` (absent; `TunerError.ResourceBasedNotImplemented` is the stand-in) |
  | `tuner_holder_options_nexus_custom` | trait objects — Blood has none, so a custom supplier is not representable |
  | `schedule_updates_do_not_store_a_retained_action_again`, `schedule_update_stores_a_replacement_action` | `experimental` external storage |
  | `options.rs::child_versioning_overrides_map_to_command` | `VersioningOverride` is not ported (`ChildWorkflowOptions.versioning_override` absent). `WorkerDeploymentBased` landed in #124 and does not supply the override enum |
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

  **One row dissolved, one row landed.** `both_normal_and_sticky_pollers_poll_concurrently` was
  deferred as "concurrent pool + a mock that records `sticky_queue_name`" — but it already
  existed as `different`. PR #121's sweep restated it: a stale deferral that named a gap which
  was not a gap. **No new test.** That is the shape of a deferral that has gone stale: the
  ledger said "missing" about something the tree already had. The same sweep landed the leg
  `fail_legacy_query` was deferred on, so that row is now **matched**.
- **61 deferred public API type names**, in three tables — a different unit from the legs above:
  **21** are `temporalio-common`'s remaining names, **40** are `temporalio-client` names that a
  scenario-level search found genuinely absent. The same audit found **46 of client's 105
  apparent gaps were false absences** — the type is ported under another name or folded inline —
  and those are booked as matched *names*, not as new tests, so the leg count never moved.
  The **59 genuinely absent** client names bucket as **40 riding a standing deferral** (the
  interceptor chain, the standalone-activity surface, the async-activity surface, the Nexus
  phase, the plugin surface, the operator-service path) · **15 not expressible in Blood** (a
  trait object, an `Any` downcast, a boxed trait-object error) · **4 blocked on a Blood
  capability** (a std channel seam ×3, a replacement seam ×1). **46 + 4 + 40 + 15 = 105.**
  *(The audit refuted the old "blocked on a Blood collection" label for 10 of its 14: not one of
  them was a heterogeneous map.)*
  *(Re-measured 2027-01-02 at `a397abc`: `tools/count-parity.py --totals` reads
  `contemporaneous (names): 3 tables, 126 rows, 58 matched, 7 different, 61 deferred` — the
  126 name rows now span **three** tables, and **7** of them are `different`, not `matched`.)*
- **Client mTLS and a differing SNI.** An `https://` target or a set `tls_options` opens
  `grpc.ChannelConfig.tls_url` (custom CA or system roots), and a `domain` equal to the connect host
  is what gets verified. Client certificates and a differing SNI are **not expressible** —
  `tls.ClientConfig` has no client identity and `http.H2Socket.connect` takes only a trust store — so
  those options **fail the connect** rather than being silently dropped. A Temporal Cloud target with
  a public CA and no mTLS is reachable; mTLS is not.
- **Plugins** (`ClientPlugin` / `worker_plugin`): upstream's is a proc-macro configure surface, so no
  oracle runs without it.
- **Deployment versioning**: `WorkerDeploymentBased` landed (#124) — poll and completion send
  `deployment_options`, and a query-on-first-task build id is booked `different — the layer/mocks`
  (this lane; the leg was already an offline pass, invisible to the roll-up). The live
  `deployment_version_correct_in_wf_info` assert stays deferred: dev server 1.33 does not write the
  build id their apply reads. `LegacyBuildIdBased` is still absent.
- **The resource-based tuner**: no `sysinfo` in Blood, so `SlotSupplierOptions.ResourceBased` fails
  `ResourceBasedNotImplemented` rather than substituting fixed slots.
- **The ephemeral server / operator surface**: all 15 `OperatorService` RPCs are absent, so a custom
  search attribute cannot be registered on a stock dev server.
- **The typed `#[workflow]` macro surface**: deferred in favour of declarative registration (above).

## The known-rough edge

**`worker_heartbeat_failure_metrics` used to fail roughly 1 run in 5.** It was a **port bug, not a
flake**: `Worker.shutdown`'s permit wait never incremented its `spins` counter, so "don't totally
hang" was an infinite 10 ms sleep whenever a poller still held a slot — a long poll in flight at
shutdown made the wait never finish, and the test died at the runner timeout before the pollers could
be joined. The fix (PR #116) increments `spins` and bounds the wait at `SHUTDOWN_PERMIT_WAIT_MS`
(5 s) — and that bound is *upstream's*, not ours: `worker/mod.rs:1241-1244` wraps `all_done()` in a
5 s `tokio::time::timeout` under the very comment this port quotes. **Proof: 20/20 consecutive after
the fix** against a baseline of 4–5/20 timeouts, plus the PR's four query legs 10× each, all green.

A reviewer running the live suite twice may still see a *different* leg fail — that is the ~2400 RPC/s
ceiling, not this leg. `worker_heartbeat_failure_metrics` should not be it.

## What I would like from you

1. **Is an independent-language port of this SDK in scope for this repository?** The port shares no
   code with the Rust SDK; it is a from-scratch implementation of the same wire protocol and the same
   behaviours, in a different language, with its own test suite, divergence log and parity ledger
   against the Rust SDK's test suite.
2. **If yes, what does a good home look like?** A directory under this repo with a pointer README (as
   here); a `sdk-blood`-style sibling repository with this one as the origin; or a language-neutral
   `sdk-spec` directory holding the behavioural oracle both ports assert against, with the language
   ports in their own repositories. I am happy to restructure toward whichever shape you prefer — the
   content is already separated from the host repo's conventions.

Without your say-so I will not claim the `experimental` surface, re-implement upstream's crates in
place, or move the machine tables or the parity ledger into a shared namespace.

*Full evidence: [`docs/SUBMISSION.md`](SUBMISSION.md) — every count, the gate-by-gate history, the
divergence tables with CLONE-MAP citations, and the numbers we are least sure about. Supporting
detail: [`docs/CLONE-MAP.md`](CLONE-MAP.md) (divergence log, per-lane parity tables, deferred ledgers)
· [`docs/COUNTS.md`](COUNTS.md) (the roll-up) · [`docs/API-AUDIT.md`](API-AUDIT.md) (the public-API
diff, with its limits) · [`docs/MACHINE-INV.md`](MACHINE-INV.md) (the machine inventory) ·
[`docs/NEXUS-SCOPE.md`](NEXUS-SCOPE.md) (the Nexus sizing) · [`docs/LEDGER-AUDIT.md`](LEDGER-AUDIT.md)
(the overstatement sweep) · [`CONTRIBUTING.md`](../CONTRIBUTING.md) (the workflow and the gates).*
