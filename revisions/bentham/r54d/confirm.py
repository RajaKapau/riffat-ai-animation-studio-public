"""Native Blender verification of final camera, surface and graphics transforms. Read only."""
from pathlib import Path
import bpy as b,numpy as np,json,sys,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from motif import layout
w=Path(sys.argv[-1]);s=b.context.scene
X=np.load(w/'after.npy','r');cams=np.load(w/'after-pose.npz')['cams']
assert s['R5.4D review'].startswith('B ')
obs=s.objects['Bentham_mesh']
assert s.objects['C.1 • Portrait Cards'].hide_render
assert s.camera.animation_data.action.name=='C.1 • Portrait Placement'
assert list(s['R5.4D accents'])==[77,194,334,453]
err=[];peak=[];matches=0
for i,a in enumerate(cams):
    s.frame_set(i+1);dg=b.context.evaluated_depsgraph_get()
    m=obs.evaluated_get(dg)
    xyz=np.empty(X.shape[1:],'f');m.data.vertices.foreach_get('co',xyz.ravel())
    M=np.array(m.matrix_world,dtype='f')
    v=xyz@M[:3,:3].T+M[:3,3]
    matches+=int(np.array_equal(v,X[i]))
    err.append(float(abs(v-X[i]).max()))
    C=s.camera.evaluated_get(dg);mat=np.array(C.matrix_world)
    assert np.max(abs(np.r_[mat[:3,3],mat[:3,:3].T.ravel(),C.data.lens/36,C.data.shift_x,C.data.shift_y]-a))<1e-5
    inv=np.linalg.inv(mat)
    for name,shape,k,z,x,y,r,angle,spin in layout(i+1):
        graphic=s.objects['D • '+name].evaluated_get(dg)
        assert not graphic.hide_render and not graphic.visible_shadow and not graphic.visible_diffuse
        local=inv@np.array(graphic.matrix_world)
        xy=local[:2,3]*a[12]/(-local[2,3])-a[13:]
        peak.append(float(max(abs(xy-[x,y]))))
    if i%100==0:print('checked',i+1,max(err),max(peak),flush=True)
report=dict(mesh_matches=matches,peak_surface_error_m=max(err),graphics_origins=len(peak),max_projection_error=max(peak),actual_motion=s.objects['Bentham_arm'].animation_data.action.name,graphics_action=s.objects['D • Pendant0'].animation_data.action.name)
print(report,flush=True)
(w/'qc/final-native.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
assert max(err)<.000001 and max(peak)<1.e-5
