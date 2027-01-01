#!/usr/bin/env python3
"""Regenerate the `affine` list in repo-root blood-lint.json from packages/protos/gen.

blood 0.0.28's `affine` key is an exact set of qualified declaration names
(`LintConfig.keeps_affine` compares `vis_label(def_name)`). Path and prefix
forms do not match — verified 2027-01-01 against namespace, `.*`, trailing-dot,
and `packages/protos/gen` probes, each of which left all 127 `unmarked_copy`
findings in place. One exact name dropped exactly one finding.

Generated code is DO-NOT-EDIT. The generator emits copy-shaped declarations
without `@derive(Copy)`, and `unmarked_copy` then advises on them. This script
lists those declarations so the advice stays off gen/ without a hand-maintained
127-name list. Re-run after `tools/generate.sh`.

    python3 packages/protos/tools/regen-lint-affine.py           # write
    python3 packages/protos/tools/regen-lint-affine.py --check   # exit 1 if drift

A declaration is included when it lives under gen/, is not `linear`, has no
`Copy` in its `@derive`, and holds only values the generator treats as copy:

  * an empty `pub struct Name {}` (the response/request decoder markers)
  * a struct whose every field type is a copy primitive or `grpc.CallReceiver`
    (the health watch stream; lint treats that receiver as copy)
  * an enum whose every variant is unit or carries only a copy primitive
    (`Message_SequencingId`)

Other keys in blood-lint.json are preserved. Names are sorted.
"""

import json
import os
import re
import sys

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
PKG_DIR = os.path.dirname(TOOLS_DIR)
REPO_ROOT = os.path.dirname(os.path.dirname(PKG_DIR))
GEN_DIR = os.path.join(PKG_DIR, "gen")
LINT_PATH = os.path.join(REPO_ROOT, "blood-lint.json")

COPY_PRIMITIVES = {
    "bool",
    "char",
    "i8",
    "i16",
    "i32",
    "i64",
    "u8",
    "u16",
    "u32",
    "u64",
    "f32",
    "f64",
}
# Measured: unmarked_copy fires on a struct whose only field is this type.
COPY_NOMINALS = {"grpc.CallReceiver"}

DECL_RE = re.compile(r"^(pub )?(linear )?(struct|enum) (\w+)")
NAMESPACE_RE = re.compile(r"^namespace (\S+)")
FIELD_RE = re.compile(r"^\s+(?:pub |priv )?(\w+): ([^=]+?)(?: = .+)?$")
VARIANT_RE = re.compile(r"^\s+(\w+)(?:\(([^)]*)\))?\s*,?\s*$")


def strip_option(ty):
    ty = ty.strip()
    prefix = "std.Option<"
    if ty.startswith(prefix) and ty.endswith(">"):
        return ty[len(prefix) : -1].strip()
    return ty


def is_copy_type(ty):
    ty = strip_option(ty)
    return ty in COPY_PRIMITIVES or ty in COPY_NOMINALS


def preceding_derive(lines, idx):
    j = idx - 1
    while j >= 0 and lines[j].strip() == "":
        j -= 1
    if j >= 0 and lines[j].strip().startswith("@derive"):
        return lines[j].strip()
    return ""


def read_body(lines, idx):
    """Return (body_lines, last_index) for a declaration that opens with `{`."""
    body = [lines[idx]]
    if "{" not in lines[idx]:
        return body, idx
    depth = lines[idx].count("{") - lines[idx].count("}")
    i = idx
    while depth > 0 and i + 1 < len(lines):
        i += 1
        body.append(lines[i])
        depth += lines[i].count("{") - lines[i].count("}")
    return body, i


def struct_is_copy_shaped(body):
    text = "\n".join(body)
    if re.search(r"\{\s*\}", text):
        return True
    fields = []
    for line in body[1:]:
        if line.startswith("}"):
            break
        m = FIELD_RE.match(line)
        if not m:
            if line.strip() == "" or line.strip().startswith("//"):
                continue
            return False
        fields.append(m.group(2).strip())
    return len(fields) > 0 and all(is_copy_type(ty) for ty in fields)


def enum_is_copy_shaped(body):
    saw_variant = False
    for line in body[1:]:
        if line.startswith("}"):
            break
        if line.strip() == "" or line.strip().startswith("//"):
            continue
        m = VARIANT_RE.match(line)
        if not m:
            return False
        saw_variant = True
        payload = m.group(2)
        if payload is None:
            continue
        if not is_copy_type(payload.strip()):
            return False
    return saw_variant


def collect(gen_dir):
    names = []
    for dirpath, _, files in os.walk(gen_dir):
        for fn in sorted(files):
            if not fn.endswith(".blood"):
                continue
            path = os.path.join(dirpath, fn)
            lines = open(path, encoding="utf-8").read().splitlines()
            ns = None
            for line in lines:
                m = NAMESPACE_RE.match(line)
                if m:
                    ns = m.group(1)
                    break
            if ns is None:
                raise SystemExit(f"no namespace in {path}")
            i = 0
            while i < len(lines):
                m = DECL_RE.match(lines[i])
                if not m:
                    i += 1
                    continue
                linear = m.group(2) is not None
                kind = m.group(3)
                name = m.group(4)
                derive = preceding_derive(lines, i)
                body, end = read_body(lines, i)
                include = False
                if not linear and "Copy" not in derive:
                    if kind == "struct":
                        include = struct_is_copy_shaped(body)
                    else:
                        include = enum_is_copy_shaped(body)
                if include:
                    names.append(f"{ns}.{name}")
                i = end + 1
    names.sort()
    if len(names) != len(set(names)):
        raise SystemExit("duplicate qualified names in gen/")
    return names


def load_lint(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise SystemExit(f"{path} is not a JSON object")
    return data


def main(argv):
    check = "--check" in argv
    names = collect(GEN_DIR)
    current = load_lint(LINT_PATH)
    have = current.get("affine", [])
    if check:
        if have == names:
            print(f"affine list matches gen/ ({len(names)} names)")
            return 0
        print(
            f"affine list drifted: blood-lint.json has {len(have)}, gen/ yields {len(names)}",
            file=sys.stderr,
        )
        missing = sorted(set(names) - set(have))
        extra = sorted(set(have) - set(names))
        if missing:
            print(f"missing {len(missing)}: {missing[:8]}", file=sys.stderr)
        if extra:
            print(f"extra {len(extra)}: {extra[:8]}", file=sys.stderr)
        return 1
    current["affine"] = names
    # affine last so a reader sees the generated list as the body of the file
    # when it is the only key; other keys stay in their existing order ahead of it.
    ordered = {k: current[k] for k in current if k != "affine"}
    ordered["affine"] = names
    text = json.dumps(ordered, indent=2) + "\n"
    with open(LINT_PATH, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"wrote {len(names)} affine names to {os.path.relpath(LINT_PATH, REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
