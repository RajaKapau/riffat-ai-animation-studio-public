"""R542-compatible triangle counts plus signed samples and estimated exposed area."""
import numpy as np,sys,json
from mathutils.bvhtree import BVHTree
from pathlib import Path
cfg=json.loads((Path(__file__).parent/'profiles/cloth.json').read_text())
w=Path(sys.argv[sys.argv.index('--')+1]);tags=sys.argv[-1]
g=dict(np.load(w/'geometry.npz'));t=g['tri'];X=np.load(w/'A/mesh.npy','r')
def bvh(tri):
    ids,f=np.unique(tri.ravel(),return_inverse=True)
    polys=f.reshape(-1,3).tolist()
    return ids,lambda x:BVHTree.FromPolygons(x.tolist(),polys,all_triangles=True)
def cross(a,b):
    n=np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0]);n/=np.maximum(1e-10,np.linalg.norm(n,axis=1,keepdims=True))
    h=np.einsum('ijk,ik->ij',a-b[:,:1],n)
    return np.maximum(0,np.minimum(-h.min(1),h.max(1)))
for tag in tags:
    q=None if tag=='A' else dict(np.load(w/('D.npz' if tag=='E' else tag+'.npz')))
    stats=[]
    times=json.loads((w/'timeline.json').read_text())['mapping'] if tag=='E' else range(1,len(X)+1)
    for j,part in enumerate(cfg['layers']):
        def f(k):
            a,b=part[k];return t[a:b+1]
        inner=f('inner')
        region=g['base'][inner].mean(1)*1000
        patch=inner[np.exp(-.5*np.sum(((region-part['center'])/part['width'])**2,1))>.21]
        outer=f('outer')
        ii,bi=bvh(patch);jj,bo=bvh(outer)
        rows=[];depths=[]
        for i in range(len(X)):
            u=times[i]
            if u!=int(u):x=np.load(w/'handles'/f'{i+1}.npy')
            else:
                x=X[int(u)-1].copy()
                if q:x[q['ids']]+=q['delta'][int(u)-1]
            tree=bo(x[jj])
            hits=bi(x[ii]).overlap(tree)
            proxy=0.
            if hits:
                u,v=np.asarray(hits).T
                a=x[patch[u]];b=x[outer[v]]
                proxy=np.minimum(cross(a,b),cross(b,a)).max()*1000
            a,b,c=x[patch].transpose(1,0,2)
            area=np.linalg.norm(np.cross(b-a,c-a),axis=1)*5e5
            h=[]
            for pt in ((a+b+c)/3).tolist():
                p,n,idx,d=tree.find_nearest(pt)
                h.append(max(0,sum((pt[k]-p[k])*n[k]for k in range(3))*1000))
            h=np.array(h);depths.append(h)
            rows.append([len(hits),proxy,h.max(),area[h>.05].sum()])
        m=np.array(rows);depths=np.array(depths)
        np.savez_compressed(w/'qc'/f'{tag}-depth{j}.npz',depths=depths,tri=patch,metrics=m)
        pos=depths[depths>.05]
        stats.append([int(m[:,0].sum()),int(sum(m[:,0]>0)),round(float(m[:,1].max()),3),round(float(m[:,2].max()),3),round(float(np.percentile(pos,95)),3) if len(pos) else 0,round(float(m[:,3].sum()),2),int(sum(m[:,3]>0)),int(m[:,2].argmax()+1)])
        print(tag,j,stats[-1],flush=True)
    (w/'qc'/f'{tag}-layers.json').write_text(json.dumps(stats))
