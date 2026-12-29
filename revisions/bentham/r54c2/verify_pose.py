"""Validate reflected extrinsics, integrity, eye rays, gesture visibility and seam changes after bake."""
from pathlib import Path
from direction import *
from observe import Visibility,separation
import sys
def compare(w):
    g=dict(np.load(w/'geometry.npz'));p=dict(np.load(w/'pose.npz'))
    q=np.load(w/'src/B.npz');shots=q['shot'];port=shots%2==0
    a=np.load(w/'before-pose.npz');b=np.load(w/'after-pose.npz')
    X=np.load(w/'before.npy','r');Y=np.load(w/'after.npy','r');T=np.load(w/'trial.npy','r')
    c=b['cams']
    assert np.array_equal(a['cams'],c) and np.array_equal(a['pose'],b['pose'])
    assert np.max(abs(q['camera'][port]-c[port]))<1e-5
    out={'max_camera_CUB':float(np.max(abs(q['camera'][port]-c[port]))),'NC':[]}
    for rec in json.loads((w/'orbit.json').read_text()):
        ix=shots==rec['shot']
        u=c[ix,:3]-rec['center'];old=np.array(rec['before'])-rec['center']
        v=np.degrees(np.arctan2(u@rec['side'],u@rec['forward']))
        z=np.degrees(np.arcsin(-u[:,2]/norm(u).ravel()))
        assert np.max(abs(v+30))<1e-4 and np.max(abs(z-10))<1e-4
        assert np.max(abs(norm(u)-norm(old)))<1e-5
        assert np.allclose(c[ix,9:12],unit(u),atol=1.e-5)
        out['NC'].append([int(sum(ix)),float(v.mean()),float(z.mean()),float(norm(u).mean())])
    vis=Visibility(w,g,config())
    hair=np.unique(g['tri'][np.isin(g['slots'],[0,1,2,3,4,5,10,11,12])])
    patches=[np.load(w/'patch.npz')['ids'],*[np.load(w/'clearance.npz')[j+'ids']for j in ['225','162']]]
    peak=[];err=[];face=[];marks=[];bounds=[];occ=[];fixed=[];joint=[]
    for i,x in enumerate(Y):
        v,bd,m=vis.read(x,c[i]);marks.append(m);bounds.append(bd);occ.append(v)
        peak.append([np.linalg.norm(x[u]-X[i,u],axis=1).max()*1000 for u in patches])
        face.append(abs(x[hair]-X[i,hair]).max())
        err.append(abs(x-T[i]).max()*1000)
        active=patches[2] if shots[i] in [2,4] else patches[1]
        fixed.append(abs(x[active]-X[i,active]).max())
    bounds=np.array(bounds);occ=np.array(occ);peak=np.array(peak)
    eyes=b['pose'][:,1:3];directions=eyes[:,:,:3,:3]@g['rest'][[10,15],:3,:3].transpose(0,2,1)@np.array([0,-1,0.])
    gaze=separation(directions,c[:,None,:3]-eyes[:,:,:3,3])
    op=p['expr'][:,6:10].max(1)<.55
    out.update(hair_face_delta_mm=float(max(face)*1000),gesturing_arm_delta_mm=float(max(fixed)*1000),max_estimate_error_mm=float(max(err)),peak_patch_mm=peak.max(0).tolist(),moving_frames=np.sum(peak>.01,axis=0).tolist())
    for name,use in [('portrait',port),('medium',~port)]:
        out[name]=dict(head_out=int(np.sum(bounds[use,0].min(1)<0)),upper_out=int(np.sum(bounds[use,1,:3].min(1)<0)),hands_out=int(np.sum(bounds[use,2].min(1)<0)),arms_out=int(np.sum(bounds[use,3].min(1)<0)),limb_face=int(np.isin(occ[use],[2,3,4]).any((1,2)).sum()),eye_angle=np.percentile(gaze[use&op],[50,95,100]).tolist())
    np.savez(w/'qc/occlusion.npz',occ=occ,marks=marks,bounds=bounds,gaze=gaze,peak=peak)
    (w/'qc/pose.json').write_text(json.dumps(out,indent=2));print(out)
    assert out['medium']['upper_out']==out['medium']['hands_out']==out['medium']['arms_out']==0
    assert max(face)<1e-6 and max(fixed)<1e-6
if __name__=='__main__':compare(Path(sys.argv[1]))
