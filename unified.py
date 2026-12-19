"""Pure evaluation adapter for the existing evolutionary optimizer."""
from analyzers import fps, platform
from balance import balance
from visual import analyze_rgb
from diversity import DiversityArchive

WEIGHTS={'structure': .35, 'balance': .35, 'novelty': .15, 'visual': .15}

class UnifiedQuality:
    def __init__(self, factory, archive):
        if factory not in ('fps','platform') or archive.profile != factory:
            raise ValueError('Factory mismatch')
        self.factory=factory
        # Freeze the reference population throughout an experiment.
        self.archive=DiversityArchive(factory,archive.features,archive.capacity,archive.neighbors)
        self.archive.entries=list(archive.entries)

    def evaluate(self, manifest):
        level=manifest['level']
        if self.factory=='fps':
            # Static analyzer ignores locks; route-based balance checks them.
            static=fps(dict(level,connections=[edge[:2] for edge in level['connections']]))
            structure=(static['reachability']+static['performance_proxy']+static['variety'])/3
        else:
            static=platform(level)
            structure=(static['reachability']+static['route_options'])/2
        pacing=balance(level,self.factory)
        image=analyze_rgb(**manifest['image'])
        novelty=self.archive.novelty(manifest['descriptor'])
        # Modest contrast proxy; no reward for arbitrary brightness or noise.
        visual=min(1,image['contrast']/.3)
        return {'playable':static['playable'] and pacing['playable'],
                'structure':structure,'balance':pacing['balance'],
                'novelty':novelty,'visual':visual,
                'reasons':static['reasons']+([] if pacing['playable'] else [pacing['status']]),
                'warnings':image['warnings']}

    def adapter(self, generator):
        def evaluate(params, seed):
            try:
                return self.evaluate(generator(params,seed))
            except (ValueError, KeyError, TypeError, IndexError, ArithmeticError):
                return {'playable':False,'reasons':['invalid_manifest']}
        return evaluate
