"""Reconstruction in head space. No object names, material slots or character data."""
import json
import hashlib
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'hair02'))
from sculpt import construct, tube, unit, Part
from fixtures import head
from geometry import validate


def world(doc, path):
    spec = doc['blueprint']['head']
    return np.asarray(path)*spec['unit_m'] + spec['origin_m']


def lens(part, section, ridge, camber):
    """Transport the existing width frame. Keep side extrema, sharpen edges,
    move the ridge off axis and vary concavity along the guide."""
    grid = part.vertices.reshape(-1, section, 3)
    center = part.guide[:, None]
    u = grid-center
    t = np.linspace(0, 1, len(grid))[:, None]
    theta = 2*np.pi*np.arange(section)/section
    x, y = np.cos(theta), np.sin(theta)
    across = u[:, 0]
    deep = u[:, section//4]
    fold = np.sin(3*np.pi*x + .7*t)*ridge
    h = y*(1-.31*x*x+fold) + camber*(1-x*x)*np.sin(np.pi*t)
    grid[:] = center + x[None,:,None]*across[:,None] + h[...,None]*deep[:,None]
    return part


def build(doc, mode):
    if mode not in ('enhancement', 'partial', 'full'):
        raise ValueError('unknown mode')
    if mode == 'enhancement':
        return {}
    bp = doc['blueprint']
    validate(bp)
    n = bp['controls']['section']
    if n < 8 or n % 4:
        raise ValueError('sections must be multiples of four')
    for options in doc['fit'].values():
        if (not 0 <= options.get('ridge',.055) <= .18
                or abs(options.get('camber',.24)) > .5
                or not np.isfinite(options.get('camber',.24))
                or not 0 <= options.get('wisps',0) <= 64):
            raise ValueError('unsafe lens or wisp configuration')
    parts = construct(doc)
    if mode == 'partial':
        names = set(doc['partial'])
        if not names or not names.issubset(parts):
            raise ValueError('invalid partial selection')
        parts = {k:p for k,p in parts.items() if k in names}
    for k,p in parts.items():
        if p.layer < 0 or p.anchor.get('closed'):
            continue
        opt = doc['fit'][k]
        lens(p,n,opt.get('ridge',.055),opt.get('camber',.24))
    return parts


def obj(path, doc, items, uv=False):
    """Explicit coordinate bridge for the HAIR-01 standalone solver."""
    with path.open('w') as stream:
        offset = 1
        for name,p in items:
            print('o',name,file=stream)
            np.savetxt(stream,world(doc,p.vertices),'v %.9f %.9f %.9f')
            if uv:
                if offset != 1:
                    raise ValueError('single scalp expected')
                np.savetxt(stream,p.uv.reshape(-1,2),'vt %.9f %.9f')
                for j,tri in enumerate(p.triangles):
                    print('f',*(f'{v+1}/{3*j+i+1}' for i,v in enumerate(tri)),file=stream)
            else:
                np.savetxt(stream,p.triangles+offset,'f %d %d %d')
            offset += len(p.vertices)


def prepare(doc, folder):
    from types import SimpleNamespace
    parts = build(doc,'full')
    folder.mkdir()
    obj(folder/'scalp.obj',doc,[('cap',parts['cap'])],True)
    obj(folder/'locks.obj',doc,[(k,parts[k]) for k in doc['groom_locks']])
    v,t = head()
    shape = unit(v/[.765,.84,1.])*doc['radii']
    obj(folder/'head.obj',doc,[('head',SimpleNamespace(vertices=shape,triangles=t))])


def filaments(doc, parts, groom=None):
    """Native section followers or a pinned NPZ. Return paths in local units."""
    bp = doc['blueprint']
    n = bp['controls']['section']
    rng = np.random.default_rng(bp['controls']['seed'])
    for name,p in parts.items():
        if p.layer < 0 or p.anchor.get('closed'):
            continue
        grid = p.vertices.reshape(-1,n,3)
        count = doc['fit'][name].get('wisps',0)
        for j in range(count):
            # Split near an existing edge and follow the curl through the tip.
            index = int(rng.choice([1,n-1,n//2+1,n//2-1]))
            side = grid[:,index]-p.guide
            t = np.linspace(0,1,len(side))[:,None]
            strand = p.guide + side*(.94+rng.uniform(.18,.42)*np.sin(np.pi*t)**2)
            strand += np.sin(np.pi*t)**3*unit(side)*rng.uniform(.003,.018)
            yield name,strand,'native'
    if groom is None:
        return
    offsets=np.asarray(groom['offsets'])
    if (offsets.ndim!=1 or not np.issubdtype(offsets.dtype,np.integer)
            or len(offsets)<2 or offsets[0]!=0 or offsets[-1]!=len(groom['points'])
            or np.any(offsets[1:]<=offsets[:-1]) or len(groom['guides'])!=len(offsets)-1
            or np.shape(groom['points'])!=(int(offsets[-1]),3)):
        raise ValueError('inconsistent groom offsets')
    head_spec = bp['head']
    for i,(lo,hi) in enumerate(zip(groom['offsets'][:-1],groom['offsets'][1:])):
        line = groom['points'][lo:hi]
        if len(line)<5 or not np.isfinite(line).all():
            continue
        steps = np.linalg.norm(np.diff(line,axis=0),axis=1)
        if steps.min()<1e-6 or steps.max()>.046:
            continue
        local = (line-head_spec['origin_m'])/head_spec['unit_m']
        if not any(np.all(local.min(0)>=box[0]) and np.all(local.max(0)<=box[1])
                   for box in doc['groom_bounds']):
            continue
        yield 'cap',local,('guide' if groom['guides'][i] else 'follower')


def silk(points, radius_m, scale):
    # Tapered cross sections for tangent-ready triangle ribbons around each curve.
    tangent = unit(np.gradient(points,axis=0))
    prev = np.eye(3)[np.argmin(abs(tangent[0]))]
    sides = []
    for t in tangent:
        prev = unit(prev-t*(prev@t))
        sides.append(prev)
    width = 2*radius_m/scale*np.linspace(1.,.14,len(points))
    return tube(points,np.array(sides),width,width*.65,5)


def fingerprint(parts):
    h = hashlib.sha256()
    for k,p in parts.items():
        h.update(k.encode())
        for v in (p.vertices,p.triangles,p.uv,p.guide):
            h.update(np.asarray(v).tobytes())
    return h.hexdigest()


if __name__=='__main__':
    path = Path(sys.argv[1])
    prepare(json.loads((path/'blueprint.json').read_text()),path/'solver')
