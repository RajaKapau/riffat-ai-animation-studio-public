import bpy as b,json
from pathlib import Path
D=Path(__file__).resolve().parent
cfg=json.loads((D/'config.json').read_text())
s=b.context.scene;r=s.objects[cfg['rig']];o=s.objects[cfg['mesh']]
assert [x for x in s.objects if x.type=='ARMATURE']==[r] and o.modifiers['Skin'].object==r
mapping=dict(hips='root',spine='lowerback',chest='thorax',neck='upperneck',head='head')
for side in ['left','right']:
 for part,name in zip(['UpperArm','LowerArm','Hand','UpperLeg','LowerLeg','Foot','Toes'],['humerus','radius','hand','femur','tibia','foot','toes']):
  mapping[side+part]=side[0]+name
ids={n:[v.index for v in o.data.vertices if v.groups[0].group==o.vertex_groups[n].index] for n in mapping.values()}
assert all(ids.values()) and s.frame_end==120 and s.render.fps==30
samples=[];last=None;frozen=[];slide=[];mins=[]
for f in range(1,121):
 s.frame_set(f)
 ev=o.evaluated_get(b.context.evaluated_depsgraph_get())
 vs=[ev.matrix_world@v.co for v in ev.data.vertices]
 tails={n:r.matrix_world@r.pose.bones[n].tail for n in ids}
 if last is None:
  start=vs;first=tails;span={n:0 for n in ids};skin=span.copy()
 else:
  if max((x-y).length for x,y in zip(last,vs))<1e-5:frozen.append(f)
 for n in ids:
  span[n]=max(span[n],(tails[n]-first[n]).length)
  skin[n]=max(skin[n],max((vs[i]-start[i]).length for i in ids[n]))
 feet={}
 for side in 'lr':
  ix=ids[side+'foot']+ids[side+'toes']
  i=min(ix,key=lambda i:vs[i].z);feet[side]=vs[i].z
  if last and max(last[i].z,vs[i].z)<.012:slide.append((vs[i]-last[i]).xy.length)
 mins.append(min(v.z for v in vs))
 if f in [1,31,61,91,120]:
  samples.append(dict(frame=f,source=481+2*(f-1),tails={n:list(v) for n,v in tails.items()},skin={n:list(vs[ix[21]]) for n,ix in ids.items()},feet=feet))
 if f==1: rest={n:r.pose.bones[n].matrix.copy() for n in ids};err=0;angles={n:0 for n in ids}
 for n in ids:
  mat=r.pose.bones[n].matrix@rest[n].inverted()
  angles[n]=max(angles[n],mat.to_quaternion().angle)
  err=max(err,max((mat@start[i]-vs[i]).length for i in ids[n]))
 last=vs
out=dict(blender=b.app.version_string,rig=r.name,mesh=o.name,bones=len(r.pose.bones),vertices=len(vs),map=mapping,frames=f,tail_excursion_m=span,skin_excursion_m=skin,min_z_m=min(mins),max_lowest_z_m=max(mins),contact_slide_max_m_per_frame=max(slide),frozen=frozen,samples=samples)
out.update(max_skin_error_m=err,rotation_rad=angles);print(err,min(angles.values()));assert err<.0001 and min(angles.values())>.05
(D/'diagnostic.json').write_text(json.dumps(out,indent=2))
print(min(span.values()),min(skin.values()),min(mins),max(mins),max(slide),frozen,len(vs))
assert min(span.values())>.01 and min(skin.values())>.01 and min(mins)>-1e-5 and not frozen
