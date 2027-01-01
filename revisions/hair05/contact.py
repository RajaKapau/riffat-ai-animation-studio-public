"""Contact footprint on visible hair triangles at rest and after the same head rotation."""
import json
import sys
from pathlib import Path
import bpy
import numpy as np
from build import tree,load,field


def contacts(root,k):
    cfg=json.loads((root/'mapping.json').read_text())
    d=json.loads((root/'blueprint.json').read_text())
    scene,obj=load(root/(k+'.blend'),cfg)
    objects=[obj]+sorted([o for o in scene.objects if o.get('hair05')],key=lambda o:o.name)
    mesh=np.load(root/(k+'-geom.npz'))
    f,s=mesh['f'],mesh['s']
    h=np.isin(s,cfg['slots'])
    head=cfg['face']+cfg['eyes']+d.get('head_extra',[])
    colliders={'head':head,'accessory':cfg['crown'],
               'body':np.setdiff1d(s,head+cfg['crown']+cfg['slots']+cfg['exclude'])}
    def measure(x):
        hair=tree(x,f[h])
        a,b,c=x[f[h]].astype(float).transpose(1,0,2)
        area=np.linalg.norm(np.cross(b-a,c-a),axis=1)*.5
        result={}
        for name,slots in colliders.items():
            pairs=hair.overlap(tree(x,f[np.isin(s,slots)]))
            hit=np.array(sorted({i for i,_ in pairs}),int)
            result[name]=dict(pairs=len(pairs),area_fraction=float(area[hit].sum()/area.sum()))
        return result
    rest=measure(mesh['x'])
    bone=obj.find_armature().pose.bones[cfg['head']]
    bone.rotation_mode='XYZ'
    bone.rotation_euler=(-.07,0,.14)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    posed=np.vstack([field(o.evaluated_get(dg).data.vertices,'co',3) for o in objects])
    result=dict(rest=rest,posed=measure(posed))
    (root/(k+'-contact.json')).write_text(json.dumps(result,indent=2))


if __name__=='__main__':
    for k in sys.argv[2:]:
        contacts(Path(sys.argv[1]),k)
