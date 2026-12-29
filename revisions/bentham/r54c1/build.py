"""Blender 4.3.2. Copy-on-write motion and native animated camera cards."""
from pathlib import Path
import sys,json,hashlib
import bpy as b,numpy as np
from mathutils import Matrix
here=Path(__file__).parent.resolve()
sys.path.insert(0,str(here))
from design import configuration,frame
s=b.context.scene;arm=b.data.objects['Bentham_arm'];mesh=b.data.objects['Bentham_mesh']
name='C.1 • Portrait'
def action(owner,kind,label):
    old=owner.animation_data_create().action
    if old and old.name==label:
        old.fcurves.clear()
        return old
    a=b.data.actions.new(label);a.id_root=kind;owner.animation_data.action=a
    return a
def setcurve(act,key,j,values):
    a=act.fcurves.find(key,index=j)
    if a:act.fcurves.remove(a)
    a=act.fcurves.new(key,index=j)
    if np.ptp(values)<1e-11:values=values[:1]
    pts=a.keyframe_points;pts.add(len(values))
    pts.foreach_set('co',np.c_[np.arange(len(values))+1,values].astype('f').ravel())
    for p in pts:p.interpolation='LINEAR'
    a.update()
def rotation(act,key,mats):
    q=np.array([tuple(Matrix(m).to_quaternion()) for m in mats])
    for i in range(1,len(q)):
        if q[i]@q[i-1]<0:q[i]*=-1
    for j,v in enumerate(q.T):setcurve(act,key,j,v)
def load(w,pair):
    assert len(pair)==2 and all(c in 'ABCD'for c in pair)
    cu,nc=[dict(np.load(w/(tag+'.npz')))for tag in pair]
    take=cu['shot']%2==1
    for key in ['camera','local','delta']:cu[key][take]=nc[key][take]
    return cu
def cards(ob,cam,clean):
    obj=b.data.objects.get(name+' Cards')
    if obj is None:
        me=b.data.meshes.new(name+' Shapes');obj=b.data.objects.new(name+' Cards',me)
        s.collection.objects.link(obj);obj.parent=ob
        for i in range(6):me.materials.append(b.data.materials['Porcelain %02d'%i])
        for prop in ['visible_shadow','visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter']:setattr(obj,prop,False)
    me=obj.data
    c=configuration();t=json.loads(b.data.texts['C3 timeline.json'].as_string())
    layers={}
    for i,a in enumerate(cam):
        for layer,group in enumerate(frame(c,t,'A',i+1)):
            for order,(key,color,pts) in enumerate(group):
                track=layers.setdefault((key,color),np.zeros((len(cam),4,3),'f'))
                if clean and (layer or key!='paper'):continue
                z=(.48 if layer else 5.2)-.007*order
                x,y=np.asarray(pts).T
                track[i,:,0]=(a[13]+(x-.5)*c['aspect'])*z/a[12]
                track[i,:,1]=(a[14]+.5-y)*z/a[12]
                track[i,:,2]=-z
    coords=np.concatenate(list(layers.values()),1)
    coords[coords[:,:,2]==0]=[0,0,2]
    if not len(me.vertices):
        me.from_pydata(coords[0].tolist(),[],np.arange(coords.shape[1]).reshape(-1,4).tolist())
        for p,(_,i)in zip(me.polygons,layers):p.material_index=i
        me.update()
    assert len(me.vertices)==coords.shape[1]
    act=action(me,'MESH',name+' Artwork')
    for j in range(coords.shape[1]):
        for k in range(3):setcurve(act,f'vertices[{j}].co',k,coords[:,j,k])
def direct(w,pair,clean=False):
    assert b.app.version==(4,3,2) and s.frame_end==575
    q=load(w,pair);cam=q['camera']
    base=b.data.actions['C2 • Motion'];base.use_fake_user=True
    act=b.data.actions.get(name+' Motion')
    if act is None:
        act=base.copy();act.name=name+' Motion'
    arm.animation_data.action=act
    for j,idx in enumerate(q['joints']):
        bone=arm.pose.bones[int(idx)]
        assert bone.rotation_mode=='QUATERNION'
        rotation(act,bone.path_from_id('rotation_quaternion'),q['local'][:,j])
    for tag in 'ABCD':
        old=b.data.objects['C3 • '+tag+' Cards'];old.hide_viewport=old.hide_render=True
    ob=b.data.objects.get(name)
    if ob is None:
        ob=b.data.objects.new(name,b.data.cameras.new(name))
        s.collection.objects.link(ob)
    s.camera=ob;ob.rotation_mode='QUATERNION'
    a=action(ob,'OBJECT',name+' Placement')
    for j in range(3):setcurve(a,'location',j,cam[:,j])
    rotation(a,'rotation_quaternion',cam[:,3:12].reshape(-1,3,3).transpose(0,2,1))
    data=ob.data;data.sensor_fit='VERTICAL';data.sensor_height=36;data.clip_start=.02
    a=action(data,'CAMERA',name+' Optics')
    for key,v in zip(['lens','shift_x','shift_y'],[36*cam[:,12],cam[:,13],cam[:,14]]):setcurve(a,key,0,v)
    cards(ob,cam,clean)
    s['C.1 selection']=pair;s['C.1 clean']=clean;s['C.1 approval']='Pending CU, NC and collision'
    s.frame_set(1);b.context.view_layer.update()
    return q
def build(w,pair,clean,target):
    assert not target.exists()
    if 'C.1 selection' not in s:
        assert hashlib.sha256(Path(b.data.filepath).read_bytes()).hexdigest()=='18c4fd2f56a2f0db3a88e2993e00cf1e9302c3c997d7aea76db957ba9b411142'
    direct(w,pair,clean)
    b.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
if __name__=='__main__':
    w,pair,mode=sys.argv[-3:]
    build(Path(w),pair,mode=='clean',Path(w)/'Scene.blend')
