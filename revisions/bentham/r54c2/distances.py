"""Signed distance from skirt to proximal legs. Ignore open top rim, retain raw neighbors for checks."""
import numpy as np,sys
from mathutils.bvhtree import BVHTree
g=dict(np.load('geometry.npz'));x=g['base'];t=g['tri'];s=g['slots']
leg=t[s==9];leg=leg[x[leg,2].max(1)>.70]
v,tr=np.unique(leg,return_inverse=True)
polys=tr.reshape(-1,3).tolist()
cloth=np.unique(t[s==8]);h=cloth[x[cloth,2]<1.01]
for mode in sys.argv[sys.argv.index('--')+1:]:
    X=np.load(mode+'.npy','r')
    out=np.zeros((len(X),len(h),5),'f');out[:,:,0]=1
    for f,y in enumerate(X):
        tree=BVHTree.FromPolygons(y[v].tolist(),polys,all_triangles=True)
        for i,u in enumerate(y[h].tolist()):
            p,n,j,d=tree.find_nearest(u,.025)
            if p is not None:
                signed=sum((u[k]-p[k])*n[k] for k in range(3))
                out[f,i]=[signed,*n,j]
    np.savez('qc/'+mode+'-legs.npz',ids=h,data=out,leg=leg)
    print('distance',mode,out[:,:,0].min(),(out[:,:,0]<0).sum(),flush=True)
