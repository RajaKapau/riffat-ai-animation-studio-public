"""Recompute every encoded mode and evaluate displacement on the private cache."""
from audit import *
from soft import *
from scipy.spatial import cKDTree
profile=calibration
validate(profile['soft_tissue'])
q=np.load(w/'surface.npz')
other=np.setdiff1d(np.unique(T[np.any(ch[T]>0,axis=1)]),ids)
p=local(M,X[:,ids]).mean(0)
band=smooth(cKDTree(local(M,X[:,other]).mean(0)).query(p)[0]/.030)
field,outer=modes(p,q['skin'],profile,band)
np.testing.assert_array_equal(field*.04,q['basis'])
for tag in 'BCD':
    co=drive(q['signal'],profile,tag,q['proximity'])
    np.testing.assert_array_equal(co/.04,q[tag])
    delta=(co@field.reshape(len(field),-1)).reshape(len(X),len(ids),3)
    Y=X[:,ids].copy()
    Y+=skin_delta(delta,ids,g['weights'],M,g['rest'])
    np.testing.assert_array_equal(Y,np.load(w/(tag+'.npy'),'r')[:,ids])
    print(tag,'575 frames identical')
