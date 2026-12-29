"""Collect color and temporal observations from Cycles CPU previews, without modifying images."""
import csv,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
work=Path(sys.argv[1])
out=work/'evidence'
out.mkdir(exist_ok=True)
def rgb(file):
    return np.asarray(Image.open(file).convert('RGB'),np.float32)/255
def luma(x):
    return np.einsum('...i,i->...',x,[.2126,.7152,.0722])
def stats(x):
    y=luma(x)
    return dict(mean=round(float(y.mean()),4),p99=round(float(np.percentile(y,99)),4),
                saturation=round(float(((x.max(-1)-x.min(-1))/np.maximum(x.max(-1),.001)).mean()),4),
                bright=round(float((x.max(-1)>=.995).mean()*100),4),
                dark=round(float((y<.04).mean()*100),4))
def write(name,rows):
    with (out/name).open('w',newline='') as f:
        writer=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
timing=[]
color=[]
for location in ('tests','renders','motion'):
    for path in sorted((work/location).glob('*/timing.csv')):
        for row in csv.reader(path.open()):
            tag,name,w,h,n,elapsed=row
            timing.append(dict(group=location,tag=tag,view=name,width=int(w),height=int(h),
                               samples=int(n),wall_seconds=float(elapsed)))
            if location=='motion' or name not in ('Portrait','F015','Medium','F094','Face','Iris','Hair'):continue
            x=rgb(path.parent/(name+'.png'))
            assert x.shape[:2]==(int(h),int(w))
            if name.startswith('F'): # Keep frame intact to show palette drift on the animated plate.
                sel=x.reshape(-1,3)
            else: # Remove flat backdrop from diagnostic camera.
                sel=x[np.max(abs(x-x[0,0]),axis=2)>.028]
            color.append(dict(group=location,tag=tag,view=name,**stats(sel)))
write('timing.csv',timing)
write('color.csv',color)
rows=[]
for tag in ['Base','D']:
    for folder in ('motion','soft/motion'):
        prev=None
        for path in sorted((work/folder/tag).glob('F*.png')):
            f=int(path.stem[1:])
            x=rgb(path)
            assert x.shape==(448,252,3)
            data=dict(tag=tag,source=folder,frame=f,**stats(x))
            intensity=luma(x)
            if prev and f==prev[0]+1:
                diff=abs(intensity-prev[1])
                data.update(luma_step=round(abs(data['mean']-prev[2]),5),
                            frame_mae=round(float(diff.mean()),5),
                            p99_step=round(abs(data['p99']-prev[3]),5))
            else:data.update(luma_step='',frame_mae='',p99_step='')
            prev=(f,intensity,data['mean'],data['p99'])
            rows.append(data)
write('motion.csv',rows)
temporal={}
for group in ('motion','soft/motion'):
    for tag,lo,hi in [('D',8,28),('Base',75,110),('D',75,110)]:
        sequence=[r for r in rows if r['tag']==tag and r['source']==group and lo<r['frame']<=hi]
        assert len(sequence)==hi-lo
        record={}
        for k in ('luma_step','frame_mae','p99_step'):
            peak=max(sequence,key=lambda r:r[k])
            record[k]=dict(peak=peak[k],frame=peak['frame'],median=float(np.median([r[k] for r in sequence])))
        temporal[f'{group} {tag} {lo}–{hi}']=record
(out/'spikes.json').write_text(json.dumps(temporal,indent=2,ensure_ascii=False)+'\n')
