#!/usr/bin/env python3
"""tools/api-audit-count.py — the API-AUDIT coverage numbers, MEASURED.

WHY: docs/API-AUDIT.md's headline coverage was last recomputed at PR #85's
refresh (2027-01-01). Since then the envconfig (#72), registry (#70), proto
closure (#66), heartbeat (#68), TLS (#87) and ListWorkers lanes grew the public
surface, so the numbers were stale. A number nobody can re-run drifts — the
same lesson tools/count-parity.py teaches for the parity roll-up. This script
IS the source of truth for the API-AUDIT coverage figures.

THE METHOD (unchanged from PR #85's, so the two snapshots are comparable)
  * THEIRS: `rg` over `~/Projects/sdk-rust/crates/{client,common,common-wasm,
    sdk}/src/**/*.rs`, each file TRUNCATED at its first `#[cfg(test)]` module so
    test-only items are excluded. Counts are `pub struct|enum|trait|type|union`,
    `pub fn` (incl. `async`/`const`), `pub const|static`.
  * OURS: `blood map --sig` (blood 0.0.28) — the authoritative public namespace
    surface. `blood map` reports the generated `packages/protos/gen/` tree
    under no `temporalio.protos.*` type (it is 0), so the protobuf message
    names are already outside the measured surface.
  * COVERAGE (type-level): for each of THEIR public types, is there an
    OURS-side counterpart? A counterpart is an identifier match (Rust
    snake_case vs Blood PascalCase) or a rename the CLONE-MAP divergence log
    records. Anything else is a gap.

THE METHOD'S LIMITS — read before quoting a percentage
  1. It is NAME-level, not shape-level. A port type that covers the upstream
     type's role under a different name scores as a GAP unless the rename is
     logged; a port type that merely shares a name scores as a PORT even if
     its shape is a strict subset. PR #85's §3 tables are the shape-accurate
     view; this script is the reproducible one, and the two do not agree
     row-for-row (PR #85 says so: "the two numbers are not directly
     comparable row-for-row").
  2. Generic specialisations collapse. Upstream has `WorkflowHandle<CT,W>` and
     `UntypedWorkflowHandle<CT>` as two types; the port has ONE non-generic
     `WorkflowHandle`. The identifier match counts the first and misses the
     second.
  3. The upstream denominator is per-CRATE while the port's surface is per-
     PACKAGE and the port has packages with NO upstream crate (`temporalio.
     core` = 279 types, `temporalio.workflow` = 54). Those port-side types
     cannot raise the coverage number; they are in the "ours" column only.
  4. The upstream tree is READ-ONLY and pinned at its own SHA; the numbers
     below carry the SHA they were verified at.

USAGE
  tools/api-audit-count.py                # the tables, as markdown
  tools/api-audit-count.py --json         # machine-readable (incl. the "basis" field)
  tools/api-audit-count.py --ours-only    # just OUR public surface counts
  tools/api-audit-count.py --check        # fail if docs/API-AUDIT.md's coverage block disagrees
  tools/api-audit-count.py --self-test    # the method, and the proof that --check has teeth
  tools/api-audit-count.py --clone-map X  # the CLONE-MAP to read the ledger from
                                          # (--self-test and --ours-column)
  tools/api-audit-count.py --doc PATH     # the doc --check reads (default docs/API-AUDIT.md)

THE CHECK
  --check compares one canonical block, whole-string, against the measurement.
  The block is the per-crate coverage table the report prints: crate, their
  public types, ported, deferred, coverage, and the total. The doc must carry
  that block verbatim. A search for a digit is not a check: a doc saying 56
  must not pass a measurement of 6, and a 56.2 that survives in a historical
  column must not pass a block that has moved. On failure the tool names
  file:line, prints expected against found, and says what to re-run.

ONE CANONICAL HOME
  The block lives in docs/API-AUDIT.md and nowhere else. docs/SUBMISSION.md
  and docs/UPSTREAM-PR.md quote derived prose (the percentage, the per-crate
  fractions, in a sentence). They do not carry the block.

  Why not three copies: count-parity's --self-test mutates one occurrence
  (`str.replace(..., 1)`). A second verbatim copy survives that mutation, and
  a presence check stays green — the doc is wrong in one place and the gate
  does not notice. Duplicated blocks are load-bearing in that way, and it has
  already bitten two lanes. One home. --self-test proves the block appears
  once in API-AUDIT.md and not in the other two docs, and that a mutation of
  that one copy is rejected.

Since 2027-01-02 (`feat/logged-renames`) the report also prints the BASIS of
every credited name — by identifier match vs by logged rename, with each
rename's carrier — so no coverage percentage is ever a bare number.
"""

import argparse
import json
import os
import re
import subprocess
import sys

# The upstream tree — READ-ONLY. The default is the developer's local
# checkout; CI sets API_AUDIT_UPSTREAM_ROOT to its own pinned checkout.
UPSTREAM_ROOT = os.environ.get(
    "API_AUDIT_UPSTREAM_ROOT", "/Users/ericmey/Projects/sdk-rust/crates")
CRATES = ("client", "common", "common-wasm", "sdk")

TYPE_RE = re.compile(r"^\s*pub\s+(struct|enum|trait|type|union)\s+([A-Za-z_][A-Za-z_0-9]*)")
FN_RE = re.compile(r"^\s*pub\s+(?:default\s+)?(?:async\s+)?(?:const\s+|unsafe\s+|extern\s+\"[^\"]*\"\s+)*fn\s+([A-Za-z_][A-Za-z_0-9]*)")
# PR #85's method counted a `pub const fn` in the CONSTS column, not the FNS
# column — verified against PR #85's published table: the real `pub const` /
# `pub static` items are 3 / 9 / 0 / 2 and the `pub const fn`s are 1 / 1 / 8 / 0,
# and the published figures are 4 / 10 / 8 / 2. The script reproduces PR #85's
# method EXACTLY so the two snapshots are comparable; §0 of API-AUDIT.md says the
# counting regexes are unchanged. Reproduced here deliberately, and called out.
CONST_RE = re.compile(r"^\s*pub\s+(const|static)\s+([A-Za-z_][A-Za-z_0-9]*)")
CONST_FN_RE = re.compile(r"^\s*pub\s+const\s+fn\s+([A-Za-z_][A-Za-z_0-9]*)")
# A Blood `service` is a public TYPE (the compiler names it as the substitute for a trait
# object), so it counts in the "ours" type column. `pub shareable service Foo` and
# `pub service Foo` both match. Added 2027-01-02 (`feat/common-surface`): the
# `temporalio-common` port turns upstream's trait-object seams into `service`s, and
# without this the ported names would score as gaps.
OURS_TYPE_RE = re.compile(
    r"^\s*pub\s+(?:(?:shareable|linear)\s+)?(?:struct|enum|trait|type|union|service)\s+"
    r"([A-Za-z_][A-Za-z_0-9_.]*)")
OURS_FN_RE = re.compile(r"^\s*pub\s+fn\s+([A-Za-z_][A-Za-z_0-9_.]*)")
OURS_CONST_RE = re.compile(r"^\s*pub\s+const\s+([A-Za-z_][A-Za-z_0-9_.]*)")

# OUR namespaces that are NOT a ported API surface, and so are excluded from
# the coverage numbers (they are still reported in the "ours" column):
#   temporalio.examples — the acceptance-program package (`examples/`), NOT a
#     port of an upstream crate. Its `pub fn`s are the example programs.
#   temporalio.protos   — the vendored protobuf glue (the generated tree under
#     `packages/protos/gen/` is bproto output; its names are Temporal's
#     protobuf message names, not a ported API).
#   temporalio.streams  — a placeholder stub (one `crate_name()` fn).
EXCLUDED_OUR_NAMESPACES = ("examples", "protos", "streams")

