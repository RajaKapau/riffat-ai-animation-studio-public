"""Native validation gates for rest positions, deformed shading and a short rig pose."""
from pathlib import Path
import bpy
import json
import numpy as np
import shutil
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
from scene04 import load, field, snapshot, graph_hash


def evaluated(obj, shading=False):
    bpy.context.view_layer.update()
    ob=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=ob.data
    if shading:
        m.calc_tangents(uvmap=m.uv_layers.active.name)
        n=field(m.corner_normals,'vector',3)
        t=field(m.loops,'tangent',3)
        if not np.isfinite(n).all() or not np.isfinite(t).all():
            raise ValueError('invalid shading vectors')
        invalid=[np.flatnonzero(np.linalg.norm(v,axis=1)<.5).tolist() for v in (n,t)]
        m.free_tangents()
        return invalid
    return field(m.vertices,'co',3)


def pose(obj,cfg):
    rig=obj.find_armature()
    if not rig or not any(m.type=='ARMATURE' and m.object==rig for m in obj.modifiers):
        raise ValueError('active armature required')
    head=rig.pose.bones[cfg['head']]
    prior=head.matrix_basis.copy()
    try:
        head.matrix_basis=prior@Matrix.Rotation(.14,4,'Z')@Matrix.Rotation(-.07,4,'X')
        return evaluated(obj)
    finally:
        head.matrix_basis=prior
        bpy.context.view_layer.update()


def contacts(x,f,active,obstacles):
    points=x.tolist()
    def tree(sel):
        return BVHTree.FromPolygons(points,f[sel].tolist(),all_triangles=True)
    patch=tree(active)
    counts={key:len(patch.overlap(tree(sel))) if sel.any() else 0
            for key,sel in obstacles.items()}
    faces=f[active]
    # Split normals and UV seams duplicate coincident vertices. Exclude only
    # shared points in the evaluated geometry, including exact seam neighbours.
    pairs=[(i,j) for i,j in patch.overlap(patch)
           if i<j and not set(faces[i]).intersection(faces[j])]
    counts['internal']=sum(not np.any(np.all(x[faces[i]][:,None]==x[faces[j]],axis=2))
                           for i,j in pairs)
    return counts


def build(obj,cfg,out):
    raw=np.load(out/'mesh.npz')
    f,s,x=raw['faces'],raw['slots'],raw['x']
    proposals=np.load(out/'positions.npz')
    ids=proposals['labels']
    hair=np.isin(s,cfg['slots'])
    active=np.isin(ids[f],proposals['selected']).any(1)
    head=np.isin(s,cfg.get('face',[])+cfg.get('eyes',[]))
    acc=np.isin(s,cfg.get('crown',[]))
    obstacles={'head':head,'accessory':acc,'other_hair':hair&~active,
               'other':~(hair|head|acc|np.isin(s,cfg.get('exclude',[])))}
    def check(o):
        return [snapshot(o),[graph_hash(o.material_slots[i].material) for i in cfg['slots']],
                [m.name for m in o.material_slots]]
    base=check(obj)
    rest=evaluated(obj)
    if not np.allclose(rest,x,atol=1e-6,rtol=0):
        raise ValueError('require rest pose')
    vectors=evaluated(obj,True)
    posed=pose(obj,cfg)
    if np.max(np.linalg.norm(posed-rest,axis=1))<1e-5:
        raise ValueError('rig did not move')
    ref=contacts(x,f,active,obstacles) if active.any() else {}
    posed_ref=contacts(posed,f,active,obstacles) if active.any() else {}
    stats={'A':dict(contacts=ref,posed_contacts=posed_ref,vectors_invalid=list(map(len,vectors)),invalid_loops=vectors,source=base,
                    vertex_count=len(x),triangles=len(f),pose_motion_m=float(abs(posed-rest).max()))}
    edge=raw['edges']
    def lengths(q):
        return np.linalg.norm(q[edge[:,0]]-q[edge[:,1]],axis=1)
    def normals(q):
        a,b,c=q[f[active]].transpose(1,0,2)
        return np.cross(b-a,c-a)
    source=Path(bpy.data.filepath)
    valid={}
    for tag in 'BCD':
        q=proposals[tag]
        delta=np.linalg.norm(q-x,axis=1)
        moved=delta>0
        if not moved.any():
            stats[tag]=dict(fallback='no supported change')
            continue
        data=dict(max_mm=float(delta.max()*1000),median_moved_mm=float(np.median(delta[moved])*1000),
                  moved=int(moved.sum()),attachment_mm=float(delta[proposals['anchors']].max(initial=0)*1000),
                  outside=int(np.sum(moved & ~np.isin(ids,proposals['selected']))))
        n0,n1=normals(x),normals(q)
        ok=np.linalg.norm(n0,axis=1)>1e-12
        data['new_degenerate']=int(np.sum(ok & (np.linalg.norm(n1,axis=1)<1e-12)))
        data['inverted']=int(np.sum(ok & (np.sum(n0*n1,axis=1)<=0)))
        nonzero=lengths(x)>1e-8
        data['max_strain']=float(np.max(abs(lengths(q)[nonzero]/lengths(x)[nonzero]-1)))
        data['contacts']=contacts(q,f,active,obstacles)
        unsafe=any(data[k] for k in ('new_degenerate','outside','attachment_mm','inverted'))
        if unsafe or data['max_strain']>.16 or any(v>ref[k] for k,v in data['contacts'].items()):
            stats[tag]=dict(data,fallback='failed mesh or intersection gate')
            continue
        _,obj=load(source,cfg)
        obj.shape_key_add(name='Basis',from_mix=False)
        key=obj.shape_key_add(name='HAIR04.'+tag,from_mix=False)
        key.data.foreach_set('co',q.ravel())
        key.value=1
        path=out/(tag+'.blend')
        bpy.ops.wm.save_as_mainfile(filepath=str(path.resolve()),compress=True)
        _,obj=load(path,cfg)
        key=obj.data.shape_keys.key_blocks['HAIR04.'+tag]
        actual=evaluated(obj)
        data['reload']=bool(np.allclose(actual,q,atol=1e-6,rtol=0) and check(obj)==base)
        bad=evaluated(obj,True)
        data['vectors_invalid']=list(map(len,bad))
        data['invalid_loops']=bad
        trial_pose=pose(obj,cfg)
        data['posed_distance_m']=float(np.max(np.linalg.norm(trial_pose-posed,axis=1)))
        data['posed_contacts']=contacts(trial_pose,f,active,obstacles)
        data['pose_contact_review']=[k for k,v in data['posed_contacts'].items() if v>posed_ref[k]]
        data['pose_outside_mm']=float(np.linalg.norm(trial_pose[~moved]-posed[~moved],axis=1).max(initial=0)*1000)
        key.value=0
        data['exact_reset']=bool(np.array_equal(rest,evaluated(obj)))
        key.value=1
        if (data['pose_outside_mm']>.001 or set(data['pose_contact_review'])-{'internal'}
                or data['posed_contacts']['internal']>ref['internal']
                or not data['reload'] or not data['exact_reset'] or data['posed_distance_m']>delta.max()+1e-5
                or any(set(a)-set(b) for a,b in zip(bad,vectors))):
            data['fallback']='failed reload, pose or shading gate'
        else:
            valid[tag]=True
        stats[tag]=data
        print(tag,data,flush=True)
    shutil.copyfile(source,out/'A.blend')
    for tag in 'BCD':
        if tag not in valid:
            shutil.copyfile(source,out/(tag+'.blend'))
    (out/'validation.json').write_text(json.dumps(stats,indent=2))
