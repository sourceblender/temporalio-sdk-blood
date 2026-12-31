#!/bin/sh
# Regenerate (or verify) packages/protos/gen from the vendored .proto trees.
#
#   BPROTO=/path/to/bproto tools/generate.sh           # generate + write gen/
#   BPROTO=/path/to/bproto tools/generate.sh --check   # verify gen/ byte for byte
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
set -eu

pkg_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
bproto=${BPROTO:-bproto}
stage=${STAGE:-"$pkg_dir/.stage"}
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

# Operands: the whole WorkflowService import closure. bproto emits outputs only for the
# schemas named on the command line; imports are loaded for resolution only.
files=$(cat "$pkg_dir/tools/closure.txt")

# shellcheck disable=SC2086 # closure.txt is one relative path per line, no spaces.
"$bproto" "$mode" --out "$out" --proto-path "$stage" --grpc $files
