#!/usr/bin/env python3
"""tools/leg-inventory.py — the leg DENOMINATOR, measured.

WHY: docs/COUNTS.md books 642 leg rows and upstream declares 1,675 test fns —
more than twice the ledger's unit — and the 1,174-fn residue had never been
classified, so "how done is the port" had no measured answer. PR #129 booked 21
legs and had to say "that is a scope, not a completeness proof"; this tool is
the proof's ruler. Every prior audit found the residue is not what it looks like
(46 of 105 "missing" client names were false absences, 10 of 21 "blocked" legs
already landed), so the prior is: most of the residue is not unported behavior.
Prove or refute that, mechanically.

WHAT IT MEASURES
  * UPSTREAM — every declared test function in the READ-ONLY sdk-rust checkout
    (`--upstream`, default ~/Projects/sdk-rust): crate -> file -> module -> fn
    name, with the attribute kind (`#[test]`, `#[tokio::test ...]`, `#[rstest]`).
    An `#[rstest]` function is ONE FAMILY, not its `#[case]`s — the cases are
    counted separately and reported, never folded into the denominator. (The
    repo's standing rg pattern `#rstest` matches NOTHING — `#` is always
    followed by `[` — so the old "~1,589 test attributes" ceiling silently
    EXCLUDED every rstest family. This tool counts them.)
  * OURS — the booked leg names from docs/CLONE-MAP.md, via
    tools/count-parity.py's own table population (`measure()` — the same code
    the `--check` gate runs, so the two can never disagree about what a row
    is). A row books an upstream fn when it NAMES it:
      - qualified  a `path.rs::fn` citation whose fn equals the fn;
      - bare       a backticked `fn` citation equal to the fn;
      - grouping   the row cites the fn's FILE, names no fn, and its prose
                   claims the family ("the 20 manager tests ported by name") —
                   the row stands for every declared fn of that file.
    A fn is booked once however many rows name it; the row side is reported
    separately so a reader can see the many-to-one.
  * THE JOIN — per crate: declared / booked / unmatched, and the residue's
    shape (how many unmatched are rstest families, which modules they live
    in). `--json` for the gate; `--unmatched` for the residue listing.
  * THE FIVE BUCKETS (`--buckets`) — every declared fn lands in exactly one:
      (i)   booked-and-landed — a counted row with a landed verdict names it;
      (ii)  landed-but-unbooked — the §115 search's find: the port carries a
            test of the name (not a skip stub) that no pre-inventory row
            booked. Booked by THIS inventory's rows (the section heading
            carries the "leg-inventory" marker), so the classification
            SURVIVES the booking: the false absences stay visible as (ii);
      (iii) inapplicable — a module rule with a reason (release tooling, the
            C bridge, the fingerprint tool, proc-macro machinery, wasm glue);
      (iv)  duplicate/gated — secondary-harness variants (cloud/heavy/manual/
            global-metric) of behaviors the ledger already counts;
      (v)   genuinely unlanded — the residue, INCLUDING the fns a counted row
            booked as `deferred` (booked, not landed; the row names the
            blocker). The (v) residue is estimate-bound: `--candidates`
            (and `--json`'s scenario_candidates) lists EVERY (v) fn with its
            best word-overlap candidate, banded — the §115 scenario half's
            adjudication queue, top band first.
    declared = i + ii + iii + iv + v closes per crate, and the tool says by
    how much (and why) when it does not.

USAGE
  tools/leg-inventory.py                 # the per-crate + bucket tables
  tools/leg-inventory.py --buckets       # ... with the bucket reasons
  tools/leg-inventory.py --json          # machine-readable
  tools/leg-inventory.py --unmatched     # the residue, by crate and module
  tools/leg-inventory.py --candidates    # the (v) residue's scenario candidates,
                                         #   descending, banded (N caps it;
                                         #   -1 = all) — the §115 adjudication queue
  tools/leg-inventory.py --check         # fail if docs/LEG-INVENTORY.md's
                                         # canonical block disagrees
  tools/leg-inventory.py --self-test     # prove the join can fail
  tools/leg-inventory.py --upstream PATH # a different sdk-rust checkout

§11.11: a count with no printed derivation is a guess — the derivation lines
(attribute-kind totals, case totals, match-kind totals) print with the table.
"""

import argparse
import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# --------------------------------------------------------------------------
# Upstream extraction
# --------------------------------------------------------------------------

# A test attribute HEAD (the closing bracket may be on a later line — the
# parameterised `#[rstest(worker, case::…)]` form spans lines). `#[rstest]`,
# `#[rstest::rstest]`, `#[rstest(...)]` are all rstest families;
# `#[tokio::test ...]` with any arguments; `#[test]`.
# NOTE the `#rstest` trap this replaces: the repo's standing rg pattern
# `#\[tokio::test[^\]]*\]|#\[test\]|#rstest` has a DEAD third alternative —
# `#rstest` never matches, because `#` is always followed by `[`. The old
# "~1,589 test attributes" ceiling therefore excluded every rstest family.
_ATTR_RE = re.compile(r"#\[\s*(tokio::test|test|rstest(?:::rstest)?)\b")
_FN_RE = re.compile(r"(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?fn\s+([A-Za-z0-9_]+)")
_CASE_RE = re.compile(r"#\[case(?:::[A-Za-z0-9_]+)?")
_MOD_OPEN_RE = re.compile(
    r"(?:pub(?:\([^)]*\))?\s+)?mod\s+([A-Za-z0-9_]+)\s*(\{|;)")


def _strip_trivia(line, in_block):
    """Remove comments and string/char literal bodies from one line.

    Returns (stripped, in_block_comment). Enough for brace counting, mod
    detection and attribute detection — not a full lexer. Char-vs-lifetime:
    `'x'` and `'\\n'` are chars; `'a` is a lifetime (no closing quote).
    """
    out = []
    i = 0
    n = len(line)
    while i < n:
        c = line[i]
        if in_block:
            if c == "*" and i + 1 < n and line[i + 1] == "/":
                in_block = False
                i += 2
                continue
            i += 1
            continue
        if c == "/" and i + 1 < n and line[i + 1] == "/":
            break
        if c == "/" and i + 1 < n and line[i + 1] == "*":
            in_block = True
            i += 2
            continue
        if c == '"':
            # raw string? r"..." / r#"..."# / r##"..."##
            pre = line[max(0, i - 10):i]
            rm = re.search(r"r(#+)?$", pre)
            hashes = len(rm.group(1) or "") if rm else 0
            term = '"' + "#" * hashes
            i += 1
            while i < n:
                if line[i] == "\\":
                    i += 2
                    continue
                if line.startswith(term, i):
                    i += len(term)
                    break
                i += 1
            out.append(" ")
            continue
        if c == "'":
            # char literal or lifetime
            if i + 2 < n and line[i + 2] == "'" and line[i + 1] != "\\":
                i += 3
                out.append(" ")
                continue
            if i + 1 < n and line[i + 1] == "\\":
                # escaped char: '\\'' or '\n'
                i += 2
                if i < n and line[i] == "'":
                    i += 1
                out.append(" ")
                continue
            out.append(c)  # lifetime — keep, it is not a quote
            i += 1
            continue
        out.append(c)
        i += 1
    return "".join(out), in_block


