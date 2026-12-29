import bpy, numpy as np, json, sys
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
p=Path(sys.argv[-2]); source=Path(sys.argv[-1])
def grab(fn, cam=False):
    bpy.ops.wm.open_mainfile(filepath=str(fn),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    o=s.objects.get('Kirana.Skin'); assert o and s.camera
    v=[]; margins=[]; minz=[]
    for frame in range(1,121):
        s.frame_set(frame); dg=bpy.context.evaluated_depsgraph_get()
        mesh=o.evaluated_get(dg); points=[mesh.matrix_world@q.co for q in mesh.data.vertices]
        v.append([tuple(q) for q in points]); minz.append(min(q.z for q in points))
        if cam:
            c=s.camera.evaluated_get(dg)
            r=[world_to_camera_view(s,c,q) for q in points]
            margins.append(min(min(q.x,1-q.x,q.y,1-q.y) for q in r))
    return np.array(v),margins,minz
a,_,_=grab(source); b,m,z=grab(p/'Pulse.blend',True)
assert a.shape==b.shape and np.isfinite(b).all()
info=dict(frames=len(b),vertices=b.shape[1],max_vertex_delta_m=float(np.max(np.linalg.norm(a-b,axis=2))),min_camera_margin=float(min(m)),worst_camera_frame=m.index(min(m))+1,min_ground_z_m=float(min(z)))
assert info['max_vertex_delta_m']<1e-5 and info['min_camera_margin']>=.05 and info['min_ground_z_m']>=-1e-5
(p/'atlas_geometry.json').write_text(json.dumps(info,indent=2))
print(info)
