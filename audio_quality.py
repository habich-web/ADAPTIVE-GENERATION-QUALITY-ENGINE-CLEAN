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
