"""Deterministic midnight celebration plate. Render *behind* the RGBA subject.

The design uses a 1080 x 1920 reference canvas and frame numbers on the
source timeline. Each layer is sampled analytically, including ballistic
spark trails and fluttering foil. No sound tracking or temporal cache.
"""
import argparse
from dataclasses import dataclass
from math import cos, exp, pi, sin, tau
from pathlib import Path
import random

import cv2
import numpy as np

# RGB in display space. The output should use an sRGB image sequence.
GOLD = (255, 211, 128)
PALE = (255, 242, 198)
ICE = (149, 225, 255)
COLORS = (GOLD, PALE, ICE, (247, 166, 111))


@dataclass(frozen=True)
class Cues:
    bite: int = 141
    reaction: int = 156
    leap: int = 184
    finale: int = 202

    def __post_init__(self):
        if not 0 < self.bite < self.reaction < self.leap < self.finale:
            raise ValueError("Expected four chronological event anchors")


def pulse(t, peak, width):
    return exp(-((t-peak)/width)**2)


def pt(x, y):
    return round(x), round(y)


def color(c, amount):
    return tuple(max(0, min(255, round(v*amount))) for v in c)


def line(img, a, b, rgb, thickness=1):
    cv2.line(img, pt(*a), pt(*b), rgb, thickness, cv2.LINE_AA)


def bloom(img, x, y, radius, rgb):
    h, w = img.shape[:2]
    i, j = pt(x, y)
    x0, x1 = max(0, i-radius), min(w, i+radius+1)
    y0, y1 = max(0, j-radius), min(h, j+radius+1)
    if x0 >= x1 or y0 >= y1:
        return
    yy, xx = np.ogrid[y0:y1, x0:x1]
    a = np.maximum(1-((xx-x)**2+(yy-y)**2)/radius**2, 0)**3
    patch = img[y0:y1, x0:x1]
    cv2.add(patch, np.uint8(a[..., None]*rgb), dst=patch)


def star(img, x, y, size, rgb, angle=0.):
    points = []
    for i in range(8):
        a = angle + i*pi/4
        r = size if i % 2 == 0 else size*.21
        points.append(pt(x+cos(a)*r*.76, y+sin(a)*r))
    cv2.fillPoly(img, [np.int32(points)], rgb, cv2.LINE_AA)


def medallion(img, x, y, size, t):
    """Hanging faceted star with filigree, glints and beaded chain."""
    chain = (215, 181, 122)
    line(img, (x, 0), (x, y-size), chain, 2)
    for i in range(3):
        cy = round(y-size-20-14*i)
        cv2.circle(img, (round(x), cy), 5-i, PALE, -1, cv2.LINE_AA)
    sk = .82+.17*cos(t)
    ring = [pt(x+sk*size*cos(a), y+size*sin(a)) for a in (0, pi/2, pi, 3*pi/2)]
    cv2.polylines(img, [np.int32(ring)], True, chain, 2, cv2.LINE_AA)
    bloom(img, x, y, int(1.55*size), (107, 70, 32))
    star(img, x, y, .64*size, chain, pi/4)
    star(img, x, y, .92*size, GOLD)
    star(img, x, y, .55*size, PALE)
    cv2.circle(img, pt(x, y+size+14), 4, PALE, -1, cv2.LINE_AA)


