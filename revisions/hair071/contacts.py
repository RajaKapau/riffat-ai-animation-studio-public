"""Blender evaluated triangle audit against same-pose and rest controls."""
from pathlib import Path
import json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hair07'))
from surface import tree
from scene import bpy,opening,check

KEYS=['C1','C2','C3']


def evaluate(root,key,keys=KEYS):
    if key not in keys:
        raise ValueError(key)
    check(root,key)
    s,o,_,p=opening(root,key)
    missing=[i.name for i in bpy.data.images if i.source=='FILE' and i.users and not i.packed_file]
    if missing:
        raise ValueError(missing)
    a=np.load(root/'attrs.npz')
    mask=a['region']>=0
    rest=np.load(root/'B-geom.npz')['x']
    array=np.empty_like(rest)
    hair=[]
    for f in range(1,s.frame_end+1):
        s.frame_set(f)
        mesh=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        mesh.vertices.foreach_get('co',array.ravel())
        hair.append(array[mask])
        if f in [1,39,86,101,121]:
            for uv in mesh.uv_layers:
                mesh.calc_tangents(uvmap=uv.name)
                buf=np.empty((len(mesh.loops),3),'f')
                mesh.loops.foreach_get('tangent',buf.ravel())
                if not np.isfinite(buf).all():
                    raise ValueError('invalid tangent')
                mesh.free_tangents()
    np.save(root/(key+'-eval.npy'),hair)


def inspect(root,keys=KEYS,reference='C',extra=None):
    s,o,_,p=opening(root,reference)
    for block in o.data.shape_keys.key_blocks:
        if block.name.startswith('H07.'):
            block.mute=True
    geom=np.load(root/'B-geom.npz')
    face,slot=geom['f'],geom['s']
    a=np.load(root/'attrs.npz')
    label=a['region']
    ids=np.where(label>=0)[0]
    root_mask=a['root_tip'][ids]==0
    strands=face[np.isin(slot,p['layers'])]
    labels=label[strands[:,0]]
    meshes={k:face[np.isin(slot,v)] for k,v in {**p['surface'],**(extra or {})}.items()}
    actual={key:np.load(root/(key+'-eval.npy'),mmap_mode='r') for key in keys}
    data=np.empty_like(geom['x'])
    qc={}
    for f in range(s.frame_end):
        s.frame_set(f+1)
        ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        ev.vertices.foreach_get('co',data.ravel())
        controls={k:tree(data,m) for k,m in meshes.items()}

        def pairs(x):
            h=tree(x,strands)
            hits={k:set(h.overlap(v)) for k,v in controls.items()}
            hits['interlock']={(i,j) for i,j in h.overlap(h) if i<j and labels[i]!=labels[j]}
            return hits

        ref=pairs(data)
        if not f:
            rest=ref
        row={'static':{k:len(v) for k,v in ref.items()}}
        for key in keys:
            x=data.copy()
            x[ids]=actual[key][f]
            hit=pairs(x)
            row[key]={k:dict(total=len(h),new_vs_pose=len(h-ref[k]),new_vs_rest=len(h-rest[k]),
                       new_faces=len({i for i,j in h}-{i for i,j in ref[k]})) for k,h in hit.items()}
            root_error=np.linalg.norm((x[ids]-data[ids])[root_mask],axis=1).max()
            row[key]['root_mm']=float(root_error*1000)
        qc[f]=row
        if f%10==0:
            print(f,[row[k]['eyes']['total'] for k in keys],flush=True)
    (root/'surface.json').write_text(json.dumps(qc,indent=2))


if __name__=='__main__':
    root=Path(sys.argv[1]).resolve()
    for name in sys.argv[2:]:
        if name=='inspect':
            inspect(root)
        else:
            evaluate(root,name)
