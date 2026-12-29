"""Snapshot the evaluated R4 motion and mesh. Run independently on each saved blend."""
import bpy as b, numpy as np, sys, json, hashlib
from pathlib import Path
profile,output=sys.argv[sys.argv.index('--')+1:]
p=json.loads(Path(profile).read_text())
s=b.context.scene
o=s.objects[p['mesh']]
arm=s.objects[p['rig']]
assert s['Bounce']==4 and o.data.shape_keys.key_blocks['Tailoring • Support'].value==0
assert (s.frame_start,s.frame_end,s.render.fps,s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(1,575,30,1080,1920,100)
assert s.render.engine=='CYCLES' and s.cycles.samples==96
assert not b.data.libraries
def sha(data):
    return hashlib.sha256(data).hexdigest()
paths=set(b.utils.blend_paths())
for path in paths:
    assert path.startswith('//') and Path(b.path.abspath(path)).is_file(),path
for img in b.data.images:
    if img.source=='FILE':assert img.size[0]>0,img.name
assert list(o.data.materials.keys())==list(p['materials'])
def capture(items,field,size,dtype='f'):
    a=np.empty(size*len(items),dtype)
    items.foreach_get(field,a)
    return a
base=dict(camera=s.camera.name,lights=sorted((x.name,x.hide_render,x.data.energy,list(x.data.color)) for x in s.objects if x.type=='LIGHT'),
          slots=list(o.data.materials.keys()),keys=list(o.data.shape_keys.key_blocks.keys()),bones=list(arm.data.bones.keys()),
          audio=[(x.frame_start,x.frame_final_end,x.sound.filepath,sha(Path(b.path.abspath(x.sound.filepath)).read_bytes())) for x in s.sequence_editor.sequences],
          triangles=sha(capture(o.data.loops,'vertex_index',1,'i')),indices=sha(capture(o.data.polygons,'material_index',1,'i')),
          UV=sha(capture(o.data.uv_layers.active.data,'uv',2)),mesh=sha(capture(o.data.vertices,'co',3)),
          actions=sorted((a.name,len(a.fcurves),list(a.frame_range)) for a in b.data.actions),
          constraints=[(pb.name,c.name,c.type,c.mute) for pb in arm.pose.bones for c in pb.constraints])
hashes={n:hashlib.sha256() for n in ['geometry','bones','camera','expressions']}
for f in range(1,576):
    s.frame_set(f)
    deps=b.context.evaluated_depsgraph_get()
    e=o.evaluated_get(deps)
    hashes['geometry'].update(capture(e.data.vertices,'co',3))
    hashes['geometry'].update(np.asarray(e.matrix_world,dtype='f'))
    hashes['bones'].update(capture(arm.pose.bones,'matrix',16))
    hashes['camera'].update(np.asarray(s.camera.matrix_world,dtype='f'))
    hashes['camera'].update(np.asarray([s.camera.data.lens],dtype='f'))
    hashes['expressions'].update(capture(o.data.shape_keys.key_blocks,'value',1))
base.update({k+'_575':v.hexdigest() for k,v in hashes.items()})
print('SAMPLE',len(paths),len(o.data.vertices),len(arm.pose.bones),len(o.data.shape_keys.key_blocks))
print('FINGERPRINTS',[(k,v) for k,v in base.items() if k.endswith('_575')])
Path(output).write_text(json.dumps(base,ensure_ascii=False,sort_keys=True))
