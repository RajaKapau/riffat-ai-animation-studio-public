"""Bentham adapter. Predict G/H/I from a single native F checkpoint."""
from pathlib import Path
import numpy as np,json,sys
from scipy.spatial import cKDTree
from dynamics import fit_response
from dynamics import acceleration, surfaces, settings, smooth
from fit_f import setup

d,w=map(Path,sys.argv[1:3])
g,q,m,roi,ind,ref,t,edges,skin,prox=setup(d,w)
x=(np.load(w/'F.npy','r')[:,roi]-m[:,None,:3,3])@m[:,:3,:3]
f=x[:,ind]
p=q['p']; outer=q['outer']; radius=.069
mean=x.mean(0)
verts=mean[t]
ar=np.linalg.norm(np.cross(verts[:,1]-verts[:,0],verts[:,2]-verts[:,0]),axis=1)/2
area=np.bincount(t.ravel(),weights=np.repeat(ar/3,3),minlength=len(roi))[ind]
other=np.setdiff1d(np.arange(len(roi)),ind)
boundary=smooth(cKDTree(mean[other]).query(p)[0]/.038)
centers,basis=surfaces(p,boundary,area,.087,.156,radius)
linear,ang,omega=acceleration(m,g['rest'][6,:3,3].astype(float),centers,30,boundary="hold")
sides=[outer&(p[:,0]*sign>0) for sign in [1,-1]]
def centroids(a):
    return np.stack([np.average(a[:,mask],axis=1,weights=area[mask]) for mask in sides],1)
obs=centroids(f)
obs-=obs.mean(0)
rz=f[:,outer,2].mean(1).std()
# Solve a 4 by 4 compliance matrix so the controls operate in distance units.
C=np.array([centroids(mode[None])[0,:,:2].ravel() for mode in basis[:4]]).T
assert np.linalg.cond(C)<5
info=dict(centers_m=centers.tolist(),vertical_reference_m=rz,area_m2=float(area.sum()),
          angular_speed_rad_s=float(np.linalg.norm(omega,axis=1).max()))
data=dict(ids=q['ids'],basis=basis*.04)
forces=dict(linear=linear,angular=ang,omega=omega,observed=obs,area=area)
for tag,level in zip('GHI',[4,7,10]):
    controls=settings(dict(lateral_response=level,forward_backward_response=level,angular_inertia=level))
    co,y,target,params=fit_response(f,basis,C,linear,ang,obs,radius,rz,prox,controls,30,
                                    skin,ind,x,edges)
    data[tag]=co/.04
    assert abs(co).max()<.04
    forces[tag]=target
    center=(f+y)[:,outer].mean(1)
    print(tag,center.std(0)*1000,np.percentile(np.linalg.norm(y,axis=2)*1000,[50,95,100]),flush=True)
    assert abs(center[:,2].std()/rz-1)<.04
    np.save(w/(tag+'-local.npy'),f+y)
    info[tag]=dict(controls=controls,**params)
np.savez_compressed(w/'directions.npz',**data)
np.savez(w/'forces.npz',**forces)
(w/'calibration.json').write_text(json.dumps(info,indent=2))
