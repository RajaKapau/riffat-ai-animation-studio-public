import bpy as b,numpy as np,json,sys
from mathutils import Matrix
from pathlib import Path
w=Path(sys.argv[-1]);s=b.context.scene;arm=s.objects['Bentham_arm'];obj=s.objects['Bentham_mesh']
assert s.view_settings.view_transform=='AgX' and s.view_settings.look=='AgX - High Contrast'
assert s.world.get('studio_light')=='L02' and s.render.resolution_percentage==100 and s.cycles.samples==128
assert (s.render.resolution_x,s.render.resolution_y,s.render.fps,s.frame_start,s.frame_end)==(1080,1920,30,1,575)
audio,=s.sequence_editor.sequences
assert (audio.sound.filepath,audio.frame_start)==('//waw 2.wav',1)
paths=b.utils.blend_paths(absolute=True)
assert all(Path(p).is_file() for p in paths if p)
assert arm.animation_data.action.name=='D1 • H1'
fit=np.load(w/'fit.npz');stats={'files':len(set(paths)),'version':b.app.version_string}
for tag in ['H1','H2']:
 arm.animation_data.action=b.data.actions['D1 • '+tag]
 X=np.load(w/(tag+'.npy'),'r');errs=[];camera=[]
 for f in [1,16,55,71,93,110,194,208,240,331,349,385,453,500,575,16]:
    s.frame_set(f);dg=b.context.evaluated_depsgraph_get();m=obj.evaluated_get(dg)
    x=np.empty(X.shape[1:],'f');m.data.vertices.foreach_get('co',x.ravel())
    M=np.asarray(m.matrix_world);errs.append(abs(x@M[:3,:3].T+M[:3,3]-X[f-1]).max())
    rot=Matrix(fit['cam'][f-1,3:12].reshape(3,3).T).to_quaternion().to_matrix()
    camera.append(abs(np.asarray(s.camera.matrix_world)[:3,:3]-np.asarray(rot)).max())
 print(tag,errs,camera,flush=True)
 assert max(errs)<1e-5 and max(camera)<1e-5
 stats[tag]=dict(samples=len(errs),mesh_error_m=max(errs),rotation_error=max(camera))
print(stats,flush=True)
(w/'reopen.json').write_text(json.dumps(stats,indent=1))
