"""Capture one full baked Action from Blender. All large arrays stay outside Git."""
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene import *
tag,work=target,Path(cache[0])
out=work/tag
out.mkdir(exist_ok=True,parents=True)
t=time.monotonic()
if tag=='A':
    require_source()
    (work/'static.json').write_text(json.dumps(snapshot,indent=2))
else:
    assert snapshot==json.loads((work/'static.json').read_text())
    arm.animation_data.action=b.data.actions['R5.4B • '+tag]
s.frame_set(1)
bones=arm.pose.bones
names=list(bones.keys())
parent=[bones.find(p.parent.name) if p.parent else -1 for p in bones]
if tag=='A':
    group=[bones.find(g.name) for g in mesh.vertex_groups]
    ws=[(i,group[w.group],w.weight) for i,v in enumerate(me.vertices) for w in v.groups if w.weight>0 and group[w.group]>=0]
    maps=[next((n.image.filepath for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.label=='base'),'') for m in me.materials]
    paths={fc.data_path for fc in arm.animation_data.action.fcurves}
    np.savez(work/'geometry.npz',base=read(me.vertices,'co',3).reshape(-1,3),tri=read(me.polygons,'vertices',3,'i').reshape(-1,3),
        uv=read(me.uv_layers.active.data,'uv',2).reshape(-1,2),slots=read(me.polygons,'material_index',1,'i'),maps=maps,
        weights=ws,names=names,parent=parent,rest=[np.array(p.bone.matrix_local) for p in bones],
        length=[p.bone.length for p in bones],quaternion=[p.rotation_mode=='QUATERNION' for p in bones],
        keyed=[p.path_from_id('rotation_quaternion') in paths for p in bones],
        locks=[p.lock_rotation[:] for p in bones],
        constraints=[[c.type for c in p.constraints if not c.mute and c.influence>0].__len__() for p in bones])
frames=range(1,s.frame_end+1)
X=np.lib.format.open_memmap(out/'mesh.npy',mode='w+',dtype='f',shape=(len(frames),len(me.vertices),3))
transforms=[]; poses=[]; rot=[]; proj=[]; other=[]; digests=[]
def matrix():
    return read(bones,'matrix',16).reshape(-1,4,4).transpose(0,2,1)
def evaluated(f):
    s.frame_set(f)
    g=b.context.evaluated_depsgraph_get()
    ev=mesh.evaluated_get(g)
    V=read(ev.data.vertices,'co',3).reshape(-1,3)
    M=np.array(ev.matrix_world,'f')
    assert np.isfinite(V).all() and all(fc.driver.is_valid for fc in me.shape_keys.animation_data.drivers)
    return V@M[:3,:3].T+M[:3,3],fingerprint(V,M),g
for f in frames:
    x,h,g=evaluated(f)
    X[f-1]=x
    digests.append(h)
    poses.append(matrix())
    rot.append(read(bones,'rotation_quaternion',4).reshape(-1,4))
    transforms.append(np.array(arm.matrix_world))
    cam=s.camera
    proj.append(np.array(cam.calc_matrix_camera(g,x=1080,y=1920)@cam.matrix_world.inverted()))
    other.append(fingerprint(read(me.shape_keys.key_blocks,'value',1),
        *[np.array(o.matrix_world) for o in s.objects if o!=mesh],
        *[read(o.pose.bones,'matrix',16) for o in s.objects if o.type=='ARMATURE' and o!=arm]))
    if f%100==0:print(tag,f,flush=True)
for f in [575,67,1,324,94,211,1]:
    x,h,_=evaluated(f)
    assert h==digests[f-1],f
X.flush()
np.savez(out/'poses.npz',mats=poses,root=transforms,rot=rot,P=proj,other=other,hashes=digests)
print('Capture',tag,time.monotonic()-t,flush=True)
