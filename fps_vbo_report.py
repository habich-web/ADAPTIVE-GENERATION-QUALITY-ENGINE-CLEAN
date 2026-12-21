"""Read the FPS Factory CPU/GPU rotation report without authenticating it."""
import math
import re

from fps_device_context import parse_fps_device_context

ORDER = ["cpu", "gpu", "gpu", "cpu"]
FRAMES = 360

def positive(value):
    return type(value) in (int, float) and 0 < value <= 1e100 and math.isfinite(value)

def validate_vbo_report(report, expected_executable_sha256):
    if not isinstance(report, dict):
        raise ValueError("report must be an object")
    if (not isinstance(expected_executable_sha256, str)
            or not re.fullmatch(r"[a-f0-9]{64}", expected_executable_sha256)
            or report.get("executable_sha256") != expected_executable_sha256):
        raise ValueError("executable identity mismatch")
    if (report.get("cache_order") != ORDER or type(report.get("frames_per_run")) is not int
            or report.get("frames_per_run") != FRAMES
            or report.get("mode") != "fixed camera, rendering only"
            or report.get("status") != "NOT_VERIFIED"
            or report.get("visual_equivalence_verified") is not False
            or report.get("promotion_authorized") is not False):
        raise ValueError("invalid comparison scope")
    device, context = report.get("device"), report.get("context")
    if not isinstance(device, str) or not isinstance(context, str):
        raise ValueError("missing device context")
    parsed = parse_fps_device_context(device + "\n" + context)
    if ("mode=fixed-regression" not in context.split() or "seed=18484" not in context.split()
            or parsed["display"]["swap_interval"] != 0):
        raise ValueError("unexpected camera or swap context")
    counts = report.get("architecture_counts")
    if (not isinstance(counts, list) or len(counts) != FRAMES
            or any(type(n) is not int or not 0 <= n <= 2**64-1 for n in counts)
            or not any(counts)):
        raise ValueError("invalid architecture counts")
    totals, medians = report.get("run_ms"), report.get("median_frame_ms")
    if any(not isinstance(series, list) or len(series) != 4 or not all(map(positive, series))
           for series in (totals, medians)):
        raise ValueError("invalid timing series")
    if any(median > total for median, total in zip(medians, totals)):
        raise ValueError("median exceeds total")
    off, on = totals[0]+totals[3], totals[1]+totals[2]
    baseline, candidate = off/(2*FRAMES), on/(2*FRAMES)
    change = 100*(on/off-1)
    if not math.isfinite(change):
        raise ValueError("invalid timing change")
    for key, expected, tolerance in (("baseline_ms_per_frame", baseline, 1e-9),
                                      ("cached_ms_per_frame", candidate, 1e-9),
                                      ("frame_time_change_percent", round(change, 2), 1e-8)):
        value = report.get(key)
        if type(value) not in (int, float) or abs(value) > 1e102 or not math.isfinite(value) or not math.isclose(value, expected, rel_tol=1e-12, abs_tol=tolerance):
            raise ValueError(f"inconsistent {key}")
    counters = report.get("gpu_telemetry")
    if not isinstance(counters, list) or len(counters) != 4 or counters[0] is not None or counters[3] is not None:
        raise ValueError("invalid CPU/GPU telemetry order")
    for record in counters[1:3]:
        keys = {"batches", "hits", "uploaded_bytes", "buffers", "fallbacks"}
        if (not isinstance(record, dict) or set(record) != keys
                or any(type(n) is not int or not 0 <= n <= 2**64-1 for n in record.values())
                or not 0 < record["hits"] <= record["batches"]
                or not 0 < record["buffers"] <= 8192
                or record["uploaded_bytes"] > 64*1024*1024):
            raise ValueError("invalid measured GPU telemetry")
    return {"validation": "PASS", "executable_sha256": expected_executable_sha256,
            "baseline_ms_per_frame": baseline, "gpu_ms_per_frame": candidate,
            "frame_time_change_percent": round(change, 2),
            "gpu_fallbacks": sum(r["fallbacks"] for r in counters[1:3]),
            "renderer_classification": parsed["renderer_classification"],
            "producer_authenticated": False, "hardware_acceleration_verified": False,
            "visual_equivalence_verified": False, "status": "NOT_VERIFIED",
            "promotion_authorized": False}
