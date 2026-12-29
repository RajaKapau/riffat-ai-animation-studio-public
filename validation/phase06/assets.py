import numpy as np,json,wave,math
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
c=json.load(open('config.json'))
Path('fx').mkdir(exist_ok=True)
ink='#200c45';pink='#ff299e';aqua='#28f8ec';gold='#ffed58'
audio=np.zeros(192000)
for j,b in enumerate(c['beats']):
 t=np.arange(18000)/48000
 v=2*np.pi*c['hz'][j]*t
 audio[b*1600:b*1600+len(t)]=np.minimum(t*2000,1)*(.15*np.sin(2*np.pi*(63*t-0.24*np.exp(-220*t)))*np.exp(-19*t)+.105*(np.sin(v)+.42*np.sin(2*v))*np.exp(-12*t)+.06*np.sin(6*v)*np.exp(-110*t))
with wave.open('pulse.wav','wb') as w:
 w.setparams((1,2,48000,0,'NONE',''));w.writeframes((32767*audio).astype('<i2').tobytes())
def font(n):return ImageFont.truetype('DejaVuSans-Bold.ttf',n)
for f in range(120):
 im=Image.new('RGBA',(720,1280),'#681fca');d=ImageDraw.Draw(im)
 k=(f-3)%15;p=max(0,1-k/10)**2
 for y in range(-30,1300,22):
  for x in range(-25,745,22):
   X=x+(f%22);d.ellipse((X,y,X+8,y+8),'#45139e')
 for y in [180,700,1120]:
  d.polygon([(0,y),(720,y-360),(720,y-230),(0,y+130)],pink)
 d.rectangle((44,87,675,1192),ink)
 d.rectangle((48,91,671,1188),aqua)
 d.rectangle((54,96,665,1183),(0,0,0,0))
 def label(x,y,s,n,col):
  for dy,fill in [(5,pink),(0,col)]:d.text((x,y+dy),s,fill=fill,font=font(n),anchor='mm',stroke_width=5,stroke_fill=ink)
 label(358,44,'K I R A N A !',60,'white')
 def sticker(x,y,r,col,spikes):
  for rad,color,dy in [(r+15,ink,5),(r+10,'white',0),(r+5,ink,0),(r,col,0)]:
   pts=[]
   for i in range(2*spikes):
    a=i*math.pi/spikes+.18*math.sin(f*math.pi/30)
    R=rad*(.46 if i%2 else 1)
    pts.append((x+R*math.cos(a),y+dy+R*math.sin(a)))
   d.polygon(pts,color)
 for x,y,col,m in [(64,320,gold,4),(655,890,pink,5),(655,220,aqua,4),(65,960,aqua,4)]:
  sticker(x,y,38+17*p,col,m)
 for x,y in [(62,650),(656,520)]:
  pts=[(x+4,y-58),(x-35,y+6),(x-6,y+5),(x-18,y+57),(x+36,y-16),(x+6,y-13)]
  for col,w in [('white',20),(ink,12),(gold,2)]:
   d.polygon(pts,col);d.line(pts+[pts[0]],col,w,joint='curve')
 d.rounded_rectangle((60,1200,660,1264),24,ink)
 for i in range(8):
  x=88+i*70;active=(f-3)//15==i
  h=10+int(15*p) if active else 7
  d.rounded_rectangle((x,1232-h,x+53,1232+h),6,aqua if active else '#7538bc')
 im.resize((360,640),Image.Resampling.LANCZOS).save('fx/%03d.png'%f)