def _rust_files(root):
    crates_dir = os.path.join(root, "crates")
    for dirpath, dirnames, filenames in os.walk(crates_dir):
        dirnames.sort()
        for fn in sorted(filenames):
            if fn.endswith(".rs"):
                yield os.path.join(dirpath, fn)


def _crate_of(root, path):
    rel = os.path.relpath(path, root)
    parts = rel.split(os.sep)
    if parts[0] == "crates" and len(parts) > 1:
        return parts[1]
    return "(other)"


def extract_upstream(root):
    """Return {"fns": [...], "files": {...}, "derivation": {...}} for every
    declared test fn. `files` carries, per file, its line count and the lines
    its `mod` blocks open on — the join needs both to resolve a ledger row
    that cites `X.rs` `mod tests` (L1168-2116) when two upstream files share
    the basename X.rs."""
    by_key = {}
    duals = 0
    attr_kinds = {"test": 0, "tokio": 0, "rstest": 0}
    files = {}
    for path in _rust_files(root):
        crate = _crate_of(root, path)
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        lines = text.split("\n")
        # Pre-strip trivia per line, keeping brace depth honest.
        stripped = []
        in_block = False
        depth = 0
        for ln in lines:
            s, in_block = _strip_trivia(ln, in_block)
            stripped.append(s)
        # Second pass: brace depth per line (trivia already stripped).
        mod_at = []
        mod_opens = []  # (line_1based, mod_name) — for grouping disambiguation
        depth = 0
        stack = []  # (mod_name, depth_at_open)
        for ln_no, s in enumerate(stripped, start=1):
            for ch in s:
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
            m = _MOD_OPEN_RE.search(s)
            if m and m.group(2) == "{":
                stack.append((m.group(1), depth))
                mod_opens.append((ln_no, m.group(1)))
            # A mod's body spans lines whose depth is >= the depth recorded at
            # its open; only the closing `}` (depth drops below it) pops it.
            while stack and depth < stack[-1][1]:
                stack.pop()
            mod_at.append("::".join(name for (name, _) in stack))
        rel = os.path.relpath(path, root)
        files[rel] = {"lines": len(stripped), "mod_opens": mod_opens}
        i = 0
        n = len(stripped)
        while i < n:
            s = stripped[i]
            am = _ATTR_RE.search(s)
            if not am:
                i += 1
                continue
            raw = am.group(1)
            kind = ("rstest" if raw.startswith("rstest")
                    else "tokio" if raw.startswith("tokio::test")
                    else "test")
            attr_kinds[kind] += 1
            # Gather the family's #[case]s (lines BEFORE the signature — the
            # `#[case]` INSIDE a parameter list is a parameter marker, not a
            # case) and find the fn name.
            cases = []
            fname = None
            j = i + 1
            while j < n and j <= i + 600:
                sj = stripped[j].lstrip()
                if _FN_RE.search(sj):
                    fname = _FN_RE.search(sj).group(1)
                    break
                if kind == "rstest" and _CASE_RE.search(sj):
                    cases.append(sj)
                j += 1
            if fname:
                entry = {
                    "crate": crate,
                    "file": os.path.relpath(path, root),
                    "module": mod_at[i] or "(file root)",
                    "fn": fname,
                    "kind": kind,
                    "attr_line": i + 1,
                    "cases": len(cases),
                }
                key = (entry["file"], entry["module"], entry["fn"])
                if key in by_key:
                    # A dual `#[rstest]` + `#[tokio::test]` fn is ONE declared
                    # test function carrying two attributes, not two tests.
                    prev = by_key[key]
                    kinds = set(prev["kinds"]) | {entry["kind"]}
                    if len(kinds) > 1:
                        duals += 1
                    prev["kinds"] = sorted(kinds)
                    prev["cases"] = max(prev["cases"], entry["cases"])
                    prev["attr_lines"] = sorted(
                        set(prev["attr_lines"]) | {entry["attr_line"]})
                else:
                    entry["kinds"] = [entry["kind"]]
                    entry["attr_lines"] = [entry["attr_line"]]
                    by_key[key] = entry
            i += 1
    fns = sorted(by_key.values(),
                 key=lambda e: (e["crate"], e["file"], e["attr_line"]))
    for f in fns:
        f["line"] = f["attr_lines"][0]
        f["kind"] = "+".join(f["kinds"])
    derivation = {
        "test_attrs": attr_kinds["test"],
        "tokio_attrs": attr_kinds["tokio"],
        "rstest_attrs": attr_kinds["rstest"],
        "dual_attributed_fns": duals,
        "rstest_cases": sum(f["cases"] for f in fns),
        "declared_test_fns": len(fns),
        "rust_files": len(files),
    }
    return {"fns": fns, "files": files, "derivation": derivation}


# --------------------------------------------------------------------------
# Ours: the booked leg names, via count-parity's own measurement
# --------------------------------------------------------------------------

