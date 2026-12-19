"""Import one CSV row per completed platform play attempt."""
import csv
import hashlib
import io
from pathlib import Path

FIELDS = ('attempt_id','completed','jumps','landings','falls','collisions')

def load(path):
    with Path(path).open('rb') as f:
        raw = f.read(16*1024*1024+1)
    if len(raw)>16*1024*1024:
        raise ValueError('file too large')
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''), strict=True)
    if not reader.fieldnames or len(set(reader.fieldnames))!=len(reader.fieldnames) or not set(FIELDS)<=set(reader.fieldnames):
        raise ValueError('invalid headers')
    seen=set(); totals=dict.fromkeys(FIELDS[1:],0)
    for row in reader:
        if None in row or any(v is None for v in row.values()):
            raise ValueError('invalid row')
        ident=row['attempt_id'].strip()
        if not ident or ident in seen: raise ValueError('invalid attempt identity')
        seen.add(ident)
        values={k:int(row[k]) for k in FIELDS[1:]}
        if any(v<0 for v in values.values()) or values['completed']>1 or values['landings']>values['jumps']:
            raise ValueError('invalid counters')
        for k,v in values.items(): totals[k]+=v
    n=len(seen)
    if not n: raise ValueError('no attempts')
    return {'sha256':hashlib.sha256(raw).hexdigest(),'attempts':n,'totals':totals,
            'completion':totals['completed']/n,'landing_rate':totals['landings']/totals['jumps'] if totals['jumps'] else None,
            'falls_per_attempt':totals['falls']/n,'collisions_per_attempt':totals['collisions']/n,
            'status':'PASS' if n>=10 and totals['jumps']>=30 else 'NOT_VERIFIED'}
