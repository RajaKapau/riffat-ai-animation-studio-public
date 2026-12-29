import bpy,numpy as np,sys
from pathlib import Path
w=Path(sys.argv[-1])
mesh=bpy.data.objects['Bentham_mesh'].data
def points(k):
    x=np.empty((len(mesh.vertices),3),'f')
    mesh.shape_keys.key_blocks[k].data.foreach_get('co',x.ravel())
    return x
v=points('Bodice • Lift')-points(0)
ids=np.load(w.parent/'R5.4D.4/integrated.npz')['ids']
other=np.setdiff1d(np.nonzero(v[:,2])[0],ids)
print('LIFT',len(other),abs(v[other]).max(initial=0))
np.save(w/'all-lift.npy',v)
