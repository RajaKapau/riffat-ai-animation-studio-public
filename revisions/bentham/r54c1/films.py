"""Assemble portable, synchronized review films from a common diagnostic camera plate."""
import cv2 as cv,numpy as np,json,subprocess,sys
from pathlib import Path
from design import frame,configuration
cv.setNumThreads(1)
class Film:
    def __init__(self,path,w,h,fps=30,music=None):
        args=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r',str(fps),'-i','-']
        if music:args+=['-i',str(music),'-af','aresample=48000,apad,atrim=end_sample=920000','-c:a','aac','-b:a','160k']
        self.pipe=subprocess.Popen(args+['-filter_threads','1','-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast','-crf','18','-threads','1','-movflags','+faststart',str(path)],stdin=subprocess.PIPE)
        self.shape=(h,w,3)
    def put(self,a):
        assert a.shape==self.shape
        self.pipe.stdin.write(a.tobytes())
    def end(self):
        self.pipe.stdin.close()
        assert self.pipe.wait()==0
def title(a,text):
    out=cv.copyMakeBorder(a,32,0,0,0,cv.BORDER_CONSTANT,value=(49,34,33))
    cv.putText(out,text,(13,22),cv.FONT_HERSHEY_SIMPLEX,.55,(255,248,249),1,cv.LINE_AA)
    return out
def stack(p):
    return np.vstack([np.hstack(p[:2]),np.hstack(p[2:])])
