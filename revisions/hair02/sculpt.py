"""HAIR-02. Compose optional fitted controls around an unchanged v1 blueprint."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'hair01'))
from geometry import Part, validate, path, unit, polar


def tube(center, side, width, depth, count, cyclic=False):
    """Positive winding, UV seam per corner, no duplicate ring at the braid seam."""
    m = len(center)
    rings = m if cyclic else m - 1
    tangent = unit(np.roll(center, -1, 0) - np.roll(center, 1, 0)
                   if cyclic else np.gradient(center, axis=0))
    normal = unit(np.cross(tangent, side))
    side = np.cross(normal, tangent)
    a = np.arange(count) * 2 * np.pi / count
    grid = center[:, None] + (
        (side * width[:, None])[:, None] * np.cos(a)[None, :, None] +
        (normal * depth[:, None])[:, None] * np.sin(a)[None, :, None]) / 2
    i = np.arange(count * rings)
    j = i + 1 - (i % count == count - 1) * count
    faces = np.stack([i, j, (j + count) % (m * count), (i + count) % (m * count)], 1)
    rect = np.stack([i % count, i // count], 1)[:, None] + [[0,0],[1,0],[1,1],[0,1]]
    split = [[0,1,2],[0,2,3]]
    tri = faces[:, split].reshape(-1, 3)
    uv = rect[:, split].reshape(-1, 3, 2) / [count, rings]
    if not cyclic:
        k = np.arange(1, count - 1)
        end = np.stack([k*0, k, k+1], 1)
        tri = np.vstack([tri, end[:, ::-1], end + rings * count])
        disk = .5 + .49 * np.stack([np.cos(a), np.sin(a)], 1)
        uv = np.vstack([uv, disk[end[:, ::-1]], disk[end]])
    return grid.reshape(-1, 3), tri, uv


def lock(q, fit, controls):
    """Parallel transport with artist width axis and independent diameter multipliers."""
    t = np.linspace(0., 1., controls['segments'] + 1)
    center = path(q['guide'], t, q['curvature'])
    tangent = unit(np.gradient(center, axis=0))
    axis = np.empty_like(center)
    prev = np.array(fit['axis'])
    for i, direction in enumerate(tangent):
        prev = unit(prev - prev.dot(direction) * direction)
        axis[i] = prev
    twist = (t * q['twist'])[:, None]
    axis = axis * np.cos(twist) + np.cross(tangent, axis) * np.sin(twist)
    profile = np.asarray(fit['diameters'], float)
    if (profile.ndim != 2 or profile.shape[1] != 3 or not np.isfinite(profile).all()
            or profile[0,0] != 0 or profile[-1,0] != 1 or np.any(np.diff(profile[:,0]) <= 0)
            or np.min(profile[:,1:]) <= 0):
        raise ValueError('expected ordered positive section multipliers spanning 0..1')
    fade = 1 - .987 * np.clip((t - q['taper']) / (1 - q['taper']), 0, 1) ** 1.45
    diameters = []
    for j, (direction, field) in enumerate([(axis,'width'), (np.cross(tangent,axis),'thickness')]):
        size = np.interp(t, profile[:,0], profile[:,j+1]) * q[field] * fade
        turn = abs((np.gradient(tangent, axis=0) * direction).sum(1))
        limit = np.linalg.norm(np.gradient(center, axis=0), axis=1) / np.maximum(turn, 1e-8)
        diameters.append(np.minimum(size, 1.12 * limit))
    data = tube(center, axis, *diameters, controls['section'])
    return Part(*data, q['region'], q['layer'], center, dict(parent=fit['parent'], group=fit['group']))


def braid(ring, count):
    """Closed elliptical plait. Three figure-eight paths alternate over and under."""
    turns = ring['turns']
    if not isinstance(turns, int) or turns < 1 or min(*ring['radii'], ring['width'], ring['depth']) <= 0:
        raise ValueError('invalid braid')
    a = np.arange(turns * 48) * 2 * np.pi / (turns * 48)
    n = unit(np.array(ring['axis']))
    x = unit(np.cross(ring['up'], n))
    z = np.cross(n, x)
    radial = np.cos(a[:,None]) * x + np.sin(a[:,None]) * z
    u, v = ring['radii']
    rim = ring['center'] + u*np.cos(a[:,None])*x + v*np.sin(a[:,None])*z
    for j in range(3):
        phase = (a * turns + j * 2*np.pi/3 + ring.get('phase', 0.))[:,None]
        center = (rim + ring['span'] * np.sin(phase)*n
                  + ring['lift'] * np.sin(2*phase)*radial)
        data = tube(center, n, np.full(len(a),ring['width']),
                    np.full(len(a),ring['depth']), count, True)
        yield Part(*data, 'rear', 0, center, dict(group='braid',parent=ring['parent'],closed=True))


def scalp(bp, radii, n=144, m=40):
    """Sweep the hairline toward a tie, with longitudinal fluting. Head-local ellipsoid."""
    a = np.linspace(-np.pi, np.pi, n, endpoint=False)
    line = np.array(bp['scalp']['hairline'])
    if not np.all(np.diff(line[:,0]) > 0) or min(radii) <= 0:
        raise ValueError('invalid scalp')
    edge = polar(np.interp(a, *line.T), a)
    target = unit(np.array(bp['scalp']['primary_direction']))
    arc = np.arccos(np.clip(edge @ target, -1, 1))
    if np.min(np.sin(arc)) < 1e-6:
        raise ValueError('ambiguous directional flow')
    t = np.linspace(1/m, 1, m)[:,None]
    flow = ((np.sin(t*arc)[...,None]*edge + np.sin((1-t)*arc)[...,None]*target)
            / np.sin(arc)[:,None])
    flow *= (1 + .009*np.sin(24*a + t*2)*np.sin(t*np.pi))[...,None]
    vertices = np.vstack([target, flow.reshape(-1,3)]) * radii
    faces, uv = [], []
    for i in range(n):
        l, r = i+1, (i+1)%n+1
        u, w = i/n, (i+1)/n
        faces.append([0,l,r])
        uv.append([[(u+w)/2,0],[u,1/m],[w,1/m]])
        for j in range(1,m):
            p, q = j/m, (j+1)/m
            faces.extend([[l,l+n,r],[r,l+n,r+n]])
            uv.extend([[[u,p],[u,q],[w,p]],[[w,p],[u,q],[w,q]]])
            l, r = l+n, r+n
    triangles = vertices[np.asarray(faces)]
    a, b, c = np.moveaxis(triangles, 1, 0)
    facing = np.einsum('ij,ij->i', np.cross(b-a, c-a), a)
    if not np.isfinite(facing).all() or np.any(facing <= 0):
        raise ValueError('scalp folds near hairline: adjust flow target or boundary')
    return Part(vertices, np.array(faces), np.array(uv),'crown',-1,flow[:,0]*radii,
                dict(group='scalp',parent=bp['scalp']['attachment']))


def construct(doc):
    bp = doc['blueprint']
    validate(bp)
    controls = bp['controls']
    if controls['section'] < 5 or controls['segments'] < 6:
        raise ValueError('insufficient resolution')
    parts = {'cap': scalp(bp, doc['radii'])}
    for ring in doc.get('braids', []):
        if ring['parent'] not in parts:
            raise ValueError('missing braid parent')
        for j, strand in enumerate(braid(ring, controls['section'])):
            key = ring['id'] + str(j)
            if key in parts:
                raise ValueError('duplicate braid')
            parts[key] = strand
    for q in bp['locks']:
        fit = doc['fit'][q['id']]
        if fit['parent'] not in parts or q['id'] in parts:
            raise ValueError('order parents before children and use unique IDs')
        parts[q['id']] = lock(q, fit, controls)
    return parts


def followers(part, count, section, seed):
    """Stratified angular samples follow actual section rings, including twist."""
    rng = np.random.default_rng(seed)
    grid = part.vertices.reshape(-1, section, 3)
    for j in range(count):
        a = (j+rng.uniform(.13,.87))*section/count
        k = int(a)
        p = grid[:,k]*(1-a+k) + grid[:,(k+1)%section]*(a-k)
        t = np.linspace(0,1,len(p))
        yield p + (p-part.guide)*(.052*np.sin(np.pi*t))[:,None]


def groom(data, scalp_distance, max_offset, max_step):
    """Filter external NPZ followers in meters. Independent capsule QC still required."""
    for i, (a,b) in enumerate(zip(data['offsets'][:-1], data['offsets'][1:])):
        if data['guides'][i] or b-a < 3:
            continue
        p = data['points'][a:b]
        step = np.linalg.norm(np.diff(p,axis=0),axis=1)
        if (np.isfinite(p).all() and 0 < step.min() and step.max() < max_step
                and scalp_distance(p[0]) <= max_offset):
            yield p


def selected(doc, mode):
    """Return only the new parts. The caller retains source areas outside its edit mask."""
    if mode not in ('A', 'B', 'C'):
        raise ValueError('unknown reconstruction mode')
    if mode == 'A':
        return {}
    items = construct(doc)
    if mode == 'C':
        return items
    names = set(doc['partial'])
    if not names or not names.issubset(items):
        raise ValueError('select existing parts for the partial build')
    return {k:p for k,p in items.items() if k in names}


def distribution(bp, part, seed):
    settings = bp['controls']
    factor = bp['scalp']['mask'][bp['regions'].index(part.region)]
    n = round(settings['fibers_per_lock'] * factor)
    if part.anchor.get('closed') or part.layer < 0:
        raise ValueError('only open guide locks have two end sections')
    return followers(part, n, settings['section'], settings['seed'] + seed)
