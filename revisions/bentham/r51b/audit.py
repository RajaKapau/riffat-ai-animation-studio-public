"""Read-only preservation and old-fit audit. Run on authorized local copies."""
import bpy as b,json,numpy as np,sys,hashlib,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from refine import data,coords,region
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
for label,path in zip(['original','support','source','candidate'],scenes,strict=True):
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
    oldkeys=[(k.name,hasharr(grab(k.data,'co',3))) for k in keys if k.name!=c['key']]
    record=dict(base=hasharr(v),triangles=hasharr(t),slots=hasharr(mat),uv=[hasharr(grab(uv.data,'uv',2)) for uv in me.uv_layers],
       weights=weights.hexdigest(),groups=hasharr(repr(o.vertex_groups.keys()).encode()),action=action.hexdigest(),
       bones=hasharr(repr([(bo.name,bo.parent and bo.parent.name,list(map(tuple,bo.matrix_local))) for bo in arm.data.bones]).encode()),
       modifiers=[(m.name,m.type) for m in o.modifiers],physics=[sum(bool(x.rigid_body) for x in s.objects),sum(bool(x.rigid_body_constraint) for x in s.objects)],
       oldkeys=hasharr(repr(oldkeys).encode()),drivers=[(fc.data_path,fc.driver.expression) for fc in me.shape_keys.animation_data.drivers],camera=s.camera.name)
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
    assert len(keys)==len(oldkeys)+1 and abs(keys[c['key']].value-c['levels'][c['preview']])<1e-6
    stats.update(boundary_count=int(band.sum()),upper_count=int(upper.sum()),original_shape_keys=len(oldkeys),source=r)
    offsets={}
    for name in (c['exclude'],c['key']):
        delta=grab(keys[name].data,'co',3).reshape(-1,3)-v
        mask=np.any(delta!=0,axis=1)
        dump(('legacy' if name==c['exclude'] else 'current')+'_ids.json',ranges(mask))
        stats[name]=dict(changed=int(mask.sum()),by_slot={k:int(np.count_nonzero(mask[np.unique(t[mat==k])])) for k in c['mask']})
        offsets[name]=delta
    bottom,top,radius=p["checks"]["peak"]
    for tag,delta in [('Support',offsets[c['exclude']])]+[(k,offsets[c['key']]*g) for k,g in c['levels'].items()]:
        dist=np.linalg.norm(delta,axis=1)
        stats[tag]=dict(boundary_max=float(dist[band].max()),boundary_mean_up=float((delta[band]@axes[2]).mean()),boundary_changed=int(np.count_nonzero(dist[band])),
            upper_mean_forward=float((delta[upper]@axes[1]).mean()),peak_forward=float(((v+delta)@axes[1])[allow&(local[:,2]>bottom)&(local[:,2]<top)&(abs(local[:,0])<radius)].max()),
            maximum=float(dist.max()),mean_all=float(dist.mean()),rms=float(np.sqrt((dist**2).mean())),max_up=float((delta@axes[2]).max()))
    np.savez(out/'local.npz',pos=v,tri=t[mat==p['checks']['panel']],delta=offsets[c['key']],legacy=offsets[c['exclude']])
dump('invariants.json',records)
dump('metrics.json',stats)
for label,rec in records.items():
    print(label,[k for k in rec if rec[k]!=records['source'][k]])
assert records['source']==records['candidate']
assert records['original']==records['support']
