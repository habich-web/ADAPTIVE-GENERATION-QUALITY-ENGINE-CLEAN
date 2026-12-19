"""Run the real Platform transfer exporter at a pinned revision."""
import json
import subprocess
import sys
from pathlib import Path
from platform_transfer_ingest import assess_transfers

REV='cc006012a8065659d566581f0f20d404a1ab11b0'
def run(root):
    root=Path(root).resolve()
    if subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()!=REV or subprocess.check_output(['git','status','--porcelain'],cwd=root,text=True).strip():
        raise ValueError('clean pinned Platform checkout required')
    results=[]
    for seed in (1,42,12345):
        raw=subprocess.check_output(['node','-e',
            "const {generate}=require('./generator.js'); const {transferEvidence}=require('./tools/agqe_transfer_evidence.cjs'); console.log(JSON.stringify(transferEvidence(generate(Number(process.argv[1])),process.argv[2])));",
            str(seed),REV],cwd=root,text=True,timeout=60)
        result=assess_transfers(json.loads(raw))
        if result['seed']!=seed or result['revision']!=REV:
            raise ValueError('transfer identity mismatch')
        results.append(result)
    return results

if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('usage: platform_transfer_contract.py PLATFORM_CHECKOUT')
    print(json.dumps(run(sys.argv[1]),sort_keys=True,allow_nan=False))
