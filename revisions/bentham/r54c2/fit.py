"""Bounded seam-aware deltas in rest space. Preserve original animation as an independent Action."""
from pathlib import Path
import sys,json
import numpy as np
from scipy.ndimage import gaussian_filter1d,maximum_filter1d
from scipy.spatial.distance import cdist
from scipy.sparse import csr_matrix
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'r54b1'))
from hair import skin_matrix,invert
from direction import unit
def clamp(x,m):
    return x*np.minimum(1,m/np.maximum(1e-8,np.linalg.norm(x,axis=-1,keepdims=True)))
def strain(X,base,t):
    a,b=np.unique(np.sort(np.vstack([t[:,[k,k-1]] for k in range(3)])),axis=0).T
    L=np.linalg.norm(base[a]-base[b],axis=1)
    out={}
    for limit in [.001,.005,.01]:
        i,j=a[L>limit],b[L>limit]
        ratio=np.linalg.norm(X[:,i]-X[:,j],axis=-1)/L[L>limit]
        f,e=np.unravel_index(np.argmax(ratio),ratio.shape)
        out[str(limit)]=dict(pct=np.round(np.percentile(100*(ratio-1),[50,95,99,100]),3).tolist(),edge=[int(i[e]),int(j[e])],rest_mm=float(1000*L[L>limit][e]),frame=int(f)+1)
    return out
def bake(w,mode):
    g=dict(np.load(w/'geometry.npz'));p=dict(np.load(w/'pose.npz'));p['mats']=p['pose']
    profile=json.loads((root/'r54c/profiles/cloth.json').read_text())
    X=np.load(w/'before.npy','r');base=g['base'];t=g['tri']
    panel=np.vstack([t[a:b+1]for h in profile['layers']for a,b in (h['inner'],h['outer'])])
    if mode=='check':
        for tag in ['before','trial','after']:
            if not (w/(tag+'.npy')).exists():continue
            result=strain(np.load(w/(tag+'.npy'),'r'),base,panel)
            (w/f'qc/{tag}-strain.json').write_text(json.dumps(result,indent=2))
            print(tag,result,flush=True)
        return
    pi=np.load(w/'qc/before-depth0.npz');z=pi['depths']
    hits=pi['tri'][z.max(0)>.05]
    h=profile['layers'][0];u,v=h['inner'];inner=np.unique(t[u:v+1])
    ids=np.unique(panel);x=base[ids];a=cdist(x,base[np.unique(hits)]).min(1)
    local=np.exp(-.5*(a/.012)**2)*(a<.031)*np.isin(ids,inner)
    peak=maximum_filter1d(np.clip(z.max(1)/.42,0,1),size=5)
    pulse=gaussian_filter1d(peak,1.1)
    # Use case-specific direction from the actual outer sheet in rest space.
    u,v=h['outer'];tri=t[u:v+1];r,s,o=base[tri].transpose(1,0,2)
    normals=unit(np.cross(s-r,o-r))
    nearest=cdist(x,base[tri].mean(1)).argmin(1)
    n=normals[nearest]
    print('local',np.sum(local>0),n[local>.8].mean(0),flush=True)
    delta=-n[None]*local[None,:,None]*pulse[:,None,None]*float(mode)*.001
    # Hem de-stretch uses the same local deformation field on both shells.
    if float(mode)>0:
        j=g['names'].tolist().index(profile['carrier'])
        H=p['root']@p['pose'][:,j]@np.linalg.inv(g['rest'][j])
        region=(x[:,2]<.929)&(x[:,1]>.007)&(x[:,0]<-.012)
        sel=ids[region];center=base[sel]
        y=(X[:,sel]-H[:,None,:3,3])@np.linalg.inv(H[:,:3,:3]).transpose(0,2,1)-center
        dist=cdist(center,center)
        weight=np.exp(-.5*(dist/.017)**2);weight/=weight.sum(1,keepdims=True)
        field=(y.transpose(0,2,1)@weight.T).transpose(0,2,1)-y
        mask=np.clip((.929-center[:,2])/.038,0,1)*np.clip((center[:,1]-.007)/.041,0,1)*np.clip((-center[:,0]-.012)/.034,0,1)
        gain=gaussian_filter1d(np.clip((np.linalg.norm(field,axis=2)-.005)/.018,0,1),1.0,axis=0)
        M=skin_matrix(g,p,H,sel)
        d=clamp(field,.012)*gain[:,:,None]*mask[None,:,None]
        delta[:,region]+=(invert(M)@d[...,None])[...,0]
    keep=np.max(abs(delta),axis=(0,2))>.00001
    ids=ids[keep];delta=delta[:,keep]
    U,S,V=np.linalg.svd(delta.reshape(575,-1),full_matrices=False)
    r=min(22,int(sum(S>.00012)));coef=U[:,:r]*S[:r]
    scale=np.maximum(1e-9,abs(coef).max(0));basis=(V[:r]*scale[:,None]).reshape(r,-1,3);weights=coef/scale
    np.savez(w/'patch.npz',ids=ids,weights=weights,basis=basis)
    M=skin_matrix(g,p,np.tile(np.eye(4),(575,1,1)),ids)
    move=np.einsum('fvij,fvj->fvi',M,np.einsum('fr,rvj->fvj',weights,basis))
    print('modes',r,len(ids),'peak mm',np.linalg.norm(move,axis=2).max()*1000)
    trial=np.lib.format.open_memmap(w/'trial.npy',mode='w+',dtype='f',shape=X.shape)
    trial[:]=X;trial[:,ids]+=move;trial.flush()
if __name__=='__main__':bake(Path(sys.argv[1]),sys.argv[2])
