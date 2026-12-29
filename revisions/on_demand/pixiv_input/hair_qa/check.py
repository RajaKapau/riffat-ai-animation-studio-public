import bpy as b,numpy as np,struct,json,sys,random
from pathlib import Path
from mathutils.bvhtree import BVHTree
mode=sys.argv[-1]
s=b.context.scene
rig=s.objects['Riffat.Pixiv']
P=rig.pose.bones
assert len(s.objects)==5 and not b.data.libraries
sim=json.load(open('simulation.json'))
names=list(sim['1']['rot'])
seq=np.load('sequential.npy')
order=list(range(1,121))
if mode=='reverse':order.reverse()
if mode=='random':random.Random(314).shuffle(order)
raw=Path('../../sample.vrm').read_bytes()
g=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
sp=g['extensions']['VRMC_springBone']
pairs=[]
for chain in sp['springs']:
    if chain['name']!='Hair':continue
    for x,y in zip(chain['joints'],chain['joints'][1:]):
        for i in chain.get('colliderGroups',[]):
            for j in sp['colliderGroups'][i]['colliders']:
                pairs.append((g['nodes'][y['node']]['name'],x['hitRadius'],j))
def xyz(o):
    e=o.evaluated_get(b.context.evaluated_depsgraph_get())
    a=np.empty(len(e.data.vertices)*3,np.float32)
    e.data.vertices.foreach_get('co',a)
    return a.reshape(-1,3)@np.array(e.matrix_world)[:3,:3].T+np.array(e.matrix_world.translation)
report={}
meshes=[s.objects[n] for n in ('Body','Face','Hair')]
polys=[[tuple(p.vertices) for p in o.data.polygons] for o in meshes]
for f in order:
    s.frame_set(f)
    row=sim[str(f)]
    err=float(np.max(np.abs(seq[f-1]-np.array([P[n].matrix for n in names]))))
    report[f]=dict(error=err)
    if mode=='random':continue
    arrays=[xyz(o) for o in meshes]
    a=np.vstack(arrays)
    clip=s.camera.calc_matrix_camera(b.context.evaluated_depsgraph_get(),x=288,y=512)@s.camera.matrix_world.inverted()
    margin=.5-.5*abs(np.column_stack((a,np.ones(len(a))))@np.array(clip).T).max(0)[:2]
    assert np.isfinite(a).all() and min(margin)>.05 and abs(a[:,2].min())<1e-5
    from hashlib import sha256
    geo=sha256(np.vstack(arrays[:2]).tobytes()).hexdigest()
    shape=[k.value for k in meshes[1].data.shape_keys.key_blocks]
    dist=[]
    for n,r,i in pairs:
        u,v,radius=row['coll'][i]
        q=np.array(P[n].head)-u
        d=np.subtract(v,u)
        dist.append(float(np.linalg.norm(q-d*np.clip(q@d/max(d@d,1e-14),0,1))-r-radius))
    report[f].update(margin=margin.tolist(),floor=float(a[:,2].min()),geo=geo,keys=shape,
        min_clearance=min(dist),overlaps=sum(d<-.0001 for d in dist),pairs=len(dist))
    if f in [1,25,33,46,48,56,66,69,70,90,92,110,120]:
        B,F,H=[BVHTree.FromPolygons(v.tolist(),p) for v,p in zip(arrays,polys)]
        report[f]['tri']=[len(H.overlap(B)),len(H.overlap(F))]
Path(mode+'.json').write_text(json.dumps(report))
print(mode,max(x['error'] for x in report.values()))
