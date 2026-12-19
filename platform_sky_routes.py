"""Assess alternate independent hops without claiming continuous playability."""
from platform_transfer_ingest import assess_transfers

def assess_sky_routes(raw):
    direct=assess_transfers(raw)
    if raw.get('routeMethod')!='two independent simulated transfers':
        raise ValueError('invalid route method')
    expected={(a['from'],a['to']):a for a in direct['failed'] if a.get('landingSurface',{}).get('kind')=='sky'}
    recoveries=raw.get('recoveries')
    if not isinstance(recoveries,list) or len(recoveries)!=len(expected):
        raise ValueError('missing recovery attempts')
    seen=set()
    reached=0
    unresolved=[]
    for a in recoveries:
        if not isinstance(a,dict) or any(type(a.get(k)) is not int for k in ('from','to','viaSky','frames')):
            raise ValueError('invalid recovery')
        key=(a['from'],a['to'])
        if key not in expected or key in seen or a['viaSky']!=expected[key]['landingSurface']['index'] or not expected[key]['frames']<=a['frames']<=1200 or type(a.get('reached')) is not bool or not isinstance(a.get('reason'),str) or a['reached']!=(a['reason']=='Landed on target'):
            raise ValueError('inconsistent recovery')
        seen.add(key)
        reached+=int(a['reached'])
        if not a['reached']: unresolved.append(dict(a))
    return dict(direct=direct,alternate_attempted=len(recoveries),alternate_reached=reached,
                candidate_routes=direct['landed']+reached,unresolved_recoveries=unresolved,status='NOT_VERIFIED',promotion_authorized=False)
