"""Seeded abstract route-following simulations, not actual engine bots."""
from dataclasses import dataclass
from random import Random
from routes import fps_route, platform_route
from analyzers import number

@dataclass(frozen=True)
class Profile:
    skill: float
    exploration: float
    retries: int

PROFILES = {'beginner':Profile(.35,.15,2),'average':Profile(.6,.2,3),
            'expert':Profile(.9,.1,4),'speedrunner':Profile(.85,0,1),
            'explorer':Profile(.65,.8,4),'tester':Profile(.75,1,5)}

def simulate(factory, level, profile, seed):
    if factory not in ('fps','platform') or profile not in PROFILES or type(seed) is not int:
        raise ValueError('invalid simulation identity')
    p=PROFILES[profile]; rng=Random(seed)
    result=(fps_route if factory=='fps' else platform_route)(level)
    if result['status']!='reachable':
        return dict(status=result['status'],completed=False,attempts=0,failures=0,visited=[],exploration_targets=[])
    nodes={r['id']:r for r in level['rooms' if factory=='fps' else 'platforms']}
    challenges={k:number(v.get('challenge',0)) for k,v in nodes.items()}
    if any(not 0<=v<=1 for v in challenges.values()): raise ValueError('invalid challenge')
    route=result['route']; visited=[route[0]]; attempts=failures=0
    for node in route[1:]:
        probability=1-challenges[node]*(1-p.skill)
        for _ in range(p.retries):
            attempts+=1
            if rng.random()<probability:
                visited.append(node); break
            failures+=1
        else: break
    targets=[n for n in sorted(nodes) if n not in route and rng.random()<p.exploration]
    return dict(status='simulated',completed=visited==route,attempts=attempts,failures=failures,visited=visited,exploration_targets=targets)

def cohort(factory, level, seeds):
    seeds=list(seeds)
    if not 1<=len(seeds)<=256 or any(type(s) is not int for s in seeds) or len(set(seeds))!=len(seeds): raise ValueError('invalid seeds')
    report={}
    for name in PROFILES:
        runs=[simulate(factory,level,name,s) for s in seeds]
        report[name]=dict(runs=len(runs),completion=sum(r['completed'] for r in runs)/len(runs),failures=sum(r['failures'] for r in runs),statuses=sorted({r['status'] for r in runs}))
    return report
