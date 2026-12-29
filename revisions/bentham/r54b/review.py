"""Phone proofs made from evaluated mesh stills. No camera animation or interpolation."""
from pathlib import Path
import cv2,numpy as np,subprocess as sp,sys,json
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
cv2.setNumThreads(1)
folder,source,ref=map(Path,sys.argv[1:4])
out=folder/'Review'
out.mkdir(exist_ok=True)
reference=np.load(ref,'r')
ink='#141825'
white='#faf7ff'
pale='#d9c5ff'
mint='#80efda'
names={'detail':'Cycles','front':'Poni','back':'Belakang','profile':'Profil','ribbon':'Pita','belt':'Lipit pinggang',
       'cuff':'Manset','rim':'Tepi rok','wide':'Seluruh frasa','ref':'Endfield'}
tags={'A':'Baseline','B':'Konservatif','C':'Bebas','D':'Terkalibrasi','R':'Referensi'}
@lru_cache(None)
def font(size,bold):
    return ImageFont.truetype('/usr/share/fonts/truetype/open-sans/OpenSans-'+('Bold' if bold else 'Regular')+'.ttf',size)
def label(image,x,y,text,size,fill=white,bold=False,right=False):
    ImageDraw.Draw(image).text((x,y),text,font=font(size,bold),fill=fill,anchor='rm' if right else 'lm')
def panel(name,tag,frame,side):
    if tag=='R':
        image=Image.fromarray(reference[frame-1][:,:,::-1])
    elif name=='detail':
        image=Image.open(folder/'soft'/'detail'/f'detail-{frame}-{tag}.png')
    else:
        path=folder/'images'/tag/name/f'{frame:04d}.jpg'
        image=Image.open(path)
    if image.width!=side:
        image=image.resize((side,round(side*image.height/image.width)),Image.Resampling.LANCZOS)
    return image
def card(name,frame,speed,layout):
    wide=layout=='wide'
    grid=layout=='four'
    match=layout=='ref'
    side=432 if name=="detail" else 540 if wide else 400 if grid else 576
    nx=2 if wide or grid else 1
    ny=1 if wide else 2
    h=744 if wide else side
    step=h+46
    width=nx*(side+4)-4
    pic=Image.new('RGB',(width,ny*step+56),ink)
    title='BENTHAM     /     '+('Frasa setara' if match else names[name])
    label(pic,16,26,title,21,white,True)
    label(pic,width-16,26,('0,5×' if speed==2 else '1×')+f'    F{frame:03d}',21,pale,True,True)
    for i,k in enumerate('ABCD' if grid else 'RD' if match else 'AD'):
        view='ref' if k=='R' else name
        x=(i%nx)*(side+4)
        y=56+(i//nx)*step
        pic.paste(panel(view,k,frame,side),(x,y))
        color=mint if k=='D' else pale
        ImageDraw.Draw(pic).rectangle((x+14,y+h+13,x+17,y+h+33),fill=color)
        label(pic,x+28,y+h+22,(tags[k]+'  /  Endfield') if k=='R' else k+'    '+tags[k],20,color,True)
        label(pic,x+side-14,y+h+22,'MP4 SUMBER' if k=='R' else ('R5.3 D' if k=='A' else 'R5.4B')+('   •   4 spp' if name=='detail' else '   •   CPU'),16,'#c6c5d9',False,True)
    return pic

def make(stem,layout,segments,audio=False):
    frames=[(name,f,slow)for name,a,b,slow in segments for f in range(a,b+1)]
    count=sum(v[-1] for v in frames)
    path=out/(stem+'.mp4')
    w,h=card(*frames[0],layout).size
    cmd=['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','30','-i','-']
    if audio:
        assert len(segments)==1 and segments[0][3]==1
        cmd+=['-ss',str((segments[0][1]-1)/30),'-i',str(source/'waw 2.wav'),'-af',f'apad,atrim=end_sample={count*1600}',
              '-c:a','aac','-b:a','160k']
    cmd+=['-c:v','libx264','-crf','17','-preset','veryfast','-pix_fmt','yuv420p','-threads','2',
          '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
          '-vf','scale=in_range=full:out_range=limited:out_color_matrix=bt709','-movflags','+faststart',str(path)]
    with sp.Popen(cmd,stdin=sp.PIPE) as p:
        for frame in frames:
            payload=card(*frame,layout).tobytes()
            for i in range(frame[2]):p.stdin.write(payload)
        p.stdin.close()
        assert p.wait()==0
    probe=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))
    v=probe['streams'][0]
    assert (v['width'],v['height'],v['r_frame_rate'],int(v['nb_frames']))==(w,h,'30/1',count)
    assert len(probe['streams'])==1+int(audio)
    if audio:assert abs(float(probe['streams'][1]['duration'])-count/30)<.002
    sp.run(['ffmpeg','-v','error','-xerror','-threads','2','-i',str(path),'-f','null','-'],check=True)
    meta=dict(file=path.name,size=path.stat().st_size,frames=count,width=w,height=h,audio=audio,fps=30,segments=segments,decoded=True)
    print(stem,count,meta['size'],flush=True)
    (folder/'qc'/(stem+'.json')).write_text(json.dumps(meta,indent=2)+'\n')
jobs=[
 ('01-Utuh','wide',[('wide',1,575,1)],True),
 ('02-Rambut','dual',[(v,a,b,s) for s in (1,2) for v,a,b in [
     ('front',1,53),('front',87,147),('profile',1,53),('back',1,53),('back',215,257)]]),
 ('03-Aksesori','dual',[(v,a,b,s) for s in (1,2) for v,a,b in [
     ('ribbon',87,158),('belt',215,257),('rim',87,135),('cuff',87,135)]]),
 ('04-ABCD','four',[(v,a,b,s)for s in (1,2)for v,a,b in [
     ('front',1,53),('front',87,150),('ribbon',87,150)]]),
 ('05-Frasa','ref',[('front',87,173,1)],True),
 ('06-Poni','dual',[('front',1,53,1)],True),
 ('07-Cycles','dual',[('detail',11,54,1),('detail',11,54,2)])]
for i,item in enumerate(jobs,1):
    if len(sys.argv)==4 or str(i) in sys.argv[4:]:make(*item)
