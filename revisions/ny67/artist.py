"""Translate opt-in artist controls into local simulation inputs."""
import numpy as np

from elastic_relative import volume_ratio


def local_options(profile):
    size, shape = profile['body_size'], profile['body_shape']
    flex, lift = profile['elastic_flexibility'], profile['vertical_bounce']
    local = profile['calibration']['local']
    if (profile['schema'] != 'artist_controls/v1'
            or shape['scale_version'] != size['scale_version']
            or not shape['preserve_original_contour']
            or size['baseline_level'] != 5 or shape['baseline_level'] != 5
            or lift['scale'] != 'historical_1_to_5'
            or flex['scale_version'] != 'dev_02_1'
            or not lift['enabled'] or not flex['enabled']
            or flex['selected_level'] not in range(1, 11)
            or lift['selected_level'] not in (3, 4)):
        raise ValueError('unsupported controls for the coupled solver')
    ratio = volume_ratio(size['selected_level'], shape['selected_level'], size['scale_version'])
    if ratio != size['target_volume_ratio']:
        raise ValueError('size and target volume do not match')
    return dict(size=size['selected_level'], shape=shape['selected_level'],
                bounce=lift['selected_level'], fps=profile['motion']['fps'],
                config=dict(reference_radius=local['reference_radius'],
                            elastic_flexibility=flex['selected_level']))


def facial_targets(channels, aliases, resolve, vertices, lower_lid, ratio):
    """Resolve group deltas before masking. No renormalization across channels."""
    if not np.isfinite(ratio) or ratio < 0:
        raise ValueError('invalid source intensity')
    keys, curves = [], []
    for source, curve in channels.items():
        delta = np.array(resolve(aliases.get(source, source)), copy=True)
        if delta.shape != vertices.shape or not np.isfinite(delta).all():
            raise ValueError('invalid shape')
        if source == lower_lid['source']:
            if lower_lid['vertical'] != 'absolute_up':
                raise ValueError('unsupported lid rule')
            delta[vertices[:, 1] > lower_lid['mask_max_bind_y']] = 0
            delta[:, 1] = abs(delta[:, 1])
        keys.append(delta)
        curves.append(np.asarray(curve).reshape(-1))
    curves = np.stack(curves, axis=1)*ratio
    if not np.isfinite(curves).all():
        raise ValueError('invalid facial curves')
    return np.stack(keys), curves
