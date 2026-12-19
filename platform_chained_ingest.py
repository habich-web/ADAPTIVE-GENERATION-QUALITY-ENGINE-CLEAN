"""Validate chained horizontal-state evidence; not gameplay certification."""
import math
from platform_transfer_ingest import assess_transfers

def assess_chained(raw):
    base=assess_transfers(raw)
    steps=raw.get('steps')
    if raw.get('routeMethod')!='bounded chained horizontal state search' or not isinstance(steps,list) or len(steps)>base['attempted'] or type(raw.get('completed')) is not bool or raw['completed']!=(len(steps)==base['attempted']):
        raise ValueError('invalid chained route')
    clock=0
    for i,step in enumerate(steps):
        if not isinstance(step,dict) or type(step.get('from')) is not int or type(step.get('to')) is not int or step['from']!=i or step['to']!=i+1 or type(step.get('frames')) is not int or not 1<=step['frames']<=600:
            raise ValueError('invalid chained step')
        clock+=step['frames']
        state=step.get('landingState')
        if not isinstance(state,dict) or type(state.get('frame')) is not int or state['frame']!=clock or any(type(state.get(k)) not in (int,float) or not math.isfinite(state[k]) for k in ('x','y','vx','vy')) or state['vy']!=0:
            raise ValueError('invalid landing state or clock')
        o=step.get('options')
        if not isinstance(o,dict) or o.get('maxFrames')!=300 or o.get('approachFrames')!=300 or o.get('skyHops')!=4 or o.get('landingAim') not in ('near','center','far') or type(o.get('dashFrames')) is not int or not 0<=o['dashFrames']<=12 or type(o.get('startOffset')) is not int or o['startOffset'] not in (0,8,16,24,32,48,64,96):
            raise ValueError('invalid chained strategy')
    return dict(base,completed=raw['completed'],chained_steps=len(steps),chained_frames=clock,status='NOT_VERIFIED',promotion_authorized=False)
