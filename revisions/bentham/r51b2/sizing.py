"""Three-axis size correction in the approved local reference. No object scaling."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from r51b1.sizing import levels, weights, driver, set_controls, coords, step, data

def window(x,limits):
    lo,a,b,hi=limits
    if a>b:
        raise ValueError('Inverted plateau')
    return step(x,lo,a)*(1-step(x,b,hi))

def offset(approved,mask,shape,a,guards):
    local,axes=coords(approved,shape)
    x,d,z=local.T
    side=step(abs(x),*guards['side'])
    under=1-step(z,*guards['shield'])
    coverage=window(z,guards['height'])*(1-step(abs(x),*guards['width']))*mask
    depth=step(d,*guards['depth'])
    # Keep the lower armhole clear while blending the side into the jacket.
    guard=side*under*guards['strength']
    fall=coverage*((1-guard)*depth+guard*step(d,*guards['armhole']))
    # Move the placket as a unit around its skin contact zone.
    bridge=(1-step(abs(x),*guards['placket']))*window(z,guards['bridge'])
    fall+=coverage*bridge*(step(d,*guards['bridge_ramp'])-depth)
    width=a['lateral']*x*fall*(1-bridge)
    projection=a['depth']*((1-bridge)*(d-guards['root'])+bridge*(guards['bridge_depth']-guards['root']))*fall
    # Round off the vertical displacement far from the panel to decouple the waist.
    radius=z-a['pivot']
    if 'vertical_limit' in guards:
        soft,length=guards['vertical_limit']
        distance=np.maximum(abs(radius)-soft,0.)
        radius=np.sign(radius)*(np.minimum(abs(radius),soft)+length*np.tanh(distance/length))
    height=a['vertical']*radius*fall*(1-bridge)
    return np.column_stack((width,projection,height))@axes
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
