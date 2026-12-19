"""Publish only explicitly approved, freshly recomputed issue drafts."""
from github_publication_preview import live_preview

def publish_approved(results, approved_ids, fetch, create_issue):
    return publish_preview(lambda: live_preview(results,fetch), approved_ids, create_issue)

def publish_preview(preview, approved_ids, create_issue):
    if not isinstance(approved_ids,(list,tuple)) or len(approved_ids)>20 or any(not isinstance(i,str) for i in approved_ids):
        raise ValueError('invalid approval list')
    approved=set(approved_ids)
    if len(approved)!=len(approved_ids): raise ValueError('duplicate approval')
    drafts=preview()['drafts']
    by_id={d['task_id']:d for d in drafts}
    if not approved.issubset(by_id): raise ValueError('approval stale or unknown')
    published=[]
    for key in sorted(approved):
        # Refresh before each write; this is not an atomic cross-process lock.
        fresh={d['task_id']:d for d in preview()['drafts']}
        if key not in fresh: continue
        d=fresh[key]
        receipt=create_issue(d['repository'],d['title'],d['body'])
        published.append(dict(task_id=key,receipt=receipt))
    return dict(published=published,promotion_authorized=False)
