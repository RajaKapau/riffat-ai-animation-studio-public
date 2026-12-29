"""Headless test from an extracted bundle, checking toggles and evaluated coordinates."""
from pathlib import Path
import sys,bpy as b,numpy as np,json
w=Path(sys.argv[-1]);root=Path(b.data.filepath).parent
sys.path.insert(0,str(root))
from select_d2 import select
s=b.context.scene
paths=[Path(p).resolve() for p in b.utils.blend_paths(absolute=True) if p]
print('DEPS',len(paths),[str(p) for p in paths if not p.is_file() or not p.is_relative_to(root)],flush=True)
assert paths and all(p.is_file() and p.is_relative_to(root) for p in paths)
assert b.app.version==(4,3,2) and (s.frame_start,s.frame_end,s.render.fps)==(1,575,30)
assert (s['D2 camera'],s['D2 surface'],s['D2 rotation'],s['D2 H1'])==('CU2','D','visible_rotation','clearance')
print('COLOR',s.view_settings.view_transform,s.view_settings.look,s.render.engine,s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage,flush=True)
q=np.load(w/'camera.npz')['cam'];m=s.objects['Bentham_mesh']
results={}
for i,tag in enumerate('ABCD'):
    X=np.load(w/(tag+'.npy'),'r');errs=[];dc=[]
    for mode in ('visible_rotation','hidden_rotation'):
        select('CU'+str(i),tag,mode,'original')
        assert sum(not o.hide_render for o in s.objects if o.name.startswith('D2 •'))==1
        for f in [1,16,71,110,197,240,324,327,463,525,575]:
            s.frame_set(f);dg=b.context.evaluated_depsgraph_get()
            mesh=m.evaluated_get(dg);xyz=np.empty(X.shape[1:],'f')
            mesh.data.vertices.foreach_get('co',xyz.ravel());R=np.array(mesh.matrix_world)
            errs.append(np.max(abs(xyz@R[:3,:3].T+R[:3,3]-X[f-1])))
            cam=s.camera.evaluated_get(dg);C=np.array(cam.matrix_world)
            dc.append(np.max(abs(np.r_[C[:3,3],C[:3,:3].T.ravel(),cam.data.lens/36,cam.data.shift_x,cam.data.shift_y]-q[i,f-1])))
    results[tag]=[max(errs),max(dc)]
    print(tag,results[tag],flush=True)
select()
z=np.load(w/'Release.npy','r')
for f in [1,65,197,240,327,463,575]:
    s.frame_set(f);mesh=m.evaluated_get(b.context.evaluated_depsgraph_get())
    mesh.data.vertices.foreach_get('co',xyz.ravel());R=np.array(mesh.matrix_world)
    assert abs(xyz@R[:3,:3].T+R[:3,3]-z[f-1]).max()<1e-5
assert np.max(list(results.values()))<1e-5
(w/'qc/reopen.json').write_text(json.dumps(dict(deps=len(paths),errors=results)))
print('REOPEN OK')
