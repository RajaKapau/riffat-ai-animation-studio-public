"""Apply one D4.1 control to a fresh D2 in Blender 4.3.2."""
from pathlib import Path
import sys,hashlib
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here if (here/'activate.py').exists() else here.parent/'r54d4'))
from activate import install,s,b,keys,actor,write,np,mesh_at

TAGS=('G30','G35','H30','H35')

def apply(w,tag):
    if tag not in TAGS: raise ValueError(tag)
    d=Path(b.data.filepath).parent
    assert hashlib.sha256((d/'waw 2.wav').read_bytes()).hexdigest()=='5543d76f976edfc8ba7c70b7f8eff56fb305379c278975f9e4fe592da840207b'
    base=w if (w/'integrated.npz').exists() else w.parent/'R5.4D.4'
    install(base,tag[0])
    z=np.load(w/'bounce.npz')
    ids=z['ids']
    a=keys.animation_data.action
    a.name='D4.1 '+tag
    xyz=np.empty((len(actor.data.vertices),3),'f')
    keys.key_blocks[0].data.foreach_get('co',xyz.ravel())
    for j,mode in enumerate(z['basis']):
        key=actor.shape_key_add(name=f'D41 {tag} {j}',from_mix=False)
        key.slider_min=-1
        out=xyz.copy()
        out[ids]+=mode@np.linalg.inv(np.asarray(actor.matrix_world)[:3,:3]).T
        key.data.foreach_set('co',out.ravel())
        write(a,key.path_from_id('value'),0,np.arange(1,576),z[tag][:,j])
    s['D41']=tag
    s['Vertical Bounce']=float(tag[1:])/10
    s.frame_set(1)
    b.context.view_layer.update()
    return ids

if __name__=='__main__':
    apply(here,sys.argv[sys.argv.index('--')+1])
