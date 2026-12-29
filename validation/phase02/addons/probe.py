import os,sys,bpy,tomllib,addon_utils
from pathlib import Path
assert bpy.app.version==(4,5,17) and not bpy.app.online_access
print('PID',os.getpid(),bpy.app.version_string)
for n,v in [('mmd_tools','4.5.14'),('vrm','4.10.5')]:
 k='bl_ext.user_default.'+n
 p=Path(sys.modules[k].__file__).parent/'blender_manifest.toml'
 m=tomllib.loads(p.read_text())
 print(k,m['version'],addon_utils.check(k))
 assert m['id']==n and m['version']==v and addon_utils.check(k)==(True,True)
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.object.armature_add()
a=bpy.context.active_object
assert a.type=='ARMATURE' and bpy.context.selected_objects==[a]
print('selected',a.name,a.type,a.mode)
for mod,op,ext in [('mmd_tools','import_model','pmx'),('mmd_tools','import_vmd','vmd'),('import_scene','vrm','vrm'),('import_scene','vrma','vrma')]:
 f=getattr(getattr(bpy.ops,mod),op)
 r=f.get_rna_type()
 g=r.properties['filter_glob'].default
 print(mod,op,r.identifier,g,'poll',f.poll(),list(r.properties.keys()))
 assert '*.'+ext in g.split(';') and f.poll()
print('PASS')
