"""Direct dimensions of homologous vertices and integrated clothed surface proxy."""
from pathlib import Path
import json,sys
import numpy as np
from sizing import coords

def island(v,faces,m):
    # Locate the front fabric island on the approved body once for all versions.
    x,d,z=v[faces].mean(1).T
    lo,hi=m['seed_height']
    ok=(abs(x)<m['grid_box'][0]) & (z>lo)&(z<hi)
    seed=np.flatnonzero(ok)[d[ok].argmax()]
    selected=np.zeros(len(v),bool)
    selected[faces[seed]]=True
    while True:
        count=selected.sum()
        selected[faces[selected[faces].any(1)]]=True
        if count==selected.sum():break
    return faces[selected[faces[:,0]]],selected

def dimensions(v,mask,m):
    x,d,z=v[mask].T
    return dict(width=float(np.ptp(x)),height=float(np.ptp(z)),projection=float(d.max()-m['min_depth']),
                front_coordinate=float(d.max()),zmin=float(z.min()),zmax=float(z.max()))

def envelope(v,tri,m,step):
    clip=m['min_depth']
    half,low,high=m['grid_box']
    xs=np.arange(-half+step/2,half,step)
    zs=np.arange(low+step/2,high,step)
    field=np.full((len(zs),len(xs)),clip,dtype=float)
    for face in v[tri]:
        low,high=face.min(0),face.max(0)
        if high[1]<=clip:continue
        (x0,x1),(z0,z1)=[np.searchsorted(arr,[low[k],high[k]]) for arr,k in [(xs,0),(zs,2)]]
        if x1<=x0 or z1<=z0:continue
        a,b,c=face
        u,vv=b-a,c-a
        det=u[0]*vv[2]-u[2]*vv[0]
        if abs(det)<1e-13:continue
        dx=xs[None,x0:x1]-a[0]
        dz=zs[z0:z1,None]-a[2]
        r=(dx*vv[2]-dz*vv[0])/det
        s=(dz*u[0]-dx*u[2])/det
        patch=field[z0:z1,x0:x1]
        np.maximum(patch,a[1]+r*u[1]+s*vv[1],out=patch,where=(r>=0)&(s>=0)&(r+s<=1))
    depth=(field-clip)*step**2
    assert not depth[:,[0,-1]].any()
    return dict(total=float(depth.sum()),upper=float(depth[zs>=m['split']].sum()),
                lower=float(depth[zs<m['split']].sum())),(xs,zs,field)

def measure(cfg,old,new):
    m=cfg['measurement']
    loc,axes=coords(new['approved'],cfg['refinement'])
    assert np.array_equal(new['approved'],old['approved']) and np.array_equal(old['tri'],new['tri'])
    assert not old['d5'].any() and not new['d5'].any()
    tri,area=island(loc,new['tri'],m)
    mask=area & (loc[:,1]>m['landmark_cut'])
    results={}
    fields={}
    for tag,src in [('5',new),('6a',old),('6b',new),('7a',old),('7b',new)]:
        v=loc+src['d'+tag[0]]@axes.T
        dims=dimensions(v,mask,m)
        fine,fields[tag]=envelope(v,tri,m,.00025)
        coarse,_=envelope(v,tri,m,.0005)
        results[tag]=dict(mesh=dims,volume_proxy=fine,coarse=coarse,
                          width_height=dims['width']/dims['height'],
                          projection_height=dims['projection']/dims['height'])
        record=results[tag]
        record['relative']={k:dims[k]/results['5']['mesh'][k] for k in ('width','height','projection')}
        ratios=list(record['relative'].values())
        record['axis_spread_pp']=100*(max(ratios)-min(ratios))
        record['volume_delta_percent']={k:100*(val/results['5']['volume_proxy'][k]-1) for k,val in fine.items()}
        print(tag,*[round(100*(i-1),2) for i in ratios],record['volume_delta_percent'],flush=True)
    return dict(measurement=m,panel_vertices=int(area.sum()),matched_vertices=int(mask.sum()),triangles=len(tri),levels=results),fields

def draw(info,fields,file,history=True):
    cut=info['measurement']['landmark_cut']
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    plt.rcParams.update({'font.family':'DejaVu Sans','axes.edgecolor':'#48465c','axes.facecolor':'#191927',
        'xtick.color':'#cbc9e1','ytick.color':'#cbc9e1','text.color':'white','axes.labelcolor':'#c9c9dd'})
    fig=plt.figure(figsize=(14,7.5),facecolor='#10101c')
    fig.text(.06,.92,'BENTHAM    /    R5.1B.2                                      BENTUK D    •    BOUNCE 4',color='#c6baf8',weight='bold',size=12)
    fig.text(.06,.837,'Perbandingan kontur pakaian',size=22,weight='bold')
    front=fig.add_axes([.055,.19,.525,.54])
    side=fig.add_axes([.605,.19,.35,.54])
    keys=['5','6a','7a','6b','7b'] if history else ['5','6b','7b']
    labels={'5':'5  /  D','6a':'6 lama','6b':'6 revisi','7a':'7 lama','7b':'7 revisi'}
    colors={'5':'#f3f1ff','6a':'#81b8ea','6b':'#54e1b6','7a':'#dca1fc','7b':'#ffad68'}
    handles=[]
    for k in keys:
        x,z,grid=fields[k]
        r=info['levels'][k]
        style='--' if 'a' in k else '-'
        color=colors[k]
        front.contour(x,z,grid,levels=[cut],colors=[color],linestyles=[style],linewidths=1.55)
        peak=grid.max(1)
        valid=(z>1.265)&(z<1.42)&(peak>.101)
        side.plot(peak[valid],z[valid],color=color,ls=style,lw=1.75)
        handles.append(Line2D([0],[0],label=labels[k],color=color,ls=style,lw=2))
    for ax,title,bounds in [(front,'Depan   /   kedalaman 0,1285',(-.133,.133)),(side,'Profil   /   titik terdepan',(.089,.209))]:
        ax.set_title(title,loc='left',weight='bold',pad=12)
        ax.set_xlim(*bounds)
        ax.set_ylim(1.253,1.427)
        ax.set_aspect('equal',adjustable='box')
        ax.grid(alpha=.11)
        ax.tick_params(labelsize=9)
    fig.legend(handles=handles,loc='upper right',bbox_to_anchor=(.959,.907),ncol=3,frameon=False,fontsize=11)
    fig.text(.06,.098,'Garis depan mengikuti irisan pada kedalaman tetap. Profil mengikuti batas terluar panel pada setiap ketinggian.',size=12)
    fig.text(.06,.052,'Satuan Blender    /    Pose netral    /    Sumbu vertikal Z    /    Angka dimensi di laporan memakai kumpulan vertex acuan yang sama.',color='#bdbbd7')
    fig.savefig(file,dpi=155)
    plt.close(fig)

if __name__=='__main__':
    cfg,old,new,folder=map(Path,sys.argv[1:])
    data,fields=measure(json.loads(cfg.read_text()),np.load(old),np.load(new))
    (new.parent/'dimensions.json').write_text(json.dumps(data,indent=2)+'\n')
    draw(data,fields,folder/'Overlay-history.png')
    draw(data,fields,folder/'Overlay.png',False)
