from pathlib import Path
import sys,json,numpy as np
from direction import *
from scipy.interpolate import PchipInterpolator
from scipy.optimize import least_squares
def pose(u,e,v,target,pole):
    # Analytic two-link IK. Preserve segment lengths and project the elbow pole.
    a,b=norm(e-u),norm(v-e)
    d=unit(target-u);l=np.clip(norm(target-u),abs(a-b)+.005,a+b-.008)
    t=(a*a-b*b+l*l)/(2*l)
    q=u+t*d+unit(pole-d*(pole*d).sum(1,keepdims=True))*np.sqrt(np.maximum(0,a*a-t*t))
    U=turn(towards(e-u,q-u))
    E=turn(towards(v-e,apply(U.transpose(0,2,1),u+d*l-q)))
    return U,E
def camera(params,eyes,anchor,lens):
    yaw,pitch,roll,span=params
    B=turn([0,0,np.radians(roll)])@camera_basis(yaw,pitch)
    pos=eyes+B[2]*span*lens/36
    return np.r_[pos,B.ravel(),lens/36,(.5-anchor[0])*9/16,anchor[1]-.5]
def px(points,c):
    return project(points,c)[:,:2]*[320,-320]+[90,160]
def run(w):
    cfg=config();p=json.loads(Path(__file__).with_name('match.json').read_text())
    q=np.load(w/'source.npz');M=q['world'];P=M[:,:,:3,3];rest=q['rest'];basis=q['basis']
    n=len(P);cam=np.zeros((n,15));h=np.zeros((2,n,11,3,3))+np.eye(3);targets=np.array(p['anchors'])
    data=[];poseview=np.zeros((n,15))
    for start,end,yaw,pitch,roll,span,lens,j in p['shots']:
        i=np.arange(start-1,end);a=targets[(targets[:,0]>=start)&(targets[:,0]<=end)]
        eyes=P[i,1:3].mean(1)
        # Use a representative waist point, above the pelvis.
        waist=P[i,10]*.72+P[i,9]*.28
        points=np.stack([eyes,waist,P[i,5],P[i,8]],axis=1)
        ref=PchipInterpolator(a[:,0],a[:,1:3],axis=0)(np.clip(i+1,a[0,0],a[-1,0]))
        def evaluate(z):
            C=[];loss=[]
            for f,ex,ey,bx,by in a:
                k=f-start;c=camera(z,eyes[k],[ex/180,ey/320],lens)
                l=px(points[k],c);loss.extend((l[1]-[bx,by])/[20,16])
                if not j:loss.extend(np.maximum(0,abs(l[2:,0]-90)-78)/9)
            return np.r_[loss,(z-seed)/[6,4,6,.04]]
        seed=np.array([yaw,pitch,roll,span])
        z=least_squares(evaluate,seed,bounds=(seed-[9,5,9,.08],seed+[9,5,9,.12])).x
        data.append([start,seed.tolist(),z.tolist(),np.linalg.norm(evaluate(seed)),np.linalg.norm(evaluate(z))])
        centers=blur(eyes,5,axis=0)
        for k,t in enumerate(i):
            target=(.8*ref[k]+.2*np.median(ref,0))/[180,320]
            target[0]=.50+.80*(target[0]-.5)+(.048 if j==3 else -.045 if j else .025)
            cam[t]=camera(z,centers[k],target,lens)
            poseview[t]=camera([yaw,4,0,1.21],centers[k],[.5,.19],52)
        Q=M[i,0,:3,:3]@rest[0,:3,:3].T
        delta=turn(limit(blur(towards(Q@[0,-1,0],cam[i,:3]-eyes),1.6,axis=0)*.65,26))
        h[:,i,0]=delta
        for eye in (1,2):
            d=apply(delta,M[i,eye,:3,:3]@rest[eye,:3,:3].T@[0,-1,0])
            E=turn(limit(blur(towards(d,cam[i,:3]-P[i,eye]),1.7,axis=0)*.44,6))
            h[:,i,eye]=delta.transpose(0,2,1)@E@delta
        if j:
            u,e,v=P[i,j],P[i,j+1],P[i,j+2]
            side=unit(P[i,j]-P[i,9-j])
            front=unit(np.cross(side,[0,0,1]))*(1 if j==3 else -1)
            for variant in range(2):
                sign=2*variant-1
                lag=blur(u,2.5,axis=0)-u
                target=waist+side*(.088+.039*variant)+front*sign*(.22+.009*variant)+[0,0,-.026-.086*variant]+lag*.56
                pole=side*.83-front*.46+[0,0,-.45]
                h[variant,i,j],h[variant,i,j+1]=pose(u,e,v,target,pole)
        for root in ([9-j] if j else [3,6]):
            hand=P[i,root+2];base=P[i,root]
            right=np.array([c[3:6] for c in cam[i]])
            goal=[]
            for k,t in enumerate(i):
                loc=px(hand[k:k+1],cam[t])[0,0]
                ix=np.clip(loc,34,146)
                goal.append((ix-loc)*z[-1]/255)
            offset=blur(np.array(goal),1.7)
            arm=turn(limit(towards(hand-base,hand-base+right*offset[:,None]),19))
            h[:,i,root]=arm
    good=np.flatnonzero(cam[:,12])
    for arr in (cam,poseview):
        for col in arr.T:col[:]=np.interp(np.arange(n),good,col[good])
    for k in range(2):
        for j in range(11):
            rot=vector(h[k,:,j])
            for col in rot.T:col[:]=np.interp(np.arange(n),good,col[good])
            h[k,:,j]=turn(rot)
    local=np.stack([[local_delta(M[:,j],basis[:,j],a[:,j]) for j in range(11)] for a in h])
    np.savez(w/'fit.npz',cam=cam,diagnostic=poseview,local=local,h=h,good=good)
    (w/'fit.json').write_text(json.dumps(data))
    print(data)
if __name__=='__main__':run(Path(sys.argv[1]))
