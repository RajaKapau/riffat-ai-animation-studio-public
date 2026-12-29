from pathlib import Path
import bpy as b,numpy as np,json,struct,hashlib,sys
D=Path(__file__).resolve().parent
tag=sys.argv[-1]
s=b.context.scene
r=s.objects['Riffat.Pixiv']
P=r.pose.bones
body=s.objects['Body']
face=s.objects['Face']
hair=s.objects['Hair']
def xyz(o):
    e=o.evaluated_get(b.context.evaluated_depsgraph_get())
    a=np.empty(len(e.data.vertices)*3,np.float32)
    e.data.vertices.foreach_get('co',a)
    return a.reshape(-1,3)@np.array(e.matrix_world)[:3,:3].T+np.array(e.matrix_world.translation)
feet={k:[v.index for v in body.data.vertices if any(g.weight>.3 and body.vertex_groups[g.group].name in [f'J_Bip_{k}_Foot',f'J_Bip_{k}_ToeBase'] for g in v.groups)] for k in 'LR'}
patch={}
for k,idx in feet.items():
    y=np.array([body.data.vertices[i].co.y for i in idx])
    patch[k]=dict(toe=[i for i,t in zip(idx,y) if t<y.min()+.5*np.ptp(y)],heel=[i for i,t in zip(idx,y) if t>=y.min()+.5*np.ptp(y)])
frames=[]
hairbones=[p for p in P if p.name.startswith('J_Sec_Hair')]
local=np.array([p.matrix_basis for p in hairbones])
for f in range(1,121):
    s.frame_set(f)
    a=np.vstack([xyz(o) for o in [body,face,hair]])
    assert np.isfinite(a).all()
    frames.append(a.astype('f'))
    assert np.max(abs(local-np.array([p.matrix_basis for p in hairbones])))<1e-6
    assert max(abs(p.length-p.bone.length) for p in P)<1e-5
    assert not any(p.constraints for p in hairbones)
np.save(D/(tag+'.npy'),frames)
cam=s.camera
clip=cam.calc_matrix_camera(b.context.evaluated_depsgraph_get(),x=288,y=512)@cam.matrix_world.inverted()
evidence=dict(hairbones=len(hairbones),feet=feet,patch=patch,clip=np.array(clip).tolist())
(D/(tag+'-data.json')).write_text(json.dumps(evidence))
