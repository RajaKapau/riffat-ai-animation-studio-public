"""Preview-only, original WAV on every 30 fps stream."""
import sys,subprocess as sp,json
from graphics import Graphics,composite,cv,np,Path

class Film:
    def __init__(self,d,w,name,size='540x960'):
        self.p=sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24',
            '-s',size,'-framerate','30','-i','-','-i',str(d/'waw 2.wav'),'-map','0:v','-map','1:a',
            '-c:a','aac','-b:a','192k','-filter_threads','1','-c:v','libx264','-pix_fmt','yuv420p',
            '-preset','veryfast','-crf','16','-threads','1','-movflags','+faststart',
            str(w/'review'/(name+'.mp4'))],stdin=sp.PIPE)
    def put(self,image):self.p.stdin.write(image.tobytes())
    def close(self):
        self.p.stdin.close()
        assert self.p.wait()==0

def graphics(d,w,tag,styles):
    q=np.loadtxt(w/'score.csv',delimiter=',')
    x=np.load(w/(tag+'-plates.npy'),'r')
    assert x.shape==(575,960,540,4) and len(q)==575
    g=Graphics()
    for style in styles:
        video=Film(d,w,'MG-'+style)
        metrics=[]
        for i,(plate,cue) in enumerate(zip(x,q)):
            bg=g.render(style,cue)
            rgba=plate
            img=composite(bg,rgba)
            alpha=rgba[:,:,3]
            # No foreground pixels may be overwritten. Measure both outline contrast and temporal jumps.
            mask=alpha==255
            mismatch=cv.absdiff(img,cv.cvtColor(rgba,cv.COLOR_RGBA2BGR))
            assert cv.norm(mismatch,cv.NORM_INF,mask.view('u1'))==0
            gray=cv.cvtColor(img,cv.COLOR_BGR2GRAY)
            contour=cv.morphologyEx(alpha,cv.MORPH_GRADIENT,np.ones((5,5),'u1'))>210
            luma=cv.morphologyEx(gray,cv.MORPH_GRADIENT,np.ones((7,7),'u1'))
            assert np.count_nonzero(contour)>1000
            contrast=cv.mean(luma,contour.view('u1'))[0]
            if i==0:first=bg
            delta=cv.norm(bg,prev,cv.NORM_L1)/bg.size if i else 0.
            prev=bg
            metrics.append((i+1,contrast,delta,alpha.mean(),gray.mean()))
            video.put(img)
            if i%100==0:print(style,i,flush=True)
        video.close()
        metrics[0]=(*metrics[0][:2],cv.norm(first,prev,cv.NORM_L1)/bg.size,*metrics[0][3:])
        np.savetxt(w/f'MG-{style}.csv',metrics,fmt='%.5f',delimiter=',',
                   header='frame,outline_luma_range,background_change,mean_alpha,mean_luma')

def bounce(d,w):
    tags=['G30','G35','H30','H35']
    solid=np.empty((960,540,3),'u1')
    solid[:]=(246,238,244)
    for tag in tags:
        video=Film(d,w,tag)
        for plate in np.load(w/(tag+'-plates.npy'),'r'):
            assert plate[:,:,3].max()==255
            out=cv.add(cv.cvtColor(plate,cv.COLOR_RGBA2BGR),
                       cv.multiply(solid,cv.cvtColor(255-plate[:,:,3],cv.COLOR_GRAY2BGR),scale=1/255))
            video.put(out)
        video.close()
        print(tag,flush=True)
    video=Film(d,w,'Compare-Bounce','1080x960')
    crops=[np.load(w/(tag+'-crops.npy'),'r') for tag in tags]
    for i in range(575):
        tiles=[]
        for j,tag in enumerate(tags):
            head=np.full((40,540,3),(44,31,37),'u1')
            head[:,:6]=(209,214,122) if j<2 else (154,190,254)
            cv.putText(head,tag+'    /    Bounce '+str(float(tag[1:])/10),(18,27),cv.FONT_HERSHEY_SIMPLEX,.61,(246,233,254),1,cv.LINE_AA)
            cv.putText(head,f'F{i+1:03}',(470,26),cv.FONT_HERSHEY_SIMPLEX,.53,(235,204,232),1,cv.LINE_AA)
            tiles.append(np.vstack([head,crops[j][i]]))
        video.put(np.vstack([np.hstack(tiles[:2]),np.hstack(tiles[2:])]))
    video.close()

if __name__=='__main__':
    d,w=map(Path,sys.argv[1:3])
    if sys.argv[3]=='bounce':bounce(d,w)
    else:graphics(d,w,sys.argv[3],sys.argv[4])
