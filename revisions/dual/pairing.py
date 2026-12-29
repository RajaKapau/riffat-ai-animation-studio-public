"""Static A/B material dispatch. No default, no edits to rig, motion or camera."""
import json
from pathlib import Path

PROFILES = json.loads(Path(__file__).with_name('profiles.json').read_text())
ROLES = {'skin': 'skin', 'face': 'face', 'hair': 'hair', 'pupil': 'pupil',
         'cornea': 'cornea', 'irisring': 'irisring', 'lashshadow': 'lashshadow',
         'fabric': 'body', 'silk': 'body', 'metal': 'body'}


def engine(profile):
    if profile not in PROFILES.values():
        raise ValueError('choose an exact A or B profile')
    return {'eevee': 'BLENDER_EEVEE', 'cycles': 'CYCLES'}[profile['render_engine']]


def check(role, data, uv_names):
    if role not in ROLES or 'UV0' not in uv_names:
        raise ValueError('supply a mapped material and UV0')
    textures = data['textures']
    if not textures.get('BaseMap'):
        raise ValueError('missing BaseMap, do not substitute an FX material')
    if 'SDF Shadow Map' in textures and 'UV1' not in uv_names:
        raise ValueError('verify face atlas coordinates before assigning UV1')
    if role == 'silk' and 'Silk Strength 1' not in data['scalars']:
        raise ValueError('silk needs an explicit strength')
    for path in textures.values():
        if not Path(path).is_absolute() or not Path(path).is_file():
            raise ValueError('unresolved texture path')


def apply(scene, profile, slots, character, archive=None):
    """Use a fresh private copy per call. slots = [(object, index, role, MI name, data)].

    data has textures (absolute paths), scalars and colors (RGBA). Caller
    verifies SP identity, source rights, MI mappings and head/light attributes.
    """
    target = engine(profile)
    if not slots or not character:
        raise ValueError('empty comparison')
    for obj, index, role, name, data in slots:
        if not name or index not in range(len(obj.material_slots)):
            raise ValueError('missing material slot')
        check(role, data, obj.data.uv_layers.keys())
    if len({(obj, index) for obj, index, *_ in slots}) != len(slots):
        raise ValueError('duplicate material slot')
    import bpy
    if bpy.context.preferences.filepaths.use_scripts_auto_execute:
        raise ValueError('disable autoexec')
    scene.render.engine = target
    jobs = [(bpy.data.materials.new(name), role, name, data)
            for obj, index, role, name, data in slots]
    if target == 'BLENDER_EEVEE':
        from sp_native import bind
        bind(scene, character, jobs, archive)
    else:
        from sp_cycles import shade
        for mat, role, name, data in jobs:
            shade(mat, role, data)
    for (obj, index, *_), (mat, *_) in zip(slots, jobs):
        slot = obj.material_slots[index]
        slot.link = 'OBJECT'
        slot.material = mat
