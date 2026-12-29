"""Sample the camera to both iris centres and a flagged sleeve edge."""
from pathlib import Path
import numpy as np,ctypes as ct,sys,json
from cinema import read
from audit import ranges

def run(folder,actor,tracks,out):
    lib=ct.CDLL(str(Path('sight.so').resolve()))
    fn=lib.sight
    fn.argtypes=[ct.c_void_p]*3+[ct.c_int,ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_void_p]
    fn.restype=None
    V=np.load(folder/'mesh.npy','r')
    g=np.load(folder/'geometry.npz')
    tri,slot=[np.ascontiguousarray(g[k],'i') for k in ('tri','slots')]
    assert tri.shape==(len(slot),3) and tri.min()>=0 and tri.max()<V.shape[1]
    ids=np.unique(tri[slot==actor['pupil']])
    left=g['base'][ids,0]>np.median(g['base'][ids,0])
    groups=[ids[left],ids[~left]]
    ref=actor.get('watch_edge')
    summary={}
    for label in sorted(k[0] for k in tracks if k.endswith('_P')):
        rows=[]
        for i,M in enumerate(tracks[label+'_P'].astype('f')):
            x=V[i]
            probes=[x[idx].mean(0) for idx in groups]
            if ref:probes.append(x[ref].mean(0))
            v=np.vstack([x,probes])@M[[0,1,3],:3].T+M[[0,1,3],3]
            assert v[:,2].min()>0 and v.dtype==np.float32 and v.flags.c_contiguous
            v[:,:2]/=v[:,2:]
            p=v[len(x):]
            points=p[:,:2].copy()
            mat=np.empty(len(p),'i')
            z=np.empty(len(p),'f')
            fn(v.ctypes.data,tri.ctypes.data,slot.ctypes.data,len(tri),points.ctypes.data,len(p),mat.ctypes.data,z.ctypes.data)
            rows.append([*mat[:2],(p[-1,2]-z[-1])*1000 if ref else 0])
        r=np.array(rows)
        clear=np.isin(r[:,:2],actor['face'])
        summary[label]=dict(neither=ranges(~clear.any(1)),one_or_more=int(clear.any(1).sum()),both=int(clear.all(1).sum()),
                      sleeve_gap_f324_mm=round(float(r[323,2]),3) if ref and len(r)>=324 else None)
        print(label,summary[label],flush=True)
    out.write_text(json.dumps(summary,indent=2)+'\n')
if __name__=='__main__':
    folder,config,tracks,out=sys.argv[1:]
    run(Path(folder),read(config),dict(np.load(tracks)),Path(out))
