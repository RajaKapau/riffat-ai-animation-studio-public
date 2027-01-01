"""Measure the evaluated, reloaded composition including mask and armature."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import resource
import sys
import time
import json
import numpy as np
import bpy
from build import load,field,tree,build,fingerprint
from scene04 import graph_hash
from fixtures import polar


def norm(v):
    return np.linalg.norm(v,axis=-1)


def qc(root,k):
    start=time.process_time()
    cfg=json.loads((root/'mapping.json').read_text())
    d=json.loads((root/'blueprint.json').read_text())
    bp=d['blueprint']
    scene,obj=load(root/(k+'.blend'),cfg)
    rig=obj.find_armature()
    bone=rig.pose.bones[cfg['head']]
    dg=bpy.context.evaluated_depsgraph_get()
    m=np.load(root/'mesh.npz')
    src=np.load(root/'positions.npz')
    keep=np.ones(len(src['labels']),bool)
    if k=='C':
        keep=~np.isin(src['labels'],d['remove'])
    if k=='D':
        keep=src['labels']<0
    objects=[obj]+sorted([o for o in scene.objects if o.get('hair05')],key=lambda o:o.name)
    coords=[]
    indices=[]
    materials=[]
    ids=[]
    roots={}
    counts=Counter()
    static=sha256()
    trace=sha256()
    static.update(str([graph_hash(slot.material) for slot in obj.material_slots]).encode())
    for j,o in enumerate(objects):
        me=o.evaluated_get(dg).data
        x=field(me.vertices,'co',3)
        f=field(me.loops,'vertex_index',1,'i').reshape(-1,3)
        uv=field(me.uv_layers['UV0'].data,'uv',2).reshape(-1,3,2)
        if j==0:
            slots=field(me.polygons,'material_index',1,'i').ravel()
            labels=src['labels'][keep]
            expected=src['B'] if k in 'AD' else np.load(root/'enhanced.npz')['x']
            assert np.allclose(x,expected[keep],atol=2.e-6,rtol=0)
            safe=~np.isin(slots,cfg['slots'])
            for a in (x[f[safe]],uv[safe],slots[safe]):
                static.update(a.tobytes())
            ids.append(labels[f[:,0]])
        else:
            slots=np.full(len(f),o['slot'])
            assert o.material_slots[0].material==obj.material_slots[o['slot']].material
            ids.append(np.full(len(f),len(cfg['groups'])+j))
            counts[o['kind']]+=1
            if o['region']!='scalp':
                roots[o.name]=(o['root'],o['parent_surface'],o['kind'])
        me.calc_tangents(uvmap='UV0')
        tangent=field(me.loops,'tangent',3).reshape(-1,3,3)
        h=np.isin(slots,cfg['slots'])
        assert all(np.isfinite(a).all() for a in [x,uv,tangent])
        counts['short_tangent_corners']+=int((norm(tangent[h])<.5).sum())
        q=x[f[h]].astype(float)
        counts['degenerate']+=int((norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]))<1.e-14).sum())
        a,b,c=uv[h].transpose(1,0,2)
        counts['flat_uv']+=int((abs((b-a)[:,0]*(c-a)[:,1]-(b-a)[:,1]*(c-a)[:,0])<1.e-13).sum())
        if k!='A':
            flow=field(me.attributes['H05_strand_direction'].data,'vector',3)
            counts['short_flow']+=int((norm(flow[np.unique(f[h])])<.5).sum())
            counts['brow_points']+=int((field(me.attributes['H05_brow_overlap'].data,'value',1)>0).sum())
        indices.append(f+sum(map(len,coords)))
        coords.append(x)
        materials.append(slots)
        for a in (x,f,uv,slots):
            trace.update(a.tobytes())
    x,f,s,l=np.vstack(coords),np.vstack(indices),np.concatenate(materials),np.concatenate(ids)
    h=np.isin(s,cfg['slots'])
    assert (l[h]>=0).all()
    np.savez(root/(k+'-geom.npz'),x=x,f=f,s=s,l=l)
    hair=tree(x,f[h])
    labels=l[h]
    cross=Counter()
    for i,j in hair.overlap(hair):
        if i<j and labels[i]!=labels[j]:
            cross[tuple(sorted((int(labels[i]),int(labels[j]))))]+=1
    cats={'head':cfg['face']+cfg['eyes']+d.get('head_extra',[]),'accessory':cfg['crown']}
    cats['body']=np.setdiff1d(s,cfg['slots']+cfg['exclude']+cats['head']+cats['accessory'])
    hits={name:len(hair.overlap(tree(x,f[np.isin(s,slots)]))) for name,slots in cats.items()}
    core=np.isin(materials[0],cfg['slots'])
    support=tree(x,np.vstack([indices[0][core]]+[indices[i] for i,o in enumerate(objects)
                                             if i and o['kind']=='lock']))
    trees={o['hair05']:tree(coords[i],indices[i]-sum(map(len,coords[:i])))
           for i,o in enumerate(objects) if i and o['kind']=='lock'}
    if core.any():
        trees['source']=tree(x,indices[0][core])
    gaps={}
    for name,(pt,parent,kind) in roots.items():
        parent_tree=trees.get(parent,trees.get('source'))
        target=parent_tree if kind=='lock' else support
        if target is None:
            raise ValueError('unresolved parent '+parent)
        gaps[name]=dict(parent=parent,mm=target.find_nearest(pt)[3]*1000,
                        contact=bool(target.overlap(trees[name])) if kind=='lock' else None)
    rays=[]
    for az in np.linspace(-np.pi,np.pi,120,endpoint=False):
        end=np.interp(az,*np.array(bp['scalp']['hairline']).T)
        for a in np.linspace(.01,.97,28)*end:
            ray=polar(a,az)*d['radii']
            rays.append(hair.ray_cast(bp['head']['origin_m'],ray,2.5*bp['head']['unit_m'])[3] is not None)
    before=rig.matrix_world@bone.matrix
    bone.rotation_mode='XYZ'
    bone.rotation_euler=(-.07,0,.14)
    bpy.context.view_layer.update()
    transform=np.array(rig.matrix_world@bone.matrix@before.inverted())
    assert not np.allclose(transform,np.eye(4))
    posed=np.vstack([field(o.evaluated_get(dg).data.vertices,'co',3) for o in objects])
    error=norm(posed-(x@transform[:3,:3].T+transform[:3,3]))
    moving=np.unique(f[h])
    peak=float(error[moving].max()*1000)
    assert np.isfinite(peak)
    packed=sum(bool(im.packed_file) for im in bpy.data.images)
    if k in 'CD':
        assert scene['H05_parts']==fingerprint(build(d,{'C':'partial','D':'full'}[k]))
    stats=dict(geometry=trace.hexdigest(),control=static.hexdigest(),packed=packed,
               faces=int(h.sum()),vertices=len(moving),counts=counts,contact_pairs=hits,
               clump_contacts=len(cross),cross_pairs=sum(cross.values()),root_checks=gaps,
               coverage=float(np.mean(rays)),pose_max_mm=peak,
               pose_added_mm=float(error[len(coords[0]):].max(initial=0)*1000),
               cpu=time.process_time()-start,rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    (root/(k+'-check.json')).write_text(json.dumps(stats,indent=2))


if __name__=='__main__':
    for tag in sys.argv[2:]:
        qc(Path(sys.argv[1]),tag)
