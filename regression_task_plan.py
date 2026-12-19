"""Produce review-only tasks from paired, validated factory evidence."""
import hashlib
import json
from paired_regression import compare
from evidence_task_plan import REPOSITORIES

def plan_regressions(baseline,candidate):
    report=compare(baseline,candidate)
    tasks=[]
    for change in report['changes']:
        if not change['observed_regression']:
            continue
        identity=dict(factory=change['factory'],revision=change['candidate_revision'],
                      baseline_revision=change['baseline_revision'],seed=change['seed'],
                      code='FPS_GOAL_REACHABILITY_REGRESSION')
        key=hashlib.sha256(json.dumps(identity,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        tasks.append(dict(task_id=key,repository=REPOSITORIES[change['factory']],
                          evidence=identity,priority='high',status='PROPOSED',
                          description='Restore grid exit reachability for the paired seed and verify runtime playability.',
                          write_authorized=False))
    return dict(tasks=tasks,promotion_authorized=False,write_authorized=False)
