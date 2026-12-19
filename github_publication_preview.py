"""Read-only live issue publication preview."""
from github_issue_inventory import read_inventory
from evidence_task_publication import preview_publication

def live_preview(results, fetch=None):
    return preview_publication(results, read_inventory(fetch))
