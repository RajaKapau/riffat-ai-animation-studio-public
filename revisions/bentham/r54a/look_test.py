"""Six small, unsaved in-memory Blender tests of the three proposals."""
import bpy as b
from pathlib import Path
import numpy as np,sys
from mathutils import Vector
s=b.context.scene
assert b.app.version[:3]==(4,3,2) and s['Bounce']==4 and s['bust_size']==7
for o in s.objects:
    if o.type=='MESH' and o.name!='Bentham_mesh':o.hide_render=True
cam=b.data.objects.new('Framing study',b.data.cameras.new('Study'))
s.collection.objects.link(cam)
s.camera=cam
cam.data.lens=65
cam.data.sensor_fit='AUTO'
cam.data.sensor_width=36
s.cycles.samples=6
s.cycles.device='CPU'
s.cycles.use_denoising=False
s.render.use_persistent_data=True
s.render.use_sequencer=False
s.render.image_settings.file_format='PNG'
s.render.resolution_x=405
s.render.resolution_y=720
s.render.resolution_percentage=100
g=s.world.node_tree
mix=next(n for n in g.nodes if n.type=='MIX_RGB' and n.inputs[0].is_linked and n.inputs[0].links[0].from_node.type=='LIGHT_PATH')
coords=g.nodes.new('ShaderNodeTexCoord')
tex=g.nodes.new('ShaderNodeTexImage')
tex.extension='EXTEND'
g.links.new(coords.outputs['Window'],tex.inputs[0])
g.links.new(tex.outputs[0],mix.inputs[2])
rig=np.load(sys.argv[-1])
out=Path('tests').resolve()
out.mkdir(exist_ok=True)
for i,(f,angle,span,eyeline) in enumerate([(37,16,.835,.33),(100,-9,1.53,.26)]):
    s.frame_set(f)
    pos=Vector(rig['world'][f-1,:,:3,3][10:12].mean(0))
    z=Vector((np.sin(np.deg2rad(angle)),np.cos(np.deg2rad(angle)),.028 if not i else 0)).normalized()
    q=(-z).to_track_quat('-Z','Y')
    cam.location=pos+z*(span*65/36)+(q@Vector((0,1,0)))*((eyeline-.5)*span)
    cam.rotation_euler=q.to_euler()
    for k in range(3):
        tex.image=b.data.images.load(str(Path(f'plates/{k}-{i}.png').resolve()))
        s.render.filepath=str(out/f'{k}-{i}.png')
        b.ops.render.render(write_still=True)
