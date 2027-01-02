# Contributing to the Temporal SDK for Blood

Thanks for helping. This project is pre-alpha: expect breakage, and keep
changes small enough to review.

## Before you start

1. Read [README.md](README.md), [AGENTS.md](AGENTS.md), and
   [docs/CLONE-MAP.md](docs/CLONE-MAP.md).
2. Search existing issues and pull requests.
3. For a substantial change, open an issue and agree on scope before writing
   a large patch.

`AGENTS.md` is the working contract for humans and coding agents. If this
file and `AGENTS.md` disagree on porting rules, follow `AGENTS.md`.

## Development

Install Blood 0.0.28 as described in the README — or, better, let the repo install
the pinned version for you:

```sh
sh tools/ci-setup.sh blood    # reads the pin out of workspace.blood; the CI path
export PATH="$HOME/.blood/bin:$PATH"
blood --version               # blood 0.0.28
```

`curl -fsSL https://blood-lang.org/install.sh | sh` installs the **latest** Blood, and
Blood refuses a checkout pinned below its minimum allowed checkout pin — so the
floating installer gets you a hard error on the first command. `tools/ci-setup.sh
blood` installs the pinned version from the matching tag. It needs Clang 16+.

Then:

```sh
blood test
blood check
blood lint
tools/build-examples.sh
```

All four must pass before review. `blood check`, `blood test` and `blood lint` all
pass on a tree whose `blood build` is broken — Blood excludes a `*_tests.blood`
file from a build but includes it in `check` — so the build gate is not redundant.
Add or update tests for changed behavior.
Ported slices should mirror the corresponding temporalio/sdk-rust tests where
those tests still describe the intended behavior.

### Attributing a live-test failure

A live failure is a **code bug or the documented throttle** — not environment
drift. That was an open hypothesis for most of the port, and it is now closed by
measurement rather than by preference: on 2027-01-02 the full cacheless live
suite (`BLOOD_NO_VERDICT_CACHE=1 TEMPORAL_LIVE=1 blood test`) was run **twice
against a freshly restarted dev server** — each time killing a long-lived
`temporal server start-dev` and starting one with empty state — and both runs
were clean (**1283 passed / 9 skipped / 0 failed**, 1292 declared). The same
suite had just passed on a server with 4 h 36 m of uptime.

**A third clean run, independently, at `946d8f9`** — by a reviewer who had not seen
this repo, executing the walkthrough in a fresh clone
([docs/VERIFY-LOG.md](docs/VERIFY-LOG.md)): `picked=1312 passed=1303 failed=0
skipped=9`, 28 s, against a dev server **a sibling lane was also using**. The
counts moved because lanes landed (1283 → 1303), not because the measurement
changed; the *clean-run* property held on a **shared** bucket too.
So server uptime and accumulated namespace state are **not** confounders, and the
suite has no dependency on state a previous run left behind. When a live leg
fails, the two hypotheses worth testing are, in order: (1) a real defect in the
port — the historical record supports this, since the flake family that looked
like load sensitivity turned out to be a missing `spins += 1` in the shutdown
permit wait; (2) the dev server's `default` namespace ceiling of **~2400 RPC/s**,
which surfaces as `namespace rate limit exceeded`. "The server has been running
too long" is retired.

### Keep the README's Status block honest

The [README](README.md)'s Status table carries five numbers that every landing
invalidates — the offline/live test counts, the WorkflowService RPC count, and
the state-machine table + coverage-row counts. **They are generated. Never edit
that table by hand.** Refresh it with:

```sh
sh tools/status.sh --write    # rewrite the block from a fresh measurement
sh tools/status.sh --check    # fail if the block disagrees with the measurement
sh tools/status.sh --print    # print the block without touching the README
```

CI runs `--check` (and a self-test that proves the check rejects a wrong
number), so a README whose numbers have drifted **fails the build**. Refresh the
block in the same commit as the change that moved the numbers — not in a
follow-up.

If two branches both regenerate the block and it conflicts, take either side and
re-run `--write` at the merged state — never hand-merge generated lines.

`--write` measures the live suite when a Temporal dev server answers on
`127.0.0.1:7233` and derives it otherwise; the block records which
(`<!-- live numbers: measured -->` or `<!-- live numbers: derived -->`).
If you have a dev server running, refresh with it up so the committed block
says `measured`.

### Refresh the parity roll-up with the table

