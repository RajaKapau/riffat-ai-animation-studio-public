"""Estimate touched arm surface and visibility for H1 vs clearance, including turns."""
from pathlib import Path
import ctypes as ct
import sys
import subprocess
import tempfile
import numpy as np
from h1 import apply_delta
d = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(d/'r54c1'))
from direction import config, project
from observe import regions, ptr


def marked_kernel(folder):
    """Instrument the project kernel to collect one hit flag per arm triangle."""
    src = (d/'r54c/contact.cpp').read_text()
    for old,new in [
        ('double* result;', 'unsigned char* touched; double* result;'),
        ('double* output){', 'double* output,unsigned char* hit){'),
        ('a.x=xyz+f*nv;', 'a.touched=hit+f*n; a.x=xyz+f*nv;'),
        ('int g=t[i].group', '''if (t[i].group!=t[j].group)
          touched[t[i].group?i:j]=1;
          int g=t[i].group''')]:
        assert src.count(old)==1
        src = src.replace(old,new)
    target = str(Path(folder)/'hit.so')
    subprocess.run(['c++','-O3','-shared','-fPIC','-x','c++','-','-o',target],
                   input=src,text=True,check=True)
    run = ct.CDLL(target).audit
    run.restype = None
    return run


def main(w,run):
    g = dict(np.load(w/'geometry.npz'))
    t,s,base = g['tri'],g['slots'],g['base']
    t = np.ascontiguousarray(t,'i')
    classes = regions(g,config())[0]
    hit = np.isin(classes,[2,3])
    keep = hit | (np.isin(s,[7,8]) & (classes!=4))
    faces = np.ascontiguousarray(np.c_[t[keep],hit[keep]],'i')
    weld = np.unique(base,axis=0,return_inverse=True)[1].ravel().astype('i')
    moving = np.ascontiguousarray(hit[keep],'i')
    occluders = np.ones(len(t),'i')
    sight = ct.CDLL(str(w/'sight.so')).sight
    sight.restype = None
    cams = np.load(w/'camera.npz')['cam'][2]
    X = np.load(w/'A.npy','c')
    cols = ['touched_cm2','onscreen_cm2','unoccluded_cm2','touched_faces','unoccluded_faces']
    for label in (['Release'] if 'Release' in sys.argv else ['A','clearance']):
        if label=='Release':
            X=np.load(w/'Release.npy','r')
        elif label!='A':
            apply_delta(X,w)
        result = np.zeros((len(X),2,2,4))
        flags = np.zeros((len(X),len(faces)),'uint8')
        run(ptr(base),ptr(faces),len(faces),ptr(weld),ptr(moving),ptr(X),len(X),len(base),
            2,1,ptr(result),ptr(flags))
        rows = np.zeros((len(X),len(cols)))
        for i in np.where(flags.any(1))[0]:
            tris = X[i,faces[flags[i]>0,:3]]
            area = 5000*np.linalg.norm(np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]),axis=-1)
            centers = tris.mean(1)
            u = project(centers,cams[i])
            mask = (np.abs(u[:,:2]) < [.5*9/16,.5]).all(1)&(u[:,2]>0)
            rows[i,[0,1,3]] = [area.sum(),area[mask].sum(),len(area)]
            if not mask.any():
                continue
            z = np.ascontiguousarray(np.vstack([project(X[i],cams[i]),u[mask]]),'f')
            ids = np.arange(len(base),len(z),dtype='i')
            blocked = np.zeros(len(ids),'i')
            sight(ptr(z),ptr(t),ptr(occluders),len(t),ptr(ids),len(ids),ptr(blocked))
            rows[i,[2,4]] = [area[mask][blocked==0].sum(),sum(blocked==0)]
        print(label, 'pairs', result[:,0,1,0].sum(), 'peak mm',result[:,0,1,1].max())
        for col,x in zip(cols,rows.T):
            print(col,'sum, peak, frame, duration', x.sum(),x.max(),x.argmax()+1,int((x>0).sum()),flush=True)
        np.savetxt(w/'qc'/('h1-area-'+label+'.csv'),rows,delimiter=',',header=','.join(cols))


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        main(Path(sys.argv[1]),marked_kernel(tmp))
