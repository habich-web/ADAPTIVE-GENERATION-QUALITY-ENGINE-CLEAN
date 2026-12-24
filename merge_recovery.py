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
