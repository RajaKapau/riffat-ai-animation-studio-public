"""Build opt-in lighting and material comparisons for Silver Palace in Blender 5.2.

Uses only local resources. Pass a scene whose objects are linked directly to
its master collection, a subject mesh, and one role per material slot.
Coordinates are Blender world axes, with +Z up and the camera on the -Y side.
The subject maintains identity orientation. Distances scale with frame height.
"""
import json
from pathlib import Path


def load_profile():
    return json.loads(Path(__file__).with_name('visual_sp.json').read_text())


def check_profile(profile):
    if profile['version'] != 'sp_native_studio/v1':
        raise ValueError('unknown visual profile')
    a, b, c = [profile['profiles'][k] for k in 'ABC']
    if (set(a.values()) != {'native'} or b != dict(a, lighting='studio')
            or c != dict(b, surface='enhanced', grade='foreground')):
        raise ValueError('A and B may only differ in lighting; C must preserve B lighting')
    grade = profile['foreground']
    points = grade['curve']
    if (len(points) < 3 or points[0][0] != 0 or points[-1][0] < 1.
            or not all(0 <= x < u and 0 <= y <= v <= 1
                       for (x, y), (u, v) in zip(points, points[1:]))):
        raise ValueError('foreground tone curve must be monotone and bounded')
    return profile


def _environment(bpy, cfg):
    """Two smooth studio reflections and a diffuse horizon. No external HDRI."""
    from mathutils import Vector
    world = bpy.data.worlds.new('SP | Studio horizon')
    world.use_nodes = True
    tree = world.node_tree
    new, link = tree.nodes.new, tree.links.new
    tex = new('ShaderNodeTexCoord')
    tex.location = (-1300, 0)
    direction = tex.outputs['Normal']

    def band(axis, low, high, color, base, row):
        dot = new('ShaderNodeVectorMath')
        dot.operation = 'DOT_PRODUCT'
        dot.location = (-1040, row)
        link(direction, dot.inputs[0])
        # World shading normals face inward in Blender.
        dot.inputs[1].default_value = -Vector(axis).normalized()
        ramp = new('ShaderNodeMapRange')
        ramp.interpolation_type = 'SMOOTHSTEP'
        ramp.clamp = True
        ramp.location = (-825, row)
        link(dot.outputs['Value'], ramp.inputs[0])
        ramp.inputs[1].default_value = low
        ramp.inputs[2].default_value = high
        mix = new('ShaderNodeMixRGB')
        mix.location = (-600-row*.5, row)
        link(ramp.outputs[0], mix.inputs[0])
        if base is None:
            mix.inputs[1].default_value = (*cfg['lower'], 1.)
        else:
            mix.blend_type = 'ADD'
            link(base, mix.inputs[1])
        mix.inputs[2].default_value = (*color, 1.)
        return mix.outputs[0]

    sky = band((0, 0, 1), -.42, .52, cfg['upper'], None, 0)
    for i, p in enumerate(cfg['lobes'], 1):
        sky = band(p['axis'], 1-p['width'], 1., p['color'], sky, -350*i)
    bg = next(n for n in tree.nodes if n.type == 'BACKGROUND')
    link(sky, bg.inputs['Color'])
    return world


def _lights(bpy, scene, center, height, cfg):
    from mathutils import Vector
    for obj in list(scene.objects):
        if obj.type == 'LIGHT':
            scene.collection.objects.unlink(obj)
    scene.world = _environment(bpy, cfg['world'])

    def add(name, kind, xyz, power, color, shadow):
        data = bpy.data.lights.new('SP Studio | '+name, kind)
        data.energy = power
        data.color = color
        data.use_shadow = shadow
        obj = bpy.data.objects.new(data.name, data)
        scene.collection.objects.link(obj)
        obj.location = Vector(center) + xyz
        obj.rotation_euler = xyz.to_track_quat('Z', 'Y').to_euler()
        return data

    toward = Vector(cfg['toward_sun']).normalized()
    key = add('Key', 'SUN', toward*height, cfg['energy'], cfg['color'], True)
    key.angle = cfg['angle']
    for name, light in cfg['disks'].items():
        disk = add(name, 'AREA', Vector(light['offset'])*height,
                   light['power']*height**2, light['color'], False)
        disk.shape = 'DISK'
        disk.size = light['diameter']*height
    return toward


