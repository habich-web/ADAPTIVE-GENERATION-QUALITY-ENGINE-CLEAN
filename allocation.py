"""Deterministic successive halving; screening never authorizes promotion."""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class Screening:
    winner: str | None
    evaluations: int
    stages: tuple


def screen(engine, adapter, candidates, seeds, *, budget, factor=2):
    seeds=tuple(seeds)
    if type(budget) is not int or budget<1 or type(factor) is not int or factor<2:
        raise ValueError('Invalid budget or factor')
    if not candidates or not seeds or len(set(seeds))!=len(seeds):
        raise ValueError('Need candidates and distinct seeds')
    if any(not isinstance(k,str) or not k for k in candidates):
        raise ValueError('Invalid candidate identity')
    for p in candidates.values():
        if set(p)!=set(engine.bounds) or any(type(p[k]) not in (int,float) or not math.isfinite(p[k]) or not lo<=p[k]<=hi for k,(lo,hi) in engine.bounds.items()):
            raise ValueError('Invalid parameters')
    active=sorted(candidates); scores={k:[] for k in active}; stages=[]; used=0
    for seed in seeds:
        if not active or used+len(active)>budget: break
        survivors=[]
        for k in active:
            r=engine.evaluate(candidates[k],adapter,[seed]); used+=1
            if r.valid and math.isfinite(r.score):
                scores[k].append(r.score); survivors.append(k)
        survivors.sort(key=lambda k:(-sum(scores[k])/len(scores[k]),k))
        active=survivors[:max(1,math.ceil(len(survivors)/factor))]
        stages.append((seed,tuple(active)))
    return Screening(active[0] if stages and len(active)==1 else None,used,tuple(stages))


def screen_and_compare(experiment, adapter, baseline, candidates, screening_seeds, holdout, *, budget, factor=2):
    screening_seeds,holdout=tuple(screening_seeds),tuple(holdout)
    if len(holdout)<3 or len(set(holdout))!=len(holdout) or set(screening_seeds)&set(holdout) or experiment.used.intersection(screening_seeds+holdout):
        raise ValueError('Need fresh independent holdout')
    if type(budget) is not int or budget<=2*len(holdout):
        raise ValueError('Insufficient total budget')
    experiment.used.update(screening_seeds)
    result=screen(experiment.engine,adapter,candidates,screening_seeds,budget=budget-2*len(holdout),factor=factor)
    decision=None
    if result.winner is not None:
        decision=experiment.compare(adapter,baseline,candidates[result.winner],holdout)
    return result,decision
