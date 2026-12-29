"""Read back the corrected scene at every frame. All metrics exclude graphics."""
from pathlib import Path
import sys,json,hashlib
import bpy as b,numpy as np
here=Path(__file__).parent.resolve();sys.path.insert(0,str(here))
from observe import Visibility,separation
w=Path(sys.argv[-1]);s=b.context.scene;arm=s.objects['Bentham_arm'];ob=s.objects['Bentham_mesh']
q=dict(np.load(w/'D.npz'));p=dict(np.load(w/'pose.npz'));g=dict(np.load(w/'geometry.npz'))
c=json.loads((here/'profiles/direction.json').read_text())
vis=Visibility(w,g,c);head=c['head'];eyes=c['eyes']
shell=np.unique(g['tri'][np.isin(g['slots'],[11,12])])
joints=[8,10,15,162,225,164,227,166,229,6,215,278]
base=p['root'][:,None]@p['pose'][:,joints]
s0=dict(np.load(w/'original.npz'));s0['hair']=np.load(w/'local.npy','r')
skirt=s0['panel_ids'];fabric=s0['rig_ids']
sh=[];angles=[];errors=[];marks=[];cameras=[];digits=[];meshhash=[];poses=[];contacts=[]
print('Camera',s.camera.name,len(vis.ids[1]),flush=True)
for f,a in enumerate(q['camera']):
    s.frame_set(f+1)
    dg=b.context.evaluated_depsgraph_get();m=ob.evaluated_get(dg)
    mat=np.array(m.matrix_world,dtype='f')
    x=np.empty((len(m.data.vertices),3),'f');m.data.vertices.foreach_get('co',x.ravel())
    x=x@mat[:3,:3].T+mat[:3,3]
    actual=np.array(arm.matrix_world)@np.stack([np.array(arm.pose.bones[k].matrix) for k in joints])
    cam=s.camera;C=np.array(cam.matrix_world)
    mcam=np.r_[C[:3,3],C[:3,:3].T.ravel(),cam.data.lens/36,cam.data.shift_x,cam.data.shift_y]
    cameras.append(mcam)
    out,bounds,points=vis.read(x,mcam)
    sh.append(bounds);digits.append(out);marks.append(points);poses.append(actual)
    dirs=(actual[:3,:3,:3]@g['rest'][joints[:3],:3,:3].transpose(0,2,1))@c['rig_front']
    angles.append(separation(dirs,mcam[:3]-actual[:3,:3,3]))
    meshhash.append(hashlib.sha256(x.tobytes()).hexdigest())
    hair=(x[shell]-actual[0,:3,3])@actual[0,:3,:3]
    errors.append([abs(x[skirt]-s0['panel'][f]).max(),abs(x[fabric]-s0['ribbon'][f]).max(),abs(hair-s0['hair'][f]).max(),abs(a-mcam).max(),abs(base[f,-3:]-actual[-3:]).max()])
    if f+1 in [1,15,50,72,73,95,117,160,193,194,201,225,240,318,332,349,350,403,448,450,469,490,531,575]:
        np.save(w/'checks'/('%04d.npy'%(f+1)),x)
    if f%50==0:print(f+1,np.round(errors[-1],6),np.round(angles[-1],2),np.round(bounds[1],3),flush=True)
np.savez(w/'native.npz',bounds=sh,angles=angles,errors=errors,marks=marks,cameras=cameras,occlusion=digits,meshhash=meshhash,poses=poses)
print('max error',np.max(errors,0),flush=True)
