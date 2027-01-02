"""Assemble identical head-tracked detail crops and two numerical review sheets."""
from pathlib import Path
import json,sys,subprocess,math
import numpy as np
from PIL import Image,ImageDraw
from metrics import KEYS,STATIONS,sample
from full import setup
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hair04'))
from review04 import text,panel,BG,INK,MUTED,CYAN,GOLD

COLORS=[MUTED,'#A99BFF',CYAN,GOLD,'#FF8972']
NAMES=['Legacy','Distributed','Full length','Inertia','Independent']
W=1760
CREDIT='Gratia   /   Silver Palace      •      MMD   SheepyLord'


def header(im,tag,title):
    text(im,43,36,'RIFFAT     /     HAIR 07.1     +     '+tag,21,CYAN,True)
    text(im,43,93,title,38,INK,True)


def coverage(root,results):
    names={v['id']:k for k,v in json.loads((root/'analysis.json').read_text()).items()}
    h=305+36*len(names)
    im=Image.new('RGB',(W,h),BG)
    header(im,'02    /    COVERAGE','Where each lock moves')
    text(im,43,144,'RMS displacement in mm    •    Length from root to tip    •    Same scale in all columns',21,MUTED)
    draw=ImageDraw.Draw(im)
    text(im,43,217,'ID     Mapped lock',19,INK,True)
    for i,key in enumerate(KEYS):
        x=284+288*i
        text(im,x,187,key+'    '+NAMES[i],20,COLORS[i],True)
        for j,v in enumerate(STATIONS):
            text(im,x+56*j,219,f'{v:.0%}',16,MUTED,True)
    for index,label in enumerate(names):
        y=255+index*36
        text(im,43,y,f'{label:02}',17,MUTED)
        text(im,95,y,names[label],17,INK,True)
        for i,key in enumerate(KEYS):
            row=results[key]['groups'][label]
            assert row['id']==label
            for j,value in enumerate(row['rms_mm']):
                x=284+288*i+j*56
                f=min(1,math.log1p(value)/math.log(110))
                color=tuple(round(a*(1-f)+b*f) for a,b in zip((28,37,51),(27,137,137)))
                draw.rectangle((x-5,y-16,x+48,y+15),color)
                val='0' if value==0 else ('<.1' if value<.1 else f'{value:.1f}')
                text(im,x,y,val,16,INK if value else MUTED)
    text(im,43,h-31,'Fixed structures    /    17 + 20 braids, 18 scalp.    Sparse longitudinal samples are interpolated.    Shading follows log(1 + RMS).',18,MUTED)
    im.save(root/'03-Coverage.png')


def diagnostic(root,results):
    im=Image.new('RGB',(W,1050),BG)
    header(im,'01    /    FLEXIBILITY','Root response and follow-through')
    draw=ImageDraw.Draw(im)
    for i,key in enumerate(KEYS):
        text(im,50+330*i,156,key+'     '+NAMES[i],23,COLORS[i],True)
    def plot(x,y,title,curves,ticks,pins=None):
        text(im,x,y,title,22,INK,True)
        top=math.ceil(max(np.max(row) for row in curves)/5)*5
        w=699
        for level in np.linspace(0,1,5):
            a=y+280-level*224
            draw.line((x+57,a,x+57+w,a),fill='#293748',width=2)
            text(im,x,a,f'{level*top:g}',16,MUTED)
        for level,label in ticks:
            text(im,x+42+level*w,y+305,label,16,MUTED)
        for pin in pins or []:
            xx=x+57+w*pin
            draw.line((xx,y+50,xx,y+280),fill='#64798A',width=2)
        for values,color in zip(curves,COLORS):
            axis=STATIONS if len(values)==5 else np.linspace(0,1,len(values))
            points=[(x+57+w*t,y+280-224*v/top) for t,v in zip(axis,values)]
            draw.line(points,fill=color,width=4,joint='curve')
            if len(points)==5:
                for pt in points:
                    draw.circle(pt,5,fill=color)
    _,g,_,_=setup(root)
    for i,(tag,regions) in enumerate([('front',['fringe','temple','side','frame']),('tail',['tail','secondary'])]):
        x=50+850*i
        name='Front + sides' if i==0 else 'Ponytail + layers'
        plot(x,233,name+'    /    RMS by length (mm)',
             [results[k]['means'][tag]['rms_mm'] for k in KEYS],[(s,f'{s:.0%}') for s in STATIONS])
        series=[]
        for key in KEYS:
            mesh=np.load(root/f'{key}120.npy',mmap_mode='r')
            values=[]
            for v in g:
                if v['role'] in regions:
                    a=mesh[:,v['ids']]
                    values.append(np.sqrt((a*a).sum(2)@sample(v['u'])[2])*1000)
            series.append(np.mean(values,axis=0))
        plot(x,609,name+'    /    Midpoint over time (mm)',series,
             [(f/120,str(f)) for f in [0,17,29,46,71,85,102,120]],[85/120,102/120])
    text(im,45,993,'Vertical lines    /    F085 sudden stop    •    F102 recovery begins.    Traces use equal weight per lock in the attachment frame.',20,MUTED)
    im.save(root/'02-Flexibility.png')


