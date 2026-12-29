import bpy as b
d=b.data;s=b.context.scene;r=s.render
ids=set(d.user_map())
drivers=[x.name for x in ids if getattr(x,'animation_data',None) and x.animation_data.drivers]
mods={m.type for o in s.objects for m in o.modifiers}
sim=[n.type for g in d.node_groups for n in g.nodes if 'SIMULATION' in n.type or 'BAKE' in n.type]
print('version',b.app.version_string,d.version,'autoexec',b.context.preferences.filepaths.use_scripts_auto_execute,'online',b.app.online_access,'addons',list(b.context.preferences.addons.keys()))
print('paths',b.utils.blend_paths(),'texts',len(d.texts),'links',len(d.libraries),'drivers',drivers,'cache',len(d.cache_files),'modifiers',mods,'simulation',sim,'rigid',bool(s.rigidbody_world),'particles',len(d.particles),'sequence',len(s.sequence_editor.strips_all) if s.sequence_editor else 0)
print('output',r.filepath,r.engine,s.cycles.device,s.cycles.samples,r.image_settings.file_format,r.image_settings.color_mode,r.image_settings.color_depth,r.resolution_x,r.resolution_y,r.resolution_percentage,r.fps,r.fps_base,s.frame_start,s.frame_end,s.display_settings.display_device,s.view_settings.view_transform,s.view_settings.look,s.view_settings.exposure,s.view_settings.gamma)
assert b.app.version==(4,5,17) and not b.app.online_access and not b.context.preferences.filepaths.use_scripts_auto_execute
assert not any(k.startswith('bl_ext') for k in b.context.preferences.addons.keys())
assert not (b.utils.blend_paths() or d.texts or d.libraries or drivers or d.cache_files or sim or s.rigidbody_world or d.particles or (s.sequence_editor and len(s.sequence_editor.strips_all)) or mods.intersection({'CLOTH','FLUID','SOFT_BODY','DYNAMIC_PAINT','MESH_CACHE','MESH_SEQUENCE_CACHE'}))
assert r.engine=='CYCLES' and s.cycles.device=='CPU'
