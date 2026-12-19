"""Read bounded Platform Factory browser playtester archives without extracting them.

The digest binds bytes to caller-supplied metadata, not to an authenticated producer.
A consistent individual stage result is not a full campaign or release authorization.
"""
import argparse
import csv
import hashlib
import io
import json
import math
import re
from pathlib import Path
from zipfile import ZipFile, BadZipFile

MAX_ARCHIVE=16*1024*1024
MAX_SUMMARY=1024*1024
MAX_CASES=128
FIELDS=('attempt_id','completed','jumps','landings','falls','collisions')
HERO_HEALTH={'strider':3,'skybound':3,'bulwark':5}
THEMES={'forest','ember','twilight'}
PROFILES={'precision','momentum','explorer'}
OUTCOMES={'COMPLETED','STUCK','FRAME_LIMIT','DEATH_LIMIT'}

def require(condition,message):
    if not condition:
        raise ValueError(message)

def integer(value,minimum=0,maximum=2**32-1):
    return type(value) is int and minimum<=value<=maximum

def read_member(archive,name,limit):
    info=archive.getinfo(name)
    require(not info.is_dir() and info.file_size<=limit,'oversized evidence member')
    with archive.open(info) as member:
        data=member.read(limit+1)
    require(len(data)<=limit,'oversized evidence member')
    return data

def decode_json(data):
    def pairs(items):
        obj={}
        for key,value in items:
            require(key not in obj,'duplicate JSON field')
            obj[key]=value
        return obj
    def invalid(value):
        raise ValueError('non-finite JSON value')
    def finite_float(value):
        parsed=float(value)
        require(math.isfinite(parsed),'non-finite JSON value')
        return parsed
    return json.loads(data,object_pairs_hook=pairs,parse_constant=invalid,parse_float=finite_float)

def assess_case(raw):
    require(isinstance(raw,dict) and raw.get('kind')=='bounded-input-only-stage-attempt'
            and raw.get('full_campaign_verified') is False,'invalid stage scope')
    identity=raw.get('identity')
    require(isinstance(identity,dict),'missing identity')
    hero,theme,seed=identity.get('heroClass'),identity.get('theme'),identity.get('seed')
    require(isinstance(hero,str) and hero in HERO_HEALTH and isinstance(theme,str)
            and theme in THEMES and integer(seed),'invalid stage identity')
    result,snap=raw.get('result'),raw.get('snapshot')
    require(isinstance(result,dict) and isinstance(snap,dict),'missing result or snapshot')
    status=result.get('status')
    require(isinstance(status,str) and status in OUTCOMES and isinstance(result.get('policy'),str)
            and bool(re.fullmatch(r'route-sentinel-v[1-9]\d*',result['policy'])),'invalid outcome')
    completed=status=='COMPLETED'
    steps=result.get('steps')
    require(result.get('completed') is completed and raw.get('full_stage_verified') is completed
            and integer(steps,1,5000) and integer(result.get('checkpoint'),0,3)
            and integer(result.get('deaths'),0,steps) and integer(result.get('furthestX'))
            and integer(result.get('bossHealth')) and (not completed or result['bossHealth']==0),
            'inconsistent stage result')
    require(type(snap.get('schema')) is int and snap['schema']==1 and snap.get('kind')=='stage-attempts'
            and snap.get('producer_authenticated') is False and snap.get('overflow') is False
            and 'active' in snap and snap['active'] is None,'invalid attempt snapshot')
    attempts=snap.get('attempts')
    require(isinstance(attempts,list) and len(attempts)==1 and isinstance(attempts[0],dict),
            'expected one finished attempt')
    row=attempts[0]
    require(row.get('attempt_id')=='attempt-1' and type(row.get('completed')) is int
            and row['completed']==int(completed) and type(row.get('frames')) is int and row['frames']==steps
            and row.get('reason')==('portal' if completed else 'stopped'),'inconsistent attempt outcome')
    require(all(integer(row.get(k)) for k in FIELDS[2:])
            and row['landings']<=row['jumps']<=steps,'invalid attempt counters')
    ctx=row.get('context')
    require(isinstance(ctx,dict) and type(ctx.get('seed')) is int and ctx['seed']==seed
            and type(ctx.get('rootSeed')) is int and ctx['rootSeed']==seed
            and ctx.get('hero')==hero and ctx.get('theme')==theme and ctx.get('rootTheme')==theme
            and type(ctx.get('stage')) is int and ctx['stage']==0 and ctx.get('mode')=='campaign'
            and isinstance(ctx.get('profile'),str) and ctx['profile'] in PROFILES
            and type(ctx.get('startingHealth')) is int and ctx['startingHealth']==HERO_HEALTH[hero],
            'actual stage context does not match requested fresh-stage identity')
    label=f'{theme}-{seed}-{hero}'
    return label,dict(identity={'heroClass':hero,'theme':theme,'seed':seed},profile=ctx['profile'],
                      policy=result['policy'],outcome=status,completed=completed,frames=steps,
                      checkpoint=result['checkpoint'],boss_health=result['bossHealth'],deaths=result['deaths'],
                      counters={k:row[k] for k in FIELDS[1:]}),row

