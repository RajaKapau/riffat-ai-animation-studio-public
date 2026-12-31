"""Blender 4.3 head-local interface. The caller supplies a clean normalized rest mesh."""
import bpy
import json
import numpy as np
from mathutils.bvhtree import BVHTree
from geometry import Part, construct, fibers, unit


def surface(head, bp):
    scale = bp['head']['unit_m']
    origin = np.array(bp['head']['origin_m'])
    head.data.calc_loop_triangles()
    v = (np.array([x.co[:] for x in head.data.vertices])-origin)/scale
    tri = np.array([tuple(x.vertices) for x in head.data.loop_triangles])
    bvh = BVHTree.FromPolygons(v.tolist(),tri.tolist(),all_triangles=True)

    def project(direction):
        p, _, i, _ = bvh.ray_cast((0,0,0),unit(np.array(direction)))
        if p is None:
            raise ValueError('missing scalp surface')
        return np.array(p), dict(triangle=i,point=list(p), target=head.name)
    return bvh, project


def mesh(name, v, tri, mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata(v.tolist(), [], tri.tolist())
    data.update()
    if data.validate():
        raise ValueError('Blender repaired invalid geometry')
    data.polygons.foreach_set('use_smooth',np.ones(len(tri),bool))
    data.materials.append(mat)
    return bpy.data.objects.new(name,data)


def curves(name, paths, mat, radius):
    data = bpy.data.curves.new(name,'CURVE')
    data.dimensions = '3D'
    data.bevel_depth = radius
    data.bevel_resolution = 0
    data.materials.append(mat)
    for p in paths:
        if not np.isfinite(p).all() or len(p)<2:
            raise ValueError('invalid curve')
        line = data.splines.new('POLY')
        line.points.add(len(p)-1)
        line.points.foreach_set('co',np.column_stack([p,np.ones(len(p))]).astype('f').ravel())
        line.points.foreach_set('radius',np.linspace(1.,.08,len(p),dtype='f'))
    return bpy.data.objects.new(name,data)


def source_parts(objects, bp):
    # Prepared triangle meshes in head-local coordinates, one semantic region per object.
    result = {}
    for o in objects:
        me = o.data
        me.calc_loop_triangles()
        tris = np.array([tuple(t.vertices) for t in me.loop_triangles])
        if not me.uv_layers.active or not o.get('lock') or o['lock'] in result:
            raise ValueError('require UV and unique lock names')
        uv = np.array([[tuple(me.uv_layers.active.data[k].uv) for k in t.loops]
                       for t in me.loop_triangles])
        vertices = (np.array([v.co[:] for v in me.vertices])-bp['head']['origin_m'])/bp['head']['unit_m']
        result[o['lock']] = Part(vertices,tris,uv,o['region'],o['layer'],
                                 np.array(json.loads(o['guide'])),json.loads(o['anchor']))
    return result


def load_groom(path):
    with np.load(path, allow_pickle=False) as d:
        p,r,i,g = d['points'], d['radii'], d['offsets'], d['guides']
        if (p.shape!=(len(r),3) or i.shape!=(len(g)+1,) or i[0]!=0 or i[-1]!=len(p)
                or (np.diff(i)<2).any() or not np.isfinite(p).all() or not np.isfinite(r).all()
                or np.any(r<=0) or not np.isin(g,[0,1]).all()):
            raise ValueError('invalid AnyHair arrays')
        return [(p[a:b],r[a:b],flag) for a,b,flag in zip(i[:-1],i[1:],g)]


def contact(path, project, scale, origin):
    """Correct interior CVs only. Require explicit scalp binding, never fit remote roots."""
    points = (path-origin)/scale
    skin = np.array([project(p)[0] for p in points])
    if np.linalg.norm(points[0]-skin[0])*scale > .0001:
        raise ValueError('provide an explicit matching scalp and collider')
    inside = np.linalg.norm(points,axis=1)+1e-5 < np.linalg.norm(skin,axis=1)
    inside[0] = False
    points[inside] = skin[inside]+unit(skin[inside])*(.0002/scale)
    return points*scale+origin


def build(head, existing, bp, mode, backend, representation, material, *,
          collection, external=None, tessellation=None):
    if representation not in ('mesh','groom','hybrid') or backend not in ('native','anyhair'):
        raise ValueError('unknown hair selection')
    _, project = surface(head,bp)
    old = source_parts(existing,bp) if mode!='C' else None
    parts = construct(bp,project,old,mode,**(tessellation or {}))
    origin,scale = np.array(bp['head']['origin_m']),bp['head']['unit_m']
    def link(o):
        o.parent = head
        collection.objects.link(o)
        return o
    guides = [p.guide*scale+origin for p in parts.values() if len(p.guide)]
    strand_paths = []
    if representation!='mesh':
        if backend=='anyhair':
            if external is None:
                raise ValueError('require audited AnyHair curves in head-local meters')
            native_data = [(contact(x,project,scale,origin),r,g)
                           for x,r,g in load_groom(external)]
            strand_paths = [x for x,_,guide in native_data if not guide]
            guides = [x for x,_,guide in native_data if guide]
        else:
            if mode!='C':
                raise ValueError('native followers require blueprint ring correspondence')
            strand_paths = [p*scale+origin for p in fibers(bp,parts,bp['controls']['fibers_per_lock'],project)]
    if guides:
        g = link(curves('Editable guides',guides,material,0))
        g.hide_render = True
        g.hide_set(True)
        if backend=='native' or representation=='mesh':
            g['locks'] = json.dumps([k for k,p in parts.items() if len(p.guide)])
    if representation!='groom':
        for key,p in parts.items():
            o = link(mesh(key,p.vertices*scale+origin,p.triangles,material))
            o.data.uv_layers.new(name='RootTip').data.foreach_set('uv',p.uv.astype('f').ravel())
            o['lock'],o['region'],o['layer'] = key,p.region,p.layer
            o['guide'],o['anchor'] = json.dumps(p.guide.tolist()),json.dumps(p.anchor)
    if strand_paths:
        o = link(curves('Followers '+backend,strand_paths,material,.0037*scale))
        if backend=='anyhair':
            radii = [r for _,r,guide in native_data if not guide]
            for line,values in zip(o.data.splines,radii):
                line.points.foreach_set('radius',np.asarray(values/o.data.bevel_depth,dtype='f'))
    return parts, strand_paths
