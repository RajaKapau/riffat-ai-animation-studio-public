"""Carrier-local, layered inertia with paired closed volume proxies.

The caller supplies two ordered local centers, driver stencils, primary
skeleton samples, continuous mobility and layer delay in source frames.
Never feed an already deformed motion into the inertial solver.
"""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import numpy as np

_spec = spec_from_file_location('_relative',
    Path(__file__).resolve().parents[1]/'ny67/elastic_relative.py')
ref = module_from_spec(_spec)
_spec.loader.exec_module(ref)


def stencil_weights(bind, drivers, gate, config):
    """Smooth union of overlapping compact radial supports, bounded by pinning."""
    c = ref._settings(config)
    pin = ref._level(config)['pin_resistance']
    d = np.linalg.norm(bind[:, None] - drivers, axis=-1) / c['radius']
    kernel = np.maximum(0, 1-d*d)**c['falloff']
    coverage = 1-np.prod(1-kernel, axis=1)
    response = coverage * gate/(gate + pin*(1-gate))
    return kernel * (response / np.maximum(kernel.sum(1), 1e-15))[:, None]


def regional(x, bind, positions, rotations, centers, shells, drivers, gate,
             delay, config, *, volume_ratio, fps, bounce=None):
    """Use one vertical transfer on the inertial signal. None leaves Y intact.

    x is the primary mesh sequence in carrier coordinates. Bind coordinates
    and driver locations share that origin. Supply a verified explicit volume
    ratio, or 1.0 for a region with no static size change.
    """
    x, bind, centers, drivers, gate, delay = (
        np.asarray(a, float) for a in (x, bind, centers, drivers, gate, delay))
    if (x.shape != (len(positions), len(bind), 3) or bind.shape != (len(bind), 3)
            or centers.shape != (2, 3) or centers[0, 0] >= centers[1, 0]
            or len(shells) != 2 or gate.shape != (len(bind),) or delay.shape != gate.shape
            or not np.isfinite(volume_ratio) or volume_ratio <= 0
            or not np.isfinite(fps) or fps <= 0
            or any(not np.isfinite(v).all() for v in (x, bind, centers, gate, delay))
            or np.any((gate < 0) | (gate > 1) | (delay < 0) | (delay > 1))):
        raise ValueError('invalid regional controls')
    c = ref._settings(config)
    if len(c['planes']):
        raise ValueError('use external collision checks for layered surfaces')
    q = ref.simulate(positions, rotations, 1/fps, drivers, config)
    radius = config['reference_radius']
    if bounce is not None:
        q[..., 1] = ref.vertical(q[..., 1], radius, bounce)
    weights = stencil_weights(bind, drivers, gate, config)
    if np.any(weights.max(axis=0) <= 0):
        raise ValueError('uncovered driving point')
    side = ref.smooth(.5+(bind[:, 0]-centers[:, 0].mean())/(1.4*radius))
    start = ref._volumes(x, centers, shells)
    if np.any(start <= 0):
        raise ValueError('invalid proxy orientation')
    target = start*volume_ratio
    if volume_ratio == 1:
        scale = np.zeros_like(x)
    else:
        expand = (x-centers.mean(0))*gate[None, :, None]
        modes = [expand*(1-side[:, None]), expand*side[:, None]]
        scale = ref._correct(x, target, centers, shells, modes, (np.cbrt(volume_ratio)-1)*expand)
    sized = x + scale
    direct = weights @ q
    drive = direct + (direct[np.maximum(0,np.arange(len(x))-1)] - direct)*delay[:, None]
    radial = [(sized-c0)*(weights.sum(1)*share)[:, None]
              for c0,share in zip(centers, (1-side,side))]
    secondary = ref._correct(sized, target, centers, shells, radial, drive)
    if (not np.isfinite(secondary).all()
            or np.linalg.norm(secondary, axis=-1).max() > c['max_displacement']
            or np.any((secondary+scale)[:,gate==0])):
        raise ValueError('unsafe response')
    return scale, secondary


def leg_field(bind, hip_height, knee_height, centerline, radius, limits):
    """Paired leg gate, pinned at medial seam, hip joint and distal bindings.

    limits are the proximal/distal fractions of femur length that are exposed.
    centerline is a positive lateral distance, with mirror symmetry at X=0.
    """
    a, b = limits
    if not (hip_height > knee_height and 0 <= a < b <= 1 and radius > 0 and centerline > 0):
        raise ValueError('invalid anatomical envelope')
    t = ((hip_height-bind[:,1])/(hip_height-knee_height)-a)/(b-a)
    gate = ref.smooth(t/.40)*ref.smooth((1-t)/.35)
    gate *= ref.smooth(np.abs(bind[:,0])/(.47*radius))
    depth = np.hypot(np.abs(bind[:,0])-centerline, bind[:,2])
    return gate, .85*ref.smooth(depth/radius)*ref.smooth(t/.35)


def candidate_options(profile, candidate):
    """Read the shared settings and only allow vertical transfer per take."""
    size, shape = profile['body_size'], profile['body_shape']
    flex, motion = profile['elastic_flexibility'], profile['motion']
    take = profile['candidates'][candidate]
    lift = take['vertical_bounce']
    level = lift['selected_level']
    ratio = ref.volume_ratio(size['selected_level'], shape['selected_level'],
                             size['scale_version'])
    radius = profile['calibration']['local']['reference_radius']
    if (profile['schema'] != 'artist_controls/v2'
            or not set(take) <= {'vertical_bounce', 'shape_key_action'}
            or size['baseline_level'] != 5 or shape['baseline_level'] != 5
            or shape['scale_version'] != size['scale_version']
            or not shape['preserve_original_contour']
            or ratio != size['target_volume_ratio']
            or flex['scale_version'] != 'dev_02_1' or not flex['enabled']
            or type(flex['selected_level']) is not int
            or flex['selected_level'] not in range(1, 11)
            or lift['scale'] != 'historical_1_to_5'
            or lift['enabled'] is not (level is not None)
            or (level is not None and level not in (3, 4))
            or not np.isfinite(radius) or radius <= 0
            or not np.isfinite(motion['fps']) or motion['fps'] <= 0):
        raise ValueError('inconsistent regional controls')
    return dict(config=dict(reference_radius=radius,
                            elastic_flexibility=flex['selected_level']),
                volume_ratio=ratio, fps=motion['fps'], bounce=level)
