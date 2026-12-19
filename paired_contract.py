"""Compare real pinned FPS revisions with a fixed Platform control."""
import json
import sys
from factory_contract_smoke import run, FPS_REV, PLATFORM_REV
from paired_regression import compare
from regression_task_plan import plan_regressions

CANDIDATE_FPS='410eee4d36f18d7ab6a3457b1810e391dd2b0b5f'

if __name__=='__main__':
    if len(sys.argv)!=4:
        raise SystemExit('usage: paired_contract.py BASE_FPS CANDIDATE_FPS PLATFORM')
    baseline=run(sys.argv[1],sys.argv[3],FPS_REV,PLATFORM_REV)
    candidate=run(sys.argv[2],sys.argv[3],CANDIDATE_FPS,PLATFORM_REV)
    result=compare(baseline,candidate)
    result['regression_task_plan']=plan_regressions(baseline,candidate)
    print(json.dumps(result,sort_keys=True,allow_nan=False))
    if result['observed_regression']:
        raise SystemExit(1)