# Upstream type -> ours, where the CLONE-MAP divergence log records the rename
# and the port's type is the counterpart. Keep this list EXPLICIT: an
# unlogged guess here would be exactly the "inference" this repo refuses.
#
# 2027-01-02 (`feat/logged-renames`): AUDITED_RENAMES carries the 43 renames the
# client-crate audit logged — each an EXPLICIT upstream→ours pair whose ledger row
# (docs/CLONE-MAP.md, "| `Name` | matched — ...") cites file:line on BOTH sides.
# A carrier is normally a TYPE (struct/enum/trait/service); five names' roles are
# served INLINE BY A PUB FN (marked "(method)" below) — the judgment is made
# visible by the basis the report and --json print. The 3 PARTIALS are NOT here:
# ListSchedulesStream, PayloadLimitsClient, WorkflowUpdateWithStartOptions — a
# partial is stated as a partial, not credited. The self-test proves (a) this map
# and the ledger's matched rows agree BOTH ways (no drift), (b) every carrier
# resolves in the public surface, and (c) dropping one entry moves the number.
AUDITED_RENAMES = {
    # their async_activity_handle.rs:504 → Client.record_activity_task_heartbeat
    # (packages/client/activity_rpc.blood:17; by-id variant :45) — same three fields.
    "ActivityHeartbeatResponse": "record_activity_task_heartbeat",  # method
    # their interceptors.rs:1132 → ScheduleBackfill (packages/client/schedule.blood:356),
    # carried by ScheduleHandle.backfill (packages/client/schedule_handle.blood:160).
    "BackfillScheduleInput": "ScheduleBackfill",
    # their callback_based.rs:42 → the GrpcCaller shareable service
    # (packages/client/callback_based.blood:91; its Scripted layer at :219) — Blood's
    # substitute for the trait-object service override.
    "CallbackBasedGrpcService": "GrpcCaller",
    # their interceptors.rs:953 → WorkflowCancelOptions (packages/client/options.blood:565),
    # carried by WorkflowHandle.cancel (packages/client/workflow_handle.blood:509).
    "CancelWorkflowInput": "WorkflowCancelOptions",
    # their envconfig.rs:121 → the map-or-process env decision threaded through
    # load_client_config / load_client_config_profile / apply_env
    # (packages/client/envconfig.blood:272, :307, :371).
    "ClientConfigEnv": "load_client_config",  # method
    # their interceptors.rs:519 → WorkflowCountOptions (packages/client/options.blood:690),
    # the opts argument of Client.count_workflow_executions (workflow_list.blood:249).
    "CountWorkflowsInput": "WorkflowCountOptions",
    # their interceptors.rs:529 → WorkflowExecutionCount (packages/client/workflow_list.blood:166);
    # the raw response stays reachable via count_workflow_executions_raw (workflow_rpc.blood:87).
    "CountWorkflowsOutput": "WorkflowExecutionCount",
    # their interceptors.rs:981 → CreateScheduleOptions (packages/client/schedule.blood:256),
    # the opts argument of Client.create_schedule_handle (schedule_handle.blood:186).
    "CreateScheduleInput": "CreateScheduleOptions",
    # their interceptors.rs:991 → ScheduleHandle (packages/client/schedule_handle.blood:19).
    "CreateScheduleOutput": "ScheduleHandle",
    # their interceptors.rs:1086 → DeleteScheduleOptions (packages/client/schedule.blood:299),
    # carried by ScheduleHandle.delete (schedule_handle.blood:90).
    "DeleteScheduleInput": "DeleteScheduleOptions",
    # their interceptors.rs:1040 → ScheduleHandle.describe (packages/client/schedule_handle.blood:46)
    # — the schedule_id is on the handle.
    "DescribeScheduleInput": "ScheduleHandle",
    # their interceptors.rs:1050 → ScheduleDescription (packages/client/schedule.blood:538;
    # raw accessors at :720, :725).
    "DescribeScheduleOutput": "ScheduleDescription",
    # their interceptors.rs:543 → WorkflowDescribeOptions (packages/client/options.blood:707),
    # carried by WorkflowHandle.describe (workflow_handle.blood:886).
    "DescribeWorkflowInput": "WorkflowDescribeOptions",
    # their interceptors.rs:555 → WorkflowExecutionDescription with the pub
    # raw_description (packages/client/workflow_handle.blood:639).
    "DescribeWorkflowOutput": "WorkflowExecutionDescription",
    # their interceptors.rs:569 → WorkflowFetchHistoryOptions (packages/client/options.blood:718)
    # + WorkflowHandle.fetch_history_for_run (workflow_handle.blood:268); the single-page form
    # is the raw Client.get_workflow_execution_history (client.blood:346).
    "FetchWorkflowHistoryPageInput": "WorkflowFetchHistoryOptions",
    # their interceptors.rs:583 (events + next_page_token) → the raw
    # GetWorkflowExecutionHistoryResponse, carried by Client.get_workflow_execution_history
    # (packages/client/client.blood:346); fetch_history_for_run flattens the pages
    # (workflow_handle.blood:268).
    "FetchWorkflowHistoryPageOutput": "get_workflow_execution_history",  # method
    # their request_extensions.rs:12 → CallType.TaskLongPoll (packages/client/retry.blood:146)
    # + CallControls.task_long_poll() (packages/client/call.blood:54).
    "IsWorkerTaskLongPoll": "CallType",
    # their interceptors.rs:1007 → ListSchedulesOptions (packages/client/schedule.blood:284);
    # the raw Client.list_schedules RPC carries next_page_token (schedule_rpc.blood:150).
    "ListSchedulesPageInput": "ListSchedulesOptions",
    # their interceptors.rs:1021 (schedules + next_page_token) → the raw
    # ListSchedulesResponse, carried by Client.list_schedules
    # (packages/client/schedule_rpc.blood:150); the high-level
    # list_schedule_summaries collects them into Vec<ScheduleSummary>.
    "ListSchedulesPageOutput": "list_schedules",  # method
    # their interceptors.rs:488 → WorkflowListOptions (packages/client/options.blood:657),
    # the query a separate argument of Client.list_workflow_executions
    # (packages/client/workflow_list.blood:219).
    "ListWorkflowsPageInput": "WorkflowListOptions",
    # their interceptors.rs:500 → WorkflowListPage (packages/client/workflow_list.blood:202)
    # — the same two fields.
    "ListWorkflowsPageOutput": "WorkflowListPage",
    # their interceptors.rs:1096 → PauseScheduleOptions (packages/client/schedule.blood:310),
    # carried by ScheduleHandle.pause (schedule_handle.blood:112).
    "PauseScheduleInput": "PauseScheduleOptions",
    # their interceptors.rs:925 → the poll loop inside WorkflowUpdateHandle.get_result
    # (packages/client/update_handle.blood:144) — the handle carries the ids.
    "PollWorkflowUpdateInput": "WorkflowUpdateHandle",
    # their interceptors.rs:939 → WorkflowUpdateHandle.known_outcome
    # (packages/client/update_handle.blood:88) + the decoded result of get_result (:144).
    "PollWorkflowUpdateOutput": "WorkflowUpdateHandle",
    # their interceptors.rs:659 → WorkflowQueryOptions (packages/client/options.blood:549),
    # carried by WorkflowHandle.query (workflow_handle.blood:583).
    "QueryWorkflowInput": "WorkflowQueryOptions",
    # their interceptors.rs:716 → WorkflowHandle.query returns temporalio.common.RawValue
    # (packages/client/workflow_handle.blood:583); the raw QueryWorkflowResponse stays
    # reachable via Client.query_workflow (client.blood:300).
    "QueryWorkflowOutput": "RawValue",
    # their request_extensions.rs:45 → RpcOptions.timeout (packages/client/options.blood:183)
    # resolved by call_timeout_ms (packages/client/retry.blood:406).
    "RequestExt": "RpcOptions",
    # their request_extensions.rs:31 → RpcOptions.retry_options (packages/client/options.blood:186),
    # applied per call at packages/client/retry.blood:444.
    "RetryConfigForCall": "RpcOptions",
    # their schedules.rs:101 → ScheduleAction.StartWorkflow.input
    # (packages/client/schedule.blood:61), encoded at create
    # (ScheduleAction.into_proto, called at schedule_handle.blood:196).
    "ScheduleWorkflowInput": "ScheduleAction",
    # their interceptors.rs:1074 → ScheduleHandle.send_update
    # (packages/client/schedule_handle.blood:79); ScheduleUpdate at schedule.blood:740.
    "SendScheduleUpdateInput": "ScheduleUpdate",
    # their interceptors.rs:369 → Client.signal_with_start_workflow
    # (packages/client/signal_with_start.blood:92) — the request composed inline.
    "SignalWithStartWorkflowInput": "signal_with_start_workflow",  # method
    # their interceptors.rs:602 → WorkflowSignalOptions (packages/client/options.blood:531),
    # carried by WorkflowHandle.signal (workflow_handle.blood:467).
    "SignalWorkflowInput": "WorkflowSignalOptions",
    # their worker.rs:33 (a trait whose surface is ONE method, schedule_wft) →
    # temporalio.core.WftSlot.schedule_wft (packages/core/slot_provider.blood:19, :44).
    "Slot": "WftSlot",
    # their interceptors.rs:169 → Client.start_workflow (packages/client/client.blood:535)
    # — the role is served inline; the dedicated wrapper struct is not needed.
    "StartWorkflowInput": "WorkflowStartOptions",
    # their interceptors.rs:469 (workflow_id + run_id) → WorkflowHandle carrying
    # WorkflowExecutionInfo (packages/client/workflow_handle.blood:155, :79).
    "StartWorkflowOutput": "WorkflowHandle",
    # their interceptors.rs:730 → WorkflowStartUpdateOptions
    # (packages/client/options.blood:741), carried by WorkflowHandle.start_update
    # (packages/client/update_handle.blood:213).
    "StartWorkflowUpdateInput": "WorkflowStartUpdateOptions",
    # their interceptors.rs:787 → WorkflowUpdateHandle carries exactly upstream's four
    # fields — update_id, workflow_id, run_id, known_outcome
    # (packages/client/update_handle.blood:77).
    "StartWorkflowUpdateOutput": "WorkflowUpdateHandle",
    # their interceptors.rs:967 → WorkflowTerminateOptions (packages/client/options.blood:598),
    # carried by WorkflowHandle.terminate (workflow_handle.blood:550).
    "TerminateWorkflowInput": "WorkflowTerminateOptions",
    # their interceptors.rs:1120 → TriggerScheduleOptions (packages/client/schedule.blood:332),
    # carried by ScheduleHandle.trigger (schedule_handle.blood:144).
    "TriggerScheduleInput": "TriggerScheduleOptions",
    # their interceptors.rs:1108 → UnpauseScheduleOptions (packages/client/schedule.blood:321),
    # carried by ScheduleHandle.unpause (schedule_handle.blood:129).
    "UnpauseScheduleInput": "UnpauseScheduleOptions",
    # their interceptors.rs:1064 → ScheduleHandle.update (packages/client/schedule_handle.blood:65)
    # — describe, apply, send; their handle method (schedules.rs:1160) does the same.
    "UpdateScheduleInput": "ScheduleHandle",
    # their interceptors.rs:817 → UpdateWithStartCall (packages/client/multi_op_rpc.blood:92)
    # — every DECLARED field of their input has a carrier.
    "UpdateWithStartWorkflowInput": "UpdateWithStartCall",
    # their interceptors.rs:895 → Client.start_update_with_start_workflow returns a
    # WorkflowUpdateHandle (packages/client/multi_op_rpc.blood:161; update_handle.blood:77).
    "UpdateWithStartWorkflowOutput": "WorkflowUpdateHandle",
}

