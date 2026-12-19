"""Conservative collision checks for explicit piecewise-linear player paths."""
from analyzers import number

def path_clear(points, obstacles, half_width, height):
    w,h=map(number,(half_width,height))
    if w<=0 or h<=0 or not 2<=len(points)<=601 or len(obstacles)>4096:
        raise ValueError('invalid path or player bounds')
    pts=[tuple(map(number,p)) for p in points]
    for obstacle in obstacles:
        l,r,b,t=(number(obstacle[k]) for k in ('left','right','bottom','top'))
        if l>=r or b>=t: raise ValueError('invalid obstacle')
        # Expand obstacle by the player footprint, using feet as path origin.
        for (x,y),(xx,yy) in zip(pts,pts[1:]):
            lo,hi=0.,1.
            for a,d,m,M in ((x,xx-x,l-w,r+w),(y,yy-y,b-h,t)):
                if d==0:
                    if not m<=a<=M: lo,hi=1.,0.;break
                else:
                    u,v=sorted(((m-a)/d,(M-a)/d))
                    lo,hi=max(lo,u),min(hi,v)
                    if lo>hi: break
            if lo<=hi: return False
    return True
