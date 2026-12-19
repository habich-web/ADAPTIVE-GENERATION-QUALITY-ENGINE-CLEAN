"""Strict evidence adapter and paired performance gate for integrated cycles."""
from unified import UnifiedQuality
from screenshots import attach_screenshot
from telemetry import analyze, compare
from players import cohort
from integrated import IntegratedFactory
from persistent import PersistentExperiment
from agqe import Engine
from unified import WEIGHTS

class EvidenceQuality(UnifiedQuality):
    def adapter(self, generator):
        def evaluate(params, seed):
            try:
                m=generator(params,seed)
                context=m['measurement_context']
                if not isinstance(context,str) or not context.strip(): raise ValueError('missing context')
                metrics=analyze(**m['telemetry'])
                if metrics['samples']<120: raise ValueError('insufficient frames')
                m=attach_screenshot(m,m['screenshot'])
                result=self.evaluate(m)
                players=cohort(self.factory,m['level'],[seed*16+i for i in range(8)])
                result['balance']=(result['balance']+sum(p['completion'] for p in players.values())/len(players))/2
                return dict(result, telemetry=metrics, measurement_context=context, players=players)
            except (ValueError, KeyError, TypeError, IndexError, ArithmeticError, OSError):
                return {'playable':False,'reasons':['invalid_or_missing_evidence']}
        return evaluate

class EvidenceExperiment(PersistentExperiment):
    def compare(self, adapter, baseline, candidate, seeds):
        observed={}
        def paired(p,s):
            result=dict(adapter(p,s))
            if s not in observed:
                observed[s]=result
            else:
                old=observed[s]
                if not old.get('playable') or not result.get('playable') or old.get('measurement_context')!=result.get('measurement_context') or not old.get('measurement_context') or 'telemetry' not in old or 'telemetry' not in result:
                    result['playable']=False
                elif compare(old['telemetry'],result['telemetry'])['status']!='PASS':
                    result['playable']=False
            return result
        return super().compare(paired,baseline,candidate,seeds)

class EvidenceFactory(IntegratedFactory):
    def __init__(self,factory,archive,bounds,initial,path,revision,generator):
        self.quality=EvidenceQuality(factory,archive)
        self.adapter=self.quality.adapter(generator)
        self.experiment=EvidenceExperiment(Engine(bounds,WEIGHTS,['playable']),path,profile=factory,revision='evidence-v1:'+revision)
        self._initialize_storage(initial)
