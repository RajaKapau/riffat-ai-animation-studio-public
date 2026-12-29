import bpy as b, numpy as np, json, time
from pathlib import Path
from mathutils import Matrix
D=Path(__file__).resolve().parent
m=json.loads((D/'manifest.json').read_text())
s=b.context.scene
r=s.objects[m['rig']]
assert r.animation_data.action.name==m['action'] and s.render.fps==30
M=[s.objects[k] for k in m['meshes']]
P=r.pose.bones
assert not b.data.libraries
print('images',[(i.name,bool(i.packed_file)) for i in b.data.images],flush=True)
weights={}
for o in M:
    assert o.find_armature()==r
    weights[o.name]=[len(o.data.vertices),sum(any(g.weight>0 and o.vertex_groups[g.group].name in P for g in v.groups) for v in o.data.vertices)]
print(weights,flush=True)
body=M[0]
feet={k:[v.index for v in body.data.vertices if any(g.weight>.3 and body.vertex_groups[g.group].name in [f'J_Bip_{k}_Foot',f'J_Bip_{k}_ToeBase'] for g in v.groups)] for k in 'LR'}
images={n.image.name for mat in b.data.materials if mat.use_nodes for n in mat.node_tree.nodes if n.type=='TEX_IMAGE'}
assert all(b.data.images[i].packed_file for i in images)
hair=[p for p in P if p.name.startswith('J_Sec_Hair')]
assert hair and all(P[m['humanoid'][k]] for k in ('leftEye','rightEye'))
rest_hair={p.name:np.array(p.matrix_basis) for p in hair}
def xyz(o):
    e=o.evaluated_get(b.context.evaluated_depsgraph_get())
    a=np.empty(len(e.data.vertices)*3,np.float32)
    e.data.vertices.foreach_get('co',a)
    return a.reshape(-1,3)@np.array(e.matrix_world)[:3,:3].T+np.array(e.matrix_world.translation)
report=dict(weights=weights,images=sorted(images),bones=len(P),hair=len(hair),frames={},renders={})
prev={}
for f in range(1,121):
    s.frame_set(f)
    arrays=[xyz(o) for o in M]
    a=np.vstack(arrays)
    assert np.isfinite(a).all()
    clip=s.camera.calc_matrix_camera(b.context.evaluated_depsgraph_get(),x=288,y=512)@s.camera.matrix_world.inverted()
    margin=.5-.5*abs(np.column_stack((a,np.ones(len(a))))@np.array(clip).T).max(0)[:2]
    lengths=max(abs(p.length-p.bone.length) for p in P)
    step={}
    for k in m['source_map']:
        p=P[m['humanoid'][k]]
        q=p.matrix.to_quaternion()
        if k in prev:step[k]=float(np.degrees(2*np.arccos(min(1,abs(q.dot(prev[k]))))))
        prev[k]=q
    assert all(np.allclose(np.array(p.matrix_basis),rest_hair[p.name],atol=1e-7) and not p.constraints for p in hair)
    lowest={k:float(arrays[0][idx,2].min()) for k,idx in feet.items()}
    report['frames'][f]=dict(margins=margin.tolist(),floor=float(a[:,2].min()),foot=lowest,
        joint_error=lengths,step_deg=step,blink=M[2].data.shape_keys.key_blocks[m['expressions'][13]].value,
        span=np.ptp(a,axis=0).tolist())
for f in [1,25,33,56,69,90,110,120]:
    s.frame_set(f)
    s.render.filepath=str(D/f'frame{f}.png')
    start=time.monotonic()
    b.ops.render.render(write_still=True)
    report['renders'][f]=time.monotonic()-start
(D/'qa.json').write_text(json.dumps(report,indent=1))
