"""Orthographic CPU playback. All positions are actual simulated samples."""
import subprocess
import cv2 as cv
from scipy.spatial.transform import Rotation
from fixture import CASES, Path, np, p3, stimulus, center, sys

cv.setNumThreads(1)
W,H = 1760,1120
BASE = (24,16,10)
PAPER = (252,246,232)
QUIET = (187,169,149)
BLUE = (255,179,69)
GOLD = (59,197,255)
M = p3.prev.Fixture()
IDS = M.ids[0]
REST = M.bind[IDS]-M.centers[0]
TRI = M.shells[0]
C = center(M)
ROT = Rotation.from_euler('yx',[-24,-15],degrees=True).as_matrix()
SCALE = np.array([6300.,-6300.])
GRID = np.indices((5,5,5)).reshape(3,-1).T-2
GRID = GRID[np.abs(GRID).max(1)==2]
EDGES = M.edges[M.edges[:,1]<len(IDS)]
EDGES = EDGES[(abs(GRID[EDGES[:,0]]-GRID[EDGES[:,1]]).sum(1)==1)]


def rings():
    # Material coordinates on the actual triangulated front, including across diagonals.
    front = TRI[(M.depth[TRI]>.8).all(1)]
    theta = np.arange(160)*2*np.pi/160
    targets = np.vstack([np.stack([np.cos(theta)*r,np.sin(theta)*r,np.ones_like(theta)],1)
                         for r in (.010,.021,.033)])
    coeff = np.zeros((len(targets),len(IDS)))
    for t in front:
        w = targets@np.linalg.inv(np.column_stack([REST[t,:2],np.ones(3)]))
        hit = np.flatnonzero(w.min(1)>=-1e-9)
        coeff[np.ix_(hit,t)] = w[hit]
    if not np.allclose(coeff.sum(1),1):
        raise ValueError('marker outside front')
    return coeff


RINGS = rings()


def text(im,s,x,y,scale=.63,col=PAPER,weight=1):
    cv.putText(im,s,(x,y),cv.FONT_HERSHEY_SIMPLEX,scale,col,weight,cv.LINE_AA)


def dashed(im,hull):
    length = cv.arcLength(hull,True)
    edges = np.diff(np.vstack([hull,hull[:1]]),axis=0)
    ticks = np.r_[0,np.cumsum(np.linalg.norm(edges,axis=1))]
    line = np.vstack([hull,hull[:1]])
    samples = np.arange(0,length,10)
    xy = np.rint(np.array([np.interp(samples,ticks,col) for col in line.T]).T).astype(np.int32)
    for a,b in zip(xy[::2],xy[1::2]):
        cv.line(im,a,b,(27,22,15),4,cv.LINE_AA)
        cv.line(im,a,b,PAPER,1,cv.LINE_AA)


def plate(im,points,base,x0,dual):
    offset = np.array([x0,537])
    def uv(p):
        return np.rint(p[:,:2]*SCALE+offset).astype(np.int32)
    x = points@ROT.T
    pts = uv(x)
    ref = uv(REST@ROT.T)
    a,b,c=x[TRI].transpose(1,0,2)
    n = np.cross(b-a,c-a)
    n /= np.linalg.norm(n,axis=1)[:,None]
    lit = np.clip(n@[-.40,.78,-.48],0,1)
    vis = np.zeros(len(x),bool)
    # Smooth the illumination only, never the deformed silhouette or marker positions.
    canvas = np.zeros((196,212,3),np.uint8)
    tiny = np.rint((pts-offset)/4+[106,98]).astype(np.int32)
    for i in np.argsort((a+b+c)[:,2])[::-1]:
        if n[i,2]>=0:
            continue
        vis[TRI[i]]=True
        k = float(lit[i])
        cv.fillConvexPoly(canvas,tiny[TRI[i]],(95+160*k,46+112*k,18+37*k),cv.LINE_AA)
    glow=cv.GaussianBlur(canvas,(13,13),3)
    tile = im[145:929,x0-424:x0+424]
    cv.add(tile,cv.resize(glow,(848,784)),dst=tile)
    cv.polylines(im,[cv.convexHull(pts)],True,BLUE,2,cv.LINE_AA)
    for i,j in EDGES[vis[EDGES].all(1)]:
        cv.line(im,pts[i],pts[j],(237,184,108),1,cv.LINE_AA)
    for pt in pts[vis]:
        cv.circle(im,pt,3,(255,221,165),-1,cv.LINE_AA)
    dashed(im,cv.convexHull(ref).reshape(-1,2))
    color = GOLD if dual else BLUE
    for loop in np.split(uv(RINGS@x),3):
        cv.polylines(im,[loop],True,(49,32,14),5,cv.LINE_AA)
        cv.polylines(im,[loop],True,color,3,cv.LINE_AA)
    if dual:
        refcenter=uv(base@ROT.T)[C]
        cv.line(im,refcenter,pts[C],GOLD,2,cv.LINE_AA)
        cv.circle(im,refcenter,9,BASE,-1,cv.LINE_AA)
        cv.circle(im,refcenter,7,BLUE,-1,cv.LINE_AA)
    cv.circle(im,pts[C],16,BASE,-1,cv.LINE_AA)
    cv.circle(im,pts[C],12,color,-1,cv.LINE_AA)
    cv.circle(im,pts[C],4,PAPER,-1,cv.LINE_AA)