# The common-surface renames (PR #85 / `feat/common-surface` era) + the audited 43.
LOGGED_RENAMES = {
    # upstream name -> ours name
    "UntypedWorkflowHandle": "WorkflowHandle",
    # 2027-01-02 (`feat/common-surface`): upstream's TRAIT-OBJECT seams are ported as
    # Blood `service`s, and the service / layer names differ from the trait names. Every
    # one of these is recorded in docs/CLONE-MAP.md's "The `temporalio-common` surface"
    # section, with the reason Blood cannot express the upstream shape (no trait objects,
    # no async trait methods, no associated types). See that section's bucket (d).
    "AsyncPayloadVisitor": "PayloadVisitor",
    "EncodeVisitor": "PayloadVisitor",
    "DecodeVisitor": "PayloadVisitor",
    "CoreLogConsumer": "CoreLogConsumer",
    "CoreLogBufferedConsumer": "CoreLogConsumer",
    "CoreLogStreamConsumer": "CoreLogConsumer",
    "CounterBase": "CounterBackend",
    "GaugeBase": "GaugeBackend",
    "GaugeF64Base": "GaugeF64Backend",
    "HistogramBase": "HistogramBackend",
    "HistogramF64Base": "HistogramF64Backend",
    "HistogramDurationBase": "HistogramDurationBackend",
    "UpDownCounterBase": "UpDownCounterBackend",
    **AUDITED_RENAMES,
}


def truncate_at_cfg_test(lines):
    """Drop everything from the first `#[cfg(test)]` module onwards."""
    out = []
    for line in lines:
        if line.strip().startswith("#[cfg(test)]"):
            break
        out.append(line)
    return out


def upstream_crate_files(crate):
    import os
    base = "%s/%s/src" % (UPSTREAM_ROOT, crate)
    for dirpath, _dirs, files in os.walk(base):
        for f in sorted(files):
            if f.endswith(".rs"):
                yield os.path.join(dirpath, f)


def count_upstream(crate):
    types, fns, consts = [], [], []
    for path in upstream_crate_files(crate):
        rel = path[len(UPSTREAM_ROOT) + 1:]
        with open(path, encoding="utf-8", errors="replace") as fh:
            lines = truncate_at_cfg_test(fh.read().split("\n"))
        for line in lines:
            m = TYPE_RE.match(line)
            if m:
                types.append(m.group(2))
                continue
            # PR #85's precedence, reproduced EXACTLY: a `pub const fn` is
            # counted in BOTH the fns column and the consts column. Verified
            # against PR #85's published table — the real `pub fn`s are
            # 231 / 84 / 203 / 134 and the `pub const fn`s are 1 / 1 / 8 / 0;
            # the published figures are 232 / 85 / 211 / 134 (fns) and
            # 4 / 10 / 8 / 2 (consts). Reproducing the quirk keeps the two
            # snapshots COMPARABLE, which is the whole point of re-running
            # the method; §0 of API-AUDIT.md says the counting regexes are
            # unchanged. The double-count is called out here so a reader does
            # not mistake it for a new finding.
            if CONST_FN_RE.match(line):
                consts.append(CONST_FN_RE.match(line).group(1))
            m = FN_RE.match(line)
            if m:
                fns.append(m.group(1))
                continue
            m = CONST_RE.match(line)
            if m:
                consts.append(m.group(2))
    return types, fns, consts


def blood_map_sig():
    try:
        res = subprocess.run(["blood", "map", "--sig"], capture_output=True, text=True)
    except OSError as exc:
        print("api-audit-count: cannot run `blood map --sig`: %s" % exc,
              file=sys.stderr)
        sys.exit(2)
    if res.returncode != 0:
        print("api-audit-count: `blood map --sig` failed: %s" % res.stderr.strip(),
              file=sys.stderr)
        sys.exit(2)
    return res.stdout


