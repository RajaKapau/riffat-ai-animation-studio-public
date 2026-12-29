"""Assemble synchronized comparisons from diagnostic cameras and the physical camera samples."""
import sys,os,csv,json,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from functools import lru_cache
from itertools import chain
home=Path(__file__).resolve().parent
work,out,mode=sys.argv[1:4]
work=Path(work);out=Path(out)
out.mkdir(exist_ok=True,parents=True)
folders={'A':'A','B':'SoftB','C':'SoftC','D':'D'}
titles={'A':'R5.1C','B':'Konservatif','C':'Terkoordinasi','D':'Adaptif'}
colors={'A':'#c5c7db','B':'#a3bdff','C':'#dec0ff','D':'#6defd9'}
def font(n):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',n)
small,middle,bold=map(font,[14,16,19])
sequence={}
table=work/'evidence/sequence.csv'
if not table.exists():table=home/'evidence/sequence.csv'
with table.open() as f:
    for row in csv.DictReader(f):sequence[row['version'],int(row['frame'])]=row
def frameid(i):return 'F%03d'%i
@lru_cache(maxsize=16)
def screen(mode,speed):
    w,h=(252,448) if mode=='Bars' else (304,472)
    label={'front':'DEPAN','side':'SAMPING','quarter':'TIGA PEREMPAT','rear':'BELAKANG','full':'DEPAN  +  SAMPING','Bars':'KAMERA BARS'}[mode]
    variants=[('A','front'),('A','side'),('D','front'),('D','side')] if mode=='full' else [(c,mode) for c in 'ABCD']
    width=4*w+40
    canvas=Image.new('RGB',(width,h+168),'#10101d')
    draw=ImageDraw.Draw(canvas)
    draw.text((14,11),'BENTHAM   /   R5.2',font=bold,fill='#fbf6ff')
    draw.text((width//2,12),label,font=middle,anchor='mt',fill='#c6c4e6')
    draw.text((width-18,12),speed,font=middle,anchor='rt',fill='#78e6d3')
    for i,(tag,view) in enumerate(variants):
        x=8+i*(w+8)
        draw.rounded_rectangle((x,44,x+w-1,82),5,'#212234')
        if mode=='full':txt=tag+'    '+titles[tag]+'   /   '+('Depan' if view=='front' else 'Samping')
        else:txt=tag+'    '+titles[tag]
        draw.text((x+w//2,63),txt,font=middle,fill=colors[tag],anchor='mm')
    return canvas,variants,w,h
def stream(vid,size,fps=30,sound=None):
    args=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-video_size','%dx%d'%size,'-framerate',str(fps),'-i','-']
    if sound:args+=['-i',str(sound),'-c:a','aac','-b:a','160k','-af','apad,atrim=end_sample=920000']
    args+=['-c:v','libx264','-preset','veryfast','-crf','17','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(vid)]
    return subprocess.Popen(args,stdin=subprocess.PIPE)
def sample(tag,view,i):
    if view=='Bars':path=work/'soft/production'/tag/(frameid(i)+'.png')
    else:path=work/folders[tag]/'view'/view/f'{i:04d}.png'
    return Image.open(path).convert('RGB')
def panel(i,mode,rep,start,end):
    bg,views,w,h=screen(mode,'1×' if rep==1 else '0,5×')
    img=bg.copy()
    draw=ImageDraw.Draw(img)
    for col,(tag,view) in enumerate(views):
        x=8+col*(w+8)
        img.paste(sample(tag,view,i),(x,87))
        row=sequence[tag,i]
        if mode!='Bars':
            flex=[float(row['flex_deg_'+q]) for q in 'LR']
            y=h+105
            draw.text((x+w//2,y),'L  %.1f°     /     R  %.1f°'%tuple(flex),font=small,anchor='mm',fill=colors[tag])
    y=h+135
    note='Tekuk lutut   /   L kiri   R kanan' if mode!='Bars' else 'Cycles CPU   /   4 sampel'
    draw.text((12,y),note,font=small,fill='#bcbbd2',anchor='lm')
    draw.text((img.width-12,y),'%s     •     30 fps'%frameid(i),font=small,fill='#efecff',anchor='rm')
    line=img.width-24
    draw.rectangle((12,y+17,12+line,y+20),fill='#383a52')
    draw.rectangle((12,y+17,12+line*(i-start+1)/(end-start+1),y+20),fill='#79e2ce')
    return img
def main():
    full=mode in ('full','front','side')
    ranges=[(1,575)] if full else ([(75,110)] if mode=='Bars' else [(81,158),(211,254)])
    name={'full':'Bentham-AD','front':'Front','side':'Side','quarter':'Quarter','rear':'Rear','Bars':'Bars-ABCD','slow':'Slow'}[mode]+'.mp4'
    pairs=[(mode,1)] if full else [(mode,1),(mode,2)]
    if mode=='slow':pairs=[('front',2),('side',2)]
    vid=out/name
    ff=None
    try:
        for view,rep in pairs:
            for start,end in ranges:
                for i in range(start,end+1):
                    img=panel(i,view,rep,start,end)
                    if ff is None:ff=stream(vid,img.size,sound=work/'Candidate/waw 2.wav' if full else None)
                    if i in (94,108,225) and mode!='slow':img.save(out/(mode+'-'+frameid(i)+'.jpg'),quality=96,subsampling=0)
                    raw=img.tobytes()
                    for _ in range(rep):ff.stdin.write(raw)
    finally:
        if ff:
            ff.stdin.close()
            if ff.wait():raise RuntimeError('Encoding failed')
    print(vid,vid.stat().st_size)
if __name__=='__main__':main()
