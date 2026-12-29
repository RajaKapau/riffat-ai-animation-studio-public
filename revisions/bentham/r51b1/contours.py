"""Clothed geometry proxies. Rasterize only panel triangles, in local units."""
from pathlib import Path
import json, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from sizing import coords,levels

cfg, folder, output=map(Path,sys.argv[1:])
p=json.loads(cfg.read_text())
src=np.load(folder/'local.npz')
loc,axes=coords(src['approved'],p['refinement'])
t=src['tri']
x,d,h=loc[t].mean(1).T
w,dmin,zmin,zmax,clip,_,_=p['checks']['contour']
tri=t[(abs(x)<w)&(d>dmin)&(h>zmin)&(h<zmax)]
edges=np.unique(np.sort(np.vstack([tri[:,[i,(i+1)%3]] for i in range(3)]),axis=1),axis=0)
def contour(v,z):
    a,b=v[edges[:,0]],v[edges[:,1]]
    m=(a[:,2]>z)!=(b[:,2]>z)
    a=a[m]
    diff=b[m]-a
    pts=a+diff*((z-a[:,2])/diff[:,2])[:,None]
    pts=pts[pts[:,1]>clip]
    return (pts[:,0].max(),(pts[:,0]+pts[:,1]).max()/2**.5,pts[:,1].max())

def envelope(v,step):
    # Largest surface depth per cell on a fixed X-Z grid. Ignore back-facing layers behind it.
    xs=np.arange(-.115+step/2,.115,step)
    zs=np.arange(1.27+step/2,1.43,step)
    field=np.full((len(zs),len(xs)),clip)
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
    return dict(total=float(depth.sum()),upper=float(depth[zs>=1.34].sum()),lower=float(depth[zs<1.34].sum()))

z=np.linspace(1.264,1.414,400)
curves={}
results={}
for k in levels(p):
    v=loc+src['d'+str(k)]@axes.T
    a=curves[k]=np.array([contour(v,h) for h in z])
    results[k]=dict(volume_proxy=envelope(v,.00025),coarse=envelope(v,.0005),
                    max_projection=float(a[:,2].max()),half_width=float(a[:,0].max()),
                    cross_sections={str(i):contour(v,i) for i in (1.267,1.28,1.30,1.34,1.38,1.40)})
for k,r in results.items():
    r['delta_percent']={n:100*(val/results[p['size']['baseline']]['volume_proxy'][n]-1) for n,val in r['volume_proxy'].items()}
    print(k,r['max_projection'],r['half_width'],r['delta_percent'])
(folder/'contour.json').write_text(json.dumps(results,indent=2)+'\n')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.edgecolor':'#48465c','axes.facecolor':'#1a1929','xtick.color':'#cbc9e1','ytick.color':'#cbc9e1','text.color':'white'})
fig,axes=plt.subplots(1,3,figsize=(14,7.8),facecolor='#11111c')
fig.subplots_adjust(top=.77,bottom=.19,wspace=.26,left=.07,right=.975)
fig.text(.07,.91,'BENTHAM    /    R5.1B.1               GEOMETRI     •     POSE NETRAL',color='#b9acee',weight='bold',size=12)
fig.text(.07,.837,'Kontur luar panel pakaian',size=22,weight='bold')
for i,(ax,title) in enumerate(zip(axes,['Depan   /   sisi kanan','Tiga perempat','Profil'])):
    for (k,a),color,style in zip(curves.items(),['#faf5ff','#59e2be','#ffae70'],['-','--','-']):
        ax.plot(a[:,i],z,color=color,lw=2.25,label=f'Level {k}',ls=style)
    ax.axhline(1.34,color='#b6a7de',alpha=.7,lw=1,ls=':')
    ax.axhspan(z.min(),1.267,color='#7c70ac',alpha=.38)
    ax.set_title(title,color='white',weight='bold',loc='left',pad=12)
    ax.set_ylim(z.min(),z.max())
    ax.set_xlim(a[:,i].max()-.116,a[:,i].max()+.009)
    ax.set_aspect('equal',adjustable='box')
    ax.grid(alpha=.12)
fig.legend(*axes[0].get_legend_handles_labels(),loc='upper right',bbox_to_anchor=(.975,.895),ncol=3,frameon=False)
fig.text(.07,.096,'Garis putus-putus membagi zona atas dan bawah. Pita ungu di dasar tetap pada posisi Level 5.',size=12)
fig.text(.07,.051,'Satuan Blender    /    400 irisan panel depan    /    Sumbu vertikal Z lokal, sumbu horizontal proyeksi ortografis',color='#bdbbd7')
fig.savefig(output,dpi=150)
