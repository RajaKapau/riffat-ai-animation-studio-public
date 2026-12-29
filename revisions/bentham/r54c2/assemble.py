"""Bake independent shape-key Action over the selected C.1 shot data. Blender 4.3.2."""
from pathlib import Path
import bpy as b,numpy as np,sys,json
w=Path(sys.argv[-1])
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r54c1'))
import build
s=b.context.scene
assert b.app.version==(4,3,2)
build.direct(w,'BC',True)
s['Camera convention']='Owner -30 reflected around the frontal plane, +10 elevation'
s['C.2']='BC corrected | provisional local collision layer'
s['C.1 approval']='CU-B approved, NC-C opposite requested, collision D not final'
mesh=s.objects['Bentham_mesh'];keys=mesh.data.shape_keys
original=keys.animation_data.action
original.use_fake_user=True
act=original.copy();act.name='C.2 • Local clearance';keys.animation_data.action=act
base=np.empty(len(mesh.data.vertices)*3,'f');keys.key_blocks[0].data.foreach_get('co',base)
def add(group,prefix,source):
    q=np.load(w/source)
    for k,(mode,values) in enumerate(zip(q[prefix+'basis'],q[prefix+'weights'].T)):
        key=mesh.shape_key_add(name=f'C2x {group} {k:02}',from_mix=False)
        key.slider_min=-1.1;key.slider_max=1.1
        x=base.copy().reshape(-1,3);x[q[prefix+'ids']]+=mode
        key.data.foreach_set('co',x.ravel())
        build.setcurve(act,key.path_from_id('value'),0,values)
add('Hem','','patch.npz')
add('Right','225','clearance.npz')
add('Left','162','clearance.npz')
s.frame_set(1);b.context.view_layer.update()
actions={k:v.animation_data.action.name for k,v in dict(rig=s.objects['Bentham_arm'],camera=s.camera,lens=s.camera.data,Key=keys).items()}
actions['prior_Key']=original.name
(w/'actions.json').write_text(json.dumps(actions,ensure_ascii=False,indent=1))
print(actions,flush=True)
assert not (w/'src/C2.blend').exists()
b.ops.wm.save_as_mainfile(filepath=str(w/'src/C2.blend'),compress=True,relative_remap=False)
