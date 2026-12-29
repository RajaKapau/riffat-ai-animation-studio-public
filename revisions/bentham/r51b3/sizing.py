"""Keep a calibrated front field and extend the outside and underside locally."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from r51b1.sizing import levels, weights, driver, set_controls, coords, step, data
from r51b1.sizing import offset as reference_offset
from r51b2.sizing import window

def extension(local,mask,a,g):
    x,d,z=local.T
    r=np.abs(x)
    # A common envelope moves the overlapping fabric and skin together.
    side=step(r,*g['side'])*(1-step(z,*g['shield']))*g['strength']
    fall=mask*window(z,g['height'])*(1-step(r,*g['width']))
    fall*=step(d,*g['depth'])*(1-side)+side*step(d,*g['armhole'])
    # Lock the complete upper core, including both leading points.
    outer=step(r,*g['outer'])*(1-step(z,*g['shoulder']))
    bridge=(1-step(r,*g['placket']))*window(z,g['bridge'])
    lateral=a['lateral']*x*outer*fall
    h=np.maximum(g['split']-z,0.)
    smooth=g['transition']
    reach=np.where(h<smooth,h*h/(2*smooth),h-smooth/2)
    limit,tail=g['vertical_limit']
    reach=np.minimum(reach,limit)+tail*np.tanh(np.maximum(reach-limit,0.)/tail)
    waist=1-(1-step(z,*g['release']))*(1-step(d,*g['waist']))
    vertical=-a['lower']*reach*fall*(1-bridge)*waist
    return np.column_stack((lateral,np.zeros_like(h),vertical))

def offset(approved,mask,shape,a,guards):
    local,axes=coords(approved,shape)
    ref=reference_offset(approved,mask,shape,a['reference'],guards['reference'])
    extra=extension(local,mask,a,guards)
    return ref+extra@axes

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