class Festive:
    def __init__(self, seed=2027, cues=Cues()):
        self.cues = cues
        rng = random.Random(seed)
        self.dust = [(rng.uniform(0, 1080), rng.uniform(0, 1920), rng.uniform(0, tau),
                      rng.choice(COLORS), rng.random()) for _ in range(660)]
        self.foil = [(rng.choice([-1, 1]), rng.random(), rng.random(), rng.random(),
                      rng.uniform(0, tau), rng.choice(COLORS)) for _ in range(122)]
        self.rays = [(rng.uniform(.52, 1.), rng.uniform(-.06, .06), rng.random())
                     for _ in range(46)]
        self.base = self._background(rng)

    @staticmethod
    def _background(rng):
        # Soft atmospheric lighting and lens bokeh in a deliberately distant plane.
        y, x = np.ogrid[0:1920:480j, 0:1080:270j]
        sky = np.full((480, 270, 3), (5., 12., 34.))
        for a, b, rx, ry, rgb in [
                (565, 660, 470, 520, (26, 61, 112)),
                (295, 210, 550, 375, (3, 29, 50)),
                (1120, 310, 305, 500, (38, 39, 70)),
                (10, 800, 334, 520, (0, 30, 54)),
                (700, 1710, 700, 320, (16, 44, 75)),
                (35, 1725, 215, 280, (97, 57, 33)),
                (1110, 1690, 230, 315, (95, 54, 37))]:
            sky += np.exp(-((x-a)/rx)**2-((y-b)/ry)**2)[..., None]*rgb
        for _ in range(150):
            a, b = rng.uniform(0, 1080), rng.uniform(0, 1920)
            if 220 < a < 860 and b < 1550:
                continue
            r = rng.uniform(8, 45)
            disk = np.clip(1.5-((x-a)**2+(y-b)**2)/(r*r), 0, 1)
            sky += rng.uniform(.012, .17)*disk[..., None]*rng.choice(COLORS)
        bg = cv2.resize(np.uint8(np.minimum(sky, 255)), (1080, 1920), interpolation=cv2.INTER_CUBIC)
        # Silk-like lines sweep around the lower corners.
        for i in range(14):
            t = np.arange(1080)
            ypos = 1820+6*i-(t-535)**2*(.0009+.00006*i)+np.sin(t*.006+.18*i)*31
            pts = np.int32(np.stack((t, ypos), axis=1))
            cv2.polylines(bg, [pts], False, (176, 144, 93) if i in (0, 13) else (86, 96, 121), 1, cv2.LINE_AA)
        return bg

    def _dial(self, img, t, intensity):
        center = (540, 677)
        for r, c, w in [(623, (167, 145, 103), 2), (614, (213, 181, 123), 1),
                        (575, (133, 133, 135), 1)]:
            cv2.ellipse(img, center, (r, r), 0, 192, 348, c, w, cv2.LINE_AA)
        for i in range(-36, 37):
            a = i*pi/90
            dx, dy = sin(a), -cos(a)
            def radial(r):
                return center[0]+dx*r, center[1]+dy*r
            hi = pulse(i, -38+(t*1.3 % 76), 3)
            major = i % 5 == 0
            line(img, radial(608), radial(584 if major else 599),
                 color(PALE, (.88 if major else .56)+hi*.28), 3 if major else 1)
            if major:
                star(img, *radial(559), 10 if i else 18, GOLD)
        for j in range(5):
            a = -2.15+(t*.005+j*tau/5)
            dx, dy = cos(a), sin(a)
            star(img, center[0]+dx*635, center[1]+dy*635, 13, PALE, a)
        for i, (x, y, size) in enumerate([(65, 332, 39), (168, 169, 24),
                                           (913, 213, 35), (1021, 384, 23)]):
            medallion(img, x, y+6*sin(t*.032+i*2), size, t*.038+i)
        bloom(img, 540, 86, 108, color(GOLD, .23+intensity*.12))
        star(img, 540, 78, 34, PALE)

    def _burst(self, img, x, y, age, radius, rgb):
        if not 0 <= age < 40:
            return
        f = age/40
        life = (1-f)**1.4
        # Accumulate into a local glow plate. A fading trail cannot darken the sky.
        x0, y0 = max(0, x-radius-6), max(0, y-radius-6)
        patch = img[y0:y+radius+95, x0:x+radius+6]
        img = np.zeros_like(patch)
        x, y = x-x0, y-y0
        bloom(img, x, y, 117, color(rgb, .68*exp(-f*14)))
        for i, (speed, jitter, phase) in enumerate(self.rays):
            a = i*tau/len(self.rays)+jitter
            def pos(u):
                s = radius*speed*(1-exp(-3.7*u))
                return x+cos(a)*s, y+sin(a)*s+u*u*85
            head = pos(f)
            c = PALE if i % 4 == 0 else rgb
            if i % 2:
                line(img, pos(max(0, f-.11)), head, color(c, .9*life), 2)
            cv2.circle(img, pt(*head), 2, color(c, life*(.9+.4*sin(10*f+phase*tau))), -1, cv2.LINE_AA)

        cv2.add(patch, img, dst=patch)

    def frame(self, index):
        if not isinstance(index, int) or index < 0:
            raise ValueError("Provide a nonnegative frame number")
        img = self.base.copy()
        c = self.cues
        t = index
        level = .25*pulse(t, c.bite, 9)+.55*pulse(t, c.reaction, 9)+pulse(t, c.finale, 18)
        self._dial(img, t, level)
        for x, y, phase, rgb, z in self.dust:
            b = .5+.5*cos(phase*3+t*(.037+.034*z))
            px = x+sin(phase+t*.022)*14
            py = (y-t*(.13+.65*z)+35) % 1990-35
            # Fade towards the prop band without switching particles on/off.
            if 750 < py < 1420 and 0 <= px < 1080:
                y_fade = min((py-750)/70, (1420-py)/70, 1)
                x_fade = min(px/95, (1080-px)/95, 1)
                shade = y_fade*x_fade
                if shade == 1:
                    continue
                local = self.base[min(round(py), 1919), min(round(px), 1079)]
                rgb = tuple((1-shade)*v+shade*float(k) for v,k in zip(rgb,local))
                b *= 1-shade
            if z > .93:
                bloom(img, px, py, 44, color(rgb, .12+.23*b))
                star(img, px, py, 5+b*9, color(rgb, .70+.36*b))
            else:
                cv2.circle(img, pt(px, py), 1+int(z>.7), color(rgb, .4+.45*b), -1, cv2.LINE_AA)
        for x, y, start, span, rgb in [
                (85, 614, c.reaction-4, 159, GOLD), (971, 530, c.reaction+2, 154, ICE),
                (1007, 780, c.leap, 140, GOLD), (136, 410, c.finale-2, 233, GOLD),
                (971, 477, c.finale+2, 241, PALE), (128, 741, c.finale+12, 183, ICE),
                (986, 216, c.finale+16, 152, GOLD)]:
            self._burst(img, x, y, t-start, span, rgb)
        for i, (side, x, y, z, phase, rgb) in enumerate(self.foil):
            if i < 64:
                age = t-c.finale+5
                if age < 0:
                    continue
                px = 540+side*(620-age*(4+x*10))
                py = 1525-(32+35*y)*age+.64*age*age
            else:
                px = 540+side*(352+182*x)
                py = (y*2010+t*(2+z*4)) % 2010-45
            px += 39*sin(phase+t*.057)
            if not -28 < px < 1108 or not -28 < py < 1948:
                continue
            angle = phase+t*.067
            flip = sin(angle*1.6)
            size = 5+z*12
            rect = cv2.boxPoints(((px, py), (2+abs(flip)*size*.43, size*1.66), angle*180/pi))
            cv2.fillConvexPoly(img, np.int32(rect), color(rgb, .78+.22*flip), cv2.LINE_AA)
        return img


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=Path)
    parser.add_argument('--frames', type=int, default=240)
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    cv2.setNumThreads(1)
    template = Festive()
    for i in range(args.frames):
        path = args.directory / f'{i:04d}.jpg'
        if path.exists():
            raise FileExistsError(path)
        if not cv2.imwrite(str(path), template.frame(i)[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95]):
            raise IOError(path)
