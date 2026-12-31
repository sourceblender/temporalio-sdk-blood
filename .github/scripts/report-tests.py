#!/usr/bin/env python3
"""Render `blood test --format=json` as a readable CI log plus GitHub annotations.

`blood test --format=json` prints one JSON object on stdout:

    {"choices": [{"name", "path", "cached", "refusal", "observation":
                  {"stop": "Complete"|"Failed"|"Skipped", "detail", "rerun", ...}}],
     "refusals": [{"name", "why"}], "picked", "passed", "failed", "skipped", "refused",
     "ok", "exit_code", ...}

`blood test` itself already fails the step on a red run; this script exists so the log stays
readable when the raw output is JSON, and so every *marked skip* becomes a `::warning`
annotation on the file that declares it (the envelope-blocker skip, the live tests that need a
dev server, ...). A skip that nobody notices is a hole in the coverage the job claims to have.

Usage:
    blood test --format=json > "$RUNNER_TEMP/blood-test.json" || status=$?
    python3 .github/scripts/report-tests.py "$RUNNER_TEMP/blood-test.json" --annotate

Flags:
    --annotate          emit ::warning / ::error workflow commands (GitHub Actions only)
    --max-detail-lines  truncate per-test detail blocks (default 60)
"""

import argparse
import json
import os
import sys


def esc_data(value: str) -> str:
    """Escape a workflow-command message."""
    return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def esc_prop(value: str) -> str:
    """Escape a workflow-command property value."""
    return esc_data(value).replace(":", "%3A").replace(",", "%2C")


def annotate(kind: str, title: str, message: str, path: str = "", line: int = 0) -> None:
    props = []
    if path:
        props.append("file=%s" % esc_prop(path))
    if line:
        props.append("line=%d" % line)
    props.append("title=%s" % esc_prop(title))
    print("::%s %s::%s" % (kind, ",".join(props), esc_data(message)))


def find_test_line(path: str, qualified_name: str) -> int:
    """Line of `test "<name>"` in `path`, or 0 when it cannot be located.

    The runner reports `<namespace>.<test name>`; the declaration is `test "<test name>"`, so try
    the longest suffix first (namespaces are dotted, test names may contain dots too).
    """
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            text = handle.read()
    except OSError:
        return 0
    for index in range(len(qualified_name)):
        if index and qualified_name[index - 1] != ".":
            continue
        needle = 'test "%s"' % qualified_name[index:]
        at = text.find(needle)
        if at >= 0:
            return text.count("\n", 0, at) + 1
    return 0


def clip(value: str, max_lines: int) -> str:
    lines = value.rstrip("\n").split("\n")
    if len(lines) <= max_lines:
        return "\n".join(lines)
    kept = lines[:max_lines]
    kept.append("... (%d more line(s))" % (len(lines) - max_lines))
    return "\n".join(kept)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("json_path", help="file written by `blood test --format=json`")
    parser.add_argument("--annotate", action="store_true", help="emit GitHub annotations")
    parser.add_argument("--max-detail-lines", type=int, default=60)
    args = parser.parse_args()

    try:
        with open(args.json_path, encoding="utf-8", errors="replace") as handle:
            raw = handle.read()
    except OSError as exc:
        print("report-tests: cannot read %s (%s)" % (args.json_path, exc))
        return 0

    try:
        report = json.loads(raw)
    except json.JSONDecodeError:
        # A hard failure (bad target, toolchain error) can leave non-JSON output behind; show it
        # verbatim rather than pretending the run was clean.
        print("report-tests: %s is not JSON; raw output follows" % args.json_path)
        print(raw)
        return 0

    choices = report.get("choices") or []
    counts = {
        key: report.get(key, 0)
        for key in ("listed", "picked", "executed", "cached", "passed", "failed", "skipped", "refused")
    }
    print(
        "blood test: picked=%(picked)s passed=%(passed)s failed=%(failed)s "
        "skipped=%(skipped)s refused=%(refused)s cached=%(cached)s ok=%(ok)s exit=%(exit_code)s"
        % dict(counts, ok=report.get("ok"), exit_code=report.get("exit_code"))
    )

    skipped, failed, refused, passed = [], [], [], []
    for choice in choices:
        observation = choice.get("observation")
        if observation is None:
            if choice.get("refusal"):
                refused.append(choice)
            else:
                passed.append(choice)
            continue
        stop = observation.get("stop")
        if stop == "Skipped":
            skipped.append(choice)
        elif stop == "Complete":
            passed.append(choice)
        else:
            failed.append((choice, observation, stop))

    for choice, observation, stop in failed:
        name = choice.get("name", "<unnamed>")
        path = choice.get("path", "")
        detail = clip(observation.get("detail") or "", args.max_detail_lines)
        print("\nFAILED (%s) %s" % (stop, name))
        if path:
            print("  %s" % path)
        if detail:
            print("  " + detail.replace("\n", "\n  "))
        rerun = observation.get("rerun")
        if rerun:
            print("  rerun: %s" % rerun)
        if args.annotate:
            annotate(
                "error",
                "Test failed",
                "%s\n%s" % (name, detail or "(no detail)"),
                path,
                find_test_line(path, name) if path else 0,
            )

    for choice in refused:
        name = choice.get("name", "<unnamed>")
        path = choice.get("path", "")
        why = clip(choice.get("refusal") or "", args.max_detail_lines)
        print("\nREFUSED %s" % name)
        if path:
            print("  %s" % path)
        if why:
            print("  " + why.replace("\n", "\n  "))
        if args.annotate:
            annotate("error", "Test refused", "%s\n%s" % (name, why or "(no reason)"), path, 0)

    for refusal in report.get("refusals") or []:
        name = refusal.get("name", "<unnamed>")
        why = clip(refusal.get("why") or "", args.max_detail_lines)
        print("\nREFUSED %s\n  %s" % (name, why.replace("\n", "\n  ")))

    for choice in skipped:
        name = choice.get("name", "<unnamed>")
        path = choice.get("path", "")
        detail = (choice.get("observation") or {}).get("detail") or "(no reason given)"
        print("\nSKIPPED %s" % name)
        if path:
            print("  %s" % path)
        print("  " + clip(detail, args.max_detail_lines).replace("\n", "\n  "))
        if args.annotate:
            annotate(
                "warning",
                "Skipped test",
                "%s — %s" % (name, detail),
                path,
                find_test_line(path, name) if path else 0,
            )

    if skipped:
        print(
            "\n%d test(s) were skipped: the coverage this job reports is smaller than the test "
            "count suggests." % len(skipped)
        )
    if passed and not (failed or refused):
        print("\n%d test(s) passed." % len(passed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
