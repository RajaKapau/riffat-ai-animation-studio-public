"""Shared smooth deformation in basis space. Displacements have no up component."""
import numpy as np

def step(x,a,b):
    if b<=a: raise ValueError('invalid falloff')
    u=np.clip((x-a)/(b-a),0.,1.)
    return u*u*(3.-2.*u)

def coords(vertices,c):
    forward,up=np.array([c['forward'],c['up']],float)
    axes=np.array([np.cross(up,forward),forward,up])
    if not np.allclose(axes@axes.T,np.eye(3)): raise ValueError('Expected unit orthogonal axes')
    return (vertices-c['origin'])@axes.T,axes

def region(local,band):
    x,f,h=local.T
    lo,hi,w,d=band
    return (h>=lo)&(h<=hi)&(abs(x)<=w)&(f>=d)

def displacement(vertices,allowed,c):
    local,axes=coords(vertices,c)
    x,f,h=local.T
    low,peak,high=c['height']
    if c['band'][1]>low:raise ValueError('Boundary overlaps the correction')
    fall=step(h,low,peak)*(1-step(h,peak,high))
    fall*=step(f,*c['depth'])*(1-step(abs(x),*c['width']))*allowed
    a,b,floor=c['center']
    fullness=fall*(floor+(1-floor)*step(abs(x),a,b))*c['projection']
    side=fall*np.tanh(x/b)*step(abs(x),a,c['width'][0])*c['spread']
    delta=np.column_stack([side,fullness,np.zeros_like(side)])@axes
    assert not delta[h<=low].any() and not delta[~allowed].any()
    assert np.max(abs(delta@axes[2]))<1e-8
    return delta

def data(o,c):
    me=o.data
    pos=np.array([v.co[:] for v in me.shape_keys.reference_key.data])
    triangles=np.array([f.vertices[:] for f in me.polygons])
    slots=np.array([me.materials[f.material_index].name for f in me.polygons])
    allowed=np.zeros(len(pos),bool)
    allowed[triangles[np.isin(slots,c['mask'])]]=True
    return pos,triangles,slots,allowed

def install(o,c):
    pos,_,_,allowed=data(o,c)
    keys=o.data.shape_keys.key_blocks
    if c['key'] in keys or (c.get('exclude') and keys[c['exclude']].value):
        raise ValueError('Duplicate correction or conflicting fit')
    d=displacement(pos,allowed,c)
    if not d.any(): raise ValueError('Empty selection')
    k=o.shape_key_add(name=c['key'],from_mix=False)
    k.data.foreach_set('co',(pos+d).astype('f').ravel())
    k.value=c['levels'][c['preview']]
    print('CHANGED',np.count_nonzero(np.any(d,axis=1)),d.min(0),d.max(0))
    return k
