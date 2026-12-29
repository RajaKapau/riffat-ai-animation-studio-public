"""Blender 4.3.2. Compare immutable character fields against a separately captured baseline."""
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
 original_curves=action(base),external_curves=fingerprint(sorted((a.name,action(a)) for a in b.data.actions if not a.name.startswith(('C.1 • ','C1 • ','C2 • ','C3 • ','R5.4B • ','R5.4B.1 • ','R5.4B.2 • ')))),
 constraints=fingerprint([(p.name,c.type,c.mute,c.influence) for p in arm.pose.bones for c in p.constraints]),
 drivers=fingerprint([(fc.data_path,fc.array_index,fc.driver.expression) for fc in mesh.data.shape_keys.animation_data.drivers if 'R542_' not in fc.data_path]),
 physics=fingerprint([(x.name,x.type) for x in mesh.modifiers],s.get('Bounce')))
print('Static',len(deps),len(keys),len(arm.pose.bones),flush=True)
snapshot['older_actions']=fingerprint(sorted((a.name,action(a)) for a in b.data.actions if not a.name.startswith(('R5.4B.2 • ','C.1 • ','C1 • ','C2 • ','C3 • '))))
snapshot['keys159']=fingerprint(*[read(key.data,'co',3) for key in list(keys)[:159]])
snapshot['approved_animation']=action(b.data.actions['R5.4B.2 • D'])
expected=json.loads((root/'qc/static.json').read_text())
assert snapshot==expected,[k for k in expected if snapshot[k]!=expected[k]]
assert len(keys)==199 and s.get('C.1 selection')=='DD'
sys.path.insert(0,str(root))
from build import direct
q=dict(np.load(root/'qc/native.npz'))
def pose(f):
    s.frame_set(f)
    ev=mesh.evaluated_get(b.context.evaluated_depsgraph_get())
    a=read(ev.data.vertices,'co',3).reshape(-1,3)
    mat=np.array(ev.matrix_world,dtype='f')
    return hashlib.sha256((a@mat[:3,:3].T+mat[:3,3]).tobytes()).hexdigest()
for f in [1,15,50,72,73,95,117,160,193,194,225,318,332,349,350,450,490,575]:
    assert pose(f)==q['meshhash'][f-1],f
print('All 28 dependencies, 20 immutable checks and 18 reopened frames match',flush=True)
for pair in ['AB','BC','CA','DD']:
    data=direct(root,pair,pair!='DD')
    for f in [15,117,225,350,490]:
        h=pose(f)
        a=data['camera'][f-1]
        C=np.asarray(s.camera.matrix_world)
        assert np.max(abs(C[:3,3]-a[:3]))<2.e-5
        assert np.max(abs(C[:3,:3].T.ravel()-a[3:12]))<2.e-5
        assert abs(s.camera.data.lens-36*a[12])<.001
        if pair=='DD':assert h==q['meshhash'][f-1]
    print('Selector',pair,flush=True)
