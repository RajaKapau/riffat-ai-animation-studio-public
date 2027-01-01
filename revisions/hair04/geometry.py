"""Topology-locked clumps and a constrained, local deformation field in metres."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation


def unit(v):
    length = np.linalg.norm(v)
    if length < 1e-10:
        raise ValueError('invalid clump axis')
    return v / length


def groups(mesh, cfg):
    """Connectivity proposes patches. Accept explicit unions and vertex partitions."""
    f, x = mesh['faces'], mesh['x']
    e = mesh['edges']
    hair = np.isin(mesh['slots'],cfg['slots'])
    ids = np.unique(f[hair])
    dup = set(np.intersect1d(ids,f[~hair]).tolist())
    # Weld coincident seam samples for classification only, never for mesh output.
    pairs = cKDTree(x[ids]).query_pairs(cfg.get('seam_m',.000008),output_type='ndarray')
    edges = np.vstack((e,ids[pairs]))
    graph = coo_matrix((np.ones(len(edges)),edges.T),shape=(len(x),len(x)))
    comp = connected_components(graph,directed=False)[1]
    patches = {}
    for slot in cfg['slots']:
        idx = np.unique(f[mesh['slots']==slot])
        for c in np.unique(comp[idx]):
            members = idx[comp[idx]==c]
            patches[f'{slot}-{members.min()}'] = members
    specs = cfg.get('groups') or [dict(id=k,patches=[k],region='unknown',enabled=False)
                                  for k in sorted(patches)]
    mapping = np.full(len(x),-1,int)
    out = {}
    for j,g in enumerate(specs):
        name = g['id']
        vv = [np.array(g.get('vertices',[]),int)]+[patches[k] for k in g.get('patches',[])]
        v = np.unique(np.concatenate(vv))
        if (not len(v) or name in out or not np.isin(v,ids).all()
                or np.any(mapping[v]>=0)):
            raise ValueError('invalid or overlapping group '+name)
        mapping[v] = j
        out[name] = dict(g,vertices=v,patch_count=len(np.unique(comp[v])))
    if np.any(mapping[ids]<0):
        raise ValueError('map all hair vertices, including locked regions')
    # Pin boundaries between manually split patches, including unwelded seams.
    cut = edges[mapping[edges[:,0]]!=mapping[edges[:,1]]]
    pinned = np.union1d(list(dup),cut).astype(int)
    for name,g in out.items():
        v = g['vertices']
        g['pins'] = np.intersect1d(v,pinned)
        g['selected'] = bool(g.get('enabled') and
                             cfg.get('regions',{}).get(g['region'],True))
    return out,mapping


def describe(mesh, group):
    ids = group['vertices']
    p = mesh['x'][ids].astype(float)
    axis = unit(np.array(group.get('axis',[0,0,-1]),float))
    origin = p.mean(0)
    h = (p-origin)@axis
    length = max(np.ptp(h),1e-9)
    t = (h-h.min())/length
    perp = np.array(group.get('outward',[0,-1,0]),float)
    if abs(unit(perp)@axis)>.99:
        perp = np.eye(3)[np.argmin(abs(axis))]
    lateral = unit(np.cross(perp,axis))
    frame = np.array([lateral,np.cross(axis,lateral),axis])
    # Smoothed cross sections for thickness, retaining the existing centreline.
    weights = np.exp(-((t[:,None]-np.linspace(0,1,21))/.067)**2)
    center = weights.T@p/np.maximum(weights.sum(0)[:,None],1e-24)
    path = (weights@center)/weights.sum(1)[:,None]
    radial = (p-path)@frame[:2].T@frame[:2]
    start = group.get('anchor',.2)
    if not 0<=start<1:
        raise ValueError('invalid anchor band')
    u = np.clip((t-start)/(1-start),0,1)
    u[np.isin(ids,group['pins'])] = 0
    return dict(p=p,t=t,u=u,frame=frame,length=length,radial=radial,centers=center,
                origin=center[round(20*start)])


def smooth(x):
    y = np.clip(x,0,1)
    return y*y*(3-2*y)


def deform(local, controls, strength=1.):
    """Positive lift along outward. Control triplets run from root shoulder to tip."""
    if not 0<=strength<=1:
        raise ValueError('strength outside 0..1')
    p,u,frame = local['p'],local['u'][:,None],local['frame']
    if not strength:
        return p.copy()
    fade = smooth(u*3)
    root = fade*(1-smooth((u-.18)/.48))
    middle = 16*(u*(1-u))**2
    tip = smooth(u)
    lift = controls.get('lift_mm',0)*root
    separation = controls.get('separation_mm',0)*fade
    curve = np.array(controls.get('curve_mm',[0,0,0]))*middle
    move = np.array(controls.get('tip_mm',[0,0,0]))*tip
    offsets = np.asarray(controls.get('sections_mm',np.zeros((3,3))))
    shift = np.hstack((root,middle,tip))@offsets
    shift += curve+move+(lift+separation)*np.array([0,1,0])
    angle = np.deg2rad(controls.get('rotation_deg',[0,0,0]))@frame
    relative = p-local['origin']
    swing = (Rotation.from_rotvec(angle).apply(relative)-relative)*fade
    ratios = np.array(controls.get('thickness',[1,1,1]))
    if ratios.shape!=(3,) or (ratios<=0).any():
        raise ValueError('positive sectional ratios required')
    blend = np.hstack((root,middle,tip))
    radius = (blend@(ratios-1))[:,None]/np.maximum(1,blend.sum(1,keepdims=True))
    result = p+strength*(shift@frame*.001+swing+local['radial']*radius)
    if not np.isfinite(result).all() or not np.array_equal(p[u[:,0]==0],result[u[:,0]==0]):
        raise ValueError('anchor or finite check failed')
    return result


def rebuild(mesh, mapping, preset, strength):
    x = mesh['x'].copy()
    for name,ctrl in preset.items():
        g = mapping[name]
        if g['selected']:
            x[g['vertices']] = deform(describe(mesh,g),ctrl,strength)
    return x


def blueprint(mesh, mapping, labels):
    f = mesh['faces']
    result = {}
    for j,(name,g) in enumerate(mapping.items()):
        a = describe(mesh,g)
        v = g['vertices']
        mask = labels[f[:,0]]==j
        uv = mesh['uv'][mask]
        n = mesh['normal'][mask]
        bone,count = np.unique(mesh['bones'][v],return_counts=True)
        # Descriptors for reviewing uncertain group boundaries. Compare nearest
        # neighbours, UV discontinuities and local flow before enabling a patch.
        uv_by_vertex = np.column_stack((f[mask].ravel(),uv.reshape(-1,2)))
        splits = len(np.unique(uv_by_vertex,axis=0))-len(np.unique(f[mask]))
        result[name] = dict(uv_splits=splits,root_region=g.get('root_region',g['region']),
            flow_axis=a['frame'][2].tolist(),region=g['region'],patches=g['patch_count'],selected=g['selected'],
            vertices=v.tolist(),anchor=g.get('anchor',.2),pins=g['pins'].tolist(),
            bands=[v[m].tolist() for m in (a['t']<=.25,(a['t']>.25)&(a['t']<.75),a['t']>=.75)],
            frame=a['frame'].tolist(),root_mid_tip_m=a['centers'][::10].tolist(),
            length_m=float(a['length']),normal_mean=n.mean((0,1)).tolist() if len(n) else None,
            uv_range=[uv.min((0,1)).tolist(),uv.max((0,1)).tolist()] if len(uv) else [],
            slots=np.unique(mesh['slots'][mask]).tolist(),
            weights={str(mesh['names'][b]) if b>=0 else 'unweighted':int(c) for b,c in zip(bone,count)})
    # Candidate merges are evidence only. Never weld or silently relabel.
    for name,g in mapping.items():
        others = np.flatnonzero((labels>=0)&~np.isin(np.arange(len(labels)),g['vertices']))
        if not len(others):
            continue
        dist,idx = cKDTree(mesh['x'][others]).query(mesh['x'][g['vertices']])
        peer = list(mapping)[labels[others[idx[dist.argmin()]]]]
        a,b = result[name],result[peer]
        def similarity(field):
            if a[field] is None or b[field] is None:
                return None
            u,v = np.asarray(a[field]),np.asarray(b[field])
            return float(u@v/max(1e-10,np.linalg.norm(u)*np.linalg.norm(v)))
        a['adjacency'] = dict(neighbor=peer,distance_m=float(dist.min()),
            flow_cos=similarity('flow_axis'),normal_cos=similarity('normal_mean'),
            same_material=bool(set(a['slots']) & set(b['slots'])),
            common_bones=sorted(set(a['weights']) & set(b['weights'])))
    return result
