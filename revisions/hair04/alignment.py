"""Pinhole projection, independent anchor fitting and visibility for a frozen camera."""
import cv2
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree


def basis(cam):
    a, e = np.deg2rad(cam[:2])
    c, h, g, l = np.cos(a), np.sin(a), np.cos(e), np.sin(e)
    return np.array([[c,h,0],[h*l,-c*l,-g],[-h*g,c*g,-l]])


def project(x, cam, cfg, view):
    """Object metres to image x,y and positive axial distance in metres."""
    _, _, u, v, scale, f = cam
    cx, cy = view['principal']
    t = np.array([u-cx,v-cy,f]) * cfg['unit']/scale
    r = basis(cam)
    rel = np.ascontiguousarray(np.asarray(x, float) - cfg['pivot'])
    z = rel @ r[2] + t[2]
    if min(scale, f) <= 0 or np.any(z <= 0):
        raise ValueError('camera intersects subject')
    k = np.array([[f,0,cx],[0,f,cy],[0,0,1.]])
    xy = cv2.projectPoints(rel, cv2.Rodrigues(r)[0], t, k, None)[0]
    return np.column_stack((xy.reshape(-1, 2), z))


def raster(p, faces, labels, size):
    """Z-buffer in screen-space bins, interpolating reciprocal depth."""
    w,h = size
    depth = np.full(w*h, -np.inf)
    ids = np.full(w*h, -1, np.int32)
    triangles = p[faces]
    lo = np.maximum(0, np.ceil(triangles[:,:,:2].min(1))).astype(int)
    hi = np.minimum([w-1,h-1], np.floor(triangles[:,:,:2].max(1))).astype(int)
    span = np.maximum(0, hi-lo+1)
    area = span.prod(1)
    for i in range(int(area.max(initial=0)).bit_length()):
        group = np.where((area >= 2**i) & (area < 2**(i+1)))[0]
        step = max(1, 300000//2**i)
        for start in range(0,len(group),step):
            part = group[start:start+step]
            j = np.repeat(part,area[part])
            d = np.arange(len(j)) - np.repeat(np.cumsum(area[part])-area[part],area[part])
            x,y = lo[j,0]+d%span[j,0],lo[j,1]+d//span[j,0]
            a,b,c = triangles[j].transpose(1,2,0)
            dx,dy = x-a[0],y-a[1]
            b0,b1,c0,c1 = b[0]-a[0],b[1]-a[1],c[0]-a[0],c[1]-a[1]
            det = b0*c1-b1*c0
            det[abs(det)<1e-10] = np.nan
            u,v = (dx*c1-dy*c0)/det,(dy*b0-dx*b1)/det
            good = (u>=0)&(v>=0)&(u+v<=1)
            pix = (y*w+x)[good]
            z = ((1-u-v)/a[2]+u/b[2]+v/c[2])[good]
            np.maximum.at(depth,pix,z)
            win = z==depth[pix]
            ids[pix[win]] = labels[j[good][win]]
    return ids.reshape(h,w)


def align(x, faces, slots, cfg, view, image):
    # Landmarks are vertex IDs, labelled independently of the hair.
    initial = np.array(view['camera'],float)
    cam = initial.copy()
    manual = np.array(view.get('points',[]),float).reshape(-1,3)
    mids = manual[:,0].astype(int)
    if np.intersect1d(mids,faces[np.isin(slots,cfg['slots'])]).size:
        raise ValueError('calibrate with nonhair landmarks')
    target = manual[:,1:]
    def residual(c):
        if not len(mids):
            return np.empty((0,2))
        return project(x[mids],c,cfg,view)[:,:2]-target
    # Constrain the focal length / distance ambiguity with the prior fit.
    limits = np.array([13,10,32,27,cam[4]*.18,cam[5]*.42])
    def solve(fun):
        return least_squares(fun,cam,loss='soft_l1',f_scale=2,x_scale='jac',
                             bounds=(initial-limits, initial+limits)).x
    if len(mids)>=3:
        cam = solve(lambda c: np.r_[residual(c).ravel(),(c-initial)*9/limits])
    sel = np.isin(slots,cfg.get('crown',[])+cfg.get('face',[])+cfg.get('eyes',[]))
    edges = np.argwhere(cv2.Canny(image,50,110)>0)[:,::-1]
    pairs = []
    if sel.any() and len(edges):
        tree = cKDTree(edges)
        verts = np.unique(faces[sel])
        # Use projected structural contours, never hair silhouette correspondences.
        w,h = view['viewport']
        p = np.zeros_like(x,dtype=float)
        p[verts] = project(x[verts],cam,cfg,view)
        labels = raster(p, faces[sel], slots[sel], (w,h))
        rim = np.zeros_like(labels,np.uint8)
        for k in np.unique(slots[sel]):
            m = np.uint8(labels==k)
            rim |= m-cv2.erode(m,np.ones((3,3),np.uint8))
        u,v = np.rint(p[verts,:2]).astype(int).T
        ok = (u>=0)&(u<w)&(v>=0)&(v<h)
        use = verts[ok][rim[v[ok],u[ok]]>0]
        for _ in range(4):
            xy = project(x[use],cam,cfg,view)[:,:2] if len(use) else []
            if not len(xy):
                break
            dist, idx = tree.query(xy)
            pairs = use[dist<5]
            if len(pairs)<12:
                break
            goal = edges[idx[dist<5]]
            def error(c):
                r = project(x[pairs],c,cfg,view)[:,:2]-goal
                return np.r_[np.tile(residual(c).ravel(),max(1,len(pairs)//25)),
                             r.ravel(), (c-initial)*12/limits]
            cam = solve(error)
    def rms(c):
        return float(np.sqrt(np.mean(np.sum(residual(c)**2,axis=1)))) if len(mids) else None
    if len(mids) and rms(cam)>rms(initial):
        cam = initial
    return dict(camera=cam.tolist(),before_px=rms(initial),rms_px=rms(cam),
                uncertainty_px=max(1.5,rms(cam) or 5) if len(mids)>=5 else 6,
                landmarks=len(mids),edge_matches=len(pairs))
