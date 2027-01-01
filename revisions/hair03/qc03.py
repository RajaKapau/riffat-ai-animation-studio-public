"""Static Blender invariants and shader rebuild fingerprints."""
import hashlib
import json
import numpy as np


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, allow_nan=False).encode()).hexdigest()


def snapshot(obj):
    me = obj.data

    def field(items, key, size, dtype='f'):
        buf = np.empty(len(items) * size, dtype=dtype)
        items.foreach_get(key, buf)
        if not np.isfinite(buf).all():
            raise ValueError('nonfinite ' + key)
        return hashlib.sha256(buf).hexdigest()

    rig = obj.find_armature()
    weights = hashlib.sha256()
    group_count = len(obj.vertex_groups)
    for v in me.vertices:
        group = [(g.group, g.weight) for g in v.groups]
        if any(i >= group_count or not 0 <= w <= 1 for i, w in group):
            raise ValueError('invalid weight')
        weights.update(repr(group).encode())
    return dict(vertices=field(me.vertices, 'co', 3),
                loops=field(me.loops, 'vertex_index', 1, 'i'),
                polygons=field(me.polygons, 'loop_start', 1, 'i'),
                assignment=field(me.polygons, 'material_index', 1, 'i'),
                uv={uv.name: field(uv.data, 'uv', 2) for uv in me.uv_layers},
                custom=me.has_custom_normals,
                normals=field(me.corner_normals, 'vector', 3),
                weights=weights.hexdigest(),
                groups=digest([g.name for g in obj.vertex_groups]),
                rig=digest([(b.name, b.parent.name if b.parent else None,
                             list(b.head_local), list(b.tail_local), [list(r) for r in b.matrix_local])
                            for b in rig.data.bones]) if rig else None)


def graph_hash(mat):
    tree = mat.node_tree

    def value(socket):
        v = getattr(socket, 'default_value', None)
        return list(v) if hasattr(v, '__iter__') and not isinstance(v, str) else v

    keys = ('operation', 'uv_map', 'direction_type', 'noise_dimensions',
            'distribution', 'clamp', 'space', 'interpolation', 'extension')
    nodes = [(n.name, n.bl_idname, n.label, [value(s) for s in n.inputs],
              [getattr(n, k, None) for k in keys],
              (n.image.name, n.image.colorspace_settings.name) if n.type == 'TEX_IMAGE' else None)
             for n in tree.nodes]
    links = [(l.from_node.name, l.from_socket.identifier, l.to_node.name,
              l.to_socket.identifier) for l in tree.links]
    return digest([sorted(nodes), sorted(links)])
