"""Validate bounded independent transfer strategies; never authorize promotion."""
from platform_transfer_ingest import assess_transfers

def assess_strategies(raw):
    direct=assess_transfers(raw)
    if raw.get('routeMethod')!='bounded independent simulated transfers':
        raise ValueError('invalid route method')
    expected={(a['from'],a['to']):a for a in direct['failed'] if (a.get('landingSurface') or {}).get('kind')=='sky'}
    routes=raw.get('routes')
    trials=raw.get('trials')
    if not isinstance(routes,list) or len(routes)!=len(expected) or not isinstance(trials,list):
        raise ValueError('missing routes')
    def validate(a):
        if not isinstance(a,dict) or any(type(a.get(k)) is not int for k in ('from','to','frames')) or type(a.get('reached')) is not bool or not 1<=a['frames']<=500:
            raise ValueError('invalid route')
        via=a.get('via')
        if not isinstance(via,list) or len(via)>4 or any(type(v) is not int or v<0 for v in via) or len(set(via))!=len(via):
            raise ValueError('invalid via')
        return a['from'],a['to']
    seen=set()
    unresolved=set()
    for a in routes:
        key=validate(a)
        if key not in expected or key in seen or not a['via'] or a['via'][0]!=expected[key]['landingSurface']['index']:
            raise ValueError('inconsistent route')
        seen.add(key)
        if not a['reached']: unresolved.add(key)
    needed={(key,dash) for key in unresolved for dash in (0,4,8,12)}
    successful=set()
    for a in trials:
        key=validate(a)
        dash=a.get('dashFrames')
        if type(dash) is not int or (key,dash) not in needed or (dash==0 and a['reached']):
            raise ValueError('inconsistent strategy')
        needed.remove((key,dash))
        if a['reached']: successful.add(key)
    if needed: raise ValueError('missing strategies')
    return dict(direct=direct,candidate_routes=direct['landed']+len(seen-unresolved)+len(successful),
                unresolved_routes=[list(k) for k in sorted(unresolved-successful)],
                strategy_recovered=len(successful),status='NOT_VERIFIED',promotion_authorized=False)
