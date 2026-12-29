"""Record and compare the fully evaluated surface after baking."""
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene541 import *
w=Path(target)
assert snapshot==json.loads((w/'static.json').read_text())
control=np.load(w/'A/poses.npz')
plan=np.load(w/'plans/hair.npz')
animated=np.load(w/'plans/accessory.npz')['names']
bones=arm.pose.bones
fixed=np.array([p.name not in animated for p in bones])
x0=np.load(w/'A/mesh.npy','r')
g=np.load(w/'geometry.npz')
frozen=np.unique(g['tri'][np.isin(g['slots'],[0,1,2,3,4,5,6,9,10,13,14])])
for tag in cache[0]:
    t=time.monotonic()
    out=w/tag
    out.mkdir(exist_ok=True)
    assert tag in 'BCDE'
    arm.animation_data.action=b.data.actions['R5.4B.1 • '+tag]
    values=plan['values']['ABCDE'.index(tag)]
    hashes=[]
    path=out/'mesh.npy'
    X=np.lib.format.open_memmap(path,mode='w+',dtype='f',shape=x0.shape)
    proj=control['P']; reference=control['other'];rot=control['rot'];poses=[]
    for i in range(len(x0)):
        s.frame_set(i+1)
        dg=b.context.evaluated_depsgraph_get()
        ev=mesh.evaluated_get(dg)
        M=np.asarray(ev.matrix_world,dtype='f')
        V=read(ev.data.vertices,'co',3).reshape(-1,3)
        X[i]=V@M[:3,:3].T+M[:3,3]
        hashes.append(fingerprint(V,M))
        assert np.isfinite(V).all()
        assert np.array_equal(X[i,frozen],x0[i,frozen]),(tag,i+1,np.max(abs(X[i,frozen]-x0[i,frozen])))
        assert np.array_equal(read(bones,'rotation_quaternion',4).reshape(-1,4)[fixed],rot[i,fixed])
        cam=s.camera
        assert np.array_equal(np.array(cam.calc_matrix_camera(dg,x=1080,y=1920)@cam.matrix_world.inverted()),proj[i])
        k=read(keys,'value',1)
        assert np.allclose(values[i],k[93:],atol=1e-5)
        assert all(d.driver.is_valid for d in me.shape_keys.animation_data.drivers)
        assert fingerprint(k[:93],*[np.array(o.matrix_world) for o in s.objects if o!=mesh],
              *[read(o.pose.bones,'matrix',16) for o in s.objects if o.type=='ARMATURE' and o!=arm])==reference[i]
        poses.append(read(bones,'matrix',16).reshape(-1,4,4).transpose(0,2,1))
        if not i%150:print(tag,i+1,round(time.monotonic()-t,2),flush=True)
    X.flush()
    np.savez(out/'poses.npz',mats=poses,hashes=hashes)
    print('Complete',tag,time.monotonic()-t,flush=True)
