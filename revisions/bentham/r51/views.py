"""In-memory test rig only. Never save over the source or production camera."""
import bpy as b,sys,json,math
from pathlib import Path
from mathutils import Vector
D=Path(__file__).parent
folder,tag,px,samples,shots,rigs,*configs=sys.argv[sys.argv.index('--')+1:]
game,profile=[json.loads(Path(path).read_text()) for path in (configs or [D/'silver-palace-v1.json',D/'bentham-v1.json'])]
assert profile['game']==game['id']
out=Path(folder).resolve()
out.mkdir(parents=True,exist_ok=True)
s=b.context.scene
s.render.resolution_x=int(px)
s.render.resolution_y=int(px)*5//4
s.cycles.samples=int(samples)
s.cycles.adaptive_min_samples=4
s.cycles.adaptive_threshold=.035
s.cycles.device='CPU'
s.render.use_persistent_data=True
s.render.use_compositing=False
s.render.use_sequencer=False
for o in s.objects:
    if o.type=='LIGHT' or (o.type=='MESH' and o.name!=profile['mesh']): o.hide_render=True
def new(name,data):
    ob=b.data.objects.new(name,data)
    s.collection.objects.link(ob)
    return ob
cam=new('Lookdev',b.data.cameras.new('Test'))
cam.data.lens=70
cam.data.sensor_fit='VERTICAL'
cam.data.sensor_height=36
s.camera=cam
world=b.data.worlds.new('Test')
world.use_nodes=True
s.world=world
w=world.node_tree
path=w.nodes.new('ShaderNodeLightPath')
mix=w.nodes.new('ShaderNodeMixRGB')
w.links.new(path.outputs[0],mix.inputs[0])
w.links.new(mix.outputs[0],w.nodes['Background'].inputs[0])
lamps=[new(str(i),b.data.lights.new(str(i),'AREA')) for i in range(3)]
for name in rigs.split(','):
    rig=game['lighting'][name]
    mix.inputs[1].default_value=(*rig['world'],1)
    mix.inputs[2].default_value=(*rig['back'],1)
    for ob,(pos,col,energy,size) in zip(lamps,rig['lights']):
        ob.location=pos
        ob.rotation_euler=(Vector((0,0,1.25))-ob.location).to_track_quat('-Z','Y').to_euler()
        ob.data.color=col
        ob.data.energy=energy
        ob.data.size=size
        ob.data.shape='DISK'
    for mat in s.objects[profile['mesh']].data.materials:
        if mat.use_nodes and (key:=mat.node_tree.nodes.get('SP Direction')):
            for k,v in zip(key.inputs,(lamps[0].location-Vector((0,0,1.25))).normalized()): k.default_value=v
    for i in map(int,shots.split(',')):
        frame,label,target,angle,span=profile['shots'][i]
        s.frame_set(frame)
        a=math.radians(angle)
        cam.location=Vector(target)+Vector((math.sin(a),math.cos(a),.035)).normalized()*span*70/36
        cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
        s.render.filepath=str(out/f'{name}_{i}_{tag}.png')
        b.ops.render.render(write_still=True)
