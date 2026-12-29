"""Read-only R5.0 inventory. Run in Blender with the R4 scene already open."""
import bpy as b
import collections, hashlib, json, runpy, sys
from pathlib import Path

reader, model, dest = map(Path, sys.argv[sys.argv.index('--')+1:])
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def save(name, rows):
    (dest/name).write_text('[\n'+',\n'.join(json.dumps(row, ensure_ascii=False) for row in rows)+'\n]\n')

assert digest(reader)=='ec716cbbe235a269268efef32594f9c095d2f21264c91b81507acd82e99b2a29'
p = runpy.run_path(str(reader))['load'](str(model.resolve()))
s = b.context.scene
arm = s.objects['Bentham_arm']
mesh = s.objects['Bentham_mesh']
keys = mesh.data.shape_keys.key_blocks
assert s['Bounce']==4 and keys['Tailoring • Support'].value==0
def table(label, fields, objects):
    rows = [[getattr(o,k) for k in fields.split()] for o in objects]
    save(label+'.json',[fields.split()]+rows)
    print(label,len(rows))

table('rigids','name bone type mode collision_group_number collision_group_mask',p.rigids)
table('joints','name mode src_rigid dest_rigid',p.joints)
table('pmx_bones','name name_e parent isIK target hasAdditionalRotate hasAdditionalLocation additionalTransform',p.bones)
table('pmx_slots','name name_e texture sphere_texture sphere_texture_mode toon_texture is_shared_toon_texture',p.materials)
save('pmx_textures.json',[Path(t.path).name for t in p.textures])
save('morphs.json',[[m.name,type(m).__name__,len(m.offsets)] for m in p.morphs])
save('bones.json',[[v.name,v.parent.name if v.parent else None,v.use_deform] for v in arm.data.bones])
save('keys.json',[[k.name,k.relative_key.name,k.mute] for k in keys])
cons=[]
for owner in [*s.objects,*arm.pose.bones]:
    for c in owner.constraints:
        cons.append([owner.name,c.name,c.type,c.mute,c.influence,getattr(getattr(c,'target',None),'name',None),getattr(c,'subtarget',None)])
save('constraints.json',cons)
save('slots.json',[[m.name,[[n.image.filepath,n.image.colorspace_settings.name] for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image],dict(sorted(collections.Counter(n.type for n in m.node_tree.nodes).items()))] for m in mesh.data.materials])
save('actions.json',[[a.name,len(a.fcurves),list(a.frame_range)] for a in b.data.actions])
print('PMX',digest(model),len(p.vertices),len(p.faces),len(p.morphs),len(p.textures),sum(v.isIK for v in p.bones))
print('groups',sorted(collections.Counter((v.collision_group_number,v.mode) for v in p.rigids).items()))
print('scene',b.app.version_string,s.render.engine,s.cycles.samples,s.cycles.adaptive_threshold,s.render.fps/s.render.fps_base,s.frame_start,s.frame_end,s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage,s.view_settings.view_transform,s.render.filepath)
print('camera',s.camera.name,s.camera.data.lens,'lights',[(o.name,o.data.energy) for o in s.objects if o.type=='LIGHT'])
print('mesh',len(mesh.data.vertices),len(mesh.data.polygons),len(arm.data.bones),len(keys),len(mesh.data.materials),[(m.type,m.show_render) for m in mesh.modifiers])
print('constraints',collections.Counter((c[2],c[3]) for c in cons))
print('physics',bool(s.rigidbody_world),sum(bool(o.rigid_body) for o in s.objects),sum(bool(o.rigid_body_constraint) for o in s.objects))
print('actions',len(b.data.actions),'paths',len(set(b.utils.blend_paths())),'drivers',[(d.data_path,d.is_valid) for d in mesh.data.shape_keys.animation_data.drivers if 'Bodice' in d.data_path])
