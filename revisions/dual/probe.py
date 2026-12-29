"""Headless engineering probe, eight synthetic swatches. Never character evidence."""
import argparse
import sys
from math import sin, cos, pi
import json
from pathlib import Path
from resource import getrusage, RUSAGE_SELF
from time import perf_counter

import bpy
from mathutils import Vector
from PIL import Image, ImageStat
from controls import fingerprint
from pairing import apply, PROFILES

ROLES = ("skin", "face", "hair", "pupil", "cornea", "fabric", "silk", "metal")


def sphere(radius, location):
    # Blender's primitive operator may enumerate faces in different orders
    # across processes. Keep every polygon and UV corner in fixed order.
    n = 32
    vertices = [(0., 0., radius)]
    for j in range(1, n//2):
        a = 2*pi*j/n
        for i in range(n):
            b = 2*pi*i/n
            vertices.append((radius*sin(a)*cos(b), radius*sin(a)*sin(b), radius*cos(a)))
    end = len(vertices)
    vertices.append((0., 0., -radius))
    faces, uv = [], []
    for j in range(n//2):
        for i in range(n):
            row = 1+j*n
            a, b = row+i, row+(i+1)%n
            lo, hi = i/n, (i+1)/n
            top, bot = 1-2*j/n, 1-2*(j+1)/n
            if j == 0:
                faces.append((0, a, b))
                uv.extend([((lo+hi)/2, top), (lo, bot), (hi, bot)])
            elif j == n//2-1:
                faces.append((a-n, end, b-n))
                uv.extend([(lo, top), ((lo+hi)/2, bot), (hi, top)])
            else:
                faces.append((a-n, a, b, b-n))
                uv.extend([(lo, top), (lo, bot), (hi, bot), (hi, top)])
    mesh = bpy.data.meshes.new('Sample')
    mesh.from_pydata(vertices, [], faces, shade_flat=False)
    mesh.polygons.foreach_set('use_smooth', [True]*len(faces))
    mesh.update()
    layer = mesh.uv_layers.new(name='UV0')
    layer.data.foreach_set('uv', [x for pair in uv for x in pair])
    obj = bpy.data.objects.new('Sample', mesh)
    obj.location = location
    bpy.context.scene.collection.objects.link(obj)
    return obj


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('profile', choices=PROFILES)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--archive', type=Path)
    args = parser.parse_args()
    dest = args.folder.resolve()
    dest.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.use_scripts_auto_execute = False
    scene = bpy.context.scene
    r = scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 384, 192, 100
    r.threads_mode, r.threads = 'FIXED', 4
    r.image_settings.file_format = 'PNG'
    r.film_transparent = True
    r.filepath = str(dest/'samples.png')
    scene.view_settings.view_transform = 'Standard'
    scene.eevee.taa_render_samples = 4
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 4
    scene.cycles.use_denoising = False
    bpy.ops.object.camera_add(location=(0, -10, 0), rotation=(1.57079632679, 0, 0))
    scene.camera = bpy.context.object
    scene.camera.data.type = 'ORTHO'
    scene.camera.data.ortho_scale = 8
    key = Vector((.35, -.8, .48)).normalized()
    bpy.ops.object.light_add(type='SUN', rotation=key.to_track_quat('Z', 'Y').to_euler())
    bpy.context.object.data.energy = 2.6
    scene.world = bpy.data.worlds.new('Fill')
    scene.world.color = (.15, .15, .15)
    sdf = Image.linear_gradient('L').resize((64, 64))
    sdf.convert('RGB').save(dest/'field.png')
    jobs = []
    for i, role in enumerate(ROLES):
        obj = sphere(.86, (2*(i%4)-3, 0, 1-2*(i//4)))
        mesh = obj.data
        mesh.uv_layers.new(name='UV1')
        for attr, value in [('SP_HeadFwd', (0, -1, 0)), ('SP_HeadRight', (1, 0, 0)),
                            ('SP_LightDir', key)]:
            field = mesh.attributes.new(attr, 'FLOAT_VECTOR', 'POINT')
            field.data.foreach_set('vector', list(value)*len(mesh.vertices))
        mesh.materials.append(None)
        base = dest/(role+'.png')
        Image.new('RGB', (8, 8), (178, 116, 86) if i < 2 else (68, 122, 170)).save(base)
        textures = {'BaseMap': str(base)}
        if role == 'cornea':
            # An additive transparent cornea needs an opaque eye underneath.
            textures['MatcapMap'] = str(dest/'field.png')
            backing = sphere(.81, obj.location)
            under = bpy.data.materials.new('Eye backing')
            under.diffuse_color = (.025, .045, .065, 1.)
            backing.data.materials.append(under)
        if role == 'face':
            textures['SDF Shadow Map'] = str(dest/'field.png')
        values = {'Roughness': .32, 'Metallic': float(role == 'metal')}
        if role == 'silk':
            values['Silk Strength 1'] = .65
        if role == 'pupil':
            values['Parallax Strength'] = .05
        name = 'MI_Test_'+('Body' if role in ('fabric', 'silk', 'metal') else role.title())+'01_'+str(i)
        jobs.append((obj, 0, role, name, dict(textures=textures, scalars=values, colors={})))
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'universal'))
    from surface_integrity import inspect_mesh
    jumps = inspect_mesh(jobs[0][0].data, {'0': {}})['jump_faces']
    initial = fingerprint(scene, bpy.context.evaluated_depsgraph_get())
    apply(scene, PROFILES[args.profile], jobs, 'Test', args.archive)
    if initial != fingerprint(scene, bpy.context.evaluated_depsgraph_get()):
        raise RuntimeError('comparison controls changed')
    print('Rendering', r.engine, flush=True)
    start = perf_counter()
    bpy.ops.render.render(write_still=True)
    result = dict(dev01_jump_faces=len(jumps), controls=initial, version=bpy.app.version_string, engine=r.engine,
                  render_seconds=round(perf_counter()-start, 3),
                  peak_process_rss_kib=getrusage(RUSAGE_SELF).ru_maxrss, swatches={})
    image = Image.open(r.filepath).convert('RGBA')
    for i, role in enumerate(ROLES):
        x, y = 96*(i%4)+48, 96*(i//4)+48
        tile = image.crop((x-25, y-25, x+25, y+25))
        mean = ImageStat.Stat(tile).mean
        if min(mean[3], max(mean[:3])) < 1 or (min(mean[0], mean[2]) > 245 and mean[1] < 10):
            raise ValueError(f'empty or missing material: {role}')
        result['swatches'][role] = [round(c, 1) for c in mean]
    (dest/'probe.json').write_text(json.dumps(result, indent=2)+'\n')
    print(result)


if __name__ == '__main__':
    main()
