"""Verify a freshly extracted C.2 or D archive on Blender 4.3.2."""
import bpy as b,sys,hashlib,numpy as np,json
from pathlib import Path
s=b.context.scene;root=Path(b.data.filepath).resolve().parent
files=json.loads((root/'manifest.json').read_text())
assert b.app.version==(4,3,2)
assert (s.frame_start,s.frame_end,s.render.fps,s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(1,575,30,1080,1920,100)
assert s.render.engine=='CYCLES' and s.cycles.samples==128 and s.world['studio_light']=='L02'
assert (s['bust_size'],s['bust_shape'],s['Bounce'])==(7,1,4)
assert s.view_settings.view_transform=='AgX' and s.view_settings.look=='AgX - High Contrast'
assert not b.data.libraries and not s.camera.parent and not s.camera.constraints
deps=set(b.utils.blend_paths())
assert len(deps)==28 and all(p.startswith('//') for p in deps)
for p in list(deps)+['//Scene.blend']:
    item=files[p[2:]];f=Path(b.path.abspath(p)).resolve()
    assert f.is_relative_to(root) and f.stat().st_size==item['bytes']
    with f.open('rb')as stream:assert hashlib.file_digest(stream,'sha256').hexdigest()==item['sha256']
assert all(min(im.size)>0 for im in b.data.images if im.source=='FILE')
sound,=s.sequence_editor.sequences
assert sound.sound.filepath=='//waw 2.wav' and sound.frame_start==1 and sound.frame_final_end==576
mesh=s.objects['Bentham_mesh']
assert mesh.data.shape_keys.animation_data.action.name=='C.2 • Local clearance'
q=np.load(root/'evidence.npz')
for f,cam,digest in zip(q['frames'],q['cams'],q['hashes']):
    s.frame_set(int(f));dg=b.context.evaluated_depsgraph_get()
    m=mesh.evaluated_get(dg);x=np.empty((len(m.data.vertices),3),'f')
    m.data.vertices.foreach_get('co',x.ravel());mat=np.array(m.matrix_world,dtype='f')
    assert hashlib.sha256((x@mat[:3,:3].T+mat[:3,3]).tobytes()).hexdigest()==digest,f
    c=s.camera.evaluated_get(dg)
    C=np.array(c.matrix_world)
    assert np.max(abs(np.r_[C[:3,3],C[:3,:3].T.ravel(),c.data.lens/36,c.data.shift_x,c.data.shift_y]-cam))<1e-5
print('Verified dependencies',len(deps),'and poses',len(q['frames']),flush=True)
