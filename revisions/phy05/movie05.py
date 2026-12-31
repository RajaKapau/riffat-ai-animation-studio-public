"""PHY-05 CPU review. One orthographic camera, 120 Hz data at native 30 FPS."""
import cv2 as cv
import subprocess
from base import (np, json, Path, sys, f, REFERENCE, REGISTRY)
from sweep05 import file
from base import HERE
sys.path.insert(0,str(HERE.parent/"phy04"))
import preview as v4

cv.setNumThreads(1)
W,H = 1920,920
BG = (23,16,10)
WHITE = (252,246,236)
GREY = (193,175,155)
BLUE,GOLD = v4.BLUE,v4.GOLD
MINT = (179,228,91)


def label(im,msg,x,y,size=.6,color=WHITE,lw=1):
    cv.putText(im,msg,(x,y),cv.FONT_HERSHEY_SIMPLEX,size,color,lw,cv.LINE_AA)


def plate(tile,delta,support):
    xyz = (v4.REST+delta)@v4.ROT.T
    def uv(a):
        return np.rint(a[:,:2]*[3610,-3610]+[232,245]).astype(np.int32)
    xy = uv(xyz)
    a,b,c = xyz[v4.TRI].transpose(1,0,2)
    normals = np.cross(b-a,c-a)
    normals /= np.linalg.norm(normals,axis=1,keepdims=True)
    lights = np.clip(normals@[-.4,.78,-.48],0,1)
    visible = np.zeros(len(xyz),bool)
    raster = np.zeros((125,116,3),np.uint8)
    for i in np.argsort((a+b+c)[:,2])[::-1]:
        if normals[i,2]>=0:
            continue
        idx = v4.TRI[i]
        visible[idx] = True
        k=float(lights[i])
        cv.fillConvexPoly(raster,xy[idx]//4,(90+158*k,46+109*k,20+29*k),cv.LINE_AA)
    cv.add(tile,cv.resize(cv.GaussianBlur(raster,(9,9),2),(464,500)),dst=tile)
    cv.polylines(tile,[cv.convexHull(xy)],True,BLUE,1,cv.LINE_AA)
    for i,j in v4.EDGES[visible[v4.EDGES].all(1)]:
        cv.line(tile,xy[i],xy[j],(230,173,109),1,cv.LINE_AA)
    for i in np.where(visible)[0]:
        color=GOLD if support[i]>.25 else WHITE
        cv.circle(tile,xy[i],6 if support[i]>.25 else 3,color,-1,cv.LINE_AA)
    for ring in np.split(uv(v4.RINGS@xyz),3):
        cv.polylines(tile,[ring],True,(45,34,19),4,cv.LINE_AA)
        cv.polylines(tile,[ring],True,GOLD,2,cv.LINE_AA)
    cv.circle(tile,xy[v4.C],10,BG,-1,cv.LINE_AA)
    cv.circle(tile,xy[v4.C],7,GOLD,-1,cv.LINE_AA)
    v4.dashed(tile,cv.convexHull(uv(v4.REST@v4.ROT.T)).reshape(-1,2))


def frames(root,key):
    rows = json.loads((root/'sweep.json').read_text())
    profiles = [dict(REFERENCE,**{key:l}) for l in (1,5,10)]+[REFERENCE]
    p,r = f.stimulus('combined',120)
    p,r = p[::4],r[::4]
    tracks = []
    for levels in profiles:
        row = next(x for x in rows if x['hz']==120 and x['requested']==levels)
        if row['status']!='PASS':
            raise ValueError('unsafe preview')
        with np.load(root/file(120,levels)) as data:
            g,u = data['a'][:,v4.IDS],data['u'][:,v4.IDS]
        amp = np.linalg.norm(u,axis=2).max(0)
        offset = p+r@v4.M.centers[0]-v4.M.centers[0]
        xyz = (v4.REST+g+u)@r.transpose(0,2,1)+offset[:,None]
        signals = [1000*np.linalg.norm(d[:,v4.C],axis=1) for d in (g,u)]
        tracks.append((xyz-v4.REST,signals,amp/amp.max(),row))
    for i in range(180):
        im = np.full((H,W,3),BG,np.uint8)
        label(im,'PHY / 05',36,58,.85,MINT,2)
        label(im,key+'    '+REGISTRY['controls'][key]['name'],246,58,.92,WHITE,2)
        fixed='     '.join(f'{k} {l}' for k,l in REFERENCE.items() if k!=key)
        label(im,'FIXED    '+fixed,1110,55,.65,GREY,2)
        label(im,f'1x     {i/30:.2f} s',1680,55,.68,WHITE,2)
        for j,(d,s,support,row) in enumerate(tracks):
            col=j*480
            x=col+30
            color=MINT if j==3 else WHITE
            cv.rectangle(im,(col+8,95),(col+471,830),(36,26,16),-1)
            label(im,'PHY-04 B' if j==3 else 'Level '+str(profiles[j][key]),x,148,.9,color,2)
            label(im,'REFERENCE' if j==3 else key,x+282,145,.55,color)
            plate(im[155:655,col+8:col+472],d[i],support)
            label(im,f"G  {row['general_center']['peak_mm']:.1f}",x,683,.59,BLUE,2)
            label(im,f"I  {row['internal_center']['peak_mm']:.1f}",x+122,683,.59,GOLD,2)
            label(im,f"{row['effective_IMA_mm2']:.0f} mm2",x+277,683,.56,WHITE)
            xs=np.rint(np.linspace(x,x+417,180)).astype(int)
            for signal,tint in zip(s,(BLUE,GOLD)):
                pts=np.stack([xs,808-np.rint(signal*6.4)],axis=1).astype(np.int32)
                cv.polylines(im,[pts],False,tuple(t*.44 for t in tint),1,cv.LINE_AA)
                cv.polylines(im,[pts[:i+1]],False,tint,2,cv.LINE_AA)
                cv.circle(im,pts[i],4,tint,-1,cv.LINE_AA)
            cv.line(im,(xs[i],710),(xs[i],812),GREY,1)
        label(im,'G   General peak (mm)',34,884,.64,BLUE)
        label(im,'I   Internal peak (mm)',428,884,.64,GOLD)
        label(im,'Area   Effective footprint (mm2)',788,884,.64)
        label(im,'Gold dots   > 25% residual peak',1370,884,.62,GOLD)
        yield im


if __name__=='__main__':
    cmd=['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}',
         '-r','30','-i','-','-c:v','libx264','-threads','3','-preset','veryfast','-crf','16',
         '-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[2]]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for key in REFERENCE:
            for frame in frames(Path(sys.argv[1]),key):
                proc.stdin.write(frame.tobytes())
    if proc.returncode:
        raise SystemExit(proc.returncode)
