"""Animated Silver Palace look on a clean P2.1 Cycles B graph.

Import with revisions/dual, ny67 and r2 on the module path. Keep the source
material graph intact until a fresh B has been assigned on the private copy.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE/'cycles_sp.json').read_text())


def studio(scene):
    import bpy
    from mathutils import Vector, Matrix
    from math import radians
    from visual_studio import _foreground

    if scene.render.engine != 'CYCLES' or scene.get('sp_cycles_motion'):
        raise ValueError('expected an ungraded Cycles scene')
    path, pointer = CFG['rig'].split('#/')
    lights = json.loads((HERE/path).read_text())[pointer]
    for obj in list(scene.objects):
        if obj.type == 'LIGHT':
            scene.collection.objects.unlink(obj)
    focus = Vector(CFG['focus'])
    rotation = Matrix.Rotation(radians(CFG['yaw']), 3, 'Z')
    height = CFG['height']
    for name, pos, rgb, watts, w, h in lights['lights']:
        vec = rotation @ Vector(pos)
        if name == 'Key':
            direction = vec.normalized()
        data = bpy.data.lights.new('R4 | '+name, 'AREA')
        light = bpy.data.objects.new(data.name, data)
        scene.collection.objects.link(light)
        light.location = focus + height*vec
        light.rotation_euler = (-vec).to_track_quat('-Z', 'Y').to_euler()
        data.energy = watts*CFG['power']*(height/1.8)**2
        data.color = [x+(1-x)*CFG['neutral_mix'] for x in rgb]
        data.shape = 'RECTANGLE'
        data.size, data.size_y = w*height, h*height
    scene.world = bpy.data.worlds.new('Studio | two hemispheres')
    scene.world.use_nodes = True
    tree = scene.world.node_tree
    make, link = tree.nodes.new, tree.links.new
    tex = make('ShaderNodeTexCoord')
    split = make('ShaderNodeSeparateXYZ')
    link(tex.outputs['Normal'], split.inputs[0])
    ramp = make('ShaderNodeMapRange')
    link(split.outputs[2], ramp.inputs[0])
    ramp.inputs[1].default_value = -.62
    ramp.inputs[2].default_value = .74
    ramp.interpolation_type = 'SMOOTHSTEP'
    env = make('ShaderNodeMixRGB')
    link(ramp.outputs[0], env.inputs[0])
    env.inputs[1].default_value = (*lights['sky'], 1.)
    env.inputs[2].default_value = (*lights['ground'], 1.)
    link(env.outputs[0], tree.nodes['Background'].inputs[0])
    path = make('ShaderNodeLightPath')
    reflection = make('ShaderNodeMath')
    reflection.operation = 'MULTIPLY_ADD'
    link(path.outputs['Is Glossy Ray'], reflection.inputs[0])
    reflection.inputs[1].default_value = 1.24
    reflection.inputs[2].default_value = 1.05
    link(reflection.outputs[0], tree.nodes['Background'].inputs[1])
    for j, node in enumerate([tex, split, ramp, env]):
        node.location = (-1140+j*210, 100)
    path.location, reflection.location = (-880, -300), (-500, -260)
    scene.view_settings.view_transform = CFG['view']
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = CFG['exposure_ev']
    _foreground(scene.compositing_node_group, CFG['grade'])
    scene['sp_cycles_motion'] = CFG['version']
    cy = scene.cycles
    cy.device = 'CPU'
    cy.use_denoising = cy.use_adaptive_sampling = True
    cy.samples, cy.adaptive_min_samples = CFG['samples'], CFG['min_samples']
    cy.adaptive_threshold = CFG['threshold']
    cy.max_bounces = CFG['max_bounces']
    cy.transparent_max_bounces = CFG['transparent_max_bounces']
    cy.diffuse_bounces, cy.glossy_bounces = 2, 3
    cy.sample_clamp_indirect = 3.
    return direction


def finish(material, role, direction, axes):
    """Replace static vectors and refine the connected camera-facing branch."""
    import bpy
    from native import head_vectors
    from sp_cycles import _legacy

    if role not in CFG['surface']:
        return
    g = _legacy.Graph.__new__(_legacy.Graph)
    g.tree = material.node_tree
    nodes = g.tree.nodes
    new, op = g.node, g.math
    for node in list(nodes):
        if getattr(node, 'attribute_name', '') == 'SP_LightDir':
            key = new('CombineXYZ', *direction, label='SP Direction')
            for edge in list(node.outputs['Vector'].links):
                g.tree.links.new(key.outputs[0], edge.to_socket)
    animated = head_vectors(g.tree, axes)
    if role in ('face', 'pupil') and not animated:
        raise ValueError('missing face SDF orientation')
    bs, = [n for n in nodes if n.type == 'BSDF_PRINCIPLED']
    mix, = [link.to_node for link in bs.outputs[0].links if link.to_node.type == 'MIX_SHADER']
    emit = mix.inputs[1].links[0].from_node
    geo = next(n for n in nodes if n.type == 'NEW_GEOMETRY')
    uv = next(n for n in nodes if n.type == 'UVMAP' and n.uv_map == 'UV0')
    tangent = next(n for n in nodes if n.type == 'TANGENT')
    cfg = CFG['surface'][role]
    mix.inputs[0].default_value = cfg['bsdf']
    bs.label = 'R4 | '+role

    def src(s):
        return s.links[0].from_socket if s.is_linked else s.default_value

    def paint(name, value):
        s = bs.inputs[name]
        for link in list(s.links):
            g.tree.links.remove(link)
        g.assign(s, value)

    def mul(a, b):
        return op('MULTIPLY', a, b)

    def add(a, b):
        return op('ADD', a, b)

    def inv(a):
        return op('SUBTRACT', 1., a)

    def smooth(x, a, b):
        return new('MapRange', x, a, b, 0., 1., interpolation_type='SMOOTHSTEP').outputs[0]

    col = src(emit.inputs[0])
    norm = src(bs.inputs['Normal'])
    facing = op('MAXIMUM', g.dot(norm, geo.outputs['Incoming']), 0., clip=True)
    rim = op('POWER', inv(facing), 2.5)
    paint('Specular IOR Level', cfg['spec'])
    if cfg['ao']:
        ao = new('AmbientOcclusion', samples=2, label='Local contact')
        ao.inputs['Distance'].default_value = cfg['distance']
        factor = add(1.-cfg['ao'], mul(cfg['ao'], ao.outputs['AO']))
        col = g.mix('MULTIPLY', 1., col, factor)
    if role in ('face', 'skin'):
        paint('Roughness', .59 if role == 'face' else .52)
        paint('Subsurface Weight', .085 if role == 'face' else .055)
        paint('Subsurface Scale', .004)
        col = g.mix('ADD', mul(.032, rim), col, (1., .65, .5, 1))
        col = g.mix('MULTIPLY', 1., col, (1.135, 1.12, 1.11, 1))
    elif role == 'pupil':
        u, v, _ = new('SeparateXYZ', uv.outputs[0]).outputs
        dx, dy = add(u, -.5), add(v, -.5)
        r2 = add(mul(dx, dx), mul(dy, dy))
        dark = add(mul(.32, smooth(v, .34, .76)), mul(.27, smooth(r2, .136, .21)))
        bright = smooth(new('RGBToBW', col).outputs[0], .48, 1.05)
        col = g.mix('MULTIPLY', mul(dark, inv(bright)), col, (.22, .11, .35, 1))
        bowl = mul(inv(smooth(v, .32, .55)), mul(smooth(r2, .01, .05), inv(smooth(r2, .13, .20))))
        col = g.mix('ADD', mul(bowl, .26), col, (1., .58, .07, 1))
        paint('Roughness', .23)
    elif role == 'cornea':
        paint('Roughness', .13)
        for n in nodes:
            if n.type == 'EMISSION' and n != emit and n.inputs[0].is_linked:
                if n.inputs[0].links[0].from_node.label == 'MatcapMap':
                    g.assign(n.inputs[1], mul(1.35, src(n.inputs[1])))
    elif role == 'hair':
        # The two shifted lobes already exist in B. Drive the physical
        # reflection along the strand rather than the transverse UV tangent.
        axis = new('VectorMath', norm, tangent.outputs[0], operation='CROSS_PRODUCT')
        paint('Tangent', axis.outputs[0])
        paint('Anisotropic', .79)
        paint('Roughness', .36)
        col = g.mix('MULTIPLY', 1., col, (1.14, 1.105, 1., 1))
        col = g.mix('ADD', mul(.17, rim), col, (.98, .79, .58, 1))
    else:
        metal = src(bs.inputs['Metallic'])
        sheen = .29 if role == 'silk' else .115
        paint('Sheen Weight', mul(inv(metal), sheen))
        paint('Coat Weight', add(mul(metal, .23), mul(inv(metal), sheen*.42)))
        paint('Coat Roughness', .24)
        paint('Tangent', tangent.outputs[0])
        paint('Anisotropic', mul(inv(metal), .73 if role == 'silk' else .30))
        rough = mul(src(bs.inputs['Roughness']), .86 if role == 'silk' else .93)
        paint('Roughness', op('MAXIMUM', rough, .175))
        # Angle-dependent pearl tint restricted to dielectric threads.
        hue = g.mix('MIX', smooth(facing, .21, .75), (.41, .65, 1., 1), (1., .58, .36, 1))
        col = g.mix('ADD', mul(mul(inv(metal), rim), sheen), col, hue)
        col = g.mix('ADD', mul(mul(.32, metal), rim), col, (1., .83, .58, 1))
    for n in nodes:
        if n.type == 'NORMAL_MAP':
            n.inputs[0].default_value = dict(hair=.46, skin=.23, silk=.39).get(role, .57)
    g.assign(emit.inputs[0], col)
    g.layout()
