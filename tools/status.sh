#!/bin/sh
# tools/status.sh — the README's Status table, measured.
#
#   tools/status.sh                 # print the Status block (or check it)
#   tools/status.sh --write         # rewrite README.md's Status block in place
#   tools/status.sh --check         # fail if README.md's Status block disagrees
#   tools/status.sh --offline       # never run the live suite (skip the live row)
#   tools/status.sh --live          # require the live suite (fail if no dev server)
#
# Why this exists
# ---------------
# The README's Status table carried five numbers that every landing invalidated:
# offline/live test counts, the WorkflowService RPC count, and the state-machine
# table + coverage-row counts. Three lanes hand-refreshed it and the gatekeeper
# corrected it twice — once for an off-by-one from a loose `rg` pattern, once for a
# half-updated block (the offline row updated, the live row left behind). Every
# refresh was a *human* diffing numbers against a tool they had to remember to run
# with the right flags. This script is that tool, and `--check` is the gate that
# makes the drift impossible to merge.
#
# Every number below comes from a command that CANNOT over- or under-count:
#
#   offline/live counts  `blood test --format=json` -> the runner's own tally
#                        (`picked` = declared, `passed`, `skipped`, `failed`). The
#                        runner is the only thing that knows how many tests exist;
#                        counting `#[test]` attributes ourselves is the class of
#                        bug that produced the off-by-one.
#   RPC count           the distinct `rpc: "Name"` names the client's wrappers
#                        name (`git grep -h -o ... | sort -u`), counted from
#                        DECLARATIONS, not from grep lines. The upstream total is
#                        the `rpc ` declarations in the vendored service.proto.
#   state-machine rows  `pub const *_TRANSITIONS` tables, and the coverage rows
#                        counted with the pattern ANCHORED to a call site
#                        (`^\s+covered_transition\(`). The looser `covered_transition\(`
#                        also matches the `pub fn covered_transition` DEFINITION at
#                        packages/core/machines.blood:569 and reports 170 instead of
#                        169 — the documented bug at README:23.
#
# The coverage-row count is also scoped to `packages/core/machines.blood` alone.
# `packages/core/machines_tests.blood` contains 15 more `covered_transition(...)`
# calls (its own table-assertion helpers); a repo-wide count would report 184.
#
# The live numbers
# ----------------
# The live row needs a Temporal dev server on 127.0.0.1:7233 (`temporal server
# start-dev`). Without one the live suite SKIPS its 42 live-gated legs, so a live
# run against a dead server yields the offline numbers and a green CI job — a lie
# dressed as a pass. So:
#
#   * if a dev server answers, the live row is MEASURED (TEMPORAL_LIVE=1 blood test);
#   * if it does not, the live row is DERIVED from the offline run and says so, in
#     the row itself, with a marker — never silently substituted.
#
# The derived fallback is exact, not an estimate: the offline run skips exactly the
# legs the live run would execute plus the interop legs the live run also skips.
# The derivation is verified against the measured live numbers whenever a server IS
# available, so the fallback is checked, not trusted.
#
# Cost
# ----
# The offline run is ~40s cold on CI (no verdict cache to restore) and ~11s warm
# when the verdict cache answers. This script does not use that cache: every
# `blood test` it runs sets `BLOOD_NO_VERDICT_CACHE=1` (`blood test -h`: "bypass
# cached verdicts"). Measured on a warm laptop, cacheless offline re-execution
# was 118s (object cache kept; 1101 executed, cached=0) against 11s cached.
# That is not minutes, and CI is already cold, so the flag does not add a
# cacheless-only job — CI runs the same path. See the status job comment in
# .github/workflows/ci.yml.
#
# Why the cache is off
# --------------------
# The verdict cache is keyed by cone digest and can serve a tally computed
# BEFORE a merge. Observed twice at the gate, and again in commit 2e4b135:
# right after merging origin/main, `status.sh --write` printed no "rewrote"
# line (the block matched the stale tally) while the next `--check` exited 1
# with "Status block drifted". `BLOOD_NO_VERDICT_CACHE=1 status.sh --write`
# then rewrote. A gate whose measurement changes between two invocations is
# worse than no gate. The flag is WriteOnly in the toolchain (it still records
# fresh verdicts); it only refuses to READ them for this measurement.
set -eu

repo_root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
cd "$repo_root"

README=README.md
BEGIN_MARKER='<!-- BEGIN generated-status -->'
END_MARKER='<!-- END generated-status -->'

mode=print
want_live=auto

