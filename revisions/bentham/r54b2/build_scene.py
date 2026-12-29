"""Install the four comparison actions into a NEW folder. Does not touch source."""
import sys,shutil,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import *
require_source()
dest=Path(target).resolve()
folder=Path(cache[0]).resolve()
pick=cache[1]
assert pick in list('ABCD') and not dest.exists() and not dest.is_relative_to(src.parent)
start=time.monotonic()
control=b.data.actions[cfg['control']]
s.frame_set(1)
cloth=dict(np.load(folder/'lining.npz'))
basis=read(keys[0].data,'co',3).reshape(-1,3)
assert len(keys)==157 and me.shape_keys.use_relative
props=[]
offset=0
for k,n in enumerate(cloth['sizes']):
    section=slice(offset,offset+n)
    offset+=n
    name=f'R542_{k:03d}'
    arm[name]=0.0
    props.append('["'+name+'"]')
    key=mesh.shape_key_add(name=name,from_mix=False)
    key.slider_min=-2.
    key.slider_max=2.
    co=basis.copy()
    co[cloth['ids'][section]]+=cloth['modes'][section]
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
for i,tag in enumerate('ABCD'):
    act=control.copy()
    act.name='R5.4B.2 • '+tag
    act.use_fake_user=True
    for path,seq in zip(props,cloth['values'],strict=True):
        curve(act,path,0,seq if i else [0.],'Lining relief')
    if i:
        loose=dict(np.load(folder/(tag+'.npz')))
        for name,q in zip(loose['names'],loose['rot'].transpose(1,0,2),strict=True):
            path=arm.pose.bones[str(name)].path_from_id('rotation_quaternion')
            for j,seq in enumerate(q.T):curve(act,path,j,seq,'Loose trim')
    print('Bake',tag,len(act.fcurves),round(time.monotonic()-start,3),flush=True)
arm.animation_data.action=b.data.actions['R5.4B.2 • '+pick]
s.frame_set(12)
b.context.view_layer.update()
assert all(d.driver.is_valid for d in me.shape_keys.animation_data.drivers)
check=read(keys,'value',1)[157:]
assert np.allclose(check,(cloth['values'][:,11] if pick!='A' else 0.),atol=1e-5),check[:6]
s.frame_set(1)
dest.mkdir(parents=True)
for rel in deps:
    out=dest/rel[2:]
    out.parent.mkdir(exist_ok=True,parents=True)
    shutil.copy2(src.parent/rel[2:],out)
b.ops.wm.save_as_mainfile(filepath=str(dest/'Scene.blend'),relative_remap=False,compress=True)
print('Build+save',round(time.monotonic()-start,3))
