"""Convert signed sample constraints to a compact set of pre-skin correctives."""
from pathlib import Path
import json,sys,numpy as np
from scipy.ndimage import gaussian_filter1d,maximum_filter1d
sys.path.append(str(Path(__file__).resolve().parent/'legacy'))
sys.path.append(str(Path(__file__).resolve().parents[1]/'r54b1'))
from hair import skin_matrix,invert
def unit(x):return x/np.maximum(1e-8,np.linalg.norm(x,axis=-1,keepdims=True))
def project(g,p,q,k):
    ids=q['ids'];ix=q['index'];face=q['cells'][len(ix):];F=q['field'];edge=q['edges']
    M=skin_matrix(g,p,np.broadcast_to(np.eye(4),(len(F),4,4)),ids)
    H=invert(M)
    j=ids[ix];x=g['base'][ids]
    N=np.zeros_like(x)
    tri=g['tri'][np.isin(g['tri'],ids).all(1)]
    tri=np.searchsorted(ids,tri);u,v,w=x[tri].transpose(1,0,2)
    np.add.at(N,tri.ravel(),np.cross(v-u,w-u).repeat(3,0))
    N=unit(N[ix])
    d=np.maximum(0,F[:,:len(ix),3]+1.25)
    near=np.zeros((len(F),len(ids)))
    for a in range(3):
        np.maximum.at(near,(slice(None),face[:,a]),np.maximum(0,F[:,len(ix):,3]+1.35))
    depth=np.maximum(d,near[:,ix])
    adj=np.zeros((len(ids),len(ids)))
    adj[edge[:,0],edge[:,1]]=1
    adj=(adj+adj.T)[ix][:,ix]
    avg=adj/np.maximum(1,adj.sum(1,keepdims=True))
    if k==0:
        vec=q['raw'][:,0,ix]
        corr=(H[:,ix]@vec[...,None])[...,0]
    if k==1:
        vec=q['raw'][:,1,ix]
        corr=(H[:,ix]@vec[...,None])[...,0]
        corr+=.55*np.maximum(0,depth-d)[:,:,None]*N
    if k==2:
        # Correct order along inside normals, inhibit sharp peaks in space and time.
        depth=np.maximum(depth,depth@avg.T*.88)
        depth=np.maximum(depth,maximum_filter1d(depth,3,axis=0)*.85)
        depth=gaussian_filter1d(depth,1.05,axis=0)
        corr=np.minimum(11.5,depth*1.27)[:,:,None]*unit(.55*N+.45*unit(-(H[:,ix]@F[:,:len(ix),:3,None])[...,0]))
    if k!=2:corr=gaussian_filter1d(corr,[.4,.8][k],axis=0)
    corr=np.einsum('ij,fjk->fik',np.eye(len(ix))*.85+avg*.15,corr)
    return j,corr*.001,M[:,ix]
def run(w):
    g=dict(np.load(w/'geometry.npz'));p=dict(np.load(w/'mat.npz'))
    c=json.loads((Path(__file__).parent/'profiles/cloth.json').read_text())
    raw=[];X=np.load(w/'A/mesh.npy','r')
    for k in range(3):
        bundles=[project(g,p,dict(np.load(w/f'field{i}.npz')),k) for i in range(len(c['layers']))]
        ids=np.concatenate([a[0] for a in bundles]);M=np.concatenate([a[2]for a in bundles],1)
        raw.append(np.concatenate([a[1]for a in bundles],1))
    raw=np.stack(raw).astype('f')
    U,S,V=np.linalg.svd(raw.reshape(-1,len(ids)*3),full_matrices=False)
    r=c['rank'];coef=U[:,:r]*S[:r];s=np.maximum(1e-8,abs(coef).max(0));basis=(V[:r]*s[:,None]).reshape(r,-1,3)
    weights=(coef/s).reshape(3,len(X),r)
    np.savez(w/'bake.npz',ids=ids,basis=basis,weights=weights)
    for k,tag in enumerate('BCD'):
        z=np.einsum('fr,rij->fij',weights[k],basis)
        delta=(M@z[...,None])[...,0]
        print(tag,'max error mm',abs(z-raw[k]).max()*1000,'peak',np.linalg.norm(delta,axis=2).max()*1000)
        np.savez(w/f'{tag}.npz',ids=ids,delta=delta)
if __name__=='__main__':run(Path(sys.argv[1]))
