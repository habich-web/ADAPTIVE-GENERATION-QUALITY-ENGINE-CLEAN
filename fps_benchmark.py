"""Import explicit per-frame CSV evidence; never infer frametimes from sector averages."""
import csv
import hashlib
import io
from pathlib import Path
from telemetry import analyze


def load(path, *, frame_column='frame_ms', attempts, completed, deaths=0):
    with Path(path).open('rb') as f:
        raw = f.read(16 * 1024 * 1024 + 1)
    if len(raw) > 16 * 1024 * 1024:
        raise ValueError('benchmark exceeds size limit')
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''))
    fields = reader.fieldnames or []
    if frame_column not in fields or len(set(fields)) != len(fields):
        raise ValueError('missing or ambiguous frame column')
    frames = []
    for row in reader:
        if None in row or any(v is None for v in row.values()):
            raise ValueError('malformed CSV row')
        frames.append(float(row[frame_column]))
    result = analyze(frames, attempts=attempts, completed=completed, deaths=deaths)
    return {'sha256': hashlib.sha256(raw).hexdigest(), 'frame_column': frame_column,
            'metrics': result, 'status': 'PASS' if len(frames) >= 120 else 'NOT_VERIFIED'}
