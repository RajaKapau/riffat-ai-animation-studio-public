"""H1 / A comparison at 30 fps, plus a projection overlay on three stills."""
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

w, geometry, source = map(Path, sys.argv[1:])
sys.argv = ['render', str(geometry), str(source), 'library']
import render
from films import Film, stack, title
from stage import palette

render.colors[0] = tuple(bytes.fromhex(palette[0])[::-1])
out = w / 'review'
out.mkdir(exist_ok=True)
mesh = np.load(w / 'A.npy', 'r')
cam = np.load(w / 'camera.npz')['cam']
p = np.load(w / 'qc/projections.npz')
hips, head = p['hips'], p['head']
names = ['Asli', 'Sedikit', 'Seimbang', 'Maksimum']
video = Film(out / '03-Framing.mp4', 720, 1344)
sheets = []
teal, amber, white = (146, 145, 18), (15, 159, 255), (255, 249, 248)


def annotate(panel, k, i):
    def pt(xy):
        return tuple(np.rint(xy * [360, 640]).astype(int))

    box = head[k, i]
    for y in box[[1, 3]]:
        cv.line(panel, (0, int(y*640)), (20, int(y*640)), teal, 2)
        cv.line(panel, (340, int(y*640)), (359, int(y*640)), teal, 2)
    a, b = map(pt, hips[k, i])
    cv.line(panel, a, b, amber, 2, cv.LINE_AA)
    for xy in (a, b):
        if 0 <= xy[0] < 360 and 0 <= xy[1] < 640:
            cv.circle(panel, xy, 6, (44, 28, 23), -1, cv.LINE_AA)
            cv.circle(panel, xy, 4, amber, -1, cv.LINE_AA)
        else:
            edge = np.clip(xy, [10, 10], [349, 629])
            delta = xy - edge
            tail = edge - np.rint(22 * delta / np.linalg.norm(delta)).astype(int)
            cv.arrowedLine(panel, tuple(tail), tuple(edge), amber, 3, cv.LINE_AA, tipLength=.44)
    cv.rectangle(panel, (0, 0), (359, 639), (107, 93, 88), 2)


for start, stop in [(1, 63), (209, 268), (461, 520)]:
    for f in range(start, stop + 1):
        i = f - 1
        assert p['kind'][i] == 'CU'
        raw = [render.draw(mesh[i], i, c[i]) for c in cam]
        labels = [f'CU{k}   /   {name}     H1     F{f:03d}' for k, name in enumerate(names)]
        video.put(stack([title(x, y) for x, y in zip(raw, labels)]))
        if f in (16, 240, 500):
            for k, panel in enumerate(raw):
                annotate(panel, k, i)
            sheets.append(np.hstack([title(x, y) for x, y in zip(raw, labels)]))
        if f % 20 == 0:
            print(f, flush=True)
video.end()
legend = np.full((58, 1440, 3), (49, 34, 33), np.uint8)
for x, text, color in [(16, 'H1   /   A', white), (200, 'Garis tepi gambar', white),
                       (525, 'Batas kepala', (208, 233, 112)), (805, 'Titik pinggul', amber),
                       (1080, 'Panah ke luar gambar', amber)]:
    cv.putText(legend, text, (x, 37), cv.FONT_HERSHEY_SIMPLEX, .78, color, 2, cv.LINE_AA)
assert cv.imwrite(str(out / 'Framing.jpg'), np.vstack([legend, *sheets]), [cv.IMWRITE_JPEG_QUALITY, 96])
