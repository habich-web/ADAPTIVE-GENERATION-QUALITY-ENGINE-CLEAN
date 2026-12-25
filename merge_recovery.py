"""Read-only merge recovery advice. Never authorizes or executes a merge."""
def advise_merge_recovery(*, required_checks_passed, merge_http_status,
                          base_changed, changed_files_match, recovery_attempted):
    flags = (required_checks_passed, base_changed, changed_files_match, recovery_attempted)
    if any(type(flag) is not bool for flag in flags):
        raise ValueError("Expected boolean evidence flags")
    if type(merge_http_status) is not int or not 100 <= merge_http_status <= 599:
        raise ValueError("Invalid HTTP status")
    if not required_checks_passed:
        action = "WAIT_FOR_REQUIRED_CHECKS"
    elif merge_http_status != 405:
        action = "INSPECT_MERGE_RESULT"
    elif recovery_attempted:
        action = "ESCALATE_NO_REPEAT"
    elif not base_changed:
        action = "INSPECT_REQUIRED_CHECK_CONTEXT"
    elif not changed_files_match:
        action = "REVIEW_FILE_CONFLICTS"
    else:
        action = "PREPARE_FRESH_BRANCH_AND_RETEST"
    return {"action": action, "merge_authorized": False,
            "preserve_branch_protection": True}


def recovery_attempt_key(repository, pr_number, base_sha, head_sha):
    """Stable identity for an advisory recovery attempt, not merge authority."""
    if type(repository) is not str or repository.count("/") != 1 or any(
        not part or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-._" for c in part)
        for part in repository.split("/")
    ):
        raise ValueError("Invalid repository")
    if type(pr_number) is not int or pr_number <= 0:
        raise ValueError("Invalid pull request number")
    for sha in (base_sha, head_sha):
        if type(sha) is not str or len(sha) != 40 or any(c not in "0123456789abcdef" for c in sha):
            raise ValueError("Invalid commit SHA")
    return (repository.lower(), pr_number, base_sha, head_sha)


def advise_with_recovery_history(*, repository, pr_number, base_sha, head_sha,
                                 history, required_checks_passed, merge_http_status,
                                 base_changed, changed_files_match):
    """Use JSON-compatible prior attempt records; caller owns durable storage."""
    key = recovery_attempt_key(repository, pr_number, base_sha, head_sha)
    if type(history) is not list:
        raise ValueError("Invalid recovery history")
    keys = set()
    for record in history:
        if type(record) is not list or len(record) != 4:
            raise ValueError("Invalid recovery history record")
        keys.add(recovery_attempt_key(*record))
    return advise_merge_recovery(
        required_checks_passed=required_checks_passed,
        merge_http_status=merge_http_status, base_changed=base_changed,
        changed_files_match=changed_files_match, recovery_attempted=key in keys)
