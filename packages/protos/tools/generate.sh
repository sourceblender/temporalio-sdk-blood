#!/bin/sh
# Regenerate (or verify) packages/protos/gen from the vendored .proto trees.
#
#   BPROTO=/path/to/bproto tools/generate.sh           # generate + write gen/
#   BPROTO=/path/to/bproto tools/generate.sh --check   # verify gen/ byte for byte
#
# After a successful generate, regenerate the unmarked_copy exclusion list:
#   python3 tools/regen-lint-affine.py
# (`affine` is an exact-name set; gen/ is still DO-NOT-EDIT.)
#
# bproto is an *app in the Blood repo*, not a package, so it has to be built from a
# checkout pinned to the workspace toolchain (0.0.28):
#
#   git clone --depth 1 --branch v0.0.28 https://github.com/anomalyco/blood blood-src
#   cd blood-src && blood build bproto.main -o /path/to/bproto
#
# Why a staging root: bproto takes exactly one --proto-path, sdk-rust passes six include
# roots, and three vendored annotation schemas cannot be parsed by proto.gen (it is
# proto3-only: `extend` is E05 and google/protobuf/descriptor.proto is proto2 / E00).
# The stage is a throwaway merged root: every vendored tree copied in verbatim, then
# packages/protos/patches overlaid on top (annotation stubs + the missing
# google/protobuf/field_mask.proto). Vendored originals under protos/ are never modified.
#
# Why a work root: bproto refuses to overwrite an --out directory whose manifest belongs to a
# different schema set, and the two `grpc.health.v1` outputs need a post-generation namespace
# rewrite (see rewrite_blood_namespaces). So bproto always writes to a throwaway work root,
# the rewrite runs there, and only then is the result installed into (or diffed against) gen/.
set -eu

pkg_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
bproto=${BPROTO:-bproto}
stage=${STAGE:-"$pkg_dir/.stage"}
work=${WORK:-"$pkg_dir/.work"}
out="$pkg_dir/gen"
mode=generate
if [ "${1:-}" = "--check" ]; then
    mode=check
fi

# Copies every .proto under $1 into $stage/$2, creating directories as needed.
copy_protos() {
    src=$1
    prefix=$2
    ( cd "$src" && find . -name '*.proto' ) | while read -r rel; do
        dest="$stage/$prefix${rel#./}"
        mkdir -p "$(dirname "$dest")"
        cp "$src/${rel#./}" "$dest"
    done
}

# Post-generation Blood-side namespace rewrite (applied to bproto's output, never to gen/ by
# hand — gen/ stays "generated, DO NOT EDIT").
#
# Blood refuses to load a file whose namespace root segment collides with an external package
# name: `[load] rejected syntax_error: external package 'grpc' overlaps namespace
# 'grpc.health.v1'` (48 of them, one per item, across both health outputs). This package has to
# depend on `grpc` for the generated service sidecars, so the *Blood* namespace of the health
# outputs is renamed to `grpc_health.v1` instead. Nothing wire-facing moves: `MethodDesc.path`,
# `input_proto`, `output_proto` and `HEALTH_SERVICE` keep the real proto package
# `grpc.health.v1`; only `input_blood` / `output_blood` are repointed at the renamed namespace.
rewrite_blood_namespaces() {
    for rel in grpc/health/v1/health.pb.blood grpc/health/v1/health.grpc.blood; do
        f="$1/$rel"
        if [ ! -f "$f" ]; then
            continue
        fi
        sed -e 's/^namespace grpc\.health\.v1$/namespace grpc_health.v1/' \
            -e 's/^\( *input_blood: \)"grpc\.health\.v1\./\1"grpc_health.v1./' \
            -e 's/^\( *output_blood: \)"grpc\.health\.v1\./\1"grpc_health.v1./' \
            "$f" > "$f.rewritten"
        mv "$f.rewritten" "$f"
    done
}

rm -rf "$stage"
mkdir -p "$stage"

# The six sdk-rust include roots merged into one (verified: no .proto path collisions).
# Four trees contribute their contents at the stage root; the other two keep their directory
# name because sdk-rust also passes `./protos` itself as an include root, which is how
# `google/rpc/status.proto` and `protoc-gen-openapiv2/options/*.proto` resolve.
for tree in api_upstream api_cloud_upstream local testsrv_upstream; do
    copy_protos "$pkg_dir/protos/$tree" ""
done
for tree in grpc google protoc-gen-openapiv2; do
    copy_protos "$pkg_dir/protos/$tree" "$tree/"
done

# Overlay patched / added schemas (see patches/README.md).
( cd "$pkg_dir/patches" && find . -name '*.proto' ) | while read -r rel; do
    mkdir -p "$stage/$(dirname "$rel")"
    cp "$pkg_dir/patches/${rel#./}" "$stage/${rel#./}"
done

# Operands: the whole generation closure (WorkflowService + coresdk + grpc health). bproto emits
# outputs only for the schemas named on the command line; imports are loaded for resolution only.
# NOTE: closure.txt is passed to bproto verbatim — it must stay one relative path per line, no
# comments.
files=$(cat "$pkg_dir/tools/closure.txt")

rm -rf "$work"
mkdir -p "$work"

# shellcheck disable=SC2086 # closure.txt is one relative path per line, no spaces.
"$bproto" generate --out "$work" --proto-path "$stage" --grpc $files
rewrite_blood_namespaces "$work"

if [ "$mode" = check ]; then
    # Supersedes `bproto check`: regenerates from the staged protos, applies the rewrite, and
    # byte-compares the result with gen/ (bproto check does the same minus the rewrite).
    diff -r "$work" "$out"
else
    rm -rf "$out"
    cp -R "$work" "$out"
fi
