"""Original normalized head and three recipes. +X right, -Y front, +Z up."""
import json
from pathlib import Path
import numpy as np

STYLES = ('short', 'medium', 'long')
REGIONS = ('front', 'side', 'crown', 'rear')
RADII = np.array([.765, .84, 1.])


def unit(v):
    length = np.linalg.norm(v, axis=-1, keepdims=True)
    if np.any(length < 1e-10):
        raise ValueError('undefined direction')
    return v/length


def polar(a, b):
    return np.stack(np.broadcast_arrays(np.sin(a)*np.sin(b), -np.sin(a)*np.cos(b),
                                        np.cos(a)), -1)


def head_surface(a, b):
    xyz = polar(a, b)*RADII
    x, y, z = np.moveaxis(xyz, -1, 0)
    jaw = np.maximum(0, -z)
    face = np.clip(-y*2, 0, 1)
    nose = .117*np.exp(-(x/.093)**2-((z+.32)/.125)**2)
    bridge = .048*np.exp(-(x/.076)**2-((z+.165)/.21)**2)
    sockets = .048*np.exp(-((abs(x)-.295)/.19)**2-((z+.119)/.105)**2)
    return np.stack([x*(1-.23*jaw), y-face*(nose+bridge-sockets+.18*jaw), z], -1)


def head():
    n, m = 128, 96
    j, i = np.mgrid[1:m, :n]
    v = np.vstack([[0,0,1], head_surface(j*np.pi/m, i*2*np.pi/n).reshape(-1,3), [0,0,-1]])
    faces = []
    for k in range(n):
        a, b = k+1, (k+1)%n+1
        faces.append([0,a,b])
        for _ in range(m-2):
            faces.extend([[a,a+n,b], [b,a+n,b+n]])
            a, b = a+n, b+n
        faces.append([a,len(v)-1,b])
    return v, np.array(faces)


def blueprint(style):
    idx = STYLES.index(style)
    line = [[round(b, 7), round(1.055+.94*(.5-.5*np.cos(b))+.12*np.sin(b)**2, 6)]
            for b in np.linspace(-np.pi, np.pi, 33)]
    locks = []
    for layer, count in enumerate((26, 22, 18)):
        for j in range(count):
            b = ((j + [0,.46,.2][layer])*2*np.pi/count+np.pi)%(2*np.pi)-np.pi
            s = 1 if b >= 0 else -1
            seed = np.sin(17.3*j+1.37*layer+.53)
            fringe = abs(b)<.81
            side = .81<=abs(b)<1.64
            region = 'front' if fringe else 'side' if side else 'rear'
            if layer==2 and not fringe:
                region = 'crown'
            start = [.46,.24,.055][layer]+.028*seed
            fall = 0.
            if fringe:
                end = 1.44+.135*seed+.125*abs(b)+(.17 if s==1 and idx==0 else 0)-.11*layer
            else:
                end = 1.64+.14*seed
                fall = ([.47,1.04,1.75] if side else [.77,1.42,2.48])[idx]
                fall *= [1.,.76,.48][layer]*(1+.17*seed)
                if idx==2 and side:
                    fall *= .84
            steps = np.linspace(0,1,12)
            points = []
            for t in steps:
                arc = min(1.,t*(end-start+fall)/(end-start))
                tail = max(0.,t*(end-start+fall)-(end-start))
                az = b-.38*(1-arc)**2+.1*seed*(1-arc)
                if fringe:
                    az += (.14 if idx!=0 else .34)*arc**2+.10*seed*arc
                else:
                    az += s*(.11*np.sin(arc*np.pi)+.07*seed*arc)
                a = start+arc*(end-start)
                rise = min(1., (a-start)/.48)
                volume = (.146+layer*.076+.021*seed)*np.sin(.5*np.pi*rise)
                p = polar(a,az)*(RADII+volume)
                p[0] -= (.065 if idx!=0 else .135)*(1-arc)**2
                if tail>0:
                    h = tail/fall
                    p[2] -= tail
                    p[:2] *= 1+.073*np.sin(h*5+seed)*h+(.18 if idx==0 else .09)*h**3
                    p[0] += (.14*seed+.068*s)*h*h
                    p[1] += (-.17 if side and idx==2 else .11)*h*h
                points.append(p)
            points = np.array(points)
            points[0] /= np.linalg.norm(points[0]/RADII)
            for i in range(1,len(points)):
                points[i] *= max(1., (1+.08*min(i/2,1))/np.linalg.norm(points[i]/RADII))
            length = np.linalg.norm(np.diff(points,axis=0),axis=1).sum()
            locks.append(dict(id=f'L{layer}-{j:02}', region=region, layer=layer,
                role='secondary' if layer==2 else 'primary', bangs=fringe,
                root=points[0].round(7).tolist(), guide=points.round(7).tolist(),
                length=round(length,6), width=round((.316,.276,.158)[layer]*(1+.13*seed),6),
                thickness=(.119,.112,.086)[layer], taper=.59 if not fringe else .53,
                curvature=.86, twist=round(.38*seed+.17*s,6), profile='oval',
                azimuth=round(b,7)))
    return dict(schema='hair_blueprint/v1', name=style,
                head=dict(origin_m=[0,0,0], unit_m=.115, axes='X right / -Y front / Z up'),
                scalp=dict(attachment='Head', hairline=line, parting=[[-.1,-.3,.96],[-.06,.25,.965]],
                           mask=[1.,.91,.96,.99], primary_direction=[0,0,-1]),
                regions=list(REGIONS), replacement_mask=['front','side'],
                symmetry='asymmetric', asymmetry='swept fringe and offset part',
                volume_envelope=[1.55,1.55,1.42], overlap_angle_rad=.92, layering=[0,1,2], references=[],
                locks=locks, controls=dict(segments=32, section=12, fibers_per_lock=6, seed=71))


if __name__ == '__main__':
    import sys
    dst = Path(sys.argv[1])
    dst.mkdir()
    for name in STYLES:
        (dst/(name+'.json')).write_text(json.dumps(blueprint(name), separators=(',',':'))+'\n')
