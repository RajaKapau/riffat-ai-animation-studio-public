"""Coordinate convention and conservative checks for a static fitted style."""
import numpy as np


def project(points, camera, principal):
    """Right-handed local points. Positive azimuth moves the camera towards +X."""
    a, e, x, y, scale, focal = camera
    if not np.isfinite(camera).all() or min(scale, focal) <= 0:
        raise ValueError('invalid calibration')
    a, e = np.deg2rad([a,e])
    c, h = np.cos(a), np.sin(a)
    g, l = np.cos(e), np.sin(e)
    result = np.asarray(points) @ np.array([[c,h,0],[h*l,-c*l,-g],[h*g,-c*g,l]]).T
    depth = 1 - result[:,2:] * scale / focal
    if np.any(depth <= 0):
        raise ValueError('point behind camera')
    result[:,:2] = (result[:,:2]*scale + np.array([x,y])-principal) / depth + principal
    return result


def score(expected, measured, visible):
    """Score only independent, reviewable pixels. Return None for an empty union."""
    if expected.shape != measured.shape or expected.shape != visible.shape:
        raise ValueError('align masks first')
    a = expected.astype(bool) & visible.astype(bool)
    b = measured.astype(bool) & visible.astype(bool)
    union = int((a | b).sum())
    intersection = int((a & b).sum())
    return dict(union=union, intersection=intersection,
                iou=intersection/union if union else None,
                excess=int((b & ~a).sum()), missing=int((a & ~b).sum()))


def compare(views, masks):
    """One fixed projection per reference, shared across all variants."""
    results = {}
    for name, view in views.items():
        if view.get('inferred'):
            continue
        results[name] = {
            key: score(view['mask'], candidate(view['camera']), view['visible'])
            for key, candidate in masks.items()
        }
    return results


def capsule(a, b, radius, distance, steps=6):
    """Bound continuous distance to a surface using its 1-Lipschitz property.

    A radius enclosing both endpoints covers linear radius interpolation.
    A near hit can therefore be a false positive for a tapered segment.
    """
    if not np.isfinite(radius) or radius <= 0 or steps < 0:
        raise ValueError('invalid capsule')
    mid = (a+b)*.5
    d = distance(mid)
    if d <= radius:
        return 'contact'
    if d > radius + np.linalg.norm(a-b)*.5:
        return 'clear'
    if not steps:
        return 'uncertain'
    l = capsule(a,mid,radius,distance,steps-1)
    if l == 'contact':
        return l
    r = capsule(mid,b,radius,distance,steps-1)
    return r if r != 'clear' else l


def mesh_checks(vertices, faces, uv):
    tri = vertices[faces]
    cross = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
    u, v = uv[:,1]-uv[:,0], uv[:,2]-uv[:,0]
    areas = u[:,0]*v[:,1]-u[:,1]*v[:,0]
    edges = np.vstack([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]])
    _, counts = np.unique(edges, axis=0, return_counts=True)
    return dict(faces=len(faces), vertices=len(np.unique(faces)),
                finite=bool(np.isfinite(tri).all() and np.isfinite(uv).all()),
                degenerate=int((np.linalg.norm(cross,axis=1)<1e-14).sum()),
                uv_flat=int((np.abs(areas)<1e-12).sum()),
                uv_outside=int(((uv<0)|(uv>1)).any(axis=(1,2)).sum()),
                repeated_directed_edges=int((counts>1).sum()))


def clear_path(points, radius, distance, margin=0.0, steps=6):
    """Drop the whole strand on uncertain or intersecting capsules."""
    points = np.asarray(points)
    if (points.ndim != 2 or points.shape[1] != 3 or len(points) < 2
            or not np.isfinite(points).all() or margin < 0 or radius <= 0):
        raise ValueError('invalid path')
    return all(capsule(a, b, radius + margin, distance, steps) == 'clear'
               for a,b in zip(points, points[1:]))
