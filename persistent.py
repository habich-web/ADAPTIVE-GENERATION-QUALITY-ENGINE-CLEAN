"""Durable, single-writer experiment journal with category regression gates."""
import json, sqlite3, math
from experiment import Experiment
from dataclasses import asdict

class PersistentExperiment(Experiment):
    def __init__(self, engine, path, *, profile, revision, category_loss=.03, **kwargs):
        super().__init__(engine, **kwargs)
        if not profile or not revision or not 0 <= category_loss <= 1: raise ValueError('Invalid configuration')
        self.category_loss=category_loss
        self.db=sqlite3.connect(path)
        try:
            self.db.execute('CREATE TABLE IF NOT EXISTS metadata (signature TEXT NOT NULL)')
            self.db.execute('CREATE TABLE IF NOT EXISTS seeds (seed INTEGER PRIMARY KEY)')
            self.db.execute('CREATE TABLE IF NOT EXISTS reports (id INTEGER PRIMARY KEY, report TEXT NOT NULL)')
            sig=json.dumps([profile,revision,engine.bounds,engine.weights,engine.required,self.min_gain,self.max_loss,category_loss],sort_keys=True)
            with self.db:
                self.db.execute('BEGIN IMMEDIATE')
                row=self.db.execute('SELECT signature FROM metadata').fetchone()
                if row and row[0]!=sig: raise ValueError('Incompatible journal')
                if not row: self.db.execute('INSERT INTO metadata VALUES (?)',(sig,))
            self.used={r[0] for r in self.db.execute('SELECT seed FROM seeds')}
        except BaseException:
            self.db.close()
            raise
    def reserve(self,seeds):
        if any(type(s) is not int or not -(2**63)<=s<2**63 for s in seeds): raise ValueError('Integer seeds required')
        try:
            with self.db: self.db.executemany('INSERT INTO seeds VALUES (?)',[(s,) for s in seeds])
        except sqlite3.IntegrityError as e: raise ValueError('Seed already reserved') from e
    def compare(self,adapter,baseline,candidate,seeds):
        seeds=tuple(seeds)
        if len(seeds)<3 or len(set(seeds))!=len(seeds): raise ValueError('Invalid seeds')
        self.reserve(seeds)
        observed={}
        def capture(p,s):
            m=adapter(p,s); observed.setdefault(s,[]).append(dict(m)); return m
        d=super().compare(capture,baseline,candidate,seeds)
        losses={k:min((v[1][k]-v[0][k] for v in observed.values()),default=0) for k in self.engine.weights} if d.accepted else {}
        if d.accepted and any(v < -self.category_loss for v in losses.values()):
            from experiment import Decision
            d=Decision(False,'category_regression',d.baseline,d.candidate,d.worst_delta)
        report={'decision':asdict(d),'baseline_params':baseline,'candidate_params':candidate,'seeds':seeds,'category_worst_delta':losses}
        with self.db: self.db.execute('INSERT INTO reports(report) VALUES (?)',(json.dumps(report,allow_nan=False),))
        return d
    def run(self,adapter,baseline,train,validation,holdout,**kwargs):
        train,validation,holdout=map(tuple,(train,validation,holdout))
        if set(train)&set(validation) or (set(train)|set(validation))&set(holdout): raise ValueError('Overlapping splits')
        self.reserve(train+validation)
        result=super().run(adapter,baseline,train,validation,holdout,**kwargs)
        if result is None: self.reserve(holdout)
        return result
    def reports(self):
        return [json.loads(r[0]) for r in self.db.execute('SELECT report FROM reports ORDER BY id')]
    def close(self): self.db.close()
