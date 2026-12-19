"""Convert validated evidence into deterministic, review-only task proposals."""
import hashlib
import json
from evidence_advice import recommend

REPOSITORIES={'fps':'habich-web/RETRO-FPS-FACTORY','platform':'habich-web/RETRO-PLATFORM-FACTORY'}

def plan_tasks(results):
    tasks=[]
    for a in recommend(results)['advice']:
        identity={k:a[k] for k in ('factory','revision','code','seed') if k in a}
        key=hashlib.sha256(json.dumps(identity,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        tasks.append(dict(task_id=key,repository=REPOSITORIES[a['factory']],evidence=identity,
                          priority=a['priority'],description=a['action'],status='PROPOSED',
                          write_authorized=False))
    return dict(tasks=tasks,promotion_authorized=False,write_authorized=False)
