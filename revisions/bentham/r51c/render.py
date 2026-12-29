"""CPU previews. Diagnostic cameras exist only during this process."""
from pathlib import Path
import bpy as b,sys,json,math,time
from mathutils import Vector,Matrix
d=Path(__file__).resolve().parent
sys.path.insert(0,str(d))
out,tag,plan,*options=sys.argv[sys.argv.index('--')+1:]
cfg=json.loads((d/'profiles/bars.json').read_text())
out=Path(out).resolve()/tag
out.mkdir(exist_ok=True,parents=True)
s=b.context.scene
obj=s.objects[cfg['mesh']]
if 'bust_size' in s:
    s['bust_size']=7
    s.update_tag()
    b.context.view_layer.update()
    assert obj.data.shape_keys.key_blocks['Atelier • Size 7'].value==1
if options:
    from studio import apply
    apply(s,*options)
s.render.use_persistent_data=True
s.render.use_sequencer=False
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.resolution_percentage=100
s.cycles.device='CPU'
s.cycles.adaptive_min_samples=4
s.cycles.adaptive_threshold=.035
s.cycles.use_denoising=False
prod=s.camera
comp=s.render.use_compositing
cam=b.data.objects.new('Diagnostic',b.data.cameras.new('Diagnostic'))
s.collection.objects.link(cam)
cam.data.sensor_fit='VERTICAL'
cam.data.sensor_height=36
cam.data.lens=95
cam.data.clip_start=.005
background=next(n for n in s.world.node_tree.nodes if n.type=='MIX_RGB' and n.inputs[0].is_linked and n.inputs[0].links[0].from_node.type=='LIGHT_PATH')
back=background.inputs[2].default_value[:]
hide={o:o.hide_render for o in s.objects if o.type=='MESH' and o!=obj}
rest=False
def change_rest():
    obj.parent.data.pose_position='REST'
    for k in list(obj.data.shape_keys.key_blocks)[1:]:
        if k.name!='Atelier • Upper contour' and not k.name.startswith('Atelier • Size '):k.mute=True
    rot=Matrix.Rotation(math.pi,4,'Z')
    for o in s.objects:
        if o.type=='LIGHT':o.matrix_world=rot@o.matrix_world
    for m in obj.data.materials:
        if m.use_nodes and (n:=m.node_tree.nodes.get('SP Direction')):
            for a in n.inputs[:2]:a.default_value*=-1
for row in plan.split(';'):
    px,samples,names=row.split(':')
    for name in names.split(','):
        path=out/(name+'.png')
        if path.exists():continue
        tick=time.monotonic()
        isprod=name.startswith('F') and name[1:].isdigit()
        for ob,v in hide.items():ob.hide_render=v if isprod else True
        background.inputs[2].default_value=back if isprod else (*cfg['back'],1)
        s.render.use_compositing=comp if isprod else False
        if isprod:
            assert not rest
            s.camera=prod
            s.frame_set(int(name[1:]))
            aspect=16/9
        else:
            f,target,angle,span,aspect=cfg['cameras'][name]
            if f==0 and not rest:
                change_rest()
                rest=True
            assert rest==(f==0)
            s.frame_set(f or 1)
            s.camera=cam
            center=Vector(target)
            if rest:center+=obj.matrix_world.translation
            a=math.radians(angle)
            axis=Vector((math.sin(a),(-1 if rest else 1)*math.cos(a),0 if rest else .02))
            cam.location=center+axis.normalized()*span*cam.data.lens/36
            cam.rotation_euler=(-axis).to_track_quat('-Z','Y').to_euler()
        s.cycles.samples=int(samples)
        s.render.resolution_x=int(px)
        s.render.resolution_y=round(int(px)*aspect)
        s.render.filepath=str(path)
        b.ops.render.render(write_still=True)
        with (out/'timing.csv').open('a') as stream:
            print(tag,name,px,s.render.resolution_y,samples,round(time.monotonic()-tick,3),file=stream,sep=',')
