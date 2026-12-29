from pathlib import Path
import json,numpy as np
from PIL import Image,ImageDraw
data=[json.loads(Path(k+'.json').read_text()) for k in ['04','05','06']]
sample=list(range(0,120,5))+[119]
poses=[0,5,15,55,105]
sheet=Image.new('RGB',(5*183,680),'#112035')
draw=ImageDraw.Draw(sheet)
for j,t in enumerate(poses):
 for row,id in enumerate(['05','06']):
  sheet.paste(Image.open('%s/%04d.png'%(id,t+1)),(183*j,340*row+20))
  draw.text((183*j+4,340*row+2),'A%s   F%03d'%(id,t+1),fill='white')
sheet.save('Poses.png')
for k in ('zero','near','ground'):
 print(k,[(min(r[k] for r in d['rows']),max(r[k] for r in d['rows'])) for d in data])
for k in ('raw','filtered'):
 v=np.array([[r[k] for r in d['rows']] for d in data])
 print(k,'5 poses',v[:,poses,0].tolist())
 for ix in [sample,list(range(120))]:
  z=v[:,ix]
  print(len(ix),'mean',z.mean(1).round(3).tolist())
  for a,b in [(0,1),(0,2),(1,2)]:
   delta=z[b]-z[a]
   print(a+4,b+4,'increases',(delta>0).sum(0).tolist(),'range',delta.min(0).tolist(),delta.max(0).tolist())
a,b,c=data
assert all(d['unique']==120 and min(r['ground'] for r in d['rows'])>=0 for d in data)
assert all(r['near']==0 for r in c['rows']) and c['nonmanifoldEdges']==0
assert c['deltaMax']<1e-6 and np.allclose(b['fixed'],c['fixed'],atol=1e-4)
for id in ('05','06'):
 assert len({p.read_bytes() for p in Path(id).glob('*.png')})==120
assert len({l.split(',')[-1] for l in Path('video.md5').read_text().splitlines() if not l.startswith('#')})==120
print('PASS topology, trajectory, render')
