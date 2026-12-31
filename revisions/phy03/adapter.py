"""Host process: convert Blender bone samples to SI right/up/back, build bake payload."""
import subprocess
from model import Path, sys, np, prev, motion, Coupled, dump, HERE
from scipy.spatial.transform import Rotation

TO_BLENDER = np.array([[1.,0,0],[0,0,-1],[0,1,0]])


def convert(matrices,hz):
    a = np.asarray(matrices)
    r = TO_BLENDER.T@a[:,:3,:3]@TO_BLENDER
    if (not np.isfinite(a).all() or not np.allclose(r.transpose(0,2,1)@r,np.eye(3),atol=1e-5)
            or np.any(np.linalg.det(r)<0)):
        raise ValueError('require rigid world transform')
    return prev.extract(a[:,:3,3]@TO_BLENDER,Rotation.from_matrix(r).as_quat(),hz)


def layer(m,d):
    """Conforming front panels, free normal travel with seam pins and unilateral contact."""
    ids = np.flatnonzero(m.depth>.8)
    remap = np.full(len(m.bind),-1)
    remap[ids] = np.arange(len(ids))
    faces = remap[m.tri[(m.depth[m.tri]>.8).all(1)]]
    start = m.bind[ids].copy()
    start[:,2] -= .0015
    seam = np.abs(start[:,0])-np.abs(m.centers[0,0])
    seam = (np.abs(seam)>.032)|(np.abs(start[:,1]-m.centers[0,1])>.032)
    adjacency = np.zeros((len(ids),len(ids)))
    for k in range(3):
        a,b = faces[:,k],faces[:,k-1]
        adjacency[a,b] = adjacency[b,a] = 1
    adjacency /= adjacency.sum(1,keepdims=True)
    y = np.zeros(len(ids))
    layer_d = d[:,ids].copy()
    hits = 0
    for change in layer_d:
        # Tangentially registered sheet with implicit relaxation of normal displacements.
        goal = change[:,2]
        y = .55*y+.20*(adjacency@y)+.25*goal
        y[seam] = goal[seam]
        hits += np.count_nonzero(y>goal+.0007)
        change[:,2] = y = np.minimum(y,goal+.0007)
    return ids,faces,start,layer_d,hits,seam


def blender(root,mode):
    subprocess.run(['blender','-b','-t','2','--factory-startup','--disable-autoexec',
                    '--python-exit-code','1','--python',str(HERE/'rig.py'),'--',str(root),mode],
                   check=True)


def main(root):
    root.mkdir()
    p,r,w = motion('combined',120)
    np.savez(root/'source.npz',p=p@TO_BLENDER.T,r=TO_BLENDER@r@TO_BLENDER.T)
    blender(root,'extract')
    a,b = convert(np.load(root/'bone.npy'),120)
    m = prev.Fixture()
    d = prev.bake(Coupled().solve(m,a,b,120),120,w)
    refs = np.load(root.parent/'C-combined-120.npy')
    ids,faces,s,outer,hits,seam = layer(m,d)
    np.savez(root/'payload.npz',p=a[::4]@TO_BLENDER.T,r=TO_BLENDER@b[::4]@TO_BLENDER.T,
             bind=m.bind@TO_BLENDER.T,delta=d@TO_BLENDER.T,tri=m.tri,
             cloth=s@TO_BLENDER.T,cloth_d=outer@TO_BLENDER.T,faces=faces,
             ids=ids,pins=np.flatnonzero(m.gate==0),seam=seam)
    dump(root/'host.json',dict(position_error_m=abs(p-a).max(),rotation_matrix_error=abs(r-b).max(),
                               bake_error_mm=1000*abs(d-refs).max(),contact_projections=hits))
    blender(root,'bake')
    blender(root,'reload')


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
