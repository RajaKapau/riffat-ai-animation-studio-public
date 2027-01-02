"""Private owner review, one common timeline. No per-candidate crop or retiming."""
import sys,subprocess,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from qc import KEYS,read,np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hair04'))
from review04 import text,panel,BG,INK,CYAN,MUTED,GOLD

COLORS=['#CCD6E5','#B8A6FF','#68BFFF',CYAN,'#FF986D']
TITLES=['Legacy','Distributed','Calibrated','Hierarchical','Expressive']
LINE='#304152'
SHOTS=[('main',0,17,'Turn','Front'),('main',17,30,'Reverse','Front'),
       ('main',30,47,'Tilt','Side'),('wide',17,47,'Reverse + tilt   /   replay','Rear'),
       ('main',47,72,'Vertical','Ponytail base'),('main',72,85,'Travel + yaw','Rear'),
       ('main',85,91,'Sudden stop','Rear'),('main',91,103,'Combined','Rear'),
       ('main',103,121,'Recovery','Rear'),('natural',121,151,'NewYear67','Head + torso')]
TIMELINE=[(group,f,action,view) for group,a,b,action,view in SHOTS for f in range(a,b)]


def compose(root,i,slow):
    group,f,title,view=TIMELINE[i]
    folder=root if group=='main' else root/group
    im=Image.new('RGB',(2400,864),BG)
    draw=ImageDraw.Draw(im)
    text(im,48,52,'RIFFAT    /    HAIR 07.2',30,CYAN,True)
    text(im,770,52,title+'     ·     '+view,32,INK,True)
    label=f'F  {f:03}' if f<121 else f'NY  {f-121+62:03}'
    text(im,1995,53,label,30,MUTED,True)
    text(im,2226,52,'0.5×' if slow else '1.0×',33,GOLD,True)
    for j,k in enumerate(KEYS):
        x=48+464*j
        text(im,x,139,k,36,COLORS[j],True)
        text(im,x+75,140,TITLES[j],29,INK,True)
        draw.line((x,178,x+447,178),fill=COLORS[j],width=4)
        plate=panel(folder/k/f'{f:03}.png')
        assert plate.size==((448 if group=='wide' else 320),384)
        if group!='wide':
            plate=plate.resize((448,538),Image.Resampling.LANCZOS)
        im.paste(plate,(x,192+(538-plate.height)//2))
    draw.line((48,762,2352,762),fill=LINE,width=5)
    draw.line((48,762,48+2304*(i+1)/len(TIMELINE),762),fill=CYAN,width=5)
    for q,row in enumerate(TIMELINE):
        if q==0 or row[2]!=TIMELINE[q-1][2]:
            x=48+2304*q/len(TIMELINE)
            draw.line((x,753,x,771),fill=INK,width=3)
    text(im,48,812,'Gratia   /   Silver Palace     •     MMD   SheepyLord',24,MUTED)
    if group=='natural':
        font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc',25)
        draw.text((1050,812),'NewYear67    /    ⑨依くん',font=font,fill=GOLD,anchor='lm')
    text(im,1770,812,'Cycles CPU     /     120 Hz     /     30 fps',25,MUTED)
    return im


def video(root):
    args=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
          '-s','2400x864','-r','30','-i','-','-c:v','libx264','-threads','4',
          '-crf','15','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',
          str(root/'01-Review.mp4')]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        for count in (1,2):
            for i in range(len(TIMELINE)):
                raw=compose(root,i,count==2).tobytes()
                for _ in range(count):
                    proc.stdin.write(raw)
    if proc.returncode:
        raise RuntimeError('encoding failed')


def base(n,title,note):
    im=Image.new('RGB',(1800,1140),BG)
    text(im,54,46,f'RIFFAT    /    HAIR 07.2      +      {n:02}     /     GRATIA',22,CYAN,True)
    text(im,54,111,title,42,INK,True)
    text(im,54,167,note,22,MUTED)
    for i,k in enumerate(KEYS):
        text(im,54+345*i,229,k+'    '+TITLES[i],23,COLORS[i],True)
    return im


def plot(im,x,y,title,curves,labels,step=5,events=False):
    d=ImageDraw.Draw(im)
    text(im,x,y,title,24,INK,True)
    lo=min(0,math.floor(np.min(curves)/step)*step)
    hi=max(step,math.ceil(np.max(curves)/step)*step)
    def point(i,v):
        return x+61+i*713,y+287-235*(v-lo)/(hi-lo)
    for v in np.linspace(lo,hi,5):
        d.line([point(0,v),point(1,v)],fill=LINE,width=2)
        text(im,x,point(0,v)[1],f'{v:.1f}' if v%1 else f'{int(v)}',16,MUTED)
    for t,name in labels:
        text(im,point(t,0)[0]-12,y+314,name,17,MUTED)
    if events:
        for f in [17,29,46,85,102]:
            d.line([point(f/120,lo),point(f/120,hi)],fill='#536578',width=2)
    for curve,col in zip(curves,COLORS):
        ts=np.linspace(0,1,len(curve)) if events else [v for v,_ in labels]
        path=[point(i,v) for i,v in zip(ts,curve)]
        d.line(path,fill=col,width=4,joint='curve')
        if not events:
            for pt in path:
                d.circle(pt,5,fill=col)


def charts(root,q):
    axis=[(i/120,str(i)) for i in [0,17,29,46,71,85,102,120]]
    def get(k,role):
        return q[k]['motion']['regions'][role]
    im=base(2,'What moves during the turn?','Head-local tracking   /   Horizontal axis in source frames   /   Identical 30 fps samples')
    for i,r in enumerate(['front','ponytail']):
        x=54+876*i
        label=['Front + sides','Ponytail'][i]
        plot(im,x,300,label+'    /    Mean tip position X   ·   mm',
             [np.array(get(k,r)['tip_net_mm'])[:,0] for k in KEYS],axis,20,True)
        plot(im,x,691,label+'    /    Outer contour shift   ·   px',
             [get(k,r)['projection']['envelope_px'] for k in KEYS],axis,10,True)
    text(im,54,1091,'Vertical lines mark input changes. The contour tracks the outer bounds before occlusion. Each view uses its own fixed scale.',20,MUTED)
    im.save(root/'02-Motion-Character.png')
    im=base(3,'From attachment to tip','RMS displacement in mm   /   Equal weight per lock   /   Positions measured along the mapped length')
    for i,(reg,title) in enumerate([('fringe','Fringe'),('side','Side locks'),('tail','Primary ponytail'),('secondary','Secondary layers')]):
        plot(im,54+876*(i%2),300+391*(i//2),title,
             [get(k,reg)['station_rms_mm'] for k in KEYS],[(u,f'{u:.0%}') for u in q['stations']])
    text(im,54,1091,'The attachment stays at 0%. Measurements begin at 10%. See QC for temple, face-framing, wisp and nape groups.',20,MUTED)
    im.save(root/'03-Regional-Dynamics.png')
    if 'triangle_series' not in q:
        return
    im=base(4,'Contact and deformation','Controlled sequence   /   Peak new triangle pairs vs. the same pose   /   Guide depth is a proxy, in mm')
    draw=ImageDraw.Draw(im)
    rows=[('Eye pairs',lambda a:a['triangle_counts']['eyes']['new_peak'],0),
          ('Head pairs',lambda a:a['triangle_counts']['head']['new_peak'],0),
          ('Body pairs',lambda a:a['triangle_counts']['body']['new_peak'],0),
          ('Accessory pairs',lambda a:a['triangle_counts']['accessory']['new_peak'],0),
          ('Between locks',lambda a:a['triangle_counts']['interlock']['new_peak'],0),
          ('Between locks   /   mm',lambda a:a.get('proxy',{}).get('interlock',{}).get('peak_mm'),3),
          ('P99 strain   /   %',lambda a:a['strain']['abs_p99']*100,2),
          ('Peak extension   /   %',lambda a:a['strain']['max_extension']*100,2),
          ('Peak compression   /   %',lambda a:a['strain']['max_compression']*100,2),
          ('60 vs 120 Hz   /   mm',lambda a:a['rate_rms_mm'],2)]
    for j,k in enumerate(KEYS):
        text(im,420+j*273,307,k,22,COLORS[j],True)
    for i,(title,fn,n) in enumerate(rows):
        y=370+70*i
        text(im,54,y,title,22,INK,True)
        values=[fn(q[k]) for k in KEYS]
        for j,v in enumerate(values):
            x=420+j*273
            text(im,x,y,'n/a' if v is None else f'{v:.{n}f}',22,INK)
            draw.line((x,y+24,x+213,y+24),fill=LINE,width=6)
            if v:
                draw.line((x,y+24,x+213*v/max(a or 0 for a in values),y+24),fill=COLORS[j],width=6)
    text(im,54,1091,'Bars scale within each row. Triangle counts include transparent surfaces. A has no XPBD depth measurement.',20,MUTED)
    im.save(root/'04-Collision-QC.png')


if __name__=='__main__':
    root=Path(sys.argv[1])
    if 'charts' in sys.argv:
        charts(root,read(root/('engineering.json' if (root/'engineering.json').exists() else 'motion.json')))
    if 'video' in sys.argv:
        video(root)