def graph(im,left,tracks,f):
    xs=np.rint(np.linspace(left,left+760,len(tracks[0]))).astype(int)
    cv.line(im,(left,1072),(left+760,1072),(80,63,49))
    for a,color in zip(tracks,(BLUE,GOLD)):
        curve=np.stack([xs,1072-np.rint(8*a)],1).astype(np.int32)
        cv.polylines(im,[curve],False,tuple(v*.38 for v in color),1,cv.LINE_AA)
        cv.polylines(im,[curve[:f+1]],False,color,2,cv.LINE_AA)
        cv.circle(im,curve[f],5,color,-1,cv.LINE_AA)
    cv.line(im,(xs[f],978),(xs[f],1078),PAPER,1)
    text(im,'0 s',left,1100,.48,QUIET)
    text(im,'6 s',left+732,1100,.48,QUIET)


def frames(root,case):
    g=np.load(root/f'{case}-120.npz')['general'][:,IDS]
    u=np.load(root/f'residual-{case}-120.npy')[:,IDS]
    p,r=stimulus(case,120)
    trans=p+(r@M.centers[0])-M.centers[0]
    scene=(REST+g)@r.transpose(0,2,1)+trans[:,None]
    second=scene+u@r.transpose(0,2,1)
    signals=[np.linalg.norm(x[:,C],axis=1)*1000 for x in (g,u)]
    for slow,span in [(False,range(0,720,4)),(True,range(48,408,2))]:
        for f in span:
            im=np.full((H,W,3),BASE,np.uint8)
            text(im,'PHY / 04',48,55,.89,BLUE,2)
            text(im,f'0{1+CASES.index(case)}    {case.upper()} IMPULSE',267,54,.81,PAPER,2)
            text(im,'SLOW REPLAY   0.5x' if slow else 'NORMAL   1.0x',1050,54,.72,GOLD if slow else PAPER,2)
            text(im,f'{f/120:04.2f} s',1580,55,.76,PAPER,2)
            cv.line(im,(45,83),(1715,83),(81,59,41))
            cv.line(im,(880,105),(880,1090),(64,49,35))
            for j,points in enumerate((scene,second)):
                l=60+880*j
                text(im,'B' if j else 'A',l,137,.9,GOLD if j else BLUE,2)
                text(im,'General + Internal' if j else 'General Motion',l+51,137,.83,PAPER,2)
                text(im,'- - -   REST',l+630,135,.53,QUIET)
                plate(im,points[f],scene[f],l+380,j)
                text(im,f'GENERAL   {signals[0][f]:4.1f} mm',l,962,.62,BLUE,2)
                if j:
                    text(im,f'INTERNAL   {signals[1][f]:4.1f} mm',l+287,962,.62,GOLD,2)
                text(im,'CENTER',l+685,962,.5,QUIET)
                graph(im,l,signals[:j+1],f)
            yield im


if __name__=='__main__':
    cmd=['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}',
         '-r','30','-i','-','-c:v','libx264','-threads','3','-preset','veryfast','-crf','16',
         '-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[2]]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for case in CASES:
            for frame in frames(Path(sys.argv[1]),case):
                proc.stdin.write(frame.tobytes())
    if proc.returncode:
        raise SystemExit(proc.returncode)
