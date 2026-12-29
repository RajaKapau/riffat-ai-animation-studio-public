import numpy as np,json,csv
from pathlib import Path
from mathutils.bvhtree import BVHTree
from itertools import combinations
hits=json.load(open('hits.json'));bounds=json.load(open('bounds.json'))
names={i:a for f,i,j,a,d,adj,c in hits}
names.update({j:d for f,i,j,a,d,adj,c in hits})
def region(i,j):
 if 2<=i<=5 and 7<=j<=10:return 'cross-step'
 if 26<=i<=29 and j>=30:return 'hand-head'
 if i in (11,12,13) and j in (18,25):return 'forearm-torso'
 if i in (11,12,13) and j in (17,24):return 'upperarm-torso'
 if i in (16,23) and j>=30:return 'shoulder-head'
 return 'assembly'
def inside(p,t):
 # Absolute generalized winding number, closed consistently wound component.
 a,b,c=[v[None,:,:]-p[:,None,:] for v in t.transpose(1,0,2)]
 dot=lambda u,v:np.einsum('ijk,ijk->ij',u,v)
 u,v,w=[np.sqrt(dot(k,k)) for k in (a,b,c)]
 return abs(np.arctan2(dot(a,np.cross(b,c)),u*v*w+dot(a,b)*w+dot(a,c)*v+dot(b,c)*u).sum(1))>np.pi
def depth(i,j):
 a=x[52*i:52*i+52];b=x[52*j:52*j+52]
 I=T[T[:,0]//52==i]%52;J=T[T[:,0]//52==j]%52
 E=np.unique(np.sort(np.vstack([I[:,[0,1]],I[:,[1,2]],I[:,[2,0]]]),axis=1),axis=0)
 p=np.vstack([a,a[I].mean(1),a[E].mean(1)])
 lo=b.min(0);hi=b.max(0);p=p[((p>lo)&(p<hi)).all(1)]
 p=p[inside(p,b[J])]
 tree=BVHTree.FromPolygons(b.tolist(),J.tolist(),all_triangles=True)
 return max([tree.find_nearest(q)[3]*1000 for q in p]+[0.])
out=[];frames=[]
for f,mx,my,z in bounds:
 data=np.load('tmp/%d.npz'%f);x,T=data['x'],data['T']
 h={(i,j):(adj,c) for ff,i,j,a,d,adj,c in hits if ff==f}
 lo=x.reshape(50,52,3).min(1);hi=x.reshape(50,52,3).max(1)
 for i,j in combinations(range(50),2):
  if (i,j) in h or region(i,j)=='assembly' or np.any(hi[i]<lo[j]) or np.any(hi[j]<lo[i]):continue
  if any(inside(x[u*52:u*52+1],x[T[T[:,0]//52==v]])[0] for u,v in [(i,j),(j,i)]):h[i,j]=(0,0)
 rows=[]
 for (i,j),(adj,c) in h.items():
  zone='neighbor' if adj else region(i,j)
  d,e=(None,None) if zone in ('neighbor','assembly') else (depth(i,j),depth(j,i))
  rows.append([f,i,j,names[i],names[j],zone,c,d,e,max(d,e) if d!=None else None])
 out.extend(rows)
 active=[r for r in rows if r[-1]!=None]
 frames.append([f,mx,my,z*1000,sum(r[5]=='neighbor' for r in rows),sum(r[5]=='assembly' for r in rows),len(active),sum(r[-1]>.01 for r in active),max([r[-1] for r in active]+[0]),' '.join(sorted(set(r[5] for r in active)))])
for name,header,rows in [('pairs','frame i j a b zone triangles i_in_j_mm j_in_i_mm max_mm',out),('frames','frame marginX marginY ground_mm neighbor assembly candidates confirmed peak_mm zones',frames)]:
 with open(name+'.csv','w') as file:
  w=csv.writer(file);w.writerow(header.split());w.writerows(rows)
for zone in sorted(set(r[5] for r in out if r[-1]!=None)):
 rows=[r for r in out if r[5]==zone]
 print(zone,len(rows),max(rows,key=lambda r:r[-1]),sorted(set(r[0] for r in rows if r[-1]>.01)))
