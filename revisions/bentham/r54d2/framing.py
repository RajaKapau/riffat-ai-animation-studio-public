"""D1 camera layout. Unit frame coordinates, origin at upper left."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d


def local(points, cam):
    xyz = np.einsum('fij,fkj->fki', cam[:, 3:12].reshape(-1, 3, 3), points - cam[:, None, :3])
    xyz[:, :, 2] *= -1
    if xyz[:, :, 2].min() <= 0:
        raise ValueError('landmark behind camera')
    return xyz


def screen(points, cam, aspect, distance):
    xy = points[:, :, :2] * (cam[:, None, 12:13] / (points[:, :, 2:] + distance[:, None, None]))
    return .5 + (xy - cam[:, None, 13:]) * [1 / aspect, -1]


def envelope(head, cam, aspect, distance):
    out = []
    for start in range(0, len(head), 32):
        i = slice(start, start + 32)
        p = screen(head[i], cam[i], aspect, distance[i])
        out.append(np.c_[p.min(1), p.max(1)])
    return np.vstack(out)


def fit_distance(head, hips, cam, cu, height):
    # For each head vertex and hip joint require
    # f * (head_y / (head_z + d) - hip_y / (hip_z + d)) <= height.
    # The largest positive quadratic root satisfies all pairs in every CU.
    distance = 0.
    for i in np.flatnonzero(cu):
        y, z = head[i, :, 1:].T
        scale = cam[i, 12] / height
        for _, h, k in hips[i]:
            b = z + k - scale * (y - h)
            c = z * k - scale * (y * k - h * z)
            root = (.5 * (np.sqrt(np.maximum(0, b * b - 4 * c)) - b)).max()
            distance = max(distance, float(root))
    return distance


def compose(head, hip, cam, kind, cfg, variant):
    cu, nc = kind == 'CU', kind == 'NC'
    distance = fit_distance(head, hip, cam, cu, variant['max_span'])
    d = distance * cu
    fade = np.zeros(len(cam))
    shots = cfg['shots']
    for (_, end, _), (start, _, _) in zip(shots, shots[1:]):
        t = np.arange(1, start - end) / (start - end)
        smooth = t * t * (3 - 2 * t)
        d[end:start-1] = d[end-1] + (d[start-1] - d[end-1]) * smooth
        fade[end:start-1] = np.sin(np.pi * t) ** 2
    aspect = cfg['aspect']
    box = envelope(head, cam, aspect, d)
    xy = screen(hip, cam, aspect, d)
    mid = xy[:, :, 0].mean(1)
    half = np.ptp(xy[:, :, 0], axis=1) * variant['hip_width_fraction'] * .5
    left = np.minimum(mid - half, box[:, 0])
    right = np.maximum(mid + half, box[:, 2])
    # Retain the D1 pan. Use one framing offset per shot, then softly
    # correct the edges at extreme poses. No tracking of individual beats.
    shift = np.zeros((len(cam), 2))
    floor = xy[:, :, 1].max(1)
    for a, b, tag in shots:
        if tag == 'CU':
            s = slice(a-1, b)
            shift[s, 0] = .5 - np.median((left[s] + right[s]) * .5)
            shift[s, 1] = variant['lower_hip_y'] - np.median(floor[s])
    known = np.flatnonzero(cu | nc)
    for v in shift.T:
        v[:] = np.interp(np.arange(len(cam)), known, v[known])
    shift[:, 0] += fade * (.5 - (left + right) * .5 - shift[:, 0])
    shift[:, 1] += fade * (.12 - box[:, 1] - shift[:, 1])
    margin = cfg['head_margin']
    low = margin - box[:, :2]
    high = 1 - margin - box[:, 2:]
    if np.any(low > high):
        raise ValueError('head cannot fit')
    shift = gaussian_filter1d(shift.clip(low, high), cfg['smoothing_frames'], axis=0, mode='nearest')
    shift = shift.clip(low, high)
    shift[nc] = 0
    out = cam.copy()
    out[:, :3] += cam[:, 9:12] * d[:, None]
    out[:, 13:] += shift * [-aspect, 1]
    assert np.array_equal(out[nc], cam[nc]) and np.array_equal(out[:, 3:13], cam[:, 3:13])
    return out, distance, box + shift[:, [0, 1, 0, 1]]


def evaluate(p, mask):
    box = p['head'][mask]
    result = {'frames': int(mask.sum()), 'head_out': int(((box < 0) | (box > 1)).any(1).sum())}
    for key in ['hips', 'wrists', 'eyes']:
        v = p[key][mask]
        valid = ((v >= 0) & (v <= 1)).all(2)
        result[key + '_both_in'] = int(valid.all(1).sum())
        result[key + '_any_in'] = int(valid.any(1).sum())
        result[key + '_median_y'] = float(np.median(v[:, :, 1]))
    result['head_height'] = float(np.median(box[:, 3] - box[:, 1]))
    result['lower_hip_y_p05_p50_p95'] = np.percentile(p['hips'][mask, :, 1].max(1), [5, 50, 95]).tolist()
    return result


def audit_gaze(w, source_path, pose, mesh, geometry, cameras, kind):
    """Optional D1 depth check. Requires the trusted C.1 sight library."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'r54c1'))
    from observe import Visibility, separation
    from direction import config

    vis = Visibility(w, dict(geometry), config())
    rest = np.load(source_path)['rest']
    look = pose[:, 1:3, :3, :3] @ rest[1:3, :3, :3].transpose(0, 2, 1) @ [0, -1, 0]
    data = {}
    for idx, cam in enumerate(cameras):
        hits = np.asarray([vis.read(mesh[i], c)[0] for i, c in enumerate(cam)])
        err = separation(look, cam[:, None, :3] - pose[:, 1:3, :3, 3])
        arm = np.isin(hits, [2, 3, 4])
        data[f'CU{idx}'] = {}
        for name in ['CU', 'turn', 'NC']:
            mask = kind == name
            data[f'CU{idx}'][name] = dict(
                gaze_deg=np.percentile(err[mask], [50, 95, 100]).tolist(),
                arm_face=(np.flatnonzero(mask & arm.any((1, 2))) + 1).tolist(),
                arm_eye=(np.flatnonzero(mask & arm[:, :2].any((1, 2))) + 1).tolist())
    (w / 'qc/gaze.json').write_text(json.dumps(data, indent=2))


