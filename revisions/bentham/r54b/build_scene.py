"""Bake named native Actions. Only accept the pinned R53 D input, never overwrite a scene."""
import sys,shutil,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene import *

require_source()
out=Path(target).resolve()
folder=Path(cache[0]).resolve()
selected=cache[1]
assert not out.exists() and not out.is_relative_to(src.parent)
base=arm.animation_data.action
base.use_fake_user=True
start=time.monotonic()
for tag in 'ABCD':
    act=base.copy()
    act.name='R5.4B • '+tag
    act.use_fake_user=True
    plan=dict(np.load(folder/(('D' if tag=='A' else tag)+'.npz')))
    for name,seq in zip(plan['names'],plan['rot'].transpose(1,0,2),strict=True):
        p=arm.pose.bones[str(name)]
        assert p.rotation_mode=='QUATERNION' and np.isfinite(seq).all()
        path=p.path_from_id('rotation_quaternion')
        for j,y in enumerate(seq.T):
            old=act.fcurves.find(path,index=j)
            # A sparse legacy Action inherits unkeyed values on switching.
            # Pin only those missing channels to their exact source defaults.
            if tag=='A':
                if old:continue
                fc=act.fcurves.new(path,index=j,action_group='R54B / Neutral')
                fc.keyframe_points.insert(1,p.rotation_quaternion[j])
                fc.update()
                continue
            if old:act.fcurves.remove(old)
            fc=act.fcurves.new(path,index=j,action_group='R54B / '+str(name))
            assert len(y)==cfg['frames']
            fc.keyframe_points.add(len(y))
            fc.keyframe_points.foreach_set('co',np.c_[np.arange(1,len(y)+1),y].astype('f').ravel())
            for pt in fc.keyframe_points:pt.interpolation='LINEAR'
            fc.update()
    print(tag,len(act.fcurves),round(time.monotonic()-start,2),flush=True)
arm.animation_data.action=b.data.actions['R5.4B • '+selected]
s.frame_set(1)
b.context.view_layer.update()
out.mkdir(parents=True)
for rel in deps:
    to=out/rel[2:]
    to.parent.mkdir(exist_ok=True,parents=True)
    shutil.copy2(src.parent/rel[2:],to)
assert all(f.driver.is_valid for f in mesh.data.shape_keys.animation_data.drivers)
b.ops.wm.save_as_mainfile(filepath=str(out/'Scene.blend'),relative_remap=False,compress=True)
print('Bake and save seconds',round(time.monotonic()-start,3),flush=True)
