"""Reopen the unpacked scene. Compare with original full-frame mesh digests."""
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import *
data=src.parent/'evidence'
expected=json.loads((data/'basis.json').read_text())
assert snapshot==expected['static']
assert arm.animation_data.action.name=='R5.4B.2 • D'
assert len(b.data.actions['R5.4B.2 • A'].fcurves)==len(b.data.actions['R5.4B.2 • D'].fcurves)
report=dict(Blender=b.app.version_string,default=arm.animation_data.action.name,static_match=True,
            shape_keys=len(keys),bones=len(arm.pose.bones),files=len(deps),actions={})
def sample(frame,sub=0.):
    s.frame_set(int(frame),subframe=sub)
    ev=mesh.evaluated_get(b.context.evaluated_depsgraph_get())
    V=read(ev.data.vertices,'co',3)
    assert np.isfinite(V).all() and all(fc.driver.is_valid for fc in me.shape_keys.animation_data.drivers)
    return fingerprint(V,np.asarray(ev.matrix_world,dtype='f'))
for tag in 'DBCA':
    act=b.data.actions['R5.4B.2 • '+tag]
    arm.animation_data.action=act
    before=time.monotonic()
    frames=range(1,576)
    if cache and cache[0]=='sample' and tag!='D':
        frames=sorted(set(range(1,576,19))|{69,87,94,95,119,161,203,324,341,457,575})
    for i in frames:
        h=expected[tag][i-1]
        s.frame_set(i)
        _,actual,other=surface()
        assert other==expected["carriers"][i-1]
        assert h==actual,(tag,i,h,actual)
    assert i==cfg['frames']
    for i in [575,69,1,94,324,457,21,94]:
        assert sample(i)==expected[tag][i-1]
    for i in [20,64,93,189,325,457]:
        a=sample(i,.5)
        sample(1)
        assert sample(i,.5)==a
    report['actions'][tag]=dict(matches=len(frames),seek=8,subframe_repeats=6,curves=len(act.fcurves),
                                action_sha=action(act),seconds=round(time.monotonic()-before,3))
    print(tag,report['actions'][tag],flush=True)
Path(target).write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
