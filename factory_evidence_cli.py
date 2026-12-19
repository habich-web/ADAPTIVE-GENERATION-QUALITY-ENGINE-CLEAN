"""Read-only CLI for validating exported factory snapshots."""
import argparse
import json
from pathlib import Path
from partial_evidence import assess_partial

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshots',nargs='+')
    args=parser.parse_args(argv)
    results=[]
    for name in args.snapshots:
        try:
            with Path(name).open('rb') as f:
                data=f.read(8*1024*1024+1)
            if len(data)>8*1024*1024: raise ValueError('snapshot too large')
            raw=json.loads(data)
            if not isinstance(raw,dict): raise ValueError('expected object')
            results.append(assess_partial(raw))
        except (OSError,ValueError,TypeError,KeyError,OverflowError) as exc:
            results.append(dict(status='INVALID_EVIDENCE',promotion_authorized=False,error=type(exc).__name__))
    print(json.dumps(dict(results=results,promotion_authorized=False),allow_nan=False,sort_keys=True))
    return int(any(r['status']=='INVALID_EVIDENCE' for r in results))

if __name__=='__main__':
    raise SystemExit(main())
