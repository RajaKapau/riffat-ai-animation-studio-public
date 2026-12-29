"""Blender 4.3 local repair of unintended flat patches, never authored split normals."""
from collections import defaultdict
from math import acos, degrees, isfinite


def angle(a, b):
    return degrees(acos(min(1., max(-1., sum(x*y for x, y in zip(a, b))))))


def policy(materials):
    result = {}
    for slot, settings in materials.items():
        p = dict(jump_deg=3., bend_deg=22., weight_jump=.35, faces=[])
        if set(settings) - set(p):
            raise ValueError("Unknown surface policy field")
        p.update(settings)
        if not (0 < p['jump_deg'] < p['bend_deg'] < 90 and 0 <= p['weight_jump'] <= 1):
            raise ValueError("Invalid angle or weight threshold")
        p['faces'] = set(p['faces'])
        result[int(slot)] = p
    return result


def inspect_mesh(mesh, materials):
    """Return per-edge diagnostics, including both sides of material transitions."""
    rules = policy(materials)
    rings = defaultdict(list)
    uv = mesh.uv_layers.active
    winding = {}
    unsafe = defaultdict(set)
    jumps = set()
    records = []
    for face in mesh.polygons:
        ids = list(face.loop_indices)
        for a, b in zip(ids, ids[1:] + ids[:1]):
            rings[mesh.loops[a].edge_index].append((face.index, a, b))
        if not isfinite(face.area) or face.area <= 0 or len(ids) > 4:
            unsafe[face.index].add('topology')
        if uv:
            points = [uv.data[i].uv for i in ids]
            signed = sum(a.x*b.y-a.y*b.x for a,b in zip(points, points[1:]+points[:1]))
            winding[face.index] = 0 if abs(signed) < 1e-12 else (1 if signed > 0 else -1)
    for slot, p in rules.items():
        for i in p['faces']:
            if type(i) != int or not 0 <= i < len(mesh.polygons) or mesh.polygons[i].material_index != slot:
                raise ValueError("Stale face or material selection")
    weights = [{g.group:g.weight for g in v.groups} for v in mesh.vertices]
    corners = mesh.corner_normals
    for index, sides in rings.items():
        ids = [s[0] for s in sides]
        faces = [mesh.polygons[i] for i in ids]
        policies = [rules[f.material_index] for f in faces if f.material_index in rules]
        if not policies:
            continue
        reasons = set()
        jump = bend = None
        edge = mesh.edges[index]
        if len(sides) != 2:
            reasons.add('boundary_or_nonmanifold')
        else:
            (_, a, b), (_, d, c) = sides
            pairs = [(a, c), (b, d)]
            bend = angle(faces[0].normal, faces[1].normal)
            jump = max(angle(corners[x].vector, corners[y].vector) for x, y in pairs)
            if jump > min(p['jump_deg'] for p in policies):
                jumps.update(ids)
            if any(mesh.loops[x].vertex_index != mesh.loops[y].vertex_index for x,y in pairs):
                reasons.add('winding')
            if uv and (winding[ids[0]] * winding[ids[1]] <= 0 or
                       any((uv.data[x].uv - uv.data[y].uv).length > 1e-6 for x,y in pairs)):
                reasons.add('uv_split_or_mirror')
            if bend > min(p['bend_deg'] for p in policies):
                reasons.add('crease')
            if faces[0].material_index != faces[1].material_index:
                reasons.add('material_boundary')
        if mesh.has_custom_normals:
            reasons.add('custom_normals')
        if edge.use_seam or edge.use_edge_sharp:
            reasons.add('authored_edge')
        u, v = [weights[i] for i in edge.vertices]
        if any(abs(u.get(g, 0.)-v.get(g, 0.)) > min(p['weight_jump'] for p in policies)
               for g in u.keys() | v.keys()):
            reasons.add('weight_jump')
        for i in ids:
            unsafe[i].update(reasons)
        records.append(dict(edge=index, faces=ids, jump_deg=jump, bend_deg=bend,
                            protected=sorted(reasons)))
    eligible = []
    blocked = {}
    for p in rules.values():
        for i in sorted(p['faces']):
            if unsafe[i]:
                blocked[i] = sorted(unsafe[i])
            elif i in jumps and not mesh.polygons[i].use_smooth:
                eligible.append(i)
    return dict(edges=records, jump_faces=sorted(jumps), eligible=eligible, blocked=blocked)


def repair_copy(obj, config):
    """Return an unlinked candidate object or None and a reviewable audit."""
    if obj.type != 'MESH' or obj.mode != 'OBJECT':
        raise ValueError("Select a mesh in object mode")
    report = inspect_mesh(obj.data, config['materials'])
    if config.get('enabled') is not True or not report['eligible']:
        return None, report
    clone = obj.copy()
    clone.data = obj.data.copy()
    for i in report['eligible']:
        clone.data.polygons[i].use_smooth = True
    clone.data.update()
    return clone, report
