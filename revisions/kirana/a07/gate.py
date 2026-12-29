import numpy as np,json,csv,hashlib
from pathlib import Path
index=[i//70*52+min(51,max(0,i%70-9)) for i in range(3500)]
fixed=[(t,index[i]) for a,t,i in json.load(open('base/fixed.json'))]
summary={}
for folder in [Path('.'),Path('candidate')]:
 data=[np.load(folder/'tmp'/('%d.npz'%i)) for i in range(1,121)]
 P=np.stack([d['x'] for d in data])
 assert np.isfinite(P).all()
 areas=[];edges=[]
 for d in data:
  a,b,c=d['x'][d['T']].transpose(1,0,2)
  areas.append(np.linalg.norm(np.cross(b-a,c-a),axis=1)/2)
  edges.append(np.linalg.norm(b-a,axis=1))
 native=[]
 for t in range(1,120):
  for start in [208,468]:
   i=start+P[t,start:start+104,2].argmin()
   if max(P[t-1:t+1,i,2])<.012:native.append((t,int(i)))
 def drift(rows):return np.percentile([1000*np.linalg.norm(P[t,i,:2]-P[t-1,i,:2]) for t,i in rows],[50,95,100]).tolist()
 bounds=np.array(json.load(open(folder/'bounds.json')))
 rows=list(csv.DictReader(open(folder/'pairs.csv')))
 cross=[r for r in rows if r['zone']=='cross-step']
 zone=lambda r:(r['frame'],r['i'],r['j'])
 other={zone(r):r['max_mm'] for r in rows if r['zone'] not in ['cross-step','assembly','neighbor']}
 result=dict(near=int((np.array(areas)<1e-10).sum()),unique=len({p.tobytes() for p in P}),minimum=bounds.min(0)[1:].tolist(),fixed=drift(fixed),native=drift(native),contacts=len(native),swingMin=float(P[13:18,468:572,2].min()),crossFrames=sorted(set(int(r['frame']) for r in cross)),peak=max(float(r['max_mm']) for r in cross),maxSpeed=float(np.linalg.norm(np.diff(P,axis=0),axis=2).max()),maxAccel=float(np.linalg.norm(np.diff(P,n=2,axis=0),axis=2).max()))
 if folder==Path('.'):B=P;N=native;O=other
 else:
  delta=np.linalg.norm(P-B,axis=2)
  result.update(otherUnchanged=O==other,matching=N==native,changed=(np.where(delta.max(1)>1e-7)[0]+1).tolist(),maxShift=float(delta.max()),supportDelta=float(delta[:,208:312].max()))
 summary[str(folder)]=result
print(json.dumps(summary,indent=2))
