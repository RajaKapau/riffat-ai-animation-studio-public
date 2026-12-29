"""Blender 4.3.2. Audit a delivered scene on disk and test native action switching."""
from pathlib import Path
import sys,hashlib,json
import bpy as b
import numpy as np
root=Path(__file__).resolve().parent
cfg=json.loads((root/'profiles/bentham.json').read_text())
sys.path.insert(0,str(root))
from switch_camera import select

target,*cache=sys.argv[sys.argv.index('--')+1:]
s=b.context.scene
arm=s.objects['Bentham_arm']
mesh=s.objects[cfg['mesh']]
keys=mesh.data.shape_keys.key_blocks
src=Path(b.data.filepath).resolve()
is_source=hashlib.sha256(src.read_bytes()).hexdigest()==cfg['sha256']
assert b.app.version[:3]==(4,3,2)
assert s.world.get('studio_light')=='L02'
assert all(s[k]==v for k,v in dict(bust_size=7,bust_shape=1,Bounce=4).items())
assert keys['Atelier • Size 7'].value==1 and keys['Tailoring • Support'].value==0
assert s.render.engine=='CYCLES' and s.cycles.samples==128
assert not s.render.use_sequencer and s.render.use_compositing and not b.data.libraries
assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage,s.render.fps/s.render.fps_base,s.frame_start,s.frame_end)==(1080,1920,100,30,1,575)
assert s.view_settings.view_transform=='AgX' and s.view_settings.look=='AgX - High Contrast'
audio,=s.sequence_editor.sequences
assert (audio.sound.filepath,audio.frame_start,audio.frame_final_end)==('//waw 2.wav',1,576)
def fingerprint(*items):
    h=hashlib.sha256()
    for item in items:
        if isinstance(item,np.ndarray):h.update(item.tobytes())
        else:h.update(repr(item).encode('utf8'))
    return h.hexdigest()
def read(seq,prop,size,dtype='f'):
    x=np.empty(len(seq)*size,dtype=dtype)
    seq.foreach_get(prop,x)
    return x
def value(x):
    if isinstance(x,(int,str,bool,float)) or x is None:return x
    if hasattr(x,'name'):return x.name
    return tuple(x)
def graph(tree):
    nodes=[]
    for node in tree.nodes:
        settings=[(k,value(getattr(node,k))) for k in ('operation','blend_type','image','interpolation','interpolation_type','uv_map','samples','use_clamp','threshold','mix') if hasattr(node,k)]
        inputs=[value(i.default_value) for i in node.inputs if hasattr(i,'default_value')]
        nodes.append((node.name,node.type,node.label,settings,inputs))
    links=sorted((i.from_node.name,i.from_socket.identifier,i.to_node.name,i.to_socket.identifier) for i in tree.links)
    assert all(i.is_valid for i in tree.links)
    return fingerprint(nodes,links)
def action(a):
    return fingerprint([(fc.data_path,fc.array_index,fingerprint(read(fc.keyframe_points,'co',2),
        read(fc.keyframe_points,'handle_left',2),read(fc.keyframe_points,'handle_right',2),
        read(fc.keyframe_points,'interpolation',1,'i'))) for fc in a.fcurves])
deps={}
for rel in set(b.utils.blend_paths()):
    file=Path(b.path.abspath(rel)).resolve()
    assert rel.startswith('//') and file.is_relative_to(src.parent) and file.is_file()
    deps[rel]=hashlib.sha256(file.read_bytes()).hexdigest()
