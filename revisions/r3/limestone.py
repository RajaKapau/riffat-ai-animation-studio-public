"""Reproducible studio plate in display RGB with a soft arch shadow."""
import numpy as np
from PIL import Image

try:
    import cv2
except ImportError:
    cv2 = None


def limestone(height=1920, width=1080, seed=67):
    if min(height, width) < 32:
        raise ValueError('plate dimensions too small')
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:height, 0:width].astype('f')
    x /= width
    y /= height

    def noise(rows, cols):
        field = rng.standard_normal((rows, cols), dtype=np.float32)
        # The production plate uses OpenCV. Pillow permits offline calibration
        # on the standard test stack with a different bicubic kernel.
        if cv2 is None:
            return np.asarray(Image.fromarray(field).resize(
                (width, height), Image.Resampling.BICUBIC))
        return cv2.resize(field, (width, height), interpolation=cv2.INTER_CUBIC)

    def soft(distance, feather):
        w = np.clip(.5 + distance/feather, 0., 1.)
        return w*w*(3.-2.*w)

    pore = noise(height, width)
    grain = 1.8*noise(11, 8) + 1.1*noise(31, 14) + noise(241, 38)*.9
    grain += 1.1*noise(height//3, width//3) + 1.6*pore - 9*np.maximum(0., -pore-2)
    radius = np.hypot(x-.32, np.minimum(0., y-.42)*height/width)
    arch = soft(radius-.57, .085)*.67 + soft(radius-.65, .038)*.33
    light = soft(.41+.65*x-y, .15)
    value = 219. + 19*light - 24*arch - 16*y + 9*x - 24*(x-.48)**2 + grain
    tint = np.array([5., 2., -5.], 'f') + arch[..., None]*[-4, -2, 2]
    return np.clip(value[..., None]+tint, 0, 255).astype('uint8')


def overlay(background, festive):
    """Reconstruct partial edge coverage from a white-backed coloured plate."""
    if background.shape != festive.shape or festive.shape[-1] != 3:
        raise ValueError('aligned RGB plates required')
    coverage = np.clip((255.-festive.min(2).astype('f'))/133., 0., 1.)
    return np.clip(festive - (255.-background)*(1.-coverage[..., None]), 0, 255).astype('uint8')
