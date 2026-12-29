"""Open Scene.blend then select in memory. Optional fifth argument saves a sibling."""
import sys,bpy as b
from pathlib import Path
def select(cu='CU2',surface='D',mode='visible_rotation',hands='clearance'):
    assert cu in ('CU0','CU1','CU2','CU3') and surface in tuple('ABCD')
    assert mode in ('visible_rotation','hidden_rotation') and hands in ('clearance','original')
    s=b.context.scene
    for obj,label in [(s.camera,cu+' Placement'),(s.camera.data,cu+' Optics'),(s.objects['Bentham_mesh'].data.shape_keys,surface+' Surface')]:
        obj.animation_data.action=b.data.actions['D2 • '+label]
    for k in s.objects["Bentham_mesh"].data.shape_keys.key_blocks:
        if k.name.startswith("D2 Seam"):k.mute=hands=="original"
    arm=s.objects['Bentham_arm']
    arm.animation_data.action=b.data.actions['D1 • H1' if hands=='original' else 'D2 • H1 Clearance']
    for i in range(4):
        o=s.objects['D2 • Porcelain CU'+str(i)]
        o.hide_render=o.hide_viewport=(mode!='hidden_rotation' or cu!='CU'+str(i))
    o=s.objects['D2 • Open']
    o.hide_render=o.hide_viewport=mode!='visible_rotation'
    s['D2 camera']=cu;s['D2 surface']=surface;s['D2 rotation']=mode;s['D2 H1']=hands
    s.frame_set(s.frame_current);b.context.view_layer.update()
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    select(*args[:4])
    if len(args)>4:
        dest=Path(b.data.filepath).with_name(args[4])
        assert not dest.exists() and dest.suffix=='.blend'
        b.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
