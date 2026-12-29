"""Install the five comparison actions into a NEW folder. Does not touch source."""
import sys,shutil,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene541 import *
require_source()
dest=Path(target).resolve()
folder=Path(cache[0]).resolve()
pick=cache[1]
assert pick in list('ABCDE') and not dest.exists() and not dest.is_relative_to(src.parent)
start=time.monotonic()
control=b.data.actions[cfg['control']]
assert action(control)=='b554314e60e82a0949ea15c74d7a3815af4a22dcf761712917c6a320f06d6951'
s.frame_set(1)
hair=dict(np.load(folder/'hair.npz'))
loose=dict(np.load(folder/'accessory.npz'))
basis=read(keys[0].data,'co',3).reshape(-1,3)
assert len(keys)==93 and me.shape_keys.use_relative
props=[]
for k,d in enumerate(hair['basis']):
    name=f'R541_{k:03d}'
    arm[name]=0.0
    props.append('["'+name+'"]')
    key=mesh.shape_key_add(name=name,from_mix=False)
    key.slider_min=-2.
    key.slider_max=2.
    co=basis.copy()
    co[hair['ids']]+=d
    key.data.foreach_set('co',co.ravel())
    curve=key.driver_add('value')
    dr=curve.driver
    dr.type='SUM'
    var=dr.variables.new()
    var.type='SINGLE_PROP'
    var.targets[0].id=arm
    var.targets[0].data_path=props[-1]
def curve(act,path,i,vals,group):
    old=act.fcurves.find(path,index=i)
    if old:act.fcurves.remove(old)
    fc=act.fcurves.new(path,index=i,action_group=group)
    fc.keyframe_points.add(len(vals))
    q=np.c_[np.arange(1,len(vals)+1),vals].astype('f')
    fc.keyframe_points.foreach_set('co',q.ravel())
    for pt in fc.keyframe_points:pt.interpolation='LINEAR'
    fc.update()
for i,tag in enumerate('ABCDE'):
    act=control.copy()
    act.name='R5.4B.1 • '+tag
    act.use_fake_user=True
    for path,seq in zip(props,hair['values'][i].T,strict=True):
        curve(act,path,0,seq if i else [0.],'Hair surface')
    if i:
        for name,q in zip(loose['names'],loose['rot'].transpose(1,0,2),strict=True):
            path=arm.pose.bones[str(name)].path_from_id('rotation_quaternion')
            for j,seq in enumerate(q.T):curve(act,path,j,seq,'Loose trim')
    print('Bake',tag,len(act.fcurves),round(time.monotonic()-start,3),flush=True)
arm.animation_data.action=b.data.actions['R5.4B.1 • '+pick]
s.frame_set(12)
b.context.view_layer.update()
assert all(d.driver.is_valid for d in me.shape_keys.animation_data.drivers)
check=read(keys,'value',1)[93:]
assert np.allclose(check,hair['values']['ABCDE'.index(pick),11],atol=1e-5),check[:6]
s.frame_set(1)
dest.mkdir(parents=True)
for rel in deps:
    out=dest/rel[2:]
    out.parent.mkdir(exist_ok=True,parents=True)
    shutil.copy2(src.parent/rel[2:],out)
b.ops.wm.save_as_mainfile(filepath=str(dest/'Scene.blend'),relative_remap=False,compress=True)
print('Build+save',round(time.monotonic()-start,3))
