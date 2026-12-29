"""Orthographic contour plots from triangles, independent of shaders and cameras."""
from pathlib import Path
import numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import json,sys
from refine import coords
profile,cache,out=map(Path,sys.argv[1:])
p=json.loads(profile.read_text())
c=p['refinement']
w,d,lo,hi,cutoff,z1,z2=p['checks']['contour']
data=np.load(cache)
v=data['pos']
tri=data['tri']
loc,axes=coords(v,c)
x,f,h=loc[tri].mean(1).T
t=tri[(abs(x)<w)&(f>d)&(h>lo)&(h<hi)]
edges=np.unique(np.sort(np.vstack([t[:,[i,(i+1)%3]] for i in range(3)]),axis=1),axis=0)
def cut(vertices,angle,heights):
    a=vertices[edges[:,0]]
    b=vertices[edges[:,1]]
    d=b-a
    vec=np.array([np.cos(angle),np.sin(angle),0])
    result=[]
    for z in heights:
        m=((a[:,2]<=z)&(b[:,2]>z))|((a[:,2]>z)&(b[:,2]<=z))
        q=a[m]+d[m]*((z-a[m,2])/d[m,2])[:,None]
        q=q[q[:,1]>cutoff]
        result.append(np.max(q@vec,initial=-1))
    return np.array(result)
z=np.linspace(z1,z2,400)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.edgecolor':'#424256','axes.facecolor':'#171725','xtick.color':'#c6c4de','ytick.color':'#c6c4de','text.color':'white'})
fig,axs=plt.subplots(1,3,figsize=(14,7.6),facecolor='#10101b')
fig.subplots_adjust(top=.78,bottom=.19,wspace=.27,left=.07,right=.975)
fig.text(.07,.91,'BENTHAM    /    R5.1B                                  GEOMETRI     •     POSE NETRAL',color='#b9acee',weight='bold',size=12)
fig.text(.07,.84,'Kontur luar panel pakaian',size=23,weight='bold')
colors=['#fbf9ff','#7dc7fc','#53e8b2','#ffb16c']
for ax,degrees,title in zip(axs,[0,45,90],['Depan   /   sisi kanan','Tiga perempat','Profil']):
    ax.axhspan(z.min(),c['height'][0],color='#39354e',alpha=.6)
    ax.axhline(c['height'][0],color='#c6b5f9',ls=':',lw=1.2)
    for i,(k,val) in enumerate(c['levels'].items()):
        curve=cut(loc+val*data['delta']@axes.T,np.deg2rad(degrees),z)
        assert curve.min()>0
        ax.plot(curve,z,color=colors[i],lw=2 if i!=2 else 2.6,label=f'{k}    {val:.2f}',ls='-' if i!=1 else '--')
    ax.set_title(title,color='white',weight='bold',loc='left',pad=12)
    ax.set_ylim(z.min(),z.max())
    ax.set_xlim(curve.max()-.112,curve.max()+.009)
    ax.set_aspect('equal',adjustable='datalim')
    ax.grid(alpha=.12)
    ax.text(.05,.23,'Zona terkunci\nA = B = C = D',transform=ax.transAxes,color='#ded2ff',weight='bold',size=9)
    ax.tick_params(labelsize=9)
fig.legend(*axs[0].get_legend_handles_labels(),loc='upper right',bbox_to_anchor=(.98,.895),ncol=4,frameon=False)
fig.text(.07,.091,f'Garis putus-putus menunjukkan batas koreksi pada Z lokal {c["height"][0]:.3f}. Kurva di bawahnya berimpit.',size=12)
fig.text(.07,.047,'Satuan Blender   /   Irisan segitiga panel depan pada 400 ketinggian   /   Sumbu vertikal Z, sumbu horizontal proyeksi ortografis',color='#bdbbd7')
fig.savefig(out,dpi=150)
