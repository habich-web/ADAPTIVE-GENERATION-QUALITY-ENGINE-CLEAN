"""Compare measured FPS windows only under matching declared conditions."""
import math
from fps_device_context import parse_fps_device_context
from fps_runtime_csv import summarize_fps_csv

def compare_benchmarks(baseline,candidate,baseline_context,candidate_context):
    required={'hardware','scene','resolution','vsync','settings','seed'}
    if not isinstance(baseline_context,dict) or not isinstance(candidate_context,dict) or not required.issubset(baseline_context) or baseline_context!=candidate_context or any(baseline_context[k] is None or baseline_context[k]=='' for k in required):
        raise ValueError('matching benchmark conditions required')
    a,b=summarize_fps_csv(baseline),summarize_fps_csv(candidate)
    if min(a['elapsed_s'],b['elapsed_s'])<30:
        raise ValueError('at least 30 seconds per benchmark required')
    delta=100*(b['average_fps']/a['average_fps']-1)
    if not math.isfinite(delta):
        raise ValueError('nonfinite FPS change')
    rates={k:dict(baseline=a[k]/a['frames'],candidate=b[k]/b['frames']) for k in ('frames_over_33ms','frames_over_50ms')}
    return dict(baseline=a,candidate=b,fps_change_percent=delta,slow_frame_rates=rates,
                observed_fps_drop=delta<=-5,threshold_percent=5,
                status='NOT_VERIFIED',promotion_authorized=False)


def compare_device_captures(baseline, candidate, baseline_log, candidate_log):
    """Compare two CSV streams with their device logs, without authenticating them."""
    old = parse_fps_device_context(baseline_log)
    new = parse_fps_device_context(candidate_log)
    left, right = old['context'], new['context']
    differences = sorted(key for key in left if left[key] != right[key])
    if differences:
        raise ValueError('benchmark conditions differ: ' + ', '.join(differences))
    result = compare_benchmarks(baseline, candidate, left, right)
    result['context'] = dict(left)
    result['renderer_classification'] = old['renderer_classification']
    result['producer_authenticated'] = False
    result['hardware_acceleration_verified'] = False
    result['slow_frame_change_percentage_points'] = {
        key: 100 * (rate['candidate'] - rate['baseline'])
        for key, rate in result['slow_frame_rates'].items()
    }
    return result


def classify_benchmark_flags(baseline_flags, candidate_flags):
    """Classify declared changes, not causal proof or promotion evidence."""
    def validated(flags):
        if not isinstance(flags, (list, tuple)):
            raise ValueError("explicit flag sequence required")
        if any(not isinstance(flag, str) or not flag.startswith("RETRO_FPS_")
               or not flag[10:] or not flag.isascii()
               or not all(c.isupper() or c.isdigit() or c == "_" for c in flag)
               for flag in flags):
            raise ValueError("invalid benchmark flag")
        if len(set(flags)) != len(flags):
            raise ValueError("duplicate benchmark flag")
        return set(flags)
    before, after = validated(baseline_flags), validated(candidate_flags)
    added, removed = sorted(after-before), sorted(before-after)
    count = len(added)+len(removed)
    return dict(added=added, removed=removed, changed_count=count,
                classification=("unchanged" if count == 0 else
                                "isolated" if count == 1 else "combined"),
                status="NOT_VERIFIED", promotion_authorized=False)


def classify_fixed_sweep_report(report):
    """Read explicit flag declarations from a fixed-camera ABBA report."""
    if not isinstance(report, dict) or report.get("mode") != "fixed camera, rendering only":
        raise ValueError("fixed camera report required")
    if report.get("order") != ["off", "on", "on", "off"]:
        raise ValueError("ABBA rotation order required")
    if "baseline_flags" not in report or "flags" not in report:
        raise ValueError("explicit baseline and candidate flags required")
    result = classify_benchmark_flags(report["baseline_flags"], report["flags"])
    result["scope"] = "declared_settings_only"
    return result


def assess_fixed_sweep_outcome(report):
    """Advisory outcome from declared mean frame times, not authenticated evidence."""
    result = classify_fixed_sweep_report(report)
    old, new = report.get("baseline_ms_per_frame"), report.get("lod_ms_per_frame")
    if any(type(v) not in (int, float) or not math.isfinite(v) or v <= 0
           for v in (old, new)):
        raise ValueError("positive finite mean frame times required")
    delta = 100 * (old / new - 1)
    if not math.isfinite(delta):
        raise ValueError("nonfinite FPS change")
    result.update(fps_change_percent=delta, observed_fps_drop=delta <= -5,
                  threshold_percent=5, producer_authenticated=False)
    return result


def fixed_sweep_experiment_key(report):
    """Identity of declared conditions, not proof of authenticity."""
    import re
    result = classify_fixed_sweep_report(report)
    sha = report.get("executable_sha256")
    if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
        raise ValueError("valid executable SHA256 required")
    device, context = report.get("device"), report.get("context")
    if any(not isinstance(v, str) or not v.strip() for v in (device, context)):
        raise ValueError("explicit device and context required")
    frames = report.get("frames_per_run")
    if type(frames) is not int or frames <= 0:
        raise ValueError("positive frame count required")
    return (sha, device, context, frames, tuple(sorted(report["baseline_flags"])),
            tuple(sorted(report["flags"])))


