"""Evaluate slide coverage on decoded control frames. No time change to the source rig."""
import cv2 as cv,numpy as np,subprocess as sp,json,sys
from pathlib import Path
def compose(frames,index,windows):
    for start,end,axis in windows:
        if start<=index<=end:
            a,b=frames[start-2],frames[end]
            t=(index-start+1)/(end-start+2)
            t=t*t*(3-2*t)
            h,w=a.shape[:2]
            if axis=='up':
                y=round(t*h)
                return np.vstack([a[y:],b[:y]])
            x=round(t*w)
            return np.hstack([b[:,w-x:],a[:,:w-x]])
    return frames[index-1]
def run(root):
    p=json.loads(Path(__file__).with_name('profile.json').read_text())
    w=root/'d1'
    windows=p['mask']
    cap=cv.VideoCapture(str(root/'R542-7-Utuh.mp4'))
    frames=[]
    cv.setNumThreads(1)
    while True:
        ok,x=cap.read()
        if not ok:break
        frames.append(cv.resize(x,(324,576),interpolation=cv.INTER_AREA))
    assert len(frames)==p['count']
    video=sp.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','648x576','-r',str(p['fps']),'-i','-','-i',str(root/'fabric542/finish/waw 2.wav'),'-af','apad','-shortest','-c:a','aac','-c:v','libx264','-crf','17','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart',str(root/'D1-04.mp4')],stdin=sp.PIPE)
    for i,x in enumerate(frames,1):
        y=compose(frames,i,windows)
        video.stdin.write(np.hstack([x,y]).tobytes())
    video.stdin.close()
    assert video.wait()==0
    cv.imwrite(str(w/'Slides.jpg'),np.vstack([np.hstack([cv.resize(compose(frames,int(i),windows),(135,240)) for i in np.linspace(a-1,b+1,5)]) for a,b,_ in windows]))
if __name__=='__main__':run(Path(sys.argv[1]))
