"""Summarize exported development-session records, not coding productivity.

Offline and read-only: accepts record metadata, never fetches an account,
reads conversation text, determines merge eligibility, or promotes work.
Optional failure metadata is caller-classified, not inferred from raw logs.
Use a distinct stable ID for each attempt (for example workflow-run:attempt),
so repeated exports deduplicate without collapsing separate attempts.
"""
import argparse
from datetime import datetime
import json
import re
from pathlib import Path

STATUSES = ("completed", "failed", "no_update", "in_progress")


def _timestamp(value):
    if not isinstance(value, str):
        raise ValueError("timestamp must be an ISO-8601 string")
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise ValueError("timestamp must include timezone")
    return stamp


FAILURE_REASONS = ("checkout_identity_mismatch", "build_failed", "test_failed",
                   "artifact_missing", "permission_denied", "rate_limit",
                   "timeout", "dependency_unavailable", "empty_proposal", "other")


def _failure_key(record, status):
    if "failure" not in record:
        return None
    failure = record["failure"]
    if status != "failed" or type(failure) is not dict or set(failure) != {
        "factory", "candidate", "head_sha", "base_sha", "check", "reason"
    }:
        raise ValueError("invalid failure metadata")
    factory, candidate = failure["factory"], failure["candidate"]
    if factory not in ("fps", "platform", "agqe") or type(candidate) is not int or not 1 <= candidate <= 2**31 - 1:
        raise ValueError("invalid failure candidate")
    for field in ("head_sha", "base_sha"):
        if not isinstance(failure[field], str) or not re.fullmatch(r"[a-f0-9]{40}", failure[field]):
            raise ValueError("invalid failure SHA")
    check = failure["check"]
    if not isinstance(check, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", check):
        raise ValueError("invalid stable check identifier")
    if failure["reason"] not in FAILURE_REASONS:
        raise ValueError("invalid failure reason")
    return (factory, candidate, failure["head_sha"], failure["base_sha"], check, failure["reason"])


def summarize(records):
    if not isinstance(records, list):
        raise ValueError("expected list of run records")
    seen = {}
    counts = dict.fromkeys(STATUSES, 0)
    failure_counts = {}
    failure_seconds = {}
    failed_elapsed = 0.0
    no_update_elapsed = 0.0
    unclassified_failures = 0
    unclassified_elapsed = 0.0
    elapsed = 0.0
    timed = 0
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("invalid run record")
        run_id = record.get("id")
        status = record.get("recorded_status")
        if not isinstance(run_id, str) or not run_id.strip() or status not in STATUSES:
            raise ValueError("invalid run identity or status")
        start = _timestamp(record.get("started_at"))
        end_value = record.get("completed_at")
        end = _timestamp(end_value) if end_value is not None else None
        if status == "in_progress":
            if end is not None:
                raise ValueError("in-progress run has completion time")
        elif end is None or end < start:
            raise ValueError("terminal run needs nonnegative elapsed time")
        failure_key = _failure_key(record, status)
        identity = (status, start, end, failure_key)
        if run_id in seen:
            if seen[run_id] != identity:
                raise ValueError("conflicting duplicate run identity")
            continue
        seen[run_id] = identity
        counts[status] += 1
        if status == "no_update":
            no_update_elapsed += (end - start).total_seconds()
        if status == "failed":
            duration = (end - start).total_seconds()
            failed_elapsed += duration
            if failure_key is None:
                unclassified_failures += 1
                unclassified_elapsed += duration
            else:
                failure_counts[failure_key] = failure_counts.get(failure_key, 0) + 1
                failure_seconds[failure_key] = failure_seconds.get(failure_key, 0.0) + duration
        if end is not None:
            elapsed += (end - start).total_seconds()
            timed += 1
    return {
        "unique_runs": len(seen),
        "status_counts": counts,
        "timed_terminal_runs": timed,
        "recorded_execution_seconds": round(elapsed, 6),
        "recorded_failed_execution_seconds": round(failed_elapsed, 6),
        "recorded_no_update_execution_seconds": round(no_update_elapsed, 6),
        "unclassified_failed_runs": unclassified_failures,
        "recorded_unclassified_failed_execution_seconds": round(unclassified_elapsed, 6),
        "failure_groups": [
            dict(zip(("factory", "candidate", "head_sha", "base_sha", "check", "reason"), key),
                 failed_runs=count, recorded_execution_seconds=round(failure_seconds[key], 6),
                 advisory="REVIEW_BEFORE_RETRY" if count >= 2 else "FIRST_FAILURE")
            for key, count in sorted(failure_counts.items())
        ],
        "retry_policy_authorized": False,
        "coding_productivity": "NOT_VERIFIED",
        "merge_productivity": "NOT_VERIFIED",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path, help="JSON array of exported run metadata")
    args = parser.parse_args()
    try:
        result = summarize(json.loads(args.records.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError) as exc:
        parser.exit(2, f"Invalid session records: {exc}\n")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
