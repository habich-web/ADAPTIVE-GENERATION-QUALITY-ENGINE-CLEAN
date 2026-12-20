"""Read-only CLI for validating exported factory snapshots."""
import argparse
import json
from pathlib import Path
from partial_evidence import assess_partial

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshots',nargs='+')
    parser.add_argument('--strict-event',action='store_true',help='Validate exact-head CI event evidence')
    parser.add_argument('--report',action='store_true',help='Include diagnostic summary and recommendations')
    args=parser.parse_args(argv)
    if args.strict_event and args.report:
        parser.error('--strict-event cannot be combined with --report')
    results=[]
    for name in args.snapshots:
        try:
            with Path(name).open('rb') as f:
                data=f.read(8*1024*1024+1)
            if len(data)>8*1024*1024: raise ValueError('snapshot too large')
            raw=json.loads(data)
            if not isinstance(raw,dict): raise ValueError('expected object')
            if args.strict_event:
                from factory_event_evidence import assess_event
                if set(raw) != {'factory','head','base','evidence','required_checks'}:
                    raise ValueError('invalid event envelope')
                results.append(assess_event(**raw))
            else:
                results.append(assess_partial(raw))
        except (OSError,ValueError,TypeError,KeyError,OverflowError) as exc:
            results.append(dict(status='INVALID_EVIDENCE',promotion_authorized=False,error=type(exc).__name__))
    output=dict(results=results,promotion_authorized=False)
    if args.report:
        from evidence_report import summarize
        from evidence_advice import recommend
        if any(r['status']=='INVALID_EVIDENCE' for r in results):
            output['report_status']='INVALID_EVIDENCE'
        else:
            try:
                output['summary']=summarize(results)
                output['recommendations']=recommend(results)
                from evidence_task_plan import plan_tasks
                output['task_plan']=plan_tasks(results)
            except ValueError:
                output['report_status']='INVALID_EVIDENCE'
    print(json.dumps(output,allow_nan=False,sort_keys=True))
    if args.strict_event:
        return int(any(r['status'] != 'PASS' for r in results))
    return int(output.get('report_status')=='INVALID_EVIDENCE' or any(r['status']=='INVALID_EVIDENCE' for r in results))

if __name__=='__main__':
    raise SystemExit(main())
