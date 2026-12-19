"""Publish paired regression drafts only with explicit task approval."""
from regression_publication_preview import preview_regressions
from github_publication_gate import publish_preview

def publish_regressions(baseline,candidate,approved_ids,fetch,create_issue):
    return publish_preview(lambda: preview_regressions(baseline,candidate,fetch),approved_ids,create_issue)
