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

def measure(cfg,old,mid,new):
    m=cfg['measurement']
    loc,axes=coords(new['approved'],cfg['refinement'])
    assert np.array_equal(new['approved'],old['approved']) and np.array_equal(old['tri'],new['tri'])
    assert not old['d5'].any() and not new['d5'].any()
    tri,area=island(loc,new['tri'],m)
    mask=area & (loc[:,1]>m['landmark_cut'])
    assert np.array_equal(mid['approved'],old['approved']) and np.array_equal(mid['tri'],new['tri'])
    anchor=cfg['approved_reference']
    upper=area & (loc[:,2]>=anchor['core_floor'])
    core=upper & (abs(loc[:,0])<=anchor['upper_core_half_width'])
    results={}
    fields={}
    for tag,src in [('5',new),('6a',old),('6b',mid),('6c',new),('7a',old),('7b',mid),('7c',new)]:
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
        ref=loc+old['d'+tag[0]]@axes.T
        delta=v-ref
        fixed=results['5' if tag=='5' else tag[0]+'a']
        x,z,grid=fields[tag]
        inside=(z[:,None]>=anchor['core_floor'])&(np.abs(x[None,:])<=anchor['upper_core_half_width'])
        record['core_volume']=float((grid[inside]-m['min_depth']).sum()*.00025**2)
        record['anchor_delta']=dict(
            projection=dims['projection']-fixed['mesh']['projection'],
            depth_max_all=float(abs(delta[:,1]).max()),
            upper_depth_height_max=float(np.abs(delta[upper,1:]).max()),
            upper_core_max=float(np.linalg.norm(delta[core],axis=1).max()),
            upper_side_max=float(np.abs(delta[upper,0]).max()),
            upper_side_count=int(np.count_nonzero(delta[upper,0])),
            core_volume_pct=100*(record['core_volume']/fixed['core_volume']-1),
            upper_volume_pct=100*(fine['upper']/fixed['volume_proxy']['upper']-1))
        print(tag,*[round(100*(i-1),2) for i in ratios],record['volume_delta_percent'],flush=True)
    return dict(measurement=m,core_count=int(core.sum()),upper_count=int(upper.sum()),panel_vertices=int(area.sum()),matched_vertices=int(mask.sum()),triangles=len(tri),levels=results),fields

def draw(info,fields,file,history=True):
    cut=info['measurement']['landmark_cut']
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    plt.rcParams.update({'font.family':'DejaVu Sans','axes.edgecolor':'#48465c','axes.facecolor':'#191927',
        'xtick.color':'#cbc9e1','ytick.color':'#cbc9e1','text.color':'white','axes.labelcolor':'#c9c9dd'})
    fig=plt.figure(figsize=(14,7.5),facecolor='#10101c')
    fig.text(.06,.92,'BENTHAM    /    R5.1B.3                                      BENTUK D    •    BOUNCE 4',color='#c6baf8',weight='bold',size=12)
    fig.text(.06,.837,'Perbandingan kontur pakaian',size=22,weight='bold')
    front=fig.add_axes([.055,.19,.525,.54])
    side=fig.add_axes([.605,.19,.35,.54])
    keys=['5','6a','6b','6c','7a','7b','7c'] if history else ['5','6c','7c']
    labels={'5':'5  / D'}
    for k in '67':
        for j,suffix in enumerate('abc',1):
            labels[k+suffix]=f'{k}  / B.{j}'
    colors={'5':'#f3f1ff','6a':'#81b8ea','6b':'#b3b6cc','7a':'#dca1fc','7b':'#e8b8ab','6c':'#54e1b6','7c':'#ffad68'}
    handles=[]
    for k in keys:
        x,z,grid=fields[k]
        r=info['levels'][k]
        style={'a':'--','b':':'}.get(k[-1],'-')
        color=colors[k]
        front.contour(x,z,grid,levels=[cut],colors=[color],linestyles=[style],linewidths=1.55)
        peak=grid.max(1)
        valid=(z>1.265)&(z<1.42)&(peak>.101)
        side.plot(peak[valid],z[valid],color=color,ls=style,lw=1.75)
        handles.append(Line2D([0],[0],label=labels[k],color=color,ls=style,lw=2))
    for ax,title,bounds in [(front,'Depan   /   kedalaman 0,1285',(-.133,.133)),(side,'Profil   /   titik terdepan',(.089,.209))]:
        ax.set_title(title,loc='left',weight='bold',pad=12)
        ax.set_xlim(*bounds)
        ax.set_ylim(1.25,1.425)
        ax.set_aspect('equal',adjustable='box')
        ax.grid(alpha=.11)
        ax.tick_params(labelsize=9)
    fig.legend(handles=handles,loc='upper right',bbox_to_anchor=(.959,.907),ncol=4,frameon=False,fontsize=11)
    fig.text(.06,.098,'Garis depan mengikuti irisan pada kedalaman tetap. Profil mengikuti batas terluar panel pada setiap ketinggian.',size=12)
    fig.text(.06,.052,'Satuan Blender    /    Pose netral    /    Sumbu vertikal Z    /    Angka dimensi di laporan memakai kumpulan vertex acuan yang sama.',color='#bdbbd7')
    fig.savefig(file,dpi=155)
    plt.close(fig)

if __name__=='__main__':
    cfg,old,mid,new,folder=map(Path,sys.argv[1:])
    data,fields=measure(json.loads(cfg.read_text()),np.load(old),np.load(mid),np.load(new))
    (new.parent/'dimensions.json').write_text(json.dumps(data,indent=2)+'\n')
    draw(data,fields,folder/'Overlay-history.png')
    draw(data,fields,folder/'Overlay.png',False)
