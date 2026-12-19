"""Validate partial factory snapshots without authorizing promotion."""
import re
from collections import deque

def assess_partial(raw):
    if raw.get('schema') != 1 or raw.get('factory') not in ('fps','platform') or type(raw.get('seed')) is not int or not re.fullmatch(r'[a-f0-9]{40}',str(raw.get('revision',''))):
        raise ValueError('invalid evidence identity')
    if raw.get('status') != 'NOT_VERIFIED' or raw.get('promotion_authorized') is not False:
        raise ValueError('partial evidence cannot authorize promotion')
    if raw['factory']=='fps':
        t=raw['topology']
        def point(p):
            if len(p)!=2 or any(type(v) is not int for v in p): raise ValueError('invalid cell')
            return tuple(p)
        cells={point(p) for p in t['cells']}
        if len(cells)!=len(t['cells']) or len(cells)>10000: raise ValueError('invalid cells')
        start,goal=point(t['start']),point(t['goal'])
        if start not in cells or goal not in cells: raise ValueError('invalid endpoints')
        expected={frozenset((p,q)) for p in cells for q in ((p[0]+1,p[1]),(p[0],p[1]+1)) if q in cells}
        edges={frozenset((point(a),point(b))) for a,b in t['edges']}
        if edges!=expected or len(edges)!=len(t['edges']): raise ValueError('invalid edges')
        seen={start}; queue=deque([start])
        while queue:
            x,y=queue.popleft()
            for q in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                if q in cells and q not in seen: seen.add(q); queue.append(q)
        if t['reachable_count']!=len(seen) or t['goal_reachable'] is not (goal in seen): raise ValueError('inconsistent reachability')
        metrics={'reachable_count':len(seen),'goal_reachable':goal in seen}
    else:
        from analyzers import number
        g=raw['geometry']; ids=set()
        for p in g['platforms']:
            if not isinstance(p['id'],str) or not p['id'] or p['id'] in ids or p['moving'] is not False or number(p['left'])>=number(p['right']): raise ValueError('invalid static platform')
            number(p['y']); ids.add(p['id'])
        if not 2<=len(ids)<=256 or g['start'] not in ids or g['goal'] not in ids: raise ValueError('invalid endpoints')
        if min(number(g[k]) for k in ('gravity','jump_speed','horizontal_speed'))<=0: raise ValueError('invalid physics')
        count=raw['moving_platform_count']
        if type(count) is not int or count<0: raise ValueError('invalid moving platform count')
        metrics={'static_platform_count':len(ids),'moving_platform_count':count}
        if 'moving_platforms' in raw:
            from moving_motion import motion_bounds
            moving=raw['moving_platforms']
            if not isinstance(moving,list) or len(moving)!=count or count>256:
                raise ValueError('invalid moving platform list')
            bounds=[]
            for platform in moving:
                i=platform['id']
                if not isinstance(i,str) or not i or i in ids:
                    raise ValueError('duplicate or invalid moving platform id')
                ids.add(i)
                bounds.append(dict(id=i,**motion_bounds(platform)))
            metrics['moving_motion_bounds']=bounds
    return dict(factory=raw['factory'],revision=raw['revision'],seed=raw['seed'],status='NOT_VERIFIED',promotion_authorized=False,metrics=metrics)
