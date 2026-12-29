"""Frame-domain retiming with unit speed at both ends of each local span."""
import numpy as np


def segment(x, left, right, delta):
    # Integral of a trapezoid. Unit time derivative at knots and constant
    # rate throughout the central 80 percent. The mapping is strictly C1.
    width = right-left
    if width <= 0 or delta <= -.9*width:
        raise ValueError('Insufficient space for monotone recovery')
    t = np.clip((x-left)/width,0,1)
    ramp = np.where(t<.1,5*t*t,np.where(t>.9,.9-5*(1-t)**2,t-.05))
    return delta*ramp/.9


def mapping(x, spans):
    x = np.asarray(x, dtype=float)
    y = x.copy()
    last = -np.inf
    for start, old, new, join in spans:
        if not last<=start<min(old,new)<=max(old,new)<join:
            raise ValueError('Overlapping intervals')
        delta = old-new
        inside = (x>start)&(x<join)
        y[inside] += (segment(x[inside],start,new,delta)
                      +segment(x[inside],new,join,-delta))
        last=join
    return y


def plan(turns, period, beats, grid, last):
    spans = []
    for i,(start,end) in enumerate(turns):
        new = start+period*beats
        limit = turns[i+1][0] if i+1<len(turns) else last
        # Rejoin the earliest beat allowing at most 2.32x recovery speed.
        earliest = max(end,new)+max(4,(new-end)/1.188,.75*(end-new))
        join = next((int(round(g)) for g in grid if earliest<=round(g)<=limit),limit)
        spans.append([start,end,new,join])
    mapping(np.arange(last)+1,spans)
    return spans


def slerp(q0,q1,t):
    def unit(a):
        norm = np.linalg.norm(a,axis=1,keepdims=True)
        if (norm<1e-7).any():
            raise ValueError('zero quaternion')
        return a/norm
    a,b = unit(q0),unit(q1)
    dot = np.sum(a*b,axis=1,keepdims=True)
    b = np.where(dot<0,-b,b)
    theta = np.arccos(np.minimum(1,abs(dot)))
    u = t[:,None]
    return unit((1-u)*np.sinc((1-u)*theta/np.pi)*a+u*np.sinc(u*theta/np.pi)*b)
