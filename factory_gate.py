"""Offline two-factory release gate. Never grants deployment authorization."""
import argparse
import json
from pathlib import Path
from endurance import endurance


def assess(config):
    if not isinstance(config, dict) or set(config) != {'fps', 'platform'}:
        raise ValueError('exactly two factory configurations required')
    reports = {}
    for factory in ('fps', 'platform'):
        try:
            spec = config[factory]
            result = endurance(spec['root'], factory, spec['seeds'], spec['context'],
                               spec.get('counts'), repeats=spec.get('repeats', 3))
            if result['status'] not in ('PASS', 'FAIL', 'NOT_VERIFIED'):
                raise ValueError('unknown result')
            reports[factory] = result
        except Exception as exc:
            reports[factory] = {'status': 'NOT_VERIFIED', 'error': type(exc).__name__}
    status = next((s for s in ('FAIL', 'NOT_VERIFIED') if any(r['status']==s for r in reports.values())), 'PASS')
    return {'status': status, 'factories': reports, 'promotion_authorized': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('config', type=Path)
    args = parser.parse_args()
    try:
        result = assess(json.loads(args.config.read_text(encoding='utf-8')))
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, OSError, TypeError) as exc:
        print(json.dumps({'status':'NOT_VERIFIED','error':type(exc).__name__,'promotion_authorized':False}))
        return 2
    return {'PASS':0,'FAIL':1,'NOT_VERIFIED':2}[result['status']]

if __name__ == '__main__':
    raise SystemExit(main())
