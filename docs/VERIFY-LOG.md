# Verify log — the "verify in 10 minutes" walkthrough, executed

**What this is.** A dated, tabular transcript of the walkthrough in
[`docs/UPSTREAM-PR.md`](UPSTREAM-PR.md) ("How to verify in 10 minutes") and
[`docs/SUBMISSION.md`](SUBMISSION.md) §2, executed **as a stranger** — a clean
clone, following the commands **verbatim**, in the order written, typing what
the docs say and nothing else.

It exists because two prior audits found this repo's own docs drifting between
drafting and landing. A walkthrough nobody executed is the same failure with a
nicer name. This file is the difference between "we tested it" and "here is
what happened when we did".

**Run on** 2027-01-02 (from `date`, not from memory) · **at** `946d8f9`
(`main`) · **host** macOS 15 arm64, Blood **0.0.28**, Temporal CLI **1.11.0**
(Server 1.33.0) · **clone** `git clone <local path>` (CI clones from GitHub;
the local path is the same tree at the same SHA).

**Clone:** `git clone /Users/ericmey/Projects/temporalio-sdk-blood fresh-clone`
— a fresh clone, not the working tree. The walkthrough was run inside it.

---

## 1. The walkthrough, step by step

Times are wall-clock, measured with `date +%s` around each command. "Blood
installed" means the reviewer already has Blood; "cold" means the toolchain
install is included.

| # | command as written | result | time | doc change made |
|---|---|---|---|---|
| 0 | `git clone … && cd …` | ok — 946d8f9 | 1 s | none needed |
| 1 | `curl -fsSL https://blood-lang.org/install.sh \| sh` | **installed 0.0.30, not the pinned 0.0.28** | 1 s | **yes** — see §2 |
| 2 | `export PATH="$HOME/.blood/bin:$PATH"` | ok | 0 s | none needed |
| 3 | `blood --version` | **`blood 0.0.30`** — the doc says `# 0.0.28` | 0 s | **yes** — see §2 |
| 4 | `blood test` | **FAILED**: `pins Blood 0.0.28, which is older than the minimum allowed checkout pin 0.0.30` | 0 s | **yes** — see §2 |
| 4b | *remedy:* `sh tools/ci-setup.sh blood` | ok — `blood 0.0.28`, default toolchain reset | 6 s | **yes** — the step was missing |
| 4c | `blood test` (re-run) | ok — `picked=1312 passed=1212 failed=0 skipped=100` | 35 s | **yes** — the doc said 1292/1193/99 |
| 5 | `blood check` | ok — `ok: check` | 5 s | none needed |
| 6 | `blood lint` | ok — **3** advice findings (2 `bool_param_flag`, 1 `swappable_str_params`) | 1 s | none needed |
| 7 | `sh tools/build-examples.sh` | ok — `all 6 build target(s) succeeded` | 8 s | none needed |
| 8 | `sh tools/status.sh --check` | ok — `README.md's Status block matches the measurement` | 42 s | none needed |
| 9 | `python3 tools/count-parity.py --check` | ok — `70 tables / 835 rows inclusive` | 0 s | none needed |
| 10 | `python3 tools/count-parity.py --self-test` | ok — `the check rejects every wrong number and accepts the right one` | 0 s | none needed |
| 11 | `python3 tools/api-audit-count.py --self-test` | ok — reproduces PR #85's published figures exactly | 0 s | **yes** — the upstream checkout prerequisite was unstated |
| 12 | `python3 tools/machine-compare.py --check` | ok — `every table matches upstream exactly, except the 1 documented … (ACTIVITY)` | 0 s | **yes** — the upstream checkout prerequisite was unstated |
| 13 | `python3 tools/machine-compare.py --self-test` | ok — `rejects every wrong table and accepts the right one` | 0 s | **yes** — the upstream checkout prerequisite was unstated |
| 14 | *not in either walkthrough:* `python3 tools/doc-dates.py --check` | ok — `no doc date is outside [2026-12-31, 2027-01-02]` | 0 s | **yes** — the step was missing |
| 15 | `temporal server start-dev &` | not started — a **sibling lane's** dev server was already on 127.0.0.1:7233 | 0 s | **yes** — the contention caveat was unstated |
| 16 | `TEMPORAL_LIVE=1 blood test` | ok — `picked=1312 passed=1303 failed=0 skipped=9` | 28 s | **yes** — the doc said 1283 |

**Total, as written:** the ten steps of the walkthrough **plus** the toolchain
install run **~2 min 30 s** for a reviewer who already has Blood 0.0.28
installed, on a warm machine, with a warm verdict cache and a dev server
already up.

