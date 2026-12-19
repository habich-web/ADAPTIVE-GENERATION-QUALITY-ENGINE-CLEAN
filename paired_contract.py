"""Compare real pinned FPS revisions and Platform revisions."""
import json
import sys
from factory_contract_smoke import run, FPS_REV, PLATFORM_REV
from paired_regression import compare
from regression_task_plan import plan_regressions

CANDIDATE_FPS='410eee4d36f18d7ab6a3457b1810e391dd2b0b5f'

BASELINE_PLATFORM='69efd0a856f4992ec2fa0ea9b2c09c68c1bb895d'

if __name__=='__main__':
    if len(sys.argv)!=5:
        raise SystemExit('usage: paired_contract.py BASE_FPS CANDIDATE_FPS BASE_PLATFORM CANDIDATE_PLATFORM')
    baseline=run(sys.argv[1],sys.argv[3],FPS_REV,BASELINE_PLATFORM)
    candidate=run(sys.argv[2],sys.argv[4],CANDIDATE_FPS,PLATFORM_REV)
    result=compare(baseline,candidate)
    result['regression_task_plan']=plan_regressions(baseline,candidate)
    print(json.dumps(result,sort_keys=True,allow_nan=False))
    if result['observed_regression']:
        raise SystemExit(1)
