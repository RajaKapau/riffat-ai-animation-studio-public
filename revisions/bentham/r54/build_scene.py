"""Bake private NPZ tracks in a new copy of the approved file. No live Python needed."""
from pathlib import Path
import hashlib, json, sys
import bpy as b
import numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from switch_camera import select
tracks,dst,label=sys.argv[sys.argv.index('--')+1:]
source=Path(b.data.filepath).resolve()
assert hashlib.sha256(source.read_bytes()).hexdigest()==json.loads((root/'profiles/bentham.json').read_text())['sha256']
dst=Path(dst).resolve()
assert not dst.exists() and dst.parent!=source.parent
assert all((dst.parent/rel[2:]).is_file() for rel in b.utils.blend_paths())
t=np.load(tracks,allow_pickle=False)
plan=json.loads((root/'profiles/bars.json').read_text())
s=b.context.scene
s.frame_set(1)
cam=s.camera
assert cam.parent is None and not cam.constraints and cam.data.dof.focus_object is None
assert cam.data.animation_data is None and not cam.data.dof.use_dof
cam.animation_data.action.use_fake_user=True
s['A focus']=cam.data.dof.focus_distance
s['A aperture']=cam.data.dof.aperture_fstop
s['Edit A']='1/Amethyst'
s['Edit B']='1/Refined'
for k in 'BCDE':
    cuts=list(t[k+'_cuts'])
    if k in plan['tracks']:
        s['Edit '+k]='|'.join(f'{f}/{shot[0]}' for f,shot in zip([1]+cuts,plan['tracks'][k]))
    for name,kind,props in [('Motion','OBJECT',{'location':'loc','rotation_quaternion':'quat'}),
                            ('Lens','CAMERA',{'lens':'lens','dof.focus_distance':'focus','dof.aperture_fstop':'stops'})]:
        action=b.data.actions.new('R54 '+name+' '+k)
        action.id_root=kind
        action.use_fake_user=True
        for path,key in props.items():
            values=t[k+'_'+key].reshape(s.frame_end,-1)
            assert np.isfinite(values).all()
            for idx,col in enumerate(values.T):
                fc=action.fcurves.new(data_path=path,index=idx)
                p=fc.keyframe_points
                p.add(len(col))
                p.foreach_set('co',np.c_[np.arange(1,len(col)+1),col].astype('f').ravel())
                for i,point in enumerate(p):
                    point.interpolation='CONSTANT' if i+2 in cuts else 'LINEAR'
                fc.update()
select(s,label)
text=b.data.texts.new('Switch camera.py')
text.write((root/'switch_camera.py').read_text())
for a in b.context.screen.areas:
    if a.type=='VIEW_3D':
        a.spaces.active.region_3d.view_perspective='CAMERA'
        a.spaces.active.overlay.show_overlays=False
        a.spaces.active.shading.type='SOLID'
        a.spaces.active.shading.color_type='TEXTURE'
s.render.filepath='//renders/Bars_'
b.ops.wm.save_as_mainfile(filepath=str(dst),relative_remap=False,compress=True)
