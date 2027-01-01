"""Optional Blender writer. Use in a clean file with prepared material and rest armature."""
import json

import bpy
import numpy as np
from mathutils import Matrix

from sculpt import selected, distribution
from adapter import mesh, curves


def write(doc, mode, collection, armature, material, fiber_material=None,
          uv_map=None, radius_m=.00016):
    """Emit new objects only. Keep, hide or partition the old mesh upstream.

    The UV callback takes (key, part) and returns one UV pair per triangle corner.
    The material callback may provision custom shader attributes on the object.
    """
    bp = doc['blueprint']
    head = bp['head']
    bone = bp['scalp']['attachment']
    if bone not in armature.data.bones or len(collection.objects):
        raise ValueError('require rest bone and empty target collection')
    if not np.allclose(armature.matrix_world, np.eye(4)):
        raise ValueError('apply rig transform before fitting')
    scale = head['unit_m']
    origin = np.asarray(head['origin_m'])
    objects = []

    def attach(o, group):
        collection.objects.link(o)
        o['partition'] = group
        o.parent = armature
        o.parent_type = 'BONE'
        o.parent_bone = bone
        bpy.context.view_layer.update()
        o.matrix_world = Matrix.Identity(4)
        objects.append(o)

    for i,(key,part) in enumerate(selected(doc,mode).items()):
        uv = part.uv if uv_map is None else np.asarray(uv_map(key,part))
        if uv.shape != part.uv.shape or not np.isfinite(uv).all():
            raise ValueError('invalid UV map')
        obj = mesh(key,origin+part.vertices*scale,part.triangles,None)
        obj.data.materials[0] = material(obj,part)
        obj.data.uv_layers.new(name='UV0').data.foreach_set('uv',uv.astype('f').ravel())
        obj['guide'] = json.dumps(part.guide.tolist())
        obj['anchor'] = json.dumps(part.anchor)
        obj['unit_m'] = scale
        obj['origin_m'] = origin.tolist()
        attach(obj,part.anchor['group'])
        if fiber_material and part.layer >= 0 and not part.anchor.get('closed'):
            paths = [origin+p*scale for p in distribution(bp,part,i)]
            if paths:
                fine = curves(key+'.fine',paths,fiber_material,radius_m)
                fine['parent_surface'] = obj.name
                attach(fine,'fine')
    return objects
