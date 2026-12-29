"""Blender additive local surface fields. Always start from unmodified D2."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from actor import actor,keys,s,mesh_at,write,base,b
import numpy as np,json


def install(w):
    z=dict(np.load(w/'elastic.npz'))
    ids=z['ids']
    actions={tag:base[-1][1].copy() for tag in 'EF'}
    xyz=np.empty((len(actor.data.vertices),3),'f')
    keys.key_blocks[0].data.foreach_get('co',xyz.ravel())
    for j,mode in enumerate(z['basis']):
        key=actor.shape_key_add(name='D3 elastic %02d'%j,from_mix=False)
        key.slider_min=-1
        out=xyz.copy()
        out[ids]+=mode@np.linalg.inv(np.asarray(actor.matrix_world)[:3,:3]).T
        key.data.foreach_set('co',out.ravel())
        for tag,a in actions.items():
            a.name='D3B '+tag
            write(a,key.path_from_id('value'),0,np.arange(1,576),z[tag][:,j])
    return actions,ids


if __name__=='__main__':
    w=Path(sys.argv[-1]); d=Path(b.data.filepath).parent
    ctrl=np.load(d/'Release.npy','r');cam=np.load(d/'Release-native.npz')['cams']
    actions,ids=install(w)
    other=np.setdiff1d(np.arange(ctrl.shape[1]),ids)
    for tag,a in actions.items():
        keys.animation_data.action=a
        b.context.view_layer.update()
        pred=np.load(w/(tag+'-predicted.npy'),'r')
        mesh=np.lib.format.open_memmap(w/(tag+'.npy'),'w+',dtype='f',shape=ctrl.shape)
        errs=[]
        for i in range(len(ctrl)):
            xyz,c=mesh_at(i+1)
            mesh[i]=xyz
            errs.append([abs(c-cam[i]).max(),abs(xyz[other]-ctrl[i,other]).max(),abs(xyz[ids]-pred[i]).max()])
            if i%100==0:print(tag,i,np.max(errs,axis=0),flush=True)
        mesh.flush()
        out=dict(zip(['camera','other_m','prediction_m'],np.max(errs,axis=0).tolist()))
        print(out,flush=True)
        (w/(tag+'-native.json')).write_text(json.dumps(out))
        assert max(out.values())<1e-5
