"""Motion triage and timing plan only. No change to animation or camera."""
from pathlib import Path
import json
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont

# Source start, last safe, first safe, source end, outgoing end, incoming start, settled.
WINDOWS=[(44,63,79,89,80,74,81),(184,190,204,216,196,197,208),
         (311,323,336,347,333,327,334),(438,445,458,469,449,450,461)]

def inspect(r,windows=WINDOWS):
    w=r['world'][:,:,:3,3]
    roles=list(r['names'])
    fps=float(r['fps'])
    def yaw(role):
        v=w[:,roles.index(role+'R')]-w[:,roles.index(role+'L')]
        return np.rad2deg(np.unwrap(np.arctan2(-v[:,1],v[:,0])))
    axes={k:yaw(k) for k in ['eye','shoulder','hip','ankle']}
    rates={k:np.gradient(v) for k,v in axes.items()}
    valid=np.ones(len(w),bool)
    plans=[]
    for a,b,c,d,out,inc,settle in windows:
        assert 1<=a<b<c<d<=len(w) and a<out<d and a<inc<settle<=d and inc<=out+1
        valid[b:c-1]=False
        def timing(lo,hi,t0,t1):
            return dict(source=[lo,hi],output=[t0,t1],mean_speed=round((hi-lo)/(t1-t0),4))
        peaks={}
        for role,rate in rates.items():
            i=b+int(abs(rate[b:c-1]).argmax())
            peaks[role]=[i+1,round(float(rate[i]),2)]
        speed=rates['shoulder']
        plans.append(dict(exclude=[b+1,c-1],seconds_half_open=[round(t/fps,4) for t in (b,c-1)],
            out=timing(a,b,a,out),incoming=timing(c,d,inc,d),settled=settle,peaks=peaks,
            shoulder_rate_at_handles=[round(float(speed[i-1]),2) for i in (b,c)],
            shoulder_turn_deg=round(float(axes['shoulder'][c-1]-axes['shoulder'][b-1]),2)))
    assert np.all(abs(rates['shoulder'][valid])<10)
    return dict(fps=fps,frames=len(w),excluded=int(sum(~valid)),max_retained_shoulder_deg_per_frame=round(float(abs(rates['shoulder'][valid]).max()),3),windows=plans)

def board(plans,folder,dest):
    img=Image.new('RGB',(1080,2130),'#171525')
    dr=ImageDraw.Draw(img)
    def label(x,y,s,size,c='#fffaff',bold=False):
        font=ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',size)
        dr.text((x,y),s,font=font,fill=c)
    blue='#9adeda'
    pink='#ff9ab7'
    dim='#c4bfd3'
    label(38,23,'RIFFAT     /     BARS     +     R5.4A',23,blue,True)
    label(35,62,'Empat sambungan pose',53,bold=True)
    label(38,139,'Bentham    /    kamera A    /    nomor frame sumber',29,dim)
    for j,p in enumerate(plans['windows']):
        x0,x1=p['exclude']
        y=225+j*457
        out,inc,settle=p['out']['output'][1],p['incoming']['output'][0],p['settled']
        label(38,y-13,f'0{j+1}    F{x0:03}–{x1:03}   disembunyikan',29,pink,True)
        label(590,y-13,('Geser naik' if inc<=out else 'Potong + geser')+f'   {inc:03}–{settle:03}',27,blue,True)
        for i,(f,title) in enumerate(zip([x0-4,x0-1,p['peaks']['shoulder'][0],x1+1,x1+4],['Awal','Keluar','Hindari','Masuk','Lanjut'])):
            x=38+203*i
            c=pink if i==2 else blue if i in [1,3] else dim
            with Image.open(folder/f'{f:04}.png') as source:
                img.paste(source.resize((189,336),Image.Resampling.LANCZOS),(x,y+36))
            dr.rectangle((x,y+36,x+188,y+371),outline=c,width=4 if i==2 else 1)
            label(x,y+384,f'{title}  {f:03}',22,c,True)
    label(38,2051,'Kolom merah muda hanya untuk diagnosis putaran.',27,dim)
    img.save(dest,quality=94,subsampling=0)

if __name__=='__main__':
    rig,frames,output,sheet=map(Path,sys.argv[1:])
    data=inspect(np.load(rig))
    Path(output).write_text(json.dumps(data,indent=2)+'\n')
    board(data,frames,sheet)
