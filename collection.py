"""Collect a completed run directory; hashes bind evidence to a declared run, not its producer."""
import json
from pathlib import Path
from hashlib import sha256
from screenshots import inspect_screenshot
import fps_benchmark, platform_telemetry


def collect(directory, *, run_id, factory, seed, context, fps_counts=None):
    root = Path(directory).resolve(strict=True)
    if factory not in ('fps', 'platform') or type(seed) is not int or any(not isinstance(x,str) or not x.strip() for x in (run_id,context)):
        raise ValueError('invalid run identity')
    def file(name):
        p = root / name
        if p.is_symlink() or not p.is_file():
            raise ValueError('missing or unsafe evidence: '+name)
        return p
    screenshot = inspect_screenshot(file('screenshot.png'))
    if factory == 'fps':
        if not isinstance(fps_counts,dict): raise ValueError('missing FPS counts')
        metrics = fps_benchmark.load(file('frames.csv'), **fps_counts)
    else:
        metrics = platform_telemetry.load(file('attempts.csv'))
    report = dict(run_id=run_id,factory=factory,seed=seed,context=context,screenshot=screenshot,gameplay=metrics,status=metrics['status'])
    report['digest'] = sha256(json.dumps(report,sort_keys=True,allow_nan=False).encode()).hexdigest()
    return report


def verify(report):
    payload = dict(report)
    digest = payload.pop('digest',None)
    return digest == sha256(json.dumps(payload,sort_keys=True,allow_nan=False).encode()).hexdigest()
