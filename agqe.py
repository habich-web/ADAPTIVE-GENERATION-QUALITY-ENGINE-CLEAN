"""Dependency-free evolutionary parameter optimizer; game adapters supply metrics."""
import random, math, json
from dataclasses import dataclass

@dataclass(frozen=True)
class Result:
    valid: bool
    score: float

class Engine:
    def __init__(self, bounds, weights, required, seed=42):
        if not bounds or not weights or any(not math.isfinite(w) or w <= 0 for w in weights.values()):
            raise ValueError('Invalid configuration')
        if any(not math.isfinite(lo) or not math.isfinite(hi) or lo > hi for lo,hi in bounds.values()):
            raise ValueError('Invalid bounds')
        self.bounds, self.weights, self.required = bounds, weights, tuple(required)
        self.rng = random.Random(seed)
        self.archive = []

    def evaluate(self, params, adapter, seeds):
        if not seeds: raise ValueError('No evaluation seeds')
        scores=[]
        for seed in seeds:
            metrics=adapter(dict(params),seed)
            if any(metrics.get(k) is not True for k in self.required): return Result(False,0)
            if any(not isinstance(metrics.get(k),(float,int)) or isinstance(metrics[k],bool) or not math.isfinite(metrics[k]) or not 0 <= metrics[k] <= 1 for k in self.weights): return Result(False,0)
            scores.append(sum(metrics[k]*w for k,w in self.weights.items())/sum(self.weights.values()))
        return Result(True, min(scores)*.3+sum(scores)/len(scores)*.7)

    def sample(self):
        return {k:self.rng.uniform(lo,hi) for k,(lo,hi) in self.bounds.items()}

    def mutate(self,p):
        return {k:min(hi,max(lo,p[k]+self.rng.gauss(0,(hi-lo)*.12))) for k,(lo,hi) in self.bounds.items()}

    def run(self, adapter, train_seeds, validation_seeds, rounds=10, population=16):
        train_seeds,validation_seeds=tuple(train_seeds),tuple(validation_seeds)
        if not train_seeds or not validation_seeds or set(train_seeds)&set(validation_seeds) or rounds<1 or population<2: raise ValueError('Invalid evaluation split or budget')
        pool=[self.sample() for _ in range(population)]
        best=None
        for _ in range(rounds):
            ranked=[(self.evaluate(p,adapter,train_seeds),p) for p in pool]
            ranked.sort(key=lambda x:(x[0].valid,x[0].score),reverse=True)
            elites=[p for r,p in ranked if r.valid][:max(1,population//4)]
            for p in elites:
                r=self.evaluate(p,adapter,validation_seeds)
                self.archive.append({'params':dict(p),'valid':r.valid,'score':r.score})
                if r.valid and (best is None or r.score>best['score']): best=self.archive[-1]
            pool=elites+[self.mutate(self.rng.choice(elites)) if elites and self.rng.random()<.8 else self.sample() for _ in range(population-len(elites))]
        return best

    def save(self,path):
        with open(path,'w',encoding='utf-8') as f: json.dump(self.archive,f,indent=2,allow_nan=False)
