"""Bounded search of idealized jump paths; never a runtime verdict."""
from analyzers import number
from jump_candidates import landing_candidates
from jump_collision import path_clear

def search_jump(x,y,g,j,v,target,obstacles,half_width,height,acceleration):
    x,y,g,j,v,a=map(number,(x,y,g,j,v,acceleration))
    if a<=0: raise ValueError('invalid acceleration')
    c=landing_candidates(x,y,g,j,v,target)
    result=dict(status='NOT_VERIFIED',promotion_authorized=False,clear_candidate=False,paths_checked=0)
    if c is None: return result
    n=c['step']
    for direction in (-1,0,1):
        for fraction in (.25,.5,.75,1.):
            px,py,vy,vx=x,y,j,0.
            points=[(px,py)]
            for step in range(n):
                desired=direction*v*fraction
                vx+=max(-a,min(a,desired-vx))
                px+=vx
                vy-=g
                py+=vy
                points.append((px,py))
            if not c['left']<=px<=c['right']: continue
            result['paths_checked']+=1
            if path_clear(points,obstacles,half_width,height):
                result.update(clear_candidate=True,landing_x=px,step=n)
                return result
    return result

def static_route_candidates(platforms,start,goal,g,j,v,obstacles,half_width,height,acceleration):
    if not 2<=len(platforms)<=32: raise ValueError('invalid platform count')
    by_id={p['id']:p for p in platforms}
    if len(by_id)!=len(platforms) or start not in by_id or goal not in by_id or any(p['moving'] is not False for p in platforms):
        raise ValueError('invalid static route')
    # Preserve exact sampled landing position across hops; bounded search.
    queue=[(start,(number(by_id[start]['left'])+number(by_id[start]['right']))/2,[start])]
    examined=0
    while queue and examined<128:
        current,x,route=queue.pop(0)
        if current==goal: return dict(status='NOT_VERIFIED',promotion_authorized=False,candidate_route=route)
        for k,target in by_id.items():
            if k in route: continue
            examined+=1
            result=search_jump(x,by_id[current]['y'],g,j,v,target,obstacles,half_width,height,acceleration)
            if result['clear_candidate']: queue.append((k,result['landing_x'],route+[k]))
            if examined>=128: break
    return dict(status='NOT_VERIFIED',promotion_authorized=False,candidate_route=None)