def ours_surface():
    """OUR public surface, by namespace, split into types / fns / consts.

    COUNTS, not unique names: `blood map` lists one line per DECLARATION, and
    two different types can own a same-named method (`Client.foo` and
    `ScheduleHandle.foo` are two declarations). PR #85's count is a count of
    declarations, so this must be too.
    """
    out = blood_map_sig()
    surf = {}
    for line in out.split("\n"):
        m = OURS_TYPE_RE.match(line)
        if m and m.group(1).startswith("temporalio."):
            ns = m.group(1).split(".")[1]
            surf.setdefault(ns, {"types": [], "fns": [], "consts": []})
            surf[ns]["types"].append(m.group(1).split(".")[-1])
            continue
        m = OURS_FN_RE.match(line)
        if m and m.group(1).startswith("temporalio."):
            ns = m.group(1).split(".")[1]
            surf.setdefault(ns, {"types": [], "fns": [], "consts": []})
            surf[ns]["fns"].append(m.group(1))
            continue
        m = OURS_CONST_RE.match(line)
        if m and m.group(1).startswith("temporalio."):
            ns = m.group(1).split(".")[1]
            surf.setdefault(ns, {"types": [], "fns": [], "consts": []})
            surf[ns]["consts"].append(m.group(1))
    return surf


def snake_to_pascal(name):
    return "".join(p.capitalize() for p in name.split("_"))


# PR #85's PUBLISHED upstream figures, at sdk-rust 5aee6c9. The upstream tree is
# pinned at that SHA, so these numbers must not move: if they do, the METHOD
# drifted (a regex change, a truncated-file rule change, a path change), and
# every coverage figure in docs/API-AUDIT.md becomes incomparable with the
# earlier snapshots. This is the script's self-test — a gate that has never
# been seen red is not a gate.
PR85_BASELINE = {
    "client":      {"types": 179, "fns": 232, "consts": 4,  "total": 415},
    "common":      {"types": 89,  "fns": 85,  "consts": 10, "total": 184},
    "common-wasm": {"types": 99,  "fns": 211, "consts": 8,  "total": 318},
    "sdk":         {"types": 85,  "fns": 134, "consts": 2,  "total": 221},
}


def ledger_matched_names(clone_map="docs/CLONE-MAP.md"):
    """The `matched` rows of every CLONE-MAP ledger whose header is exactly
    `| upstream name | status |` — the client and common ledgers. The roll-up
    (tools/count-parity.py) detects name-unit tables by the same header, so
    this reads the SAME artifact the audit writes its verdicts into."""
    with open(clone_map, encoding="utf-8") as fh:
        lines = fh.read().split("\n")
    names = set()
    i, n = 0, len(lines)
    while i < n:
        if not lines[i].startswith("|"):
            i += 1
            continue
        j = i
        while j < n and lines[j].startswith("|"):
            j += 1
        block = lines[i:j]
        hdr = [c.strip() for c in block[0].strip().strip("|").split("|")]
        if hdr == ["upstream name", "status"]:
            for row in block[2:]:
                cells = [c.strip() for c in row.strip().strip("|").split("|")]
                if len(cells) >= 2:
                    m = re.match(r"^`([A-Za-z_][A-Za-z_0-9]*)`$", cells[0])
                    if m and cells[1].startswith("matched"):
                        names.add(m.group(1))
        i = j
    return names


def self_test(clone_map="docs/CLONE-MAP.md", doc="docs/API-AUDIT.md"):
    """Prove the method still reproduces PR #85's published upstream figures,
    AND that the logged renames, the ledger and the percentage cannot drift."""
    fail = 0
    for crate in CRATES:
        types, fns, consts = count_upstream(crate)
        got = {"types": len(types), "fns": len(fns), "consts": len(consts),
               "total": len(types) + len(fns) + len(consts)}
        want = PR85_BASELINE[crate]
        if got != want:
            print("self-test: FAILED — %s measures %r, PR #85 published %r"
                  % (crate, got, want), file=sys.stderr)
            fail = 1
        else:
            print("self-test: %s reproduces PR #85's published figures %r"
                  % (crate, want))
    if fail:
        print("self-test: the method has DRIFTED from PR #85's — the coverage "
              "figures in docs/API-AUDIT.md are no longer comparable with the "
              "earlier snapshots", file=sys.stderr)
        return 1

    # (2) THE TWO ARTIFACTS CANNOT DRIFT: the audited renames are exactly the
    #     ledger's `matched` rows. A rename in LOGGED_RENAMES with no matched
    #     ledger row cannot be credited (and vice versa — a ledger `matched`
    #     row the tool does not credit is the same lie, mirrored).
    matched = ledger_matched_names(clone_map)
    extra_in_map = sorted(set(AUDITED_RENAMES) - matched)
    missing_from_map = sorted(matched - set(AUDITED_RENAMES))
    if extra_in_map or missing_from_map:
        print("self-test: FAILED — LOGGED_RENAMES and the %s ledger disagree: "
              "in the map but not the ledger: %s; in the ledger but not the map: %s"
              % (clone_map, extra_in_map, missing_from_map), file=sys.stderr)
        fail = 1
    else:
        print("self-test: the %d audited renames and the ledger's matched rows "
              "agree — both ways, no drift" % len(AUDITED_RENAMES))

    # (3) Every audited carrier RESOLVES in the public surface (a type or a
    #     pub fn). An entry whose carrier is nowhere credits nothing — the
    #     ledger would say matched while the tool scores a gap.
    surf = ours_surface()
    ours_types, ours_fns = set(), set()
    for ns in surf:
        ours_types |= set(surf[ns]["types"])
        for f in surf[ns]["fns"]:
            ours_fns.add(f.split(".")[-1])
    unresolved = sorted((t, c) for t, c in AUDITED_RENAMES.items()
                        if c not in ours_types and c not in ours_fns)
    if unresolved:
        print("self-test: FAILED — %d audited renames carry a carrier that is "
              "not in the public surface: %s" % (len(unresolved), unresolved),
              file=sys.stderr)
        fail = 1
    else:
        methods = sorted(t for t, c in AUDITED_RENAMES.items() if c in ours_fns)
        print("self-test: all %d audited carriers resolve in the public surface "
              "(%d type-carried, %d method-carried: %s)"
              % (len(AUDITED_RENAMES), len(AUDITED_RENAMES) - len(methods),
                 len(methods), methods))

    # (4) TEETH: dropping one audited entry moves the number. Remove "Slot"
    #     (their worker.rs:33 → temporalio.core.WftSlot) and the client crate's
    #     ported count must fall by exactly one — the percentage is earned by
    #     the map, not by accident.
    client_types = count_upstream("client")[0]
    def credit(renames):
        n = 0
        for t in client_types:
            ours_name = renames.get(t)
            if (t in ours_types or snake_to_pascal(t) in ours_types
                    or (ours_name and (ours_name in ours_types
                                       or ours_name in ours_fns))):
                n += 1
        return n
    without_slot = {k: v for k, v in LOGGED_RENAMES.items() if k != "Slot"}
    with_n, without_n = credit(LOGGED_RENAMES), credit(without_slot)
    if with_n - without_n != 1 or "Slot" not in client_types:
        print("self-test: FAILED — dropping the Slot entry moved the client's "
              "ported count by %d (expected 1: %d → %d)"
              % (with_n - without_n, with_n, without_n), file=sys.stderr)
        fail = 1
    else:
        print("self-test: the client's ported count is earned by the map — "
              "dropping one entry moves it %d → %d (%.1f %% → %.1f %% of %d)"
              % (with_n, without_n, 100.0 * with_n / len(client_types),
                 100.0 * without_n / len(client_types), len(client_types)))

    if fail:
        return 1
    if check_teeth(doc) != 0:
        fail = 1
    if fail:
        return 1
    print("self-test: the method reproduces PR #85's published upstream figures "
          "exactly — the snapshots stay comparable")
    return 0


