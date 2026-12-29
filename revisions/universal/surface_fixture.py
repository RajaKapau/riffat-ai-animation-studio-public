"""Run from test venv. Uses a temporary Cycles scene with no external inputs."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

HERE = Path(__file__).resolve().parent


def scene_setup(b):
    from mathutils import Vector
    b.ops.object.select_all(action='SELECT')
    b.ops.object.delete()
    s = b.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = 12
    s.cycles.max_bounces = 2
    s.cycles.use_adaptive_sampling = False
    s.cycles.use_denoising = False
    s.cycles.seed = 42
    s.render.resolution_x = s.render.resolution_y = 384
    s.render.resolution_percentage = 100
    s.render.film_transparent = True
    s.render.image_settings.color_mode = 'RGBA'
    s.render.image_settings.color_depth = '16'
    b.ops.object.camera_add(location=(0,-5,0))
    s.camera = b.context.object
    s.camera.rotation_euler = Vector((0,1,0)).to_track_quat('-Z','Y').to_euler()
    s.camera.data.type = 'ORTHO'
    s.camera.data.ortho_scale = 2.3
    for loc, color, size, height, watts in [
        ((-2,-4,2), (1.,.85,.95), .95, 4., 300), ((3,-3,.4), (.42,.68,1.), .6, 4., 240),
        ((0,1,3), (1.,.38,.26), 3., .7, 450), ((-3,1,-1), (.55,.48,1.), 1., 3., 260)
    ]:
        b.ops.object.light_add(type='AREA', location=loc)
        lamp = b.context.object
        lamp.rotation_euler = (-Vector(loc)).to_track_quat('-Z','Y').to_euler()
        lamp.data.shape = 'RECTANGLE'
        lamp.data.size, lamp.data.size_y = size, height
        lamp.data.color, lamp.data.energy = color, watts
    return s


def satin(b, mesh):
    mat = b.data.materials.new('Violet')
    mat.use_nodes = True
    tree = mat.node_tree
    shader = tree.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = .21
    shader.inputs['Metallic'].default_value = .48
    tex = tree.nodes.new('ShaderNodeTexImage')
    tex.image = b.data.images.new('Weave', 256, 256)
    i,j = np.indices((256,256))
    ink = .95 + .05*np.cos((i+j)*np.pi/3)
    tex.image.pixels[:] = np.stack([.55*ink,.19*ink,.86*ink,np.ones_like(ink)], axis=-1).ravel()
    tree.links.new(tex.outputs['Color'],shader.inputs['Base Color'])
    mesh.materials.append(mat)


def build(b, elastic):
    if elastic:
        with np.load(elastic, allow_pickle=False) as d:
            xyz, faces, frames = d['vertices'], d['faces'], d['deformed']
        mesh = b.data.meshes.new('Sphere')
        mesh.from_pydata(xyz.tolist(), [], faces.tolist())
        mesh.update()
        obj = b.data.objects.new('Sphere', mesh)
        b.context.collection.objects.link(obj)
        uv = mesh.uv_layers.new()
        for loop in mesh.loops:
            x,y,z = xyz[loop.vertex_index]
            uv.data[loop.index].uv = (.5+np.arctan2(x,-y)/(2*np.pi),.5+np.arcsin(np.clip(z,-1,1))/np.pi)
    else:
        b.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16)
        obj = b.context.object
        mesh = obj.data
        xyz = np.array([v.co[:] for v in mesh.vertices])
        moved = xyz.copy()
        moved[:,1] -= .12*np.exp(-3*((xyz[:,0]-.35)**2 + xyz[:,2]**2))*np.maximum(0,-xyz[:,1])
        frames = np.array([xyz,moved])
    satin(b, mesh)
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.update()
    return obj, frames


def run(b, output, elastic):
    sys.path.insert(0, str(HERE))
    from bake import bake_copy, basis
    from surface_integrity import inspect_mesh, repair_copy
    scene = scene_setup(b)
    oracle, frames = build(b, elastic)
    base = oracle.copy()
    base.data = oracle.data.copy()
    b.context.collection.objects.link(base)
    m = base.data
    patch = [p.index for p in m.polygons if p.center.y < -.65 and abs(p.center.z)<.60]
    for i in patch:
        m.polygons[i].use_smooth = False
    m.update()
    rules = {'0':dict(faces=patch)}
    assert repair_copy(base, dict(materials=rules))[0] is None
    assert repair_copy(base, dict(enabled=True, materials={'0':{}}))[0] is None
    protected = m.edges[m.loops[m.polygons[patch[0]].loop_start].edge_index]
    protected.use_edge_sharp = True
    assert patch[0] in inspect_mesh(m,rules)['blocked']
    protected.use_edge_sharp = False
    repaired, report = repair_copy(base, dict(materials=rules, enabled=True))
    assert set(report['eligible']) == set(patch), report['blocked']
    assert all(not m.polygons[i].use_smooth for i in patch)
    b.context.collection.objects.link(repaired)
    baked = {}
    for label, source in [('before',base),('after',repaired),('reference',oracle)]:
        baked[label] = bake_copy(source, frames)
        source.hide_render = True
    rows = []
    for frame, target in enumerate(frames, 1):
        scene.frame_set(frame)
        row = dict(frame=frame, patch_faces=len(patch))
        for label, actor in baked.items():
            for item in baked.values():
                item.hide_render = (item != actor)
            ev = actor.evaluated_get(b.context.evaluated_depsgraph_get())
            mesh = ev.data
            xyz = np.array([v.co[:] for v in mesh.vertices])
            assert np.allclose(xyz,target,rtol=0,atol=2e-6)
            assert [material.original for material in mesh.materials] == list(m.materials)
            uv = np.array([v.uv[:] for v in mesh.uv_layers.active.data])
            assert np.array_equal(uv, np.array([v.uv[:] for v in m.uv_layers.active.data]))
            edges = inspect_mesh(mesh,rules)['edges']
            jumps = np.array([e['jump_deg'] for e in edges])
            bend = np.array([e['bend_deg'] for e in edges])
            if label == 'before':
                original, curvature = xyz, bend
                assert jumps.max() > 3
            else:
                assert np.array_equal(original, xyz)
                assert np.array_equal(curvature, bend)
                assert jumps.max() < .1
            row[label] = dict(max_jump_deg=round(float(jumps.max()),4),
                              max_bend_deg=round(float(bend.max()),4),
                              jump_edges=int((jumps>3).sum()))
            scene.render.filepath = str(output/f'{frame}-{label}.png')
            assert 'FINISHED' in b.ops.render.render(write_still=True)
        rows.append(row)
    (output/'geometry.json').write_text(json.dumps(rows))


def compare(output):
    from PIL import Image, ImageFont, ImageDraw
    import cv2
    data = json.loads((output/'geometry.json').read_text())
    for row in data:
        before, after, ref = [cv2.imread(str(output/f"{row['frame']}-{tag}.png"),-1)
                              for tag in ['before','after','reference']]
        assert before.shape == (384,384,4) and before.dtype == np.uint16
        assert np.array_equal(before[:,:,3], after[:,:,3])
        assert np.array_equal(after, ref)
        # Bright visible pixels only, within the intentionally damaged region.
        y,x = np.indices(before.shape[:2])
        intensity = ref[:,:,:3].mean(axis=2)/65535.
        roi = ((x-192)**2+(y-192)**2 < 92**2) & (intensity > .58)
        assert roi.sum() > 40
        for label, img in [('before',before),('after',after)]:
            delta = (img[:,:,:3].mean(axis=2)/65535.) - intensity
            row[label]['highlight_mae'] = round(float(abs(delta[roi]).mean()),6)
        assert row['before']['highlight_mae'] > .01
        row.update(highlight_pixels=int(roi.sum()),silhouette_delta=0,mesh_delta=0,
                   uv_delta=0,equals_smooth_reference=True)
    (output/'metrics.json').write_text(json.dumps(data,indent=2)+'\n')
    print(data)
    img = Image.new('RGB',(960,148+len(data)*430), '#0d1120')
    draw = ImageDraw.Draw(img)
    def label(x,y,text,size,color='#f1f4fd'):
        try:
            font = ImageFont.truetype('DejaVuSans.ttf', size)
        except OSError:
            font = ImageFont.load_default(size=size)
        draw.text((x,y),text,font=font,fill=color)
    label(27,20,'DEV 01    /    SURFACE INTEGRITY',16,'#7bd5da')
    label(27,49,'Gloss continuity on animated geometry',30)
    label(150,112,'A    Flat patch',18,'#ffbb98')
    label(602,112,'B    Local repair',18,'#7bd5da')
    for i,row in enumerate(data):
        y = 148+i*430
        for j,side in enumerate(['before','after']):
            obj = Image.open(output/f'{i+1}-{side}.png').convert('RGBA')
            img.paste(obj,(35+504*j,y),obj)
            label(75+504*j,y+376,f"Max normal jump   {row[side]['max_jump_deg']:.2f}°",17)
        label(432,y+175,('Rest','Peak','Return')[i] if len(data)==3 else ('Rest','Flex')[i],18,'#9badd1')
    img.save(output/'comparison.png')


if __name__ == '__main__':
    if '--' in sys.argv:
        import bpy
        out, *args = sys.argv[sys.argv.index('--')+1:]
        run(bpy, Path(out), args[0] if args else None)
    else:
        parser = argparse.ArgumentParser()
        parser.add_argument('folder', type=Path)
        parser.add_argument('--elastic',type=Path)
        args = parser.parse_args()
        output = args.folder.resolve()
        output.mkdir(parents=True, exist_ok=False)
        cmd = ['blender', '-b','--factory-startup','--disable-autoexec','-t','2',
               '--python-exit-code','1','-P',str(Path(__file__).resolve()),'--',str(output)]
        if args.elastic:
            cmd.append(str(args.elastic.resolve()))
        subprocess.run(cmd,check=True,cwd=output)
        compare(output)
