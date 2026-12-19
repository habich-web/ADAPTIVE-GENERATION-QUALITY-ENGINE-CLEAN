"""Integration smoke test against explicitly supplied factory checkouts."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from partial_evidence import assess_partial

FPS_REV='d9a3a762f853b337ccde060f3a1a34d4a7337a82'
PLATFORM_REV='0f23a1a48503a8d2259baf463e0bf8337683ca60'

def run(fps,platform,fps_rev=FPS_REV,platform_rev=PLATFORM_REV):
    fps,platform=Path(fps).resolve(),Path(platform).resolve()
    for root,rev in ((fps,fps_rev),(platform,platform_rev)):
        actual=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
        if actual!=rev or subprocess.check_output(['git','status','--porcelain'],cwd=root,text=True).strip():
            raise ValueError('factory checkout must be clean and pinned')
    results=[]
    for seed in (1,42,12345):
        raw=subprocess.check_output([sys.executable,'-B','-c',
            'import json,sys; from generate import generate; from agqe_topology import snapshot; s=int(sys.argv[1]); level,goal,_=generate(s,25); print(json.dumps(snapshot(level,goal,s,sys.argv[2])))',
            str(seed),fps_rev],cwd=fps/'generator',text=True,timeout=60)
        results.append(assess_partial(json.loads(raw)))
        raw=subprocess.check_output(['node','-e',
            "const {generate}=require('./generator.js'); const {snapshot}=require('./tools/agqe_geometry.cjs'); console.log(JSON.stringify(snapshot(generate(Number(process.argv[1])),process.argv[2])));",
            str(seed),platform_rev],cwd=platform,text=True,timeout=60)
        results.append(assess_partial(json.loads(raw)))
    if any(r['status']!='NOT_VERIFIED' or r['promotion_authorized'] for r in results):
        raise ValueError('unexpected promotion')
    return results

if __name__=='__main__':
    if len(sys.argv)!=3: raise SystemExit('usage: python factory_contract_smoke.py FPS_CHECKOUT PLATFORM_CHECKOUT')
    from evidence_report import summarize
    from evidence_task_plan import plan_tasks
    results=run(*sys.argv[1:])
    print(json.dumps(dict(results=results,summary=summarize(results),task_plan=plan_tasks(results)),sort_keys=True,allow_nan=False))
