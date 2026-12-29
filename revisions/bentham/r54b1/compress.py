"""Bake a shared basis of pre-skinning corrections. No private mesh data in the repo."""
from hair import *
from pathlib import Path
import sys,json,time,hashlib
from plan import solve

def factor(X,rank):
    # Subspace iteration, fixed random seed. Sign-pinning keeps repeat runs comparable.
    rand=np.random.default_rng(381).standard_normal((len(X),rank+20),dtype='f')
    Q=np.linalg.qr(X.T@rand)[0]
    for step in range(2):
        tmp=np.linalg.qr(X@Q)[0]
        Q=np.linalg.qr(X.T@tmp)[0]
    U,S,V=np.linalg.svd(X@Q,full_matrices=False)
    basis=(Q@V[:rank].T).T
    weights=U[:,:rank]*S[:rank]
    pivot=np.argmax(abs(weights),axis=0)
    scale=weights[pivot,np.arange(rank)]
    return weights/scale,basis*scale[:,None]

def compress(w,o,rank):
    start=time.monotonic()
    c=profile(Path(__file__).parent/'profiles/bentham.json')
    g=dict(np.load(w/'geometry.npz'))
    ids=vertices(g,c['slots'])
    M=np.load(w/'inverse.npy','r')
    a=np.load(w/'A-local.npy','r')
    def fields(tag):
        delta=np.load(w/(tag+'-local.npy'),'r')-a
        return np.einsum('fnij,fnj->fni',M,delta).reshape(len(a),-1)
    X=np.concatenate([fields(t)for t in 'BCDE'])
    coef,basis=factor(X,rank)
    measure={}
    for i,t in enumerate('BCDE'):
        sl=slice(i*len(a),(i+1)*len(a))
        err=np.linalg.norm((coef[sl]@basis-X[sl]).reshape(len(a),-1,3),axis=2)
        measure[t]=[float(np.sqrt((err**2).mean())),float(np.percentile(err,99.9)),float(err.max())]
    print('error rms,99.9,max mm',measure,flush=True)
    values=np.concatenate([np.zeros_like(coef[:len(a)]),coef]).reshape(5,len(a),rank)
    np.savez_compressed(w/'plans/free.npz',ids=ids,basis=basis.reshape(rank,-1,3)*.001,values=values)
    original=profile(o/'profiles/bentham.json')
    preset=c['loose']
    for key,item in preset['families'].items():original['families'][key].update(item)
    original['presets']['F']=dict(original['presets']['C'],**preset['settings'])
    g['names']=g['names'].astype(str)
    q=solve(g,dict(np.load(w/'S/poses.npz')),original,'F')
    keep=np.array([k in preset['families'] for k in q['family']])
    np.savez_compressed(w/'plans/accessory.npz',names=q['names'][keep],rot=q['rot'][:,keep])
    elapsed=time.monotonic()-start
    summary=dict(rank=rank,mm=measure,accessory_bones=int(keep.sum()),seconds=round(elapsed,2),
                 sha=hashlib.sha256(values.tobytes()+basis.tobytes()).hexdigest())
    (w/'qc/compression.json').write_text(json.dumps(summary,indent=2))
    print('seconds',elapsed)
if __name__=='__main__':compress(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]))
