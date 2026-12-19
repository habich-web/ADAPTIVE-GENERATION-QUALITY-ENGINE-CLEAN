"""Validate exported transfer simulation results, not full gameplay."""
import re

def assess_transfers(raw):
    if (raw.get('schema')!=1 or raw.get('factory')!='platform' or
        raw.get('method')!='simulatePlatformTransfer' or raw.get('status')!='NOT_VERIFIED' or
        raw.get('promotion_authorized') is not False or
        type(raw.get('seed')) is not int or not isinstance(raw.get('profile'),str) or
        not isinstance(raw.get('revision'),str) or not re.fullmatch('[a-f0-9]{40}',raw['revision'])):
        raise ValueError('invalid transfer identity')
    attempts=raw.get('attempts')
    if not isinstance(attempts,list) or not 1<=len(attempts)<=127:
        raise ValueError('invalid attempts')
    failures=[]
    frames=0
    for i,a in enumerate(attempts):
        if (not isinstance(a,dict) or a.get('from')!=i or a.get('to')!=i+1 or
            type(a.get('landed')) is not bool or type(a.get('frames')) is not int or
            not 1<=a['frames']<=600 or not isinstance(a.get('reason'),str) or
            a['landed']!=(a['reason']=='Landed on target')):
            raise ValueError('invalid transfer result')
        frames+=a['frames']
        if not a['landed']: failures.append(dict(a))
    return dict(factory='platform',revision=raw['revision'],seed=raw['seed'],profile=raw['profile'],
                attempted=len(attempts),landed=len(attempts)-len(failures),failed=failures,
                total_frames=frames,status='NOT_VERIFIED',promotion_authorized=False)
