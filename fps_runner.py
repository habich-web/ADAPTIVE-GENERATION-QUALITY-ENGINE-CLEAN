"""Local executable adapter. Only run trusted, explicitly selected executables."""
import json
import subprocess
import tempfile
from pathlib import Path
from collection import collect


def run(executable, *, seed, context, timeout=60, arguments=()):
    if type(seed) is not int or not isinstance(context,str) or not context.strip():
        raise ValueError('invalid identity')
    if not 0 < timeout <= 600:
        raise ValueError('invalid timeout')
    exe = Path(executable).resolve(strict=True)
    if not exe.is_file():
        raise ValueError('not an executable file')
    with tempfile.TemporaryDirectory(prefix='agqe-fps-') as tmp:
        root = Path(tmp)
        try:
            result = subprocess.run([str(exe), *arguments, '--agqe-seed', str(seed), '--agqe-output', tmp], cwd=exe.parent, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout, shell=False)
        except subprocess.TimeoutExpired:
            return {'status':'NOT_VERIFIED','reason':'timeout'}
        except OSError:
            return {'status':'NOT_VERIFIED','reason':'launch failed'}
        if result.returncode:
            return {'status':'FAIL','reason':'nonzero exit','exit_code':result.returncode}
        try:
            p = root / 'counts.json'
            if p.is_symlink() or not p.is_file(): raise ValueError('unsafe counts')
            with p.open('rb') as f: raw = f.read(4097)
            if len(raw)>4096: raise ValueError('oversized counts')
            counts = json.loads(raw)
            if not isinstance(counts,dict) or set(counts) != {'attempts','completed','deaths'} or any(type(v) is not int for v in counts.values()): raise ValueError('invalid counts')
            return collect(root,run_id=root.name,factory='fps',seed=seed,context=context,fps_counts=counts)
        except (ValueError, OSError, TypeError, KeyError, ImportError):
            return {'status':'NOT_VERIFIED','reason':'invalid or missing evidence'}
