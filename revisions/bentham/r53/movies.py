"""Create smartphone MP4 comparisons from real R5.3 captures. Run in the private work folder."""
import subprocess,wave,sys,tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
import numpy as np
out=Path('Review')
out.mkdir(exist_ok=True)
frames=[*range(60,111),*range(211,238)]
tests=[*range(58,111),*range(205,230)]
primary='#8ff2da'
ink='#141324'
fg='#f4f2ff'
light='#c2bcdd'
colors={'A':'#dbd5fb','B':'#86cdfa','C':'#ffccb4','D':primary}
titles={'A':'R5.2 asli','B':'Konservatif','C':'Natural','D':'Adaptif'}
@lru_cache(None)
def font(n):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',n)
def line(img,x,y,txt,n=17,fill=fg,anchor='lm'):
    ImageDraw.Draw(img).text((x,y),txt,font=font(n),fill=fill,anchor=anchor)
def label(img,x,y,k,size=18):
    line(img,x,y,k+'    '+titles[k],size,colors[k])
def layout(width,height,title,i,slow):
    img=Image.new('RGB',(width,height),ink)
    line(img,16,20,'BENTHAM    /    R5.3',14,primary)
    line(img,16,48,title,21)
    line(img,width-16,22,'F%03d'%i,16,fg,'rm')
    line(img,width-16,48,'0,5×' if slow else '1×',19,primary,'rm')
    return img
def photo(tag,i):
    return Image.open(f'soft/production/{tag}/F{i:03d}.png').convert('RGB')
def fixed(tag,view,i):
    return Image.open(f'{tag}/diagnostic/{view}/{i:04d}.png').convert('RGB')
def image(mode,i,slow):
    if mode=='Bars-D':
        pic=photo('D',i)
        if slow:
            ImageDraw.Draw(pic).rounded_rectangle((7,7,57,29),4,ink)
            line(pic,12,18,'0,5×',15,primary)
        return pic
    if mode=='Bars-ABCD':
        img=layout(528,1056,'Kamera produksi',i,slow)
        for j,tag in enumerate('ABCD'):
            x=8+(j%2)*260
            y=68+(j//2)*484
            label(img,x+3,y+15,tag)
            img.paste(photo(tag,i),(x,y+32))
        return img
    if mode=='Bars-AD':
        img=layout(724,768,'Kamera produksi',i,slow)
        for j,tag in enumerate('AD'):
            label(img,15+j*356,88,tag,21)
            img.paste(photo(tag,i).resize((348,618),Image.Resampling.LANCZOS),(10+j*356,110))
        line(img,15,749,'Cycles CPU    /    30 fps',15,light)
        return img
    if mode=='Deviation':
        img=layout(576,1280,'Perbedaan posisi D dari A',i,slow)
        for y,name,view in [(77,'Depan','front'),(594,'Belakang','rear')]:
            line(img,35,y+14,name,18,light)
            pic=Image.open(f'D/deviation/{view}/{i:04d}.png').convert('RGB')
            img.paste(pic.crop((0,24,504,498)),(36,y+34))
        line(img,35,1148,'Jarak antarvertex yang bersesuaian',20)
        for j,(name,col) in enumerate(zip(['0','1 mm','4 mm','≥10 mm'],['#454563','#41d8d8','#ffc440','#ff486f'])):
            x=34+j*129
            ImageDraw.Draw(img).rectangle((x,1190,x+20,1210),fill=col)
            line(img,x+28,1200,name,17,light)
        line(img,35,1251,'Warna menunjukkan perubahan posisi dalam mm.',16,light)
        return img
    if mode=='Detail':
        img=layout(616,1120,'Rambut, pita dan lipit',i,slow)
        for j,tag in enumerate('AD'):
            x=8+j*304
            label(img,x+7,89,tag,20)
            for k,(view,crop) in enumerate([('side',(88,3,416,327)),('rear',(22,80,482,466)),('front',(62,227,442,553))]):
                a=fixed(tag,view,i).crop(crop)
                img.paste(a.resize((296,round(a.height*296/a.width)),Image.Resampling.LANCZOS),(x,[112,440,725][k]))
        for k,(name,y) in enumerate([('01   Rambut dari samping',421),('02   Pita belakang',706),('03   Pakaian dan rok',1000)]):
            line(img,14,y,name,17,light)
        line(img,14,1052,'Kamera tetap    /    Pose asli Blender',18,primary)
        line(img,14,1086,'Cahaya diagnostik    ·    Tanpa musik',16,light)
        return img
    name={'Front':'Tampak depan','Side':'Tampak samping','Rear':'Tampak belakang'}[mode]
    img=layout(568,1174,name,i,slow)
    for j,tag in enumerate('AD'):
        y=68+j*543
        label(img,32,y+15,tag,18)
        img.paste(fixed(tag,mode.lower(),i).crop((0,10,504,514)),(32,y+33))
    line(img,32,1159,'Diagnostik gerak   /   30 fps',14,light)
    return img
def export(mode,idx,aud):
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        w,h=image(mode,idx[0],False).size
        path=out/(mode+'.mp4')
        args=['ffmpeg','-hide_banner','-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{w}x{h}','-framerate','30','-i','-']
        if aud:
            audio=Path(tmp)/'cut.wav'
            with wave.open('package/waw 2.wav') as wav,wave.open(str(audio),'wb') as outwav:
                outwav.setparams(wav.getparams())
                samples=wav.getframerate()//30
                assert samples*30==wav.getframerate()
                for i in idx:
                    wav.setpos((i-1)*samples)
                    outwav.writeframesraw(wav.readframes(samples))
                outwav.writeframesraw(bytes(2*len(idx)*samples*wav.getsampwidth()*wav.getnchannels()))
            args+=['-i',str(audio),'-c:a','aac','-b:a','160k']
        proc=subprocess.Popen(args+['-c:v','libx264','-preset','veryfast','-crf','15','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(path)],stdin=subprocess.PIPE)
        try:
            for repeat in (1,2):
                for i in idx:
                    pic=image(mode,i,repeat==2)
                    if i==94 and repeat==1:pic.save(out/(mode+'.jpg'),quality=95,subsampling=0)
                    raw=pic.tobytes()
                    for _ in range(repeat):proc.stdin.write(raw)
        finally:
            proc.stdin.close()
            if proc.wait()!=0:raise RuntimeError(mode)
        print(path,len(idx)*3,path.stat().st_size,flush=True)
if __name__=='__main__':
    for mode in sys.argv[1:]:
        export(mode,list(range(67,97)) if mode=='Bars-ABCD' else frames if mode.startswith('Bars-') else tests,mode.startswith('Bars-'))
