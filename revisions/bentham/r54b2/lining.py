"""Bake two pose-dependent reliefs on paired, separately textured garment layers."""
from mathutils.bvhtree import BVHTree
from pathlib import Path
import numpy as np,sys,json
def band(x):
    t=np.clip(x,0,1)
    return t*t*(3-2*t)
def blur(x,sd=1.55):
    p=np.arange(-6,7)
    kernel=np.exp(-.5*(p/sd)**2)
    return np.convolve(np.pad(x,6,mode='edge'),kernel/kernel.sum(),mode='valid')
def bvh(tri):
    ids,f=np.unique(tri.ravel(),return_inverse=True)
    tri=f.reshape(-1,3).tolist()
    return ids,lambda v:BVHTree.FromPolygons(v.tolist(),tri,all_triangles=True)
def solve(w):
    cfg=json.loads((Path(__file__).parent/'profiles/bentham.json').read_text())
    g=dict(np.load(w/'geometry.npz'))
    t=g['tri'];x=g['base'].astype(float)*1000
    X=np.load(w/'A/mesh.npy','r')
    pose=np.load(w/'A/poses.npz')['mats']
    root=np.load(w/'approved.npz')['root']
    V,B,W=g['weights'].T
    ids=[];modes=[];values=[];stats=[]
    for part in cfg['lining']:
        def layer(name):
            a,b=part[name]
            assert (g['slots'][a:b+1]==8).all()
            return t[a:b+1]
        inner=layer('inner');outer=layer('outer')
        ii,inside=bvh(inner);jj,outside=bvh(outer)
        def weight(p):
            u=np.sum(((p-part['center'])/part['width'])**2,axis=-1)
            return np.exp(-.5*u)
        local=weight(x[inner].mean(1))>.21
        near=np.linalg.norm(x[jj,None]-x[ii],axis=-1).min(1)
        # Protect joined hems. Fade to zero across the surrounding topology.
        f=weight(x[jj])*band(near/2.4)
        f*=band((f-.04)/.18)
        direction=x[jj]*[1,1.65,0]
        direction/=np.linalg.norm(direction,axis=-1,keepdims=True)
        mode=direction*f[:,None]*.001
        U=np.flatnonzero(np.isin(V,jj));b=B[U].astype(int)
        d=np.searchsorted(jj,V[U])
        disp=np.zeros((len(X),len(jj),3))
        for bone in np.unique(b):
            keep=b==bone
            M=root@pose[:,bone]@np.linalg.inv(g['rest'][bone])
            disp[:,d[keep]]+=((mode[d[keep]]*W[U[keep],None])@M[:,:3,:3].transpose(0,2,1))
        def cuts(i,h,tree):
            return sum(int(local[a]) for a,b in tree.overlap(outside(X[i,jj]+disp[i]*h)))
        raw=[];before=[]
        for i in range(len(X)):
            tree=inside(X[i,ii])
            n=cuts(i,0,tree);before.append(n)
            if n:
                scores=[(n,0)]
                for h in (1.,2.,3.,4.,5.,6.,7.,8.,9.):
                    m=cuts(i,h,tree)
                    scores.append((m,h))
                    if m==0:break
                raw.append(min(scores)[1])
            else:raw.append(0.)
        pad=np.pad(raw,2,mode='edge')
        activation=blur(np.maximum.reduce([pad[a:a+len(raw)] for a in range(5)]))
        after=[cuts(i,h,inside(X[i,ii]))for i,h in enumerate(activation)]
        print('pairs',sum(before),sum(after),'f095',before[94],after[94],activation[94], 'max',activation.max(),flush=True)
        stats.append(dict(before=before,after=after,mm=activation.round(4).tolist()))
        ids.append(jj);modes.append((mode*9).astype('f'));values.append(activation/9.)
    np.savez(w/'plans/lining.npz',ids=np.concatenate(ids),modes=np.concatenate(modes),
             sizes=[len(k)for k in ids],values=np.array(values).astype('f'))
    (w/'qc/lining.json').write_text(json.dumps(stats))
if __name__=='__main__':solve(Path(sys.argv[-1]))