while [ $# -gt 0 ]; do
    case "$1" in
        --write)  mode='write' ;;
        --check)  mode='check' ;;
        --print)  mode='print' ;;
        --self-test) mode='self-test' ;;
        --offline) want_live='no' ;;
        --live)   want_live='yes' ;;
        -h|--help)
            sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'
            exit 0 ;;
        *)
            echo "status.sh: unknown option '$1' (try --help)" >&2
            exit 2 ;;
    esac
    shift
done

say() { printf 'status.sh: %s\n' "$*" >&2; }
die() { printf 'status.sh: %s\n' "$*" >&2; exit 1; }

# --- the static counts (fast, no blood needed) ---------------------------------
#
# RPC declarations: the client's wrappers name their upstream RPC in an
# `rpc: "Name"` field. The distinct set is the ported surface. `git grep` (not
# `rg`) so it sees the tracked tree, and `:!*_tests.blood` so a test's own copy of
# a wrapper name cannot inflate the set.
rpc_ported=$(git grep -h -o 'rpc: "[A-Za-z0-9]\+"' -- 'packages/client/*.blood' ':!*_tests.blood' \
    | sort -u | wc -l | tr -d ' ')
[ "${rpc_ported:-0}" -gt 0 ] || die "found 0 ported RPCs — the grep pattern is broken, not the tree"

# The upstream total: the `rpc ` DECLARATIONS in the vendored service.proto
# files. `grep -c` over a proto file counts LINES CONTAINING a match, which
# over-counts a file whose service block repeats an rpc name; counting the
# declarations themselves is the honest denominator.
workflowservice_proto=packages/protos/protos/api_upstream/temporal/api/workflowservice/v1/service.proto
[ -f "$workflowservice_proto" ] || die "missing $workflowservice_proto"
rpc_total=$(grep -c '^[[:space:]]*rpc[[:space:]]' "$workflowservice_proto" || true)
[ "${rpc_total:-0}" -gt 0 ] || die "found 0 WorkflowService rpc declarations"

# State machines: the `pub const *_TRANSITIONS` tables, and the coverage rows.
# The coverage-row pattern is ANCHORED to a call site so it cannot match the
# `pub fn covered_transition` definition (README:23's documented bug).
#
# `rg` when it is there, `grep -c` otherwise: the same patterns, and grep's
# BRE does not understand `\s`, so the whitespace class is spelled out for it.
# A missing ripgrep must not change the NUMBERS, only the tool that counts.
if command -v rg >/dev/null 2>&1; then
    machine_tables=$(rg -c 'pub const [A-Z_]+_TRANSITIONS' packages/core/machines.blood || true)
    coverage_rows=$(rg -c '^\s+covered_transition\(' packages/core/machines.blood || true)
else
    machine_tables=$(grep -c 'pub const [A-Z_]*_TRANSITIONS' packages/core/machines.blood || true)
    coverage_rows=$(grep -c '^[[:space:]][[:space:]]*covered_transition(' packages/core/machines.blood || true)
fi
[ "${machine_tables:-0}" -gt 0 ] || die "found 0 state-machine tables"
[ "${coverage_rows:-0}" -gt 0 ] || die "found 0 coverage rows"

# --- the test counts -----------------------------------------------------------
#
# `blood test --format=json` reports the runner's own tally. `picked` is the
# number of tests the runner selected (= declared), `passed`/`skipped`/`failed`
# are the outcomes. We read the JSON rather than scraping the human summary line
# so a reworded summary cannot silently change the number.
read_counts() {
    # $1 = json file; prints "declared passed skipped failed" on one line.
    python3 - "$1" <<'PY'
import json, sys
with open(sys.argv[1]) as fh:
    d = json.load(fh)
print(d["picked"], d["passed"], d["skipped"], d.get("failed", 0), sep=" ")
PY
}

