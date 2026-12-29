"""Convert signed sample constraints to a compact set of pre-skin correctives."""
from pathlib import Path
import json,sys,numpy as np
from scipy.ndimage import gaussian_filter1d,maximum_filter1d
sys.path.append(str(Path(__file__).resolve().parent/'legacy'))
sys.path.append(str(Path(__file__).resolve().parents[1]/'r54b1'))
from hair import skin_matrix,invert
def unit(x):return x/np.maximum(1e-8,np.linalg.norm(x,axis=-1,keepdims=True))
def project(g,p,q,k):
    joint=g['names'].tolist().index(settings['carrier'])
    H=p['root']@p['mats'][:,joint]@np.linalg.inv(g['rest'][joint])
    from scipy.spatial.distance import cdist
    from scipy.spatial import cKDTree
    layer=settings['layers'][int(g['base'][q['ids']].mean(0)[0]>0)]
    ids=np.r_[q['ids'],q['outer']]
    base=g['base']*1000.;x=base[ids].astype(float)
    offset=(x-layer['center'])/layer['width']
    radius=np.linalg.norm(offset,axis=1)
    u=cKDTree(base).query(x,k=2)[0][:,1]
    mask=np.clip((2.50-radius)/1.02,0,1)
    mask=mask*mask*(3-2*mask)
    if k==2 and layer['center'][0]<0:
        mask=np.maximum(mask,np.clip((2.7-np.linalg.norm((x-[-150,12,1050])/[43,47,50],axis=1))/.95,0,1))*(mask>0)
    mask[u<.01]=0.
    keep=mask>0
    M=skin_matrix(g,p,H,ids)
    X=np.load(folder/'A/mesh.npy','r')
    field=(X[:,ids]-H[:,None,:3,3])@np.linalg.inv(H[:,:3,:3]).transpose(0,2,1)*1000-x
    dist=cdist(x,x)
    profile=settings['modes'][k] if k!=2 or layer['center'][0]<0 else settings['opposite']
    weights=np.exp(-.5*(dist/profile['radius'])**2)
    is_inner=np.arange(len(ids))<len(q['ids'])
    weights[:,is_inner]*=.72
    weights/=weights.sum(1,keepdims=True)
    mean=(field.transpose(0,2,1)@weights.T).transpose(0,2,1)
    warp=mean-field
    spread=np.linalg.norm(warp,axis=-1)
    severe=np.maximum.reduce([spread,spread@weights.T*1.6,np.full_like(spread,profile['min'])])
    alpha=gaussian_filter1d(np.clip(severe/8,0,1),1.15,axis=0)*profile['blend']
    alpha*=mask
    vec=warp*alpha[:,:,None]
    normal=x*[1,1.55,0]
    normal=unit(normal)
    vec+=normal*alpha[:,:,None]*np.where(is_inner,-profile['gap'],.25)[None,:,None]
    vec=gaussian_filter1d(vec,.54,axis=0)
    corr=(invert(M[:,keep])@vec[:,keep,: ,None])[...,0]
    return ids[keep],corr*.001,(H[:,None,:3,:3]@M[:,keep]).astype('f')
def run(w):
    global folder,settings
    folder=w
    g=dict(np.load(w/'geometry.npz'));p=dict(np.load(w/'mat.npz'))
    c=json.loads((Path(__file__).parent/'profiles/cloth.json').read_text())
    settings=c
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
