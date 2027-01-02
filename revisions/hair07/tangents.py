"""Validate portable textures and derived tangent frames at rest and selected stress poses."""
import bpy
import numpy as np
from scene import opening,Path,sys,json


def inspect(root):
    results={}
    ref={}
    for key in ['Base','A','B','C']:
        s,o,_,p=opening(root,key)
        missing=[i.name for i in bpy.data.images if i.source=='FILE' and i.users and not i.packed_file]
        if missing:
            raise ValueError(missing)
        checks={}
        errors={}
        for f in ([0] if key=='Base' else [0,38,85,100,120]):
            s.frame_set(f+1)
            mesh=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            faces=[loop for tri in mesh.polygons if tri.material_index in p['layers']
                   for loop in tri.loop_indices]
            frames={}
            for uv in mesh.uv_layers:
                mesh.calc_tangents(uvmap=uv.name)
                a=np.empty((len(mesh.loops),3),'f')
                mesh.loops.foreach_get('tangent',a.ravel())
                if not np.isfinite(a[faces]).all():
                    raise ValueError('nonfinite tangent')
                frames[uv.name]=int((np.linalg.norm(a[faces],axis=1)<.99).sum())
                if not f:
                    if key=='Base':
                        ref[uv.name]=a[faces]
                    else:
                        errors[uv.name]=float(abs(a[faces]-ref[uv.name]).max())
                        np.testing.assert_allclose(a[faces],ref[uv.name],rtol=0,atol=1e-6)
                mesh.free_tangents()
            checks[f]=frames
        results[key]=dict(short_tangents=checks,unpacked=missing,rest_max_abs=errors)
        print(key,checks,flush=True)
    (root/'tangents.json').write_text(json.dumps(results,indent=2))


if __name__=='__main__':
    inspect(Path(sys.argv[1]).resolve())
