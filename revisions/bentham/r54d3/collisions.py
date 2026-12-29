"""D2 contact kernel. Recheck altered frames or triangles, retaining D2 counts elsewhere."""
from pathlib import Path
import json,runpy,sys,tempfile
import numpy as np
from retime import mapping
from h1_visibility import marked_kernel
from direction import config,project
from observe import regions,ptr

d,w=map(Path,sys.argv[1:3])
tags=sys.argv[3].split(',') if ',' in sys.argv[3] else sys.argv[3]
support=Path(sys.argv[4]) if len(sys.argv)>4 else d/'surface.npz'
sys.argv=['full_audit',str(d)]
k=runpy.run_path(str(Path(__file__).resolve().parents[1]/'r54c2/full_audit.py'))
g,t,s,base,weld,faces,N,run=[k[i] for i in ('g','t','s','base','weld','faces','N','run')]
maps=json.loads((w/'maps.json').read_text())
ref=np.load(d/'qc/pairs-Release.npz')['data']
mask=np.isin(t,np.load(support)['ids']).any(1).astype('i')
labels=regions(g,config())[0]
hit=np.isin(labels,[2,3])
keep=hit|(np.isin(s,[7,8])&(labels!=4))
a=np.ascontiguousarray(np.c_[t[keep],hit[keep]],'i')
move=hit[keep].astype('i')
cam=np.load(d/'Release-native.npz')['cams']
from ctypes import CDLL
sight=CDLL(str(d/'sight.so')).sight
sight.restype=None
occluders=np.ones(len(t),'i')
tri=np.ascontiguousarray(t,'i')


def arm(mesh,kernel):
    stats=np.zeros((len(mesh),2,2,4))
    flags=np.zeros((len(mesh),len(a)),'uint8')
    kernel(ptr(base),ptr(a),len(a),ptr(weld),ptr(move),ptr(mesh),len(mesh),len(base),
           2,1,ptr(stats),ptr(flags))
    rows=np.zeros((len(mesh),4))
    rows[:,:2]=stats[:,0,1,:2]
    for i in np.where(flags.any(1))[0]:
        v=mesh[i,a[flags[i]>0,:3]]
        areas=5000*np.linalg.norm(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]),axis=1)
        u=project(v.mean(1),cam[i])
        visible=(abs(u[:,:2])<[.5*9/16,.5]).all(1)&(u[:,2]>0)
        rows[i,2]=areas.sum()
        if not visible.any():continue
        points=np.ascontiguousarray(np.vstack([project(mesh[i],cam[i]),u[visible]]),'f')
        ids=np.arange(len(base),len(points),dtype='i')
        blocked=np.zeros(len(ids),'i')
        sight(ptr(points),ptr(tri),ptr(occluders),len(tri),ptr(ids),len(ids),ptr(blocked))
        rows[i,3]=areas[visible][blocked==0].sum()
    return rows


with tempfile.TemporaryDirectory() as tmp:
    kernel=marked_kernel(Path(tmp))
    for tag in tags:
        rotation=tag in maps
        mesh=np.load(d/'Release.npy' if tag=='D' else w/(tag+'.npy'),'r')
        assert mesh.shape==(575,len(base),3)
        out=ref.copy() if rotation else np.zeros_like(ref)
        spans=[(i,j-1) for i,_,_,j in maps[tag]] if rotation else [(0,len(mesh))]
        for i,j in spans:
            out[i:j]=0
            run(ptr(base),ptr(faces),len(t),ptr(weld),ptr(mask),ptr(mesh[i:j]),j-i,len(base),N,int(not rotation),ptr(out[i:j]))
        rows=arm(mesh,kernel)
        print(tag,rows[:,0].sum(),(rows[:,3]>0).sum(),out[:,:,:,0].sum(),flush=True)
        np.savez_compressed(w/('audit-'+tag+'.npz'),contacts=out,arm=rows)
