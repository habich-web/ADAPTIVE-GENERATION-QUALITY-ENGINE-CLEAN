"""Validate bounded continuous strategy witnesses; not gameplay certification."""
from platform_transfer_ingest import assess_transfers

def assess_witnesses(raw):
    direct=assess_transfers(raw)
    witnesses=raw.get('witnesses')
    if raw.get('routeMethod')!='bounded continuous strategy witnesses' or not isinstance(witnesses,list) or len(witnesses)!=direct['attempted']:
        raise ValueError('invalid witness collection')
    unresolved=[]
    for i,item in enumerate(witnesses):
        if not isinstance(item,dict) or type(item.get('from')) is not int or type(item.get('to')) is not int or item['from']!=i or item['to']!=i+1 or 'witness' not in item:
            raise ValueError('invalid witness identity')
        w=item['witness']
        if w is None:
            unresolved.append([i,i+1])
            continue
        if not isinstance(w,dict) or type(w.get('skyHops')) is not int or w['skyHops'] not in (0,4) or w.get('landingAim') not in ('near','center','far') or type(w.get('dashFrames')) is not int or not 0<=w['dashFrames']<=12 or type(w.get('frames')) is not int or not 1<=w['frames']<=300:
            raise ValueError('invalid strategy witness')
        offset=w.get('startOffset',0)
        if type(offset) is not int or offset not in (0,8,16,24,32,48,64,96) or (offset and w['skyHops']!=4):
            raise ValueError('invalid takeoff offset')
    return dict(direct=direct,candidate_routes=len(witnesses)-len(unresolved),unresolved_routes=unresolved,status='NOT_VERIFIED',promotion_authorized=False)
