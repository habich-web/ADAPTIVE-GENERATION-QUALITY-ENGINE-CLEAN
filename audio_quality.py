"""Objective PCM measurements; not a listening review or release approval."""
import math

def measure_pcm(samples, sample_rate):
    if type(sample_rate) is not int or not 8000 <= sample_rate <= 192000:
        raise ValueError("Invalid sample rate")
    if not isinstance(samples, (list, tuple)) or not 1 <= len(samples) <= 1000000:
        raise ValueError("Invalid sample count")
    if any(type(x) not in (int, float) or not -1 <= x <= 1 for x in samples):
        raise ValueError("Invalid normalized PCM")
    return {"sample_rate": sample_rate, "duration_seconds": len(samples)/sample_rate,
            "peak": max(abs(x) for x in samples),
            "rms": math.sqrt(math.fsum(x*x for x in samples)/len(samples)),
            "full_scale_samples": sum(abs(x)==1 for x in samples),
            "silent": not any(samples),
            "loop_boundary_delta": abs(samples[-1]-samples[0]),
            "promotion_authorized": False}


def cue_coverage(required, available, visual_alternatives):
    """Report missing cues and visual alternatives independently."""
    def validated(values):
        if not isinstance(values, (list, tuple)) or len(values) > 1024:
            raise ValueError("Invalid cue collection")
        if any(not isinstance(x, str) or not x.strip() or len(x) > 128 for x in values):
            raise ValueError("Invalid cue identifier")
        if len(set(values)) != len(values):
            raise ValueError("Duplicate cue identifier")
        return set(values)
    required, available, visual_alternatives = map(validated, (required, available, visual_alternatives))
    return {"missing_audio": sorted(required - available),
            "missing_visual": sorted(required - visual_alternatives),
            "promotion_authorized": False}


def measure_loop_transition(tail, head, sample_rate):
    """Describe the splice between two PCM segments without judging audibility."""
    for segment in (tail, head):
        if not isinstance(segment, (list, tuple)) or len(segment) < 2:
            raise ValueError("Loop transition needs two samples on each side")
        measure_pcm(segment, sample_rate)
    seam_step = head[0] - tail[-1]
    incoming_step = tail[-1] - tail[-2]
    outgoing_step = head[1] - head[0]
    return {"sample_rate": sample_rate,
            "seam_amplitude_delta": abs(seam_step),
            "incoming_step": incoming_step,
            "outgoing_step": outgoing_step,
            "seam_step_deviation": max(abs(seam_step - incoming_step),
                                       abs(outgoing_step - seam_step)),
            "listening_quality": "NOT_VERIFIED",
            "promotion_authorized": False}
