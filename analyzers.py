"""Conservative static level checks. Inputs are exported level manifests, not engine telemetry."""
from collections import deque
from math import isfinite, sqrt

def number(x):
    if type(x) not in (int,float) or not isfinite(x): raise ValueError('Invalid numeric field')
    return x

def reach(graph,start):
    seen={start}; queue=deque([start])
    while queue:
        for nxt in graph[queue.popleft()]:
            if nxt not in seen: seen.add(nxt); queue.append(nxt)
    return seen

def fps(level, triangle_budget=100000):
    rooms=level['rooms']; graph={r['id']:set() for r in rooms}
    if not rooms or len(graph)!=len(rooms) or number(triangle_budget)<=0: raise ValueError('Invalid rooms or budget')
    for a,b in level['connections']:
        graph[a].add(b); graph[b].add(a)
    start,goal=level['start'],level['goal']
    if start not in graph or goal not in graph: raise ValueError('Unknown endpoint')
    seen=reach(graph,start); reasons=[]
    if goal not in seen: reasons.append('unreachable_goal')
    if any(r.get('geometry_valid') is not True for r in rooms): reasons.append('invalid_geometry')
    counts=[number(r['triangles']) for r in rooms]
    if any(t<0 for t in counts): raise ValueError('Negative triangle count')
    return {'playable':not reasons,'reasons':reasons,'reachability':len(seen)/len(rooms),'performance_proxy':min(1,triangle_budget/max(1,sum(counts))), 'variety':len({r['theme'] for r in rooms})/len(rooms)}

def platform(level):
    # Static, unobstructed, constant-gravity jumps; coordinates use upward-positive Y.
    p=level['platforms']; graph={r['id']:set() for r in p}
    if not p or len(graph)!=len(p): raise ValueError('Invalid platforms')
    g,v,s=map(number,(level['gravity'],level['jump_speed'],level['horizontal_speed']))
    if min(g,v,s)<=0: raise ValueError('Invalid physics')
    for r in p:
        if number(r['left'])>=number(r['right']): raise ValueError('Invalid platform width')
        number(r['y'])
    for a in p:
        for b in p:
            if a is b: continue
            d=v*v-2*g*(b['y']-a['y'])
            if d<0: continue
            t=(v+sqrt(d))/g
            gap=max(0,b['left']-a['right'],a['left']-b['right'])
            if gap<=s*t: graph[a['id']].add(b['id'])
    if level['start'] not in graph or level['goal'] not in graph: raise ValueError('Unknown endpoint')
    seen=reach(graph,level['start']); ok=level['goal'] in seen
    return {'playable':ok,'reasons':[] if ok else ['unreachable_goal'],'reachability':len(seen)/len(p),'route_options':sum(len(x) for x in graph.values())/max(1,len(p)*(len(p)-1))}
