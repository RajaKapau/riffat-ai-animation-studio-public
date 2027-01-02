"""Secondary, numerical-only check on an authorized dense VMD. No audio or camera."""
import json
from pathlib import Path
import struct
import sys
import numpy as np
from scipy.spatial.transform import Rotation,Slerp
from solve import source
from drive import affine
from engine import simulate,transfer,face_guard
from legacy import old


def carriers(data,rig,hz):
    if not data.startswith(b'Vocaloid Motion Data 0002'):
        raise ValueError('VMD2 required')
    tracks={}
    for i in range(struct.unpack_from('<I',data,50)[0]):
        name,f,*v=struct.unpack_from('<15sI7f',data,54+111*i)
        name=name.split(b'\0')[0].decode('cp932','replace')
        tracks.setdefault(name,{})[f]=v
    n=len(tracks['頭'])
    times=np.arange((n-1)*(hz//30)+1)*30/hz
    M=np.tile(np.eye(4),(len(times),1,1))
    unit=.08
    perm=[0,2,1]
    for key in ('センター','上半身','上半身2','首','頭'):
        if set(tracks[key])!=set(range(n)):
            raise ValueError('expected every original integer frame')
        xyzq=np.array([tracks[key][i] for i in range(n)])
        shift=np.stack([np.interp(times,np.arange(n),a) for a in xyzq[:,perm].T],axis=1)
        rot=Slerp(np.arange(n),Rotation.from_quat(xyzq[:,3:]))(times).as_matrix()
        origin=np.asarray(rig[key]['pos'])[perm]*unit
        M=M@affine(rot[:,perm][:,:,perm],origin,shift*unit)
        if key=='上半身2':
            body=M.copy()
    return M,body


def check(root,assets,lib,model,vmd,credit):
    p,groups,idx=source(root)
    rig=json.loads((assets/'rig.json').read_text())['bones']
    data=vmd.read_bytes()
    sampled=carriers(data,rig,30)
    out=dict(credit=credit,frames=len(sampled[0]),fps=30,scope='private numerical carrier test')
    for k in 'ABC':
        runs=[]
        for hz in (60,120):
            if k=='A':
                d=old(root,assets,lib,model,hz,drive=sampled)
            else:
                H,D=carriers(data,rig,hz)
                np.testing.assert_allclose(H[::hz//30],sampled[0],atol=1e-7)
                delta,theta,_=simulate(groups,p,H,D,hz,k=='C',root/'rod.so')
                d=face_guard(groups,transfer(groups,delta[::hz//30],theta[::hz//30],k=='C'),p)
            if not np.isfinite(d).all():
                raise ValueError('divergence')
            runs.append(d)
        out[k]=dict(peak_mm=[float(np.linalg.norm(d,axis=2).max()*1000)for d in runs],
                    rate_rms_mm=float(np.sqrt(np.mean(np.sum((runs[1]-runs[0])**2,axis=2)))*1000))
        print(k,out[k],flush=True)
    (root/'dance.json').write_text(json.dumps(out,indent=2))


if __name__=='__main__':
    check(*map(Path,sys.argv[1:6]),sys.argv[6])
