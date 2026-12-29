"""Reference landmarks and inferred Bentham composition. Coordinates normalized to image."""
import cv2 as cv,numpy as np,json,sys
from pathlib import Path
from solve import px
cv.setNumThreads(1)
w=Path(sys.argv[1]);out=w/'review';base=Path(__file__).parent
gt=json.loads((base/'landmarks.json').read_text())
cfg=json.loads((base/'match.json').read_text())
v=np.load(w/'qc/H1-visibility.npz');fit=np.load(w/'fit.npz')
M=np.load(w/'H1-native.npz')['pose'];p=M[:,:,:3,3];cam=fit['cam']
def read(n):return json.loads((w/n).read_text())
def write(n,x):(out/n).write_text(json.dumps(x,indent=1,default=float))
stats=[];clean=[];overlay=[];sides=[];colors=[(215,142,54),(93,78,206),(116,153,46),(176,101,122),(115,95,61)]
board=np.full((430,800,3),248,'uint8')
cv.putText(board,'TOP   /   X right     +Y up      shoulder axis in grey',(18,28),0,.62,(45,42,55),1,cv.LINE_AA)
for j,(lo,hi,*_) in enumerate(cfg['shots']):
 i=(lo+hi)//2-1;origin=p[i,[3,6],:2].mean(0)
 side=p[i,6,:2]-p[i,3,:2];side/=np.linalg.norm(side)
 front=np.array([-side[1],side[0]])
 view=cam[i,:2]-origin;view/=np.linalg.norm(view)
 center=np.array([85+157*j,215])
 def point(t):return tuple((center+t*[70,-70]).astype(int))
 for vec,color in [(side,(150,150,150)),(front,(120,100,60)),(view,colors[j])]:
    cv.arrowedLine(board,point(vec*(-.7 if color[0]==150 else 0)),point(vec),color,2,cv.LINE_AA,tipLength=.12)
 deg=np.rad2deg(np.arctan2(view@side,view@front));sides.append([i+1,deg])
 for row,text in enumerate([f'F{i+1:03}',f'{deg:+.1f} deg','Right' if deg>0 else 'Left']):
    cv.putText(board,text,tuple(center+[-43,96+row*27]),0,.52,colors[j],1,cv.LINE_AA)
cv.imwrite(str(out/'Top.jpg'),board)
for row in gt['B']:
 f=row[0];i=f-1;u=np.where(v['good']==i)[0][0];bounds=v['bounds'][u]
 eye=v['marks'][u,:2,:2].mean(0)*[180,320]
 hip=px((p[i,10]*.72+p[i,9]*.28)[None],cam[i])[0]
 other=px(p[i,[8,5,6,3]],cam[i])
 pred=[f,*eye,eye[0],bounds[0,2]*320,*hip,*other[:2].ravel(),bounds[1,0]*180,(1-bounds[1,1])*180,*other[2:].ravel()]
 stats.append(pred)
 path=w/f'pair{f}.jpg'
 if f not in [16,110,166,240,385,500] or not path.exists():continue
 pic=cv.imread(str(path));clean.append(pic.copy())
 for n,r in enumerate([row,pred]):
    cut=pic[:,360*n:360*(n+1)]
    def pt(k):return tuple(np.round(np.array(r[k:k+2])*2).astype(int))
    cv.line(cut,pt(1),pt(5),(20,255,250),2)
    cv.line(cut,pt(13),pt(15),(230,245,50),2)
    for h in [1,5,7,9,13,15]:
        if r[h]!=None:cv.circle(cut,pt(h),6,(48,54,242),-1,cv.LINE_AA)
    cv.rectangle(cut,(max(1,int(r[11]*2)),max(1,int(r[4]*2))),(min(358,int(r[12]*2)),638),(210,173,34),2)
    cv.putText(cut,'F%03d'%f,(9,625),0,.6,(55,50,55),2,cv.LINE_AA)
 overlay.append(pic)
if len(clean)==6:
 for name,arr in [('Camera',clean),('Overlay',overlay)]:
    page=np.vstack([np.hstack(arr[i:i+2]) for i in range(0,6,2)])
    cv.imwrite(str(out/(name+'.jpg')),page)
info=read('B-time.json')
write('REFERENCE_CAMERA_ANALYSIS.json',dict(manual_estimate=gt,dimensions=dict(A=[160,160],B=[180,320]),columns='frame,eyeXY,crownXY,waistXY,screenLeftHandXY,screenRightHandXY,xMin,xMax,leftShoulderXY,rightShoulderXY',notes='Visual approximations. Null = occluded or uncertain. B crown excludes horns. Bentham wrists, iris mesh, waist proxy and upper mesh bounds.',Bentham=stats,fit=read('fit.json'),anatomical_right_positive_deg=sides))
timeline=read('REFERENCE_TIMELINE.json');timeline['B']=info['pts'];timeline['B_mae']=info['mae'];write('REFERENCE_TIMELINE.json',timeline)
audio=read('REFERENCE_AUDIO_ALIGNMENT.json');audio['B']=info['alignment'];write('REFERENCE_AUDIO_ALIGNMENT.json',audio)
