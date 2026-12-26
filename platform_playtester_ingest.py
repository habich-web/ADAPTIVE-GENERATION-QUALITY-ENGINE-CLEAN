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

def validate_result(result):
    require(isinstance(result,dict),'missing result')
    status=result.get('status')
    require(isinstance(status,str) and status in OUTCOMES and isinstance(result.get('policy'),str)
            and bool(re.fullmatch(r'route-sentinel-v[1-9]\d*',result['policy'])),'invalid outcome')
    completed=status=='COMPLETED'
    steps=result.get('steps')
    require(result.get('completed') is completed
            and integer(steps,1,5000) and integer(result.get('checkpoint'),0,3)
            and integer(result.get('deaths'),0,steps) and integer(result.get('furthestX'))
            and integer(result.get('bossHealth')) and (not completed or result['bossHealth']==0),
            'inconsistent stage result')
    return status,completed,steps

def validate_snapshot(snap,count):
    require(isinstance(snap,dict) and type(snap.get('schema')) is int
            and snap['schema']==1 and snap.get('kind')=='stage-attempts'
            and snap.get('producer_authenticated') is False and snap.get('overflow') is False
            and 'active' in snap and snap['active'] is None,'invalid attempt snapshot')
    rows=snap.get('attempts')
    require(isinstance(rows,list) and len(rows)==count and all(isinstance(row,dict) for row in rows),
            'unexpected finished-attempt count')
    return rows

def validate_attempt(row,attempt_id,completed,steps,identity,stage,root_seed,root_theme,profile=None):
    require(row.get('attempt_id')==attempt_id and type(row.get('completed')) is int
            and row['completed']==int(completed) and type(row.get('frames')) is int and row['frames']==steps
            and row.get('reason')==('portal' if completed else 'stopped'),'inconsistent attempt outcome')
    require(all(integer(row.get(k)) for k in FIELDS[2:])
            and row['landings']<=row['jumps']<=steps,'invalid attempt counters')
    ctx=row.get('context')
    hero,theme,seed=identity['heroClass'],identity['theme'],identity['seed']
    require(isinstance(ctx,dict) and type(ctx.get('seed')) is int and ctx['seed']==seed
            and type(ctx.get('rootSeed')) is int and ctx['rootSeed']==root_seed
            and ctx.get('hero')==hero and ctx.get('theme')==theme and ctx.get('rootTheme')==root_theme
            and type(ctx.get('stage')) is int and ctx['stage']==stage and ctx.get('mode')=='campaign'
            and isinstance(ctx.get('profile'),str) and ctx['profile'] in PROFILES
            and (profile is None or ctx['profile']==profile)
            and type(ctx.get('startingHealth')) is int
            and (HERO_HEALTH[hero] if stage==0 else 2)<=ctx['startingHealth']<=HERO_HEALTH[hero],
            'actual stage context does not match expected identity')
    return ctx

def stage_identity(identity):
    require(isinstance(identity,dict),'missing identity')
    hero,theme,seed=identity.get('heroClass'),identity.get('theme'),identity.get('seed')
    require(isinstance(hero,str) and hero in HERO_HEALTH and isinstance(theme,str)
            and theme in THEMES and integer(seed),'invalid stage identity')
    return {'heroClass':hero,'theme':theme,'seed':seed}

def assess_case(raw):
    require(isinstance(raw,dict) and raw.get('kind')=='bounded-input-only-stage-attempt'
            and raw.get('full_campaign_verified') is False,'invalid stage scope')
    identity=stage_identity(raw.get('identity'))
    hero,theme,seed=identity['heroClass'],identity['theme'],identity['seed']
    result=raw.get('result')
    status,completed,steps=validate_result(result)
    require(raw.get('full_stage_verified') is completed,'inconsistent stage scope')
    row=validate_snapshot(raw.get('snapshot'),1)[0]
    ctx=validate_attempt(row,'attempt-1',completed,steps,identity,0,seed,theme)
    label=f'{theme}-{seed}-{hero}'
    return label,dict(identity=identity,profile=ctx['profile'],
                      policy=result['policy'],outcome=status,completed=completed,frames=steps,
                      checkpoint=result['checkpoint'],boss_health=result['bossHealth'],deaths=result['deaths'],
                      counters={k:row[k] for k in FIELDS[1:]}),row