If your PR adds or edits a parity table in `docs/CLONE-MAP.md`, refresh
`docs/COUNTS.md`'s totals **in the same commit**:

```sh
python3 tools/count-parity.py --check     # fail if the totals disagree
python3 tools/count-parity.py --totals    # two scope totals, then per-unit lines
```

`docs/COUNTS.md`'s canonical lines are the roll-up of every parity table, and
they drift the moment a table is added without a re-tally — CI runs `--check`
(and a self-test that proves the check rejects a wrong number), so a stale
roll-up **fails the build**. Copy the `--totals` lines into `docs/COUNTS.md`
verbatim: the two aggregate scope lines **and** the per-unit lines
(`(legs)`, `(names)`, `(unclassified-unit)`). The check matches each whole
string, not a loose number. A document whose unit sub-counts are wrong but
sum to the right aggregate fails — that is how a table of type names can
double `deferred` without a new deferral. The script needs only Python 3 —
no toolchain, no dev server.

### Refresh the API-audit coverage figures

`docs/API-AUDIT.md`'s headline coverage is measured too, by
`tools/api-audit-count.py`:

```sh
python3 tools/api-audit-count.py             # the tables, as markdown
python3 tools/api-audit-count.py --json      # machine-readable
python3 tools/api-audit-count.py --self-test # prove the method has not drifted
```

**When your PR grows the public surface** (adds a `pub` type, a `pub fn`, a
`pub const`), refresh the affected figures in `docs/API-AUDIT.md` and say
**"verified at `<SHA>` on `<date>`"** — the convention the 2027-01-01 refresh
established, which ages better than a bare count. Keep the old numbers
visible as a dated snapshot rather than deleting them.

The script needs the Blood toolchain (`blood map --sig`) **and** a local
checkout of `temporalio/sdk-rust` (READ-ONLY; point `API_AUDIT_UPSTREAM_ROOT`
at it if it is not at `~/Projects/sdk-rust`). CI's `api-audit` job runs
`--self-test`, which asserts the method still reproduces PR #85's published
upstream figures exactly — so a change to the counting regexes fails the
build instead of silently restating the coverage percentage.

### Refresh the machine inventory when a table changes

`docs/MACHINE-INV.md`'s "leg for leg" claim is measured too, by
`tools/machine-compare.py`:

```sh
python3 tools/machine-compare.py                   # the per-table verdicts (the report)
python3 tools/machine-compare.py --table ACTIVITY  # one table's extra/missing rows
python3 tools/machine-compare.py --check           # THE GATE
python3 tools/machine-compare.py --self-test      # prove the gate has teeth
python3 tools/machine-compare.py --json            # machine-readable
```

**`--check` is a GATE, not a report.** It fails when a table's verdict is not
`exact` and the divergence is **not documented** in `docs/MACHINE-INV.md`'s
section 3 — so the 4 port-only `ACTIVITY` rows pass *because they are logged*,
and an undocumented new row **fails the build**. It also fails when a
documented divergence no longer applies (the document is stale).

**When your PR edits a `pub const *_TRANSITIONS` table** in
`packages/core/machines.blood`, re-run the tool and update
`docs/MACHINE-INV.md`'s §2 table, §3 and §4b with the new counts — and say
**"verified at `<SHA>` on `<date>`"**, the same convention the API-audit
refresh established. A table that gains a row upstream does not have is a
**port-only row**, and it must be logged as a divergence in
`docs/CLONE-MAP.md` and marked `PORT DIVERGENCE` in the machine source; the
inventory's `extra` verdict is exactly the signal that a divergence is
undocumented. To make it legal, add a `###` subsection to MACHINE-INV.md's
section 3 **naming the table** — that subsection IS the documented-divergence
list the check reads. Then log the divergence in `docs/CLONE-MAP.md` and mark
the row `PORT DIVERGENCE` in the machine source.

The tool needs only Python 3 — no toolchain, no dev server — and a local
checkout of `temporalio/sdk-rust` (READ-ONLY; `SDK_RUST_ROOT` or
`--upstream-dir` point at it if it is not at `~/Projects/sdk-rust`).

**A trap this tool exists to avoid:** upstream's `fsm!` legs nest parentheses
inside the event's payload type (`ActivityTaskScheduled(ActTaskScheduledData)`),
so a non-greedy `.*?` pattern drops those legs — which makes a correct port
look like it has extra rows. The tool parses with a paren-balanced scanner.

