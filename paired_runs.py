"""Offline paired evidence gate; PASS is not authorization to promote parameters."""
import argparse
import json
from pathlib import Path
from collection import collect
from telemetry import compare


def evaluate(root, factory, seeds, context, counts=None):
    seeds = list(seeds)
    if len(seeds)<3 or len(seeds)>100 or any(type(s) is not int for s in seeds) or len(set(seeds))!=len(seeds):
        raise ValueError('require 3–100 distinct integer seeds')
    if factory not in ('fps','platform') or not isinstance(context,str) or not context.strip():
        raise ValueError('invalid factory or context')
    pairs=[]
    for seed in seeds:
        reasons=[]
        try:
            reports=[]
            for side in ('baseline','candidate'):
                directory=Path(root)/side/str(seed)
                if any(p.is_symlink() for p in (directory,directory.parent)):
                    raise ValueError('symlink run directory')
                reports.append(collect(directory,run_id=f'{side}:{seed}',factory=factory,seed=seed,context=context,
                    fps_counts=counts[side][str(seed)] if factory=='fps' else None))
            a,b=reports
            if any(r['status']!='PASS' for r in reports) or a['screenshot']['original_size']!=b['screenshot']['original_size']:
                status='NOT_VERIFIED'; reasons=['insufficient or incomparable evidence']
            else:
                x,y=a['gameplay'],b['gameplay']
                if factory=='fps':
                    reasons.extend(compare(x['metrics'],y['metrics'])['reasons'])
                else:
                    for k in ('completion','landing_rate'):
                        if y[k]<x[k]-.03: reasons.append(k)
                    for k in ('falls_per_attempt','collisions_per_attempt'):
                        if y[k]>x[k]+.1: reasons.append(k)
                reasons.extend('visual:'+w for w in sorted(set(b['screenshot']['metrics']['warnings'])-set(a['screenshot']['metrics']['warnings'])))
                status='FAIL' if reasons else 'PASS'
            pairs.append(dict(seed=seed,status=status,reasons=reasons,baseline=a,candidate=b))
        except (ValueError,TypeError,KeyError,OSError,ArithmeticError) as exc:
            pairs.append(dict(seed=seed,status='NOT_VERIFIED',reasons=[str(exc)]))
    status=next((s for s in ('FAIL','NOT_VERIFIED') if any(p['status']==s for p in pairs)),'PASS')
    return dict(factory=factory,context=context,status=status,pairs=pairs,promotion_authorized=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root'); p.add_argument('factory',choices=['fps','platform']); p.add_argument('context'); p.add_argument('seeds',type=int,nargs='+'); p.add_argument('--counts',type=Path)
    a=p.parse_args(); result=evaluate(a.root,a.factory,a.seeds,a.context,json.loads(a.counts.read_text()) if a.counts else None)
    print(json.dumps(result,allow_nan=False,indent=2)); return {'PASS':0,'FAIL':1,'NOT_VERIFIED':2}[result['status']]

if __name__=='__main__': raise SystemExit(main())
