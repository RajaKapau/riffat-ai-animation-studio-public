import sys,bpy as b,numpy as np,json,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/'r54c1')]
from build import action,setcurve,rotation,arm,s,mesh
from stage import cards,palette
w=Path(sys.argv[-1]);q=np.load(w/'fit.npz');c=q['cam'];ob=s.camera
assert b.app.version==(4,3,2)
arm.parent.animation_data.action=b.data.actions[s['C2 root']]
keys=mesh.data.shape_keys
old=keys.animation_data.action;old.use_fake_user=True
act=b.data.actions['C1 • D'].copy();act.name='D1 • Skirt';keys.animation_data.action=act
t=json.loads(b.data.texts['C3 timeline.json'].as_string())['mapping']
for key in keys.key_blocks:
 if key.name.startswith('C2x'):
    key.value=0
    if 'Hem' in key.name:
        path=key.path_from_id('value');fc=old.fcurves.find(path)
        setcurve(act,path,0,np.interp(np.arange(1,576),t,[fc.evaluate(i) for i in range(1,576)]))
for obj in s.objects:
 if obj.type=='MESH' and obj!=mesh:obj.hide_render=True;obj.hide_viewport=True
base=b.data.actions['R5.4B.2 • D'];base.use_fake_user=True
names=['頭','左目','右目','左腕','左ひじ','左手首','右腕','右ひじ','右手首']
for k in [1,0]:
    a=base.copy();a.name='D1 • H'+str(k+1);a.use_fake_user=True
    arm.animation_data.action=a
    for j in [0,1,2,3,4,6,7]:
        rotation(a,arm.pose.bones[names[j]].path_from_id('rotation_quaternion'),q['local'][k,j])
a=action(ob,'OBJECT','D1 • Pose')
for j in range(3):setcurve(a,'location',j,c[:,j])
rotation(a,'rotation_quaternion',c[:,3:12].reshape(-1,3,3).transpose(0,2,1))
a=action(ob.data,'CAMERA','D1 • Optics')
for key,v in zip(['lens','shift_x','shift_y'],[36*c[:,12],c[:,13],c[:,14]]):setcurve(a,key,0,v)
def verts(f,row):
 for layer,(col,(l,t,r,d)) in enumerate(cards(f)):
    z=6 if layer==0 else .19-.012*layer
    for x,y in [(l,t),(l,d),(r,d),(r,t)]:
        yield ((x*.5625-.28125+row[13])*z/row[12],(.5-y+row[14])*z/row[12],-z)
v=np.array([list(verts(i+1,row)) for i,row in enumerate(c)])
me=b.data.meshes.new('D1 • Porcelain');me.from_pydata(v[0].tolist(),[],np.arange(16).reshape(-1,4).tolist())
o=b.data.objects.new(me.name,me);s.collection.objects.link(o);o.parent=ob
for flag in ['visible_shadow','visible_glossy','visible_diffuse','visible_volume_scatter','visible_transmission']:setattr(o,flag,False)
for j,(col,_) in enumerate(cards(1)):
 mat=b.data.materials.new('D1 plate');mat.use_nodes=True
 tr=mat.node_tree;tr.nodes.clear();em=tr.nodes.new('ShaderNodeEmission')
 em.inputs[0].default_value=(*((np.array(list(bytes.fromhex(palette[col])))/255)**2.2*1.36),1)
 tr.links.new(em.outputs[0],tr.nodes.new('ShaderNodeOutputMaterial').inputs[0])
 me.materials.append(mat);me.polygons[j].material_index=j
a=action(me,'MESH','D1 • Slide')
for j in range(16):
 for k in range(3):setcurve(a,f'vertices[{j}].co',k,v[:,j,k])
s['D1']='Original 1:1 • H1 and H2 • unapproved';s['C3 view']='D1';s.render.use_sequencer=False
s.frame_set(1);b.context.view_layer.update()
print('Saving',arm.animation_data.action.name,ob.name,s.render.resolution_x,s.render.resolution_y,flush=True)
b.ops.wm.save_as_mainfile(filepath=str(w/'Master.blend'),compress=True,relative_remap=False)
