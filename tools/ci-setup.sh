#!/bin/sh
# CI setup helpers for temporalio-sdk-blood.
#
#   tools/ci-setup.sh blood      install the Blood toolchain pinned by workspace.blood
#   tools/ci-setup.sh bproto     build bproto from anomalyco/blood @ the same pinned tag
#   tools/ci-setup.sh temporal   install the pinned Temporal CLI (dev server for live tests)
#   tools/ci-setup.sh all        all three, in that order
#
# Nothing here floats: the toolchain version is read out of `workspace.blood`, the installer
# script is fetched from the *matching tag* (not HEAD), bproto is built from that same tag, and
# the Temporal CLI tarball is verified against the release's `checksums.txt` before it is
# extracted. A workflow that pins "latest" cannot prove a generated tree is reproducible.
#
# Environment:
#   BLOOD_ROOT            toolchain root                     (default: $HOME/.blood)
#   BLOOD_SKIP_CLANG_CHECK  set to 1 to skip the Clang 16+ probe
#   BLOOD_SRC             Blood checkout used to build bproto (default: ${RUNNER_TEMP:-/tmp}/blood-src)
#   BPROTO                output path of the bproto binary    (default: ${RUNNER_TEMP:-/tmp}/bproto)
#   TEMPORAL_CLI_VERSION  Temporal CLI release                (default: 1.11.0)
#   TEMPORAL_BIN_DIR      where the `temporal` binary lands   (default: ${RUNNER_TEMP:-/tmp}/temporal-bin)
#   GITHUB_PATH           when set, every installed bin dir is appended to it
set -eu

repo_root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)

say() { printf 'ci-setup: %s\n' "$*"; }
die() { printf 'ci-setup: %s\n' "$*" >&2; exit 1; }

usage() {
    cat <<'EOF'
usage: tools/ci-setup.sh <blood|bproto|temporal|all>

  blood     install the Blood toolchain version pinned in workspace.blood
  bproto    clone anomalyco/blood @ that tag and `blood build bproto.main -o $BPROTO`
  temporal  download + checksum-verify the pinned Temporal CLI release
  all       blood, then bproto, then temporal
EOF
}

# The single source of truth for "which compiler is this repo built with".
toolchain_version() {
    ver=$(sed -n 's/.*toolchain:[[:space:]]*"\([0-9][0-9.]*\)".*/\1/p' "$repo_root/workspace.blood" | head -n 1)
    [ -n "$ver" ] || die "could not read 'toolchain:' from $repo_root/workspace.blood"
    printf '%s\n' "$ver"
}

sha256_of() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1" | awk '{print tolower($1)}'
    elif command -v shasum >/dev/null 2>&1; then
        shasum -a 256 "$1" | awk '{print tolower($1)}'
    else
        die "neither sha256sum nor shasum is available on PATH"
    fi
}

# Prepend a bin dir to PATH for this process and, on GitHub Actions, for later steps too.
add_path() {
    dir=$1
    [ -d "$dir" ] || die "expected an installed bin dir at $dir"
    PATH="$dir:$PATH"
    export PATH
    if [ -n "${GITHUB_PATH:-}" ]; then
        printf '%s\n' "$dir" >> "$GITHUB_PATH"
    fi
    say "PATH += $dir"
}

# Blood links through Clang; the prebuilt toolchain does not bundle it. Fail early with a clear
# message instead of deep inside a build.
require_clang() {
    [ "${BLOOD_SKIP_CLANG_CHECK:-0}" = "1" ] && return 0
    command -v clang >/dev/null 2>&1 || die "clang not found on PATH (Blood needs Clang 16+)"
    major=$(clang -dumpversion 2>/dev/null | cut -d. -f1)
    case "$major" in
        ''|*[!0-9]*) die "could not parse 'clang -dumpversion' (got '$major')" ;;
    esac
    [ "$major" -ge 16 ] || die "Clang 16+ is required, found $major"
    say "clang $major"
}

