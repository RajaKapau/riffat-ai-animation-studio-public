from pathlib import Path
import sys,bpy as b,numpy as np
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/'r54d1'),str(here.parent/'r54c1')]
from build import s,arm,mesh,action,rotation,setcurve
from stage import cards
from h1 import clearance
from select_d2 import select
assert b.app.version==(4,3,2)
w=Path(sys.argv[-1]);cam=s.camera
clearance(arm,arm.animation_data.action,w)
old=s.objects['D1 • Porcelain'];old.hide_viewport=old.hide_render=True
def plate(label,verts):
    m=b.data.meshes.new(label)
    m.from_pydata(verts.tolist(),[],np.arange(len(verts)).reshape(-1,4).tolist())
    o=b.data.objects.new(label,m);s.collection.objects.link(o);o.parent=cam
    for flag in ['visible_shadow','visible_glossy','visible_diffuse','visible_volume_scatter','visible_transmission']:setattr(o,flag,False)
    for j,p in enumerate(m.polygons):
        m.materials.append(old.data.materials[j]);p.material_index=j
    return m
plate('D2 • Open',np.array([[-6,6,-6],[-6,-6,-6],[6,-6,-6],[6,6,-6]]))
def verts(f,row):
 for layer,(_, (l,t,r,d)) in enumerate(cards(f)):
    z=6 if layer==0 else .19-.012*layer
    for x,y in [(l,t),(l,d),(r,d),(r,t)]:
        yield ((x*.5625-.28125+row[13])*z/row[12],(.5-y+row[14])*z/row[12],-z)
for obj in (cam,cam.data):obj.animation_data.action.use_fake_user=True
for i,c in enumerate(np.load(w/'camera.npz')['cam']):
    label='D2 • CU'+str(i)
    a=action(cam,'OBJECT',label+' Placement');a.use_fake_user=True
    for j in range(3):setcurve(a,'location',j,c[:,j])
    rotation(a,'rotation_quaternion',c[:,3:12].reshape(-1,3,3).transpose(0,2,1))
    a=action(cam.data,'CAMERA',label+' Optics');a.use_fake_user=True
    for key,v in zip(['lens','shift_x','shift_y'],[36*c[:,12],c[:,13],c[:,14]]):setcurve(a,key,0,v)
    v=np.array([list(verts(j+1,row)) for j,row in enumerate(c)])
    me=plate('D2 • Porcelain CU'+str(i),v[0])
    a=action(me,'MESH',label+' Slide')
    for j in range(16):
        for k in range(3):setcurve(a,f'vertices[{j}].co',k,v[:,j,k])
q=np.load(w/'surface.npz')
keys=mesh.data.shape_keys;orig=keys.animation_data.action;orig.use_fake_user=True
assert orig.name=='D1 • Skirt'
xyz=np.empty((len(mesh.data.vertices),3),'f');keys.key_blocks[0].data.foreach_get('co',xyz.ravel())
print('TRANSFORM',mesh.matrix_world,xyz.min(0),xyz.max(0),flush=True)
paths=[]
for j,mode in enumerate(q['basis']):
    k=mesh.shape_key_add(name=f'D2 Field {j+1}',from_mix=False)
    out=xyz.copy();out[q['ids']]+=mode@np.linalg.inv(np.array(mesh.matrix_world)[:3,:3]).T
    k.data.foreach_set('co',out.ravel());k.slider_min=-1;k.slider_max=1
    paths.append(k.path_from_id('value'))
for tag in 'ABCD':
    a=orig.copy();a.name='D2 • '+tag+' Surface';a.use_fake_user=True
    co=q[tag] if tag!='A' else q['B']*0
    assert abs(co).max()<1
    for key,v in zip(paths,co.T):setcurve(a,key,0,v)
from h1_seam import seam
seam(mesh,xyz,w,setcurve)
s['D2 review']='H1 approved • clearance, CU framing and softness pending • Bounce 4'
s.frame_set(1);select()
b.ops.wm.save_as_mainfile(filepath=str(w/'Scene.blend'),compress=True,relative_remap=False)
