"""Bounded one-coordinate search; independent holdout; never applies parameters."""
import math
from collection import verify


def search(factory, context, initial, bounds, train, holdout, evaluate, *, fraction=.1, budget=8):
    train, holdout = tuple(train), tuple(holdout)
    if factory not in ('fps','platform') or not isinstance(context,str) or not context.strip(): raise ValueError('identity')
    for seeds in (train,holdout):
        if not 3<=len(seeds)<=100 or any(type(s) is not int for s in seeds) or len(set(seeds))!=len(seeds): raise ValueError('seeds')
    if set(train)&set(holdout): raise ValueError('overlapping seeds')
    if type(budget) is not int or not 1<=budget<=32 or not 0<fraction<=.5 or not initial or set(initial)!=set(bounds): raise ValueError('configuration')
    for k,(lo,hi) in bounds.items():
        if not isinstance(k,str) or not all(type(v) in (int,float) and math.isfinite(v) for v in (lo,hi,initial[k])) or not lo<=initial[k]<=hi or not math.isfinite(hi-lo): raise ValueError('bounds')
    def assess(candidate,seeds):
        try:
            r=evaluate(dict(initial),dict(candidate),seeds)
            if r['factory']!=factory or r['context']!=context or r['status']!='PASS' or sorted(p['seed'] for p in r['pairs'])!=sorted(seeds): return None
            gains=[]
            for p in r['pairs']:
                if p['status']!='PASS': return None
                a,b=p['baseline'],p['candidate']
                if not all(verify(x) and x['status']=='PASS' and (x['factory'],x['context'],x['seed'])==(factory,context,p['seed']) for x in (a,b)): return None
                x,y=a['gameplay'],b['gameplay']
                if factory=='fps':
                    x,y=x['metrics'],y['metrics']; gain=y['fps']/x['fps']-1
                    if y['completion']<x['completion'] or y['deaths_per_attempt']>x['deaths_per_attempt']: return None
                else:
                    gain=y['completion']-x['completion']
                    if any(y[k]>x[k] for k in ('falls_per_attempt','collisions_per_attempt')) or y['landing_rate']<x['landing_rate']: return None
                if not math.isfinite(gain) or gain<0: return None
                gains.append(gain)
            return sum(gains)/len(gains)
        except (ValueError,TypeError,KeyError,ArithmeticError,OSError): return None
    trials=[]; best=None; best_gain=.01
    for k in sorted(bounds):
        lo,hi=bounds[k]
        for direction in (-1,1):
            if len(trials)>=budget: break
            candidate=dict(initial); candidate[k]=min(hi,max(lo,initial[k]+direction*fraction*(hi-lo)))
            if candidate==initial: continue
            gain=assess(candidate,train); trials.append(dict(params=candidate,gain=gain))
            if gain is not None and gain>best_gain: best,best_gain=candidate,gain
    validation=assess(best,holdout) if best is not None else None
    accepted=validation is not None and validation>.01
    return dict(status='PASS' if accepted else 'NOT_VERIFIED',recommended=dict(best if accepted else initial),trials=trials,holdout_gain=validation,promotion_authorized=False)
