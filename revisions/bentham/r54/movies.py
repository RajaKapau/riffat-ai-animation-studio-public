"""Create five vertical previews plus a synchronized two-up and five-up with live shot labels."""
import sys,subprocess as sp
from pathlib import Path
import numpy as np,cv2,json
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1)
root=Path(__file__).resolve().parent
plan=json.loads((root/'profiles/bars.json').read_text())
labels=dict(A="AMETHYST",B="REFINED",C="CONTINUOUS",D="CHOREOGRAPHY",E="DIRECTOR'S CUT")
ink='#141324'
white='#f8f4ff'
dim='#c3bbd6'
tints=['#f3a4bc','#bca0ff','#82cdc9','#ffd190','#88e1ff']
def font(size,bold=False):
    return ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',size)
def text(d,xy,s,size=16,c=white,b=False):
    d.text(xy,s,fill=c,font=font(size,b))
def board(labels_used,w,h,cols,rows):
    w0=w+12
    h0=h+44
    img=Image.new('RGB',(cols*w0+12,rows*h0+64),ink)
    dr=ImageDraw.Draw(img)
    text(dr,(15,10),'RIFFAT    /    BARS',22,white,True)
    text(dr,(img.width-257,16),'05.4     CAMERA STUDY     /     30 FPS',12,dim)
    boxes={}
    for i,k in enumerate(labels_used):
        x,y=12+i%cols*w0,52+i//cols*h0
        boxes[k]=(x,y+32)
        c=tints[ord(k)-65]
        dr.rounded_rectangle((x,y,x+28,y+25),6,c)
        text(dr,(x+8,y+2),k,16,ink,True)
        text(dr,(x+40,y+4),labels[k],14,c,True)
    if rows==2:
        x,y=18+2*w0,52+h0
        text(dr,(x,y+27),'BENTHAM',31,white,True)
        text(dr,(x,y+70),'BARS   /   CAMERA E',15,tints[-1],True)
        for i,(name,_,keys) in enumerate(plan['tracks']['E']):
            text(dr,(x+4,y+155+36*i),f'{keys[0][0]:03}    {name}',17,dim)
        text(dr,(x,y+411),'Pacing preview    /    CPU',13,dim)
    return np.asarray(img)[:,:,::-1].copy(),boxes
def enc(name,w,h,wav):
    return sp.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-framerate','30','-i','-','-i',wav,'-af','apad,atrim=end_sample=920000','-c:v','libx264','-threads','2','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart','Review/R54-'+name+'.mp4'],stdin=sp.PIPE)
def assemble(mode,wav):
    if mode=='ABCDE':
        w,h=252,448
        template,boxes=board(mode,w,h,3,2)
    elif mode=='AE':
        w,h=360,640
        template,boxes=board(mode,w,h,2,1)
    else:
        w,h=360,640
        boxes={mode:(0,0)}
        template=np.empty((h,w,3),np.uint8)
    p=enc(mode,*template.shape[1::-1],wav)
    for i in range(1,576):
        pix=template.copy()
        for k,(x,y) in boxes.items():
            img=cv2.imread(f'frames/{k}/{i:04}.png')
            assert img.shape==(640,360,3)
            pix[y:y+h,x:x+w]=cv2.resize(img,(w,h),interpolation=cv2.INTER_AREA)
        if mode=='ABCDE':
            j=sum(i>=keys[0][0] for _,_,keys in plan['tracks']['E'])-1
            cv2.rectangle(pix,(538,700+j*36),(541,718+j*36),(255,225,136),-1)
            cv2.putText(pix,f'F {i:03}   /   575',(548,679),cv2.FONT_HERSHEY_DUPLEX,.57,(250,249,248),1,cv2.LINE_AA)
            cv2.line(pix,(548,914),(548+round(220*i/575),914),(255,225,136),3)
        p.stdin.write(pix.tobytes())
    p.stdin.close()
    assert p.wait()==0
if __name__=='__main__':
    for m in sys.argv[2:]:
        assemble(m,sys.argv[1])
        print(m,flush=True)
