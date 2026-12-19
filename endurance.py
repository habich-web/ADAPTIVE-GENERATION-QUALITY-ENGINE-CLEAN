"""Bounded repeatability checks for offline paired evidence."""
import hashlib
import json
import time
import tracemalloc
from paired_runs import evaluate


def endurance(root, factory, seeds, context, counts=None, *, repeats=3, seconds=60, memory_bytes=128*1024*1024):
    if type(repeats) is not int or not 2 <= repeats <= 100:
        raise ValueError('repeats must be 2–100')
    if not 0 < seconds <= 3600 or not 0 < memory_bytes:
        raise ValueError('invalid budget')
    seeds = tuple(seeds)
    if tracemalloc.is_tracing():
        raise RuntimeError('requires exclusive tracemalloc session')
    start = time.monotonic(); runs = []; status = 'PASS'; reference = None
    tracemalloc.start()
    try:
        for i in range(repeats):
            if time.monotonic()-start >= seconds:
                status = 'NOT_VERIFIED'; break
            try:
                result = evaluate(root, factory, seeds, context, counts)
                digest = hashlib.sha256(json.dumps(result, sort_keys=True, allow_nan=False).encode()).hexdigest()
                state = result['status']
                if reference is None: reference = digest
                elif digest != reference: state = 'FAIL'
            except Exception as exc:
                runs.append(dict(index=i, status='NOT_VERIFIED', error=type(exc).__name__))
                status = 'NOT_VERIFIED'; break
            peak = tracemalloc.get_traced_memory()[1]
            runs.append(dict(index=i,status=state,digest=digest,peak_python_bytes=peak))
            del result
            if state != 'PASS': status = state; break
            if peak > memory_bytes or time.monotonic()-start >= seconds:
                status = 'NOT_VERIFIED'; break
    finally:
        tracemalloc.stop()
    return dict(status=status,runs=runs,requested=repeats,elapsed_seconds=time.monotonic()-start,promotion_authorized=False)
