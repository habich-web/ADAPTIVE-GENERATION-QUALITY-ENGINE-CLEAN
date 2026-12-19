"""Paired, budgeted experiments; promotion is advisory, never edits game code."""
import math
from dataclasses import dataclass
from agqe import Engine

@dataclass(frozen=True)
class Decision:
    accepted: bool
    reason: str
    baseline: float
    candidate: float
    worst_delta: float

class Experiment:
    def __init__(self, engine: Engine, min_gain=.02, max_loss=.05):
        if not all(math.isfinite(x) and 0 <= x <= 1 for x in (min_gain,max_loss)):
            raise ValueError('Invalid thresholds')
        self.engine=engine
        self.min_gain=min_gain
        self.max_loss=max_loss
        self.used=set()

    def compare(self, adapter, baseline, candidate, seeds):
        seeds=tuple(seeds)
        if len(seeds)<3 or len(set(seeds))!=len(seeds) or self.used.intersection(seeds):
            raise ValueError('Need at least three fresh distinct seeds')
        for p in (baseline,candidate):
            if set(p)!=set(self.engine.bounds) or any(type(p[k]) not in (int,float) or not math.isfinite(p[k]) or not lo<=p[k]<=hi for k,(lo,hi) in self.engine.bounds.items()):
                raise ValueError('Invalid parameters')
        self.used.update(seeds)
        a=[]; b=[]
        for seed in seeds:
            a.append(self.engine.evaluate(baseline,adapter,[seed]))
            b.append(self.engine.evaluate(candidate,adapter,[seed]))
        av=sum(r.score for r in a)/len(a); bv=sum(r.score for r in b)/len(b)
        worst=min(y.score-x.score for x,y in zip(a,b))
        if not all(r.valid for r in b): reason='candidate_invalid'
        elif not all(r.valid for r in a): reason='baseline_invalid_review'
        elif worst < -self.max_loss: reason='seed_regression'
        elif bv-av < self.min_gain: reason='insufficient_gain'
        else: reason='improved'
        return Decision(reason=='improved',reason,av,bv,worst)

    def run(self, adapter, baseline, train, validation, holdout, *, rounds=4,population=8,cache_revision=None):
        train,validation,holdout=map(tuple,(train,validation,holdout))
        splits=list(map(set,(train,validation,holdout)))
        if any(not s or len(s)!=len(t) for s,t in zip(splits,(train,validation,holdout))) or any(splits[i]&splits[j] for i,j in ((0,1),(0,2),(1,2))) or self.used.intersection(set.union(*splits)) or len(holdout)<3:
            raise ValueError('Invalid experiment splits')
        if not 1<=rounds<=100 or not 2<=population<=100 or rounds*population*(len(train)+len(validation))+2*len(holdout)>100000:
            raise ValueError('Invalid experiment budget')
        search_adapter=adapter
        if cache_revision is not None:
            from evaluation_cache import EvaluationCache
            search_adapter=EvaluationCache(adapter,cache_revision)
        result=self.engine.run(search_adapter,train,validation,rounds,population)
        self.used.update(train+validation)
        if result is None:
            self.used.update(holdout)
            return None
        return self.compare(adapter,baseline,result['params'],holdout),result['params']