def check_csv(data,row):
    reader=csv.reader(io.StringIO(data.decode('utf-8-sig'),newline=''),strict=True)
    records=list(reader)
    require(len(records)==2 and tuple(records[0])==FIELDS
            and records[1]==[str(row[k]) for k in FIELDS],
            'CSV does not match recorded attempt')

def load_bundle(path,expected_sha256,revision,run_id,expected_cases=None):
    require(isinstance(expected_sha256,str) and bool(re.fullmatch('[a-f0-9]{64}',expected_sha256)),
            'expected SHA-256 required')
    require(isinstance(revision,str) and bool(re.fullmatch('[a-f0-9]{40}',revision))
            and integer(run_id,1,2**63-1),'invalid caller-supplied revision or run')
    with Path(path).open('rb') as stream:
        raw=stream.read(MAX_ARCHIVE+1)
    require(len(raw)<=MAX_ARCHIVE,'archive too large')
    digest=hashlib.sha256(raw).hexdigest()
    require(digest==expected_sha256,'artifact digest mismatch')
    with ZipFile(io.BytesIO(raw)) as archive:
        names=archive.namelist()
        require(len(names)<=512 and len(names)==len(set(names)),'invalid archive member list')
        summary=decode_json(read_member(archive,'playtester-summary.json',MAX_SUMMARY))
        require(isinstance(summary,list) and 1<=len(summary)<=MAX_CASES,'invalid summary size')
        cases={}
        for raw_case in summary:
            label,result,row=assess_case(raw_case)
            require(label not in cases,'duplicate stage identity')
            stem=f'playtester-{label}'
            single=decode_json(read_member(archive,stem+'.json',65536))
            # Validate the standalone record independently before comparing.
            _,_,single_row=assess_case(single)
            require(single==raw_case,'standalone JSON disagrees with summary')
            check_csv(read_member(archive,stem+'.csv',16384),single_row)
            cases[label]=result
        expected_members={f'playtester-{label}.{suffix}' for label in cases for suffix in ('json','csv')}
        actual_members={name for name in names if name.startswith('playtester-')
                        and name.endswith(('.json','.csv')) and name!='playtester-summary.json'}
        require(actual_members==expected_members,'extra or omitted playtester records')
        if expected_cases is not None:
            require(len(expected_cases)==len(set(expected_cases)) and set(expected_cases)==set(cases),
                    'unexpected stage coverage')
    return dict(validation='PASS',status='NOT_VERIFIED',promotion_authorized=False,
                producer_authenticated=False,full_campaign_verified=False,
                sha256=digest,provided_revision=revision,provided_run_id=run_id,
                expected_coverage_checked=expected_cases is not None,
                stages=len(cases),completed=sum(c['completed'] for c in cases.values()),
                outcomes={name:cases[name]['outcome'] for name in sorted(cases)},
                cases=cases)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive')
    parser.add_argument('--sha256',required=True)
    parser.add_argument('--revision',required=True)
    parser.add_argument('--run-id',required=True,type=int)
    parser.add_argument('--expected-case',action='append')
    args=parser.parse_args(argv)
    try:
        report=load_bundle(args.archive,args.sha256,args.revision,args.run_id,args.expected_case)
    except (OSError,ValueError,TypeError,KeyError,OverflowError,RecursionError,RuntimeError,csv.Error,BadZipFile) as error:
        print(json.dumps(dict(validation='FAIL',status='INVALID_EVIDENCE',
                              promotion_authorized=False,error=type(error).__name__)))
        return 1
    print(json.dumps(report,sort_keys=True,allow_nan=False))
    return 0

if __name__=='__main__':
    raise SystemExit(main())
