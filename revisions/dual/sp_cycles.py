"""Static Silver Palace interpretation for Cycles, built on Riffat's Graph.

See THIRD_PARTY_NOTICES.md. No Shader to RGB or imported shader groups.
Geometry attributes are in world space for the chosen static pose.
"""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from math import pi

import bpy

_spec = spec_from_file_location('riffat_graph', Path(__file__).resolve().parents[1]/'bentham/r51/shader.py')
_legacy = module_from_spec(_spec)
_spec.loader.exec_module(_legacy)


def shade(mat, role, mi):
    mat.use_nodes = True
    g = _legacy.Graph(mat, {}, 'UV0')
    new, m, dot = g.node, g.math, g.dot
    maps, val = mi['textures'], mi['scalars']

    def mul(a, b):
        return m('MULTIPLY', a, b)

    def add(a, b):
        return m('ADD', a, b)

    def sat(a):
        return m('MULTIPLY', a, 1., clip=True)

    def power(a, n):
        return m('POWER', sat(a), n)

    def vec(op, *args):
        return new('VectorMath', *args, operation=op).outputs[0]

    def attr(key):
        return new('Attribute', attribute_name=key).outputs['Vector']

    def map_range(x, low, high):
        return new('MapRange', x, low, high, 0., 1., interpolation_type='SMOOTHSTEP',
                   clamp=True).outputs[0]

    def sample(key, uv):
        source = maps[key]
        color = key in ('BaseMap', 'EmissiveMap', 'MatcapMap')
        img = next((im for im in bpy.data.images if im.get('_dual_map') == source
                    and im.colorspace_settings.name == ('sRGB' if color else 'Non-Color')), None)
        if img is None:
            img = bpy.data.images.load(source, check_existing=False)
            img.colorspace_settings.name = 'sRGB' if color else 'Non-Color'
            img.alpha_mode = 'STRAIGHT' if color else 'CHANNEL_PACKED'
            img['_dual_map'] = source
        return new('TexImage', uv, image=img, label=key).outputs

    def rgb(key, uv):
        return new('SeparateColor', sample(key, uv)[0]).outputs

    uv = new('UVMap', uv_map='UV0').outputs[0]
    geo = new('NewGeometry').outputs
    normal, eye = geo['Normal'], geo['Incoming']
    light = vec('NORMALIZE', attr('SP_LightDir'))
    tangent = new('Tangent', direction_type='UV_MAP', uv_map='UV0').outputs[0]
    if 'NormalMap' in maps:
        r, green, b = rgb('NormalMap', uv)
        dx = new('CombineColor', r, m('SUBTRACT', 1., green), b).outputs[0]
        normal = new('NormalMap', val.get('Normal Intensity', 1.), dx, uv_map='UV0').outputs[0]
    strand = vec('NORMALIZE', vec('CROSS_PRODUCT', normal, tangent))
    if role == 'pupil' and val.get('Parallax Strength'):
        shift = -.25*val['Parallax Strength']
        uv = vec('ADD', uv, new('CombineXYZ', mul(shift, dot(tangent, eye)),
                               mul(shift, dot(strand, eye)), 0.).outputs[0])
    tex = sample('BaseMap', uv)
    base, opacity = tex[0], tex[1]
    if role == 'lashshadow':
        trans = new('BsdfTransparent', g.mix('MIX', opacity, (1., 1., 1., 1.), base))
        new('OutputMaterial', trans.outputs[0])
        g.layout()
        return
    if role == 'irisring':
        bright = new('Emission', base, mul(opacity, val.get('Opacity', 1.)))
        ring = new('AddShader', new('BsdfTransparent').outputs[0], bright.outputs[0])
        new('OutputMaterial', ring.outputs[0])
        g.layout()
        return
    rough = val.get('Roughness', .55)
    metal = val.get('Metallic', 0.)
    ao = 1.
    packed = 'Skin Mask' if role == 'skin' and 'Skin Mask' in maps else 'MRA Map'
    if packed in maps:
        metal, rough, ao = rgb(packed, uv)
    ndl = dot(normal, light)
    lit = map_range(ndl, -.12, .18)
    if 'Lighting Blend Mask' in maps:
        w = rgb('Lighting Blend Mask', uv)[0]
        lit = add(lit, mul(w, m('SUBTRACT', sat(ndl), lit)))
    if role in ('face', 'pupil') and 'SDF Shadow Map' in maps:
        forward = dot(attr('SP_HeadFwd'), light)
        side = dot(attr('SP_HeadRight'), light)
        angle = m('ARCTAN2', m('ABSOLUTE', side), forward)
        threshold = mul(2/pi, angle)
        atlas = new('UVMap', uv_map='UV1').outputs[0]
        u, v, _ = new('SeparateXYZ', atlas).outputs
        mirrored = m('LESS_THAN', side, 0.)
        coord = new('CombineXYZ', add(u, mul(mirrored, add(1., mul(-2., u)))), v, 0.).outputs[0]
        red, green, _ = rgb('SDF Shadow Map', coord)
        width = max(.001, .12*val.get('SDF Shadow Smooth Hard', .15))
        # Front hemisphere uses G, rear uses R with its threshold shifted by one.
        front = m('LESS_THAN', threshold, 1.)
        selected = add(red, mul(front, m('SUBTRACT', green, red)))
        field = m('SUBTRACT', selected, add(threshold, add(front, -1.)))
        lit = map_range(field, -width, width)
    rim = power(m('SUBTRACT', 1., dot(normal, eye)), 3.)
    half = vec('NORMALIZE', vec('ADD', light, eye))
    facing = sat(dot(normal, half))
    tone = mul(ao, add(.45, mul(.55, lit)))
    weight = .44
    if role in ('skin', 'face'):
        tint = g.mix('MIX', lit, (.97, .63, .60, 1), (1.1, 1.05, 1.02, 1))
        base = g.mix('MULTIPLY', 1., base, tint)
        tone = mul(ao, add(.77, mul(.30, lit)))
        weight = .19
    color = g.mix('MULTIPLY', 1., base, tone)
    if role == 'hair':
        mask = rgb('SpecularMask', uv)[0] if 'SpecularMask' in maps else 1.
        for i, shift, gain, width in [(1, .18, .46, .34), (2, -.22, .22, .17)]:
            bias = val.get(f'Kajiya{i}_Specular Shift', shift)
            axis = vec('NORMALIZE', vec('ADD', strand, vec('MULTIPLY', normal, (bias,)*3)))
            offset = mul(dot(axis, half), 1/width)
            highlight = power(m('SUBTRACT', 1., mul(offset, offset)), 3.)
            strength = mul(gain, mul(mask, mul(facing, highlight)))
            color = g.mix('ADD', strength, color, (1., .87, .79, 1))
        weight = .23
    if role == 'pupil':
        if 'Caustic Texture' in maps:
            caustic = rgb('Caustic Texture', uv)[0]
            color = g.mix('ADD', mul(caustic, val.get('Caustic Add Value', 1.2)),
                          color, mi['colors'].get('Caustic TInt', (.48, .24, .06, 1)))
        if 'EmissiveMap' in maps:
            color = g.mix('ADD', 1., color, sample('EmissiveMap', uv)[0])
        weight = .15
    if role == 'cornea':
        rough, weight = .11, .95
        opacity = mul(opacity, sat(add(.055, mul(.33, rim))))
    if role == 'metal':
        weight = .83
    bs = new('BsdfPrincipled')
    for socket, x in [('Base Color', base), ('Normal', normal), ('Metallic', metal),
                      ('Roughness', rough), ('Specular IOR Level', val.get('Specular', .44))]:
        g.assign(bs.inputs[socket], x)
    if role in ('fabric', 'silk'):
        bs.inputs['Sheen Weight'].default_value = val.get('Silk Strength 1', .22)
        if role == 'silk':
            g.assign(bs.inputs['Tangent'], tangent)
            bs.inputs['Anisotropic'].default_value = .68
            weight = .62
    color = g.mix('ADD', mul(.105, rim), color, (.83, .90, 1., 1))
    shader = new('MixShader', weight, new('Emission', color, 1.).outputs[0], bs.outputs[0])
    out = new('MixShader', opacity, new('BsdfTransparent').outputs[0], shader.outputs[0])
    output = out.outputs[0]
    if role == 'cornea':
        # Keep the transparent layer and the moving reflection independent.
        if 'MatcapMap' in maps:
            cam = new('VectorTransform', normal, vector_type='NORMAL',
                      convert_from='WORLD', convert_to='CAMERA').outputs[0]
            coord = vec('ADD', vec('MULTIPLY', cam, (.5, .5, 0.)), (.5, .5, 0.))
            cap = sample('MatcapMap', coord)
            reflection = new('Emission', cap[0], mul(.12, cap[1])).outputs[0]
            output = new('AddShader', output, reflection).outputs[0]
        if 'EmissiveMap' in maps:
            spot = new('Emission', sample('EmissiveMap', uv)[0], 1.).outputs[0]
            output = new('AddShader', output, spot).outputs[0]
    new('OutputMaterial', output)
    g.layout()
