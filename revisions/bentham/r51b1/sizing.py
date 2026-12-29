"""Profile-specific size anchors, additive on top of independent shape and motion."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r51b'))
from refine import coords,step,data

def offset(approved,mask,shape,a,guards):
    local,axes=coords(approved,shape)
    x,d,z=local.T
    bottom,mid,top,end=a['height']
    if mid>top or a['lateral_radius']<=0:
        raise ValueError('Invalid plateau or radius')
    fall=step(z,bottom,mid)*(1-step(z,top,end))
    fall*=mask*(1-step(abs(x),*a['width']))
    centre=1-step(abs(x),*guards['placket'])
    guard=step(abs(x),*guards['outer'])
    guard+= (1-guard)*step(abs(x),*guards['outer'])*(1-step(z,*guards['hem']))
    fall*=(1-guard)*step(d,*a['depth'])+guard*step(d,*guards['armhole'])
    a0,a1,a2,a3=guards['placket_height']
    trim=mask*step(d,*guards['placket_depth'])*step(z,a0,a1)*(1-step(z,a2,a3))
    u=np.clip((abs(x)-guards['placket'][0])/a['lateral_radius'],0,1)
    forward=a['projection']*(fall*(1-centre)+trim*centre*a['center_gain'])
    side=a['spread']*np.sign(x)*np.sin(u*np.pi/2)*fall
    return np.stack([side,forward,np.zeros_like(x)],1)@axes

def levels(p):
    cfg=p['size']
    keys=[cfg['baseline']]+list(map(int,cfg['anchors']))
    if len(set(keys))!=len(keys) or not all(1<=k<=10 for k in keys):
        raise ValueError('Invalid size calibration')
    return sorted(keys)

def weights(p,value):
    keys=levels(p)
    if value not in keys and not (p['size']['interpolation'] and keys[0]<value<keys[-1]):
        raise ValueError('Uncalibrated size')
    x=np.eye(len(keys))
    return {k:float(np.interp(value,keys,x[i])) for i,k in enumerate(keys)}

def set_controls(scene,p,*,bust_size=None,bust_shape=None,bounce=None):
    if bust_size is not None:
        weights(p,bust_size)
    if bust_shape is not None and not 0<=bust_shape<=1:
        raise ValueError('Invalid shape')
    if bounce is not None and (not 1<=bounce<=10 or int(bounce)!=bounce):
        raise ValueError('Invalid bounce')
    if bust_size is not None:
        scene['bust_size']=float(bust_size) if p['size']['interpolation'] else int(bust_size)
    if bust_shape is not None: scene['bust_shape']=float(bust_shape)
    if bounce is not None: scene['Bounce']=float(bounce) if isinstance(scene['Bounce'],float) else int(bounce)
    scene.update_tag()

def driver(key,scene,prop,expr):
    d=key.driver_add('value').driver
    d.type='SCRIPTED'
    var=d.variables.new()
    var.name='v'
    target=var.targets[0]
    target.id_type='SCENE'
    target.id=scene
    target.data_path='["'+prop+'"]'
    d.expression=expr
    assert d.is_simple_expression

def install(scene,p):
    o=scene.objects[p['mesh']]
    shape=p['refinement']
    cfg=p['size']
    keys=o.data.shape_keys.key_blocks
    k=keys[shape['key']]
    if shape.get('exclude') and keys[shape['exclude']].value!=0:
        raise ValueError('Conflicting contour')
    assert scene['Bounce']==p['controls']['bounce']
    assert 'bust_size' not in scene and 'bust_shape' not in scene
    anchors=levels(p)
    assert cfg['baseline']==p['controls']['bust_size']
    assert anchors==list(range(min(anchors),max(anchors)+1))
    set_controls(scene,p,bust_size=cfg['baseline'],bust_shape=p['controls']['bust_shape'])
    scene.id_properties_ui('bust_size').update(min=min(anchors),max=max(anchors),default=cfg['baseline'],
        description='Calibrated levels only. Size is independent of shape and Bounce.')
    scene.id_properties_ui('bust_shape').update(min=0.,max=1.,default=p['controls']['bust_shape'],
        description='Contour. 1 = approved D. Leave Support off.')
    k.value=scene['bust_shape']
    driver(k,scene,'bust_shape','v')
    pos,_,_,mask=data(o,shape)
    approved=pos+(np.array([r.co[:] for r in k.data])-pos)*scene['bust_shape']
    for tag,a in cfg['anchors'].items():
        delta=offset(approved,mask,shape,a,cfg['guards'])
        assert delta.any()
        size=o.shape_key_add(name='Atelier • Size '+tag,from_mix=False)
        size.data.foreach_set('co',(pos+delta).astype('f').ravel())
        driver(size,scene,'bust_size',f'max(0,1-abs(v-{int(tag)}))')