def _load_count_parity():
    import importlib.util
    path = os.path.join(HERE, "count-parity.py")
    spec = importlib.util.spec_from_file_location("count_parity", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_RS_FN_RE = re.compile(r"([A-Za-z0-9_.-]+\.rs)::([A-Za-z0-9_]+)")
_BACKTICK_RE = re.compile(r"`([^`]+)`")
_BARE_FN_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_RS_FILE_RE = re.compile(r"([A-Za-z0-9_.-]+\.rs)\b")
# A FAMILY claim: the row says a FILE's tests are ported, with a count or the
# `mod tests` shape. An API row (`X.rs`'s `foo()` API — …) is NOT a family
# row: it is about one behavior, and booking the file's whole test set from
# it would be the over-booking this rule exists to prevent.
_FAMILY_RE = re.compile(r"\b\d+\s+tests?\b|tests?\s+ported\s+by\s+name|"
                        r"the\s+\d+\s+[a-z_]*(?:tests?|legs?)\b", re.I)
_RANGE_RE = re.compile(r"\bL(\d+)(?:\s*-\s*(\d+))?")
_MOD_CITE_RE = re.compile(r"\bmod\s+([A-Za-z0-9_]+)\b")


def _scan_port_tests(packages_dir):
    """One walk of packages/**: returns (all_names, landed_names).

    `all_names` indexes every test name (plus its normalised prefix);
    `landed_names` is the subset whose test is NOT a skip STUB — a test whose
    body only skips (no assert, no dbg) carries the upstream name but asserts
    nothing, so it is a booking placeholder, not a landing. A name carried by
    both a stub and a real test counts as landed (the real test wins).
    """
    all_names, stub_names, real_names = set(), set(), set()
    if not os.path.isdir(packages_dir):
        return all_names, all_names
    pat = re.compile(r'\btest\s+"([^"]+)"\s*\{')
    for dirpath, dirnames, filenames in os.walk(packages_dir):
        dirnames.sort()
        for fn in sorted(filenames):
            if not fn.endswith(".blood"):
                continue
            with open(os.path.join(dirpath, fn), encoding="utf-8",
                      errors="replace") as fh:
                text = fh.read()
            for m in pat.finditer(text):
                raw = m.group(1)
                if raw.startswith("live:"):
                    raw = raw[len("live:"):].strip()
                # "X — proof suffix" / "X: description" normalise to X
                head = re.split(r"\s+—\s+|\s*:\s+", raw)[0].strip()
                all_names.update(n for n in (raw, head) if n)
                # A stub: the body skips and asserts nothing. Brace-match the
                # body to keep one test's skip from tainting another's name.
                start = m.end() - 1
                depth, i = 0, start
                while i < len(text):
                    if text[i] == "{":
                        depth += 1
                    elif text[i] == "}":
                        depth -= 1
                        if depth == 0:
                            break
                    i += 1
                body = text[start:i + 1]
                if ("std.test.skip" in body
                        and not re.search(r"\bassert\b", body)
                        and "dbg(" not in body):
                    stub_names.update(n for n in (raw, head) if n)
                else:
                    real_names.update(n for n in (raw, head) if n)
    # A name lands when SOME test of that name is real; a name whose only
    # test is a stub does not (the real test wins when both exist).
    return all_names, real_names


def port_test_names(packages_dir):
    """The test names the PORT actually carries — packages/**/*.blood.

    The §115 rule applied to the booking itself: a backticked token in an
    ours/notes cell books an upstream fn only when the port HAS a test of that
    name (the repo's "ported by name" convention), or the token sits in the
    row's THEIRS cell (the ledger names the upstream leg, whatever the
    verdict). A prose mention of an API method (`get_result`) is not a
    booking of an upstream TEST fn of the same name.

    A `test "live: X — Y"` name normalises to X, and so does `test "X: desc"`
    / `test "X — desc"`: the live and descriptive legs are named AFTER their
    upstream leg with a proof suffix. Both the full name and the prefix before
    the first separator are indexed.
    """
    return _scan_port_tests(packages_dir)[0]


def landed_test_names(packages_dir):
    """The subset of `port_test_names` whose test is not a skip stub."""
    return _scan_port_tests(packages_dir)[1]


# The inventory lane's booking-section markers: a leg table under a heading
# carrying one of these marks its rows as THIS lane's bookings, so the bucket
# classification SURVIVES the booking. "leg-inventory" is PR #136's section;
# "leg-adjudication" is this lane's continuation (the §115 scenario half,
# feat/leg-adjudication). Both book false absences the §115 search found —
# bucket (ii) — not the ledger's pre-existing successes (bucket (i)).
INVENTORY_MARKERS = ("leg-inventory", "leg-adjudication")


def booked_names(clone_map_path, packages_dir="packages"):
    """The leg rows of the CLONE-MAP, with the upstream names each row cites.

    Returns {"rows": [...]}, each row carrying its verdict, the fns it cites
    (`cited_fns` as (basename, fn) pairs, `bare_fns`), the files it cites, and
    the family-claim metadata (`family`, `range`, `mod_cites`) the grouping
    resolution needs.
    """
    cp = _load_count_parity()
    m = cp.measure(clone_map_path)
    port_names = port_test_names(packages_dir)
    landed = landed_test_names(packages_dir)
    rows = []
    for t in m["tables"]:
        if t["unit"] != "leg":
            continue
        for d in t.get("rows_detail", []):
            row = d["row"]
            cited_fns = set()
            for (f, fn) in _RS_FN_RE.findall(row):
                cited_fns.add((os.path.basename(f), fn))
            cells = cp.split_cells(row)
            # The THEIRS cell: the first cell that is not an index (`#`, `7`,
            # `41a`). A fn token in it is the ledger naming the upstream leg.
            theirs = ""
            for c in cells:
                if c.strip() == "#" or re.match(r"^\d{1,3}[a-z]?$", c.strip()):
                    continue
                theirs = c
                break
            bare = set()
            for tok in _BACKTICK_RE.findall(row):
                tok = tok.strip()
                if not _BARE_FN_RE.match(tok):
                    continue
                if tok in theirs or tok in port_names:
                    bare.add(tok)
            # `X.rs::Y` without backticks is still a citation; also a bare
            # snake_case token right after `::`.
            files = set()
            for f in _RS_FILE_RE.findall(row):
                files.add(os.path.basename(f))
            rng = _RANGE_RE.search(row)
            rows.append({
                "heading": t["heading"],
                "line": d["line"],
                "verdict": d["verdict"],
                # The inventory marker: a row added by the inventory lane's
                # booking section (the section heading names it —
                # INVENTORY_MARKERS). A landed fn booked by such a row is
                # bucket (ii) — the false absence the §115 search found —
                # while the same row pre-inventory would be bucket (i). The
                # marker is the difference the bucket table reports, and it is
                # why the classification survives the booking: the rows move
                # fns from ii to i only in name.
                "inventory": any(m in t["heading"] for m in INVENTORY_MARKERS),
                "row": row,
                "cited_fns": cited_fns,
                "bare_fns": bare,
                "theirs_cell": theirs,
                "cited_files": files,
                "family": bool(files) and not cited_fns and not bare
                          and _FAMILY_RE.search(row) is not None,
                "range": (int(rng.group(1)),
                          int(rng.group(2)) if rng.group(2) else None)
                          if rng else None,
                "mod_cites": set(_MOD_CITE_RE.findall(row)),
            })
    return {"rows": rows, "landed": landed}


# --------------------------------------------------------------------------
# The join
# --------------------------------------------------------------------------

def _resolves_to(row, target_file, files):
    """True when a family row's file citation resolves to `target_file`.

    A unique basename resolves to its one file. A COLLIDING basename (two
    upstream files named X.rs) resolves only through the row's own metadata:
    the cited line range must fit the file, and a cited `mod NAME` must open
    inside that range. Otherwise the row is ambiguous and books nothing.
    """
    basename = os.path.basename(target_file)
    candidates = [f for f in files if os.path.basename(f) == basename]
    if len(candidates) <= 1:
        return target_file in candidates
    if not row["range"]:
        return False
    start, end = row["range"]
    end = end or start
    resolved = []
    for cand in candidates:
        info = files.get(cand, {})
        if info.get("lines", 0) < end:
            continue
        opens = [ln for (ln, n) in info.get("mod_opens", [])
                 if start - 2 <= ln <= end + 2
                 and (not row["mod_cites"] or n in row["mod_cites"])]
        if opens:
            resolved.append(cand)
    if len(resolved) == 1:
        return resolved[0] == target_file
    return False  # nothing resolves, or two collide: the row is ambiguous


def join(up, booked):
    """Match every declared upstream fn against the booked leg rows.

    A declared fn is booked when some leg row names it. Match kinds, strongest
    first; a fn takes the strongest kind any row gives it:
      qualified — a `path.rs::fn` row whose file basename equals the fn's;
      bare      — a row that backticks the fn name alone;
      fn-only   — a `path.rs::fn` row whose file basename DIFFERS (the row
                  cites the fn under another module's path — common when the
                  port re-homes a test, and still a citation of the fn);
      grouping  — the row is a FAMILY row (cites the fn's file, names no fn,
                  claims the family with a count or `mod tests`), and the
                  citation resolves to the fn's file (_resolves_to).
    """
    files = up.get("files", {})
    # The guard on a FAMILY booking: a row claiming a file's tests are
    # "ported by name" books only the fns whose names the port ACTUALLY
    # carries (and not as a skip stub). A family claim over-booking a file
    # the port only partially carries is the failure mode the §115 rule
    # exists to prevent.
    landed = booked.get("landed", set())
    # index booked rows by fn name
    by_fn_name = {}
    by_file = {}
    for r in booked["rows"]:
        for (_f, fn) in r["cited_fns"]:
            by_fn_name.setdefault(fn, []).append((r, _f))
        for fn in r["bare_fns"]:
            by_fn_name.setdefault(fn, []).append((r, None))
        if r["family"]:
            for f in r["cited_files"]:
                by_file.setdefault(f, []).append(r)

    results = []
    kind_counts = {"qualified": 0, "fn-only": 0, "bare": 0, "grouping": 0}
    for f in up["fns"]:
        basename = os.path.basename(f["file"])
        best = None
        for (r, cited_file) in by_fn_name.get(f["fn"], []):
            if cited_file == basename:
                best = ("qualified", r)
                break
            if best is None:
                best = ("bare" if cited_file is None else "fn-only", r)
                if best[0] == "bare":
                    break
        if best is None:
            for r in by_file.get(basename, []):
                if f["fn"] in landed and _resolves_to(r, f["file"], files):
                    best = ("grouping", r)
                    break
        if best:
            kind, r = best
            kind_counts[kind] += 1
            results.append({**f, "booked": True, "match_kind": kind,
                            "row_heading": r["heading"], "row_line": r["line"],
                            "row_verdict": r["verdict"],
                            "row_inventory": r.get("inventory", False)})
        else:
            results.append({**f, "booked": False, "match_kind": None})
    return {"joined": results, "match_kinds": kind_counts}


# --------------------------------------------------------------------------
# Reporting
# --------------------------------------------------------------------------

CRATES = ("changelog-release-notes", "client", "common", "common-wasm",
          "core-history", "macros", "protos", "sdk", "sdk-core",
          "sdk-core-c-bridge", "streams", "workflow")


# --------------------------------------------------------------------------
# The five buckets — the RULES, cited. (i) is the join's verdict; (ii) is the
# §115 name search; (iii) and (iv) are MODULE rules, each with a reason; (v)
# is the residue. A bucket is assigned once, in this order, so the five counts
# close: declared = i + ii + iii + iv + v.
# --------------------------------------------------------------------------

# (iii) whole crates that are Rust-internal machinery with no SDK-runtime
# analogue. The reason is the point, not the count.
INAPPLICABLE_CRATES = {
    "changelog-release-notes":
        "the release tooling (prepare/publish/release bins + changelog tests) "
        "— no SDK-runtime analogue in a port",
    "sdk-core-c-bridge":
        "the c-bridge — Blood has no C ABI layer to bridge",
    "core-history":
        "the `core-history fingerprint` TOOL crate (publish = false) — dev "
        "tooling, not the runtime; the port's history comparator covers the "
        "round-trip observable, not the fingerprint CLI",
    "macros":
        "proc-macro / attribute expansion — Blood has NO attributes (the "
        "language-forced divergence already logged in CLONE-MAP)",
}
# (iii) file-level rules inside otherwise-applicable crates.
INAPPLICABLE_FILES = (
    (re.compile(r"wasm_workflow_tests\.rs$"),
     "wasm-only glue — the cargo-component runtime's own workflow tests; "
     "the port has no component model (CLONE-MAP: wasm deferred)"),
    (re.compile(r"(activities|fsm|workflows)_procmacro\.rs$"),
     "proc-macro build tests — macro expansion, no Blood analogue"),
    (re.compile(r"tests/main\.rs$"),
     "the integ harness entry — its only fn (`lang_bridge_example`) is "
     "`#[ignore]`d and is, in their comment, a compile-time check, not a leg"),
)
# (iv) feature-gated / harness variants of ONE booked behavior: a faithful
# one-row-per-behavior ledger collapses each to the row it duplicates.
DUPLICATE_FILES = (
    (re.compile(r"cloud_tests\.rs$"),
     "the cloud harness — 5 of the 7 legs re-run the shared_tests bodies of "
     "booked integ legs against a cloud server; the other 2 are the cloud "
     "client's TLS/gzip defaults (the TLS surface has a booked row, Lane 5)"),
    (re.compile(r"heavy_tests(/|\.rs)"),
     "the load/fuzz harness — slow variants of booked behaviors (the "
     "paginator, the autoscaler, LA eviction)"),
    (re.compile(r"manual_tests\.rs$"),
     "the manual perf runner (their header: 'expensive and meant to be run "
     "manually')"),
    (re.compile(r"global_metric_tests\.rs$"),
     "the global-metric capture harness (telemetry_init_global + a "
     "tracing-subscriber capture)"),
)

# §115 adjudications that OVERRIDE the name search: a fn whose name the port
# carries, but whose scenario the port test of that name belongs to ANOTHER
# upstream file. Each entry is a scenario ruling, not a rule.
FALSE_NAME_HITS = {
    ("crates/common-wasm/src/workflow_execution.rs",
     "setters_update_raw_proto"):
        "§115 ruling: the port's only `setters_update_raw_proto` test is in "
        "retry_policy_tests.blood and exercises RetryPolicy's setters; "
        "WorkflowExecution has no port test of its own",
}


def bucket_of(f, landed_names):
    """The five-bucket classification of one declared fn -> (bucket, reason).

    The order is the argument, and it is cited per fn:
      (v*)  a §115 RULING overrides everything below — a false name hit is
            unlanded whatever a row or the name set says;
      (i)   a counted row with a landed verdict (matched/different) names it;
      (ii)  THIS inventory booked it (the row carries the leg-inventory marker)
            — the false absence the search found; or the port carries a test of
            the name and no pre-inventory row did (§115 search);
      (v*)  a row booked it but the verdict is deferred/unclassified — booked,
            not landed; the row names the blocker;
      (iii)/(iv) the module rules;
      (v)   what is left: genuinely unlanded.
    A bucket is assigned once, so declared = i + ii + iii + iv + v closes.
    """
    ruling = FALSE_NAME_HITS.get((f["file"], f["fn"]))
    if ruling:
        return "v", ruling
    if f["booked"]:
        verdict = f["row_verdict"]
        if verdict in ("matched", "different"):
            if f.get("row_inventory"):
                return "ii", ("booked by THIS inventory — a landed leg the "
                              "ledger had missed (%s)" % f["match_kind"])
            return "i", "a counted row names it (%s)" % f["match_kind"]
        return ("v", "booked as %s — unlanded, the row names the blocker"
                % verdict)
    if f["fn"] in landed_names:
        return "ii", "the port carries a test of this name (§115 search)"
    reason = INAPPLICABLE_CRATES.get(f["crate"])
    if reason:
        return "iii", reason
    for pat, why in INAPPLICABLE_FILES:
        if pat.search(f["file"]):
            return "iii", why
    for pat, why in DUPLICATE_FILES:
        if pat.search(f["file"]):
            return "iv", why
    return "v", "no port test of this name; not a machinery or gated module"


def buckets(joined, landed_names):
    """Aggregate bucket_of over every declared fn: global + per-crate."""
    per = collections.OrderedDict()
    for crate in CRATES:
        per[crate] = collections.Counter()
    reasons = collections.OrderedDict()
    total = collections.Counter()
    for f in joined:
        b, why = bucket_of(f, landed_names)
        per.setdefault(f["crate"], collections.Counter())[b] += 1
        total[b] += 1
        reasons.setdefault(b, collections.OrderedDict())
        r = reasons[b].setdefault(why, collections.Counter())
        r[f["crate"]] += 1
    return {"per_crate": per, "total": total, "reasons": reasons}


def per_crate(joined, derivation, booked):
    out = []
    for crate in sorted({f["crate"] for f in joined} | set(CRATES)):
        rows = [f for f in joined if f["crate"] == crate]
        if not rows and crate not in CRATES:
            continue
        declared = len(rows)
        b = sum(1 for f in rows if f["booked"])
        out.append({"crate": crate, "declared": declared, "booked": b,
                    "unmatched": declared - b,
                    "rstest_families": sum(1 for f in rows
                                           if f["kind"].startswith("rstest")),
                    "rstest_cases": sum(f.get("cases", 0) for f in rows)})
    return out


_STOP_WORDS = {"the", "a", "an", "its", "is", "are", "to", "of", "and",
               "with", "for", "on", "in", "when", "that", "it", "as", "at",
               "by", "from", "into", "only", "not", "all", "one", "two"}


def _word_set(s):
    return set(w for w in re.split(r"[^a-z0-9]+", s.lower())
               if len(w) > 2 and w not in _STOP_WORDS)


def _best_overlap(fn_name, port_words):
    """The best word-overlap of `fn_name` against the port's test names.

    overlap = |words(fn) ∩ words(candidate)| / |words(fn)| — the fraction of
    the UPSTREAM fn's own words the candidate carries. Ties resolve to the
    first candidate in sorted order, so the ruler is deterministic.
    """
    fw = _word_set(fn_name)
    best, best_name = 0.0, None
    if fw:
        for name, pw in port_words:
            if not pw:
                continue
            ov = len(fw & pw) / len(fw)
            if ov > best:
                best, best_name = ov, name
    return best, best_name


# The candidate bands. The band boundaries are INCLUSIVE on the lower edge
# (an overlap of exactly 0.70 is in the top band, 0.50 in the strong band,
# 0.34 in the weak band) — the self-test pins each boundary.
BANDS = (("ge_70pct", 0.70),
         ("50_to_70pct", 0.50),
         ("34_to_50pct", 0.34),
         ("lt_34pct", 0.0))


def _band_of(overlap):
    for name, floor in BANDS:
        if overlap >= floor:
            return name
    return "lt_34pct"


BAND_LABELS = {
    "ge_70pct": ">=70% — the TOP band: adjudicated first (feat/leg-adjudication)",
    "50_to_70pct": "50-70% — strong candidates (the port may carry the scenario "
                   "under a renamed test)",
    "34_to_50pct": "34-50% — weak candidates",
    "lt_34pct": "<34% — likely genuinely unlanded",
}


def scenario_candidates(joined, landed_names):
    """EVERY bucket-(v) fn with its best word-overlap candidate, descending.

    The name rule is the MECHANICAL half of the §115 search; this is its
    ESTIMATE half, fn by fn: for every (v) fn, the port test name carrying
    the highest word-overlap with it. An estimate, cited as such — never a
    booking; the adjudication (read both test bodies, rule) is what books.
    Sorted by overlap DESCENDING, ties by crate/file/fn, so "the top N" is
    deterministic.
    """
    port_words = [(n, _word_set(n)) for n in sorted(landed_names)]
    out = []
    for f in joined:
        b, _ = bucket_of(f, landed_names)
        if b != "v":
            continue
        best, best_name = _best_overlap(f["fn"], port_words)
        out.append({"crate": f["crate"], "file": f["file"], "fn": f["fn"],
                    "kind": f["kind"], "overlap": round(best, 4),
                    "candidate": best_name})
    out.sort(key=lambda c: (-c["overlap"], c["crate"], c["file"], c["fn"]))
    bands = collections.Counter()
    for c in out:
        bands[_band_of(c["overlap"])] += 1
    return {"bands": {name: bands.get(name, 0) for (name, _) in BANDS},
            "list": out}


def scenario_residual_from(sc):
    """The aggregate over a precomputed `scenario_candidates` result."""
    counts = collections.Counter(sc["bands"])
    examples = [{"fn": c["fn"], "overlap": round(c["overlap"], 2),
                 "candidate": c["candidate"]}
                for c in sc["list"] if c["overlap"] >= 0.5][:8]
    return {"v_total": len(sc["list"]),
            "fuzzy_ge_50pct": (counts["ge_70pct"]
                               + counts["50_to_70pct"]),
            "fuzzy_ge_70pct": counts["ge_70pct"],
            "fuzzy_50_to_70pct": counts["50_to_70pct"],
            "fuzzy_34_to_50pct": counts["34_to_50pct"],
            "fuzzy_lt_34pct": counts["lt_34pct"],
            "strong_examples": examples}


def scenario_residual(joined, landed_names):
    """How much of the (v) residue the §115 scenario search may still cover.

    The per-fn estimates live in `scenario_candidates` (one ruler, so the
    counts and the list can never disagree — §11.11); this aggregates them.
    """
    return scenario_residual_from(scenario_candidates(joined, landed_names))


def canonical_block(percrate, derivation, match_kinds, buck, residual):
    """The one block docs/LEG-INVENTORY.md must carry verbatim."""
    lines = []
    lines.append("```")
    lines.append("leg-inventory derivation (python3 tools/leg-inventory.py):")
    attrs = (derivation["test_attrs"] + derivation["tokio_attrs"]
             + derivation["rstest_attrs"])
    lines.append("  upstream attribute lines: %d #[test] + %d #[tokio::test] "
                 "+ %d rstest = %d; minus %d dual-attributed fns (rstest AND "
                 "tokio, one test) = %d declared test fns" % (
                     derivation["test_attrs"], derivation["tokio_attrs"],
                     derivation["rstest_attrs"], attrs,
                     derivation["dual_attributed_fns"],
                     derivation["declared_test_fns"]))
    lines.append("  rstest cases under those families: %d (reported, not "
                 "denominated — a family is one behavior)"
                 % derivation["rstest_cases"])
    lines.append("  booked leg rows: %d (count-parity leg unit, inclusive)"
                 % sum(1 for r in BOOKED_ROWS_CACHE))
    lines.append("")
    lines.append("| crate | declared | booked | unmatched | rstest families |")
    lines.append("|---|---:|---:|---:|---:|")
    for r in percrate:
        lines.append("| %s | %d | %d | %d | %d |" % (
            r["crate"], r["declared"], r["booked"], r["unmatched"],
            r["rstest_families"]))
    lines.append("")
    lines.append("match kinds of the booked: %d qualified · %d fn-only · "
                 "%d bare · %d grouping" % (
                     match_kinds["qualified"], match_kinds["fn-only"],
                     match_kinds["bare"], match_kinds["grouping"]))
    lines.append("")
    lines.append("five buckets — declared = i + ii + iii + iv + v:")
    lines.append("  i   booked-and-landed (a matched/different row names it)")
    lines.append("  ii  landed-but-unbooked — THIS inventory's bookings: the")
    lines.append("      false absences the §115 search found (%.1f%% of the "
                  "pre-inventory residue)" % (
                      100.0 * buck["total"]["ii"]
                      / max(1, sum(r["unmatched"] for r in percrate)
                            + buck["total"]["ii"])))
    lines.append("  iii inapplicable to a Blood port (module rule, reasoned)")
    lines.append("  iv  duplicate/gated (secondary-harness variants)")
    lines.append("  v   genuinely unlanded (incl. the booked-as-deferred)")
    lines.append("")
    lines.append("| crate | declared | i booked | ii false-abs. | iii inapplic. | "
                 "iv dup/gated | v unlanded | closes |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|:--:|")
    order = ["i", "ii", "iii", "iv", "v"]
    tdecl = [0] * 6
    for r in percrate:
        c = r["crate"]
        pc = buck["per_crate"][c]
        vals = [pc.get(k, 0) for k in order]
        s = sum(vals)
        closes = "yes" if s == r["declared"] else "NO (%+d)" % (s - r["declared"])
        lines.append("| %s | %d | %d | %d | %d | %d | %d | %s |" % (
            c, r["declared"], vals[0], vals[1], vals[2], vals[3], vals[4],
            closes))
        for j, k in enumerate(order):
            tdecl[j + 1] += vals[j]
        tdecl[0] += r["declared"]
    ts = sum(tdecl[1:])
    tcloses = "yes" if ts == tdecl[0] else "NO (%+d)" % (ts - tdecl[0])
    lines.append("| **total** | **%d** | **%d** | **%d** | **%d** | **%d** | "
                 "**%d** | %s |" % (
                     tdecl[0], tdecl[1], tdecl[2], tdecl[3], tdecl[4],
                     tdecl[5], tcloses))
    lines.append("")
    lines.append("the (v) residue is an ESTIMATE-bound, banded by best "
                 "word-overlap against the port's test names:")
    lines.append("  >=70%% TOP band: %d · 50-70%% strong: %d · 34-50%% weak: %d "
                 "· <34%%: %d" % (
                     residual["fuzzy_ge_70pct"], residual["fuzzy_50_to_70pct"],
                     residual["fuzzy_34_to_50pct"], residual["fuzzy_lt_34pct"]))
    lines.append("  (%d of %d carry a >=50%% candidate — the scenario half "
                 "of §115, adjudicated top-band-first)" % (
                     residual["fuzzy_ge_50pct"], residual["v_total"]))
    lines.append("```")
    return "\n".join(lines)


BOOKED_ROWS_CACHE = []


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--upstream", default=os.path.expanduser("~/Projects/sdk-rust"))
    ap.add_argument("--clone-map", default="docs/CLONE-MAP.md")
    ap.add_argument("--packages",
                    default=os.path.join(os.path.dirname(HERE), "packages"),
                    help="the port's packages tree (the §115 name check)")
    ap.add_argument("--inventory-doc", default="docs/LEG-INVENTORY.md")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--unmatched", action="store_true")
    ap.add_argument("--buckets", action="store_true",
                    help="the five-bucket classification, per crate")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--candidates", nargs="?", const=-1, type=int, default=None,
                    metavar="N",
                    help="the (v) residue's scenario candidates, descending; "
                         "N caps the listing (-1 = all)")
    args = ap.parse_args(argv)

    up = extract_upstream(args.upstream)
    booked = booked_names(args.clone_map, args.packages)
    joined = join(up, booked)
    percrate = per_crate(joined["joined"], up["derivation"], booked)
    landed = landed_test_names(args.packages)
    buck = buckets(joined["joined"], landed)
    # ONE ruler: the per-fn candidate list, from which the residual aggregate
    # is derived (§11.11 — the counts and the list can never disagree).
    sc = scenario_candidates(joined["joined"], landed)
    residual = scenario_residual_from(sc)
    BOOKED_ROWS_CACHE[:] = booked["rows"]

    if args.json:
        print(json.dumps({
            "upstream": args.upstream,
            "clone_map": args.clone_map,
            "derivation": up["derivation"],
            "booked_leg_rows": len(booked["rows"]),
            "match_kinds": joined["match_kinds"],
            "per_crate": percrate,
            "buckets": {
                "total": dict(buck["total"]),
                "per_crate": {c: dict(buck["per_crate"][c])
                              for c in buck["per_crate"]},
                "reasons": {b: {w: dict(cc) for w, cc in rs.items()}
                            for b, rs in buck["reasons"].items()},
            },
            "scenario_residual": residual,
            "scenario_candidates": {"bands": sc["bands"], "list": sc["list"]},
        }, indent=2))
        return 0

    if args.check:
        return check_doc(args.inventory_doc, canonical_block(
            percrate, up["derivation"], joined["match_kinds"], buck,
            residual))

    if args.self_test:
        return self_test(args, up, booked, joined, percrate)

    print(canonical_block(percrate, up["derivation"], joined["match_kinds"],
                          buck, residual))
    print()
    if args.buckets:
        print_bucket_reasons(buck)
    if args.unmatched:
        print_unmatched(joined["joined"])
    if args.candidates is not None:
        print_candidates(sc, args.candidates)
    return 0