def crop_center(h,f):
    if f<30:
        az,el,center,span,point=0,0,(0,-.01,1.704),.415,(0,-.092,1.733)
    elif f<47:
        az,el,center,span,point=68,2,(.035,.02,1.702),.465,(.076,-.033,1.725)
    elif f<72:
        az,el,center,span,point=137,3,(0,.135,1.636),.685,(.005,.16,1.757)
    else:
        az,el,center,span,point=168,3,(0,.203,1.451),1.05,(0,.255,1.45 if f<95 else 1.235)
    a,e=np.deg2rad([az,el])
    x=h[:3,:3]@point+h[:3,3]-center
    side=np.array([np.cos(a),np.sin(a),0])
    up=np.array([-np.sin(e)*np.sin(a),np.sin(e)*np.cos(a),np.cos(e)])
    return int(np.clip(round(160+x@side*384/span),88,232)),int(np.clip(round(192-x@up*384/span),66,318))


def compose(root,f,slow):
    im=Image.new('RGB',(W,912),BG)
    draw=ImageDraw.Draw(im)
    text(im,48,40,'RIFFAT     /     HAIR 07.1',24,CYAN,True)
    phases=[(0,'Idle'),(8,'Turn'),(18,'Reverse'),(30,'Tilt'),(47,'Vertical'),
            (72,'Travel + yaw'),(85,'Sudden stop'),(91,'Combined'),(103,'Recovery')]
    label=[s for i,s in phases if i<=f][-1]
    text(im,631,40,label,27,INK,True)
    text(im,1330,40,f'F {f:03}   /   120',24,MUTED)
    text(im,1560,40,'0.5×' if slow else '1.0×',27,GOLD,True)
    h=np.load(root/'drive.npz')['H'][f]
    u,v=crop_center(h,f)
    detail=['Bangs + eyes','Side roots','Ponytail base','Middle layers','Tail ends'][sum(f>=i for i in [30,47,72,95])]
    for i,key in enumerate(KEYS):
        x=48+336*i
        text(im,x,101,key+'     '+NAMES[i],24,COLORS[i],True)
        src=panel(root/key/f'{f:03}.png')
        im.paste(src,(x,129))
        text(im,x,544,detail,18,MUTED,True)
        im.paste(src.crop((u-88,v-66,u+88,v+66)).resize((320,240),Image.Resampling.LANCZOS),(x,571))
    draw.line((48,842,W-48,842),fill='#354453',width=4)
    draw.line((48,842,48+1664*f/120,842),fill=CYAN,width=4)
    for index,_ in phases:
        x=48+1664*index/120
        draw.line((x,834,x,850),fill=INK,width=2)
    text(im,48,879,CREDIT,18,MUTED)
    text(im,1166,879,'120 Hz    /    30 fps    /    Cycles CPU    /    1.82× detail',19,MUTED)
    return im


def video(root):
    args=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x912',
          '-r','30','-i','-','-c:v','libx264','-threads','4','-crf','15','-pix_fmt','yuv420p',
          '-movflags','+faststart',str(root/'01-Review.mp4')]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        for copies in (1,2):
            for f in range(121):
                raw=compose(root,f,copies==2).tobytes()
                for _ in range(copies):
                    proc.stdin.write(raw)
    if proc.returncode:
        raise RuntimeError('video failed')


if __name__=='__main__':
    root=Path(sys.argv[1])
    if 'charts' in sys.argv:
        results={k:json.loads((root/(k+'-metrics.json')).read_text()) for k in KEYS}
        coverage(root,results)
        diagnostic(root,results)
    if 'video' in sys.argv:
        video(root)
