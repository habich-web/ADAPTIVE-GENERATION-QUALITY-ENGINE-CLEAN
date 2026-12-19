"""Comparable frame timing and gameplay evidence, independent of engine."""
import math
from statistics import mean

def analyze(frames_ms, *, attempts, completed, deaths=0):
    frames = list(frames_ms)
    if not frames or any(type(x) not in (int,float) or not math.isfinite(x) or x <= 0 for x in frames):
        raise ValueError('positive finite frame durations required')
    if any(type(x) is not int or x < 0 for x in (attempts, completed, deaths)) or not attempts or completed > attempts:
        raise ValueError('invalid gameplay counters')
    ordered = sorted(frames)
    p99 = ordered[math.ceil(.99*len(ordered))-1]
    return dict(samples=len(frames), duration_ms=sum(frames), fps=1000/mean(frames), p99_ms=p99,
                slow_fraction=sum(x>50 for x in frames)/len(frames), completion=completed/attempts,
                deaths_per_attempt=deaths/attempts)

def compare(baseline, candidate, *, min_samples=120):
    """Conservative independent gates; caller must match hardware and workload."""
    if min(baseline['samples'],candidate['samples']) < min_samples:
        return {'status':'NOT_VERIFIED','reasons':['insufficient frames']}
    reasons=[]
    for key, limit, higher in [('fps',.05,True),('p99_ms',.10,False)]:
        b,c=baseline[key],candidate[key]
        if (c < b*(1-limit) if higher else c > b*(1+limit)):
            reasons.append(key)
    if candidate['slow_fraction'] > baseline['slow_fraction']+.02: reasons.append('slow_fraction')
    if candidate['completion'] < baseline['completion']-.03: reasons.append('completion')
    return {'status':'FAIL' if reasons else 'PASS','reasons':reasons}