def assess_campaign(raw,expected_stages,expected_profile):
    """Check a completed three-stage campaign claim against externally supplied identities.

    Does not authenticate the producer, replay inputs, or authorize a release.
    Incomplete campaigns are intentionally outside this first advisory slice.
    Later stages may carry 2..max health; prior terminal health is not part of
    this evidence, so exact carry continuity cannot be independently checked.
    """
    require(type(expected_stages) is list and len(expected_stages)==3
            and isinstance(expected_profile,str) and expected_profile in PROFILES,
            'exact expected campaign identities and profile required')
    expected=[stage_identity(i) for i in expected_stages]
    require(all(set(i)=={'heroClass','theme','seed'} for i in expected_stages)
            and all(i['heroClass']==expected[0]['heroClass'] for i in expected),
            'invalid expected campaign identity')
    root=expected[0]
    require(isinstance(raw,dict) and raw.get('kind')=='sequential-input-only-campaign-attempt'
            and raw.get('full_campaign_verified') is True and type(raw.get('stages_completed')) is int
            and raw['stages_completed']==3,'unsupported campaign scope')
    result=raw.get('result')
    require(isinstance(result,dict) and result.get('status')=='COMPLETED'
            and result.get('completed') is True and isinstance(result.get('stages'),list)
            and len(result['stages'])==3,'inconsistent campaign result')
    rows=validate_snapshot(raw.get('snapshot'),3)
    for index,(stage,row,identity) in enumerate(zip(result['stages'],rows,expected)):
        require(isinstance(stage,dict),'missing campaign stage')
        actual=stage.get('identity')
        require(stage_identity(actual)==identity and type(actual.get('stage')) is int
                and actual['stage']==index and type(actual.get('rootSeed')) is int
                and actual['rootSeed']==root['seed'] and actual.get('rootTheme')==root['theme']
                and type(actual.get('count')) is int and actual['count']==3,'campaign stage identity mismatch')
        status,completed,steps=validate_result(stage.get('result'))
        require(completed,'incomplete campaign stage')
        validate_attempt(row,f'attempt-{index+1}',completed,steps,identity,index,
                         root['seed'],root['theme'],expected_profile)
    return dict(validation='PASS',status='NOT_VERIFIED',consistent_completed_stages=3,
                full_campaign_verified=False,carry_health_continuity_verified=False,
                producer_authenticated=False,promotion_authorized=False)

def check_csv(data,row):
    reader=csv.reader(io.StringIO(data.decode('utf-8-sig'),newline=''),strict=True)
    records=list(reader)
    require(len(records)==2 and tuple(records[0])==FIELDS
            and records[1]==[str(row[k]) for k in FIELDS],
            'CSV does not match recorded attempt')

def load_bundle(path,expected_sha256,revision,run_id,expected_cases=None,*,
                expected_campaign=None,expected_campaign_profile=None):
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
        campaign=None
        if expected_campaign is not None or expected_campaign_profile is not None:
            campaign=assess_campaign(decode_json(read_member(archive,'campaign-playtester-summary.json',MAX_SUMMARY)),
                                     expected_campaign,expected_campaign_profile)
    report=dict(validation='PASS',status='NOT_VERIFIED',promotion_authorized=False,
                producer_authenticated=False,full_campaign_verified=False,
                sha256=digest,provided_revision=revision,provided_run_id=run_id,
                expected_coverage_checked=expected_cases is not None,
                stages=len(cases),completed=sum(c['completed'] for c in cases.values()),
                outcomes={name:cases[name]['outcome'] for name in sorted(cases)},
                cases=cases)
    if campaign is not None: report['campaign_advisory']=campaign
    return report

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
