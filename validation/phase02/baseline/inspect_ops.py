import bpy,sys
print('enabled',list(bpy.context.preferences.addons.keys()))
for mod in dir(bpy.ops):
 for name in dir(getattr(bpy.ops,mod)):
  if 'import' not in name and 'import' not in mod:continue
  op=getattr(getattr(bpy.ops,mod),name)
  r=op.get_rna_type()
  if any(k in (mod+name+str(op.__doc__)).lower() for k in ('mmd','vrm','pmx','vmd')):
   print(mod,name,r.description,op.poll(),op.__doc__[:900])