def validate_fixed_sweep_summary(report):
    """Check declared rotation means against summary; no authenticity claim."""
    classify_fixed_sweep_report(report)
    rows = report.get("rotation_metrics")
    if not isinstance(rows, list) or len(rows) != 4:
        raise ValueError("four rotation metrics required")
    def positive(value):
        if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
            raise ValueError("positive finite timing required")
        return value
    means = []
    for row, setting in zip(rows, report["order"]):
        if not isinstance(row, dict) or row.get("setting") != setting:
            raise ValueError("rotation setting mismatch")
        means.append(positive(row.get("mean_ms")))
    old = means[0]/2 + means[3]/2
    new = means[1]/2 + means[2]/2
    for field, expected in (("baseline_ms_per_frame", old), ("lod_ms_per_frame", new)):
        if not math.isclose(positive(report.get(field)), expected, rel_tol=1e-9):
            raise ValueError("summary mean mismatch")
    delta = report.get("frame_time_change_percent")
    if type(delta) not in (int, float) or not math.isfinite(delta) or not math.isclose(
            delta, 100*(new/old-1), rel_tol=1e-9, abs_tol=1e-9):
        raise ValueError("summary change mismatch")
    return dict(summary_consistent=True, producer_authenticated=False, promotion_authorized=False)


def fixed_sweep_ledger_record(report):
    """Serializable advisory record; repeated measurements remain permitted."""
    import hashlib
    import json
    key = fixed_sweep_experiment_key(report)
    validate_fixed_sweep_summary(report)
    outcome = assess_fixed_sweep_outcome(report)
    identity = hashlib.sha256(json.dumps(key, separators=(",", ":"),
                                         ensure_ascii=True).encode("ascii")).hexdigest()
    return dict(schema_version=1, experiment_id=identity,
                executable_sha256=report["executable_sha256"],
                fps_change_percent=outcome["fps_change_percent"],
                observed_fps_drop=outcome["observed_fps_drop"],
                status="NOT_VERIFIED", promotion_authorized=False)


def summarize_fixed_sweep_history(reports):
    """Group validated reports without suppressing confirmation measurements."""
    groups = {}
    for report in reports:
        record = fixed_sweep_ledger_record(report)
        group = groups.setdefault(record["experiment_id"], [])
        group.append(record)
    return [dict(experiment_id=identity, measurements=len(records),
                 observed_drops=sum(r["observed_fps_drop"] for r in records),
                 status="NOT_VERIFIED", promotion_authorized=False)
            for identity, records in sorted(groups.items())]


def save_fixed_sweep_history(path, reports):
    """Atomically replace a caller-owned snapshot of validated advisory records."""
    import json
    import os
    import tempfile
    from pathlib import Path
    records = [fixed_sweep_ledger_record(report) for report in reports]
    target = Path(path)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8",
                                         dir=target.parent, delete=False) as stream:
            temporary = stream.name
            json.dump(dict(schema_version=1, records=records), stream,
                      allow_nan=False, sort_keys=True)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
    finally:
        if temporary is not None and os.path.exists(temporary):
            os.unlink(temporary)
    return len(records)


def fixed_sweep_evidence_id(raw):
    """Identify exact duplicate artifact bytes, not independent measurements."""
    import hashlib
    if not isinstance(raw, bytes) or not raw:
        raise ValueError("nonempty artifact bytes required")
    return hashlib.sha256(raw).hexdigest()


def unique_fixed_sweep_artifacts(artifacts):
    """Preserve first occurrence of exact bytes; do not infer independence."""
    seen = set()
    unique = []
    for raw in artifacts:
        identity = fixed_sweep_evidence_id(raw)
        if identity not in seen:
            seen.add(identity)
            unique.append(raw)
    return unique


def ingest_fixed_sweep_artifacts(artifacts):
    """Validate unique UTF-8 JSON artifacts into advisory ledger records.

    Exact-byte deduplication is not proof of independent measurements or
    producer identity. The caller must bind trusted CI provenance separately.
    """
    import json

    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result

    def invalid_constant(value):
        raise ValueError("nonfinite JSON constant")

    def finite_float(value):
        parsed = float(value)
        if not math.isfinite(parsed):
            raise ValueError("nonfinite JSON number")
        return parsed

    raw_artifacts = []
    for raw in artifacts:
        if len(raw_artifacts) >= 256:
            raise ValueError("too many benchmark artifacts")
        if not isinstance(raw, bytes) or len(raw) > 1024 * 1024:
            raise ValueError("bounded benchmark artifact bytes required")
        raw_artifacts.append(raw)

    records = []
    for raw in unique_fixed_sweep_artifacts(raw_artifacts):
        try:
            report = json.loads(raw.decode("utf-8"),
                                object_pairs_hook=unique_keys,
                                parse_float=finite_float,
                                parse_constant=invalid_constant)
            record = fixed_sweep_ledger_record(report)
        except (UnicodeError, RecursionError, OverflowError) as exc:
            raise ValueError("invalid benchmark JSON") from exc
        record["artifact_sha256"] = fixed_sweep_evidence_id(raw)
        records.append(record)
    return dict(records=records, supplied_artifacts=len(raw_artifacts),
                exact_duplicates=len(raw_artifacts) - len(records),
                producer_authenticated=False, status="NOT_VERIFIED",
                promotion_authorized=False)