def print_candidates(sc, cap):
    """The (v) residue's scenario candidates, descending, banded.

    `cap` is the max number of rows to print (-1 = all). The bands are the
    ruler's own; the list is sorted overlap-descending so "the top N" is the
    adjudication queue the feat/leg-adjudication slice works in order.
    """
    print("scenario candidates — the (v) residue's %d fns, best "
          "word-overlap first:" % len(sc["list"]))
    for name, _ in BANDS:
        print("  %-14s %4d   %s" % (name, sc["bands"].get(name, 0),
                                    BAND_LABELS[name]))
    print()
    rows = sc["list"] if cap < 0 else sc["list"][:cap]
    print("%6s  %-58s  %s" % ("overlap", "the (v) fn", "best port candidate"))
    for c in rows:
        print("%6.2f  %s/%s::%s  ->  %s" % (
            c["overlap"], c["crate"], os.path.basename(c["file"]), c["fn"],
            c["candidate"] or "(none)"))
    if cap >= 0 and cap < len(sc["list"]):
        print("  … %d more (pass --candidates -1 for all)"
              % (len(sc["list"]) - cap))


def print_bucket_reasons(buck):
    for b in ("iii", "iv"):
        rs = buck["reasons"].get(b)
        if not rs:
            continue
        print("bucket (%s) reasons:" % b)
        for why, cc in rs.items():
            tot = sum(cc.values())
            print("  %3d  %s" % (tot, why))
            for crate, n in sorted(cc.items()):
                print("        %3d  %s" % (n, crate))
        print()


