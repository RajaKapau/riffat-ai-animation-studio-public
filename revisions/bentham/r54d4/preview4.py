"""Native mesh review, shared 2x camera raster, no timing or audio filters."""
from pathlib import Path
import numpy as np, cv2 as cv, subprocess as sp, sys
from scipy.ndimage import gaussian_filter1d
from direction import project
from stage import palette

d,w=map(Path,sys.argv[1:3])
sys.argv=['render',str(d.parent/'c1'),str(d.parent/'c'),'library']
import render as r
r.width,r.height=720,1280
r.fb=r.ctx.simple_framebuffer((720,1280),components=4)
r.colors[0]=tuple(bytes.fromhex(palette[0])[::-1])
cam=np.load(d/'Release-native.npz')['cams']
ids=np.load(d/'surface.npz')['ids']
meshes=[np.load(w/(k+'.npy'),'r') for k in 'FGHI']
out=w/'review'
out.mkdir(exist_ok=True)
titles=['F    /    B + Responsive','G    /    Natural','H    /    Dynamic','I    /    Expressive']
colors=[(184,179,247),(188,226,137),(115,193,255),(210,153,250)]
centers=np.stack([project(x[ids].mean(0)[None],c)[0,:2] for x,c in zip(meshes[0],cam)])
centers=gaussian_filter1d(centers,1.65,axis=0)*[1280,-1280]+[360,622]


class Video:
    def __init__(self,name,shape):
        self.pipe=sp.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24',
            '-s',shape,'-framerate','30','-i','-','-i',str(d/'waw 2.wav'),'-map','0:v','-map','1:a',
            '-c:a','aac','-b:a','192k','-filter_threads','1','-c:v','libx264','-pix_fmt','yuv420p',
            '-preset','veryfast','-crf','16','-threads','1','-movflags','+faststart',str(out/(name+'.mp4'))],stdin=sp.PIPE)
    def put(self,img):self.pipe.stdin.write(img.tobytes())
    def close(self):
        self.pipe.stdin.close()
        assert self.pipe.wait()==0


videos=[Video(tag,'450x800') for tag in ['F-Integrated','G-Natural','H-Dynamic','I-Expressive']]
comparison=Video('Compare','1080x960')
for i,c in enumerate(cam):
    cx,cy=np.clip(np.rint(centers[i]),[270,220],[450,1060]).astype(int)
    tiles=[]
    for k,(v,x) in enumerate(zip(videos,meshes)):
        img=r.draw(x[i],i,c)
        v.put(cv.resize(img,(450,800),interpolation=cv.INTER_AREA))
        tile=img[cy-220:cy+220,cx-270:cx+270]
        head=np.full((40,540,3),(40,28,32),'uint8')
        head[:,:6]=colors[k]
        cv.putText(head,titles[k],(18,26),cv.FONT_HERSHEY_SIMPLEX,.58,colors[k],1,cv.LINE_AA)
        cv.putText(head,f'F{i+1:03}',(472,26),cv.FONT_HERSHEY_SIMPLEX,.54,(230,225,230),1,cv.LINE_AA)
        tiles.append(np.vstack([head,tile]))
    comparison.put(np.vstack([np.hstack(tiles[:2]),np.hstack(tiles[2:])]))
    if i%50==0:print(i,flush=True)
for v in videos+[comparison]:v.close()
