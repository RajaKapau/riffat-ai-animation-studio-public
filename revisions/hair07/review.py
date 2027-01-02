"""Compose the three private deliverables using the same frame indices for all candidates."""
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
from PIL import Image,ImageDraw
from drive import benchmark
from engine import capsules,parameters
from solve import source
from measure import gap,norm

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hair04'))
from review04 import text,panel,BG,INK,MUTED,CYAN,GOLD

names=['A    Legacy','B    Regional XPBD','C    Distributed']
palette=[MUTED,CYAN,GOLD]
credit='Gratia   /   Silver Palace     •     MMD   SheepyLord'
red='#FF756B'


def headings(im,w,step,y):
    for i,name in enumerate(names):
        text(im,w+i*step,y,name,21,palette[i],True)


def video(root):
    args=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x600',
          '-r','30','-i','-','-c:v','libx264','-threads','3','-crf','15','-pix_fmt','yuv420p',
          '-movflags','+faststart',str(root/'01-Motion.mp4')]
    phases=[(0,'Idle'),(8,'Turn'),(19,'Reverse'),(30,'Tilt'),(47,'Vertical'),
            (72,'Travel + yaw'),(85,'Stop'),(91,'Combined'),(103,'Settle')]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as out:
        for copies,rate in ((1,'1.0×'),(2,'0.5×')):
            for f in range(121):
                im=Image.new('RGB',(1080,600),BG)
                text(im,32,29,'RIFFAT    /    HAIR 07     +     MOTION STUDY',18,CYAN,True)
                text(im,613,29,[s for i,s in phases if i<=f][-1],21,INK,True)
                text(im,835,29,f'F {f:03}   /   120',18,MUTED)
                text(im,985,29,rate,22,GOLD,True)
                headings(im,34,344,80)
                for j,key in enumerate('ABC'):
                    pic=panel(root/key/f'{f:03}.png')
                    im.paste(pic.resize((324,396),Image.Resampling.LANCZOS),(34+j*344,106))
                draw=ImageDraw.Draw(im)
                draw.line((34,531,1046,531),fill='#384657',width=4)
                draw.line((34,531,34+1012*f/120,531),fill=CYAN,width=4)
                for i,_ in phases:
                    x=34+1012*i/120
                    draw.line((x,525,x,537),fill=INK,width=2)
                text(im,34,566,credit,16,MUTED)
                text(im,688,566,'120 Hz    /    30 fps    /    Cycles CPU',17,MUTED)
                for _ in range(copies):
                    out.stdin.write(im.tobytes())
    if out.returncode:
        raise RuntimeError('video failed')


def stills(root):
    im=Image.new('RGB',(1232,1176),BG)
    text(im,28,32,'RIFFAT     /     HAIR 07     +     CLOSE STUDY',18,CYAN,True)
    text(im,855,32,'Cycles CPU     /     6 spp     /     120 Hz',18,MUTED)
    headings(im,28,396,84)
    for row,(tag,title) in enumerate([('bangs','01    Fringe   /   F013'),('side','02    Side locks   /   F044'),
                                      ('tail','03    Ponytail   /   F035')]):
        y=106+row*340
        for j,key in enumerate('ABC'):
            im.paste(panel(root/key/(tag+'.png')),(28+j*396,y))
        text(im,28,y+313,title,18,INK,True)
    text(im,28,1147,credit,16,MUTED)
    im.save(root/'02-Detail.png')


def diagram(root):
    qc=json.loads((root/'QC.json').read_text())
    p,g,_=source(root)
    c=capsules(p,*benchmark(120,np.array(p['pivot'])))
    props=parameters(g,p,True)[0]
    delta=np.load(root/'C120.npz')['guide']
    bind=np.load(root/'bind.npy')
    f=round(qc['C']['guides']['120']['post_peak_frame']*4)
    moved=bind+delta[f]
    im=Image.new('RGB',(1460,990),BG)
    text(im,40,37,'RIFFAT     /     HAIR 07     +     ENGINEERING',20,CYAN,True)
    text(im,40,90,'Guide response and contact',38,INK,True)
    text(im,40,148,f'C    /    F {f/4:g}    •    Side projection',23,INK,True)
    draw=ImageDraw.Draw(im)
    def xy(v):
        return (190+v[1]*495,245+(1.96-v[2])*495)
    for obj in c[f]:
        draw.line([xy(obj[:3]),xy(obj[3:6])],fill='#213145',width=max(1,int(obj[6]*990)))
        for pt in [obj[:3],obj[3:6]]:
            draw.circle(xy(pt),obj[6]*495,fill='#213145')
    for i,a in enumerate(bind):
        draw.line([xy(pt) for pt in a],fill='#8490A2',width=2)
    for i,a in enumerate(moved):
        draw.line([xy(pt) for pt in a],fill=CYAN,width=2)
        for pt in a:
            draw.circle(xy(pt),2,fill=CYAN)
    for s in (1,.5):
        before=s*bind[:,1:]+(1-s)*bind[:,:-1]
        after=s*moved[:,1:]+(1-s)*moved[:,:-1]
        for init,now in zip(c[0],c[f]):
            allowed=np.minimum(gap(before,init),now[6]+props[:,1:,6])
            for pt in after[(allowed-gap(after,now)>1e-5)&(props[:,1:,0]>0)]:
                draw.circle(xy(pt),6,fill=red)
    text(im,40,700,'Bind',18,MUTED,True)
    text(im,116,700,'Moved',18,CYAN,True)
    text(im,217,700,'Extra depth > 0.01 mm',18,red,True)
    text(im,596,148,'Regional peak    /    mm',23,INK,True)
    headings(im,786,210,195)
    for r,k in enumerate(p['regions']):
        y=245+52*r
        text(im,596,y,k.title(),20)
        for j,key in enumerate('ABC'):
            val=qc[key]['regions'][k]['peak']
            x=786+j*210
            text(im,x,y,f'{val:.1f}',19,palette[j],True)
            draw.line((x+62,y,x+184,y),fill='#293544',width=8)
            if val:
                draw.line((x+62,y,x+62+122*min(val/120,1),y),fill=palette[j],width=8)
    text(im,596,700,'Bars capped at 120 mm. Values show the full peak.',18,MUTED)
    for j,k in enumerate(('eyes','body','interlock')):
        x=40+469*j
        ys=[[row[key][k]['total']-row['static'][k] for row in qc['surface'].values()] for key in 'ABC']
        m=max(1,np.abs(ys).max())
        text(im,x,770,['Eye surfaces','Body + outfit','Between clumps'][j]+f'    /    ±{m}',19,INK,True)
        draw.line((x,853,x+418,853),fill='#516075',width=1)
        for v,col in zip(ys,palette):
            draw.line([(x+i*418/120,853-58*a/m) for i,a in enumerate(v)],fill=col,width=2)
    text(im,40,953,'Net triangle pairs vs. matched pose, F000–120. A, B and C use the colors above. Pair counts do not measure depth.',18,MUTED)
    im.save(root/'03-Diagnostic.png')


if __name__=='__main__':
    root=Path(sys.argv[1])
    stills(root)
    diagram(root)
    video(root)