assert len(deps)==28 and all(min(im.size)>0 for im in b.data.images if im.source=='FILE')
me=mesh.data
base= b.data.actions['动作_bone']
snapshot=dict(assets=fingerprint(sorted(deps.items())),vertices=len(me.vertices),uv=fingerprint(read(me.uv_layers.active.data,'uv',2)),
 topology=fingerprint(read(me.polygons,'vertices',3,'i'),read(me.polygons,'material_index',1,'i')),
 basis_and_keys=fingerprint(*[read(key.data,'co',3) for key in list(keys)[:89]]),
 rest=fingerprint(read(arm.data.bones,'matrix_local',16)),
 skin=fingerprint([[(g.group,g.weight) for g in v.groups] for v in me.vertices]),
 materials=fingerprint([(m.name,graph(m.node_tree)) for m in me.materials]),
 world=graph(s.world.node_tree),compositor=graph(s.node_tree),
 view=fingerprint(s.view_settings.view_transform,s.view_settings.look,s.view_settings.exposure,s.view_settings.gamma),
 lamps=fingerprint([(x.name,x.matrix_world,x.data.energy,tuple(x.data.color),x.data.size,x.hide_render) for x in s.objects if x.type=='LIGHT']),
 original_curves=action(base),external_curves=fingerprint(sorted((a.name,action(a)) for a in b.data.actions if not a.name.startswith(('R5.2 • ','R5.3 • ','R54 ')))),
 constraints=fingerprint([(p.name,c.type,c.mute,c.influence) for p in arm.pose.bones for c in p.constraints]),
 drivers=fingerprint([(fc.data_path,fc.array_index,fc.driver.expression) for fc in mesh.data.shape_keys.animation_data.drivers if 'R5.3' not in fc.data_path]),
 physics=fingerprint([(x.name,x.type) for x in mesh.modifiers],s.get('Bounce')))
print('Static',len(deps),len(keys),len(arm.pose.bones),flush=True)
orig=arm.animation_data.action
assert not is_source and orig.name=='R5.3 • D'
prior=json.loads((root/'evidence/r53.json').read_text())
assert snapshot==prior['static'],[k for k in snapshot if snapshot[k]!=prior['static'][k]]
for k,record in prior['actions'].items():
    assert action(b.data.actions['R5.3 • '+k])==record['curves']
assert all(fc.driver.is_valid for fc in me.shape_keys.animation_data.drivers)
active=s['Camera edit']
report=dict(static=snapshot,default=active,physics=orig.name,files=len(deps),size=s['bust_size'],shape=s['bust_shape'],bounce=s['Bounce'],checks={})
tracks=dict(np.load(src.parent/'tracks.npz'))
expected=np.load(cache[0])['mesh'] if cache else None
for label in dict.fromkeys(active+'ABCDE'):
    select(s,label)
    cam=s.camera
    opt=cam.data
    assert opt.dof.use_dof==(label!='A')
    cuts=tracks[label+'_cuts'].tolist()
    frames=list(range(1,576)) if cache else sorted(set([1,37,94,176,211,265,324,357,429,455,575]+cuts))
    errors=[];exact=0
    for f in frames:
        s.frame_set(f)
        g=b.context.evaluated_depsgraph_get()
        p=cam.calc_matrix_camera(g,x=1080,y=1920)@cam.matrix_world.inverted()
        errors.append(float(np.max(np.abs(np.asarray(p)-tracks[label+'_P'][f-1]))))
        if label!='A':
            assert abs(opt.dof.focus_distance-tracks[label+'_focus'][f-1])<2e-6
            assert abs(opt.dof.aperture_fstop-tracks[label+'_stops'][f-1])<2e-6
        if label==active and expected is not None:
            ev=mesh.evaluated_get(g)
            assert fingerprint(read(ev.data.vertices,'co',3),np.asarray(ev.matrix_world,dtype='f'))==expected[f-1],f
            exact+=1
    assert max(errors)<3e-5,(label,max(errors))
    for f in cuts:
        s.frame_set(f-1,subframe=.95)
        assert np.max(np.abs(np.array(cam.location)-tracks[label+'_loc'][f-2]))<1.e-6
    report['checks'][label]=dict(frames=len(frames),max_clip_matrix_error=max(errors),cuts_held=cuts,mesh_exact=exact)
    print(label,report['checks'][label],flush=True)
    Path(target).write_text(json.dumps(report,indent=2)+'\n')
select(s,active)
