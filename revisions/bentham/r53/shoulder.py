"""Study the high-variation patch in the sleeve using the approved camera and a bounded local alternative."""
import sys,numpy as np,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
base,target=map(Path,sys.argv[sys.argv.index('--')+1:])
d=np.load(base/'raw/data.npz')
t=d['tri']
v=d['base']
tri=t.tolist()
e=[17567,17569]
patch=t[np.isin(t,e).any(1)]
hood=np.unique(patch)
x=np.load(base/'D/mesh.npy',mmap_mode='r')
cam=np.load(base/'D/rig.npz')['cam']
samples=[]
for i in [1,61,67,73,94,210,312,*range(320,332),453,477]:
    m=cam[i-1].astype(float)
    c=np.linalg.solve(m[[0,1,3],:3],-m[[0,1,3],3])
    geo=x[i-1]
    tree=BVHTree.FromPolygons(geo.tolist(),tri,all_triangles=True)
    gaps=[]
    for a in np.vstack([geo[e].mean(0),geo[patch].mean(1)]):
        u=Vector(a-c)
        hit=tree.ray_cast(Vector(c),u.normalized())
        gaps.append(max(0,(u.length-hit[3])*1000) if hit[3] is not None else 0)
    samples.append(dict(frame=i,front_distance_mm=round(gaps[0],3),exposed_centroids=int(sum(v<.35 for v in gaps[1:]))))
def length(x):return np.linalg.norm(x,axis=-1)
# Local Laplacian approximation in posed space. This experiment is never written into the scene.
points=x[:,hood].copy()
report={}
for factor in (0,.10,.30,.60):
    test=points.copy()
    for j in e:
        neighbours=np.setdiff1d(np.unique(patch[np.isin(patch,j).any(1)]),[j])
        ix=np.searchsorted(hood,j)
        test[:,ix]+=factor*(points[:,np.searchsorted(hood,neighbours)].mean(1)-points[:,ix])
    side=np.searchsorted(hood,e)
    dist=length(test[:,side[0]]-test[:,side[1]])*1000
    ids=np.searchsorted(hood,patch)
    triangles=test[:,ids]
    normals=np.cross(triangles[:,:,1]-triangles[:,:,0],triangles[:,:,2]-triangles[:,:,0])
    if factor==0:initial=normals
    report[factor]=dict(peak_mm=float(dist.max()),median_mm=float(np.median(dist)),min_mm=float(dist.min()),max_displacement_mm=float(length(test-points).max()*1000),normal_reversals=int(np.sum((normals*initial).sum(2)<0)))
target.write_text(json.dumps(dict(samples=samples,rest_mm=float(length(v[e[0]]-v[e[1]])*1000),tests=report),indent=2)+'\n')
print(report,flush=True)
