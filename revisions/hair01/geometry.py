"""Normalized polygon locks and editable guide data. NumPy only, including in Blender."""
from dataclasses import dataclass
import numpy as np
from fixtures import unit, REGIONS, polar


@dataclass
class Part:
    vertices: np.ndarray
    triangles: np.ndarray
    uv: np.ndarray  # per triangle corner, including wrap seam
    region: str
    layer: int
    guide: np.ndarray
    anchor: dict


def validate(bp):
    if bp['schema'] != 'hair_blueprint/v1' or bp['head']['unit_m'] <= 0:
        raise ValueError('unsupported head coordinates')
    if bp['head']['axes'] != 'X right / -Y front / Z up' or bp['regions'] != list(REGIONS):
        raise ValueError('normalize axes and region order')
    keys = set()
    for q in bp['locks']:
        points = np.array(q['guide'])
        if (q['id'] in keys or q['id']=='cap' or q['region'] not in REGIONS or
                q['layer'] not in bp['layering'] or points.shape != (len(points),3) or
                len(points)<4 or not np.allclose(q['root'], points[0]) or
                not np.isfinite(points).all() or min(q['width'],q['thickness'])<=0 or
                not 0<q['taper']<1 or q['profile'] not in ('oval','lens')):
            raise ValueError('invalid lock')
        length = np.linalg.norm(np.diff(points,axis=0),axis=1)
        if length.min()<1e-6 or abs(length.sum()-q['length'])>1e-4:
            raise ValueError('update measured length after editing guide')
        keys.add(q['id'])
    if not set(bp['replacement_mask']) <= set(REGIONS):
        raise ValueError('unknown replacement group')


def path(points, t, bend):
    """Cubic B-spline with extrapolated ends and a controllable interpolating component."""
    p = np.array(points)
    p = np.vstack([2*p[0]-p[1], p, 2*p[-1]-p[-2]])
    v = t*(len(p)-3)
    j = np.minimum(v.astype(int), len(p)-4)
    a,b,c,d = (p[j+k] for k in range(4))
    h = (v-j)[:,None]
    spline = ((1-h)**3*a+(3*h**3-6*h*h+4)*b+(-3*h**3+3*h*h+3*h+1)*c+h**3*d)/6
    catmull = b+.5*h*((c-a)+h*((2*a-5*b+4*c-d)+h*(3*(b-c)+d-a)))
    return spline*bend+catmull*(1-bend)


