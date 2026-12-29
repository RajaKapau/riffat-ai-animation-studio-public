import bpy as b,time,json,hashlib
from pathlib import Path
from mathutils import Vector as V
D=Path(__file__).resolve().parent
assert hashlib.sha256(Path(b.data.filepath).read_bytes()).hexdigest()=='2aded8fdc766cdada931b8b89a91bcba2010ea7d13a936294ab0a38621282d6b'
s=b.context.scene;o=s.objects['Kirana.Skin'];cam=s.camera;cam.animation_data_clear()
for name in ['Sun','Cylinder']:b.data.objects.remove(s.objects[name],do_unlink=True)
def shader(m,t):
 m.use_nodes=True;n=m.node_tree.nodes;n.clear();a=n.new('ShaderNode'+t);m.node_tree.links.new(a.outputs[0],n.new('ShaderNodeOutputMaterial').inputs[0]);return a
for m in o.data.materials:
 p=shader(m,'BsdfPrincipled');p.inputs[0].default_value=m.diffuse_color;p.inputs['Roughness'].default_value=.52;p.inputs['Specular IOR Level'].default_value=.22
 if m.name in ('mint','snow'):
  p.inputs['Emission Color'].default_value=m.diffuse_color;p.inputs['Emission Strength'].default_value=.12
p=shader(s.objects['Mint'].data.materials[0],'BsdfDiffuse');p.inputs[0].default_value=(.058,.045,.13,1)
m=s.objects['Blush'].data.materials[0];p=shader(m,'Emission');n=m.node_tree.nodes;l=m.node_tree.links.new
z=n.new('ShaderNodeSeparateXYZ');l(n.new('ShaderNodeNewGeometry').outputs['Position'],z.inputs[0]);k=n.new('ShaderNodeMath');k.operation='MULTIPLY';k.inputs[1].default_value=.47;l(z.outputs[2],k.inputs[0])
g=n.new('ShaderNodeValToRGB');l(k.outputs[0],g.inputs[0]);l(g.outputs[0],p.inputs[0])
g.color_ramp.elements[0].color=(.26,.105,.37,1);g.color_ramp.elements[1].color=(.009,.008,.055,1);g.color_ramp.elements.new(.54).color=(.054,.043,.245,1)
s.world.color=(.035,.03,.08)
def lamp(name,loc,color,power,size):
 b.ops.object.light_add(type='AREA',location=loc);a=b.context.object;a.name=name;a.data.color=color;a.data.energy=power;a.data.shape='DISK';a.data.size=size;a.rotation_euler=(V((0,0,1.1))-a.location).to_track_quat('-Z','Y').to_euler()
lamp('Honey',(-1.9,-2.7,3.2),(1,.59,.32),245,1.8)
lamp('Ice',(1.45,1.15,2.15),(.055,.8,1),330,1.1)
lamp('Fill',(.75,-2,1.85),(.48,.55,1),62,2.4)
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.cycles.samples=24;s.cycles.max_bounces=0;s.cycles.use_denoising=False;s.cycles.device='CPU';s.render.threads=2
assert s.render.engine=='CYCLES' and (s.render.resolution_x,s.render.resolution_y)==(360,640)
eye=set(i for p in o.data.polygons if o.data.materials[p.material_index].name=='snow' for i in p.vertices if o.data.vertices[i].groups[0].group==o.vertex_groups['head'].index)
assert eye
log=[]
for name,f,axis,scale in [('A',120,(.21,-1,.09),2.08),('B',1,(-.24,-1,.025),2.06),('C',1,(-.29,-1,.03),.79)]:
 s.frame_set(f);e=o.evaluated_get(b.context.evaluated_depsgraph_get());vs=[e.matrix_world@v.co for v in e.data.vertices]
 focus=sum((vs[i] for i in eye),V())/len(eye)
 u=V(axis).normalized();q=(-u).to_track_quat('-Z','Y');cam.rotation_euler=q.to_euler();cam.data.ortho_scale=scale
 local=[q.inverted()@v for v in vs];center=V([(min(a)+max(a))/2 for a in zip(*local)])
 target=q@center if name!='C' else focus+V((-.02,0,-.103))
 cam.location=target+u*5
 cam.data.dof.use_dof=False
 margins=[min(.5-abs(x[i]-center[i])/w for x in local) for i,w in enumerate([scale*9/16,scale])] if name!='C' else None
 if margins:assert min(margins)>.045,margins
 s.render.filepath=str(D/(name+'.png'));start=time.monotonic();b.ops.render.render(write_still=True)
 log.append(dict(shot=name,frame=f,seconds=time.monotonic()-start,eye_center=list(focus),camera=list(cam.location),axis=axis,scale=scale,margins=margins,blender=b.app.version_string))
 (D/'shots.json').write_text(json.dumps(log,indent=2))
