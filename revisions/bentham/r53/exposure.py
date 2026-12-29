"""Visibility triage on opaque surfaces. A visible crossing may be an intended seam."""
import sys,json,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

work,out=map(Path,sys.argv[sys.argv.index('--')+1:])
geo=np.load(work/'A/geometry.npz')
t=geo['tri']
faces=t.tolist()
cam=np.load(work/'A/rig.npz')['cam']
def dot(a,b):return np.einsum('ij,ij->i',a,b)
def hits(a,b):
    # Intersect each edge with the opposite plane, then retain interior points.
    e=b[:,1]-b[:,0]
    f=b[:,2]-b[:,0]
    n=np.cross(e,f)
    result=[]
    for k in range(3):
        p=a[:,k]
        m=a[:,(k+1)%3]-p
        denom=dot(n,m)
        u=dot(n,b[:,0]-p)/np.where(denom==0,1,denom)
        pt=p+m*u[:,None]
        v=pt-b[:,0]
        det=np.maximum(dot(n,n),1.e-30)
        i=dot(np.cross(v,f),n)/det
        j=dot(np.cross(e,v),n)/det
        mask=(denom!=0)&(u>=0)&(u<=1)&(i>=-1.e-5)&(j>=-1.e-5)&(i+j<1.00001)
        result.append((pt,mask))
    return result

rows=[]
for tag in 'AD':
    x=np.load(work/tag/'mesh.npy',mmap_mode='r')
    regions=dict(np.load(work/tag/'contacts.npz'))
    for f in [1,61,67,72,75,94,108,210,283,312,321,351,453,477,541,575]:
        v=x[f-1].astype(float)
        proj=cam[f-1].astype(float)
        center=np.linalg.solve(proj[[0,1,3],:3],-proj[[0,1,3],3])
        tree=BVHTree.FromPolygons(v.tolist(),faces,all_triangles=True)
        for k,h in regions.items():
            q=h[h[:,0]==f]
            if not len(q):continue
            a,b=(v[t[q[:,i].astype(int)]] for i in (1,2))
            points=hits(a,b)+hits(b,a)
            count=sum(m.astype(int) for _,m in points)
            position=sum(p*m[:,None] for p,m in points)/np.maximum(count[:,None],1)
            clip=position@proj[:,:3].T+proj[:,3]
            view=(count>0)&(clip[:,3]>0)&(abs(clip[:,:2])<clip[:,3:]).all(1)
            clear=[]
            for idx in np.flatnonzero(view):
                u=Vector(position[idx]-center)
                hit=tree.ray_cast(Vector(center),u.normalized(),max(0,u.length-.00035))
                if hit[0] is None:clear.append(idx)
            rows.append([tag,f,k,len(q),int((count>0).sum()),int(view.sum()),len(clear),int((q[clear,3]>1).sum())])
    print(tag,len(rows),flush=True)
out.write_text(json.dumps({'columns':['tag','frame','region','hits','reconstructed','on_screen','unoccluded_035mm','unoccluded_cut_over1mm'],'rows':rows},indent=1)+'\n')
