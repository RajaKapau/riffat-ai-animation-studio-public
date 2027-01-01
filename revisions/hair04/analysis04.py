"""Visibility and regional evidence. A mask of all hair is not a clump label."""
import json
import cv2
import numpy as np
from alignment import project, raster
from geometry import groups, blueprint, describe


def write(path,data):
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')


def load(path):
    return json.loads(path.read_text())


def coverage(ids, region, mask, valid, distance):
    y,x=np.where(ids==region)
    if not len(y):
        return None
    box=np.s_[max(0,y.min()-4):y.max()+5,max(0,x.min()-4):x.max()+5]
    patch=np.uint8(ids[box]==region)
    rows=np.unique(y)
    widths=np.bincount(y)[rows]
    centers=np.bincount(y,weights=x)[rows]/widths
    rim=(patch!=cv2.erode(patch,np.ones((3,3),np.uint8)))&valid[box]
    halo=cv2.dilate(patch,np.ones((7,7),np.uint8)).astype(bool)
    near=ids[box][halo & (patch==0)]
    measure=dict(pixels=len(y),median_width_px=float(np.median(widths)),
                 neighbors=[int(k) for k in np.unique(near) if k>0],
                 edge_distance_px=float(distance[box][rim].mean()) if rim.any() else None)
    if len(rows)>8:
        # Quadratic projected centreline bow in px, only a proxy under occlusion.
        measure['bow_px']=float(np.polyfit(np.linspace(-1,1,len(rows)),centers,2)[0])
    if mask is not None:
        roi=halo&valid[box]
        a=(ids[box]>0)&roi
        b=mask[box]&roi
        measure['local_mask_iou']=int((a&b).sum())/max(1,int((a|b).sum()))
    return measure


def inspect(out,refs,cfg,m,fit,tag='A'):
    mapping,labels=groups(m,cfg)
    bp=blueprint(m,mapping,labels)
    f,s=m['faces'],m['slots']
    use=~np.isin(s,cfg.get('exclude',[]))
    faces=f[use]
    vtx=np.unique(faces)
    regions=np.where(np.isin(s[use],cfg['slots']),labels[faces[:,0]]+1,0)
    regions[np.isin(s[use],cfg.get('eyes',[]))]=-2
    x=m['x']
    if tag!='A':
        x=np.load(out/'positions.npz')[tag]
    travel=np.linalg.norm(x-m['x'],axis=1)*1000
    changes={}
    for name,g in mapping.items():
        if not g['selected']:
            continue
        local=describe(m,g)
        changes[name]=[float(travel[g['vertices'][abs(local['t']-p)<.09]].max(initial=0))
                       for p in (0,.5,1)]
    if tag=='A':
        write(out/'blueprint.json',bp)
    info=[]
    for i,(view,model) in enumerate(zip(cfg['views'],fit)):
        if tag!='A' and not (view.get('points') or view.get('traces') or i==0):
            continue
        w,h=view['viewport']
        def image(field):
            im=cv2.imread(str(refs/view[field]),0)
            if im is None or im.shape[0]<h or im.shape[1]<w:
                raise ValueError('missing or undersized '+view[field])
            return im[:h,:w]
        dist=cv2.distanceTransform(255-cv2.Canny(image('image'),50,110),cv2.DIST_L2,5)
        valid=image('valid')>0 if view.get('valid') else np.ones((h,w),bool)
        mask=image('mask')>0 if view.get('mask') else None
        p=np.zeros_like(x,dtype=float)
        p[vtx]=project(x[vtx],model['camera'],cfg,view)
        hits=raster(p,faces,np.arange(len(faces)),(w,h))
        ids=np.where(hits>=0,regions[hits],-1)
        if i==0 or i==cfg.get('rear_index',5):
            heat=np.where(hits>=0,travel[faces].max(1)[hits],0)
            np.savez_compressed(out/f'{tag}-{i}.npz',ids=ids,heat=heat)
        item=dict(view=i,eye_pixels=int((ids==-2).sum()),visible={})
        anchors=np.array(view.get('points',[])).reshape(-1,3)
        for j,(name,g) in enumerate(mapping.items(),1):
            a=coverage(ids,j,mask,valid,dist)
            if not a:
                continue
            centers=describe(dict(m,x=x),g)['centers'][::10]
            px=project(centers,model['camera'],cfg,view)
            a['projected_xyz']=px.tolist()
            if len(anchors):
                a['nearest_anchor_px']=np.linalg.norm(px[:,None,:2]-anchors[:,1:],axis=2).min(1).tolist()
            a['correspondence']='manual' if name in view.get('traces',{}) else 'uncertain'
            item['visible'][name]=a
        info.append(item)
    write(out/f'{tag}-visibility.json',dict(views=info,maximum_by_band_mm=changes))
    return info
