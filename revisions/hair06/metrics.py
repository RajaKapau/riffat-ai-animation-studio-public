"""Screen-space observations on shared image support."""
from pathlib import Path
import cv2
import numpy as np
from regions import read,stats


def view(root, row):
    name,i,(cx,cy,width),w,h=row
    y,x=np.indices((h,w),dtype='f')
    x=(x+.5-w/2)*width/w+cx-.5
    y=(y+.5-h/2)*width/w+cy-.5

    def sample(prefix):
        image=cv2.imread(str(root/f'{prefix}{i}.png'),0)
        return cv2.remap(image,x,y,cv2.INTER_NEAREST)

    ref=cv2.imread(str(root/f'ref{i}.png'))[:,:,::-1]
    ref=cv2.remap(ref,x,y,cv2.INTER_LINEAR)
    mask=(sample('refmask')>127)&(sample('valid')>127)
    mask=cv2.erode(mask.astype('uint8'),np.ones((5,5),'uint8'))>0
    zones=sample('zone')
    return ref,np.where(mask,zones,0)


def load(root,key,name):
    return cv2.imread(str(root/key/(name+'.png')),-1)[:,:,[2,1,0,3]]


def luma(rgb):
    return cv2.cvtColor(np.ascontiguousarray(rgb[:,:,:3]),cv2.COLOR_RGB2GRAY).astype('f')


def appearance(rgb,z):
    y=luma(rgb)
    mask=z>0
    cut=np.percentile(y[mask],90)
    bright=mask&(y>=cut)
    radius=cv2.distanceTransform(bright.astype('uint8'),cv2.DIST_L2,5)
    # Axial direction of bright ridges, measured clockwise in screen coordinates.
    gx=cv2.Sobel(y,cv2.CV_32F,1,0)[bright]
    gy=cv2.Sobel(y,cv2.CV_32F,0,1)[bright]
    a,b=(gx**2-gy**2).sum(),2*(gx*gy).sum()
    edges=[]
    for d in [0,1]:
        other=np.roll(z,1,d)
        m=mask&(other>0)&(z!=other)
        edges.extend(abs(y-np.roll(y,1,d))[m])
    return dict(width_px=float(2*np.percentile(radius[bright],75)),
                angle_deg=float((90+.5*np.degrees(np.arctan2(b,a)))%180),
                coherence=float(np.hypot(a,b)/max(1,(gx**2+gy**2).sum())),
                contrast=float(cut-np.median(y[mask])),
                boundary_step=float(np.mean(edges)) if edges else None,
                clipped_red=float((rgb[mask,0]==255).mean()))


def compare(root):
    out={}
    for row in read(root/'plan.json')['ref']:
        ref,z=view(root,row)
        images={k:load(root,k,row[0]) for k in 'ABC'}
        for rgb in images.values():
            z[rgb[:,:,3]<241]=0
        regions={}
        for i,name in enumerate([*read(root/'profile.json')['regions'],'tips'],1):
            m=z==i
            if m.sum()<100:
                continue
            r={'owner':stats(ref[m])}
            for key,img in images.items():
                s=stats(img[m,:3])
                d=np.subtract(s['lab'][1],r['owner']['lab'][1])
                r[key]=dict(**s,deltaE76=float(np.linalg.norm(d)),deltaL=float(d[0]))
            regions[name]=r
        screen={key:appearance(rgb,z) for key,rgb in dict(owner=ref,**images).items()}
        out[row[0]]=dict(regions=regions,screen=screen)
    return out


def motion(root,key):
    changes=[]
    plan=read(root/'plan.json')['sweep']
    y,x=np.indices((plan['h'],plan['w']),dtype='f')
    for i in range(plan['n']):
        img=load(root,key,'move%02d'%i)
        gray=luma(img)
        if i:
            flow=cv2.calcOpticalFlowFarneback(gray,prev,None,.5,3,17,3,5,1.1,0)
            warped=cv2.remap(prev,x+flow[:,:,0],y+flow[:,:,1],cv2.INTER_LINEAR)
            m=(img[:,:,3]>248)&(x>40)&(x<plan['w']-40)&(y>50)&(y<plan['h']-44)
            changes.append(float(np.mean(abs(warped-gray)[m])))
        prev=gray
    return changes


def probes(root):
    # Explicitly project the profile into the ablation crop, independent of shading.
    from alignment import project
    cfg=read(root/'mapping.json')
    p=read(root/'profile.json')['brow']
    _,i,(cx,cy,d),w,h=read(root/'plan.json')['probe'][0]
    mask=np.zeros((h,w),'uint8')
    u=np.linspace(0,1,101)
    for sign in [-1,1]:
        xyz=np.stack((sign*(p['start']+p['span']*u),np.polyval(p['y'],u),np.polyval(p['z'],u)),axis=1)
        points=project(xyz,read(root/'fit.json')[i]['camera'],cfg,cfg['views'][i])
        xy=(points[:,:2]-[cx,cy])*w/d+[w/2,h/2]
        cv2.polylines(mask,[np.int32(xy)],False,1,5)
    inside=mask==1
    outside=cv2.dilate(mask,np.ones((13,13),'uint8'))==0
    ref=load(root,'B','test')
    base=luma(ref)
    result={}
    for key in ('A','color','B','window','layer','fiber','C'):
        tile=load(root,key,'test')
        y=luma(tile)
        delta=base-y
        # Smooth fringe patch. Noise and texture also contribute to the residual.
        fringe=y[8:56,39:114]
        result[key]=dict(brow_drop=float(delta[inside].mean()),
                         outside_mae=float(abs(delta[outside]).mean()),
                         outside_alpha_max=float(abs(ref[:,:,3].astype('f')-tile[:,:,3])[outside].max()),
                         eye_mae=float(abs(delta[125:176,62:320]).mean()),
                         detail_rms=float((fringe-cv2.GaussianBlur(fringe,(5,5),1)).std()))
    return result


def report(root):
    import json
    times={}
    for k in ['A','B','C','color','window','layer','fiber']:
        values=[read(p) for p in sorted((root/k).glob('*.stats'))]
        times[k]=dict(wall_s=sum(v['wall'] for v in values),cpu_s=sum(v['cpu'] for v in values),
                      rss_mib=max(v['rss_mib'] for v in values),shots=values)
    out=dict(invariants=read(root/'invariants.json'),baseline=read(root/'B-check.json'),
             observation=read(root/'observed.json'),views=compare(root),features=probes(root),
             sweep={k:motion(root,k) for k in 'AC'},timing=times,plan=read(root/'plan.json'),
             artistic='PENDING OWNER REVIEW',geometry_match='DEFERRED')
    (root/'QC.json').write_text(json.dumps(out,indent=2,allow_nan=False))


if __name__=='__main__':
    import sys
    cv2.setNumThreads(1)
    report(Path(sys.argv[1]))
