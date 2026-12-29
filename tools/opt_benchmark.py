"""Run with the test venv on Linux. Writes a JSON comparison to stdout."""
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
from time import perf_counter


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def fixture(b, complex_scene):
    if complex_scene:
        b.ops.object.delete()
        b.ops.mesh.primitive_grid_add(x_subdivisions=32, y_subdivisions=32, size=4)
        mesh = b.context.object
        mesh.shape_key_add(name='Basis')
        key = mesh.shape_key_add(name='Wave')
        for point in key.data:
            point.co.z += 0.3 * point.co.x ** 2
        b.ops.object.armature_add()
        rig = b.context.object
        bone = rig.pose.bones[0]
        mesh.vertex_groups.new(name=bone.name).add(list(range(len(mesh.data.vertices))), 1., 'REPLACE')
        mesh.modifiers.new('Rig', 'ARMATURE').object = rig
        pin = mesh.vertex_groups.new(name='Pin')
        pin.add([v.index for v in mesh.data.vertices if v.co.y > 1.8], 1., 'REPLACE')
        cloth = mesh.modifiers.new('Fabric', 'CLOTH')
        cloth.settings.vertex_group_mass = pin.name
        cloth.settings.quality = 3
        mesh.modifiers.new('Smooth', 'SUBSURF').render_levels = 2
        b.context.view_layer.objects.active = mesh
        b.ops.object.particle_system_add()
        hair = mesh.particle_systems[0]
        hair.settings.type = 'HAIR'
        hair.settings.count = 48
        hair.settings.hair_length = 0.4
        hair.use_hair_dynamics = True
        for frame, value in [(1, 0.), (4, 1.)]:
            bone.location.z = value * 0.35
            bone.keyframe_insert('location', frame=frame)
            key.value = value
            key.keyframe_insert('value', frame=frame)
    else:
        mesh = b.context.object
        mesh.data.materials.clear()
        mesh.modifiers.new('Edges', 'BEVEL').width = 0.1
        for frame in (1, 2):
            mesh.rotation_euler.z = 0.22 * frame
            mesh.keyframe_insert('rotation_euler', frame=frame)

    mat = b.data.materials.new('Fixture')
    mesh.data.materials.append(mat)
    mat.use_nodes = True
    tree = mat.node_tree
    color = tree.nodes['Principled BSDF'].inputs['Base Color']
    color.default_value = (0.9, 0.25, 0.1, 1.)
    if complex_scene:
        tex = tree.nodes.new('ShaderNodeTexImage')
        tex.image = b.data.images.new('Grid', 64, 64)
        tex.image.generated_type = 'COLOR_GRID'
        tree.links.new(tex.outputs['Color'], color)
    return mesh


def worker(folder, complex_scene, persistent):
    import bpy as b
    s = b.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = 2
    s.cycles.use_denoising = False
    s.cycles.use_adaptive_sampling = False
    s.render.resolution_x = s.render.resolution_y = 96
    s.render.resolution_percentage = 100
    s.render.image_settings.color_depth = '16'
    s.render.use_persistent_data = persistent
    obj = fixture(b, complex_scene)
    rows = []
    for frame in range(1, 5 if complex_scene else 3):
        s.render.filepath = str(folder / f'{frame}.png')
        start = perf_counter()
        s.frame_set(frame)
        ready = perf_counter()
        if 'FINISHED' not in b.ops.render.render(write_still=True):
            raise RuntimeError('render failed')
        end = perf_counter()
        graph = b.context.evaluated_depsgraph_get()
        mesh = obj.evaluated_get(graph).data
        rig = obj.find_armature()
        pose = rig.evaluated_get(graph).pose.bones[0].matrix if rig else obj.matrix_world
        mat = mesh.materials[0]
        tree = mat.node_tree
        rows.append(dict(
            frame=frame, evaluation_s=round(ready-start, 6), render_png_s=round(end-ready, 6),
            vertices=len(mesh.vertices),
            geometry=digest(([tuple(v.co) for v in mesh.vertices],
                             [tuple(p.vertices) for p in mesh.polygons])),
            pose=digest([tuple(row) for row in pose]),
            material=digest(([n.type for n in tree.nodes],
                             [(l.from_node.name, l.to_socket.name) for l in tree.links],
                             tuple(tree.nodes['Principled BSDF'].inputs['Base Color'].default_value),
                             [tuple(n.image.pixels) for n in tree.nodes if n.type == 'TEX_IMAGE'],
                             [p.material_index for p in mesh.polygons]))))
    result = dict(blender=b.app.version_string, frames=rows,
                  peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    (folder / 'metrics.json').write_text(json.dumps(result))


def run(folder, complex_scene, persistent):
    folder.mkdir(parents=True)
    command = ['blender', '-b', '--factory-startup', '--disable-autoexec', '-t', '2',
               '--python-exit-code', '1', '--python', str(Path(__file__).resolve()),
               '--', str(folder), str(int(complex_scene)), str(int(persistent))]
    subprocess.run(command, cwd=folder, stdout=sys.stderr, check=True)
    return json.loads((folder / 'metrics.json').read_text())


def compare(root, complex_scene):
    import cv2
    import numpy as np
    off = run(root / 'off', complex_scene, False)
    on = run(root / 'on', complex_scene, True)
    for a, b in zip(off['frames'], on['frames'], strict=True):
        for key in ('geometry', 'pose', 'material', 'frame'):
            if a[key] != b[key]:
                raise RuntimeError(f'{key} mismatch on frame {a["frame"]}')
        images = [cv2.imread(str(root / mode / f'{a["frame"]}.png'), -1) for mode in ('off', 'on')]
        if any(im is None or im.dtype != np.uint16 or im.shape[:2] != (96, 96)
               or np.ptp(im) == 0 for im in images):
            raise RuntimeError('invalid render')
        b['max_pixel_delta'] = int(cv2.absdiff(*images).max())
        if b['max_pixel_delta']:
            raise RuntimeError(f'visual mismatch {b}')
        for key in ('geometry', 'pose', 'material'):
            del b[key]
        b['matches_baseline'] = True
    if len({r['pose'] for r in off['frames']}) < 2:
        raise RuntimeError('static animation')
    return dict(persistent_off=off, persistent_on=on)


if __name__ == '__main__':
    if '--' in sys.argv:
        worker(Path(sys.argv[-3]), bool(int(sys.argv[-2])), bool(int(sys.argv[-1])))
    else:
        with tempfile.TemporaryDirectory() as tmp:
            results = {name: compare(Path(tmp) / name, complex_scene)
                       for name, complex_scene in [('cube', False), ('cloth_hair', True)]}
            print(json.dumps(results, indent=2))
