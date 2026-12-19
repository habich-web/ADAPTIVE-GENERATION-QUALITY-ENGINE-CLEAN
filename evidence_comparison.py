"""Compare validated stage reports without granting release authorization."""
def compare_reports(before, after):
    if not isinstance(before,dict) or not isinstance(after,dict):
        raise ValueError('reports must be mappings')
    for report in (before, after):
        if report.get('validation') != 'PASS' or report.get('expected_coverage_checked') is not True:
            raise ValueError('validated explicit coverage required')
    a,b=before.get('cases'),after.get('cases')
    if not isinstance(a,dict) or not isinstance(b,dict):
        raise ValueError('stage cases must be mappings')
    if not a or set(a)!=set(b):
        raise ValueError('identical nonempty stage coverage required')
    changes={}
    for key in sorted(a):
        x,y=a[key],b[key]
        if not isinstance(x,dict) or not isinstance(y,dict):
            raise ValueError('stage entries must be mappings')
        for case in (x,y):
            if type(case.get('completed')) is not bool:
                raise ValueError('completion must be boolean')
            if any(type(case.get(k)) is not int or case[k]<0 for k in ('frames','deaths')):
                raise ValueError('metrics must be nonnegative integers')
        if any(k not in case or case[k] is None for case in (x,y)
               for k in ('identity','profile','policy')):
            raise ValueError('missing stage configuration')
        if any(x[k]!=y[k] for k in ('identity','profile','policy')):
            raise ValueError('incompatible stage configuration')
        changes[key]={'completion_delta':int(y['completed'])-int(x['completed']),
                      'frames_delta':y['frames']-x['frames'],
                      'deaths_delta':y['deaths']-x['deaths']}
    comparable=[k for k in changes if a[k]['completed'] and b[k]['completed']]
    return {'completed_cohort':{'stages':comparable,
                                'comparable':bool(comparable),
                                'frames_delta':sum(changes[k]['frames_delta'] for k in comparable) if comparable else None,
                                'deaths_delta':sum(changes[k]['deaths_delta'] for k in comparable) if comparable else None},
            'status':'NOT_VERIFIED','promotion_authorized':False,
            'regressions':[k for k,v in changes.items() if v['completion_delta']<0],
            'improvements':[k for k,v in changes.items() if v['completion_delta']>0],
            'summary':{'stages':len(changes),
                       'completed_before':sum(int(case['completed']) for case in a.values()),
                       'completed_after':sum(int(case['completed']) for case in b.values()),
                       'frames_delta':sum(v['frames_delta'] for v in changes.values()),
                       'deaths_delta':sum(v['deaths_delta'] for v in changes.values())},
            'metric_trends':{metric:{'increased':[k for k,v in changes.items() if v[metric]>0],
                                      'decreased':[k for k,v in changes.items() if v[metric]<0]}
                             for metric in ('frames_delta','deaths_delta')},
            'changes':changes}

