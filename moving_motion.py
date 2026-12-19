"""Validate sampled horizontal platform motion; not a playability verdict."""
import math
from analyzers import number

def motion_bounds(platform):
    origin, radius, phase, speed, left, right, y = (number(platform[k]) for k in ('origin_left','range','phase','speed','left','right','y'))
    width=right-left
    if platform['moving'] is not True or radius<0 or speed<=0 or width<=0:
        raise ValueError('invalid moving platform')
    expected=origin+math.sin(phase)*radius
    if not math.isclose(left,expected,rel_tol=1e-9,abs_tol=1e-7):
        raise ValueError('inconsistent sampled position')
    bounds=(origin-radius,origin+radius+width)
    if not all(map(math.isfinite,bounds)):
        raise ValueError('invalid motion bounds')
    return dict(left=bounds[0],right=bounds[1],y=y)

def position_at(platform, steps):
    motion_bounds(platform)
    if type(steps) is not int or steps<0 or steps>1000000:
        raise ValueError('invalid step count')
    angle=number(platform['phase'])+steps*number(platform['speed'])
    if not math.isfinite(angle): raise ValueError('invalid phase')
    return number(platform['origin_left'])+math.sin(angle)*number(platform['range'])
