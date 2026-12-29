"""Reopen, validate approved signatures, and track physical light proxies across the shot."""
from pathlib import Path
import bpy as b,numpy as np,sys,hashlib,json,csv
from mathutils import Vector
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from studio import profile
source,out,*short=sys.argv[sys.argv.index('--')+1:]
source,out=Path(source),Path(out)
out.mkdir(exist_ok=True)
cfg=profile('bentham')
s=b.context.scene
o=s.objects[cfg['mesh']]
arm=o.parent
keys=o.data.shape_keys.key_blocks
def read(n):return json.loads((source/(n+'.json')).read_text())
ref=read('ref')
meshes=read('mesh')
def grab(items,field,width,dtype='f'):
    arr=np.empty(len(items)*width,dtype)
    items.foreach_get(field,arr)
    return arr
def digest(*args):
    h=hashlib.sha256()
    for x in args:h.update(np.asarray(x,dtype='f').tobytes())
    return h.hexdigest()
def sha(b):return hashlib.sha256(b).hexdigest()
assert (s.frame_start,s.frame_end,s.render.fps,s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(1,575,30,1080,1920,100)
assert s.render.engine=='CYCLES' and s.cycles.samples==128
assert not b.data.libraries and not s.render.use_sequencer
assert list(o.data.materials.keys())==list(cfg['roles'])
assert len(keys)==89 and not keys['Tailoring • Support'].value
strip,=s.sequence_editor.sequences
assert strip.sound.filepath=='//waw 2.wav' and (strip.frame_start,strip.frame_final_end)==(1,576)
root=Path(b.data.filepath).parent
deps={}
for file in sorted(set(b.utils.blend_paths())):
    path=Path(b.path.abspath(file)).resolve()
    assert file.startswith('//') and path.is_relative_to(root) and path.is_file()
    deps[file]=sha(path.read_bytes())
expected=read('metrics')['source']['dependencies']
print('dependencies',len(deps),sorted(set(expected)-set(deps)),sorted(set(deps)-set(expected)),flush=True)
assert all(expected[k]==v for k,v in deps.items()) and set(expected)-set(deps)=={'//tex/T_BenthamDefault_Body01_B_AnisoMaskSP.png'}
assert all(min(i.size)>0 for i in b.data.images if i.source=='FILE')
mats=list(o.data.materials)
graphs=[m.node_tree for m in mats]+[s.world.node_tree,s.node_tree]
for tree in graphs:
    assert not tree.animation_data and all(n.type!='UNDEFINED' for n in tree.nodes)
    assert all(link.is_valid for link in tree.links)
for light in [a for a in s.objects if a.type=='LIGHT']:
    assert not light.animation_data and not light.data.animation_data
def snapshot():
    return digest(*[i for x in s.objects if x.type=='LIGHT'
                   for i in (x.matrix_world,x.data.energy,x.data.color,x.data.size,x.hide_render)],
                   s.view_settings.exposure,s.view_settings.gamma)
lamps=[a for a in s.objects if a.type=='LIGHT' and not a.hide_render]
name=s.world['studio_light']
assert len(lamps)==len(profile('lights')[name]['lights'])
key=next(a for a in lamps if a.name.startswith('Studio • Key'))
assert s['bust_size']==7 and s['bust_shape']==1 and s['Bounce']==4
assert keys['Atelier • Size 7'].value==1 and keys['Atelier • Size 6'].value==0
settings=profile('bars')
transform,look,exposure,saturation=profile('color')[settings['color']]
assert s.world['studio_version']=='R5.1C'
assert s.render.use_compositing and not s.cycles.use_denoising
assert abs(s.cycles.adaptive_threshold-.018)<1e-6
assert s.view_settings.view_transform==transform and s.view_settings.look==look
assert abs(s.view_settings.exposure-exposure)<1e-6
grade=s.node_tree.nodes['Studio grade']
assert abs(grade.inputs['Saturation'].default_value-saturation)<1e-6
assert grade.outputs[0].is_linked and grade.inputs['Image'].is_linked
for label,pos,col,power,width,height in profile('lights')[name]['lights']:
    lamp,=[lamp for lamp in lamps if lamp.name.startswith('Studio • '+label)]
    assert lamp.data.type=='AREA' and lamp.get('studio_lamp')
    assert np.allclose(lamp.data.color,col) and np.isclose(lamp.data.size,width*cfg['height'])
    assert np.isclose(lamp.data.energy,power*(cfg['height']/1.8)**2*cfg['power']*cfg['profiles'][name])
    if height!=width:assert np.isclose(lamp.data.size_y,height*cfg['height'])
direction=(key.location-Vector(cfg['focus'])).normalized()
for material in mats:
    role=cfg['roles'][material.name]
    if role=='keep':continue
    nodes=material.node_tree.nodes
    assert any(n.type=='BSDF_PRINCIPLED' and n.label=='Surface • '+role for n in nodes)
    if role not in ('pupil','cornea'):
        assert np.allclose([c.default_value for c in nodes['SP Direction'].inputs[:3]],direction)
fixed=snapshot()
tri=grab(o.data.polygons,'vertices',3,'i').reshape(-1,3)
ids=grab(o.data.polygons,'material_index',1,'i')
roles=np.array([cfg['roles'][m.name] for m in mats])[ids]
masks={r:np.unique(tri[roles==r]) for r in ('face','hair','fabric','cloth','metal','skin')}
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-7)
def run(f):
    s.frame_set(f)
    obj=o.evaluated_get(b.context.evaluated_depsgraph_get())
    co=grab(obj.data.vertices,'co',3).reshape(-1,3)
    assert digest(co,obj.matrix_world)==meshes[f'{f}.7'],f
    assert digest(grab(arm.pose.bones,'matrix',16))==ref[str(f)]['bones'],f
    assert digest(s.camera.matrix_world,s.camera.data.lens)==ref[str(f)]['camera'],f
    assert digest(grab(keys,'value',1)[:87])==ref[str(f)]['expressions'],f
    assert snapshot()==fixed and s['bust_size']==7 and s['Bounce']==4
    norm=grab(obj.data.vertices,'normal',3).reshape(-1,3)
    assert np.isfinite(norm).all()
    local=obj.matrix_world.inverted()
    lamp=np.array(local@key.matrix_world.translation)
    eye=np.array(local@s.camera.matrix_world.translation)
    row=dict(frame=f)
    for role,idx in masks.items():
        x=co[idx]
        n=norm[idx]
        l=lamp-x
        v=unit(eye-x)
        facing=np.maximum(0,(n*v).sum(1))
        nh=np.clip((n*unit(v+unit(l))).sum(1),0,1)
        direct=np.maximum(0,(n*unit(l)).sum(1))/np.maximum((l*l).sum(1),.0001)
        row[role+'_key']=round(float(np.average(direct,weights=facing+.00001)),7)
        row[role+'_shine']=round(float(np.average(nh**38,weights=facing+.00001)),7)
    return row
