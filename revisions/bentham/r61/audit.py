"""Full native regression against frozen E1 geometry and approved E2 inputs, no solve."""
import bpy as b, numpy as np, sys, hashlib, json
from pathlib import Path
h,d,w,y=map(Path,sys.argv[-4:])
here=Path(__file__).parent
sys.path.insert(0,str(here.parent/'r54d3'))
from actor import mesh_at,s,actor
root=Path(b.data.filepath).parent
def read(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
q=read(here.parent/'r54e2/evidence/technical.json')
assert b.app.version==(4,3,2) and (s['E2'],s['D41'],s['D4'],s['Vertical Bounce'],s['Bounce'])==('V3','G30','G',3,4)
assert (s['bust_size'],s['bust_shape'],s['D2 camera'],s['D2 H1'])==(7,1,'CU2','clearance')
assert (s.render.fps,s.render.fps_base,s.frame_start,s.frame_end,s.render.resolution_percentage)==(30,1,1,575,100)
assert (s.render.resolution_x,s.render.resolution_y)==(1080,1920)
assert s.render.film_transparent and s.render.engine=='CYCLES' and not s.render.use_sequencer
assert all(getattr(s.cycles,k)==v for k,v in read(here/'PRODUCTION_CONFIG.json')['paths'].items())
assert s.use_nodes and s.render.use_compositing and s.view_layers[0].use_pass_combined
links=[(n.from_node.type,n.to_node.type) for n in s.node_tree.links]
assert set(links)=={('R_LAYERS','GLARE'),('GLARE','HUE_SAT'),('HUE_SAT','COMPOSITE')}
assert not s.rigidbody_world.enabled and not b.data.cache_files and not b.data.libraries
assert all(m.type=='ARMATURE' and m.show_render==m.show_viewport for o in s.objects for m in o.modifiers)
assert not any(i.packed_file for i in [*b.data.images,*b.data.sounds])
paths=b.utils.blend_paths()
assert len(set(paths))==28 and all(p.startswith('//') and (root/p[2:]).resolve().is_relative_to(root) and (root/p[2:]).is_file() for p in paths)
assert len(b.data.images)==27
for i in b.data.images:
    p=root/i.filepath[2:];rec=q['textures'][p.name]
    assert rec['sha256']==digest(p) and i.colorspace_settings.name==rec['space'] and list(i.size)==rec['size']
wav=root/'waw 2.wav'
assert digest(wav)=='5543d76f976edfc8ba7c70b7f8eff56fb305379c278975f9e4fe592da840207b'
strip,=[n for n in s.sequence_editor.sequences_all if n.type=='SOUND']
assert strip.sound.filepath=='//waw 2.wav' and (strip.frame_start,strip.frame_final_duration,strip.frame_offset_start,strip.mute,strip.volume)==(1,575,0,False,1)
assert s.world['studio_light']=='L02' and s.view_settings.look=='AgX - High Contrast' and abs(s.view_settings.exposure-.18)<1e-5
preset=read(y/'extracted/profiles.json')['V3']
for k,r in q['lighting'].items():
    o=s.objects[k]
    assert abs(o.data.energy-r[1]*preset['lighting'][k.split()[-1]])<.001 and list(o.location)==r[3]
mats={m.name:len(m.node_tree.nodes) for m in actor.data.materials if m.use_nodes}
assert len(mats)==15 and all(mats[k]>=v for k,v in q['materials'].items())
curves=0
for a in b.data.actions:
    for fc in a.fcurves:
        x=np.empty(len(fc.keyframe_points)*2,'f')
        fc.keyframe_points.foreach_get('co',x)
        assert np.isfinite(x).all(),a.name
        curves+=1
keys=0
for k in b.data.shape_keys:
    for key in k.key_blocks:
        xyz=np.empty(len(key.data)*3,'f')
        key.data.foreach_get('co',xyz)
        assert np.isfinite(xyz).all()
        keys+=1
active={};legacy=[]
for owner in [*s.objects,*b.data.cameras,*b.data.shape_keys,s.world.node_tree]:
    a=owner.animation_data and owner.animation_data.action
    if a:
        active[owner.bl_rna.identifier+' '+owner.name]=a.name
        for fc in a.fcurves:
            try:owner.path_resolve(fc.data_path)
            except ValueError:legacy.append((owner.name,fc.data_path))
assert len(legacy)==11 and all(path.startswith(('mmd_camera.', 'mmd_root.')) or path.endswith('.mmd_ik_toggle') for _,path in legacy)
assert all(fc.driver.is_valid for fc in actor.data.shape_keys.animation_data.drivers)
print("LEGACY",len(legacy),legacy[:15],flush=True)
assert actor.data.shape_keys.animation_data.action.name=='D4.1 G30'
assert s.objects['Bentham_arm'].animation_data.action.name.startswith('D3A B ')
assert s.camera.animation_data.action.name=='D2 • CU2 Placement'
assert s.camera.data.animation_data.action.name=='D2 • CU2 Optics'
base=np.load(w/'G30.npy','r')
cams=np.load(d/'Release-native.npz')['cams']
colors=np.loadtxt(y/'extracted/reflection.csv',delimiter=',')
n=next(n for n in s.world.node_tree.nodes if n.label=='E2 • Porcelain MG-B')
errs=[]
for f in range(1,576):
    v,c=mesh_at(f)
    col=np.array([n.inputs[j].default_value[:3] for j in (1,2)]).ravel()
    errs.append([abs(v-base[f-1]).max(),abs(c-cams[f-1]).max(),abs(col-colors[f-1]*.54).max()])
    if f%100==0:print(f,np.max(errs,0),flush=True)
e=np.max(errs,0)
assert e[0]<1e-5 and e[1]==0 and e[2]<1e-6,e
arm=np.load(w/'audit-G30.npz')['arm'][:,3]
assert (np.flatnonzero(arm>0)+1).tolist()==q['visible_arm']
result=dict(legacy=legacy,frames=len(errs),vertices=base.shape[1],mesh_m=e[0],camera=e[1],reflection=e[2],materials=mats,
    textures=27,external_files=28,packed=0,actions=len(b.data.actions),curves=curves,shape_keys=keys,
    active=active,compositor=links,visible_arm=q['visible_arm'],arm_peak_cm2=float(arm.max()),strain=q['strain'][3])
(root.parent/'native.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print('PASS',e)
