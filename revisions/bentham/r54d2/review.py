"""CPU staging. Surface tests keep the exact original H1 hold for all four."""
from audit import *
from direction import camera_basis
from stage import cards,palette
from films import Film,stack,title
mode=sys.argv[2]
sys.argv=['render',sys.argv[3],sys.argv[4],'library']
import render as r,cv2 as cv
r.colors[0]=tuple(bytes.fromhex(palette[0])[::-1])
out=w/'review';cam=np.load(w/'camera.npz')['cam'][2]
V=[np.load(w/(v+'.npy'),'r') for v in 'ABCD']
def view(i,angle,span=.54):
    # Stabilise with carrier so the three diagnostic angles hold across turns.
    R=(M[i,6]@np.linalg.inv(g['rest'][6]))[:3,:3]
    B=camera_basis(angle,0)@np.diag([-1,-1,1])@R.T
    origin=X[i,ids].mean(0)+R[:,2]*.048
    return np.r_[origin+B[2]*span*1.65,B.ravel(),1.65,0,0]
if mode=='surface':
    fast=Film(out/'04-Surface.mp4',720,1000);slow=Film(out/'05-Half.mp4',720,1000)
    labels=['A   /   H1','B   /   Distributed','C   /   Hybrid','D   /   Adaptive']
    rows=[]
    for angle,start in [(0,35),(-42,196),(85,332),(0,454)]:
        for i in range(start,start+32):
            panels=[title(r.draw(q[i],i,view(i,angle,.61))[86:554],f'{label}    {angle} deg') for label,q in zip(labels,V)]
            page=stack(panels)
            fast.put(page);slow.put(page);slow.put(page)
            if i==start+14:rows.append(cv.resize(page,(360,500)))
        print(angle,start,flush=True)
    fast.end();slow.end()
    cv.imwrite(str(out/'Angles.jpg'),stack(rows))
if mode=='film':
    Z=np.load(w/'Release.npy','r')
    outputs=[Film(out/(k+'.mp4'),360,640,music=w/'waw 2.wav') for k in ('01-Visible','02-Hidden')]
    for i,row in enumerate(cam):
        img=r.draw(Z[i],i,row)
        outputs[0].put(img)
        for k,(l,t,rr,bb) in list(cards(i+1))[1:]:
            cv.rectangle(img,(round(l*360),round(t*640)),(round(rr*360),round(bb*640)),tuple(bytes.fromhex(palette[k])[::-1]),-1)
        outputs[1].put(img)
        if i%100==0:print(i,flush=True)
    for v in outputs:v.end()
