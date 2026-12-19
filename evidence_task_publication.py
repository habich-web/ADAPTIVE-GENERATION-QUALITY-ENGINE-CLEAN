"""Prepare issue drafts without network access or write authorization."""
from evidence_task_plan import REPOSITORIES, plan_tasks

def preview_publication(results, existing):
    return preview_tasks(plan_tasks(results)['tasks'], existing)

def preview_tasks(tasks, existing):
    """Existing is a complete caller-supplied mapping of repo to issue bodies."""
    if set(existing)!=set(REPOSITORIES.values()):
        raise ValueError('both repository inventories required')
    drafts=[]
    for task in tasks:
        repo=task['repository']
        marker='<!-- agqe-task:'+task['task_id']+' -->'
        bodies=existing[repo]
        if not isinstance(bodies,list) or any(not isinstance(x,str) for x in bodies):
            raise ValueError('invalid issue inventory')
        if any(marker in body for body in bodies): continue
        evidence=task['evidence']
        title='AGQE: '+evidence['code'].replace('_',' ').lower()
        if 'seed' in evidence: title+=' (seed '+str(evidence['seed'])+')'
        body=marker+'\n\n'+task['description']+'\n\nRevision: '+evidence['revision']+'\nPriority: '+task['priority']+'\nEvidence remains NOT_VERIFIED; no promotion authorized.'
        if 'baseline_revision' in evidence:
            body+='\nBaseline revision: '+evidence['baseline_revision']
        drafts.append(dict(repository=repo,title=title,body=body,task_id=task['task_id']))
    return dict(drafts=drafts,write_authorized=False,promotion_authorized=False)