### Refresh the leg denominator with the ledger

`docs/LEG-INVENTORY.md` claims a measured split of upstream's declared test surface
(1,675 fns) into booked / false-absence / inapplicable / duplicate / genuinely-unlanded.
That claim is derived by joining upstream's declared test fns against the parity
roll-up's leg-row population, so it goes stale the moment a lane books a row anywhere
else in the tree. It is measured by `tools/leg-inventory.py`:

```sh
python3 tools/leg-inventory.py             # the canonical block (paste into this file)
python3 tools/leg-inventory.py --buckets   # ... with the (iii)/(iv) reasons
python3 tools/leg-inventory.py --candidates # the (v) residue's scenario candidates, banded
python3 tools/leg-inventory.py --json       # machine-readable
python3 tools/leg-inventory.py --check     # THIS FILE's canonical block vs a fresh measurement
python3 tools/leg-inventory.py --self-test # the join can fail
```

**If your PR adds or edits a leg row in `docs/CLONE-MAP.md`, refresh
`docs/LEG-INVENTORY.md`'s canonical block in the same commit** — the check compares
the block whole-string, so a doc left at the old figure **fails the build**. The tool
needs a read-only checkout of `temporalio/sdk-rust` at the pinned ref; point it at
your copy with `--upstream <path>`.

**A booked row is not a landing.** Bucket (ii) — *landed-but-unbooked* — is the set of
fns the port **already carries** under another name; booking one is bookkeeping, not
a new test. If your PR adds a real test, it moves bucket (i); if it books a leg the
port already had, it moves bucket (ii). The buckets are `declared = i + ii + iii + iv
+ v` and the tool prints the per-crate breakdown, so a block that does not close is
visible.

### The gates are wired — and a new one has to be wired too

There are **nine** ledger gates, each a CI job with its own required check name:

| gate | protects against |
|---|---|
| `blood check` · `blood test` · `blood lint` | type errors, behavioural regressions, lint drift |
| `tools/build-examples.sh` | a tree that compiles under `check` but fails under `build` |
| `tools/status.sh --check` | README Status-block drift |
| `tools/count-parity.py --check` | a stale parity roll-up |
| `tools/api-audit-count.py --check` | a coverage block the measurement has left behind |
| `tools/doc-dates.py --check` | divergence stamps outside the repo's own history |
| `tools/machine-compare.py --check` | an undocumented machine-table divergence |
| `tools/leg-inventory.py --check` | a stale leg denominator |
| `tools/gate-inventory.py --check` | **a check that exists and is never run** |

`tools/gate-inventory.py --check` is the meta-gate: it enumerates `tools/*.{py,sh}`,
classifies each usage block, and fails when a tool exposes `--check` or `--self-test`
and **no CI step runs that flag**. So if you add a gate flag to a tool, you must also
add the CI step that runs it — otherwise the meta-gate is red.

```sh
python3 tools/gate-inventory.py --check      # every tools/ --check and --self-test is a CI step
python3 tools/gate-inventory.py --self-test  # an unwired tool is red
```

Live tests need a local Temporal server:

```sh
temporal server start-dev
TEMPORAL_LIVE=1 blood test -k live
```

Search Blood's registry before adding a helper:

```sh
blood pkg search <keyword>
blood map --sig 'std.*<keyword>*'
```

## Pull requests

- Work from a branch and keep the change focused.
- Explain the user-visible change, why it is needed, and any compatibility
  impact.
- Link the issue when there is one.
- Log intentional divergences from sdk-rust in `docs/CLONE-MAP.md`.
  **Stamp the entry from `date`, never from memory** — `date +%Y-%m-%d`, or
  `git log -1 --format=%ad --date=short` for the commit that introduced the
  line. This repo's lanes have drifted 3–4 days forward twice.
  A brief's date is not evidence of the date.
  `python3 tools/doc-dates.py --check` rejects a stamp later than HEAD
  (CI job `doc-dates`). It needs the **full** history — on a `--depth 1` clone it
  refuses, because the lower bound is the first commit's author date.
- Wait for checks and review before merging.

Never put credentials, private hostnames, personal data, conversation text,
or captured memory in issues, pull requests, tests, or logs. Use synthetic
examples.

## Security

Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

## License

By contributing, you agree that your contributions are licensed under the
[MIT License](LICENSE.txt).
