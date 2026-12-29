"""Capture private baseline skinning and secondary animation from an approved scene."""
import bpy as b,sys,numpy as np,json,collections,hashlib
from pathlib import Path
dest,config=map(Path,sys.argv[sys.argv.index('--')+1:])
dest.mkdir(parents=True,exist_ok=True)
cfg=json.loads(config.read_text())
s=b.context.scene
assert hashlib.sha256(Path(b.data.filepath).read_bytes()).hexdigest()==cfg['sha256']
arm=s.objects[cfg['rig']]
o=s.objects[cfg['mesh']]
k=o.data.shape_keys
src=s.objects[cfg['reference']]
assert arm.animation_data.action.name==cfg['action']
def array(seq,field,n):
    a=np.empty((len(seq),n),'f')
    seq.foreach_get(field,a.ravel())
    return a
def coords(key):return array(key.data,'co',3)
bones=arm.pose.bones
names=[p.name for p in bones]
gids=[bones.find(v.name) for v in o.vertex_groups]
weights=[(i,gids[g.group],g.weight) for i,v in enumerate(o.data.vertices) for g in v.groups if gids[g.group]>=0 and g.weight>0]
base=coords(k.reference_key)
layers={name:coords(k.key_blocks[key])-base for name,key in cfg['keys'].items()}
tri=np.empty(len(o.data.polygons)*3,'i')
o.data.polygons.foreach_get('vertices',tri)
slots=np.empty(len(tri)//3,'i')
o.data.polygons.foreach_get('material_index',slots)
np.savez(dest/'data.npz',base=base,weights=weights,tri=tri.reshape(-1,3),slots=slots,names=names,
    parent=[bones.find(p.parent.name) if p.parent else -1 for p in bones],
    rest=array(arm.data.bones,'matrix_local',16).reshape(-1,4,4).transpose(0,2,1),**layers)
ad=arm.animation_data
cons=collections.Counter(str((c.type,c.mute,c.influence)) for p in bones for c in p.constraints)
info=dict(rig=len(bones),modifiers=[(x.type,x.show_render) for x in o.modifiers],armature_preserve_volume=o.modifiers[0].use_deform_preserve_volume,
     weights=len(weights),weighted_bones=len(set(x[1] for x in weights)),vertices=len(base),triangles=len(slots),
     keys=len(k.key_blocks),rigid_bodies=sum(x.rigid_body!=None for x in s.objects),rigid_constraints=sum(x.rigid_body_constraint!=None for x in s.objects),
     rigid_world=s.rigidbody_world!=None,colliders=sum(m.type=='COLLISION' for x in s.objects for m in x.modifiers),
     drivers=len(k.animation_data.drivers),pose_constraints=cons,tracks=len(ad.nla_tracks),curves=len(ad.action.fcurves),fps=s.render.fps)
print(info,flush=True)
world=[];loc=[];rot=[];ref=[];values=[];root=[]
for f in range(s.frame_start,s.frame_end+1):
    s.frame_set(f)
    rot.append(array(bones,'rotation_quaternion',4));loc.append(array(bones,'location',3))
    world.append(array(bones,'matrix',16).reshape(-1,4,4).transpose(0,2,1))
    root.append(np.array(arm.matrix_world))
    ref.append([src[a] for a in cfg['axes']])
    values.append([key.value for key in k.key_blocks])
np.savez(dest/'poses.npz',world=world,rot=rot,loc=loc,root=root,ref=ref,values=values,labels=[x.name for x in k.key_blocks])
info['animated_positions']=int(np.sum(np.ptp(loc,axis=0).max(1)>1e-7))
info['animated_rotations']=int(np.sum(np.ptp(rot,axis=0).max(1)>1e-7))
(dest/'audit.json').write_text(json.dumps(info,indent=2)+'\n')
s['bust_size']=5
s.update_tag()
b.context.view_layer.update()
out=np.lib.format.open_memmap(dest/'five.npy',mode='w+',dtype='f',shape=(len(world),len(base),3))
for i in range(len(world)):
    s.frame_set(i+s.frame_start)
    assert k.key_blocks[cfg['keys']['size']].value==0
    out[i]=array(o.evaluated_get(b.context.evaluated_depsgraph_get()).data.vertices,'co',3)
out.flush()
