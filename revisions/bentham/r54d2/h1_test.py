"""Private-cache checks. Run after h1_qc.py and h1_visibility.py."""
from pathlib import Path
import sys
import numpy as np


def verify(w):
    extra = np.load(w/'h1-rotation.npz')
    delta = np.load(w/'h1-world.npy','r')
    seam = np.load(w/'h1-seam.npz')
    f = np.arange(1,576)
    masks = [f<=61, ((f>=205)&(f<=319)) | (f>=459)]
    assert np.array_equal(seam['f'],np.flatnonzero(masks[1]))
    assert np.max(abs(seam['weights']))<1
    assert not seam['weights'][~masks[1]].any()
    for R,mask,angle in zip(extra['extra'],masks,[4,12]):
        assert np.allclose(R[~mask],np.eye(3))
        assert np.allclose(R@R.transpose(0,2,1),np.eye(3),atol=1e-6)
        assert np.allclose(np.linalg.det(R),1)
        assert np.isclose(np.degrees(np.arccos((np.trace(R,axis1=1,axis2=2).min()-1)/2)),angle)
    assert not delta[~np.logical_or(*masks)].any()
    assert np.max(np.linalg.norm(delta,axis=-1))<.079
    qc = w/'qc'
    strain = np.loadtxt(qc/'h1-strain.csv',delimiter=',')
    assert len(strain)==575 and not strain[:,0].any()
    assert strain[:,2].max()<8 and strain[:,4].max()<20
    A,B = [np.loadtxt(qc/f'h1-area-{x}.csv',delimiter=',') for x in ('A','clearance')]
    assert len(A)==len(B)==575
    assert B[:,0].sum()<.2*A[:,0].sum()
    assert B[:,2].sum()<.5*A[:,2].sum()
    assert B[:,2].max()<=A[:,2].max()
    print('H1 clearance • 575 frames • OK')


if __name__=='__main__':
    verify(Path(sys.argv[1]))
