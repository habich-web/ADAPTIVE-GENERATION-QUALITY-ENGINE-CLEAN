"""Run and independently validate actual chained route exports."""
import json
import subprocess
import sys
from pathlib import Path
from platform_chained_ingest import assess_chained
REV='7b6bbdf23c2fd94e9a9ad2afed92ce3c3ef4ce41'
def run(root):
    root=Path(root).resolve()
    if subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()!=REV or subprocess.check_output(['git','status','--porcelain'],cwd=root,text=True).strip():
        raise ValueError('clean pinned checkout required')
    results=[]
    for seed in range(1,1025):
        raw=subprocess.check_output(['node','-e',"const {generate}=require('./generator.js'); const {chainedEvidence}=require('./tools/agqe_transfer_evidence.cjs'); console.log(JSON.stringify(chainedEvidence(generate(Number(process.argv[1])),process.argv[2])));",str(seed),REV],cwd=root,text=True,timeout=60)
        result=assess_chained(json.loads(raw))
        if result['seed']!=seed or result['revision']!=REV: raise ValueError('identity mismatch')
        results.append(result)
    summary=dict(levels=len(results),completed=sum(r['completed'] for r in results),steps=sum(r['chained_steps'] for r in results),unresolved=[r['seed'] for r in results if not r['completed']],status='NOT_VERIFIED',promotion_authorized=False)
    print(json.dumps(summary,sort_keys=True))
    if summary['completed']!=1024: raise ValueError('chained coverage regression')
    return summary
if __name__=='__main__':
    run(sys.argv[1])
