"""Check actual serialized head, followers and template orientations after reload."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from fixtures import STYLES, blueprint, head, polar, REGIONS
from mathutils.bvhtree import BVHTree
from adapter import surface
from validate01 import digest


def coverage(bp, mode):
    vertices, triangles = [], []
    for obj in bpy.data.collections[mode].objects:
        if obj.type=='MESH' and obj['lock']!='cap':
            offset = len(vertices)
            vertices.extend(v.co[:] for v in obj.data.vertices)
            triangles.extend(tuple(offset+i for i in t.vertices) for t in obj.data.polygons)
    tree = BVHTree.FromPolygons(vertices,triangles,all_triangles=True)
    b = np.linspace(-np.pi,np.pi,96,endpoint=False)
    limit = np.interp(b,*np.array(bp['scalp']['hairline']).T)
    a = limit[None]*np.linspace(.02,.97,24)[:,None]
    labels = np.where(a<.46,'crown',np.where(abs(b)<.81,'front',np.where(abs(b)<1.64,'side','rear')))
    rays = polar(a,b[None])
    result = {}
    for region in REGIONS:
        group = rays[labels==region]
        hits = sum(tree.ray_cast((0,0,0),r)[0] is not None for r in group)
        result[region] = dict(hits=hits,samples=len(group),fraction=hits/len(group))
    return result


def inspect(folder):
    bp = blueprint(folder.name)
    bpy.ops.wm.open_mainfile(filepath=str(folder/'fixture.blend'),load_ui=False,use_scripts=False)
    skull = bpy.data.objects['Head']
    scale = bp['head']['unit_m']
    v,t = head()
    np.testing.assert_array_equal(np.array([x.co[:] for x in skull.data.vertices]),(v*scale).astype('f'))
    np.testing.assert_array_equal(np.array([list(x.vertices) for x in skull.data.polygons]),t)
    scalp,project = surface(skull,bp)
    paths = [np.array([p.co[:3] for p in s.points])/scale
             for s in bpy.data.objects['Followers native'].data.splines]
    roots = np.array([p[0] for p in paths])
    spacing = np.linalg.norm(roots[:,None]-roots[None,:],axis=2)
    samples = np.vstack([p[1:] for p in paths])
    penetrations = sum(np.linalg.norm(p)+1e-5<np.linalg.norm(project(p)[0]) for p in samples)
    info = dict(hair_sha256=digest(hair_only=True),head_unchanged=True,fiber_cvs=len(samples),inside_fiber_cvs=int(penetrations),
                fiber_root_max_mm=max(scalp.find_nearest(r)[3] for r in roots)*scale*1000,
                min_fiber_spacing_mm=float(np.min(spacing+np.eye(len(paths)))*scale*1000))
    info["lock_coverage"] = {mode:coverage(bp,mode) for mode in "ABC"}
    (folder/'inspection.json').write_text(json.dumps(info,indent=2))


for name in STYLES:
    inspect(Path(sys.argv[-1])/name)
