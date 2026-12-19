"""Run the real Platform transfer exporter at a pinned revision."""
import json
import subprocess
import sys
from pathlib import Path
from platform_witness_ingest import assess_witnesses

REV='c1e4604c5a8260efe6d1a5f1f9dd1ce041e536c5'
def run(root, seeds=(1,42,12345)):
    seeds=tuple(seeds)
    if not 1<=len(seeds)<=256 or any(type(s) is not int or not 0<=s<=2**32-1 for s in seeds) or len(set(seeds))!=len(seeds):
        raise ValueError('invalid seed batch')
    root=Path(root).resolve()
    if subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()!=REV or subprocess.check_output(['git','status','--porcelain'],cwd=root,text=True).strip():
        raise ValueError('clean pinned Platform checkout required')
    results=[]
    for seed in seeds:
        raw=subprocess.check_output(['node','-e',
            "const {generate}=require('./generator.js'); const {continuousEvidence}=require('./tools/agqe_transfer_evidence.cjs'); console.log(JSON.stringify(continuousEvidence(generate(Number(process.argv[1])),process.argv[2])));",
            str(seed),REV],cwd=root,text=True,timeout=60)
        result=assess_witnesses(json.loads(raw))
        if result['direct']['seed']!=seed or result['direct']['revision']!=REV:
            raise ValueError('transfer identity mismatch')
        results.append(result)
    return results

if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('usage: platform_transfer_contract.py PLATFORM_CHECKOUT')
    print(json.dumps(run(sys.argv[1]),sort_keys=True,allow_nan=False))
