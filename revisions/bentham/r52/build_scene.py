"""Install approved and refined actions in a copy, with no runtime scripts or extra IK constraints."""
from pathlib import Path
import sys,hashlib,json,shutil
import bpy as b
import numpy as np
home=Path(__file__).resolve().parent
def install(scene,cfg,base,tag,values):
    arm=scene.objects[cfg['rig']]
    if not values:
        return base
    act=base.copy()
    act.name='R5.2 • '+tag
    act.use_fake_user=True
    frames=np.arange(scene.frame_start,scene.frame_end+1,dtype=np.float32)
    for role,rows in values.items():
        bone=arm.pose.bones[cfg['roles'][role]]
        field='location' if role=='center' else 'rotation_quaternion'
        assert len(rows)==len(frames) and np.isfinite(rows).all()
        assert bone.rotation_mode=='QUATERNION'
        if field=='rotation_quaternion':
            assert np.max(abs(np.linalg.norm(rows,axis=1)-1))<1.e-5
            assert np.min((rows[1:]*rows[:-1]).sum(1))>=0.
        path=bone.path_from_id(field)
        for i,col in enumerate(rows.T):
            old=act.fcurves.find(path,index=i)
            if old:act.fcurves.remove(old)
            fc=act.fcurves.new(path,index=i,action_group=bone.name)
            points=fc.keyframe_points
            points.add(len(frames))
            points.foreach_set('co',np.c_[frames,col].astype('f').ravel())
            for point in points:point.interpolation='LINEAR'
            fc.update()
    return act

def build(source,destination,plans,choice,cfg):
    src=Path(b.data.filepath).resolve()
    assert hashlib.sha256(src.read_bytes()).hexdigest()==source['source']
    s=b.context.scene
    assert all(s[key]==val for key,val in cfg['baseline'].items())
    assert [s.frame_start,s.frame_end]==source['frame_range'] and s.render.fps==source['fps']
    assert not destination.exists() and not destination.is_relative_to(src.parent)
    assert not b.data.libraries
    arm=s.objects[cfg['rig']]
    saved=arm.animation_data.action
    saved.use_fake_user=True
    # Blender leaves the previous pose value behind for channels missing from an
    # action. Give the A copy the original constants for those channels only.
    neutral=saved.copy()
    neutral.name='R5.2 • A'
    neutral.use_fake_user=True
    actions={'A':neutral}
    for key in plans:
        with np.load(plans[key],allow_pickle=False) as data:
            for role in data:
                bone=arm.pose.bones[cfg['roles'][role]]
                field='location' if role=='center' else 'rotation_quaternion'
                path=bone.path_from_id(field)
                for j,val in enumerate(getattr(bone,field)):
                    if not neutral.fcurves.find(path,index=j):
                        fc=neutral.fcurves.new(path,index=j,action_group=bone.name)
                        fc.keyframe_points.insert(s.frame_start,val)
                        fc.update()
    for key in plans:
        with np.load(plans[key],allow_pickle=False) as data:
            actions[key]=install(s,cfg,neutral,key,dict(data)) if data.files else neutral.copy()
            actions[key].name="R5.2 • "+key
            actions[key].use_fake_user=True
    arm.animation_data.action=actions[choice]
    s.frame_set(s.frame_start)
    b.context.view_layer.update()
    print('Actions',[(tag,a.name) for tag,a in actions.items()])
    destination.mkdir(parents=True)
    for name in set(b.utils.blend_paths()):
        file=(src.parent/name[2:]).resolve()
        assert name.startswith('//') and file.is_relative_to(src.parent) and file.is_file()
        target=destination/file.relative_to(src.parent)
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(file,target)
    b.ops.wm.save_as_mainfile(filepath=str(destination/'Scene.blend'),relative_remap=False,compress=True)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    folder=Path(args[0]).resolve()
    choice=args[1] if len(args)>1 else 'D'
    plan=Path(args[2]) if len(args)>2 else home/'actions'
    paths={p.stem:p for p in sorted(plan.glob('*.npz')) if p.stem in ('B','C','D','Trial','Custom')}
    def load(name):return json.loads((home/'profiles'/(name+'.json')).read_text())
    build(load('bars'),folder,paths,choice,load('bentham'))
