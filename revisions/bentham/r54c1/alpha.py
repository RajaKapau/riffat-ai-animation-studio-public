"""Recheck hair cards with perspective-correct UV and nearest alpha on native samples."""
from pathlib import Path
import numpy as np,sys,json
from direction import config,project
from observe import regions
from PIL import Image
def evaluate(w):
    g=dict(np.load(w/'geometry.npz'));c=config()
    n=dict(np.load(w/'native.npz'))
    labels,m,_=regions(g,c)
    chosen=labels==1
    t=g['tri'][chosen];uv=g['uv'].reshape(-1,3,2)[chosen]
    slots=g['slots'][chosen]
    alpha={i:np.asarray(Image.open(w/g['maps'][i][2:]).getchannel('A')) for i in [11,12]}
    out={}
    for file in sorted((w/'checks').glob('*.npy')):
        f=int(file.stem);a=n['cameras'][f-1];x=np.load(file)
        p=project(x,a);tri=p[t]
        lo,hi=tri.min(1),tri.max(1)
        result=[]
        for idx in m[:2]:
            count=0
            for u in p[idx]:
                ix=np.flatnonzero(((lo[:,:2]<=u[:2])&(u[:2]<=hi[:,:2])).all(1)&(lo[:,2]<u[2]-.001))
                for j in ix:
                    h=tri[j]
                    A=np.c_[h[:,:2],np.ones(3)].T
                    if abs(np.linalg.det(A))<1.e-12:continue
                    b=np.linalg.solve(A,np.r_[u[:2],1])
                    if min(b)<0:continue
                    z=b/h[:,2]
                    if 1/z.sum()>=u[2]-.001:continue
                    U,V=(z@uv[j]/z.sum())%1
                    texture=alpha[slots[j]];height,width=texture.shape
                    if texture[int((1-V)*height)%height,int(U*width)%width]/255>=.38:
                        count+=1;break
            result.append(count)
        out[f]=result
    (w/'alpha.json').write_text(json.dumps(out,indent=1));print(out)
if __name__=='__main__':evaluate(Path(sys.argv[1]))