# The one doc --check reads. SUBMISSION.md and UPSTREAM-PR.md quote derived
# prose; they must not carry this block. See the module docstring.
CANONICAL_DOC = "docs/API-AUDIT.md"
DERIVED_DOCS = ("docs/SUBMISSION.md", "docs/UPSTREAM-PR.md")
COVERAGE_HEADER = "| crate | their public types | ported | deferred | coverage |"
_ROW_RE = re.compile(
    r"^\| `temporalio-([^`]+)` \| (\d+) \| (\d+) \| (\d+) \| \*\*([0-9.]+) %\*\* \|$")
_TOTAL_RE = re.compile(
    r"^\| \*\*total\*\* \| \*\*(\d+)\*\* \| \*\*(\d+)\*\* \| \*\*(\d+)\*\* \| \*\*([0-9.]+) %\*\* \|$")


# The branch that audited the rename map, named as data — the DATE is not.
# A hardcoded stamp in a dict that reaches `json.dumps` is a doc date wearing
# a source-file costume: doc-dates' emitted-string rule saw the literal, the
# value happened to be true at #128's merge, and it would have silently rotted.
# Derive it from history instead, the same method PR #133 normalized the docs
# with (git log --merges --grep=<branch> --format=%ad --date=short).
RENAME_AUDIT_BRANCH = "feat/logged-renames"


def _branch_merge_date(branch):
    """The day `branch` reached main, from git history — or None if this checkout
    cannot say (no git, no such merge). None is honest; a stale literal is not."""
    try:
        res = subprocess.run(
            ["git", "log", "--merges", "--grep=" + branch,
             "--format=%ad", "--date=short", "-n", "1"],
            capture_output=True, text=True)
    except OSError:
        return None
    out = res.stdout.strip().splitlines()
    return out[0] if res.returncode == 0 and out and out[0] else None


def _pct(ported, theirs):
    """The coverage cell, one decimal, the same formatter the table prints."""
    return "%.1f" % (100.0 * ported / theirs)


def surface_index():
    """OUR public surface, plus the type and fn name sets the match uses."""
    ours = ours_surface()
    ours_types = set()
    ours_fns = set()
    for ns in ours:
        ours_types |= set(ours[ns]["types"])
        for f in ours[ns]["fns"]:
            ours_fns.add(f.split(".")[-1])
    return ours, ours_types, ours_fns


def measure():
    """The coverage measurement. The markdown table and --check share it."""
    ours, ours_types, ours_fns = surface_index()
    result = {"ours": {}, "ours_excluded": {}, "theirs": {}, "coverage": {}}
    for ns in sorted(ours):
        s = ours[ns]
        row = {"types": len(s["types"]), "fns": len(s["fns"]),
               "consts": len(s["consts"]),
               "total": len(s["types"]) + len(s["fns"]) + len(s["consts"])}
        if ns in EXCLUDED_OUR_NAMESPACES:
            result["ours_excluded"][ns] = row
        else:
            result["ours"][ns] = row

    total_types = total_ported = 0
    total_by_name = total_by_rename = 0
    for crate in CRATES:
        types, fns, consts = count_upstream(crate)
        result["theirs"][crate] = {"types": len(types), "fns": len(fns),
                                    "consts": len(consts),
                                    "total": len(types) + len(fns) + len(consts)}
        ported, missed = [], []
        reasons, carriers = {}, {}
        for t in types:
            total_types += 1
            ours_name = LOGGED_RENAMES.get(t)
            if t in ours_types or snake_to_pascal(t) in ours_types:
                total_ported += 1
                ported.append(t)
                reasons[t] = "identifier"
            elif ours_name and (ours_name in ours_types or ours_name in ours_fns):
                total_ported += 1
                ported.append(t)
                reasons[t] = "logged-rename"
                carriers[t] = ours_name
            else:
                missed.append(t)
        by_name = sum(1 for t in ported if reasons[t] == "identifier")
        by_rename = len(ported) - by_name
        total_by_name += by_name
        total_by_rename += by_rename
        result["coverage"][crate] = {"theirs": len(types), "ported": len(ported),
                                     "deferred": len(missed), "missed": sorted(missed),
                                     "by_name": by_name, "by_logged_rename": by_rename,
                                     "logged_renames": {t: carriers[t]
                                                        for t in sorted(ported)
                                                        if reasons[t] == "logged-rename"}}
    result["total"] = {"theirs": total_types, "ported": total_ported,
                       "deferred": total_types - total_ported,
                       "coverage_pct": round(100.0 * total_ported / total_types, 1),
                       "by_name": total_by_name, "by_logged_rename": total_by_rename}
    result["basis"] = {
        "ported": total_ported, "by_name": total_by_name,
        "by_logged_rename": total_by_rename,
        "audited_renames": {"count": len(AUDITED_RENAMES),
                            "names": sorted(AUDITED_RENAMES),
                            "date": _branch_merge_date(RENAME_AUDIT_BRANCH),
                            "branch": RENAME_AUDIT_BRANCH},
    }
    return result, ours_types, ours_fns


def render_coverage(rows, total):
    """The canonical block. `rows` is (crate, theirs, ported, deferred).

    Whole-string, including each line's trailing `|`. A doc that says 56 does
    not contain a block whose total says 6, and a historical column that still
    says 56.2 does not contain this block once the total has moved.
    """
    lines = [COVERAGE_HEADER, "|---|---:|---:|---:|---:|"]
    for crate, theirs, ported, deferred in rows:
        lines.append("| `temporalio-%s` | %d | %d | %d | **%s %%** |" % (
            crate, theirs, ported, deferred, _pct(ported, theirs)))
    theirs, ported, deferred = total
    lines.append("| **total** | **%d** | **%d** | **%d** | **%s %%** |" % (
        theirs, ported, deferred, _pct(ported, theirs)))
    return "\n".join(lines)


def canonical_block(result):
    rows = []
    for crate in CRATES:
        c = result["coverage"][crate]
        rows.append((crate, c["theirs"], c["ported"], c["deferred"]))
    t = result["total"]
    return render_coverage(rows, (t["theirs"], t["ported"], t["deferred"]))


def _line_no(text, idx):
    return text.count("\n", 0, idx) + 1


def _candidate_tables(text):
    """Coverage tables, as (line_no, table_text). Header may have extra columns."""
    lines = text.split("\n")
    found = []
    i = 0
    while i < len(lines):
        if lines[i].startswith("| crate | their public types |"):
            start = i
            while i < len(lines) and lines[i].startswith("|"):
                i += 1
            found.append((start + 1, "\n".join(lines[start:i])))
            continue
        i += 1
    return found


def _fraction_notes(table, path, start_line):
    """Rows whose coverage cell disagrees with ported / (ported + deferred)."""
    notes = []
    for offset, line in enumerate(table.split("\n")):
        row = _ROW_RE.match(line)
        tot = _TOTAL_RE.match(line)
        if row:
            ported, deferred, pct = int(row.group(3)), int(row.group(4)), row.group(5)
            label = "`temporalio-%s`" % row.group(1)
        elif tot:
            ported, deferred, pct = int(tot.group(2)), int(tot.group(3)), tot.group(4)
            label = "total"
        else:
            continue
        denom = ported + deferred
        if denom == 0:
            continue
        want = _pct(ported, denom)
        if pct != want:
            notes.append(
                "%s:%d: %s coverage **%s %%** disagrees with its own "
                "ported/deferred fraction (%d / (%d + %d) = %s %%)"
                % (path, start_line + offset, label, pct,
                   ported, ported, deferred, want))
    return notes


def _print_block(label, block):
    print("  %s:" % label, file=sys.stderr)
    for line in block.split("\n"):
        print("    " + line, file=sys.stderr)