install_blood() {
    ver=$(toolchain_version)
    root=${BLOOD_ROOT:-"$HOME/.blood"}
    require_clang
    # The installer itself is pinned to the tag we are installing: a HEAD installer could grow a
    # new flag or a different layout under a green CI run.
    url="https://raw.githubusercontent.com/anomalyco/blood/v$ver/tools/install/install.sh"
    say "installing blood $ver from $url"
    curl -fsSL "$url" | sh -s -- --version "$ver" --root "$root"
    add_path "$root/bin"
    got=$("$root/bin/blood" --version 2>&1 | head -n 1)
    case "$got" in
        "blood $ver"*) say "toolchain ok: $got" ;;
        *) die "expected 'blood $ver', got: $got" ;;
    esac
}

install_bproto() {
    ver=$(toolchain_version)
    src=${BLOOD_SRC:-"${RUNNER_TEMP:-/tmp}/blood-src"}
    out=${BPROTO:-"${RUNNER_TEMP:-/tmp}/bproto"}
    command -v blood >/dev/null 2>&1 || die "blood is not on PATH (run 'tools/ci-setup.sh blood' first)"

    if [ ! -d "$src/.git" ]; then
        rm -rf "$src"
        say "cloning anomalyco/blood @ v$ver into $src"
        git clone --depth 1 --branch "v$ver" https://github.com/anomalyco/blood "$src"
    fi
    head=$(git -C "$src" rev-parse HEAD)
    say "building bproto from blood v$ver ($head)"
    # bproto is an app in the Blood repo, not a package: building from inside the checkout is
    # enough (no `blood load`). See packages/protos/README.md "Pipeline".
    ( cd "$src" && blood build bproto.main -o "$out" )
    [ -x "$out" ] || die "blood build produced no executable at $out"
    say "built $("$out" --version 2>&1 | head -n 1) -> $out"

    # The generated tree must come from the same Blood commit the workspace locked its packages
    # against; a toolchain bump that forgets package.lock shows up here.
    if [ -f "$repo_root/package.lock" ]; then
        if grep -q "commit: \"$head\"" "$repo_root/package.lock"; then
            say "bproto source matches package.lock ($head)"
        else
            say "WARNING: blood v$ver is $head but package.lock pins a different commit"
            if [ -n "${GITHUB_ACTIONS:-}" ]; then
                printf '::warning title=bproto source differs from package.lock::blood v%s is %s; package.lock pins another commit. Regenerate gen/ and re-lock before trusting a green codegen run.\n' "$ver" "$head"
            fi
        fi
    fi
}

install_temporal() {
    ver=${TEMPORAL_CLI_VERSION:-1.11.0}
    dest=${TEMPORAL_BIN_DIR:-"${RUNNER_TEMP:-/tmp}/temporal-bin"}
    case "$(uname -sm)" in
        "Linux x86_64")  asset="temporal_cli_${ver}_linux_amd64.tar.gz" ;;
        "Linux aarch64") asset="temporal_cli_${ver}_linux_arm64.tar.gz" ;;
        "Darwin arm64")  asset="temporal_cli_${ver}_darwin_arm64.tar.gz" ;;
        "Darwin x86_64") asset="temporal_cli_${ver}_darwin_amd64.tar.gz" ;;
        *) die "no Temporal CLI release asset for $(uname -sm)" ;;
    esac
    base="https://github.com/temporalio/cli/releases/download/v$ver"
    tmp=$(mktemp -d)
    say "downloading $asset"
    curl -fsSL -o "$tmp/$asset" "$base/$asset"
    curl -fsSL -o "$tmp/checksums.txt" "$base/checksums.txt"
    expected=$(awk -v a="$asset" '$2 == a || $2 == "*" a { print tolower($1); exit }' "$tmp/checksums.txt")
    [ -n "$expected" ] || die "checksums.txt has no entry for $asset"
    actual=$(sha256_of "$tmp/$asset")
    [ "$expected" = "$actual" ] || die "checksum mismatch for $asset: expected $expected, got $actual"
    say "sha256 ok ($actual)"

    mkdir -p "$dest"
    tar -xzf "$tmp/$asset" -C "$dest" temporal
    rm -rf "$tmp"
    [ -x "$dest/temporal" ] || die "expected $dest/temporal after extraction"
    add_path "$dest"
    say "installed $("$dest/temporal" --version 2>&1 | head -n 1)"
}

case "${1:-}" in
    blood)    install_blood ;;
    bproto)   install_bproto ;;
    temporal) install_temporal ;;
    all)      install_blood; install_bproto; install_temporal ;;
    ''|-h|--help) usage ;;
    *)        usage >&2; die "unknown command: $1" ;;
esac