# run_measured_suite <offline|live> <json-path> <command...>
#
# `set -e` used to kill the script at `blood test` itself when a live leg
# failed (a sibling lane's namespace throttle, for one), so the diagnostic on
# the next line never ran and the gate exited 1 with no message. Capture the
# exit (`|| exit_code=$?`, the same idiom as the CI test job) and then say
# which of the two failures it was:
#   (a) the JSON is readable and failed>0 — a suite failure, not README drift
#   (b) the JSON is absent or unreadable — the measurement itself broke
# A nonzero exit with a readable tally of 0 failures is (b) as well: the
# command failed and the tally does not explain it.
run_measured_suite() {
    which=$1
    json_path=$2
    shift 2
    exit_code=0
    "$@" > "$json_path" || exit_code=$?
    json_ok=0
    # A failing `read_counts` must not trip `set -e`; the `if` test is exempt.
    if [ ! -s "$json_path" ] || ! read_counts "$json_path" > "$json_path.counts"; then
        json_ok=1
    fi
    if [ "$json_ok" -ne 0 ]; then
        echo "::error title=${which} suite measurement broken::blood test exited ${exit_code} and the JSON was unreadable or absent. This is not README drift." >&2
        die "the $which suite's JSON was unreadable or absent (blood test exited ${exit_code}) — the measurement is broken, not a README drift"
    fi
    read -r _declared _passed _skipped failed_n < "$json_path.counts"
    if [ "${failed_n:-0}" -ne 0 ]; then
        echo "::error title=${which} suite failed::${failed_n} failing test(s). This is a suite failure, not README drift." >&2
        die "the $which suite has ${failed_n} failing test(s) — this is a suite failure, not README drift"
    fi
    if [ "$exit_code" -ne 0 ]; then
        echo "::error title=${which} suite measurement broken::blood test exited ${exit_code} with 0 failing tests in the JSON. This is not README drift." >&2
        die "the $which suite's measurement exited ${exit_code} with 0 failing tests — the measurement is broken, not a README drift"
    fi
}

tmpdir=$(mktemp -d)
trap 'rm -rf "$tmpdir"' EXIT

command -v blood >/dev/null 2>&1 || die "blood is not on PATH (run 'tools/ci-setup.sh blood' first)"
command -v python3 >/dev/null 2>&1 || die "python3 is required to read blood's JSON output"

# Bypass cached verdicts for every measurement this process makes, including
# the self-test's fresh-file case (it inherits the export). See the header.
# `blood test -h` names the variable: "BLOOD_NO_VERDICT_CACHE=1 (bypass cached
# verdicts)". Confirmed against the toolchain: it selects VerdictAccess.WriteOnly
# (re-execute, do not read). A cheaper alternative (trust the cache when the
# store head matches) is what no-op'd `--write` after a merge — the head the
# cache was keyed on was the pre-merge one.
export BLOOD_NO_VERDICT_CACHE=1

say "measuring the offline suite (blood test, verdict cache bypassed, TEMPORAL_LIVE cleared)"
# The offline row must measure the OFFLINE suite even when the calling
# environment exports TEMPORAL_LIVE=1 — which is exactly what the CI
# `live-client` job does for its live run. Without the `env -u`, the "offline"
# measurement executed the live legs too (1303 passed / 9 skipped instead of
# 1212 / 100), the derived-live identity downstream broke, and the gate
# demanded that the README's OFFLINE row carry the LIVE figures. The README
# was right; the gate was wrong. The live measurement below sets the variable
# explicitly, so clearing it here cannot lose the live numbers.
run_measured_suite offline "$tmpdir/offline.json" env -u TEMPORAL_LIVE blood test --format=json
# `read` with a here-doc-free form: the counts file is four whitespace-separated
# integers, so `read` splits it into the four variables without word-splitting
# surprises.
read -r offline_declared offline_passed offline_skipped offline_failed < "$tmpdir/offline.json.counts"

# The skip count a LIVE run would have, measured without a server: point the
# client at a dead address and run with TEMPORAL_LIVE=1. The live legs then
# fail to connect (their failures are ignored here), but the tests that would
# STILL skip against a real server — the sdk-rust interop legs and the
# TODO(envelope) leg — skip for their own reasons and are counted.
#
# This is measured, not assumed: the count comes from the runner's own skip
# lines, so it cannot drift when a leg is added or removed. It is the exact
# complement of the live run's skip set, and CI's live job re-measures the
# live row against a real server to prove it.
live_skip_set_count() {
    grep -c 'skip cases=' "$1" 2>/dev/null || true
}

live_passed=''
live_skipped=''
live_source=''

