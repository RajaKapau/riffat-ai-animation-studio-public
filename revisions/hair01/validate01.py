"""Run in isolated Blender processes. Sample coverage inside the authored hairline."""
import hashlib
import json
import resource
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from adapter import build, surface, source_parts
from fixtures import blueprint, polar, unit, REGIONS
from geometry import construct, obj
from studio import bust


def digest(hair_only=False):
    h = hashlib.sha256()
    for o in sorted(bpy.context.scene.objects,key=lambda x:x.name):
        if hair_only and (o.parent is None or o.parent.name!='Head'):
            continue
        h.update(o.name.encode())
        if o.type=='MESH':
            for attr,key,n,dtype in [(o.data.vertices,'co',3,'f'),(o.data.loops,'vertex_index',1,'i')]:
                a = np.empty(len(attr)*n,dtype)
                attr.foreach_get(key,a)
                h.update(a.tobytes())
            if o.data.uv_layers.active:
                uv = np.empty(2*len(o.data.loops),'f')
                o.data.uv_layers.active.data.foreach_get('uv',uv)
                h.update(uv.tobytes())
        if o.type=='CURVE':
            for line in o.data.splines:
                a = np.empty(4*len(line.points),'f')
                line.points.foreach_get('co',a)
                h.update(a.tobytes())
                if hair_only:
                    radius = np.empty(len(line.points),'f')
                    line.points.foreach_get('radius',radius)
                    h.update(radius.tobytes())
    return h.hexdigest()


def flatten(parts, path):
    vs, ts, offset = [], [], 0
    for p in parts.values():
        vs.append(p.vertices)
        ts.append(p.triangles+offset)
        offset += len(p.vertices)
    np.savez(path, vertices=np.vstack(vs), triangles=np.vstack(ts))


def check(bp, parts, scalp, paths):
    scale = bp['head']['unit_m']
    errors, turns, lengths = [], [], []
    sums = dict.fromkeys(REGIONS,0.)
    trees, angles = {}, {q['id']:q['azimuth'] for q in bp['locks']}
    wrong = bad = invalid = collisions = expected = unexpected = 0
    for k,item in parts.items():
        v,t = item.vertices,item.triangles
        tree = BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
        trees[k] = tree
        collisions += len(tree.overlap(scalp))
        a,b,c = v[t].transpose(1,0,2)
        normals = np.cross(b-a,c-a)
        bad += int(np.count_nonzero(np.linalg.norm(normals,axis=1)<1e-10))
        uv = item.uv
        invalid += int((~np.isfinite(uv)|(uv<-.00001)|(uv>1.00001)).sum())
        invalid += int((abs(np.linalg.det(uv[:,1:]-uv[:,:1]))<1e-12).sum())
        if k=='cap':
            wrong += int(((a*normals).sum(1)<=0).sum())
            continue
        # Consistent orientation on a closed 2-manifold and positive signed volume.
        edges = np.column_stack([t.ravel(),np.roll(t,-1,axis=1).ravel()])
        pairs = edges[:,0]*len(v)+edges[:,1]
        wrong += int((np.sort(pairs)!=np.sort(edges[:,1]*len(v)+edges[:,0])).sum())
        volume = np.linalg.det(v[t]).sum()/6
        wrong += int(volume<=0)
        sums[item.region] += float(volume*scale**3*1e6)
        guide = item.guide
        delta = np.diff(guide,axis=0)
        d = unit(delta)
        turns.append(np.arccos(np.clip((d[1:]*d[:-1]).sum(1),-1,1)).max())
        lengths.append(np.linalg.norm(delta,axis=1).min())
        errors.append(scalp.find_nearest(guide[0])[3]*scale*1000)
        for key,other in trees.items():
            if key in ('cap',k) or not tree.overlap(other):
                continue
            if abs(np.angle(np.exp(1j*(angles[k]-angles[key])))) <= bp['overlap_angle_rad']:
                expected += 1
            else:
                unexpected += 1
    b = np.linspace(-np.pi,np.pi,96,endpoint=False)
    limit = np.interp(b,*np.array(bp['scalp']['hairline']).T)
    rays = polar(limit[None]*np.linspace(.02,.97,24)[:,None],b[None])
    uncovered = sum(trees['cap'].ray_cast((0,0,0),r)[0] is None for r in rays.reshape(-1,3))
    return dict(meshes=len(parts),vertices=sum(len(p.vertices) for p in parts.values()),
                triangles=sum(len(p.triangles) for p in parts.values()),guides=len(errors),
                fibers=len(paths),region_lock_ml=sums,total_lock_ml=sum(sums.values()),
                max_root_error_mm=max(errors),max_turn_deg=float(np.degrees(max(turns))),
                min_guide_step_mm=float(min(lengths)*scale*1000),invalid_uv=invalid,
                degenerate_faces=bad,winding_errors=wrong,scalp_triangle_pairs=collisions,
                cap_gap_rays=uncovered,cap_samples=2304,allowed_overlap_pairs=expected,
                unexpected_overlap_pairs=unexpected)


def collection(name):
    out = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(out)
    return out


def validate(folder, name):
    folder.mkdir()
    bp = blueprint(name)
    head,mat = bust(bp)
    scalp,project = surface(head,bp)
    before = digest()
    reference = construct(bp,project,segments=54,section=16)
    flatten(reference,folder/'ref.npz')
    initial = collection('Source')
    build(head,None,bp,'C','native','mesh',mat,collection=initial,
                  tessellation=dict(segments=12,section=6))
    initial.hide_render = True
    original = source_parts([o for o in initial.objects if o.type=="MESH"],bp)
    rows = {}
    for mode in 'ABC':
        target = collection(mode)
        start = time.process_time()
        parts,paths = build(head,[o for o in initial.objects if o.type=='MESH'],bp,mode,'native',
                            'hybrid' if mode=='C' else 'mesh',mat,collection=target)
        cpu = time.process_time()-start
        if mode=='B':
            for k,p in original.items():
                if p.region not in bp['replacement_mask']:
                    np.testing.assert_array_equal(p.vertices,parts[k].vertices)
                    np.testing.assert_array_equal(p.uv,parts[k].uv)
        rows[mode] = dict(check(bp,parts,scalp,paths),cpu_s=cpu)
        flatten(parts,folder/(mode+'.npz'))
        if mode=='C':
            obj(folder/'locks.obj',parts,bp['head']['unit_m'])
        if mode!='C':
            target.hide_render = True
            target.hide_viewport = True
    initial.hide_viewport = True
    if name=='long':
        bpy.context.scene.camera.data.ortho_scale = .57
        bpy.context.scene.camera.location.z = -.125
    rows['geometry_sha256'] = digest()
    rows['original_scene_sha256'] = before
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'fixture.blend'))
    rows['peak_rss_mib'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    (folder/'qc.json').write_text(json.dumps(rows,indent=2,allow_nan=False))


def reopen(folder):
    rows = json.loads((folder/'qc.json').read_text())
    bpy.ops.wm.open_mainfile(filepath=str(folder/'fixture.blend'),load_ui=False,use_scripts=False)
    if digest()!=rows['geometry_sha256']:
        raise ValueError('reload mismatch')
    rows['reload_equal'] = True
    (folder/'qc.json').write_text(json.dumps(rows,indent=2))


if __name__=='__main__':
    root,stage = sys.argv[-2:]
    for name in ('medium','short','long'):
        folder = Path(root)/name
        if stage=='build':
            validate(folder,name)
        else:
            reopen(folder)
