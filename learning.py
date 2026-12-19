"""Persistent, independently gated evolutionary optimization."""
import json, math, os, tempfile
from pathlib import Path
from agqe import Engine

class LearningEngine(Engine):
    def __init__(self, bounds, weights, required, *, profile, seed=42):
        super().__init__(bounds, weights, required, seed)
        self.profile = profile
        self.history = []
        self.signature = json.loads(json.dumps({'profile':profile,'bounds':bounds,'weights':weights,'required':list(required)}, sort_keys=True))

    def load(self, path):
        data=json.loads(Path(path).read_text(encoding='utf-8'))
        if data['schema']!=1 or data['signature']!=self.signature:
            raise ValueError('Incompatible knowledge archive')
        records=data['history']
        for r in records:
            p=r['params']
            if set(p)!=set(self.bounds) or any(type(p[k]) not in (int,float) or not math.isfinite(p[k]) or not lo<=p[k]<=hi for k,(lo,hi) in self.bounds.items()):
                raise ValueError('Invalid archived parameters')
            if type(r['accepted']) is not bool or any(type(r[k]) not in (int,float) or not math.isfinite(r[k]) or not 0<=r[k]<=1 for k in ('validation','holdout')):
                raise ValueError('Invalid archived result')
        self.history=records

    def save(self,path):
        path=Path(path)
        fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.agqe-')
        try:
            with os.fdopen(fd,'w',encoding='utf-8') as f:
                json.dump({'schema':1,'signature':self.signature,'history':self.history},f,allow_nan=False,indent=2)
                f.flush(); os.fsync(f.fileno())
            os.replace(tmp,path)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)

    def optimize(self,adapter,train,validation,holdout,*,rounds=10,population=16,min_score=.5):
        train,validation,holdout=map(tuple,(train,validation,holdout))
        splits=list(map(set,(train,validation,holdout)))
        if any(not s for s in splits) or any(splits[i]&splits[j] for i,j in ((0,1),(0,2),(1,2))) or rounds<1 or population<2 or not 0<=min_score<=1:
            raise ValueError('Invalid splits or budget')
        # Never reuse a previous holdout as an independent final test.
        used={s for r in self.history for s in r['holdout_seeds']}
        if used.intersection(holdout): raise ValueError('Holdout already used')
        warm=sorted((r for r in self.history if r['accepted']),key=lambda r:r['validation'],reverse=True)
        pool=[dict(r['params']) for r in warm[:population//2]]
        pool += [self.sample() for _ in range(population-len(pool))]
        best=None
        for _ in range(rounds):
            ranked=[(self.evaluate(p,adapter,train),p) for p in pool]
            ranked.sort(key=lambda x:(x[0].valid,x[0].score),reverse=True)
            elites=[p for r,p in ranked if r.valid][:max(1,population//4)]
            for p in elites:
                r=self.evaluate(p,adapter,validation)
                if r.valid and (best is None or r.score>best[0]): best=(r.score,dict(p))
            pool=elites+[self.mutate(self.rng.choice(elites)) if elites and self.rng.random()<.8 else self.sample() for _ in range(population-len(elites))]
        if best is None: return None
        score,p=best
        final=self.evaluate(p,adapter,holdout)
        record={'params':p,'validation':score,'holdout':final.score,'accepted':final.valid and min(score,final.score)>=min_score,'holdout_seeds':list(holdout)}
        self.history.append(record)
        return record