def check_doc(path, block):
    """Fail unless `path` carries `block` verbatim.

    The match is the whole block, not a digit. On failure, name file:line,
    print expected against found, and say what to re-run.
    """
    try:
        with open(path) as fh:
            doc = fh.read()
    except OSError as exc:
        print("api-audit-count: cannot read %s: %s" % (path, exc), file=sys.stderr)
        return 2
    if block in doc:
        line = _line_no(doc, doc.find(block))
        print("api-audit-count: %s:%d carries the canonical coverage block"
              % (path, line))
        return 0

    print("api-audit-count: %s's coverage block disagrees with the measurement"
          % path, file=sys.stderr)
    found = _candidate_tables(doc)
    exact = [(ln, table) for ln, table in found
             if table.split("\n", 1)[0] == COVERAGE_HEADER]
    if exact:
        ln, table = exact[0]
        print("  %s:%d: found a coverage table that is not the measured block"
              % (path, ln), file=sys.stderr)
        _print_block("expected", block)
        _print_block("found", table)
        for note in _fraction_notes(table, path, ln):
            print("  " + note, file=sys.stderr)
    elif found:
        ln, table = found[0]
        print("  %s:%d: no canonical block (the table here has extra columns "
              "and is not a substitute)" % (path, ln), file=sys.stderr)
        _print_block("expected", block)
        _print_block("found", table)
    else:
        print("  %s: the canonical coverage block is absent" % path, file=sys.stderr)
        _print_block("expected", block)
        print("  found: (no coverage table)", file=sys.stderr)
    print("  re-run: python3 tools/api-audit-count.py", file=sys.stderr)
    print("  paste the coverage table into %s" % path, file=sys.stderr)
    print("::error title=docs/API-AUDIT.md coverage block is stale::"
          "Re-run 'python3 tools/api-audit-count.py' and paste the coverage "
          "table into docs/API-AUDIT.md.",
          file=sys.stderr)
    return 1


def _drift_one_ported(result):
    """The measurement after a landing credits one more name.

    Theirs stays. One deferred name becomes ported. The total moves. The doc,
    in the failure this exists to catch, does not.
    """
    import copy
    r = copy.deepcopy(result)
    chosen = None
    for crate in CRATES:
        if r["coverage"][crate]["deferred"] >= 1:
            chosen = r["coverage"][crate]
            break
    if chosen is None:
        return None
    chosen["ported"] += 1
    chosen["deferred"] -= 1
    r["total"]["ported"] += 1
    r["total"]["deferred"] -= 1
    return r


