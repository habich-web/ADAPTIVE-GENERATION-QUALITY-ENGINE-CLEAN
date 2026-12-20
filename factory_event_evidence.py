"""Strict identity gate for event-driven factory CI evidence.

This validates metadata identity only; it does not download or inspect artifact bytes
and never authorizes a merge or release.
"""
import re
from release_identity import REPOS, digest

WORKFLOWS = {
    "fps": (".github/workflows/windows.yml", "Windows build and tests", "cathedral-evidence"),
    "platform": (".github/workflows/verify.yml", "Platform prototype checks",
                 "platform-factory-browser-visual-evidence"),
}


def _sha(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value) is not None


def assess_event(factory, head, base, evidence, required_checks):
    """Return PASS only when all event, run, artifact and check identities agree."""
    result = {"status": "NOT_VERIFIED", "promotion_authorized": False}
    try:
        if factory not in REPOS or not _sha(head) or not _sha(base):
            return result
        if not isinstance(required_checks, (list, tuple)) or not required_checks:
            return result
        if any(not isinstance(name, str) or not name.strip() for name in required_checks):
            return result
        if len(set(required_checks)) != len(required_checks):
            return result
        if not isinstance(evidence, dict):
            return result
        if evidence.get("repository") != REPOS[factory] or evidence.get("head") != head:
            return result
        if evidence.get("base") != base or evidence.get("base_ref") != "main":
            return result
        event = evidence.get("event")
        if event == "pull_request":
            pr_number = evidence.get("pull_request")
            if type(pr_number) is not int or pr_number <= 0:
                return result
        elif event == "push":
            if evidence.get("ref") != "refs/heads/main":
                return result
        else:
            return result

        workflow_path, workflow_name, artifact_name = WORKFLOWS[factory]
        run = evidence.get("workflow_run")
        if not isinstance(run, dict):
            return result
        if (type(run.get("id")) is not int or run["id"] <= 0
                or run.get("path") != workflow_path
                or run.get("name") != workflow_name
                or run.get("event") != event
                or run.get("head_sha") != head
                or run.get("status") != "completed"
                or run.get("conclusion") != "success"):
            return result
        if event == "pull_request":
            associations = run.get("pull_requests")
            if not isinstance(associations, list) or sum(
                    isinstance(item, dict)
                    and type(item.get("number")) is int
                    and item.get("number") == pr_number
                    and isinstance(item.get("head"), dict)
                    and item["head"].get("sha") == head
                    and isinstance(item.get("base"), dict)
                    and item["base"].get("sha") == base
                    and item["base"].get("ref") == "main"
                    for item in associations) != 1:
                return result

        artifact = evidence.get("artifact")
        if not isinstance(artifact, dict):
            return result
        if (type(artifact.get("id")) is not int or artifact["id"] <= 0
                or artifact.get("name") != artifact_name
                or artifact.get("expired") is not False
                or type(artifact.get("size_in_bytes")) is not int
                or artifact["size_in_bytes"] <= 0
                or type(artifact.get("workflow_run_id")) is not int
                or artifact.get("workflow_run_id") != run["id"]):
            return result

        report = evidence.get("report")
        if not isinstance(report, dict) or report.get("factory") != factory or report.get("head") != head:
            return result
        if report.get("status") != "PASS" or evidence.get("digest") != digest(report):
            return result

        checks = evidence.get("checks")
        if not isinstance(checks, list):
            return result
        observed = {}
        for check in checks:
            if not isinstance(check, dict):
                return result
            name = check.get("name")
            if not isinstance(name, str) or not name.strip() or name in observed or check.get("head") != head:
                return result
            conclusion = check.get("conclusion")
            if conclusion not in ("success", "failure", "cancelled", "skipped"):
                return result
            observed[name] = conclusion
        if any(observed.get(name) != "success" for name in required_checks):
            result["status"] = "FAIL" if any(observed.get(name) in ("failure", "cancelled") for name in required_checks) else "NOT_VERIFIED"
            return result
        result["status"] = "PASS"
    except (KeyError, TypeError, ValueError, AttributeError):
        pass
    return result
