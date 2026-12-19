"""Route-based balance proxies; no claim of actual player experience."""
from analyzers import number
from routes import fps_route, platform_route

def balance(level, factory):
    if factory not in ('fps','platform'): raise ValueError('Unknown factory')
    result=(fps_route if factory=='fps' else platform_route)(level)
    if result['status']!='reachable':
        return {'playable':False,'status':result['status'],'balance':0.0}
    nodes={r['id']:r for r in level['rooms' if factory=='fps' else 'platforms']}
    route=result['route']; loads=[]; rewards=[]; seen=set()
    for key in route:
        r=nodes[key]; load=number(r['challenge']); reward=number(r['reward'])
        if not 0<=load<=1 or not 0<=reward<=1: raise ValueError('Expected normalized challenge and reward')
        loads.append(load); rewards.append(reward if key not in seen else 0); seen.add(key)
    spikes=[max(0,b-a-.25) for a,b in zip(loads,loads[1:])]
    peak=max(spikes,default=0)
    streak=longest=0
    for load,reward in zip(loads,rewards):
        streak=streak+1 if load>=.6 and reward<.2 else 0
        longest=max(longest,streak)
    pacing=1-min(1,peak/.75)
    relief=1-min(1,longest/4)
    variety=min(1,(max(loads)-min(loads))/.5)
    return {'playable':True,'status':'reachable','balance':.5*pacing+.3*relief+.2*variety,'pacing':pacing,'relief':relief,'variety':variety,'route':route,'longest_unrewarded_streak':longest}
