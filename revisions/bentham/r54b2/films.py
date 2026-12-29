"""Record synchronised comparisons. Layout labels remain outside the image."""
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
import numpy as np, cv2, subprocess as sp, json, sys
cv2.setNumThreads(1)
labels=dict(A='Acuan E',B='Natural',C='Ekspresif',D='Terpadu')
colors=dict(A='#D3CBFF',B='#FFE295',C='#B5DDFF',D='#FFA990',E='#7DE9CA')
views=dict(portrait='DEPAN',angle='TIGA PEREMPAT',side='SAMPING',rear='BELAKANG',
           macro='PONI',full='DURASI UTUH',ribbon='PITA',belt='SABUK',detail='CYCLES')
views.update(fasten='SABUK',hem='ROK',sleeve='MANSET',phone='UTUH')
@lru_cache(None)
def band(w,t,v,r):
    im=Image.new('RGB',(w,42),'#101826')
    pen=ImageDraw.Draw(im)
    font=ImageFont.truetype('DejaVuSans-Bold.ttf',18)
    pen.rectangle((0,0,6,41),fill=colors[t])
    pen.text((20,20),t+'   '+labels[t],font=font,fill=colors[t],anchor='lm')
    pen.text((w-16,20),views[v]+('    1×' if r==1 else '    0,5×'),
             font=ImageFont.truetype('DejaVuSans-Bold.ttf',15),anchor='rm',fill='#E1E9F4')
    return np.asarray(im)[:,:,::-1]

def film(w,name,shots,rates,cols=1,source='images',sound=False):
    out=w/'Review'/(name+'.mp4')
    proc=None
    count=0
    for rep in rates:
        for tags,view,first,last in shots:
            for f in range(first,last+1):
                tiles=[]
                for t in tags:
                    path=(w/source/t/view/f'{f:04d}.jpg' if view!='detail' else w/'soft/detail'/f'detail-{f}-{t}.png')
                    a=cv2.imread(str(path))
                    if a is None:raise FileNotFoundError(path)
                    tiles.append(a if view=='phone' else np.vstack((band(a.shape[1],t,view,rep),a)))
                frame=np.vstack([np.hstack(tiles[i:i+cols]) for i in range(0,len(tiles),cols)])
                H,W=frame.shape[:2]
                if proc is None:
                    audio=['-i',str(w/'finish/waw 2.wav'),'-af','aresample=48000,apad,atrim=end_sample=920000','-c:a','aac','-b:a','160k'] if sound else []
                    proc=sp.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-',
                        *audio,'-c:v','libx264','-pix_fmt','yuv420p','-threads','2','-crf',('16' if name[0] in '123' else '18'),'-preset',('veryfast' if name[0] in '123' else 'superfast'),'-movflags','+faststart',str(out)],stdin=sp.PIPE)
                    size=(H,W)
                assert size==(H,W)
                for _ in range(rep):
                    proc.stdin.write(frame.tobytes())
                    count+=1
    proc.stdin.close()
    assert proc.wait()==0
    meta=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(out)]))['streams']
    assert int(meta[0]['nb_frames'])==count and meta[0]['avg_frame_rate']=='30/1'
    assert len(meta)==1+int(sound)
    sp.run(['ffmpeg','-v','error','-xerror','-threads','1','-i',str(out),'-f','null','-'],check=True)
    print(name,count,size,out.stat().st_size,flush=True)
if __name__=='__main__':
    w=Path(sys.argv[1])
    (w/'Review').mkdir(exist_ok=True)
    def run(n,*args,**kw):
        if n[0] in sys.argv[2]:film(w,n,*args,**kw)
    run('1-Pita',[('AD','rear',87,161)]*2,[1,2])
    run('2-Profil',[('AD',v,87,161)for v in ['angle','side']],[1,2])
    run('3-Busana',[('AD',v,87,161)for v in ['fasten','hem','sleeve']],[1,2])
    for n,v in [('4-Empat','rear'),('5-Sudut','angle')]:
        run(n,[('ABCD',v,87,161)],[1,2],2)
    run('6-Cycles',[('AD','detail',92,113)]*3,[1,2])
    run('7-Utuh',[('D','phone',1,575)],[1],sound=True)
