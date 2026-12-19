"""Plan review-only tasks from matched measured FPS benchmarks."""
import hashlib
import json
import re
from fps_runtime_comparison import compare_benchmarks
from evidence_task_plan import REPOSITORIES

def plan_fps_runtime(baseline,candidate,baseline_context,candidate_context,baseline_revision,candidate_revision):
    if any(not isinstance(r,str) or not re.fullmatch('[a-f0-9]{40}',r) for r in (baseline_revision,candidate_revision)) or baseline_revision==candidate_revision:
        raise ValueError('distinct pinned revisions required')
    report=compare_benchmarks(baseline,candidate,baseline_context,candidate_context)
    tasks=[]
    if report['observed_fps_drop']:
        context_hash=hashlib.sha256(json.dumps(baseline_context,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
        identity=dict(factory='fps',revision=candidate_revision,baseline_revision=baseline_revision,
                      seed=baseline_context['seed'],code='FPS_RUNTIME_DROP',context_hash=context_hash)
        key=hashlib.sha256(json.dumps(identity,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        tasks.append(dict(task_id=key,repository=REPOSITORIES['fps'],evidence=identity,priority='high',
                          status='PROPOSED',write_authorized=False,
                          description='Repeat matched benchmarks and investigate observed FPS drop of %.2f%%.'%(-report['fps_change_percent'])))
    return dict(tasks=tasks,report=report,write_authorized=False,promotion_authorized=False)
