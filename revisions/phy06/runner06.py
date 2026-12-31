"""Separate CPU preparation stage. Only publish a result after a fresh reload."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
from motion06 import HZ, STOP, SECONDS, motion
from skin06 import skin, pre_skin

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'phy05'))
from base import p3, qc, f, REFERENCE, resolve, evaluate, certify, area, internal
from pipeline import fixture, check_profile, TO_BLENDER, convert
from transfer import binding, surface, costume

BLENDER = HERE.parent/'phy05'/'blender05.py'


def stage(root, mode):
    subprocess.run(['blender', '-b', '-t', '2', '--factory-startup', '--disable-autoexec',
                    '--python-exit-code', '1', '--python', str(BLENDER), '--',
                    str(root), 'weighted-'+mode], check=True,
                   env=dict(os.environ, BLENDER_USER_CONFIG=str(root/'config')))


def synthetic(root):
    fixture(root)
    p, r = motion()
    with np.load(root/'source.npz') as src:
        data = dict(src)
    data.update(p=p@TO_BLENDER.T, r=TO_BLENDER@r@TO_BLENDER.T)
    np.savez(root/'source.npz', **data)
    stage(root, 'fixture')
    return root/'input.blend'


def check_panel(rest, posed, faces):
    # Registered sheets must remain front-facing in the local XY projection.
    def signed_area(points):
        a, b, c = np.moveaxis(points[..., faces, :2], -2, 0)
        u, v = b-a, c-a
        return u[..., 0]*v[..., 1]-u[..., 1]*v[..., 0]
    if not np.isfinite(posed).all() or (signed_area(rest)*signed_area(posed) <= 0).any():
        raise ValueError('collapsed or inverted front panel')


def transfer(src, m, d):
    x = src['bind']
    base, linear = skin(x, src['bind_weights'], src['bind_matrices'])
    cloth, outer = skin(src['cloth'], src['cloth_weights'], src['cloth_matrices'])
    group = src['groups']
    if (x[group == 0, 0].mean() >= x[group == 1, 0].mean()
            or np.any(np.ptp(group[src['tri']], axis=1))):
        raise ValueError('require separate regions ordered along X')
    result = np.zeros_like(base)
    rows = []
    ref = p3.prev.old.ref
    for side in (0, 1):
        ids = np.flatnonzero(group == side)
        pin = src['pins'][ids]
        tri = src['tri'][group[src['tri'][:, 0]] == side]
        tri = np.searchsorted(ids, tri)
        w, scale, o, center = binding(m, side, x[ids], tri, pin)
        delta = (w @ d[:, m.ids[side]])*scale
        posed = base[:, ids]
        if (np.linalg.det(posed[:, tri]-o) <= 0).any():
            raise ValueError('inverted skin before transfer')
        target = ref._volumes(posed, o[None], [tri])
        mode = (posed-o)*(~pin)[:, None]
        delta = ref._correct(posed, target, o[None], [tri], [mode], delta)
        final = posed + delta
        row = surface(x[ids], final, tri)
        row.update(volume_error_pct=100*abs(ref._volumes(final, o[None], [tri])/target-1).max(),
                   inversions=int((np.linalg.det(final[:, tri]-o) <= 0).sum()),
                   pin_mm=1000*internal.peak(delta[:, pin]), center=center,
                   scale=scale, vertices=len(ids), pins=int(pin.sum()))
        if row['inversions'] or row['pin_mm'] > 1e-8 or row['volume_error_pct'] > 1e-5:
            raise ValueError(row)
        rows.append(row)
        result[:, ids] = delta
    # Registered panels follow their own skeleton. Correct relative to the posed body.
    panel, idx, report = costume(x, base + result - x, src['cloth'], src['faces'])
    check_panel(src['cloth'], panel+src['cloth'], src['faces'])
    report['inversions'] = 0
    panel = panel + src['cloth'] - cloth
    return dict(core=result, outer=panel, ids=idx, bind_posed=base, cloth_posed=cloth,
                core_key=pre_skin(linear, result), outer_key=pre_skin(outer, panel)), dict(
                    regions=rows, panel=report, mixed_vertices={
                        k:int(((src[k+'_weights'] > 0).sum(1) > 1).sum()) for k in ('bind','cloth')})


def signal(m, d, stop):
    trace = d[:, f.center(m)]
    amplitude = 1000*np.linalg.norm(trace, axis=1)
    above = np.flatnonzero(amplitude > .05*amplitude.max())
    settle = None
    if stop is not None and len(above) and above[-1]+1 <= len(d)-HZ//4:
        settle = max(0., (int(above[-1])+1)/HZ-stop)
    # Also measure recovery against the last stride to avoid early-impulse bias.
    stride_settle = None
    if stop is not None:
        local_peak = amplitude[round((stop-2)*HZ):round(stop*HZ)].max()
        tail = np.flatnonzero(amplitude[round(stop*HZ):] > .05*local_peak)
        if local_peak > 1e-8 and (not len(tail) or tail[-1]+1 <= (len(d)-round(stop*HZ)-HZ//4)):
            stride_settle = (int(tail[-1])+1)/HZ if len(tail) else 0.
    return dict(center_peak_mm=amplitude.max(), settle_s=settle, stride_settle_s=stride_settle,
                regions=qc.regions(m, 0, d, HZ))


def solve(src, backend, levels, extreme, stop):
    m = p3.prev.Fixture()
    p, r = convert(src['bones'], HZ)
    start = time.process_time()
    report = dict(backend=backend)
    if backend == 'legacy':
        if levels is not None or extreme:
            raise ValueError('Dual-Scale controls cannot override Legacy')
        g = p3.prev.Legacy().solve(m, p, r, HZ)
        raw = qc.geometry(m, g)
        report.update(legacy_level=p3.prev.CFG['legacy_level'], before_external_contact=raw)
        # elastic20 delegates collision to the caller. Never hide raw geometry errors.
        qc.check(dict(raw, penetration_mm=0.))
        if raw['penetration_mm'] > 0:
            x = m.bind+g
            p3.contact(m, x)
            g = p3.restore_volume(m, x)
        u = np.zeros_like(g)
    elif backend == 'dual-scale':
        resolve(m, levels, extreme=extreme)
        field = p3.Coupled().solve(m, p, r, HZ)
        g, u, profile = evaluate(m, field, HZ, levels, extreme=extreme)
        report.update(profile=profile)
    else:
        raise ValueError('unsupported backend')
    report['solver_cpu_s'] = time.process_time()-start
    if backend == 'dual-scale':
        report.update(residual=signal(m, u, stop), effective_area_mm2=area(m, u))
    report['proxy'] = certify(m, g, u)
    if not all(v['safe'] for v in report['proxy'].values()):
        raise ValueError(report)
    d = g+u
    report.update(general=signal(m, g, stop),
                  step_mm=1000*internal.peak(np.diff(d, axis=0)),
                  second_difference_mm=1000*internal.peak(np.diff(d, n=2, axis=0)),
                  tail_mm=1000*internal.peak(d[-HZ//4:]))
    start = time.process_time()
    payload, report['transfer'] = transfer(src, m, d[::4])
    report['transfer_cpu_s'] = time.process_time()-start
    report['bake_step_mm'] = 1000*internal.peak(np.diff(payload['core'], axis=0))
    return payload, report


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def prepare(root, source, digest, subject, backend, levels, extreme=False, stop=None):
    if sha(source) != digest:
        raise ValueError('input does not match reviewed SHA-256')
    root.mkdir()
    (root/'input.txt').write_text(str(source.resolve()))
    stage(root, 'extract')
    meta = json.loads((root/'rig.json').read_text())
    check_profile(meta)
    if meta['subject'] != subject:
        raise ValueError('review and scene disagree')
    with np.load(root/'mesh.npz') as archive:
        payload, report = solve(dict(archive), backend, levels, extreme, stop)
    np.savez(root/'payload.npz', **payload)
    if sha(source) != digest:
        raise ValueError('changed after extraction')
    stage(root, 'bake')
    stage(root, 'reload')
    for mode in ('bake', 'reload'):
        report[mode] = json.loads((root/(mode+'.json')).read_text())
    report.update(input_sha256=digest, subject=subject, status='PASS',
                  candidate_sha256=sha(root/'candidate.blend'))
    p3.dump(root/'verified.json', report)
    return report


def compare(root):
    root.mkdir()
    source = synthetic(root)
    digest = sha(source)
    report = dict(schema='PHY06-07/1', scope='synthetic only', character='PENDING',
                  hz=HZ, fps=30, seconds=SECONDS, final_stop_s=STOP)
    for name, backend, levels in [('A', 'legacy', None), ('B', 'dual-scale', REFERENCE)]:
        report[name] = prepare(root/name, source, digest, 'synthetic_fixture', backend, levels, stop=STOP)
    with np.load(root/'A/mesh.npz') as a, np.load(root/'B/mesh.npz') as b:
        for key in a:
            np.testing.assert_array_equal(a[key], b[key])
    p3.dump(root/'comparison.json', report)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('--elastic-backend', choices=('legacy', 'dual-scale'), required=True)
    cli.add_argument('--input', type=Path, required=True)
    cli.add_argument('--verified-sha256', required=True)
    cli.add_argument('--subject', choices=('synthetic_fixture', 'verified_adult'), required=True)
    cli.add_argument('--levels', nargs=3, metavar=('GMI','IMI','IMA'))
    cli.add_argument('--allow-extreme', action='store_true')
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    levels = None
    if args.levels:
        levels = {k:('OFF' if v=='OFF' else int(v))
                  for k,v in zip(('GMI','IMI','IMA'), args.levels)}
    elif args.elastic_backend == 'dual-scale':
        levels = REFERENCE
    prepare(args.output.resolve(), args.input, args.verified_sha256, args.subject,
            args.elastic_backend, levels, args.allow_extreme)


if __name__ == '__main__':
    compare(Path(sys.argv[1]).resolve())
