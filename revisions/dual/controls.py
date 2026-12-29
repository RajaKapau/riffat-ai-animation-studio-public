"""Compare evaluated static geometry and camera/light settings across processes."""
from array import array
from hashlib import sha256


def fingerprint(scene, depsgraph):
    h = sha256()

    def add(*items):
        h.update(repr(items).encode())

    def field(data, prop, width, code='f'):
        buf = array(code, [0]) * (len(data)*width)
        data.foreach_get(prop, buf)
        h.update(buf.tobytes())

    r, v = scene.render, scene.view_settings
    add(scene.frame_current, scene.frame_subframe, scene.camera.name,
        r.resolution_x, r.resolution_y, r.resolution_percentage, r.film_transparent,
        v.view_transform, v.look, v.exposure, v.gamma, tuple(scene.world.color))
    for src in sorted(scene.objects, key=lambda ob: ob.name):
        if src.type not in ('MESH', 'LIGHT', 'CAMERA', 'ARMATURE'):
            continue
        ob = src.evaluated_get(depsgraph)
        add(ob.name, ob.type, ob.hide_render, tuple(map(tuple, ob.matrix_world)))
        d = ob.data
        if ob.type == 'MESH':
            field(d.vertices, 'co', 3)
            field(d.loops, 'vertex_index', 1, 'i')
            field(d.polygons, 'loop_start', 1, 'i')
            field(d.polygons, 'material_index', 1, 'i')
            for layer in d.uv_layers:
                add(layer.name)
                field(layer.data, 'uv', 2)
        elif ob.type == 'CAMERA':
            add(d.type, d.lens, d.ortho_scale, d.shift_x, d.shift_y, d.sensor_width)
        elif ob.type == 'LIGHT':
            add(d.type, d.energy, tuple(d.color))
        else:
            for bone in ob.pose.bones:
                add(bone.name, tuple(map(tuple, bone.matrix)))
    return h.hexdigest()
