"""Run trusted baseline/candidate programs on matched seeds; never promote."""
import argparse
import json
from collection import verify
import fps_runner, platform_runner
from telemetry import compare


def evaluate(factory, baseline, candidate, seeds, context, *, timeout=60, baseline_args=(), candidate_args=()):
    seeds = list(seeds)
    if not 3 <= len(seeds) <= 100 or any(type(s) is not int for s in seeds) or len(set(seeds)) != len(seeds):
        raise ValueError('require 3–100 distinct integer seeds')
    if factory not in ('fps','platform') or not isinstance(context,str) or not context.strip() or not 0 < timeout <= 600:
        raise ValueError('invalid configuration')
    runner = fps_runner.run if factory == 'fps' else platform_runner.run
    pairs = []
    for i, seed in enumerate(seeds):
        reports = {}
        sides = [('baseline',baseline,baseline_args),('candidate',candidate,candidate_args)]
        for side, exe, args in (sides if i%2 == 0 else reversed(sides)):
            try:
                reports[side] = runner(exe, seed=seed, context=context, timeout=timeout, arguments=args)
            except (OSError, ValueError, TypeError):
                reports[side] = {'status':'NOT_VERIFIED','reason':'runner error'}
        a,b = reports['baseline'],reports['candidate']
        status, reasons = 'NOT_VERIFIED', ['missing or incomparable evidence']
        if b.get('status') == 'FAIL':
            status,reasons = 'FAIL',['candidate process failed']
        elif a.get('status') == b.get('status') == 'PASS':
            try:
                if not all(verify(r) and (r['factory'],r['seed'],r['context']) == (factory,seed,context) for r in (a,b)) or a['screenshot']['original_size'] != b['screenshot']['original_size']:
                    raise ValueError('identity mismatch')
                x,y = a['gameplay'],b['gameplay']
                reasons = []
                if factory == 'fps':
                    result = compare(x['metrics'],y['metrics']); reasons.extend(result['reasons'])
                    status = result['status']
                else:
                    reasons.extend(k for k in ('completion','landing_rate') if y[k]<x[k]-.03)
                    reasons.extend(k for k in ('falls_per_attempt','collisions_per_attempt') if y[k]>x[k]+.1)
                    status = 'FAIL' if reasons else 'PASS'
                warnings = sorted(set(b['screenshot']['metrics']['warnings'])-set(a['screenshot']['metrics']['warnings']))
                if warnings:
                    reasons.extend('visual:'+w for w in warnings); status='FAIL'
            except (ValueError,TypeError,KeyError,ArithmeticError):
                status,reasons='NOT_VERIFIED',['invalid evidence']
        pairs.append(dict(seed=seed,status=status,reasons=reasons,**reports))
    status=next((s for s in ('FAIL','NOT_VERIFIED') if any(p['status']==s for p in pairs)),'PASS')
    return dict(factory=factory,context=context,status=status,pairs=pairs,promotion_authorized=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('factory',choices=['fps','platform']); p.add_argument('baseline'); p.add_argument('candidate'); p.add_argument('context'); p.add_argument('seeds',type=int,nargs='+'); p.add_argument('--timeout',type=float,default=60)
    a=p.parse_args(); r=evaluate(a.factory,a.baseline,a.candidate,a.seeds,a.context,timeout=a.timeout)
    print(json.dumps(r,allow_nan=False,indent=2)); return {'PASS':0,'FAIL':1,'NOT_VERIFIED':2}[r['status']]

if __name__=='__main__': raise SystemExit(main())