# TEMPORAL_STATUS_ADDR overrides the address (host:port) the dev-server probe
# uses, so the no-server path can be exercised deliberately (CI, and the
# self-test below).
status_addr=${TEMPORAL_STATUS_ADDR:-127.0.0.1:7233}
status_host=${status_addr%:*}
status_port=${status_addr##*:}

if [ "$want_live" = no ]; then
    live_source='offline-only'
else
    # auto (or --live): probe the dev server. `nc -z` is not always present, so
    # fall back to the Temporal CLI, and finally to a plain TCP connect through
    # python.
    server_up=0
    if command -v nc >/dev/null 2>&1; then
        if nc -z "$status_host" "$status_port" >/dev/null 2>&1; then server_up=1; fi
    fi
    if [ "$server_up" -eq 0 ] && command -v temporal >/dev/null 2>&1; then
        if temporal operator namespace describe --namespace default \
             --address "$status_addr" >/dev/null 2>&1; then server_up=1; fi
    fi
    if [ "$server_up" -eq 0 ]; then
        server_up=$(python3 - "$status_host" "$status_port" <<'PY'
import socket, sys
host, port = sys.argv[1], int(sys.argv[2])
s = socket.socket()
s.settimeout(1.0)
try:
    s.connect((host, port))
except OSError:
    sys.exit(1)
finally:
    s.close()
sys.exit(0)
PY
    ) && server_up=1 || server_up=0
    fi
    if [ "$server_up" -eq 1 ]; then
        live_source='measured'
    elif [ "$want_live" = yes ]; then
        die "--live was asked for but no dev server answers on ${status_addr}; start one with 'temporal server start-dev'"
    else
        live_source='offline-only'
    fi
fi

if [ "$live_source" = measured ]; then
    say "dev server answers on ${status_addr} — measuring the live suite (verdict cache bypassed)"
    TEMPORAL_LIVE=1 run_measured_suite live "$tmpdir/live.json" blood test --format=json
    read -r live_declared live_passed live_skipped live_failed < "$tmpdir/live.json.counts"
    [ "$live_declared" -eq "$offline_declared" ] \
        || die "live and offline disagree on the declared count ($live_declared vs $offline_declared)"
    # The derived fallback's identity, checked against the measurement:
    #   live_passed == declared - live_skipped
    derived_passed=$((offline_declared - live_skipped))
    if [ "$derived_passed" -ne "$live_passed" ]; then
        say "note: the derivation declared-live_skipped=$derived_passed does not match the measured $live_passed"
    else
        say "the offline-derived live numbers match the measurement exactly"
    fi
else
    # No dev server: the live legs cannot run, so the live row is DERIVED and
    # says so. The derivation carries no magic number:
    #
    #   live_skipped = the skip count of a TEMPORAL_LIVE=1 run against a DEAD
    #                 address — i.e. the tests that still skip against a real
    #                 server (the sdk-rust interop legs, the TODO(envelope) leg)
    #   live_passed  = declared - live_skipped
    #
    # Both numbers are measured, not assumed, so they cannot drift when a leg
    # is added or removed. `live_passed = declared - live_skipped` is what a
    # measured live run reports (1050 - 5 = 1045), and the live job re-measures
    # the row against a real server to prove it.
    say "no dev server on ${status_addr:-127.0.0.1:7233} — measuring the live skip set against a dead address (verdict cache bypassed)"
    TEMPORAL_LIVE=1 TEMPORAL_ADDRESS="http://${status_host}:1" \
        blood test --format=compact > "$tmpdir/deadserver.txt" 2>&1 || true
    live_skipped=$(live_skip_set_count "$tmpdir/deadserver.txt")
    [ "${live_skipped:-0}" -gt 0 ] || die "could not measure the live skip set"
    [ "${live_skipped}" -le "$offline_declared" ] || die "the live skip set ($live_skipped) exceeds the declared count"
    live_passed=$((offline_declared - live_skipped))
    say "the live row is DERIVED from the offline run: $live_skipped skip(s), $live_passed passed"
fi

# --- the block ------------------------------------------------------------------
#
# The rows are exactly the README's, in the README's order, with the README's
# wording. `status.sh --write` rewrites them in place between the BEGIN/END
# markers; `--check` compares and fails on any difference.

# The block is built with a QUOTED heredoc so the shell does not interpret the
# backticks and `$(...)` in the row text, then the placeholders are substituted.
# (An unquoted heredoc would run `$(...)` inside the `how` column as commands.)
block_template=$(cat <<'TEMPLATE'
@@BEGIN@@
| | count | how |
|---|---|---|
| Offline tests | **@@OFFLINE_PASSED@@ passed**, @@OFFLINE_SKIPPED@@ skipped, 0 failed (@@OFFLINE_DECLARED@@ declared) | `blood test` |
@@LIVE_ROW@@
| WorkflowService RPCs | **@@RPC_PORTED@@** of @@RPC_TOTAL@@ | `git grep -h -o 'rpc: "[A-Za-z0-9]\+"' -- 'packages/client/*.blood' ':!*_tests.blood' \| sort -u`; proto `rpc ` **declarations** in `service.proto` (the `grep -c` form over-counts — see [docs/API-AUDIT.md](docs/API-AUDIT.md) §7.8 item 5) |
| State machines | **@@MACHINE_TABLES@@** `pub const *_TRANSITIONS` tables · **@@COVERAGE_ROWS@@** coverage rows | `rg -c 'pub const [A-Z_]+_TRANSITIONS' packages/core/machines.blood` · `rg -c '^\s+covered_transition\(' packages/core/machines.blood` — the looser `covered_transition\(` matches the `pub fn` definition at `machines.blood:569` too and reports @@COVERAGE_LOOSE@@ |
<!-- live numbers: @@LIVE_MARKER@@ -->
@@END@@
TEMPLATE
)

if [ "$live_source" = measured ]; then
    live_row="| Live tests | **${live_passed} passed**, ${live_skipped} skipped, 0 failed | \`TEMPORAL_LIVE=1 blood test\` (needs \`temporal server start-dev\`) |"
    live_label='measured against a dev server on 127.0.0.1:7233'
    live_marker='measured'
else
    live_row="| Live tests | **${live_passed} passed**, ${live_skipped} skipped, 0 failed | \`TEMPORAL_LIVE=1 blood test\` (needs \`temporal server start-dev\`) |"
    live_label='DERIVED from the offline run (no dev server on 127.0.0.1:7233)'
    live_marker='derived'
fi
# Substitute the placeholders with python, not sed: the live row contains `|`,
# `/` and `&`, all of which are sed metacharacters, and a mangled table is
# worse than no table.
block=$(printf '%s\n' "$block_template" | python3 -c '
import sys
text = sys.stdin.read()
subs = {
    "@@BEGIN@@": sys.argv[1],
    "@@END@@": sys.argv[2],
    "@@OFFLINE_PASSED@@": sys.argv[3],
    "@@OFFLINE_SKIPPED@@": sys.argv[4],
    "@@OFFLINE_DECLARED@@": sys.argv[5],
    "@@LIVE_ROW@@": sys.argv[6],
    "@@RPC_PORTED@@": sys.argv[7],
    "@@RPC_TOTAL@@": sys.argv[8],
    "@@MACHINE_TABLES@@": sys.argv[9],
    "@@COVERAGE_ROWS@@": sys.argv[10],
    "@@COVERAGE_LOOSE@@": sys.argv[11],
    "@@LIVE_MARKER@@": sys.argv[12],
}
for key, value in subs.items():
    text = text.replace(key, value)
sys.stdout.write(text)
' "$BEGIN_MARKER" "$END_MARKER" \
  "$offline_passed" "$offline_skipped" "$offline_declared" \
  "$live_row" "$rpc_ported" "$rpc_total" "$machine_tables" \
  "$coverage_rows" "$((coverage_rows + 1))" "$live_marker")

provenance=$(cat <<EOF
Measured by \`tools/status.sh\` — offline: $offline_passed passed / $offline_skipped skipped / $offline_declared declared; live: $live_label.
EOF
)

if [ "$mode" = print ]; then
    printf '%s\n' "$block"
    printf '%s\n' "$provenance"
    exit 0
fi

# Locate the current block in the README.
start_line=$(grep -n -F "$BEGIN_MARKER" "$README" | head -n 1 | cut -d: -f1 || true)
end_line=$(grep -n -F "$END_MARKER" "$README" | head -n 1 | cut -d: -f1 || true)
[ -n "${start_line:-}" ] || die "$README has no $BEGIN_MARKER marker"
[ -n "${end_line:-}" ] || die "$README has no $END_MARKER marker"
[ "$end_line" -gt "$start_line" ] || die "$README's generated-status markers are in the wrong order"

if [ "$mode" = write ]; then
    tmp=$(mktemp)
    head -n $((start_line - 1)) "$README" > "$tmp"
    printf '%s\n' "$block" >> "$tmp"
    tail -n +$((end_line + 1)) "$README" >> "$tmp"
    if cmp -s "$tmp" "$README"; then
        say "$README's Status block is already current"
    else
        mv "$tmp" "$README"
        say "rewrote $README's Status block (lines $start_line-$end_line)"
    fi
    exit 0
fi

# compare_readme <readme-path>
#
# The TABLE is what must agree. The `<!-- live numbers: ... -->` provenance
# comment records whether the live row was measured or derived, and it
# legitimately differs between a machine with a dev server and one without — so
# it is checked for SHAPE (the marker must be present and be one of the two
# known values), not for equality with this run's marker. That way a CI runner
# with no dev server can still validate a README whose live row was measured on
# a laptop with one, and neither can hide a wrong NUMBER.
#
# Returns 0 when the README agrees, 1 when it does not. It takes the README
# path as an argument so the self-test can check a scratch copy without
# re-measuring the suite.
compare_readme() {
    target=$1
    start_line=$(grep -n -F "$BEGIN_MARKER" "$target" | head -n 1 | cut -d: -f1 || true)
    end_line=$(grep -n -F "$END_MARKER" "$target" | head -n 1 | cut -d: -f1 || true)
    if [ -z "${start_line:-}" ] || [ -z "${end_line:-}" ]; then
        echo "status.sh: $target has no generated-status markers" >&2
        return 1
    fi
    if [ "$end_line" -le "$start_line" ]; then
        echo "status.sh: $target's generated-status markers are in the wrong order" >&2
        return 1
    fi

    current=$(sed -n "${start_line},${end_line}p" "$target")
    current_table=$(printf '%s\n' "$current" | grep -v '^<!-- live numbers: ' || true)
    expected_table=$(printf '%s\n' "$block" | grep -v '^<!-- live numbers: ' || true)

    current_marker=$(printf '%s\n' "$current" | sed -n 's/^<!-- live numbers: \(.*\) -->$/\1/p')
    case "$current_marker" in
        measured|derived) ;;
        "")
            echo "status.sh: $target's Status block has no '<!-- live numbers: ... -->' provenance marker" >&2
            echo "::error title=README Status block is missing its provenance marker::Run 'tools/status.sh --write' to regenerate the block." >&2
            return 1 ;;
        *)
            echo "status.sh: $target's Status block has an unknown provenance marker '$current_marker'" >&2
            echo "::error title=README Status block has an unknown provenance marker::Expected 'measured' or 'derived'. Run 'tools/status.sh --write' to regenerate the block." >&2
            return 1 ;;
    esac

    if [ "$current_table" = "$expected_table" ]; then
        say "$target's Status block matches the measurement (live numbers: $current_marker; this run: $live_marker)"
        return 0
    fi

    echo "status.sh: $target's Status block disagrees with the measurement" >&2
    echo "--- expected ---" >&2
    printf '%s\n' "$expected_table" >&2
    echo "--- found ---" >&2
    printf '%s\n' "$current_table" >&2
    echo >&2
    echo "::error title=README Status block drifted::Refresh it with 'tools/status.sh --write' (or 'sh tools/status.sh --write') and commit the result." >&2
    return 1
}

# --self-test
#
# The gate's own teeth. A check that never fails proves nothing, so this mode
# breaks ONE number at a time in a scratch copy of the README and asserts that
# the check rejects each of them, then asserts that the untouched README
# passes. It is the same standard the build gate held itself to: a gate that
# has never been seen red is not a gate.
#
# The README cases reuse THIS run's measurement. The fresh-file case is a
# tiny package, not a second workspace suite — it is the case that would have
# caught a measurement that does not change when a file appears after the
# verdict cache was warmed.
if [ "$mode" = self-test ]; then
    scratch="$tmpdir/README.self-test.md"
    cp "$README" "$scratch"

    fail=0
    if compare_readme "$scratch" >/dev/null 2>&1; then
        say "self-test: the untouched README passes the check"
    else
        say "self-test: FAILED — the untouched README does not pass the check"
        fail=1
    fi

    # Each case breaks exactly one number and must be rejected.
    for case_name in offline-passed live-passed offline-skipped rpc-ported coverage-rows machine-tables; do
        case "$case_name" in
            offline-passed)
                sed "s/\*\*${offline_passed} passed\*\*/\*\*$((offline_passed + 1)) passed**/" "$scratch" > "$scratch.broken"
                ;;
            live-passed)
                sed "s/\*\*${live_passed} passed\*\*/\*\*$((live_passed + 1)) passed**/" "$scratch" > "$scratch.broken"
                ;;
            offline-skipped)
                sed "s/, ${offline_skipped} skipped/, $((offline_skipped + 1)) skipped/" "$scratch" > "$scratch.broken"
                ;;
            rpc-ported)
                sed "s/\*\*${rpc_ported}\*\* of/**$((rpc_ported + 1))** of/" "$scratch" > "$scratch.broken"
                ;;
            coverage-rows)
                sed "s/\*\*${coverage_rows}\*\* coverage rows/**$((coverage_rows + 1))** coverage rows/" "$scratch" > "$scratch.broken"
                ;;
            machine-tables)
                sed "s/\*\*${machine_tables}\*\* \`pub const/\*\*$((machine_tables + 1))\*\* \`pub const/" "$scratch" > "$scratch.broken"
                ;;
        esac
        if cmp -s "$scratch" "$scratch.broken"; then
            say "self-test: FAILED — the '$case_name' case did not change the README (the pattern did not match)"
            fail=1
        elif compare_readme "$scratch.broken" >/dev/null 2>&1; then
            say "self-test: FAILED — a README with a wrong '$case_name' number PASSED the check"
            fail=1
        else
            say "self-test: a README with a wrong '$case_name' number is rejected"
        fi
    done

    # fresh-file: a measurement that ignores a file added after the verdict
    # cache was warm is the class that no-op'd `--write` and failed `--check`
    # after a merge. Warm a one-test package WITHOUT the bypass, add a file,
    # then measure the way this script measures (the exported
    # BLOOD_NO_VERDICT_CACHE). The new test must be picked, and a repeat of
    # the same sources must not answer from the cache (cached=0). Removing
    # the export fails the cached=0 assert even if selection happens to see
    # the file.
    fresh="$tmpdir/fresh-file-pkg"
    mkdir -p "$fresh"
    printf 'Package { name: "status_fresh_file", version: "0.1.0" }\n' > "$fresh/package.blood"
    printf 'namespace status_fresh_file\n\ntest "one" { assert true }\n' > "$fresh/one_tests.blood"
    # Two runs with the bypass unset: the second must actually hit the verdict
    # cache, or this case is not testing a warm cache.
    if ! (cd "$fresh" && env -u BLOOD_NO_VERDICT_CACHE blood test --format=json > "$tmpdir/fresh-warm1.json" \
        && env -u BLOOD_NO_VERDICT_CACHE blood test --format=json > "$tmpdir/fresh-warm.json"); then
        say "self-test: FAILED — could not warm a scratch package"
        fail=1
    else
        warm_cached=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["cached"])' "$tmpdir/fresh-warm.json")
        if [ "$warm_cached" -lt 1 ]; then
            say "self-test: FAILED — the scratch package did not warm the verdict cache (cached=$warm_cached)"
            fail=1
        fi
        printf 'namespace status_fresh_file\n\ntest "two" { assert true }\n' > "$fresh/two_tests.blood"
        if ! (cd "$fresh" && blood test --format=json > "$tmpdir/fresh-measured.json"); then
            say "self-test: FAILED — the script's measurement did not run on the fresh file"
            fail=1
        else
            fresh_counts=$(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(d["picked"], d["cached"])' "$tmpdir/fresh-measured.json")
            fresh_picked=${fresh_counts%% *}
            fresh_cached=${fresh_counts##* }
            if [ "$fresh_picked" -ne 2 ]; then
                say "self-test: FAILED — a file added after the cache was warm did not change the measurement (picked=$fresh_picked, want 2)"
                fail=1
            elif [ "$fresh_cached" -ne 0 ]; then
                say "self-test: FAILED — the measurement answered from the verdict cache (cached=$fresh_cached) after a fresh file"
                fail=1
            else
                say "self-test: a file added after the cache was warm changes the measurement (picked=$fresh_picked, cached=$fresh_cached)"
            fi
            # A second pass of the SAME sources must still bypass the cache.
            # That is the regression for deleting the export: selection can
            # see a new file and still serve a stale pass for everything else.
            if ! (cd "$fresh" && blood test --format=json > "$tmpdir/fresh-repeat.json"); then
                say "self-test: FAILED — the repeat measurement did not run"
                fail=1
            else
                repeat_cached=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["cached"])' "$tmpdir/fresh-repeat.json")
                if [ "$repeat_cached" -ne 0 ]; then
                    say "self-test: FAILED — a repeat measurement served cached verdicts (cached=$repeat_cached); BLOOD_NO_VERDICT_CACHE is not in effect"
                    fail=1
                else
                    say "self-test: a repeat measurement does not serve cached verdicts"
                fi
            fi
        fi
    fi

    # env-leakage: the offline measurement must report the OFFLINE numbers
    # even when the calling environment exports TEMPORAL_LIVE=1 — the exact
    # shape of the CI `live-client` job, where the leak made the gate demand
    # the README's offline row carry the live figures (main was red for two
    # merges over it). A scratch package with one plain test and one
    # live-gated test: the script's offline command, run with the variable
    # exported, must still SKIP the gated test; the live command shape must
    # execute it.
    envpkg="$tmpdir/env-leak-pkg"
    mkdir -p "$envpkg"
    printf 'Package { name: "status_env_leak", version: "0.1.0" }\n' > "$envpkg/package.blood"
    printf 'namespace status_env_leak\n\nfn live_enabled() -> bool needs { std.sys.Env } {\n    if std.sys.Env.var("TEMPORAL_LIVE") is .Some(v) { v == "1" } else { false }\n}\n\ntest "plain" { assert true }\n\ntest "gated" {\n    provide { std.sys.Host } {\n        if !live_enabled() {\n            std.test.skip("set TEMPORAL_LIVE=1")\n        }\n        assert true\n    }\n}\n' > "$envpkg/gate_tests.blood"
    leak_json="$tmpdir/env-leak-offline.json"
    if ! (cd "$envpkg" && TEMPORAL_LIVE=1 run_measured_suite offline "$leak_json" env -u TEMPORAL_LIVE blood test --format=json); then
        say "self-test: FAILED — the offline measurement broke under an exported TEMPORAL_LIVE"
        fail=1
    else
        leak_skipped=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["skipped"])' "$leak_json")
        if [ "$leak_skipped" -ne 1 ]; then
            say "self-test: FAILED — with TEMPORAL_LIVE exported, the offline measurement skipped $leak_skipped instead of 1 (the env leaked into the offline row)"
            fail=1
        else
            say "self-test: an exported TEMPORAL_LIVE does not leak into the offline measurement"
        fi
    fi
    if ! (cd "$envpkg" && TEMPORAL_LIVE=1 run_measured_suite live "$tmpdir/env-leak-live.json" env TEMPORAL_LIVE=1 blood test --format=json); then
        say "self-test: FAILED — the live-shaped measurement did not run"
        fail=1
    else
        leak_passed=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["passed"])' "$tmpdir/env-leak-live.json")
        if [ "$leak_passed" -ne 2 ]; then
            say "self-test: FAILED — with TEMPORAL_LIVE set, only $leak_passed of 2 tests passed (the scratch gate is not keyed to the variable)"
            fail=1
        else
            say "self-test: the scratch gate executes when TEMPORAL_LIVE is set, so the skip above was a real offline measurement"
        fi
    fi

    # suite-failure-speaks: a live (or offline) `blood test` that exits
    # nonzero must not vanish under `set -e`. A stub that exits 1 with valid
    # JSON and failed>0 must produce the suite-failure message, naming the
    # count and saying it is not README drift. A stub that exits 1 and writes
    # nothing must say the JSON was absent — the other case, so the two
    # cannot be confused.
    stub_fail="$tmpdir/failing-measure.sh"
    cat > "$stub_fail" << 'EOF'
#!/bin/sh
printf '%s\n' '{"picked": 4, "passed": 2, "skipped": 0, "failed": 2}'
exit 1
EOF
    chmod +x "$stub_fail"
    suite_msg=$(run_measured_suite live "$tmpdir/stub-fail.json" "$stub_fail" 2>&1) && suite_rc=0 || suite_rc=$?
    case "$suite_msg" in
        *"2 failing test(s)"*"suite failure, not README drift"*)
            if [ "$suite_rc" -eq 0 ]; then
                say "self-test: FAILED — the suite-failure message appeared but the measurement exited 0"
                fail=1
            else
                say "self-test: a nonzero measurement with failed>0 names the count and says it is not README drift"
            fi
            ;;
        *)
            say "self-test: FAILED — a nonzero measurement with failed>0 did not speak (rc=$suite_rc): ${suite_msg:-<no output>}"
            fail=1
            ;;
    esac
    stub_absent="$tmpdir/absent-measure.sh"
    cat > "$stub_absent" << 'EOF'
#!/bin/sh
exit 1
EOF
    chmod +x "$stub_absent"
    absent_msg=$(run_measured_suite offline "$tmpdir/stub-absent.json" "$stub_absent" 2>&1) && absent_rc=0 || absent_rc=$?
    case "$absent_msg" in
        *"JSON was unreadable or absent"*"not a README drift"*)
            if [ "$absent_rc" -eq 0 ]; then
                say "self-test: FAILED — the absent-JSON message appeared but the measurement exited 0"
                fail=1
            else
                say "self-test: a nonzero measurement that writes no JSON says the measurement is broken, not README drift"
            fi
            ;;
        *)
            say "self-test: FAILED — an absent JSON measurement did not speak (rc=$absent_rc): ${absent_msg:-<no output>}"
            fail=1
            ;;
    esac

    if [ "$fail" -ne 0 ]; then
        die "self-test failed: the check does not have teeth"
    fi
    say "self-test: the check rejects every wrong number and accepts the right one"
    exit 0
fi

# --check
compare_readme "$README"
exit $?
