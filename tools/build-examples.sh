#!/bin/sh
# Build every runnable program in the workspace — the CI build gate.
#
#   tools/build-examples.sh [OUTDIR]
#
# Why this exists
# ---------------
# `blood check`, `blood test` and `blood lint` all PASS on a tree whose `blood build`
# is broken. Blood excludes a `*_tests.blood` file from a build but INCLUDES it in
# `check`, so a helper defined in a `*_tests.blood` file is out of the build's scope
# while its callers are in scope: the tree compiles under `check` and fails under
# `build` with `unbound_name` rejections. That happened on `main` @ 791a27f (27
# rejections; fixed in e8af8c8 by renaming four `core_tests_*.blood` files to
# `core_*_tests.blood`). CI had no build step, so the class of bug was unguarded.
#
# This script is the gate: it builds EVERY entry point in the workspace, so a
# helper that a test file owns and a shipped file uses can never reach `main` again.
#
# It is deliberately cheap: a build needs no dev server, and the six targets below
# cost ~4s warm on a developer laptop. It reuses the same pinned toolchain as the
# rest of CI (`tools/ci-setup.sh blood`) and the same `blood pkg fetch` cache.
#
# The target list is checked against the packages' `entry:` fields by
# `tools/build-examples.sh --check-targets` (see below), so a new example cannot
# silently skip the gate.
#
# Environment:
#   OUTDIR   where the binaries land            (default: ${RUNNER_TEMP:-/tmp}/serum-builds)
set -eu

repo_root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
cd "$repo_root"

outdir=${1:-${OUTDIR:-${RUNNER_TEMP:-/tmp}/serum-builds}}

# The entry points, one per runnable program. Each is a package `entry:` field:
#   examples/package.blood                      -> temporalio.examples.main
#   examples/<name>/package.blood               -> temporalio.examples.<name>.main
# The `.main` module suffix is part of the target name — `blood build
# temporalio.examples.signal_handler` (without `.main`) builds the package's default
# entry, which is NOT what these packages declare.
targets='temporalio.examples.main
temporalio.examples.signal_handler.main
temporalio.examples.query.main
temporalio.examples.update.main
temporalio.examples.timer.main
temporalio.examples.child_workflow.main'

say() { printf 'build-examples: %s\n' "$*"; }
die() { printf 'build-examples: %s\n' "$*" >&2; exit 1; }

# --- the target list must match the packages' declared entries ----------------
# A new example that is not in `targets` would silently skip the gate, so the two
# lists are compared here. `--check-targets` runs only this comparison.
check_targets() {
    declared=$(for pkg in examples/package.blood examples/*/package.blood; do
        [ -f "$pkg" ] || continue
        sed -n 's/^[[:space:]]*entry:[[:space:]]*"\([^"]*\)".*/\1/p' "$pkg"
    done | sort -u)
    listed=$(printf '%s\n' "$targets" | sort -u)
    if [ "$declared" != "$listed" ]; then
        echo "build-examples: the target list and the packages' entry: fields disagree" >&2
        echo "--- declared by packages (entry: fields) ---" >&2
        printf '%s\n' "$declared" >&2
        echo "--- listed in tools/build-examples.sh ---" >&2
        printf '%s\n' "$listed" >&2
        echo "--- declared but not listed ---" >&2
        # `comm` reads a file per argument; the leading `-` means stdin, and stdin here is
        # the script's own, so the lists are written to temp files instead.
        tmp_declared=$(mktemp) && tmp_listed=$(mktemp)
        printf '%s\n' "$declared" > "$tmp_declared"
        printf '%s\n' "$listed" > "$tmp_listed"
        comm -23 "$tmp_declared" "$tmp_listed" >&2 || true
        rm -f "$tmp_declared" "$tmp_listed"
        die "add every example entry to the target list (or explain the exclusion)"
    fi
    say "target list matches the packages' entry: fields ($(printf '%s\n' "$listed" | wc -l | tr -d ' ') targets)"
}

if [ "${1:-}" = "--check-targets" ]; then
    check_targets
    exit 0
fi

# `--list-targets` prints one target per line and nothing else, so a caller can count
# them without parsing this script's own text.
if [ "${1:-}" = "--list-targets" ]; then
    printf '%s\n' "$targets"
    exit 0
fi

command -v blood >/dev/null 2>&1 || die "blood is not on PATH (run 'tools/ci-setup.sh blood' first)"

check_targets

mkdir -p "$outdir"

built=0
failed=0
for target in $targets; do
    # A flat, readable binary name: `temporalio.examples.signal_handler.main` ->
    # `temporalio.examples.signal_handler.main` (dots kept; no path surprises).
    binary="$outdir/$target"
    say "building $target"
    if blood build "$target" -o "$binary"; then
        [ -x "$binary" ] || die "blood build reported success but produced no executable at $binary"
        say "  -> $binary"
        built=$((built + 1))
    else
        echo "::error title=Build failed::$target did not build. 'blood check' does NOT catch this class of bug: check includes the *_tests.blood files a build excludes, so a helper defined in a test file can be out of the build's scope while its callers are in it." >&2
        failed=$((failed + 1))
    fi
done

if [ "$failed" -ne 0 ]; then
    die "$failed of $built+$failed build target(s) failed"
fi
say "all $built build target(s) succeeded"
