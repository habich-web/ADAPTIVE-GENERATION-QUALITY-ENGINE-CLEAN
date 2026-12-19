"""Read-only publication preview for paired regressions."""
from regression_task_plan import plan_regressions
from evidence_task_publication import preview_tasks
from github_issue_inventory import read_inventory

def preview_regressions(baseline,candidate,fetch=None):
    return preview_tasks(plan_regressions(baseline,candidate)['tasks'],read_inventory(fetch))