def run(w, pose_path, source_path=None):
    cfg = json.loads(Path(__file__).with_name('camera.json').read_text())
    fit = np.load(w / 'fit.npz')
    cam = fit['cam']
    kind = np.full(len(cam), 'turn')
    for start, end, shot in cfg['shots']:
        kind[start-1:end] = shot
    assert np.array_equal(np.flatnonzero(kind != 'turn'), fit['good'])
    g = np.load(w / 'geometry.npz')
    v = np.load(w / 'A.npy', mmap_mode='r')
    ids = np.unique(g['tri'][np.isin(g['slots'], cfg['head_slots'])])
    head = local(v[:, ids], cam).astype(np.float32)
    pose = np.load(pose_path)['pose']
    names = list(g['names'])
    pelvis = pose[:, 10] @ np.linalg.inv(g['rest'][names.index(cfg['pelvis'])])
    joints = g['rest'][[names.index(n) for n in cfg['hips']], :, 3]
    points = dict(hips=(pelvis @ joints.T)[:, :3].transpose(0, 2, 1),
                  eyes=pose[:, 1:3, :3, 3], wrists=pose[:, [5, 8]][:, :, :3, 3])
    hip = local(points['hips'], cam)
    cameras, table, report = [], [], {}
    for tag, variant in [('CU0', None), *cfg['variants'].items()]:
        zero = np.zeros(len(cam))
        if variant:
            c, distance, box = compose(head, hip, cam, kind, cfg, variant)
        else:
            c, distance, box = cam, 0., envelope(head, cam, cfg['aspect'], zero)
        p = {k: screen(local(x, c), c, cfg['aspect'], zero) for k, x in points.items()}
        p['head'] = box
        report[tag] = {s: evaluate(p, kind == s) for s in ['CU', 'NC', 'turn']}
        report[tag]['dolly_m'] = distance
        print(tag, distance, report[tag]['CU'], report[tag]['turn'], flush=True)
        cameras.append(c)
        table.append(p)
    (w / 'qc').mkdir(exist_ok=True)
    np.savez(w / 'camera.npz', cam=np.stack(cameras))
    np.savez(w / 'qc/projections.npz', kind=kind, **{k: np.stack([row[k] for row in table]) for k in table[0]})
    (w / 'qc/camera.json').write_text(json.dumps(report, indent=2) + '\n')


    if source_path:
        audit_gaze(w, source_path, pose, v, g, cameras, kind)


if __name__ == '__main__':
    run(*map(Path, sys.argv[1:]))
