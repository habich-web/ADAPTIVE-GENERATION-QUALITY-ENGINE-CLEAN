"""Single-writer orchestration of durable quality experiments and parameter promotion."""
from agqe import Engine
from unified import UnifiedQuality, WEIGHTS
from persistent import PersistentExperiment
from promotion import ParameterHistory
from continuous import CycleQueue

class IntegratedFactory:
    def __init__(self, factory, archive, bounds, initial, path, revision, generator):
        self.quality = UnifiedQuality(factory, archive)
        self.adapter = self.quality.adapter(generator)
        self.experiment = PersistentExperiment(Engine(bounds, WEIGHTS, ['playable']), path, profile=factory, revision=revision)
        self._initialize_storage(initial)

    def _initialize_storage(self, initial):
        try:
            self.history = ParameterHistory(self.experiment, initial)
            self.queue = CycleQueue(self.experiment)
        except BaseException:
            self.experiment.close()
            raise

    def enqueue(self, train, validation, holdout, *, rounds=4, population=8):
        train, validation, holdout = map(list, (train, validation, holdout))
        seeds = train + validation + holdout
        if not train or not validation or len(holdout)<3 or any(type(s) is not int for s in seeds) or len(set(seeds)) != len(seeds):
            raise ValueError('Invalid seed splits')
        if type(rounds) is not int or type(population) is not int or not 1<=rounds<=100 or not 2<=population<=100:
            raise ValueError('Invalid search budget')
        cost = rounds*population*(len(train)+len(validation))+2*len(holdout)
        if cost>100000: raise ValueError('Search too large')
        return self.queue.enqueue(dict(train=train,validation=validation,holdout=holdout,rounds=rounds,population=population),cost)

    def _cycle(self, payload):
        version, baseline = self.history.current()
        result = self.experiment.run(self.adapter, baseline, **payload)
        if result is None: return {'status':'no_candidate','version':version}
        decision, candidate = result
        if not decision.accepted: return {'status':decision.reason,'version':version}
        if candidate == baseline: return {'status':'unchanged','version':version}
        report_id = self.experiment.db.execute('SELECT MAX(id) FROM reports').fetchone()[0]
        new_version, _ = self.history.promote(report_id, expected_version=version)
        return {'status':'promoted','version':new_version,'report_id':report_id}

    def run(self, budget):
        return self.queue.run(self._cycle, budget)

    def close(self): self.experiment.close()
