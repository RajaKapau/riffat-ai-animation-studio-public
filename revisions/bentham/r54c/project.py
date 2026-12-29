"""Sample a signed, local layer field in millimetres with Blender's triangle BVH."""
import numpy as np,json,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
cfg=json.loads((Path(__file__).parent/'profiles/cloth.json').read_text())
w=Path(sys.argv[-1]);g=dict(np.load(w/'geometry.npz'))
X=np.load(w/'A/mesh.npy','r')
def solve(layer):
    def select(pair):return g['tri'][pair[0]:pair[1]+1]
    t=select(layer['inner']);T=select(layer['outer'])
    ids,tri=np.unique(t,return_inverse=True);tri=tri.reshape(-1,3)
    outer,fc=np.unique(T,return_inverse=True);fc=fc.reshape(-1,3).tolist()
    rest=g['base']*1000
    zone=np.exp(-.5*np.sum(((rest[ids]-layer['center'])/layer['width'])**2,1))
    bound=np.linalg.norm(rest[ids,None]-rest[outer],axis=2).min(1)
    mask=(zone>.075)&(bound>.1)&(bound<12)
    edges=np.unique(np.sort(np.vstack([tri[:,[i,(i+1)%3]] for i in range(3)]),axis=1),axis=0)
    index=np.flatnonzero(mask)
    test=tri[(zone[tri].mean(1)>.21)]
    es=edges[mask[edges].all(1)]
    cells=np.vstack((index[:,None].repeat(3,1),test))
    def measure(x,b):
        l=[]
        for point in x.tolist():
            p,n,_,dist=b.find_nearest(point)
            l.append([*n,(point[0]-p.x)*n.x+(point[1]-p.y)*n.y+(point[2]-p.z)*n.z])
        return np.asarray(l)
    raw=[];base=[]
    for f in range(len(X)):
        tree=BVHTree.FromPolygons((X[f,outer]*1000).tolist(),fc,all_triangles=True)
        x=X[f,ids].astype(float)*1000
        field=measure(x[cells].mean(1),tree)
        base.append(field)
        samples=[]
        for stage,margin in enumerate(cfg['margins_mm']):
            delta=np.zeros_like(x)
            for step in range([1,3,4][stage]):
                current=x+delta
                a=field if step==0 else measure(current[cells].mean(1),tree)
                nn=a[:len(index),:3];violation=a[:len(index),3]+margin
                update=np.zeros_like(delta)
                update[index]=-nn*np.maximum(violation,0)[:,None]
                if stage==2:
                    extra=a[len(index):];r=np.maximum(extra[:,3]+margin*.85,0)
                    adjust=np.zeros(len(ids))
                    np.maximum.at(adjust,test.ravel(),r.repeat(3))
                    update[index]=-nn*np.maximum(adjust[index],np.maximum(violation,0))[:,None]
                delta+=update
                delta[~mask]=0
                delta*=np.minimum(1,cfg['max_mm']/np.maximum(1e-8,np.linalg.norm(delta,axis=1,keepdims=True)))
            samples.append(delta)
        raw.append(samples)
    print(len(ids),len(index),len(test),np.percentile(np.array(base)[:,:,3],[0,50,95,99,100]),flush=True)
    return dict(ids=ids,raw=np.array(raw).astype('f'),zone=zone,index=index,field=np.asarray(base,dtype='f'),cells=cells,edges=es,outer=outer,fc=np.array(fc))
for j,l in enumerate(cfg['layers']):np.savez(w/f'field{j}.npz',**solve(l))
