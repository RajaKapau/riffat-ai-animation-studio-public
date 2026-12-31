"""CPU raster of the denser synthetic region, using verified Blender world coordinates."""
from functools import lru_cache
from pathlib import Path
import json
import subprocess
import sys
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation

W, H = 1600, 1000
BG, TILE = '#0c1421', '#142337'
WHITE, GREY, MINT = '#eff6ff', '#a5bcd3', '#70e6d5'
cv.setNumThreads(1)


@lru_cache(None)
def font(size, bold):
    return ImageFont.truetype('DejaVuSans' + ('-Bold' if bold else '') + '.ttf', size)


def label(draw, x, y, s, size=20, color=WHITE, bold=False):
    draw.text((x, y), s, font=font(size, bold), fill=color, anchor='lm')


def panel(x, triangles, rot, origin):
    # RGB. Both patches face the orthographic camera. The exterior is drawn last.
    im = np.full((720, 740, 3), [20, 35, 55], np.uint8)
    world = (x-origin)@rot.T
    pts = np.rint(world[:, :2]*[5900, -5900]+[370, 360]).astype(np.int32)
    for tr, color in zip(triangles, ([69, 162, 216], [255, 177, 79])):
        a, b, c = world[tr].transpose(1, 0, 2)
        normals = np.cross(b-a, c-a)
        normals /= np.linalg.norm(normals, axis=1, keepdims=True)
        light = np.clip(normals@[-.48, .7, -.52], 0, 1)
        tones = (.5+.65*light[:, None])*color
        for i in np.argsort((a+b+c)[:, 2])[::-1]:
            if normals[i, 2] >= 0:
                continue
            poly = pts[tr[i]]
            cv.fillConvexPoly(im, poly, tuple(tones[i]), cv.LINE_AA)
            cv.polylines(im, [poly], True, tuple(tones[i]*.70), 2, cv.LINE_AA)
    return Image.fromarray(cv.resize(im, (370, 360), interpolation=cv.INTER_AREA))


def frames(root):
    data = json.loads((root/'comparison.json').read_text())
    mesh = np.load(root/'A/mesh.npz')
    origin = mesh['bind'][mesh['groups']==1].mean(0)
    n = len(mesh['bind'])
    tris = [mesh['tri'][mesh['groups'][mesh['tri'][:, 0]]==1],
            n+mesh['faces'][mesh['cloth'][mesh['faces'][:, 0], 0]>0]]
    views = [np.eye(3), Rotation.from_euler('yx', [-45, -12], degrees=True).as_matrix()]
    tracks = []
    for name in 'AB':
        row = data[name]
        if row['status'] != 'PASS' or row['subject'] != 'synthetic_fixture':
            raise ValueError('only verified fixtures')
        world = np.load(root/name/'evaluated.npy').reshape(-1, n+len(mesh['cloth']), 3)
        pos = world[:, :, [0, 2, 1]]*[1, 1, -1]
        core = np.load(root/name/'payload.npz')['core']
        index = np.flatnonzero(mesh['groups']==1)[row['transfer']['regions'][1]['center']]
        tracks.append((pos, 1000*np.linalg.norm(core[:, index], axis=1)))
    template = Image.new('RGB', (W, H), BG)
    draw = ImageDraw.Draw(template)
    label(draw, 40, 43, 'PHY   /   06–07', 22, MINT, True)
    label(draw, 245, 43, 'Uji rig sintetis', 28, WHITE, True)
    label(draw, 40, 952, 'Panel kontak sintetis', 19, '#ffb459', True)
    label(draw, 305, 952, 'Region 2  •  386 simpul  /  Gerak asli  /  30 fps', 19, GREY)
    label(draw, 1230, 952, 'Simulasi 120 Hz   /   CPU', 20, GREY)
    xmax = len(tracks[0][0])-1
    ceiling = max(1, np.ceil(max(t[1].max() for t in tracks)))
    for j, (_, trace) in enumerate(tracks):
        x = 32+j*780
        draw.rounded_rectangle((x, 92, x+756, 895), 22, TILE)
        label(draw, x+35, 150, ['A    Legacy Elastic', 'B    Dual-Scale'][j], 32, WHITE, True)
        label(draw, x+541, 150, ['Level 15', 'GMI 8  IMI 8  IMA 5'][j], 19, MINT, True)
        for k, view in enumerate(('DEPAN', 'DIAGONAL')):
            label(draw, x+153+k*370, 224, view, 17, GREY, True)
        label(draw, x+34, 667, 'Perpindahan pusat lokal', 22)
        for y in [734, 844]:
            draw.line((x+38, y, x+713, y), '#36516b', 2)
        draw.line([(x+38+i*675/xmax, 844-110*v/ceiling) for i, v in enumerate(trace)], MINT, 3)
        label(draw, x+38, 709, f'{ceiling:.0f} mm', 16, GREY)
        label(draw, x+38, 868, '0 s', 16, GREY)
        label(draw, x+686, 868, '11 s', 16, GREY)
    for slow, seq in [(False, range(xmax+1)), (True, range(119, 157))]:
        for i in seq:
            im = template.copy()
            d = ImageDraw.Draw(im)
            phase = next(s for end, s in [(1.1,'Lateral'), (2.2,'Vertikal'), (3.5,'Putar dan berhenti'),
                                          (5.5,'Ayunan langkah'), (12,'Pemulihan')] if i/30 < end)
            label(d, 810, 43, phase, 24, WHITE, True)
            label(d, 1190, 43, 'Ulang   0,33×' if slow else 'Normal   1×', 22, MINT)
            label(d, 1440, 43, f'{i/30:05.2f} s', 23)
            for j, (pos, trace) in enumerate(tracks):
                x = 32+780*j
                for k, rot in enumerate(views):
                    im.paste(panel(pos[i], tris, rot, origin), (x+8+370*k, 254))
                label(d, x+572, 667, f'{trace[i]:.2f} mm', 24, WHITE, True)
                cx, cy = x+38+i*675/xmax, 844-trace[i]*110/ceiling
                d.line((cx, 730, cx, 848), WHITE, 1)
                d.ellipse((cx-5, cy-5, cx+5, cy+5), WHITE)
            for _ in range(3 if slow else 1):
                yield im


if __name__ == '__main__':
    command = ['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
               '-r','30','-i','-','-c:v','libx264','-threads','3','-preset','veryfast','-crf','16',
               '-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[2]]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
        for frame in frames(Path(sys.argv[1])):
            proc.stdin.write(frame.tobytes())
    if proc.returncode:
        raise SystemExit(proc.returncode)