def print_unmatched(joined):
    by_file = {}
    for f in joined:
        if f["booked"]:
            continue
        by_file.setdefault((f["crate"], f["file"]), []).append(f)
    for (crate, file) in sorted(by_file):
        fs = by_file[(crate, file)]
        kinds = {}
        for f in fs:
            kinds[f["kind"]] = kinds.get(f["kind"], 0) + 1
        mods = sorted({f["module"] for f in fs})
        print("%s :: %s [mod: %s] — %d unmatched (%s)" % (
            crate, file, ", ".join(mods), len(fs),
            ", ".join("%s=%d" % kv for kv in sorted(kinds.items()))))
        for f in sorted(fs, key=lambda x: x["fn"]):
            print("  %s%s  [%s]" % (f["fn"],
                                    (" (%d cases)" % f["cases"]) if f["cases"] else "",
                                    f["kind"]))


def check_doc(path, block):
    try:
        with open(path) as fh:
            doc = fh.read()
    except OSError as exc:
        print("leg-inventory: cannot read %s: %s" % (path, exc), file=sys.stderr)
        return 2
    if block not in doc:
        print("leg-inventory: %s does not carry the canonical block" % path,
              file=sys.stderr)
        print("::error title=docs/LEG-INVENTORY.md is stale::"
              "Re-run 'tools/leg-inventory.py' and paste the block.",
              file=sys.stderr)
        return 1
    print("leg-inventory: %s carries the canonical block" % path)
    return 0


