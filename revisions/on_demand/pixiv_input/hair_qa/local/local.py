import bpy as b, numpy as np,json,hashlib,sys,random
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
from pathlib import Path
mode=sys.argv[-1]
s=b.context.scene
r=s.objects['Riffat.Pixiv']
P=r.pose.bones
assert hashlib.sha256(Path('simulation.json').read_bytes()).hexdigest()=='75e79cb256c92f2e8b864bec6bffc5cdf794581db05d6355c284849c78620c6e'
sim=json.load(open('simulation.json'))
sp=json.load(open('spring.json'))
names=list(sim['1']['rot'])
moving=[n for n in names if not n.endswith('_end') and P[n].bone.head_local.z<1.26]
def key(n):return n.split('_')[3]
chains=sorted(set(map(key,moving)))
idx=[]
pos=0
for chain in sp['springs']:
    if chain['name']!='Hair':continue
    for j,h in enumerate(chain['joints'][:-1]):
        for i in chain.get('colliderGroups',[]):
            for c in sp['colliderGroups'][i]['colliders']:
                idx.append((pos+j+1,c,h['hitRadius']))
    pos+=len(chain['joints'])
assert pos==59
N,C,R=np.array(idx).T
N=N.astype(int)
C=C.astype(int)
def penetration(f):
    coll=sim[str(f)]['coll']
    u=np.array([c[0] for c in coll])[C]
    d=np.array([c[1] for c in coll])[C]-u
    q=np.array([P[n].head for n in names])[N]-u
    t=np.clip((q*d).sum(1)/np.maximum((d*d).sum(1),1e-14),0,1)
    return np.maximum(0,R+np.array([c[2] for c in coll])[C]-np.linalg.norm(q-t[:,None]*d,axis=1))
def matrices():return np.array([P[n].matrix for n in names])
def apply(f,w):
    for n in moving:
        p=P[n]
        q=Quaternion(sim[str(f)]['rot'][n])
        if q.w<0:q.negate()
        p.rotation_mode='QUATERNION'
        p.rotation_quaternion=base[n].slerp(q,w[key(n)])
    b.context.view_layer.update()
frames=list(range(1,121))
if mode=='build':
    assert hashlib.sha256(Path(b.data.filepath).read_bytes()).hexdigest()=='2f6c24505564659ed90bf066294516bc52fa5bdbd21cd5da11559fd4ff605dc7'
    base={n:P[n].rotation_quaternion.copy() for n in moving}
    assert all(q.angle<1e-4 for q in base.values())
    # Freeze risky chains using one-frame padding, with a four-frame ramp.
    # The initial full envelope and its half-strength version are screened
    # against body triangle counts and all individual collider depths.
    initial=json.load(open('first/weights.json'))['weights']
    allowed=[]
    prevreport=json.load(open('first/reverse.json'))
    frozenreport=json.load(open('frozen.json'))
    baseline=np.load('frozen-depth.npy')
    prior=np.load('first/reverse-depth.npy')
    def meshdata(o):
        e=o.evaluated_get(b.context.evaluated_depsgraph_get())
        return BVHTree.FromPolygons([(e.matrix_world@v.co)[:] for v in e.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
    strong=[]
    for f in frames:
        s.frame_set(f)
        w=initial[str(f)]
        apply(f,{k:v*.5 for k,v in w.items()})
        h=meshdata(s.objects['Hair'])
        body=meshdata(s.objects['Body'])
        target=frozenreport[str(f)]['body']
        if (penetration(f)-baseline[f-1]).max()<1e-7 and len(h.overlap(body))<=target:
            allowed.append(f)
        if (prior[f-1]-baseline[f-1]).max()<1e-7 and prevreport[str(f)]['body']<=target:
            strong.append(f)
    seq=[]
    weights={}
    for f in frames:
        s.frame_set(f)
        inside=f in allowed and (f-1 in allowed or f+1 in allowed)
        gain=(1 if f in strong and f-1 in allowed and f+1 in allowed else .5) if inside else 0
        weights[f]={k:gain*v for k,v in initial[str(f)].items()}
        apply(f,weights[f])
        for n in moving:P[n].keyframe_insert('rotation_quaternion',frame=f)
        seq.append(matrices())
    np.save('seq.npy',seq)
    Path('weights.json').write_text(json.dumps(dict(moving=moving,weights=weights),indent=1))
    s.frame_set(1)
    b.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/'Salsa-Local.blend'),compress=True)
    sys.exit(0)
seq=np.load('seq.npy')
if mode=='reverse':frames.reverse()
if mode=='random':random.Random(314).shuffle(frames)
mesh=[s.objects[k] for k in ['Body','Face','Hair']]
poly=[[tuple(p.vertices) for p in o.data.polygons] for o in mesh]
def geom(o):
    obj=o.evaluated_get(b.context.evaluated_depsgraph_get())
    a=np.empty(len(obj.data.vertices)*3,np.float32)
    obj.data.vertices.foreach_get('co',a)
    return a.reshape(-1,3)@np.array(obj.matrix_world)[:3,:3].T+np.array(obj.matrix_world.translation)
def digest(a):return hashlib.sha256(a.tobytes()).hexdigest()
results={}
xyz=np.empty((120,len(mesh[-1].data.vertices),3),np.float32)
depth=np.empty((120,len(N)))
for f in frames:
    s.frame_set(f)
    row=results[f]={'error':float(abs(matrices()-seq[f-1]).max())}
    if mode=='random':continue
    B,F,H=map(geom,mesh)
    xyz[f-1]=H
    tree=BVHTree.FromPolygons(H.tolist(),poly[2])
    pairs=sorted(tree.overlap(BVHTree.FromPolygons(F.tolist(),poly[1])))
    area=np.unique([i for i,j in pairs])
    shared=sorted({v for i in area for v in poly[2][i]})
    touches=len(tree.overlap(BVHTree.FromPolygons(B.tolist(),poly[0])))
    a=np.vstack([B,F,H])
    clip=s.camera.calc_matrix_camera(b.context.evaluated_depsgraph_get(),x=288,y=512)@s.camera.matrix_world.inverted()
    margin=.5-.5*abs(a@np.array(clip)[:2,:3].T+np.array(clip)[:2,3]).max(0)
    depth[f-1]=penetration(f)
    row.update(face=len(pairs),body=touches,pairs=digest(np.array(pairs)),cross=digest(H[shared]),geo=digest(np.vstack([B,F])),
        keys=[k.value for k in mesh[1].data.shape_keys.key_blocks],margin=margin.tolist(),floor=float(a[:,2].min()),
        count=int((depth[f-1]>.0001).sum()),worst=float(depth[f-1].max()))
if mode!='random':
    np.save(mode+'-hair.npy',xyz)
    np.save(mode+'-depth.npy',depth)
Path(mode+'.json').write_text(json.dumps(results))
