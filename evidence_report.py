"""Summarize validated partial evidence without claiming game quality."""
from collections import defaultdict

def summarize(results):
    groups=defaultdict(list)
    identities=set()
    for r in results:
        if r['status']!='NOT_VERIFIED' or r['promotion_authorized'] is not False:
            raise ValueError('expected validated partial evidence')
        factory=r['factory']
        if factory not in ('fps','platform'): raise ValueError('unknown factory')
        identity=(factory,r['revision'],r['seed'])
        if identity in identities: raise ValueError('duplicate evidence')
        identities.add(identity)
        groups[(factory,r['revision'])].append(r)
    reports=[]
    for (factory,revision),rows in sorted(groups.items()):
        metrics=[r['metrics'] for r in rows]
        report=dict(factory=factory,revision=revision,seeds=sorted(r['seed'] for r in rows),sample_count=len(rows))
        if factory=='fps':
            counts=[m['reachable_count'] for m in metrics]
            report.update(reachable_cells_min=min(counts),reachable_cells_max=max(counts),
                          reachable_goals=sum(m['goal_reachable'] is True for m in metrics),
                          unreachable_seeds=sorted(r['seed'] for r in rows if r['metrics']['goal_reachable'] is False))
        else:
            for key in ('static_platform_count','moving_platform_count'):
                counts=[m[key] for m in metrics]
                report[key+'_min']=min(counts)
                report[key+'_max']=max(counts)
        reports.append(report)
    return dict(status='NOT_VERIFIED',promotion_authorized=False,reports=reports)
