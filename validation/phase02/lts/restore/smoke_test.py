import bpy as b, math, sys, json
from mathutils import Vector
from pathlib import Path
if b.app.version >= (4,5,0):
 b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
if s.world is None: s.world=b.data.worlds.new("World")
print(b.app.version_string,sys.version)
b.ops.object.select_all(action='SELECT')
b.ops.object.delete()
s.render.engine='CYCLES'
s.cycles.device='CPU'
s.cycles.samples=3
s.cycles.use_denoising=False
s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=360,640,100
s.render.fps=24
s.frame_start,s.frame_end=1,72
s.render.filepath='//frames/'
s.world.color=(.06,.09,.18)
s.world.use_nodes=False
def paint(name,color):
 m=b.data.materials.new(name)
 m.diffuse_color=(*color,1)
 b.context.object.data.materials.append(m)
b.ops.mesh.primitive_plane_add(size=200)
paint('Midnight',(.022,.065,.14))
b.ops.object.camera_add(location=(0,-10,5))
s.camera=b.context.object
s.camera.rotation_euler=(Vector((0,0,1.9))-s.camera.location).to_track_quat('-Z','Y').to_euler()
for xyz,col in [((-3,-4,6),(1,.78,.62)),((2,2,5),(.24,.8,1))]:
 b.ops.object.light_add(type='AREA',location=xyz)
 l=b.context.object
 l.data.energy=650
 l.data.color=col
 l.data.size=4
 l.rotation_euler=(Vector((0,0,1))-l.location).to_track_quat('-Z','Y').to_euler()
b.ops.object.empty_add()
target=b.context.object
for f,x,z in [(1,-1,.74),(19,0,3.4),(36,1,.74),(54,0,3.4),(72,-1,.74)]:
 target.location=(x,0,z)
 target.keyframe_insert('location',frame=f)
b.ops.mesh.primitive_cube_add(size=1.3)
o=b.context.object
o.name='Orbit'
paint('Apricot',(1,.23,.042))
bevel=o.modifiers.new('Rounded edges','BEVEL')
bevel.width=.17
bevel.segments=5
o.constraints.new('COPY_LOCATION').target=target
for f in (1,72):
 o.rotation_euler.z=(f-1)*math.tau/71
 o.keyframe_insert('rotation_euler',frame=f)
def matrix(f):
 s.frame_set(f)
 return [v for row in o.matrix_world for v in row]
ref=[matrix(f) for f in range(1,73)]
Path('motion.json').write_text(json.dumps(ref))
s.frame_set(1)
b.ops.wm.save_as_mainfile(filepath=str(Path('smoke_test.blend').resolve()))
assert b.ops.nla.bake(frame_start=1,frame_end=72,visual_keying=True,clear_constraints=True,bake_types={'OBJECT'})=={'FINISHED'}
b.data.objects.remove(target,do_unlink=True)
assert not o.constraints
b.ops.file.pack_all()
s.frame_set(1)
b.ops.wm.save_as_mainfile(filepath=str(Path('smoke_test_packed.blend').resolve()),compress=True)