frames=[1,15,61,94,210,325,453,575] if short else range(1,576)
rows=[run(i) for i in frames]
assert rows[0]==run(1)
with (out/'temporal.csv').open('w',newline='') as file:
    w=csv.DictWriter(file,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
# Direct independent measurement of the known stressed edge on the final posed mesh.
s.frame_set(94)
def edge(k):
    s['bust_size']=k
    s.update_tag()
    b.context.view_layer.update()
    obj=o.evaluated_get(b.context.evaluated_depsgraph_get())
    v=grab(obj.data.vertices,'co',3).reshape(-1,3)
    assert digest(v,obj.matrix_world)==meshes[f'94.{k}']
    return float(np.linalg.norm(v[18007]-v[18008]))
lo,hi=edge(5),edge(7)
assert abs(hi/lo-1-read('stress')['94']['7']['peak'])<1e-6
summary=dict(profile=name,frames=len(rows),lamp_hash=fixed,exposure=s.view_settings.exposure,
             transform=s.view_settings.view_transform,look=s.view_settings.look,
             assets=len(deps),bones=len(arm.pose.bones),keys=len(keys),f94=[lo,hi,hi/lo-1],
             peak_changes={})
for k in list(rows[0])[1:]:
    diff=np.abs(np.diff([r[k] for r in rows]))
    i=int(diff.argmax())
    summary['peak_changes'][k]=[rows[i+1]['frame'],float(diff[i])]
(out/'verification.json').write_text(json.dumps(summary,indent=2)+'\n')
print('Verified',name,len(rows))
