"""Bounded repeatable triage of paired experiment reports; no automatic fixes."""
import hashlib
import json
from collections import Counter


def discover(factory, context, seeds, evaluate, *, repeats=3):
    seeds=tuple(seeds)
    if factory not in ('fps','platform') or not isinstance(context,str) or not context.strip() or not 3<=len(seeds)<=100 or any(type(s) is not int for s in seeds) or len(set(seeds))!=len(seeds) or type(repeats) is not int or not 2<=repeats<=5:
        raise ValueError('invalid discovery configuration')
    counts=Counter(); incomplete=False
    for _ in range(repeats):
        report=evaluate(factory,context,seeds)
        if report['factory']!=factory or report['context']!=context or sorted(p['seed'] for p in report['pairs'])!=sorted(seeds):
            raise ValueError('report identity mismatch')
        for p in report['pairs']:
            status=p['status']
            if status not in ('PASS','FAIL','NOT_VERIFIED'): raise ValueError('invalid status')
            if status=='PASS': continue
            incomplete |= status=='NOT_VERIFIED'
            candidate=p.get('candidate',{})
            if candidate.get('reason')=='timeout': kind='timeout'
            elif candidate.get('reason')=='nonzero exit': kind='process_failure'
            elif status=='NOT_VERIFIED': kind='missing_evidence'
            else: kind='regression'
            reasons=p.get('reasons',[])
            if not isinstance(reasons,list) or any(not isinstance(r,str) for r in reasons): raise ValueError('invalid reasons')
            counts[(p['seed'],kind,tuple(sorted(set(reasons))))]+=1
    findings=[]
    for (seed,kind,reasons),n in sorted(counts.items()):
        identity=[factory,context,seed,kind,reasons]
        findings.append(dict(id=hashlib.sha256(json.dumps(identity).encode()).hexdigest(),seed=seed,kind=kind,reasons=list(reasons),occurrences=n,repeats=repeats,reproduced=n>=2,priority='high' if kind in ('timeout','process_failure') else 'medium'))
    return dict(factory=factory,context=context,findings=findings,status='FAIL' if any(f['kind'] in ('process_failure','regression') for f in findings) else 'NOT_VERIFIED' if incomplete else 'PASS',promotion_authorized=False)