def _sp_direction(bpy, obj, toward):
    """Supply the new light direction to SDF, Kajiya and the diffuse probe.

    A per-object modifier overrides just this attribute on the evaluated
    geometry. Linked source mesh and native shader nodes stay untouched.
    """
    if 'SP_LightDir' not in obj.data.attributes:
        raise ValueError('expected Silver Palace light vector')
    tree = bpy.data.node_groups.new('SP | Studio key direction', 'GeometryNodeTree')
    for direction in ['INPUT', 'OUTPUT']:
        tree.interface.new_socket(name='Geometry', in_out=direction,
                                  socket_type='NodeSocketGeometry')
    source = tree.nodes.new('NodeGroupInput')
    source.location = (-240, 0)
    target = tree.nodes.new('NodeGroupOutput')
    target.location = (250, 0)
    store = tree.nodes.new('GeometryNodeStoreNamedAttribute')
    store.data_type = 'FLOAT_VECTOR'
    store.domain = 'POINT'
    store.inputs['Name'].default_value = 'SP_LightDir'
    store.inputs['Value'].default_value = toward
    tree.links.new(source.outputs[0], store.inputs['Geometry'])
    tree.links.new(store.outputs['Geometry'], target.inputs[0])
    obj.modifiers.new(tree.name, 'NODES').node_group = tree


def _isolate(scene, subject, name):
    copy = scene.copy()
    copy.name = name
    comp = copy.compositing_node_group = scene.compositing_node_group.copy()
    comp.name = name+' | Composite'
    for layer in comp.nodes:
        if layer.type == 'R_LAYERS':
            layer.scene = copy
    copy.collection.objects.unlink(subject)
    model = subject.copy()
    model.name = subject.name+' | '+name
    copy.collection.objects.link(model)
    return copy, model


def _materials(obj, roles, settings):
    """Tune exposed controls only. Never replace SDF or edit a shared group."""
    for slot, role in zip(obj.material_slots, roles, strict=True):
        if role not in settings:
            continue
        mat = slot.material.copy()
        mat.name = 'Enhanced | '+slot.material.name
        slot.link = 'OBJECT'
        slot.material = mat
        tree = mat.node_tree
        adjustments = settings[role]
        group, = [n for n in tree.nodes if n.type == 'GROUP'
                  and all(k in n.inputs for k in adjustments)]
        driven = {d.data_path for d in tree.animation_data.drivers} if tree.animation_data else set()
        for key, value in adjustments.items():
            socket = group.inputs[key]
            if socket.is_linked or socket.path_from_id('default_value') in driven:
                raise ValueError('would overwrite a native connection: '+key)
            socket.default_value = value
            if abs(socket.default_value-value) > 1.e-5:
                raise ValueError('unsupported control range: '+key)


def _foreground(tree, settings):
    """Grade straight scene-linear foreground before Alpha Over, leave plate alone."""
    over, = [n for n in tree.nodes if n.type == 'ALPHAOVER']
    entry = over.inputs['Foreground']
    src = entry.links[0].from_socket
    tree.links.remove(entry.links[0])
    x, y = over.location

    def append(kind, label, index):
        nonlocal src
        node = tree.nodes.new('CompositorNode'+kind)
        node.label = label
        node.location = (x-1120+index*266, y-465)
        tree.links.new(src, node.inputs['Image'])
        src = node.outputs['Image']
        return node

    straight = append('PremulKey', 'Unpremultiply', 0)
    straight.inputs['Type'].default_value = 'To Straight'
    curve = append('CurveRGB', 'Studio | highlight rolloff', 1)
    mapper = curve.mapping
    values = settings['curve']
    mapper.clip_max_x = values[-1][0]
    mapper.use_clip = False
    mapper.extend = 'HORIZONTAL'
    master = mapper.curves[3]
    master.points[0].location = values[0]
    master.points[-1].location = values[-1]
    for point in values[1:-1]:
        master.points.new(*point)
    for i, offset in [(0, settings['shadow_red']), (2, settings['shadow_blue'])]:
        channel = mapper.curves[i]
        channel.points.new(.08, .08+offset)
        channel.points.new(.36, .36)
        channel.points.new(1.5, 1.5)
        channel.points.new(3., 3.)
    mapper.update()
    hue = append('HueSat', 'Studio | chroma', 2)
    hue.inputs['Saturation'].default_value = settings['saturation']
    premul = append('PremulKey', 'Premultiply', 3)
    premul.inputs['Type'].default_value = 'To Premultiplied'
    tree.links.new(src, entry)


def comparison(bpy, scene, subject, roles, center, height, settings=None):
    """Return B and C for an existing native A. Height and center in metres."""
    cfg = check_profile(load_profile() if settings is None else settings)
    if height <= 0 or not scene.render.engine.startswith('BLENDER_EEVEE'):
        raise ValueError('expected a positive frame height and Eevee')
    if not scene.render.film_transparent or scene.collection.children:
        raise ValueError('use transparent film with direct object links')
    b, second = _isolate(scene, subject, 'B Cinematic')
    direction = _lights(bpy, b, center, height, cfg['studio'])
    _sp_direction(bpy, second, direction)
    c, last = _isolate(b, second, 'C Enhanced')
    last.name = subject.name+' | '+c.name
    _materials(last, roles, cfg['enhanced'])
    _foreground(c.compositing_node_group, cfg['foreground'])
    return b, c
