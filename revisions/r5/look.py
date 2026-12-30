"""Cycles finishing pass on the approved sp_cycles_motion/v1 graph."""
import bpy
from mathutils import Vector
import numpy as np

LIGHTS = {
    'Key':(176.,1.34,1.34,(1.,.846,.706)),
    'Fill':(49.,2.62,2.62,(.58,.715,1.)),
    'Edge':(85.,.58,2.45,(1.,.708,.407)),
    'Crown':(62.,1.29,.42,(1.,.873,.645)),
    'Bounce':(8.,2.3,1.36,(1.,.77,.68))}


def finish(s):
    g = s.objects['Gratia']
    for name,(power,w,h,color) in LIGHTS.items():
        lamp = s.objects['R4 | '+name].data
        lamp.shape = 'ELLIPSE'
        lamp.size,lamp.size_y = w,h
        lamp.color = color
        lamp.energy = power
        if name=='Edge':
            for f,m in [(0,1.),(140,1.),(150,1.05),(157,1.),(183,1.),(202,1.13),(225,1.1),(239,1.08)]:
                lamp.energy = power*m
                lamp.keyframe_insert(data_path='energy',frame=f)
    # Suppress the isolated nose island in the facial shadow map in bind space.
    pos = np.empty((len(g.data.vertices),3),'f')
    g.data.vertices.foreach_get('co',pos.ravel())
    d = np.linalg.norm((pos/.08-[0,-1.29,20.65])/[.29,.36,.26],axis=1)
    a = np.clip((1.15-d)/.59,0,1)
    v = g.data.attributes.new('Nose softness','FLOAT','POINT')
    v.data.foreach_set('value',(a*a*(3-2*a)*.97).astype('f'))
    for i in [0,5,7,8,9,10,11,12,13,14,16,17,18,19]:
        tree = g.material_slots[i].material.node_tree
        n = tree.nodes
        bs = n['Principled BSDF']
        if i==0:
            node = n['Map Range.001']
            dest = [l.to_socket for l in node.outputs[0].links]
            attr = n.new('ShaderNodeAttribute')
            attr.attribute_name = 'Nose softness'
            mix = n.new('ShaderNodeMixRGB')
            mix.label = 'Local SDF penumbra'
            attr.location = node.location+Vector((0,-320))
            mix.location = node.location+Vector((215,-110))
            tree.links.new(attr.outputs['Fac'],mix.inputs[0])
            tree.links.new(node.outputs[0],mix.inputs[1])
            mix.inputs[2].default_value = (.993,.993,.993,1)
            for socket in dest:
                tree.links.new(mix.outputs[0],socket)
            n['Mix (Legacy)'].inputs[1].default_value = (.995,.765,.727,1)
            continue
        n['Map Range'].inputs[1].default_value = -.034
        n['Map Range'].inputs[2].default_value = .158
        def setval(key,index,x):
            sock = n[key].inputs[index]
            if sock.is_linked:
                raise ValueError(key)
            sock.default_value = x
        if i>=18:
            setval('Math.010',0,.365)
            setval('Math.009',0,.635)
            setval('Math.019',0,.585)
            setval('Math.027',0,.27)
            setval('Math.016',1,4.)
            setval('Math.024',1,4.)
            bs.inputs['Anisotropic'].default_value = .86
            bs.inputs['Roughness'].default_value = .385
            bs.inputs['Specular IOR Level'].default_value = .335
        else:
            for node in n:
                if node.type=='MATH' and node.operation=='ADD' and not node.inputs[0].is_linked and abs(node.inputs[0].default_value-.45)<.0001:
                    factor = node.inputs[1].links[0].from_node.inputs[0]
                    assert not factor.is_linked and abs(factor.default_value-.55)<.001
                    node.inputs[0].default_value = .34
                    factor.default_value = .66
            for node in n:
                if node.type=='MATH' and node.operation=='MAXIMUM' and abs(node.inputs[1].default_value-.175)<.001:
                    node.inputs[1].default_value = .246
            if i in (12,16,17):
                bs.inputs['Specular IOR Level'].default_value = .395
                bs.inputs['Coat Roughness'].default_value = .29
    tree = s.compositing_node_group
    for name in ('Image','Scale','Alpha Over'):
        tree.nodes.remove(tree.nodes[name])
    curve = tree.nodes['RGB Curves']
    for pt,xy in zip(curve.mapping.curves[3].points,[(0,.002),(.045,.034),(.18,.178),
                                                    (.40,.438),(.68,.69),(1,.811),(1.66,.91),(4,.968)],strict=True):
        pt.location = xy
        pt.handle_type = 'AUTO_CLAMPED'
    curve.mapping.update()
    glare = tree.nodes.new('CompositorNodeGlare')
    glare.inputs['Type'].default_value = 'Fog Glow'
    glare.inputs['Threshold'].default_value = 1.68
    glare.inputs['Size'].default_value = .36
    glare.inputs['Strength'].default_value = .26
    glare.location = curve.location+Vector((-145,-190))
    tree.links.new(tree.nodes['Alpha Convert'].outputs[0],glare.inputs['Image'])
    tree.links.new(glare.outputs['Image'],curve.inputs['Image'])
    tree.links.new(tree.nodes['Alpha Convert.001'].outputs[0],tree.nodes['Group Output'].inputs[0])
