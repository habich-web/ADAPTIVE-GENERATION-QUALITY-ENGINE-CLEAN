"""Offline release evidence validation; never authorizes merging."""
import re
import hashlib
import json

REPOS = {'fps': 'habich-web/RETRO-FPS-FACTORY', 'platform': 'habich-web/RETRO-PLATFORM-FACTORY'}

def digest(report):
    return hashlib.sha256(json.dumps(report, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()

def assess(factory, head, evidence, required_checks):
    result = {'status': 'NOT_VERIFIED', 'promotion_authorized': False}
    try:
        if factory not in REPOS or not re.fullmatch('[0-9a-f]{40}', head):
            return result
        if not required_checks or isinstance(required_checks, str) or any(not isinstance(x,str) or not x for x in required_checks):
            return result
        if evidence['repository'] != REPOS[factory] or evidence['head'] != head:
            return result
        report = evidence['report']
        if digest(report) != evidence['digest'] or report['factory'] != factory or report['head'] != head:
            return result
        checks = evidence['checks']
        if not isinstance(checks, list):
            return result
        seen = {}
        for check in checks:
            name = check['name']
            if name in seen or check['head'] != head:
                return result
            seen[name] = check['conclusion']
        if report['status'] == 'FAIL' or any(seen.get(x) == 'failure' for x in required_checks):
            result['status'] = 'FAIL'
        elif report['status'] == 'PASS' and all(seen.get(x) == 'success' for x in required_checks):
            result['status'] = 'PASS'
    except (KeyError, TypeError, ValueError, AttributeError):
        pass
    return result
