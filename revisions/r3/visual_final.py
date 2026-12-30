"""Opt-in finishing pass on the isolated Eevee SP Studio C scene.

Run once before splitting animation variants. Keep the native shader graphs,
head-frame SDF, UVs, textures, key direction and foreground roll-off intact.
"""
import json
import math
from pathlib import Path


def load_profile():
    return json.loads(Path(__file__).with_suffix('.json').read_text())


def _numbers(value):
    return tuple(value) if hasattr(value, '__iter__') else (value,)


def _controls(subject, roles, surface):
    for slot, role in zip(subject.material_slots, roles, strict=True):
        if role not in surface:
            continue
        mat = slot.material
        if slot.link != 'OBJECT' or mat.users != 1:
            raise ValueError('expected an isolated enhanced material for '+role)
        tree = mat.node_tree
        settings = surface[role]
        group, = [n for n in tree.nodes if n.type == 'GROUP'
                  and all(k in n.inputs for k in settings)]
        drivers = tree.animation_data.drivers if tree.animation_data else ()
        for key, value in settings.items():
            socket = group.inputs[key]
            if socket.is_linked or any(d.data_path == socket.path_from_id('default_value')
                                       for d in drivers):
                raise ValueError('protected shader input: '+key)
            yield socket, value


def finalize_studio(scene, subject, roles):
    cfg = load_profile()
    comp = scene.compositing_node_group
    if (not scene.render.engine.startswith('BLENDER_EEVEE') or comp.users != 1
            or scene.get('sp_finish') or len(subject.data.uv_layers) < 2):
        raise ValueError('expected unfinished Eevee C with isolated compositor and dual UV')
    hue, = [n for n in comp.nodes if n.type == 'HUE_SAT' and n.label == 'Studio | chroma']
    controls = list(_controls(subject, roles, cfg['surface']))
    lights = [(scene.collection.objects['SP Studio | '+name], settings)
              for name, settings in cfg['lights'].items()]
    for socket, value in controls:
        socket.default_value = value
        if not all(math.isclose(x, y, abs_tol=1.e-5)
                   for x, y in zip(_numbers(socket.default_value), _numbers(value), strict=True)):
            raise ValueError('clamped shader input: '+socket.name)
    # R2 B and C share lights. Preserve B and the shadow direction driving SDF.
    for source, settings in lights:
        light = source.copy()
        data = light.data = source.data.copy()
        data.energy *= settings['energy_factor']
        data.color = settings['color']
        if data.type == 'SUN':
            data.angle = settings['angle']
        else:
            data.size *= settings['diameter_factor']
        scene.collection.objects.link(light)
        scene.collection.objects.unlink(source)
    hue.inputs['Saturation'].default_value = cfg['saturation']
    scene['sp_finish'] = cfg['version']
    return len(controls)