**Total, cold:** add the Blood download (`curl | sh`, ~1 s warm — a cold
first-time toolchain download is the download itself) and the `blood pkg fetch`
that CI does explicitly and the walkthrough does not. **~3 min** for a
reviewer with no Blood at all. **The 10-minute claim is honest** — with a
margin, not with a strawman.

**Where the 10 minutes actually goes** (the parts the walkthrough does *not*
time): the Temporal dev server start (~3 s), the **interop proof** (below),
and — for anyone who has to read the numbers — the doc itself.

### 1.1 The block, re-run after the fixes

The walkthrough was re-run from a **second fresh clone** of the fixed branch
(`e2842d6`), following the corrected instructions, to confirm the fixes work
as written:

| step | result | time |
|---|---|---|
| `sh tools/ci-setup.sh blood` → `blood --version` | `blood 0.0.28` | 6 s |
| `blood test` | `picked=1312 passed=1212 failed=0 skipped=100` | 36 s |
| `blood check` | `ok: check` | 5 s |
| `blood lint` | 3 advice findings | 1 s |
| `sh tools/build-examples.sh` | `all 6 build target(s) succeeded` | 8 s |
| `python3 tools/count-parity.py --check` | `70 tables / 835 rows inclusive` | 0 s |
| `python3 tools/count-parity.py --self-test` | `rejects every wrong number and accepts the right one` | 0 s |
| `python3 tools/api-audit-count.py --self-test` | `reproduces PR #85's published upstream figures exactly` | 0 s |
| `python3 tools/machine-compare.py --check` | `every table matches upstream exactly, except the 1 documented … (ACTIVITY)` | 0 s |
| `python3 tools/machine-compare.py --self-test` | `rejects every wrong table and accepts the right one` | 0 s |
| `sh tools/status.sh --check` | `README.md's Status block matches the measurement` | 42 s |
| `python3 tools/doc-dates.py --check` | `no doc date is outside [2026-12-31, 2027-01-02]` | 0 s |

**All twelve green, ~2 min 20 s wall-clock** — and the toolchain step now
takes **6 s** instead of failing.

---

## 2. What failed as written, and the fix

### 2.1 The pinned toolchain (step 1–4) — **the one real blocker**

**Command as written:**

```sh
curl -fsSL https://blood-lang.org/install.sh | sh    # Blood 0.0.28 is pinned in workspace.blood
export PATH="$HOME/.blood/bin:$PATH"
blood --version          # -> 0.0.28
blood test
```

**Error:** the installer ships the **latest** Blood, which is now **0.0.30**.
The repo pins **0.0.28** in `workspace.blood`, and Blood 0.0.30 refuses a
checkout pinned below its minimum allowed checkout pin:

```
blood: ./workspace.blood pins Blood 0.0.28, which is older than the minimum
allowed checkout pin 0.0.30; raise the pin, or set BLOOD_TOOLCHAIN=0.0.28
(or BLOOD_TOOLCHAIN=local) if you trust this checkout; …
```

**What I had to add:** `sh tools/ci-setup.sh blood` — the repo's own script,
which reads the pin out of `workspace.blood` and installs **that** version from
the **matching tag** (`raw.githubusercontent.com/anomalyco/blood/v0.0.28/…`),
and which resets the default toolchain to 0.0.28. It already existed; the
walkthrough never mentioned it.

**Could the doc have told me?** **Yes — entirely.** The remedy was in the repo
the whole time (`tools/ci-setup.sh blood`, used by every CI job). The doc
pointed at a *floating* installer for a *pinned* toolchain, and the two
disagree the moment "latest" moves past the pin. This is the exact class of
gap this log exists to close: **a step that was obvious to us and obvious to
nobody else.**

**Fix:** the walkthroughs now install the **pinned** toolchain via
`tools/ci-setup.sh blood`, and say what the floating installer does and why
it is not enough.

### 2.2 The upstream `temporalio/sdk-rust` checkout (steps 11–13) — unstated prerequisite

`tools/api-audit-count.py` and `tools/machine-compare.py` measure **upstream's**
tree. Both default to a local checkout at `~/Projects/sdk-rust` and both accept
`API_AUDIT_UPSTREAM_ROOT` / `SDK_RUST_ROOT` / `--upstream-dir` to point
elsewhere.

**Error:** none here — but only because this machine happens to have
`~/Projects/sdk-rust`. On a machine without it, the tools fail (and CI
solves it by checking out `temporalio/sdk-rust` at the pinned ref
`5aee6c924f036acff448acb07422745c7e348a95` into `.sdk-rust`).

**Could the doc have told me?** **Yes.** The walkthrough listed these two
commands with no prerequisite, and a reader with no local sdk-rust checkout
gets an error the doc never explains.

