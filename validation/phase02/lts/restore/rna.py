import bpy
from pathlib import Path
bpy.ops.object.armature_add()
for n in bpy.context.preferences.addons.keys():
 if 'bl_ext' in n:print(n)
seen=set()
for mod in dir(bpy.ops):
 for name in dir(getattr(bpy.ops,mod)):
  if 'import' not in name and 'import' not in mod:continue
  op=getattr(getattr(bpy.ops,mod),name)
  r=op.get_rna_type()
  if mod not in ('mmd_tools','import_scene'):continue
  print(mod,name,op.poll(),list(r.properties.keys()))
  if 'filter_glob' in r.properties:
   glob=r.properties['filter_glob'].default
   print(glob)
   seen.update(glob.split(';'))
assert {'*.pmx','*.vmd','*.vrma','*.vrm'}<=seen
