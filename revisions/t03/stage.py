import bpy,json,sys,math
from pathlib import Path
out=Path(sys.argv[-1])
cfg=json.loads(Path(__file__).with_name('config.json').read_text())
hits=json.loads((out/'input.json').read_text())['samples']
beats=[1+round(x/1600) for x in hits]
s=bpy.context.scene
c=s.camera
assert s.render.fps/s.render.fps_base==30 and c.data.type=='ORTHO'
assert s.objects['T01.Kirana'].animation_data and s.objects['Kirana.Skin']
s.sequence_editor_clear()
s.sequence_editor_create().sequences.new_sound('Pulse',str(out/'pulse.wav'),1,1)
s.render.use_sequencer=False
s.render.engine='CYCLES'
s.cycles.device='CPU'
s.cycles.samples=6
s.cycles.use_denoising=False
s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=216,384,100
s.render.image_settings.file_format='PNG'
s.render.use_compositing=True
s.frame_start,s.frame_end=1,120
s.use_nodes=True
t=s.node_tree
t.nodes.clear()
def node(kind,x):
    n=t.nodes.new('CompositorNode'+kind)
    n.location=(x,0)
    return n
base=node('RLayers',-400)
color=node('HueSat',-120)
color.inputs['Saturation'].default_value=1.09
glow=node('Glare',120)
glow.glare_type='FOG_GLOW'
glow.threshold=1.4
glow.size=6
glow.mix=-.86
final=node('Composite',380)
for a,b in zip([base,color,glow],[color,glow,final]):
    t.links.new(a.outputs['Image'],b.inputs['Image'])
def shape(name,verts,rgb):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],[list(range(len(verts)))])
    ob=bpy.data.objects.new(name,mesh)
    s.collection.objects.link(ob)
    ob.parent=c
    ob.visible_shadow=ob.visible_diffuse=ob.visible_glossy=False
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    tree=mat.node_tree
    em=tree.nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value=(*rgb,1)
    tree.links.new(em.outputs[0],tree.nodes.get('Material Output').inputs[0])
    mesh.materials.append(mat)
    return ob
ink=(.044,.023,.142)
gold=(2,.86,.23)
stars=[]
for side in [-1,1]:
    for j in range(5):
        star=shape('Pulse',[(math.cos(i*math.pi/4)*r,math.sin(i*math.pi/4)*r*1.6,0) for i,r in enumerate([1,.31]*4)],gold if j%2==0 else ink)
        star.location=(side*.54,(j-2)*.105+side*.49,-1)
        stars.append(star)
def key(o,k,v,f):
    setattr(o,k,v)
    o.keyframe_insert(data_path=k,frame=f)
z=c.data.ortho_scale
for i,f in enumerate(beats):
    s.timeline_markers.new('Pulse '+str(i+1),frame=f)
    for df,p in [(-2,0),(0,1),(9,0)]:
        key(c.data,'ortho_scale',z*(1-cfg['zoom']*p),f+df)
        for j,star in enumerate(stars):
            key(star,'scale',(.011+.018*p,)*3,f+df+j%5)
cut=beats[4]
for i,col in enumerate([gold,ink]):
    panel=shape('Sweep',[(-.42,-1.4,0),(.42,-1.4,0),(.42,1.4,0),(-.42,1.4,0)],col)
    panel.rotation_euler.z=-.21
    for df,x in [(-6,-1.55),(0,0),(6,1.55)]:
        key(panel,'location',(x,0,-.8+i*.1),cut+df+i)
key(color.inputs['Hue'],'default_value',.5,cut-1)
key(color.inputs['Hue'],'default_value',.55,cut+1)
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Pulse.blend'),compress=True)
rows=[]
for f in range(1,121):
    s.frame_set(f)
    rows.append(dict(frame=f,beat=f in beats,scale=c.data.ortho_scale,camera_x=c.location.x,sweep_x=panel.location.x,hue=color.inputs['Hue'].default_value,star=stars[0].scale.x))
(out/'frames.json').write_text(json.dumps(rows))
s.render.filepath=str(out/'####')
bpy.ops.render.render(animation=True)
