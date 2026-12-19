"""Run and independently validate actual chained route exports."""
import json
import subprocess
import sys
from pathlib import Path
from platform_chained_ingest import assess_chained

REV='7b6bbdf23c2fd94e9a9ad2afed92ce3c3ef4ce41'
TOTAL=1024
BATCH_SIZE=32
EXPORT_BATCH="""
const {generate}=require('./generator.js');
const {chainedEvidence}=require('./tools/agqe_transfer_evidence.cjs');
const [revision,...seeds]=process.argv.slice(1);
for(const seed of seeds){
  console.log(JSON.stringify(chainedEvidence(generate(Number(seed)),revision)));
}
"""

def read_batch(root, seeds):
    # Reuse a Node process across a bounded batch, but validate every seed independently.
    raw=subprocess.check_output(
        ['node','-e',EXPORT_BATCH,REV,*map(str,seeds)],
        cwd=root,text=True,timeout=120)
    lines=raw.splitlines()
    if len(lines)!=len(seeds):
        raise ValueError('chained batch row count mismatch')
    results=[]
    for seed,line in zip(seeds,lines):
        evidence=json.loads(line)
        if not isinstance(evidence,dict):
            raise ValueError('invalid chained batch row')
        result=assess_chained(evidence)
        if result['seed']!=seed or result['revision']!=REV:
            raise ValueError('identity mismatch')
        results.append(result)
    return results

def run(root):
    root=Path(root).resolve()
    if subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()!=REV or subprocess.check_output(['git','status','--porcelain'],cwd=root,text=True).strip():
        raise ValueError('clean pinned checkout required')
    results=[]
    for first in range(1,TOTAL+1,BATCH_SIZE):
        seeds=list(range(first,min(first+BATCH_SIZE,TOTAL+1)))
        results.extend(read_batch(root,seeds))
    summary=dict(levels=len(results),completed=sum(r['completed'] for r in results),steps=sum(r['chained_steps'] for r in results),unresolved=[r['seed'] for r in results if not r['completed']],status='NOT_VERIFIED',promotion_authorized=False)
    print(json.dumps(summary,sort_keys=True))
    if summary['levels']!=TOTAL or summary['completed']!=TOTAL:
        raise ValueError('chained coverage regression')
    return summary

if __name__=='__main__':
    run(sys.argv[1])
