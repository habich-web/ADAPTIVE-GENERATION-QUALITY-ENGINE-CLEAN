"""Summarize deterministic batches without claiming runtime verification."""
from platform_transfer_contract import run

def summarize(results):
    if not results: raise ValueError('empty batch')
    seeds=set()
    revision=results[0]['direct']['revision']
    attempted=covered=0
    unresolved=[]
    for r in results:
        d=r['direct'];seed=d['seed']
        if seed in seeds or d['revision']!=revision or r['promotion_authorized'] is not False or r['status']!='NOT_VERIFIED':
            raise ValueError('inconsistent batch')
        seeds.add(seed)
        if not 0<=r['candidate_routes']<=d['attempted']:
            raise ValueError('invalid count')
        attempted+=d['attempted'];covered+=r['candidate_routes']
        if r['candidate_routes']<d['attempted']:
            unresolved.append(dict(seed=seed,routes=r['unresolved_routes'],missing=d['attempted']-r['candidate_routes']))
    return dict(revision=revision,levels=len(seeds),attempted=attempted,candidate_routes=covered,unresolved_levels=unresolved,status='NOT_VERIFIED',promotion_authorized=False)

if __name__=='__main__':
    import sys,json
    if len(sys.argv)!=2: raise SystemExit('usage: platform_strategy_batch.py PLATFORM_CHECKOUT')
    print(json.dumps(summarize(run(sys.argv[1],range(1,257))),sort_keys=True,allow_nan=False))
