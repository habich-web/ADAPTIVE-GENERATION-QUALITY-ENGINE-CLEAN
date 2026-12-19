"""Compare matching partial evidence without inferring overall quality."""
from evidence_report import summarize

def compare(baseline, candidate):
    summarize(baseline)
    summarize(candidate)
    def index(rows):
        out={}
        for row in rows:
            key=(row['factory'],row['seed'])
            if key in out: raise ValueError('ambiguous revision')
            out[key]=row
        return out
    old,new=index(baseline),index(candidate)
    if not old or old.keys()!=new.keys():
        raise ValueError('paired factory and seed coverage required')
    changes=[]
    for key in sorted(old):
        a,b=old[key],new[key]
        m,n=a['metrics'],b['metrics']
        if key[0]=='fps':
            delta=n['reachable_count']-m['reachable_count']
            regression=m['goal_reachable'] is True and n['goal_reachable'] is False
            metrics=dict(reachable_cells_delta=delta,goal_before=m['goal_reachable'],goal_after=n['goal_reachable'])
        else:
            regression=False
            metrics={k+'_delta':n[k]-m[k] for k in ('static_platform_count','moving_platform_count')}
        changes.append(dict(factory=key[0],seed=key[1],baseline_revision=a['revision'],candidate_revision=b['revision'],metrics=metrics,observed_regression=regression))
    return dict(status='NOT_VERIFIED',promotion_authorized=False,observed_regression=any(c['observed_regression'] for c in changes),changes=changes)