def check_teeth(doc):
    """Prove --check rejects the failures a future lane will actually ship.

    The untouched doc must pass. A wrong total with right per-crate rows, a
    per-crate row changed without the total, and a percentage that disagrees
    with its own ported/deferred fraction must each fail. So must the bug
    class this gate exists for: a landing adds a ported name and moves the
    total, and the doc is left at the old figure. A doc saying 56 must not
    pass a measurement of 6.
    """
    import io
    import os
    import shutil
    import tempfile

    result, _, _ = measure()
    block = canonical_block(result)
    fail = 0

    def run(path, expect):
        buf = io.StringIO()
        old = sys.stderr
        sys.stderr = buf
        try:
            rc = check_doc(path, expect)
        finally:
            sys.stderr = old
        return rc, buf.getvalue()

    rc, err = run(doc, block)
    if rc != 0:
        print("self-test: FAILED — the untouched doc does not pass the check",
              file=sys.stderr)
        print(err, file=sys.stderr)
        return 1
    print("self-test: the untouched doc passes the check")

    try:
        with open(doc) as fh:
            original = fh.read()
    except OSError as exc:
        print("self-test: FAILED — cannot read %s: %s" % (doc, exc), file=sys.stderr)
        return 1

    if original.count(block) != 1:
        print("self-test: FAILED — the canonical block appears %d times in %s; "
              "one home, because a one-occurrence mutation cannot police a "
              "second copy" % (original.count(block), doc), file=sys.stderr)
        fail = 1
    else:
        print("self-test: the canonical block appears once in %s" % doc)

    for other in DERIVED_DOCS:
        try:
            with open(other) as fh:
                text = fh.read()
        except OSError as exc:
            print("self-test: FAILED — cannot read %s: %s" % (other, exc),
                  file=sys.stderr)
            fail = 1
            continue
        if block in text:
            print("self-test: FAILED — %s carries the canonical block; a second "
                  "verbatim copy survives a one-occurrence mutation" % other,
                  file=sys.stderr)
            fail = 1
        else:
            print("self-test: %s quotes derived prose, not the block" % other)

    rows = []
    total = None
    for line in block.split("\n"):
        m = _ROW_RE.match(line)
        if m:
            rows.append({"crate": m.group(1), "theirs": int(m.group(2)),
                         "ported": int(m.group(3)), "deferred": int(m.group(4)),
                         "pct": m.group(5), "line": line})
        m = _TOTAL_RE.match(line)
        if m:
            total = {"theirs": int(m.group(1)), "ported": int(m.group(2)),
                     "deferred": int(m.group(3)), "pct": m.group(4), "line": line}
    if not rows or total is None:
        print("self-test: FAILED — the measured block is not the canonical shape",
              file=sys.stderr)
        return 1

    tmp = tempfile.mkdtemp(prefix="api-audit-count-selftest.")
    try:
        scratch = os.path.join(tmp, "API-AUDIT.md")

        def rejects(text, expect=block):
            with open(scratch, "w") as fh:
                fh.write(text)
            return run(scratch, expect)

        def mutate(old, new):
            mutated = block.replace(old, new, 1)
            if mutated == block or old not in block:
                return None
            return original.replace(block, mutated, 1)

        def named(err):
            return (re.search(r"%s:\d+:" % re.escape(scratch), err) is not None
                    and "expected:" in err and "found:" in err
                    and "python3 tools/api-audit-count.py" in err)

        # Total wrong, per-crate rows right. Internally consistent, so only
        # the whole-string comparison can catch it.
        bad_ported = total["ported"] - 1
        bad_deferred = total["deferred"] + 1
        bad_total = "| **total** | **%d** | **%d** | **%d** | **%s %%** |" % (
            total["theirs"], bad_ported, bad_deferred,
            _pct(bad_ported, total["theirs"]))
        broken = mutate(total["line"], bad_total)
        if broken is None:
            print("self-test: FAILED — could not mutate the total line",
                  file=sys.stderr)
            fail = 1
        else:
            rows_held = all(row["line"] in broken for row in rows)
            rejected, err = rejects(broken)
            if not rows_held or not rejected or not named(err):
                print("self-test: FAILED — a doc whose total is wrong but whose "
                      "per-crate rows are right PASSED", file=sys.stderr)
                print(err, file=sys.stderr)
                fail = 1
            else:
                print("self-test: a doc whose total is wrong but whose per-crate "
                      "rows are right is rejected")

        # A per-crate row moved, the total did not.
        row = rows[0]
        if row["deferred"] < 1:
            print("self-test: FAILED — cannot move a per-crate row (deferred=0)",
                  file=sys.stderr)
            fail = 1
        else:
            moved = "| `temporalio-%s` | %d | %d | %d | **%s %%** |" % (
                row["crate"], row["theirs"], row["ported"] + 1, row["deferred"] - 1,
                _pct(row["ported"] + 1, row["theirs"]))
            broken = mutate(row["line"], moved)
            if broken is None or total["line"] not in broken:
                print("self-test: FAILED — could not change a per-crate row "
                      "without the total", file=sys.stderr)
                fail = 1
            else:
                rejected, err = rejects(broken)
                if not rejected or not named(err):
                    print("self-test: FAILED — a per-crate row changed without "
                          "the total PASSED", file=sys.stderr)
                    print(err, file=sys.stderr)
                    fail = 1
                else:
                    print("self-test: a per-crate row changed without the total "
                          "is rejected")

        # The percentage disagrees with the row's own ported/deferred fraction.
        bumped = "%.1f" % (float(row["pct"]) + 0.1)
        bad_pct_line = row["line"].replace("**%s %%**" % row["pct"],
                                           "**%s %%**" % bumped, 1)
        broken = mutate(row["line"], bad_pct_line)
        if broken is None or bad_pct_line == row["line"]:
            print("self-test: FAILED — could not mutate the percentage",
                  file=sys.stderr)
            fail = 1
        else:
            rejected, err = rejects(broken)
            if not rejected or "disagrees with its own" not in err or not named(err):
                print("self-test: FAILED — a percentage that disagrees with its "
                      "own ported/deferred fraction PASSED", file=sys.stderr)
                print(err, file=sys.stderr)
                fail = 1
            else:
                print("self-test: a percentage that disagrees with its own "
                      "ported/deferred fraction is rejected")

        # 56 must not pass a measurement of 6. Synthetic, so it does not depend
        # on today's figures. The doc contains the digit 6 (inside 56); a digit
        # search would be ambiguous. The block is not.
        doc_56 = render_coverage([("client", 100, 56, 44)], (100, 56, 44))
        meas_6 = render_coverage([("client", 100, 6, 94)], (100, 6, 94))
        if "6" not in doc_56 or "56" not in doc_56 or meas_6 in doc_56:
            print("self-test: FAILED — could not build the 56-vs-6 trap",
                  file=sys.stderr)
            fail = 1
        else:
            rejected, err = rejects(doc_56 + "\n", meas_6)
            if not rejected or not named(err):
                print("self-test: FAILED — a doc saying 56 passed a measurement "
                      "of 6", file=sys.stderr)
                print(err, file=sys.stderr)
                fail = 1
            else:
                print("self-test: a doc saying 56 does not pass a measurement of 6")

        # The same trap against the live block: shrink the total percentage so
        # a shared digit survives in the prose, and the check still goes red.
        whole, frac = total["pct"].split(".")
        shrunk = (whole[1:] if len(whole) >= 2 else "6") + "." + frac
        shrunk_line = total["line"].replace("**%s %%**" % total["pct"],
                                            "**%s %%**" % shrunk, 1)
        broken = mutate(total["line"], shrunk_line)
        if broken is None:
            print("self-test: FAILED — could not shrink the live percentage",
                  file=sys.stderr)
            fail = 1
        else:
            broken += "\n\nThe prose still says %s.\n" % total["pct"]
            rejected, err = rejects(broken)
            if total["pct"] not in broken or shrunk not in broken or not rejected:
                print("self-test: FAILED — a doc whose block says %s passed a "
                      "measurement of %s because %s still appears elsewhere"
                      % (shrunk, total["pct"], total["pct"]), file=sys.stderr)
                print(err, file=sys.stderr)
                fail = 1
            else:
                print("self-test: a doc whose block says %s is rejected even "
                      "though %s still appears elsewhere" % (shrunk, total["pct"]))

        # The bug class: a landing adds a ported name, the total moves, the
        # doc is left at the old figure. That must be the failure a future
        # lane cannot ship past.
        drifted = _drift_one_ported(result)
        if drifted is None:
            print("self-test: FAILED — cannot build the one-more-ported landing",
                  file=sys.stderr)
            fail = 1
        else:
            new_block = canonical_block(drifted)
            old_n = result["total"]["ported"]
            new_n = drifted["total"]["ported"]
            if new_block == block or new_n != old_n + 1:
                print("self-test: FAILED — the drifted measurement did not move "
                      "the total", file=sys.stderr)
                fail = 1
            else:
                rejected, err = rejects(original, new_block)
                old_mark = "**%d**" % old_n
                new_mark = "**%d**" % new_n
                if (not rejected or old_mark not in err or new_mark not in err
                        or not named(err)):
                    print("self-test: FAILED — a landing that adds a ported name "
                          "and moves the total, with the doc left at the old "
                          "figure, PASSED", file=sys.stderr)
                    print(err, file=sys.stderr)
                    fail = 1
                else:
                    print("self-test: a landing that adds a ported name and moves "
                          "the total, with the doc left at the old figure, is rejected")
                acked = original.replace(block, new_block, 1)
                rejected, err = rejects(acked, new_block)
                if acked == original or rejected:
                    print("self-test: FAILED — updating the doc to the new figure "
                          "did not pass", file=sys.stderr)
                    print(err, file=sys.stderr)
                    fail = 1
                else:
                    print("self-test: a doc updated to the new figure passes")

        if fail:
            print("self-test: failed — the check does not have teeth", file=sys.stderr)
            return 1
        print("self-test: the check rejects every wrong coverage block and "
              "accepts the right one")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--ours-only", action="store_true")
    ap.add_argument("--check", action="store_true",
                    help="fail if the canonical coverage block disagrees with "
                         "the measurement")
    ap.add_argument("--doc", default=CANONICAL_DOC,
                    help="the doc --check reads (default docs/API-AUDIT.md)")
    ap.add_argument("--self-test", action="store_true",
                    help="PR #85's published figures + the rename ledger's teeth, "
                         "and the proof that --check rejects a stale block")
    ap.add_argument("--ours-column", action="store_true",
                    help="census the CLONE-MAP's \"ours\"-column tables (API-AUDIT §7.5)")
    ap.add_argument("--clone-map", default="docs/CLONE-MAP.md",
                    help="the CLONE-MAP to read (--self-test's ledger check, "
                         "--ours-column)")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test(args.clone_map, args.doc)

    if args.ours_column:
        return print_ours_column(args.clone_map)

    if args.ours_only:
        ours, _, _ = surface_index()
        for ns in sorted(ours):
            s = ours[ns]
            print("%-10s types=%-4d fns=%-5d consts=%-4d total=%d%s" %
                  (ns, len(s["types"]), len(s["fns"]), len(s["consts"]),
                   len(s["types"]) + len(s["fns"]) + len(s["consts"]),
                   "  (excluded from coverage)" if ns in EXCLUDED_OUR_NAMESPACES else ""))
        return 0

    result, ours_types, ours_fns = measure()

    if args.json:
        print(json.dumps(result, indent=2))
        return 0

    if args.check:
        return check_doc(args.doc, canonical_block(result))

    print("| | types | fns | consts | total |")
    print("|---|---:|---:|---:|---:|")
    for crate in CRATES:
        t = result["theirs"][crate]
        print("| their `temporalio-%s` | %d | %d | %d | **%d** |" %
              (crate, t["types"], t["fns"], t["consts"], t["total"]))
    tt = result["theirs"]
    print("| **their total** | **%d** | **%d** | **%d** | **%d** |" %
          (sum(tt[c]["types"] for c in CRATES), sum(tt[c]["fns"] for c in CRATES),
           sum(tt[c]["consts"] for c in CRATES), sum(tt[c]["total"] for c in CRATES)))
    for ns in sorted(result["ours"]):
        o = result["ours"][ns]
        print("| our `temporalio.%s` | %d | %d | %d | **%d** |" %
              (ns, o["types"], o["fns"], o["consts"], o["total"]))
    for ns in sorted(result["ours_excluded"]):
        o = result["ours_excluded"][ns]
        print("| our `temporalio.%s` *(excluded — not a ported API surface)* | %d | %d | %d | **%d** |" %
              (ns, o["types"], o["fns"], o["consts"], o["total"]))
    print()
    print(canonical_block(result))
    print()
    tot = result["total"]
    print("**Basis** — every credited name by reason, so no percentage is bare "
          "(2027-01-02, `feat/logged-renames`):")
    print()
    print("| crate | ported | by identifier match | by logged rename |")
    print("|---|---:|---:|---:|")
    for crate in CRATES:
        c = result["coverage"][crate]
        print("| `temporalio-%s` | %d | %d | %d |" %
              (crate, c["ported"], c["by_name"], c["by_logged_rename"]))
    print("| **total** | **%d** | **%d** | **%d** |" %
          (tot["ported"], tot["by_name"], tot["by_logged_rename"]))
    print()
    print("The %d logged renames (upstream → ours carrier; the carrier kind, and "
          "the ledger row carrying file:line on both sides):" % tot["by_logged_rename"])
    print()
    for crate in CRATES:
        for t, carrier in sorted(result["coverage"][crate]["logged_renames"].items()):
            kind = "method" if (carrier not in ours_types and carrier in ours_fns) else "type"
            tag = "audited 2027-01-02" if t in AUDITED_RENAMES else "earlier lane"
            print("- `%s` (%s): `%s` — %s, %s" % (t, crate, carrier, kind, tag))
    return 0


