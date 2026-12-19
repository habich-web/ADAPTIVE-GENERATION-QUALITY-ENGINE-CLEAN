"""Single-host serialized publication entry point; no implicit approval."""
from pathlib import Path
from github_publication_gate import publish_approved
from github_issue_writer import issue_writer

def publish_serialized(results, approved_ids, token, lock_dir, fetch=None, transport=None):
    lock=Path(lock_dir)/'agqe-issue-publication.lock'
    lock.mkdir()  # fail closed if another publisher holds the lock
    try:
        return publish_approved(results,approved_ids,fetch,issue_writer(token,transport))
    finally:
        lock.rmdir()