def sweep(q, segments, section, project):
    t = np.linspace(0,1,segments+1)
    center = path(q['guide'], t, q['curvature'])
    center[0], anchor = project(q['root'])
    tangent = unit(np.gradient(center, axis=0))
    # Parallel transport avoids flips when a lock turns vertical.
    side = np.empty_like(center)
    side[0] = unit(np.cross(center[0], tangent[0]))
    for i in range(1,len(t)):
        side[i] = unit(side[i-1]-side[i-1].dot(tangent[i])*tangent[i])
    outward = np.cross(tangent, side)
    angle = (t*q['twist'])[:,None]
    side = side*np.cos(angle)+outward*np.sin(angle)
    outward = np.cross(tangent,side)
    # Open the lock gradually at the attachment. Close to a small finite tip.
    spread = .04+.96*np.sin(np.minimum(t/.47, 1)*np.pi/2)
    fade = 1-.985*np.clip((t-q['taper'])/(1-q['taper']),0,1)**1.25
    w = q['width']*.5*spread*fade
    h = q['thickness']*.5*spread*fade
    # Limit thickness locally at tight bends to avoid folding the swept section.
    radius = .66*np.linalg.norm(np.gradient(center,axis=0),axis=1)
    for axis, size in [(side,w),(outward,h)]:
        turn = np.abs((np.gradient(tangent,axis=0)*axis).sum(1))
        size[:] = np.minimum(size, radius/np.maximum(turn,1e-7))
    origin = center.copy()
    center += unit(center)*(.011*np.exp(-t/.17))[:,None]
    angle = np.arange(section)*2*np.pi/section
    height = np.sin(angle)
    if q['profile']=='lens':
        height *= .75+.25*height**2
    grid = (center[:,None]+(side*w[:,None])[:,None]*np.cos(angle)[None,:,None]
            +(outward*h[:,None])[:,None]*height[None,:,None])
    a = np.arange(segments*section)
    b = a+1-(a%section==section-1)*section
    tri = np.vstack([np.stack([a,b,b+section],1), np.stack([a,b+section,a+section],1)])
    u,v = (a%section)/section, (a//section)/segments
    uv = np.stack([u,v],1)
    corners = uv[:,None]+np.array([[0,0],[1/section,0],[1/section,1/segments],[0,1/segments]])
    tex = np.vstack([corners[:,[0,1,2]],corners[:,[0,2,3]]])
    k = np.arange(1,section-1)
    cap = np.stack([k*0,k,k+1],1)
    caps = np.vstack([cap[:,::-1],cap+segments*section])
    disk = np.stack([np.cos(angle),np.sin(angle)],1)*.49+.5
    tri = np.vstack([tri,caps])
    tex = np.vstack([tex,disk[caps%section]])
    return Part(grid.reshape(-1,3),tri,tex,q['region'],q['layer'],origin,anchor)


def cap(bp, project):
    """Continuous scalp cover, independent of lock density. Open hairline boundary."""
    n, m = 80, 14
    b = np.linspace(-np.pi,np.pi,n,endpoint=False)
    end = np.interp(b,*np.array(bp['scalp']['hairline']).T)
    dirs = polar(end[None]*np.linspace(1/m,1,m)[:,None], b[None])
    dirs = np.vstack([[0,0,1],dirs.reshape(-1,3)])
    v = np.array([project(p)[0] for p in dirs])+.037*dirs
    faces, uv = [], []
    for i in range(n):
        a, c = i+1,(i+1)%n+1
        faces.append([0,a,c])
        u,w = i/n,(i+1)/n
        uv.append([[(u+w)/2,0],[u,1/m],[w,1/m]])
        for j in range(1,m):
            y,z = j/m,(j+1)/m
            faces.extend([[a,a+n,c],[c,a+n,c+n]])
            uv.extend([[[u,y],[u,z],[w,y]],[[w,y],[u,z],[w,z]]])
            a,c = a+n,c+n
    return Part(v,np.array(faces),np.array(uv),'crown',-1,np.empty((0,3)),{})


def enhance(item):
    """One indexed edge split with mild tangential relaxation, preserving UV seams."""
    v,t,uv = item.vertices,item.triangles,item.uv
    edges = np.stack([t,np.roll(t,-1,axis=1)],axis=2)
    edge, index = np.unique(np.sort(edges.reshape(-1,2),axis=1),axis=0,return_inverse=True)
    x = np.vstack([v, v[edge].mean(1)])
    a,b,c = t.T
    d,e,f = index.reshape(-1,3).T+len(v)
    new = np.vstack([np.stack(tri,1) for tri in [(a,d,f),(d,b,e),(f,e,c),(d,e,f)]])
    coords = np.concatenate([uv,(uv+np.roll(uv,-1,axis=1))*.5],1)
    tex = np.vstack([coords[:,i] for i in ([0,3,5],[3,1,4],[5,4,2],[3,4,5])])
    i,j = new.ravel(),np.roll(new,-1,axis=1).ravel()
    mean = np.zeros_like(x)
    np.add.at(mean,i,x[j])
    avg = mean/np.maximum(1,np.bincount(i,minlength=len(x)))[:,None]
    x += .075*(avg-x)
    return Part(x,new,tex,item.region,item.layer,item.guide.copy(),item.anchor.copy())


def fibers(bp, locks, density, project):
    """Mask darkness, spaced roots and variable follower reach on the outer section."""
    rng = np.random.default_rng(bp['controls']['seed'])
    result = []
    for key,item in locks.items():
        if key=='cap':
            continue
        n = len(item.guide)
        ring = item.vertices.reshape(n,-1,3)
        mask = bp['scalp']['mask'][REGIONS.index(item.region)]
        count = round(density*mask)
        for k in range(count):
            a = ((k+.5+rng.uniform(-.19,.19))/count-.5)*2.3
            q = (np.pi/2+a+.09*np.sin(np.linspace(0,7,n)+k))*ring.shape[1]/(2*np.pi)
            lo = np.floor(q).astype(int)
            w = (q-lo)[:,None]
            i = np.arange(n)
            p = ring[i,lo%ring.shape[1]]*(1-w)+ring[i,(lo+1)%ring.shape[1]]*w
            outward = unit(p-ring.mean(1))
            p += outward*np.linspace(.004,.026,n)[:,None]
            p[0] = project(item.guide[0]+outward[0]*.014)[0]
            result.append(p[:max(4,round(n*rng.uniform(.79,1.)))])
    return result


def construct(bp, project, existing=None, mode='C', segments=None, section=None):
    validate(bp)
    if mode not in ('A','B','C') or (mode!='C' and not existing):
        raise ValueError('A/B require a prepared polygon source')
    if mode=='A':
        return {k:enhance(p) for k,p in existing.items()}
    selected = bp['replacement_mask'] if mode=='B' else REGIONS
    if not selected:
        raise ValueError('empty selection')
    controls = bp['controls']
    segments = controls['segments'] if segments is None else segments
    section = controls['section'] if section is None else section
    if segments<6 or section<5:
        raise ValueError('insufficient tessellation')
    parts = ({k:v for k,v in existing.items() if v.region not in selected}
             if mode=='B' else {})
    if 'crown' in selected:
        parts['cap'] = cap(bp,project)
    for q in bp['locks']:
        if q['region'] in selected:
            if q['id'] in parts:
                raise ValueError('replacement crosses a preserved region')
            parts[q['id']] = sweep(q,segments,section,project)
    return parts


def obj(file, parts, scale):
    with open(file,'w') as out:
        base = 1
        for key, part in parts.items():
            if key=='cap':
                continue
            out.write('o '+key+'\n')
            np.savetxt(out, part.vertices*scale, fmt='v %.9f %.9f %.9f')
            np.savetxt(out, part.triangles+base, fmt='f %d %d %d')
            base += len(part.vertices)