def measure_ours_column(clone_map="docs/CLONE-MAP.md"):
    """Census of the CLONE-MAP's `"ours"`-column tables.

    WHY: docs/API-AUDIT.md §7.5 reports how many parity rows resolve to a test
    in the tree. That number was hand-counted, and it went stale the moment a
    lane added a table — the same lesson tools/count-parity.py teaches for the
    roll-up. This is the mechanical version of that census.

    A table COUNTS when its header row has an `ours` column (case-insensitive)
    — the CLONE-MAP's per-lane parity tables name the port's test in that
    column. A row in such a table is then classified by what its `ours` cell
    says:

      names a test in the tree   the cell contains a `backticked` identifier
                                 (a `Type.method`, a `fn_name`, or a
                                 `live integ: name` leg label) or a `.blood`
                                 file reference
      names a file in the tree   the cell is a prose reference to a file
                                 with no test name in it
      grouping row               the cell reads "same name" / "same" — a row
                                 that stands for a family of legs
      deferred                   the cell is an em-dash (`—`)
      no test and no file        anything else

    The classification is REPORTED, never used to change a verdict: this census
    answers "does every row point at something that exists?", which is what
    §7.5 asserts.
    """
    import re as _re

    with open(clone_map, encoding="utf-8") as fh:
        lines = fh.read().split("\n")

    tables = []
    i = 0
    while i < len(lines):
        if not lines[i].startswith("|"):
            i += 1
            continue
        j = i
        while j < len(lines) and lines[j].startswith("|"):
            j += 1
        block = lines[i:j]
        hdr = [c.strip() for c in block[0].strip().strip("|").split("|")]
        lowered = [h.lower() for h in hdr]
        if "ours" in lowered:
            sep = (len(block) > 1
                   and _re.match(r"^\|[\s:\-|]+\|?$", block[1].strip()) is not None)
            rows = block[2:] if sep else block[1:]
            tables.append({"start": i + 1, "header": hdr,
                           "ours_index": lowered.index("ours"), "rows": rows})
        i = j

    # A TEST NAME in an `ours` cell: a backticked identifier (any length, with
    # a `.` or a `_`), a `.blood` file, or one of the leg labels the live
    # suites use (`live integ: name`, `live: name`).
    TEST_RE = _re.compile(r"`[^`]*[._][^`]*`")
    FILE_RE = _re.compile(r"[A-Za-z0-9_./-]+\.blood")
    LEG_RE = _re.compile(r"\b(live\s+(integ\s+)?|replay:|fake-sdk:|live:)\s*[:\s]")
    # A FILE REFERENCE with no test name in it.
    FILE_ONLY_RE = _re.compile(r"`?[A-Za-z0-9_./-]+\.blood`?")

    counts = {"names a test in the tree": 0,
              "names a file in the tree (a prose reference)": 0,
              'the "ours" cell is a "same name" / "same" grouping row': 0,
              'the "ours" cell is a behavioural description, not a name': 0,
              'deferred (the "ours" cell is an em-dash)': 0,
              "resolved to no test and no file in the tree": 0}
    unresolved = []
    malformed = []
    total_rows = 0
    for t in tables:
        for n, row in enumerate(t["rows"]):
            cells = [c.strip() for c in row.strip().strip("|").split("|")]
            if len(cells) != len(t["header"]):
                # A literal `|` inside a cell (more cells than the header) — the
                # row is genuinely broken, exactly as tools/count-parity.py
                # documents. The cell we read is the LAST one, which is the
                # verdict cell for those tables.
                cell = cells[-1] if cells else ""
                malformed.append((t["start"] + 2 + n, len(cells), len(t["header"])))
            else:
                cell = cells[t["ours_index"]]
            total_rows += 1
            if cell in ("—", "-", "–"):
                counts['deferred (the "ours" cell is an em-dash)'] += 1
            elif cell.strip("*").strip() == "DEFERRED":
                counts['deferred (the "ours" cell is an em-dash)'] += 1
            elif cell.startswith("—") or cell.startswith("- "):
                # An em-dash followed by a note ("— (seam below)") — still a
                # deferral, with the note attached.
                counts['deferred (the "ours" cell is an em-dash)'] += 1
            elif cell.lower().startswith("same"):
                counts['the "ours" cell is a "same name" / "same" grouping row'] += 1
            elif TEST_RE.search(cell) or LEG_RE.search(cell):
                counts["names a test in the tree"] += 1
            elif FILE_ONLY_RE.search(cell):
                counts["names a file in the tree (a prose reference)"] += 1
            elif cell.lower().startswith(("new,", "cashed", "closure returns",
                                          "the same core test")):
                counts['the "ours" cell is a behavioural description, not a name'] += 1
            elif len(cell) > 24 and " " in cell:
                # The Lane-8 stage tables (2c/2d/2e/3/6) name the port's leg
                # by DESCRIBING it — "a cancel job cancels the run and a waiting
                # function observes it" — rather than by naming a test. The row
                # is a real parity row; it just does not carry a test name.
                counts['the "ours" cell is a behavioural description, not a name'] += 1
            else:
                counts["resolved to no test and no file in the tree"] += 1
                unresolved.append((t["start"] + 2 + n, cell[:110], len(cells) != len(t["header"])))
    return {"clone_map": clone_map, "tables": len(tables), "rows": total_rows,
            "unresolved": unresolved, "malformed": malformed, **counts}


def print_ours_column(clone_map="docs/CLONE-MAP.md"):
    m = measure_ours_column(clone_map)
    print("## The CLONE-MAP's \"ours\"-column census — measured from %s" % m["clone_map"])
    print()
    print("| | count |")
    print("|---|---:|")
    print("| tables with an `ours` column | **%d** |" % m["tables"])
    print("| rows in those tables | **%d** |" % m["rows"])
    for k in ("names a test in the tree",
              "names a file in the tree (a prose reference)",
              'the "ours" cell is a "same name" / "same" grouping row',
              'deferred (the "ours" cell is an em-dash)',
              "resolved to no test and no file in the tree"):
        print("| — %s | %d |" % (k, m[k]))
    if m["unresolved"]:
        print()
        print("### Unresolved rows (reported, never dropped)")
        print()
        for (line_no, cell, was_malformed) in m["unresolved"]:
            if was_malformed:
                print("- CLONE-MAP.md:%d — the row is MALFORMED (a literal `|` inside a cell), "
                      "so the cell read is the LAST one (`%s`)" % (line_no, cell))
            else:
                print("- CLONE-MAP.md:%d — `%s`" % (line_no, cell))
    if m["malformed"]:
        print()
        print("### Malformed rows (a literal `|` inside a cell — reported, never dropped)")
        print()
        for (line_no, got, want) in m["malformed"]:
            print("- CLONE-MAP.md:%d — row has %d cells, header has %d" % (line_no, got, want))
    return 0


if __name__ == "__main__":
    sys.exit(main())
