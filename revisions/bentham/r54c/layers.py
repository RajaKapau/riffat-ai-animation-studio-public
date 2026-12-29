"""Native corrective Actions on the original Key datablock. No handlers."""
from pathlib import Path
import sys,json,time,hashlib,bpy as b,numpy as np
root=Path(__file__).resolve().parent
mesh=b.data.objects['Bentham_mesh']
arm=b.data.objects['Bentham_arm']
s=b.context.scene
keys=mesh.data.shape_keys
def curve(action,path,j,v):
    fc=action.fcurves.new(path,index=j)
    fc.keyframe_points.add(len(v))
    fc.keyframe_points.foreach_set('co',np.c_[np.arange(len(v))+1,v].astype('f').ravel())
    for pt in fc.keyframe_points:pt.interpolation='LINEAR'
    fc.update()
    return fc
def choose(t):
    keys.animation_data.action=b.data.actions['C1 • '+t]
    arm.animation_data.action=b.data.actions['R5.4B.2 • D']
    s.frame_set(s.frame_current)
def build(w):
    assert hashlib.sha256(Path(b.data.filepath).read_bytes()).hexdigest()=='4db48387677ab0fe7980af6c45f8f2829bc8a99a0f99e4047788c8586d3b85d2'
    assert arm.animation_data.action.name=='R5.4B.2 • D' and b.app.version==(4,3,2)
    s.frame_set(1)
    q=dict(np.load(w/'bake.npz'))
    old=keys.animation_data.action;old.use_fake_user=True
    base=np.empty(3*len(mesh.data.vertices),dtype='f')
    keys.key_blocks[0].data.foreach_get('co',base)
    paths=[]
    for j,mode in enumerate(q['basis']):
        key=mesh.shape_key_add(name=f'Layer {j:02}',from_mix=False)
        key.slider_min=-1.1;key.slider_max=1.1
        x=base.copy().reshape(-1,3)
        x[q['ids']]+=mode
        key.data.foreach_set('co',x.ravel())
        paths.append(key.path_from_id('value'))
    for i,t in enumerate('ABCD'):
        act=old.copy();act.name='C1 • '+t;act.use_fake_user=True
        for j,path in enumerate(paths):
            curve(act,path,0,q['weights'][i-1,:,j] if i else [0.])
    choose('D')
    assert len(keys.key_blocks)==159+len(paths)
if __name__=='__main__':
    w=Path(sys.argv[-1]);build(w)
    b.ops.wm.save_as_mainfile(filepath=str(w/'corrected.blend'),relative_remap=False,compress=True)
