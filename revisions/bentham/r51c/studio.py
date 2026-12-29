"""Native light rig. Distances in character heights, power at calibration height."""
import bpy as b
import json,math
from pathlib import Path
from mathutils import Vector,Matrix
root=Path(__file__).resolve().parent
def profile(name):
    return json.loads((root/'profiles'/(name+'.json')).read_text())

def rig(scene,config,preset,environment):
    focus=Vector(config['focus'])
    height=config['height']
    orientation=Matrix.Rotation(math.radians(config['yaw']),3,'Z')
    for o in list(scene.objects):
        if o.type=='LIGHT':
            if o.get('studio_lamp'):
                b.data.objects.remove(o,do_unlink=True)
            else:o.hide_render=True
    for name,pos,col,power,w,h in preset['lights']:
        lamp=b.data.lights.new('Studio • '+name,'AREA')
        ob=b.data.objects.new(lamp.name,lamp)
        ob['studio_lamp']=True
        scene.collection.objects.link(ob)
        relative=orientation@Vector(pos)
        if name=='Key':key=relative.normalized()
        ob.location=focus+height*relative
        ob.rotation_euler=(-relative).to_track_quat('-Z','Y').to_euler()
        lamp.color=col
        lamp.energy=power*(height/1.8)**2*config['power']*environment
        lamp.shape='DISK' if w==h else 'RECTANGLE'
        lamp.size=w*height
        if w!=h:lamp.size_y=h*height
    scene.world.cycles.sampling_method="MANUAL"
    scene.world.cycles.sample_map_resolution=128
    tree=scene.world.node_tree
    mix=next(n for n in tree.nodes if n.type=='MIX_RGB' and n.inputs[0].is_linked and n.inputs[0].links[0].from_node.type=='LIGHT_PATH')
    for n in list(tree.nodes):
        if n.label.startswith('Studio •'):tree.nodes.remove(n)
    def node(t,x):
        n=tree.nodes.new('ShaderNode'+t)
        n.location=(mix.location.x+x,mix.location.y-420)
        n.label='Studio • '+t
        return n
    tex=node('TexCoord',-1050)
    sep=node('SeparateXYZ',-810)
    ramp=node('MapRange',-595)
    ramp.inputs[1].default_value=-.67
    ramp.inputs[2].default_value=.56
    ramp.interpolation_type='SMOOTHSTEP'
    env=node('MixRGB',-285)
    env.inputs[1].default_value=(*preset['ground'],1)
    env.inputs[2].default_value=(*preset['sky'],1)
    for u,v in [(tex.outputs['Generated'],sep.inputs[0]),(sep.outputs[2],ramp.inputs[0]),(ramp.outputs[0],env.inputs[0]),(env.outputs[0],mix.inputs[1])]:
        tree.links.new(u,v)
    return key

def apply(s,shader='native',light='Original',color='Native',character='bentham',game='silver-palace'):
    cfg=profile(character)
    obj=s.objects[cfg['mesh']]
    key=Vector(cfg['native']).normalized()
    if light!='Original':
        key=rig(s,cfg,profile('lights')[light],cfg['profiles'].get(light,1))
    if shader!='native':
        from surface import rebuild
        rebuild(obj,cfg,profile(game),shader,key)
    else:
        for m in obj.data.materials:
            if m.use_nodes and (n:=m.node_tree.nodes.get('SP Direction')):
                for i,v in enumerate(key):n.inputs[i].default_value=v
    transform,look,ev,sat=profile('color')[color]
    s.view_settings.view_transform=transform
    s.view_settings.look=look
    s.view_settings.exposure=ev
    if color!='Native':
        tree=s.node_tree
        glare=next(n for n in tree.nodes if n.type=='GLARE')
        glare.mix=-.91
        glare.threshold=1.64
        target=next(n for n in tree.nodes if n.type=='COMPOSITE')
        grade=tree.nodes.get('Studio grade') or tree.nodes.new('CompositorNodeHueSat')
        grade.name='Studio grade'
        grade.inputs['Saturation'].default_value=sat
        grade.location=(glare.location.x+230,glare.location.y)
        target.location=(grade.location.x+240,glare.location.y)
        tree.links.new(glare.outputs[0],grade.inputs['Image'])
        tree.links.new(grade.outputs[0],target.inputs[0])
