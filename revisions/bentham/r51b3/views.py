"""Diagnostic transforms only. Never saves the scene."""
import bpy as b,sys,json,math
from mathutils import Vector
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from sizing import set_controls
cfg,folder,size,samples,shots,variants=sys.argv[sys.argv.index('--')+1:]
p=json.loads(Path(cfg).read_text())
c=p['refinement']
s=b.context.scene
o=s.objects[p['mesh']]
key=o.data.shape_keys.key_blocks[c['key']]
saved=s.camera
size=int(size)
s.render.use_persistent_data=True
s.cycles.device='CPU'
s.cycles.samples=int(samples)
s.cycles.adaptive_min_samples=4
s.cycles.adaptive_threshold=.035
s.render.use_sequencer=False
def render(i):
    for tag in variants:
        set_controls(s,p,bust_size=int(tag))
        b.context.view_layer.update()
        assert key.value==1 and [round(o.data.shape_keys.key_blocks['Atelier • Size '+i].value) for i in p['size']['anchors']]==[int(i==tag) for i in p['size']['anchors']]
        s.render.filepath=str(Path(folder).resolve()/f'{i}-{tag}.png')
        b.ops.render.render(write_still=True)
if shots=='animation':
    s.render.resolution_x=size
    s.render.resolution_y=round(size*16/9)
    for frame in range(75,111):
        s.frame_set(frame)
        render(f'{frame:04}')
    shots=''
shots=shots.split(',') if shots else []
for i in shots:
    if 'frame' in p['review'][int(i)]:
        s.render.resolution_x=size
        s.render.resolution_y=round(size*16/9)
        s.frame_set(p['review'][int(i)]['frame'])
        render(i)
s.frame_set(1)
s.render.use_compositing=False
o.parent.data.pose_position='REST'
for k in list(o.data.shape_keys.key_blocks)[1:]:
    if k!=key and not k.name.startswith('Atelier • Size '):k.mute=True
for x in s.objects:
    if x.type=='MESH' and x!=o:x.hide_render=True
    if x.type=='LIGHT':
        x.location.x*=-1
        x.location.y*=-1
        x.rotation_euler=(Vector((0,0,1.39))+o.matrix_world.translation-x.location).to_track_quat('-Z','Y').to_euler()
        x.location.z+=o.matrix_world.translation.z
        x.rotation_euler=(Vector((0,0,1.39))+o.matrix_world.translation-x.location).to_track_quat('-Z','Y').to_euler()
for mat in o.data.materials:
    if mat.use_nodes and (k:=mat.node_tree.nodes.get('SP Direction')):
        for inp in list(k.inputs)[:2]:inp.default_value*=-1
world=b.data.worlds.new('Review')
world.color=(.069,.074,.105)
s.world=world
cam=b.data.objects.new('Diagnostic',b.data.cameras.new('Orthographic'))
s.collection.objects.link(cam)
s.camera=cam
cam.data.type='ORTHO'
for i in shots:
    if 'angle' not in p['review'][int(i)]:continue
    v=p['review'][int(i)]
    s.render.resolution_x=size
    s.render.resolution_y=round(size*v['aspect'])
    a=math.radians(v['angle'])
    el=math.radians(v.get('elevation',0))
    direction=Vector((math.sin(a)*math.cos(el),-math.cos(a)*math.cos(el),math.sin(el)))
    cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    cam.location=o.matrix_world@Vector(v['target'])+direction*4
    cam.data.ortho_scale=v['span']
    render(i)
