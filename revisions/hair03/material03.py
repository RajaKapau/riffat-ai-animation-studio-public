"""Opt-in, reversible material override. No add-on registration or mesh writes."""
import json
from pathlib import Path

from surface03 import detail

SOURCE = 'hair03_original'


class Graph:
    def __init__(self, tree):
        self.tree = tree
        tree.nodes.clear()
        self.heights = {}

    def node(self, kind, label, settings=None, inputs=None, **values):
        n = self.tree.nodes.new('ShaderNode' + kind)
        n.label = label
        for k, v in (settings or {}).items():
            setattr(n, k, v)
        x = 0
        for k, v in (inputs or values).items():
            socket = n.inputs[k]
            if hasattr(v, 'node'):
                self.tree.links.new(v, socket)
                x = max(x, int(v.node.location.x) + 280)
            else:
                socket.default_value = v
        n.location = x, self.heights.get(x, 0)
        self.heights[x] = n.location.y - (960 if kind == 'BsdfPrincipled' else 510)
        return n.outputs

    def scalar(self, op, a, b=0):
        return self.node('Math', op, {'operation': op}, {0: a, 1: b})[0]


def build(material, maps, uv_name, bounds, cfg, surface, flip_green):
    """The caller supplies audited texture roles, UV axis and object-space height limits."""
    g = Graph(material.node_tree)
    uv = g.node('UVMap', 'Atlas UV', {'uv_map': uv_name})[0]

    def sample(role):
        return g.node('TexImage', role, {'image': maps[role]}, Vector=uv)

    base = sample('BaseMap')
    channels = g.node('SeparateColor', 'Tangent XYZ', Color=sample('NormalMap')[0])
    green = g.scalar('SUBTRACT', 1, channels[1]) if flip_green else channels[1]
    normal_rgb = g.node('CombineColor', 'Handedness', Red=channels[0], Green=green,
                        Blue=channels[2])[0]
    n = g.node('NormalMap', 'Authored relief', {'uv_map': uv_name},
               Color=normal_rgb, Strength=(surface or cfg)['normal'])[0]
    mask = g.node('SeparateColor', 'Gloss R', Color=sample('SpecularMask')[0])[0]
    rough = g.scalar('ADD', cfg['roughness'],
                     g.scalar('MULTIPLY', cfg['spread'], g.scalar('SUBTRACT', 1, mask)))
    if surface:
        n, rough = detail(g, uv, n, rough, surface)
    obj = g.node('TexCoord', 'Static local coordinates')['Object']
    z = g.node('SeparateXYZ', 'Height', Vector=obj)['Z']
    gain = g.node('MapRange', 'Root to tip', {'clamp': True},
                  {'Value': z, 'From Min': bounds[0], 'From Max': bounds[1],
                   'To Min': cfg['tip'], 'To Max': cfg['root']})[0]
    color = g.node('VectorMath', 'Original dye', {'operation': 'SCALE'},
                   Vector=base[0], Scale=gain)[0]
    tangent = g.node('Tangent', 'Across lock', {'direction_type': 'UV_MAP',
                                               'uv_map': uv_name})[0]
    primary = g.node('BsdfPrincipled', 'Dielectric', **{
        'Base Color': color, 'Metallic': 0, 'Roughness': rough, 'IOR': 1.46,
        'Specular IOR Level': .46, 'Anisotropic': cfg['anisotropy'],
        'Anisotropic Rotation': cfg['rotation'], 'Normal': n, 'Tangent': tangent,
        'Emission Color': color, 'Emission Strength': cfg['lift']})[0]
    secondary = g.node('BsdfAnisotropic', 'Broad warm sheen', Color=(1, .83, .67, 1),
                       Roughness=g.scalar('ADD', rough, .12), Anisotropy=.48,
                       Rotation=cfg['rotation'] + .035, Tangent=tangent, Normal=n)[0]
    # Convex mix, including transparency. Never add two full-strength lobes.
    surface_mix = g.node('MixShader', 'Sheen budget', inputs={
        0: g.scalar('MULTIPLY', mask, cfg['secondary']), 1: primary, 2: secondary})[0]
    alpha = g.node('MixShader', 'Original alpha', inputs={
        0: base['Alpha'], 1: g.node('BsdfTransparent', 'Cutout')[0], 2: surface_mix})[0]
    g.node('OutputMaterial', 'Cycles', Surface=alpha)


def apply(obj, slots, variant='original', *, uv='UV0', flip_green=True,
          bindings=None, profile=None):
    """Map object-linked hair slot indices to (tip_z, root_z). Reapply from source."""
    import bpy
    if variant not in ('original', 'B', 'C'):
        raise ValueError('unknown profile')
    params = profile or json.loads(Path(__file__).with_name('profiles.json').read_text())
    pending = []
    copies = []
    try:
        for i, bounds in slots.items():
            slot = obj.material_slots[i]
            if slot.link != 'OBJECT' or not slot.material:
                raise ValueError('require populated object slots')
            src = slot.material.get(SOURCE, slot.material)
            dst = src
            if variant != 'original':
                if uv not in obj.data.uv_layers or not bounds[0] < bounds[1]:
                    raise ValueError('check UV and height calibration')
                maps = (bindings or {}).get(i) or {
                    n.label: n.image for n in src.node_tree.nodes if n.type == 'TEX_IMAGE'}
                for key, space in [('BaseMap', 'sRGB'), ('SpecularMask', 'Non-Color'),
                                   ('NormalMap', 'Non-Color')]:
                    if not maps.get(key) or maps[key].colorspace_settings.name != space:
                        raise ValueError('missing map or wrong colorspace: ' + key)
                dst = src.copy()
                copies.append(dst)
                dst.name = 'H03.' + variant + '.' + src.name
                dst[SOURCE] = src
                build(dst, maps, uv, bounds, params['B'],
                      params['C_surface'] if variant == 'C' else None, flip_green)
            pending.append((i, dst))
    except Exception:
        for mat in copies:
            bpy.data.materials.remove(mat)
        raise
    for i, dst in pending:
        obj.material_slots[i].material = dst
