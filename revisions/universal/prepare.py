"""Opt-in preparation only. Deliver native shape keys to the existing render stage."""
import os
from pathlib import Path
import json
import subprocess
import sys
import tempfile

import numpy as np

HERE = Path(__file__).resolve().parent


def solve(folder):
    from elastic3d import simulate, deform
    with np.load(folder/'capture.npz', allow_pickle=False) as d:
        policy = json.loads((folder/'settings.json').read_text())
        centers, params = policy['centers'], policy['parameters']
        offsets = simulate(d['location'], d['rotation'], d['dt'].item(), centers, params)
        samples = deform(d['basis'], d['triangles'], centers, offsets, params,
                         anchors=d.get('anchors'))
    np.save(folder/'bake.npy', samples, allow_pickle=False)


def prepare(obj, profile, *, python=None, carrier=None, bone=None, frames=None):
    """Return a new linked candidate or None, plus the audit. Never replace the source.

    Use a single closed shell in the same bind coordinates as the rigid carrier.
    Supply an explicit trusted venv Python when elasticity is enabled.
    """
    surface, elastic = profile['surface'], profile['elastic']
    if any(type(p.get('enabled')) is not bool for p in (surface, elastic)):
        raise ValueError('Each capability requires an explicit boolean')
    if not surface['enabled'] and not elastic['enabled']:
        return None, {}
    import bpy
    from bake import basis, capture, bake_copy
    from surface_integrity import repair_copy
    if obj.type != 'MESH' or obj.mode != 'OBJECT':
        raise ValueError('Expected mesh in object mode')
    scene = bpy.context.scene
    if elastic['enabled']:
        if not python or not Path(python).is_absolute() or carrier is None:
            raise ValueError('Specify the trusted Python path and primary carrier')
        if not isinstance(frames, range) or frames.step != 1 or len(frames) < 3:
            raise ValueError('Use a contiguous range with at least three samples')
        pos, rot = capture(scene, carrier, frames, bone)
        obj.data.calc_loop_triangles()
        tri = np.array([tuple(f.vertices) for f in obj.data.loop_triangles])
        extra = {}
        if elastic.get('anchor_group') is not None:
            group = obj.vertex_groups[elastic['anchor_group']].index
            extra['anchors'] = np.array([next((g.weight for g in v.groups if g.group == group), 0.)
                                         for v in obj.data.vertices])
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder/'settings.json').write_text(json.dumps(elastic, allow_nan=False))
            np.savez(folder/'capture.npz', basis=basis(obj), triangles=tri, location=pos,
                     rotation=rot, dt=scene.render.fps_base / scene.render.fps, **extra)
            env = {k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME')}
            subprocess.run([python, HERE/'prepare.py', folder], check=True, env=env)
            samples = np.load(folder/'bake.npy', allow_pickle=False)
    candidate, audit = repair_copy(obj, surface) if surface['enabled'] else (None, {})
    if elastic['enabled']:
        result = bake_copy(candidate if candidate is not None else obj, samples, frames.start)
        return result, audit
    if candidate is not None:
        bpy.context.collection.objects.link(candidate)
    return candidate, audit


if __name__ == '__main__':
    if sys.argv[1:2] == ['--elastic-backend']:
        sys.path.insert(0, str(HERE.parent/'phy06'))
        from runner06 import main
        main()
    else:
        solve(Path(sys.argv[1]))
