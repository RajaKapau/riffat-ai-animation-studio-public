"""Render one isolated patch of each baked result with a common orthographic camera."""
import subprocess
import cv2 as cv
from scipy.spatial.transform import Rotation
from model import Path, sys, np, prev

W,H = 1800,1260
BG=(25,18,11)
PANEL=(42,31,21)
WHITE=(246,243,229)
MUTED=(189,166,141)
GOLD=(68,188,255)
CYAN=(220,228,69)
RED=(120,118,255)
M=prev.Fixture()
IDS=M.ids[0]
REST=M.bind[IDS]-M.centers[0]
TRI=M.shells[0]
ROT=Rotation.from_euler('yx',[-35,-18],degrees=True).as_matrix()
EDGES=M.edges[M.edges[:,1]<len(IDS)]
MID=M.depth[IDS]==.5
TIP=M.depth[IDS]>.8


def text(im,s,x,y,size=.6,color=WHITE,bold=1):
    cv.putText(im,s,(x,y),cv.FONT_HERSHEY_SIMPLEX,size,color,bold,cv.LINE_AA)


def plate(im,d,cx,cy,oblique):
    rot=ROT if oblique else np.eye(3)
    x=(REST+d)@rot.T
    scale=np.array([3530,-3530])
    def uv(a):
        return np.rint(a[:,:2]*scale+[cx,cy]).astype(np.int32)
    pts=uv(x)
    ref=uv(REST@rot.T)
    cv.polylines(im,[cv.convexHull(ref)],True,(102,79,60),1,cv.LINE_AA)
    a,b,c=x[TRI].transpose(1,0,2)
    n=np.cross(b-a,c-a)
    n/=np.linalg.norm(n,axis=1,keepdims=True)
    light=np.clip(n@[-.45,.65,-.61],0,1)
    for i in np.argsort((a+b+c)[:,2])[::-1]:
        if n[i,2]>=0:
            continue
        val=float(light[i])
        tri=pts[TRI[i]]
        cv.fillConvexPoly(im,tri,(90+val*94,53+val*68,28+val*28),cv.LINE_AA)
        cv.polylines(im,[tri],True,(172,141,101),1,cv.LINE_AA)
    # Draw the structured lattice over the triangle grid.
    visible=np.zeros(len(x),bool)
    visible[TRI[n[:,2]<0]]=True
    for i,j in EDGES[visible[EDGES].all(1)]:
        if np.linalg.norm(REST[i]-REST[j])<.024:
            cv.line(im,pts[i],pts[j],(214,185,145),1,cv.LINE_AA)
    for pt in pts[visible]:
        cv.circle(im,pt,3,WHITE,-1,cv.LINE_AA)
    for idx,col in ((12,GOLD),(48,CYAN)):
        cv.circle(im,pts[idx],12,BG,-1,cv.LINE_AA)
        cv.circle(im,pts[idx],9,col,-1,cv.LINE_AA)
        cv.circle(im,ref[idx],15,col,1,cv.LINE_AA)


def chart(im,l,values,i):
    z=1100
    xs=np.linspace(l+38,l+534,len(values)).astype(int)
    for y in [z-60,z,z+60]:
        cv.line(im,(xs[0],y),(xs[-1],y),(84,63,44))
    for k,col in enumerate((GOLD,CYAN)):
        p=np.stack([xs,z-np.rint(values[:,k]*20)],1).astype(np.int32)
        cv.polylines(im,[p],False,col,2,cv.LINE_AA)
        cv.circle(im,p[i],6,col,-1,cv.LINE_AA)
    cv.line(im,(xs[i],z-67),(xs[i],z+67),WHITE,1,cv.LINE_AA)


def segment(root,prior,case,begin,end,slow,gain):
    files=[prior/f'C-{case}-120.npy',root/f'B-{case}-120.npy',root/f'C-{case}-120.npy']
    data=[np.load(path)[:,IDS] for path in files]
    graphs=[1000*np.stack([d[:,MID,1].mean(1),d[:,TIP,1].mean(1)],axis=1) for d in data]
    for i in range(begin,end):
        im=np.full((H,W,3),BG,np.uint8)
        text(im,'PHY  /  03',40,58,1,CYAN,2)
        text(im,'MULTI-AXIS' if case=='combined' else 'LOOP   /   2 Hz',310,58,.88,WHITE,2)
        text(im,'NORMAL   1.00x' if slow==1 else 'SLOW REPLAY   0.25x',820,55,.72,WHITE,2)
        text(im,'TRUE SCALE    1x' if gain==1 else 'DIAGNOSTIC    3x DELTA',1390,55,.75,
             GOLD if gain==1 else RED,2)
        for j,(name,d,graph) in enumerate(zip(['PHY-02 C','Calibrated','Coupled XPBD'],data,graphs)):
            l=27+j*586
            cv.rectangle(im,(l,90),(l+572,1186),PANEL,-1)
            text(im,'ABC'[j],l+28,145,1,GOLD,2)
            text(im,name,l+84,145,.88,WHITE,2)
            text(im,'FRONT',l+20,197,.49,MUTED)
            text(im,'DIAGONAL',l+20,604,.49,MUTED)
            plate(im,d[i]*gain,l+286,373,False)
            plate(im,d[i]*gain,l+286,784,True)
            text(im,'MID',l+38,1014,.53,GOLD,2)
            text(im,'FRONT',l+116,1014,.53,CYAN,2)
            text(im,'Y  /  +/-3 mm   (1x)',l+342,1014,.52,WHITE)
            chart(im,l,graph,i)
        text(im,'CARRIER SPACE     /     120 Hz SOLVE     /     30 FPS BAKE',38,1233,.59,MUTED)
        text(im,'RINGS  =  REST',965,1233,.6,WHITE)
        text(im,f'FRAME   {i:02}    /    {i/30:.2f} s',1460,1233,.62,WHITE)
        yield im,slow


if __name__=='__main__':
    cmd=['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}',
         '-r','30','-i','-','-c:v','libx264','-threads','3','-preset','veryfast','-crf','16',
         '-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[3]]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for case,b in [('combined',12),('loop',30)]:
            for begin,end,slow,gain in [(0,90,1,1),(b,b+30,4,1),(b,b+30,4,3)]:
                for frame,repeat in segment(Path(sys.argv[1]),Path(sys.argv[2]),case,begin,end,slow,gain):
                    blob=frame.tobytes()
                    for _ in range(repeat):
                        proc.stdin.write(blob)
    if proc.returncode:
        raise SystemExit(proc.returncode)
