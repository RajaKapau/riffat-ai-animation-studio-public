"""CPU-only orthographic technical plates from cached 30 fps mesh deltas."""
import subprocess
import sys
from pathlib import Path
import cv2 as cv
import numpy as np
from scipy.spatial.transform import Rotation
from engine import CFG, Fixture
from bench import strain

W,H = 1536,960
WHITE=(244,244,237)
GREY=(177,159,136)
GOLD=(82,198,255)
MINT=(187,229,98)
AXES=[(111,127,255),MINT,(254,182,99)]
LUT = np.array([np.interp(np.arange(101),[0,12,41,100],c)
                for c in [[130,190,36,57],[122,202,111,63],[34,255,255,255]]]).T.astype(int).tolist()
M = Fixture()
VIEWS=[np.eye(3),Rotation.from_euler('yx',[-32,-20],degrees=True).as_matrix()]


def text(img,s,x,y,size=.52,color=WHITE,thick=1):
    cv.putText(img,s,(x,y),cv.FONT_HERSHEY_SIMPLEX,size,color,thick,cv.LINE_AA)


def surface(img,x,e,cx,cy,rotation):
    pts = (x-M.centers.mean(0))@rotation.T
    def screen(pts):
        return np.rint(pts[:,:2]*[1740,-1740]+[cx,cy]).astype(np.int32)
    uv = screen(pts)
    a,b,c = pts[M.tri].transpose(1,0,2)
    normals = np.cross(b-a,c-a)
    normals /= np.linalg.norm(normals,axis=1)[:,None]
    visible = np.where(normals[:,2]<0)[0]
    order = visible[np.argsort((a+b+c)[visible,2])[::-1]]
    lighting = (normals@[-.3,.6,-.7]+1)*.5
    for i in order:
        color = (np.array([71,44,24])+lighting[i]*np.array([52,39,7])).tolist()
        cv.fillConvexPoly(img,uv[M.tri[i]],color,cv.LINE_AA)
    mask = np.zeros(len(x),bool)
    mask[M.tri[visible]]=True
    good = mask[M.edges].all(1)
    for (i,j),value in zip(M.edges[good],e[good]):
        cv.line(img,uv[i],uv[j],LUT[min(100,round(100*value))],1,cv.LINE_AA)
    for pt in uv[mask]:
        cv.circle(img,pt,2,WHITE,-1,cv.LINE_AA)
    if rotation is VIEWS[0]:
        y = int(cy-1740*(M.floor-M.centers[0,1]))
        cv.line(img,(cx-224,y),(cx+224,y),GOLD,1,cv.LINE_AA)


def chart(img,trace,i,left):
    xx = np.linspace(left,left+424,len(trace)).astype(int)
    cv.line(img,(left,773),(left+424,773),(88,72,56))
    for values,color in zip(trace.T,AXES):
        pts = np.stack([xx,773-np.rint(values*3.3)],1).astype(np.int32)
        cv.polylines(img,[pts],False,tuple(c//3 for c in color),1,cv.LINE_AA)
        cv.polylines(img,[pts[:i+1]],False,color,2,cv.LINE_AA)
        cv.circle(img,pts[i],4,color,-1,cv.LINE_AA)
    cv.line(img,(xx[i],705),(xx[i],841),GREY,1)


def frames(root):
    labels=['Legacy  /  L15','NatuPy','NatuPy + XPBD']
    for seq,case in enumerate(CFG['cases']):
        ds = [np.load(root/f'{k}-{case}-120.npy') for k in 'ABC']
        edges = [strain(M,M.bind+d) for d in ds]
        traces = [d[:,M.ids[0][M.depth[M.ids[0]]>.8]].mean(1)*1000 for d in ds]
        for i in range(len(ds[0])):
            img = np.full((H,W,3),(23,16,11),np.uint8)
            text(img,'PHY / 02',36,55,.95,MINT,2)
            text(img,f'{seq+1:02}    {case.replace("_"," ").upper()}',247,55,.9,WHITE,2)
            text(img,'CARRIER SPACE    /    120 Hz    /    30 fps',1065,53,.56,GREY)
            for j,(d,e,trace,label) in enumerate(zip(ds,edges,traces,labels)):
                l = 20+502*j
                cv.rectangle(img,(l,90),(l+490,870),(39,29,20),-1)
                text(img,chr(65+j),l+24,136,.81,GOLD,2)
                text(img,label,l+67,136,.75,WHITE,2)
                text(img,'FRONT',l+25,179,.44,GREY)
                text(img,'OBLIQUE',l+25,417,.44,GREY)
                for cy,view in zip([284,524],VIEWS):
                    surface(img,M.bind+d[i],e[i],l+245,cy,view)
                text(img,'PEAK EDGE STRAIN',l+26,664,.45,GREY)
                peak=e[i].max()*100
                text(img,f'{peak:5.2f} %',l+339,667,.64,GOLD if peak>41 else WHITE,2)
                chart(img,trace,i,l+32)
            text(img,'FRONT   +/- 20 mm',35,919,.52,GREY)
            for k,col in enumerate(AXES):
                text(img,'XYZ'[k],260+34*k,920,.58,col,2)
            text(img,'EDGE',555,919,.5,GREY)
            for k in range(42):
                cv.rectangle(img,(630+5*k,905),(635+5*k,919),LUT[k],-1)
            text(img,'0 - 41%+',860,919,.5,WHITE)
            text(img,f'{i/30:04.2f} s    /    3.00 s',1285,919,.6,WHITE)
            cv.line(img,(0,956),(int(W*(seq*90+i+1)/720),956),MINT,6)
            yield img


if __name__=='__main__':
    cmd = ['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}',
           '-r','30','-i','-','-c:v','libx264','-threads','2','-preset','veryfast',
           '-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[2]]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for frame in frames(Path(sys.argv[1])):
            proc.stdin.write(frame.tobytes())
    if proc.returncode:
        raise SystemExit(proc.returncode)
