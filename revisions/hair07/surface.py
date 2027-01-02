"""Triangle-pair audit relative to rest and to the exact matched pose without dynamics."""
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree
from scene import opening,Path,sys,json


def tree(x,f):
    use,inverse=np.unique(f.ravel(),return_inverse=True)
    return BVHTree.FromPolygons(x[use].tolist(),inverse.reshape(-1,3).tolist(),all_triangles=True)


def inspect(root,frames):
    s,o,arm,p=opening(root,'A')
    for block in o.data.shape_keys.key_blocks:
        if block.name.startswith('H07.'):
            block.mute=True
    g=np.load(root/'B-geom.npz')
    face,slots=g['f'],g['s']
    label=np.load(root/'attrs.npz')['region']
    idx=np.flatnonzero(label>=0)
    strands=face[np.isin(slots,p['layers'])]
    labels=label[strands[:,0]]
    meshes={key:face[np.isin(slots,ids)] for key,ids in p['surface'].items()}
    deltas={k:np.load(root/(k+'120.npy'),mmap_mode='r') for k in 'ABC'}
    data=np.empty_like(g['x'],dtype='f')
    results={}
    if not frames:
        frames=range(s.frame_end)
    if frames[0]!=0:
        raise ValueError("start audit at rest")
    for f in frames:
        s.frame_set(f+1)
        ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        ev.vertices.foreach_get('co',data.ravel())
        surfaces={k:tree(data,m) for k,m in meshes.items()}
        def pairs(x):
            hair=tree(x,strands)
            a={k:set(hair.overlap(v)) for k,v in surfaces.items()}
            a['interlock']={(i,j) for i,j in hair.overlap(hair) if i<j and labels[i]!=labels[j]}
            return a
        ref=pairs(data)
        if f==0:
            rest=ref
        row={'static':{k:len(v) for k,v in ref.items()}}
        for k,d in deltas.items():
            x=data.copy()
            x[idx]+=d[f]
            hit=pairs(x) if f else ref
            row[k]={group:dict(total=len(h),new_vs_pose=len(h-ref[group]),
                       new_vs_rest=len(h-rest[group]),new_faces=len({i for i,j in h}-{i for i,j in ref[group]}))
                    for group,h in hit.items()}
        results[f]=row
        print(f,row['static'],[[v['total']for v in row[k].values()]for k in 'ABC'],flush=True)
    (root/'surface.json').write_text(json.dumps(results,indent=2))


if __name__=='__main__':
    inspect(Path(sys.argv[1]).resolve(),list(map(int,sys.argv[2:])))
