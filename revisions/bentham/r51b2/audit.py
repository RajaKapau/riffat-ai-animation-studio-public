"""Read-only preservation and old-fit audit. Run on authorized local copies."""
import bpy as b,json,numpy as np,sys,hashlib,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from sizing import data,coords,levels,set_controls
from refine import region
cfg,out,*scenes=map(Path,sys.argv[sys.argv.index('--')+1:])
p=json.loads(cfg.read_text())
c=p['refinement']
def hasharr(a):return hashlib.sha256(a).hexdigest()
def grab(collection,name,size,kind='f'):
    arr=np.empty(size*len(collection),kind)
    collection.foreach_get(name,arr)
    return arr
def dump(name,obj):
    (out/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
def ranges(mask):
    a=np.flatnonzero(mask)
    return [[int(v[0]),int(v[-1])] for v in np.split(a,np.where(np.diff(a)>1)[0]+1) if len(v)]
records={}
stats={}
for label,path in zip(['source','candidate'],scenes,strict=True):
    b.ops.wm.open_mainfile(filepath=str(path.resolve()),use_scripts=False)
    s=b.context.scene
    o=s.objects[p['mesh']]
    arm=s.objects[p['rig']]
    me=o.data
    keys=me.shape_keys.key_blocks
    v,t,mat,allow=data(o,c)
    local,axes=coords(v,c)
    band=region(local,c['band'])&allow
    upper=region(local,c['upper'])&allow
    assert abs(keys[c['exclude']].value-float(label=='support'))<1e-6
    assert s['Bounce']==4
    weights=hashlib.sha256()
    for vert in me.vertices:
        for g in vert.groups:weights.update(struct.pack('<IIf',vert.index,g.group,g.weight))
    action=hashlib.sha256()
    for a in sorted(b.data.actions,key=lambda a:a.name):
        for fc in a.fcurves:
            action.update(repr((a.name,fc.data_path,fc.array_index)).encode())
            for attr in ('co','handle_left','handle_right'):
                action.update(grab(fc.keyframe_points,attr,2))
    oldkeys=[(k.name,hasharr(grab(k.data,'co',3))) for k in keys if not k.name.startswith('Atelier • Size ')]
    record=dict(base=hasharr(v),triangles=hasharr(t),slots=hasharr(mat),uv=[hasharr(grab(uv.data,'uv',2)) for uv in me.uv_layers],
       weights=weights.hexdigest(),groups=hasharr(repr(o.vertex_groups.keys()).encode()),action=action.hexdigest(),
       bones=hasharr(repr([(bo.name,bo.parent and bo.parent.name,list(map(tuple,bo.matrix_local))) for bo in arm.data.bones]).encode()),
       modifiers=[(m.name,m.type) for m in o.modifiers],physics=[sum(bool(x.rigid_body) for x in s.objects),sum(bool(x.rigid_body_constraint) for x in s.objects)],
       oldkeys=hasharr(repr(oldkeys).encode()),drivers=[(fc.data_path,fc.driver.expression) for fc in me.shape_keys.animation_data.drivers if fc.data_path.startswith('key_blocks["Bodice ')],camera=s.camera.name)
    records[label]=record
    if label in ['source','candidate']:
        assert all(f.startswith('//') and Path(b.path.abspath(f)).is_file() for f in b.utils.blend_paths())
        assert not b.data.libraries
        assert all(i.size[0]>0 for i in b.data.images if i.source=='FILE')
        graph=[]
        for m in me.materials:
            nt=m.node_tree
            graph.append((m.name,[(n.name,n.type,getattr(n,'operation',None),getattr(n,'blend_type',None),getattr(getattr(n,'image',None),'filepath',None),[str(getattr(x,'default_value',None)) for x in n.inputs]) for n in nt.nodes],[(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in nt.links]))
        r=dict(shader=hasharr(repr(graph).encode()),dependencies={f:hasharr(Path(b.path.abspath(f)).read_bytes()) for f in sorted(set(b.utils.blend_paths()))})
        if label=='source':source=r
        else:assert source==r
    if label!='candidate':continue
    assert records['source']==records['candidate'] and len(oldkeys)==87
    assert len(keys)==len(oldkeys)+len(p['size']['anchors'])
    assert s['bust_size']==5 and s['bust_shape']==1 and keys[c['key']].value==1
    assert (s.render.resolution_x,s.render.resolution_y,s.render.fps,s.frame_start,s.frame_end)==(1080,1920,30,1,575)
    strip,=s.sequence_editor.sequences
    assert strip.sound.filepath=='//waw 2.wav' and strip.frame_start==1 and strip.frame_final_end==576
    stats.update(source=source,old_keys=len(oldkeys),vertices=len(v),triangles=len(t),levels={})
    base=grab(keys[c['key']].data,'co',3).reshape(-1,3).astype(float)
    cache=dict(approved=base,tri=t[mat==p['checks']['panel']])
    for tag in levels(p):
        set_controls(s,p,bust_size=tag)
        b.context.view_layer.update()
        d=np.zeros_like(v) if tag==p['size']['baseline'] else grab(keys['Atelier • Size '+str(tag)].data,'co',3).reshape(-1,3)-v
        cache['d'+str(tag)]=d
        changed=np.any(d!=0,axis=1)
        assert not changed[~allow].any()
        assert not d[local[:,2]<=p['size']['guards']['height'][0]].any()
        ids=changed[t].any(1)
        def lengths(a):
            e=a[t[ids]]
            return np.linalg.norm(np.cross(e[:,1]-e[:,0],e[:,2]-e[:,0]),axis=1)
        areas=lengths(base)
        ratio=lengths(base+d)/np.maximum(areas,1e-12)
        ratio=ratio[areas>1e-10]
        stats['levels'][str(tag)]=dict(changed=int(changed.sum()),by_slot={
            slot:int(changed[np.unique(t[mat==slot])].sum()) for slot in c['mask']},
            max_offset=float(np.linalg.norm(d,axis=1).max()),peak_shift_z=float(abs(d[:,2]).max()),
            lower_band_max=float(np.linalg.norm(d[band],axis=1).max()),
            lower_band_mean=float(np.linalg.norm(d[band],axis=1).mean()),
            bottom_max=float(abs(d[local[:,2]<=p['size']['guards']['height'][0]]).max()),
            area_ratio_p05_p50_p95=np.percentile(ratio,[5,50,95]).tolist() if len(ratio) else [1]*3)
    np.savez(out/'local.npz',**cache)
    tests=[]
    # Testing each input in isolation does not save any scene changes.
    for change in [dict(bust_size=6),dict(bust_shape=.33),dict(bounce=3),dict(bust_size=7),dict(bounce=4),dict(bust_shape=1.),dict(bust_size=5)]:
        before=dict(bust_size=s['bust_size'],bust_shape=s['bust_shape'],bounce=s['Bounce'])
        set_controls(s,p,**change)
        b.context.view_layer.update()
        after=dict(bust_size=s['bust_size'],bust_shape=s['bust_shape'],bounce=s['Bounce'])
        assert after==before|change
        assert abs(keys[c['key']].value-after['bust_shape'])<1e-6
        for tag in p['size']['anchors']:
            assert keys['Atelier • Size '+tag].value==float(int(tag)==after['bust_size'])
        tests.append(after)
    stats['isolation_tests']=tests
dump('invariants.json',records)
dump('metrics.json',stats)
print('Verified geometry, controls, materials and relative paths')
