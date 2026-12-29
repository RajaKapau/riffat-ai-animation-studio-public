import bpy as b,numpy as np,hashlib,json
from pathlib import Path
s=b.context.scene;o=s.objects['Kirana.Skin'];r=s.objects['T01.Kirana']
m=o.data; E=np.array([e.vertices[:] for e in m.edges]);rest=np.array([v.co[:] for v in m.vertices])
def lengths(x):return np.linalg.norm(x[...,E[:,0],:]-x[...,E[:,1],:],axis=-1)
digest=hashlib.sha256(repr(([p.vertices[:] for p in m.polygons],rest.tolist(),[[(g.group,g.weight) for g in v.groups] for v in m.vertices])).encode()).hexdigest()
poses=[]
for f in range(1,121):
 s.frame_set(f)
 poses.append([p.rotation_quaternion[:] for p in r.pose.bones])
d=Path('candidate') if '07.blend' in b.data.filepath else Path('.')
P=np.stack([np.load(d/'tmp'/('%d.npz'%i))['x'] for i in range(1,121)])
L=lengths(P)/lengths(rest)
def peak(a):return float(np.linalg.norm(a,axis=-1).max())
print(d,digest,L.min(),L.max(),peak(np.diff(P[11:20,364:572],axis=0)),peak(np.diff(P[11:20,364:572],n=2,axis=0)))
if d==Path('.'):np.save('poses.npy',poses)
else:
 unit=lambda x:x/np.linalg.norm(x,axis=2,keepdims=True)
 deg=np.degrees(2*np.arccos(np.clip(abs((unit(np.array(poses))*unit(np.load('poses.npy'))).sum(2)),0,1)))
 print([(int(f+1),r.pose.bones[int(i)].name,float(deg[f,i])) for f,i in zip(*np.where(deg>.001))])