**Fix:** the walkthroughs now name the checkout (and the pinned ref) as a
prerequisite, with the one-line clone.

### 2.3 The dev server was already taken (step 15) — unstated contention

**Error:** none — but the docs' own advice ("Run one live suite at a time")
only makes sense if the reader knows a **sibling** may already hold the
bucket. On this run the dev server on 127.0.0.1:7233 had been up since
03:33 (another lane's), and a second lane was running against it while I
measured. The live suite still came back clean (1303/9/0).

**Fix:** the walkthroughs now say the dev server must be **yours** — check
whether 127.0.0.1:7233 is already answering before starting one, and stop the
other one rather than sharing the ~2400 RPC/s bucket.

### 2.4 The `doc-dates` gate was missing from both walkthroughs

Seven gates are enforced in CI (`blood build`, `status.sh --check`,
`status.sh` failure handling, `count-parity.py --check`, `status.sh`
verdict-cache bypass, `doc-dates.py --check`, `count-parity.py` unit
classification). **Neither walkthrough ran `doc-dates.py --check`** — the one
gate whose result depends on **how you cloned**.

**Error:** on a shallow clone the tool refuses, informatively:

```
doc-dates: shallow repository; `git log --reverse | head -1` would be the oldest
fetched commit, not the first commit. Fetch the full history
(actions/checkout fetch-depth: 0).
```

The walkthrough's `git clone` is full-depth, so it passes — but a reader who
clones `--depth 1` to save time gets a refusal, and the walkthrough never
said the history matters.

**Fix:** the walkthroughs now run `doc-dates.py --check` and say the history
must be complete (`git clone`, not `--depth 1`).

---

## 3. Do the gates fail *informatively* when fed a broken thing?

Yes — all four number-bearing gates, tested by breaking one number at a time
in a scratch copy and restoring it.

| gate | what I broke | what it said | exit |
|---|---|---|---|
| `count-parity.py --check` | `docs/COUNTS.md` aggregate: `1 unclassified` → `2` | `docs/COUNTS.md's stated totals disagree with the measurement` + `expected a line carrying exactly \`70 tables, 835 rows, 606 matched, …\`` + `::error title=docs/COUNTS.md parity totals are stale` | 1 |
| `count-parity.py --check` | the **hard** case: swapped matched/different in `inclusive (legs)` so the **sum is unchanged** | `inclusive unit: expected a line carrying exactly \`inclusive (legs): 67 tables, 709 rows, 548 matched, 113 different, …\`` | 1 |
| `status.sh --check` | README Status block: `1212 passed` → `1213 passed` | full **expected vs found** diff of the whole generated block + `::error title=README Status block drifted` + `Refresh it with 'tools/status.sh --write'` | 1 |
| `doc-dates.py --check` | a **pre-history** date (2026, January, the 6th) appended to `docs/MACHINE-INV.md` | `docs/MACHINE-INV.md:426: … is before the first commit (2026-12-31)` + `::error title=doc date is before the first commit` + `Stamp from \`git log -S\` of the introducing line, not from memory` | 1 |
| `machine-compare.py --check` | *(the self-test's own synthetic case)* an undocumented extra `PATCH` row | `ours only: Notified --(UndocumentedScratchRow)--> MarkerCommandRecorded` + `Document it in … MACHINE-INV.md's §3 …, or fix the table` | 1 |
| `machine-compare.py --check` | *(the self-test's own synthetic case)* a stale documented divergence | `TIMER — 3zz. \`TIMER\` — SCRATCH (a stale entry) (the table now matches upstream exactly …)` | 1 |

Every failure names **the file**, **the line** where it can, **the expected
string**, and **the remedy**. None of them says only "failed".

---

## 4. The interop proof — did the Rust worker build and run against our client?

**Yes.** The reference checkout at the pinned ref `5aee6c9` was already built
on this machine (`~/Projects/sdk-rust/target/release/examples/hello-world-worker`),
so the run exercised the *client* half of the proof.

```sh
TEMPORAL_ADDRESS=http://127.0.0.1:7233 ~/Projects/sdk-rust/target/release/examples/hello-world-worker &
TEMPORAL_LIVE=1 TEMPORAL_RUST_WORKER=1 blood test packages/client -k live --show-output
```

→ `ok listed=0 picked=24 executed=24 passed=24 failed=0 skipped=0` in 16 s.

What the transcript shows:

| observation | measured here |
|---|---|
| Blood `start_workflow` → the Rust worker picks it up | `workflow_type=HelloWorldWorkflow`, `task_queue=hello-world` |
| Blood `get_result` → `"Hello, Temporal!"` | **pass**, `get_result=Hello, Temporal! after 84 ms` (the recorded transcript says 36 ms; the CLONE-MAP's CI re-measure says 32 ms — this is a fresh measurement, not a discrepancy) |
| the Rust data converter decodes our start payload | `start input decoded=Temporal` |
| the full history | 11 events — `describe status=Completed history_length=11` |
| two *parked* long polls, concurrent vs sequential | `two sequential parked long polls took 6006 ms` / `two concurrent parked long polls took 3005 ms` → real overlap |

And the Blood starter against the same Rust worker:

```sh
TEMPORAL_ADDRESS=http://127.0.0.1:7233 blood run temporalio.examples.main
```

```
Started workflow, run_id: Some("01a2d5e5-677e-729f-968e-92c50af80890")
Workflow result: Hello, Temporal!
```

**Not verified in this pass:** the **cold Rust build**. `cargo build --release
--features examples --example hello-world-worker` from a clean sdk-rust
checkout is the expensive part of the interop proof (the docs say so: "the one
thing that takes longer than 10 minutes"). This run reused an existing build
at the pinned ref, so the *build* half is unverified here and the *interop*
half is verified. The command is unchanged and is CI's.

---

## 5. The live suite

```sh
BLOOD_NO_VERDICT_CACHE=1 TEMPORAL_LIVE=1 blood test
```

→ `ok listed=0 picked=1312 executed=1312 passed=1303 failed=0 skipped=9` in
**28 s**, against a dev server that a **sibling lane** was also using.

The 9 skips are the 4 sdk-rust interop legs (need `TEMPORAL_RUST_WORKER=1`),
the 4 deferred worker-heartbeat legs, and the `TODO(envelope)` leg (grpc
0.0.28's 4 MiB h2 send cap) — each with its reason printed.

**One live full suite, cacheless, once.** The docs' caveat is real: two full
suites share the dev server's ~2400 RPC/s bucket. A second run was not needed
and not taken.

---

## 6. Numbers that drifted between the docs and the tree

Every figure below was **measured** in the fresh clone, not recalled.

| figure | the docs said | measured | where the stale figure is |
|---|---:|---:|---|
| offline passes | 1193 | **1212** | SUBMISSION §1.1, §2; UPSTREAM-PR "What is demonstrated" + verify block; CONTRIBUTING §"Attributing a live-test failure" |
| offline skips | 99 | **100** | same |
| declared | 1292 | **1312** | same |
| live passes | 1283 | **1303** | same |
| type-name coverage | 52.0 % (235/452) | **56.2 % (254/452)** | SUBMISSION §1.6 |
| PRs opened | 126 (UPSTREAM-PR) / 124 (SUBMISSION) | **136** | UPSTREAM-PR header; SUBMISSION header |
| PRs merged | 125 / 123 | **135** (1 closed) | same |

The README's Status block was **already current** (1212/100/1312, 1303/9) —
`status.sh --check` proved it — and `docs/COUNTS.md` was current (70 tables /
835 rows). The drift was in the prose.

---

## 7. What was **not** verified in this pass

- **The cold Rust build** of the sdk-rust `hello-world-worker` (§4) — an
  existing build at the pinned ref was reused.
- **A second live suite** — by design (the ~2400 RPC/s bucket).
- **The `blood build` gate as a *separate* CI job** — exercised through
  `tools/build-examples.sh` (6/6) and one direct `blood build`, which is what
  the job runs.

---

## 8. A gate that is **red on `main`** — found, not fixed

`tools/leg-inventory.py --check` — the seventh ledger gate, over
`docs/LEG-INVENTORY.md` — **fails at `946d8f9`**:

```
leg-inventory: docs/LEG-INVENTORY.md does not carry the canonical block
::error title=docs/LEG-INVENTORY.md is stale::Re-run 'tools/leg-inventory.py' and paste the block.
```

The tool measures **709 booked leg rows**; the document carries a block
re-measured against an earlier tree (it says *682 leg rows*, and quotes
*632 booked* / *923 genuinely unlanded*). So the document and the tool
disagree, and the gate that exists to catch exactly that is red.

**This lane did not fix it, and the reason is worth stating plainly:** the
leg inventory is another lane's live work — it is where the leg bookings are
being made — and its document is not this lane's to re-measure. Fixing it here
would have meant pasting a block that the other lane is about to replace, and
the two edits would race.

**What this lane did do about it:** the figures the walkthrough's documents
quote from it are now attributed to the lane that owns them, and the red
state is named in [`docs/SUBMISSION.md`](SUBMISSION.md) §1.3 and §1.2 rather
than left for a reader to trip over. The `1,675 declared` upstream test-fn
count is still correct — that is the measurement, not the booking, and it did
not move.
