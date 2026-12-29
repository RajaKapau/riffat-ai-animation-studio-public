"""Inspect the full panel edges and correction velocity. Never treat visibility as proof of a fault."""
from pathlib import Path
import numpy as np,json,sys
def runs(flags):
    v=np.diff(np.r_[0,flags,0]);return [[int(a+1),int(b)]for a,b in zip(np.where(v>0)[0],np.where(v<0)[0])]
def stats(z):return np.round(np.percentile(z,[50,95,99,100]),5).tolist()
def norm(x):return np.linalg.norm(x,axis=-1)
def review(w):
    g=np.load(w/'geometry.npz');X=np.load(w/'A/mesh.npy','r');out={}
    cfg=json.loads((Path(__file__).parent/'profiles/cloth.json').read_text())
    tri=np.vstack([g['tri'][a:b+1]for h in cfg['layers'] for a,b in (h['outer'],h['inner'])])
    ids,faces=np.unique(tri,return_inverse=True);faces=faces.reshape(-1,3)
    i,j=np.unique(np.sort(np.vstack([faces[:,[k,k-1]]for k in range(3)])),axis=0).T
    ref=norm(g['base'][ids[i]]-g['base'][ids[j]])
    x=X[:,ids];use=ref>.001
    def strain(y):return stats(100*(norm(y[:,i[use]]-y[:,j[use]])/ref[use]-1))
    for tag in 'ABCD':
        res=out[tag]={};y=x.copy()
        if tag!='A':
            q=np.load(w/f'{tag}.npz')
            y[:,np.searchsorted(ids,q['ids'])]+=q['delta']
            res['delta_mm']=stats(norm(q['delta'])*1000)
        res['edge_strain_pct']=strain(y)
        res['displacement_derivatives']=[stats(1000*norm(np.diff(y,axis=0,n=k))) for k in [1,2,3]]
        res['delta_per_frame_mm']=stats(1000*norm(np.diff(y-x,axis=0)))
        for l in range(2):
            m=np.load(w/f'qc/{tag}-depth{l}.npz')['metrics']
            res[f'layer{l}']=[runs(v>0)for v in m.T]
        a=np.loadtxt(w/f'qc/{tag}-visibility.csv',skiprows=1,delimiter=',')[:,1:]
        res['visibility']=[v.astype(int).tolist()for v in (a.sum(0),(a>0).sum(0),a.max(0),a.argmax(0)+1)]
        print(tag,res['edge_strain_pct'],res.get('delta_mm'),res['delta_per_frame_mm'],res['displacement_derivatives'][-1],res['visibility'][0])
    (w/'qc/stats.json').write_text(json.dumps(out))
if __name__=='__main__':review(Path(sys.argv[1]))
