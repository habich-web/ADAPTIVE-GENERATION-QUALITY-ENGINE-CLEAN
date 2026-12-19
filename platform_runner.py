"""Local executable adapter. Only run trusted, explicitly selected executables."""
import subprocess
import tempfile
import csv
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
    with tempfile.TemporaryDirectory(prefix='agqe-platform-') as tmp:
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
            return collect(root,run_id=root.name,factory='platform',seed=seed,context=context)
        except (ValueError, OSError, TypeError, KeyError, ImportError, csv.Error):
            return {'status':'NOT_VERIFIED','reason':'invalid or missing evidence'}
