"""Idealized discrete jump landing candidates, not runtime playability."""
from analyzers import number
from moving_motion import position_at

def landing_candidates(start_x,start_y,gravity,jump_speed,horizontal_speed,target,max_steps=600):
    x,y,g,j,v=map(number,(start_x,start_y,gravity,jump_speed,horizontal_speed))
    if min(g,j,v)<=0 or type(max_steps) is not int or not 1<=max_steps<=600:
        raise ValueError('invalid jump parameters')
    left,right,height=map(number,(target['left'],target['right'],target['y']))
    if right<=left or type(target['moving']) is not bool:
        raise ValueError('invalid target')
    width=right-left
    velocity=j
    for step in range(1,max_steps+1):
        previous=y
        velocity-=g
        y+=velocity
        if velocity<0 and previous>=height>=y:
            l=position_at(target,step) if target['moving'] else left
            if x+v*step>=l and x-v*step<=l+width:
                return dict(step=step,left=l,right=l+width,status='CANDIDATE_ONLY',promotion_authorized=False)
            break
    return None
