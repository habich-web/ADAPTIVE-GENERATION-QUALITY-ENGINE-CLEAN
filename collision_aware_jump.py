"""Check an explicit idealized jump candidate against static obstacles."""
from analyzers import number
from jump_candidates import landing_candidates
from jump_collision import path_clear

def assess_jump(start_x,start_y,gravity,jump_speed,horizontal_speed,target,obstacles,half_width,height):
    x,y,g,j,v=map(number,(start_x,start_y,gravity,jump_speed,horizontal_speed))
    candidate=landing_candidates(x,y,g,j,v,target)
    result=dict(status='NOT_VERIFIED',promotion_authorized=False,clear_candidate=False)
    if candidate is None:
        return result
    n=candidate['step']
    end=max(candidate['left'],min(x,candidate['right']))
    dx=(end-x)/n
    if abs(dx)>v:
        return result
    points=[(x,y)]
    velocity=j
    for i in range(1,n+1):
        velocity-=g
        y+=velocity
        points.append((x+dx*i,y))
    result['clear_candidate']=path_clear(points,obstacles,half_width,height)
    result['step']=n
    return result
