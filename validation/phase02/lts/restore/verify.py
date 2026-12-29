import bpy as b,json
s=b.context.scene
o=b.data.objects['Orbit']
ref=json.load(open('motion.json'))
print('paths',b.utils.blend_paths(), 'addons',list(b.context.preferences.addons.keys()))
assert not b.utils.blend_paths() and not b.data.texts and not b.data.libraries
assert not any('bl_ext' in k for k in b.context.preferences.addons.keys())
assert not any(x.animation_data and x.animation_data.drivers for x in s.objects)
assert len(o.animation_data.action.fcurves[0].keyframe_points)==72
assert len(set(tuple(m) for m in ref))>60
for i in range(72):
 f=1+(35*i+53)%72
 s.frame_set(f)
 err=max(abs(a-bv) for a,bv in zip(ref[f-1],[v for row in o.matrix_world for v in row]))
 print(f,tuple(o.location),err)
 assert err<1e-5
