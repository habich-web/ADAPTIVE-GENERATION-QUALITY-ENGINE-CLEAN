"""Summarize exported development-session records, not coding productivity.

Offline and read-only: accepts record metadata, never fetches an account,
reads conversation text, determines merge eligibility, or promotes work.
"""
import argparse
from datetime import datetime
import json
from pathlib import Path

STATUSES = ("completed", "failed", "no_update", "in_progress")


def _timestamp(value):
    if not isinstance(value, str):
        raise ValueError("timestamp must be an ISO-8601 string")
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise ValueError("timestamp must include timezone")
    return stamp


def summarize(records):
    if not isinstance(records, list):
        raise ValueError("expected list of run records")
    seen = {}
    counts = dict.fromkeys(STATUSES, 0)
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
        identity = (status, start, end)
        if run_id in seen:
            if seen[run_id] != identity:
                raise ValueError("conflicting duplicate run identity")
            continue
        seen[run_id] = identity
        counts[status] += 1
        if end is not None:
            elapsed += (end - start).total_seconds()
            timed += 1
    return {
        "unique_runs": len(seen),
        "status_counts": counts,
        "timed_terminal_runs": timed,
        "recorded_execution_seconds": round(elapsed, 6),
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
