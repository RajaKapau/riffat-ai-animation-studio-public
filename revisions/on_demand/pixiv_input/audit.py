import bpy as b, numpy as np, json
from pathlib import Path
D=Path(__file__).resolve().parent
s=b.context.scene
r=s.objects['Riffat.Pixiv']
face=s.objects['Face']
body=s.objects['Body']
def indices(o,keys):
    return [v.index for v in o.data.vertices if any(g.weight>.3 and o.vertex_groups[g.group].name in keys for g in v.groups)]
eyes=[len(indices(face,[f'J_Adj_{side}_FaceEye'])) for side in 'LR']
def xyz(o):
    e=o.evaluated_get(b.context.evaluated_depsgraph_get())
    a=np.empty(len(e.data.vertices)*3,np.float32)
    e.data.vertices.foreach_get('co',a)
    return a.reshape(-1,3)@np.array(e.matrix_world)[:3,:3].T+np.array(e.matrix_world.translation)
s.frame_set(1)
base=xyz(face)
k=face.data.shape_keys.key_blocks['Face_Blendshape.Fcl_EYE_Close']
k.value=1
b.context.view_layer.update()
blink=float(np.linalg.norm(base-xyz(face),axis=1).max())
print(eyes,blink)
assert blink>.001 and min(eyes)>0
feet={side:indices(body,[f'J_Bip_{side}_Foot',f'J_Bip_{side}_ToeBase']) for side in 'LR'}
prev={}
result={}
for f in range(1,121):
    s.frame_set(f)
    a=xyz(body)
    result[f]={}
    for side,idx in feet.items():
        foot=a[idx]
        val=None
        if side in prev:
            mask=(foot[:,2]<.005)&(prev[side][:,2]<.005)
            if mask.any():
                val=float(np.median(np.linalg.norm((foot-prev[side])[mask,:2],axis=1)))
        result[f][side]=val
        prev[side]=foot
slides=[x for item in result.values() for x in item.values() if x is not None]
print(len(slides),np.percentile(slides,[50,95,100]))
(D/'contact.json').write_text(json.dumps(dict(eye_vertices=eyes,blink_max_m=blink,contact_translation_m=result),indent=2))
