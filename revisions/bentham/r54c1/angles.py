"""Controlled diagnostic stills. Hold the mesh, focal length, shift and pivot constant."""
from render import *
from direction import camera_basis
from films import stack
q=dict(np.load(w/'D.npz'));i=116
x=np.load(w/'checks/0117.npy')
cam=q['camera'][i]
basis=cam[3:12].reshape(3,3)
W=M[q['shot']==1];center=np.median(W[:,8,:3,3],axis=0);center[2]=1.16
dist=np.linalg.norm(cam[:3]-center)
yaw=np.degrees(np.arctan2(*basis[2,:2]));front=yaw-cfg['nc']['D']['angle']
for mode,test in [('Axis',[(v,8) for v in [0,-15,-20,-30]]),('Height',[(-17.5,v)for v in [0,5,8,10]])]:
    group=[]
    for angle,tilt in test:
        B=camera_basis(front+angle,tilt)
        v=cam.copy();v[:3]=center+B[2]*dist;v[3:12]=B.ravel()
        group.append(title(draw(x,i,v),f'Yaw {angle:g}   /   up {tilt:g} deg'))
    assert cv2.imwrite(str(w/f'review/{mode}.jpg'),stack(group))
