import sys,os;sys.path.insert(0,os.path.dirname(__file__));from layers import choose
"""Isolated CPU Cycles stills only. Never save the temporary camera or background."""
import bpy as b
from mathutils import Vector
import sys, math
from pathlib import Path

out, tags, *frames=sys.argv[sys.argv.index('--')+1:]
s=b.context.scene
assert b.app.version==(4,3,2) and s.world.get('studio_light')=='L02'
cam=b.data.objects.new('Inspection',b.data.cameras.new('Inspection'))
s.collection.objects.link(cam)
cam.data.sensor_fit='VERTICAL'
cam.data.sensor_height=36
cam.data.lens=95
cam.data.clip_start=.005
s.camera=cam
s.render.use_persistent_data=True
s.render.use_sequencer=False
s.render.use_compositing=False
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.resolution_percentage=100
s.render.resolution_x=s.render.resolution_y=448
s.cycles.device='CPU'
s.cycles.samples=6
s.cycles.adaptive_min_samples=4
s.cycles.adaptive_threshold=.025
s.cycles.use_denoising=False
background=next(n for n in s.world.node_tree.nodes if n.type=='MIX_RGB' and n.inputs[0].is_linked and n.inputs[0].links[0].from_node.type=='LIGHT_PATH')
background.inputs[2].default_value=(.29,.305,.36,1)
for o in s.objects:
    if o.type=='MESH' and o.name!='Bentham_mesh':o.hide_render=True
for arg in frames:
    f,view=arg.split('/')
    if view=='detail':
        s.render.resolution_x=s.render.resolution_y=400
        s.cycles.samples=4
    center,deg,span={'detail':((.12,.06,1.303),180,.868),'face':((.132,.16,1.566),0,.474),'side':((.139,.17,1.566),-82,.53),
                     'bow':((.114,.108,1.035),155,.703)}[view]
    a=math.radians(deg)
    axis=Vector((math.sin(a),math.cos(a),0))
    cam.location=Vector(center)+axis*span*cam.data.lens/36
    cam.rotation_euler=(-axis).to_track_quat('-Z','Y').to_euler()
    for tag in tags:
        choose(tag)
        s.frame_set(int(f))
        s.render.filepath=str(Path(out).resolve()/f'{view}-{f}-{tag}.png')
        b.ops.render.render(write_still=True)
