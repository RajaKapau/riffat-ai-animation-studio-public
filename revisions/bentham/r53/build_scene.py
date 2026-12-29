"""Blender 4.3.2. Copy R5.2 D and attach four baked Actions and three reversible cloth corrections."""
import bpy as b,sys,numpy as np,json,shutil,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
dst,*options=sys.argv[sys.argv.index('--')+1:]
out=Path(dst).resolve()
plans=Path(options[0]) if options else here/'plans'
selected=options[1] if len(options)>1 else 'D'
cfg=json.loads((here/'profiles/bentham.json').read_text())
s=b.context.scene
arm=s.objects[cfg['rig']]
o=s.objects[cfg['mesh']]
keys=o.data.shape_keys
src=Path(b.data.filepath).resolve()
assert b.app.version[:3]==(4,3,2) and hashlib.sha256(src.read_bytes()).hexdigest()==cfg['sha256']
assert not out.exists() and not out.is_relative_to(src.parent)
assert all(s[k]==v for k,v in cfg['baseline'].items())
base=arm.animation_data.action
assert base.name==cfg['action']
base.use_fake_user=True
def bind(driver,name,target,label):
    x=driver.variables.new()
    x.name=name
    x.type='SINGLE_PROP'
    prop=x.targets[0]
    prop.id_type=target.id_type
    prop.id=target
    prop.data_path='["'+label+'"]'
def curve(act,path,index,seq):
    old=act.fcurves.find(path,index=index)
    if old:act.fcurves.remove(old)
    track=act.fcurves.new(path,index=index,action_group='Secondary / '+path.split('"')[1])
    assert np.isfinite(seq).all()
    t=np.arange(s.frame_start,s.frame_end+1)
    assert len(seq)==len(t)
    track.keyframe_points.add(len(seq))
    track.keyframe_points.foreach_set('co',np.c_[t,seq].astype('f').ravel())
    for point in track.keyframe_points:point.interpolation='LINEAR'
    track.update()
layers=np.load(plans/'layers.npz')
coords=np.empty(len(o.data.vertices)*3,'f')
keys.reference_key.data.foreach_get('co',coords)
for name in layers:
    prop='R53_'+name
    arm[prop]=0.
    key=o.shape_key_add(name='R5.3 • '+name,from_mix=False)
    key.data.foreach_set('co',(coords+layers[name].astype('f').ravel()))
    dr=key.driver_add('value').driver
    bind(dr,'mix',arm,prop)
    bind(dr,'size',s,'bust_size')
    dr.expression='mix*max(0,1-abs(size-7))'
    assert dr.is_simple_expression
for label in cfg['axes']:
    prop='R53_'+label
    arm[prop]=0.
    path=keys.key_blocks['Bodice • '+label].path_from_id('value')
    fc=keys.animation_data.drivers.find(path)
    target=fc.driver.variables['u'].targets[0]
    target.id=arm
    target.data_path='["'+prop+'"]'
    assert fc.driver.is_simple_expression
for tag in 'ABCD':
    p=dict(np.load(plans/(tag+'.npz'),allow_pickle=False))
    act=base.copy()
    act.name='R5.3 • '+tag
    act.use_fake_user=True
    for name,seq in zip(p['names'],p['rot']):
        bone=arm.pose.bones[str(name)]
        path=bone.path_from_id('rotation_quaternion')
        assert bone.rotation_mode=='QUATERNION'
        for j,channel in enumerate(seq.T):
            if tag=='A' and act.fcurves.find(path,index=j):continue
            curve(act,path,j,channel)
    for name,channel in zip(cfg['axes'],p['bounce'].T):
        curve(act,'["R53_'+name+'"]',0,channel)
    for name,gain in zip(('tailor','seam','hem'),p['mix'],strict=True):
        curve(act,'["R53_'+name+'"]',0,np.full(len(p['bounce']),gain))
    if 'sleeve' in layers:curve(act,'["R53_sleeve"]',0,p['sleeve'])
    print(tag,len(act.fcurves),flush=True)
arm.animation_data.action=b.data.actions['R5.3 • '+selected]
s.frame_set(94)
b.context.view_layer.update()
print('F94',[(k.name,k.value) for k in list(keys.key_blocks)[-14:]],flush=True)
assert all(f.driver.is_valid for f in keys.animation_data.drivers)
s.frame_set(1)
out.mkdir(parents=True)
for rel in set(b.utils.blend_paths()):
    f=Path(b.path.abspath(rel)).resolve()
    assert rel.startswith('//') and f.is_file() and f.is_relative_to(src.parent)
    to=out/f.relative_to(src.parent)
    to.parent.mkdir(exist_ok=True,parents=True)
    shutil.copy2(f,to)
b.ops.wm.save_as_mainfile(filepath=str(out/'Scene.blend'),relative_remap=False,compress=True)
