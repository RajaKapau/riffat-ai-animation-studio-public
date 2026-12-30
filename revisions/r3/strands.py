"""Passive secondary motion of welded hair islands in a Y-up, -Z front frame."""
import json
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np

_path = Path(__file__).resolve()
_spec = spec_from_file_location('_beam', _path.parents[1]/'r1'/'appendage.py')
beam = module_from_spec(_spec)
_spec.loader.exec_module(beam)
settings = json.loads(_path.with_suffix('.json').read_text())


def solve(kind, local, bind, islands, origins, orientations, pivot,
          root, tip, reference, fps, mm_per_unit):
    """Use unmodified R1 controls. Return local points and per-island frequencies.

    local is the existing pose with animated head transform removed, expressed
    about the bind pivot. Supply connected component labels after seam welding.
    Do not split a shell down a UV boundary or animate the two ear layers apart.
    """
    bind, local, islands = map(np.asarray, (bind, local, islands))
    root, tip, pivot = (np.asarray(v, float) for v in (root, tip, pivot))
    if (local.shape != (len(origins), len(bind), 3) or bind.shape != local.shape[1:]
            or not len(bind) or islands.shape != (len(bind),)
            or not all(np.isfinite(v).all() for v in (bind, local, islands, mm_per_unit))
            or mm_per_unit <= 0 or abs(tip[1]-root[1]) < 1.e-7):
        raise ValueError('bad strand inputs')
    f = (bind[:, 1]-root[1])/(tip[1]-root[1])
    ear = kind == 'ear'
    hz, damp, limit = np.asarray(reference)*(
        settings['ear_r1_multipliers'] if ear else 1.)
    share = 0 if ear else settings['card_share'][kind]

    def modes(end, frequency):
        return beam.inertial_modes(origins, orientations, root-pivot, end-pivot,
                                   fps, frequency, damp, limit,
                                   settings['ear_modes'] if ear else 3)

    base = np.broadcast_to(bind, local.shape) if ear else (
        bind+(local-bind)*beam._smooth(f/(.18 if kind == 'rear' else .26))[None, :, None])
    extra = beam.bend(base, root, tip, modes(tip, hz), f)-base
    rates = []
    if share:
        for label in np.unique(islands):
            idx = np.flatnonzero(islands == label)
            length = np.percentile(f[idx], 95)
            distal = bind[idx[f[idx] >= length]].mean(0)
            # Short cards recover faster. Preserve group coherence by blending
            # with the common modes and bounding each card's terminal lever.
            rate = hz*np.clip(1+.32*(1-length), *settings['frequency_range'])
            end = tip+.35*(distal-tip)
            end[1] = tip[1]
            part = base[:, idx]
            flex = beam.bend(part, root, end, modes(end, rate), f[idx])-part
            extra[:, idx] += share*(flex-extra[:, idx])
            rates.append(float(rate))
    if kind == 'bangs':
        # No additional inward swing. Ease the margin over the lower fringe.
        margin = settings['fringe_clearance_mm']/mm_per_unit
        extra[..., 2] = (np.minimum(extra[..., 2], 0.)-.24*abs(extra[..., 0])
                         - margin*beam._smooth((f-.18)/.55))
    if kind == 'side':
        sign = np.sign(root[0])
        cheek = .86*beam._smooth((base[..., 1]-tip[1]+20/mm_per_unit)/(88/mm_per_unit))
        extra[..., 0] -= cheek*sign*np.minimum(extra[..., 0]*sign, 0.)
        extra[..., 2] -= .22*abs(extra[..., 0])*cheek
    return base+extra, (rates or [float(hz)])
