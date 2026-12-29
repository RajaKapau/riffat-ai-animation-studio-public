"""Blender 4.3.2. Shared R53 integrity checks extended to every key and old action."""
from pathlib import Path
import sys,hashlib,json
import bpy as b
import numpy as np
root=Path(__file__).resolve().parent
cfg=json.loads((root/'profiles/source.json').read_text())

target,*cache=sys.argv[sys.argv.index('--')+1:]
s=b.context.scene
arm=s.objects[cfg['rig']]
mesh=s.objects[cfg['mesh']]
keys=mesh.data.shape_keys.key_blocks
src=Path(b.data.filepath).resolve()
is_source=hashlib.sha256(src.read_bytes()).hexdigest()==cfg['sha256']
assert b.app.version[:3]==(4,3,2)
assert s.world.get('studio_light')=='L02'
assert all(s[k]==v for k,v in cfg['baseline'].items())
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
 basis_and_keys=fingerprint(*[read(key.data,'co',3) for key in list(keys)[:157]]),
 rest=fingerprint(read(arm.data.bones,'matrix_local',16)),
 skin=fingerprint([[(g.group,g.weight) for g in v.groups] for v in me.vertices]),
 materials=fingerprint([(m.name,graph(m.node_tree)) for m in me.materials]),
 world=graph(s.world.node_tree),compositor=graph(s.node_tree),
 view=fingerprint(s.view_settings.view_transform,s.view_settings.look,s.view_settings.exposure,s.view_settings.gamma),
 lamps=fingerprint([(x.name,x.matrix_world,x.data.energy,tuple(x.data.color),x.data.size,x.hide_render) for x in s.objects if x.type=='LIGHT']),
 original_curves=action(base),external_curves=fingerprint(sorted((a.name,action(a)) for a in b.data.actions if not a.name.startswith(('R5.4B • ','R5.4B.1 • ','R5.4B.2 • ')))),
 constraints=fingerprint([(p.name,c.type,c.mute,c.influence) for p in arm.pose.bones for c in p.constraints]),
 drivers=fingerprint([(fc.data_path,fc.array_index,fc.driver.expression) for fc in mesh.data.shape_keys.animation_data.drivers if 'R542_' not in fc.data_path]),
 physics=fingerprint([(x.name,x.type) for x in mesh.modifiers],s.get('Bounce')))
print('Static',len(deps),len(keys),len(arm.pose.bones),flush=True)
def require_source():
    assert is_source and arm.animation_data.action.name==cfg['action']
    assert all(fc.driver.is_valid for fc in me.shape_keys.animation_data.drivers)

control=b.data.actions[cfg['control']]
assert action(control)==cfg['action_sha']
assert len(keys)==(157 if is_source else 159)
bones=arm.pose.bones
snapshot['older_actions']=fingerprint(sorted((a.name,action(a)) for a in b.data.actions if not a.name.startswith('R5.4B.2 • ')))
def pose():
    return read(bones,'matrix',16).reshape(-1,4,4).transpose(0,2,1)
def shape():
    return read(keys,'value',1)[:157]
def surface():
    dg=b.context.evaluated_depsgraph_get()
    ev=mesh.evaluated_get(dg)
    M=np.asarray(ev.matrix_world,dtype='f')
    V=read(ev.data.vertices,'co',3).reshape(-1,3)
    cam=s.camera
    camera=np.array(cam.calc_matrix_camera(dg,x=1080,y=1920)@cam.matrix_world.inverted())
    assert np.isfinite(V).all() and all(fc.driver.is_valid for fc in me.shape_keys.animation_data.drivers)
    return V@M[:3,:3].T+M[:3,3],fingerprint(V,M),fingerprint(shape(),camera,*[np.array(o.matrix_world) for o in s.objects if o!=mesh],*[read(o.pose.bones,'matrix',16) for o in s.objects if o.type=='ARMATURE' and o!=arm])