def self_test(args, up, booked, joined, percrate):
    """Prove the join has teeth — and the extractor counts rstest families.

    Standard convention (tools/status.sh --self-test, count-parity.py
    --self-test): a scratch ledger where a BOOKED NAME IS RENAMED must go RED.
    The join must be able to fail, or it measures nothing.
    """
    import shutil
    import tempfile

    fail = 0

    def expect(cond, msg):
        nonlocal fail
        if cond:
            print("self-test: " + msg)
        else:
            print("self-test: FAILED — " + msg)
            fail = 1

    # (1) The extractor, on a scratch tree whose answers are known.
    tmp = tempfile.mkdtemp(prefix="leg-inventory-selftest.")
    try:
        root = os.path.join(tmp, "sdk")
        os.makedirs(os.path.join(root, "crates", "demo", "src"))
        with open(os.path.join(root, "crates", "demo", "src", "lib.rs"), "w") as fh:
            fh.write('''
pub fn not_a_test() {}

#[cfg(test)]
mod tests {
    #[test]
    fn plain_test() {
        assert!(true);
    }

    #[tokio::test]
    async fn async_test() {
        assert!(true);
    }

    #[rstest]
    #[case::a(1)]
    #[case::b(2)]
    #[case::c(3)]
    fn rstest_family(#[case] x: u32) {
        assert!(x > 0);
    }

    #[rstest]
    #[case::x(1)]
    #[tokio::test]
    async fn dual_family(#[case] x: u32) {
        assert!(x > 0);
    }

    #[test]
    fn quoted_brace_in_string() {
        let s = "{ not a mod open";
        assert!(s.len() > 0);
    }
}
''')
        su = extract_upstream(root)
        names = sorted(f["fn"] for f in su["fns"])
        expect(names == ["async_test", "dual_family", "plain_test",
                         "quoted_brace_in_string", "rstest_family"],
               "the extractor finds exactly the 5 test fns of a scratch tree "
               "(got %s)" % names)
        fam = [f for f in su["fns"] if f["fn"] == "rstest_family"][0]
        expect(fam["kind"] == "rstest" and fam["cases"] == 3,
               "an rstest family is ONE declared fn carrying %d cases, not %d fns"
               % (fam["cases"], fam["cases"]))
        dual = [f for f in su["fns"] if f["fn"] == "dual_family"][0]
        expect(dual["kind"] == "rstest+tokio" and dual["cases"] == 1,
               "a dual #[rstest] + #[tokio::test] fn is ONE test, kind %r"
               % dual["kind"])
        expect(su["derivation"]["dual_attributed_fns"] == 1
               and su["derivation"]["declared_test_fns"] == 5,
               "the derivation dedupes dual-attributed fns (5, not 6)")
        expect(su["derivation"]["rstest_attrs"] == 2
               and su["derivation"]["rstest_cases"] == 4,
               "the derivation separates families from cases (2 families, "
               "4 cases: 3 + 1)")
        mod_test = [f for f in su["fns"] if f["fn"] == "plain_test"][0]
        expect(mod_test["module"] == "tests",
               "the module path of a test inside `mod tests` is `tests` "
               "(got %r)" % mod_test["module"])

        # (2) The join can fail: a scratch ledger where a booked name is
        # renamed must lose exactly that booking.
        scratch = os.path.join(tmp, "CLONE-MAP.md")
        shutil.copy(args.clone_map, scratch)
        with open(scratch) as fh:
            doc = fh.read()
        # Find a declared fn that the real ledger books via a NAME citation
        # (`path.rs::fn` or a bare backtick), whose file has NO grouping row
        # (a grouping row would re-book it by file after the rename), and whose
        # fn name occurs exactly once in the whole ledger. Renaming that one
        # occurrence must then turn the fn UNMATCHED.
        grouping_files = set()
        for r in booked["rows"]:
            if r["family"]:
                grouping_files |= r["cited_files"]
        name_kinds = ("qualified", "bare", "fn-only")
        target = None
        for f in joined["joined"]:
            if not f["booked"] or f["match_kind"] not in name_kinds:
                continue
            base = os.path.basename(f["file"])
            if base in grouping_files:
                continue
            if doc.count(f["fn"]) != 1:
                continue
            target = f
            break
        expect(target is not None,
               "the self-test found a booked fn with a single, non-grouped "
               "citation in the ledger")
        if target:
            broken = doc.replace(target["fn"], target["fn"] + "_renamed", 1)
            expect(broken != doc, "the rename actually changed the ledger")
            with open(scratch, "w") as fh:
                fh.write(broken)
            booked2 = booked_names(scratch)
            joined2 = join(up, booked2)
            t2 = [f for f in joined2["joined"]
                  if f["file"] == target["file"] and f["fn"] == target["fn"]][0]
            expect(not t2["booked"],
                   "renaming a booked name in the ledger turns that fn "
                   "UNMATCHED — the join can fail")
            b1 = sum(1 for f in joined["joined"] if f["booked"])
            b2 = sum(1 for f in joined2["joined"] if f["booked"])
            expect(b2 == b1 - 1,
                   "the rename moves booked by exactly one (%d -> %d)" % (b1, b2))
            # And the untouched ledger still passes.
            j0 = join(up, booked)
            expect(sum(1 for f in j0["joined"] if f["booked"]) == b1,
                   "the untouched ledger reproduces the same booking")

        # (3) The stub exclusion: a skip-only test is a booking placeholder,
        # not a landing — the name is indexed, the landing is not.
        pk = os.path.join(tmp, "packages")
        os.makedirs(pk)
        with open(os.path.join(pk, "stub_tests.blood"), "w") as fh:
            fh.write('''
test "stub_only" {
    provide { std.sys.Host } {
        std.test.skip("deferred — no assertion, only a blocker")
    }
}

test "real_one" {
    assert 1u64 == 1u64
}
''')
        alln = port_test_names(pk)
        landedn = landed_test_names(pk)
        expect("stub_only" in alln,
               "the stub's NAME is indexed (the booking rule sees it)")
        expect("stub_only" not in landedn,
               "a skip-only test is not a landing (the stub is excluded)")
        expect("real_one" in landedn,
               "a test that asserts is a landing")

        # (4) The family-booking guard: a family row books ONLY the fns whose
        # names the port actually carries — a partial file is not booked whole.
        mini = {"rows": [{
            "heading": "self-test", "line": 0, "verdict": "matched",
            "inventory": False, "row": "",
            "cited_fns": set(), "bare_fns": set(), "theirs_cell": "",
            "cited_files": {"lib.rs"}, "family": True, "range": None,
            "mod_cites": set(),
        }], "landed": {"plain_test", "async_test"}}
        jm = join(su, mini)
        booked_mini = sorted(f["fn"] for f in jm["joined"] if f["booked"])
        expect(booked_mini == ["async_test", "plain_test"],
               "a family row books only the port-carried fns of its file "
               "(got %s)" % booked_mini)
        expect(all(f["match_kind"] == "grouping"
                   for f in jm["joined"] if f["booked"]),
               "the guarded booking is a grouping kind")

        # (5) A §115 ruling overrides the name search: a false name hit is
        # ruled (v), never booked (ii), however the name matches.
        fh_hit = {"booked": False, "match_kind": None, "row_verdict": None,
                  "crate": "common-wasm",
                  "file": "crates/common-wasm/src/workflow_execution.rs",
                  "fn": "setters_update_raw_proto"}
        b_hit, why_hit = bucket_of(fh_hit, {"setters_update_raw_proto"})
        expect(b_hit == "v" and "retry_policy" in why_hit,
               "a false name hit is ruled (v), not booked (ii)")

        # (6) The candidate banding: the boundaries are INCLUSIVE (0.70 is the
        # top band, 0.50 the strong band), the list is overlap-descending, and
        # the ruler CAN fail — dropping the port's best candidate moves fns
        # down a band.
        def _mk_v(fn):
            return {"crate": "demo", "file": "crates/demo/src/x.rs", "fn": fn,
                    "kind": "test", "booked": False, "match_kind": None,
                    "row_verdict": None, "row_inventory": False}

        def _w(*ns):
            return " ".join("w%02d" % n for n in ns)

        p8 = _w(1, 2, 3, 4, 5, 6, 7, 8)
        p6 = _w(1, 2, 3, 4, 5, 6)
        p5 = _w(1, 2, 3, 4, 5)
        p4 = _w(1, 2, 3, 4)
        p3 = _w(1, 2, 3)
        landed6 = {p8, p6, p5, p4, p3, "solo"}
        fn_a = _w(1, 2, 3, 4, 5, 6, 7, 8, 9, 10)               # 8/10 -> top
        fn_f = _w(1, 2, 3, 4, 5, 6, 7) + " x01 x02 x03"        # 7/10 -> top
        fn_b = _w(1, 2, 3, 4, 5, 6) + " y01 y02 y03 y04"       # 6/10
        fn_c = _w(1, 2, 3, 4, 5) + " z01 z02 z03 z04 z05"      # 5/10 -> strong
        fn_d = _w(1, 2, 3, 4) + " u01 u02 u03 u04 u05 u06"     # 4/10
        fn_e = _w(1, 2, 3) + " v01 v02 v03 v04 v05 v06 v07"    # 3/10
        six = [_mk_v(f) for f in (fn_a, fn_f, fn_b, fn_c, fn_d, fn_e)]
        sc6 = scenario_candidates(six, landed6)
        expect(sc6["bands"] == {"ge_70pct": 2, "50_to_70pct": 2,
                                "34_to_50pct": 1, "lt_34pct": 1},
               "the banding puts an overlap of exactly 0.70 in the TOP band "
               "and 0.50 in the strong band (got %s)" % sc6["bands"])
        expect(sc6["list"][0]["fn"] == fn_a
               and sc6["list"][0]["overlap"] == 0.8
               and sc6["list"][0]["candidate"] == p8,
               "the candidate list is overlap-descending and names the best "
               "candidate (got %s)" % sc6["list"][0])
        sc6b = scenario_candidates(six, landed6 - {p8})
        expect(sc6b["bands"]["ge_70pct"] == 0
               and sc6b["bands"]["50_to_70pct"] == 4,
               "dropping the port's best candidate moves fns DOWN a band — "
               "the ruler can fail (got %s)" % sc6b["bands"])

        # (7) The inventory marker covers the leg-adjudication sections too:
        # the scenario half's bookings stay bucket (ii), like #136's.
        marker_path = os.path.join(tmp, "CLONE-MAP-marker.md")
        with open(args.clone_map) as fh:
            base_doc = fh.read()
        base_doc += '''
## Parity — the leg-adjudication bookings (self-test)

| their leg | ours | status |
|---|---|---|
| `crates/demo/src/x.rs::plain_test` | `packages/demo/demo_tests.blood` | matched — BY NAME |
'''
        with open(marker_path, "w") as fh:
            fh.write(base_doc)
        hit_m = [r for r in booked_names(marker_path, args.packages)["rows"]
                 if any(fn == "plain_test" for (_f, fn) in r["cited_fns"])]
        expect(len(hit_m) == 1 and hit_m[0]["inventory"],
               "a leg-adjudication heading carries the inventory marker — "
               "its bookings survive as bucket (ii)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if fail:
        print("self-test: failed — the join does not have teeth", file=sys.stderr)
        return 1
    print("self-test: the join rejects a renamed booking; the extractor counts "
          "rstest families as families; a skip stub is not a landing; a "
          "family row books only port-carried fns; a §115 ruling overrides "
          "the name search; the candidate banding is inclusive, descending, "
          "and can fail; the leg-adjudication sections carry the inventory "
          "marker")
    return 0


if __name__ == "__main__":
    sys.exit(main())
