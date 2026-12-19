"""Abstract route solvers; not a substitute for engine collision tests."""
from collections import deque
from math import sqrt
from analyzers import number

def fps_route(level, max_states=100000):
    rooms={r['id']:r for r in level['rooms']}
    graph={r:[] for r in rooms}
    for edge in level['connections']:
        a,b=edge[:2]; key=edge[2] if len(edge)>2 else None
        graph[a].append((b,key)); graph[b].append((a,key))
    start,goal=level['start'],level['goal']
    initial=(start,frozenset(rooms[start].get('keys',[])))
    q=deque([initial]); prev={initial:None}
    while q:
        state=q.popleft(); room,keys=state
        if room==goal:
            path=[]
            while state is not None:
                path.append(state[0]); state=prev[state]
            return {'status':'reachable','route':path[::-1],'states':len(prev)}
        for nxt,key in graph[room]:
            if key is not None and key not in keys: continue
            s=(nxt,keys|frozenset(rooms[nxt].get('keys',[])))
            if s not in prev:
                if len(prev)>=max_states: return {'status':'budget_exhausted','route':[],'states':len(prev)}
                prev[s]=state; q.append(s)
    return {'status':'unreachable','route':[],'states':len(prev)}

def platform_route(level):
    """Find a witness route between platform centers, using analytic point jumps.
    Obstacles are closed rectangles; platform surfaces are one-way landing targets.
    Failure means no route in this restricted model, not proof of impossibility.
    """
    p={r['id']:r for r in level['platforms']}
    g,v,s=map(number,(level['gravity'],level['jump_speed'],level['horizontal_speed']))
    if min(g,v,s)<=0: raise ValueError('Invalid physics')
    for r in p.values():
        if number(r['left'])>=number(r['right']): raise ValueError('Invalid width')
        number(r['y'])
    obstacles=level.get('obstacles',[])
    for o in obstacles:
        if number(o['left'])>number(o['right']) or number(o['bottom'])>number(o['top']): raise ValueError('Invalid obstacle')
    def jump(a,b):
        x=(a['left']+a['right'])/2; end=(b['left']+b['right'])/2; y=a['y']
        d=v*v-2*g*(b['y']-y)
        if d<0: return False
        t=(v+sqrt(d))/g; vx=(end-x)/t
        if abs(vx)>s: return False
        for o in obstacles:
            if vx==0:
                if not o['left']<=x<=o['right']: continue
                lo,hi=0,t
            else:
                l,h=sorted(((o['left']-x)/vx,(o['right']-x)/vx)); lo,hi=max(0,l),min(t,h)
                if lo>hi: continue
            height=lambda z:y+v*z-g*z*z/2
            low=min(height(lo),height(hi)); high=height(max(lo,min(hi,v/g)))
            if low<=o['top'] and high>=o['bottom']: return False
        return True
    start,goal=level['start'],level['goal']; p[start]; p[goal]
    q=deque([start]); prev={start:None}
    while q:
        a=q.popleft()
        if a==goal:
            path=[]
            while a is not None: path.append(a); a=prev[a]
            return {'status':'reachable','route':path[::-1]}
        for b in p:
            if b not in prev and jump(p[a],p[b]): prev[b]=a; q.append(b)
    return {'status':'no_witness','route':[]}
