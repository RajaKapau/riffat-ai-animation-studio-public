"""Same physical scale per row. Signed displacement is centered in the upper torso."""
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
w=Path(sys.argv[1])
data={k:np.loadtxt(w/f'profile-{k}.csv',delimiter=',',skiprows=1) for k in 'FGHI'}
fig,axs=plt.subplots(3,2,figsize=(14,8),gridspec_kw={'width_ratios':[2,1]})
fig.subplots_adjust(top=.79,bottom=.12,left=.085,right=.965,hspace=.35,wspace=.14)
fg='#2d263d'
fig.patch.set_facecolor('#fcfaf6')
for i,title in enumerate(['Lateral','Depan–belakang','Vertikal']):
    for j,(a,b) in enumerate([(1,575),(479,527)]):
        ax=axs[i,j]
        ax.set_xlim(a,b)
        lim=[13,16,33][i]
        ax.set_ylim(-lim,lim)
        ax.spines[:].set_visible(False)
        ax.grid(axis='y',color='#e2e0e8')
        ax.tick_params(length=0,labelcolor='#574f63',pad=5)
        if i==0:
            ax.set_title(['Empat putaran   /   F1–575','Detail perubahan arah   /   F479–527'][j],loc='left',color=fg,fontsize=12,pad=12)
        if j==0:
            ax.set_ylabel(title+' (mm)',color=fg)
            for start in [61,194,327,446]:ax.axvspan(start,start+15.653,color='#e9e2f2',alpha=.75)
            ax.set_xticks([1,61,125,194,260,327,390,446,503,575])
        else:
            ax.axvline(503,lw=1,color='#8b8591',ls='--')
            ax.set_xticks([479,491,503,515,527])
        for k,name,col in zip('FGHI',['F   Terintegrasi','G   Natural','H   Dynamic','I   Expressive'],
                              ['#252340','#15907a','#e18a27','#9861c7']):
            y=data[k]
            ax.plot(y[:,0],y[:,i+1],lw=1.3 if j==0 else 2,label=name,color=col)
fig.text(.05,.92,'Gerak pusat jaringan dalam koordinat torso',fontsize=20,color=fg,fontweight='bold')
fig.text(.05,.862,'BENTHAM     /     R5.4D.4      •      30 FPS',fontsize=11,color='#716779')
fig.legend(*axs[0,1].get_legend_handles_labels(),loc='upper right',bbox_to_anchor=(.975,.91),ncol=4,frameon=False)
fig.text(.085,.04,'Nilai relatif terhadap rata-rata tiap klip. Area ungu menandai satu beat sejak awal putaran. Garis vertikal putus-putus menunjukkan F503.',color=fg,fontsize=10)
fig.savefig(w/'review/Displacement.png',dpi=140)
