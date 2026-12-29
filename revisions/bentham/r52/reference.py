"""Measure two costume landmarks in the provided solo reference. Outputs aggregate observations only."""
import hashlib, sys, json, subprocess
from pathlib import Path
import numpy as np
from scipy.signal import find_peaks
import cv2
from motion import profile
cv2.setNumThreads(1)
solo,second,vmd,out=map(Path,sys.argv[1:])
def sha(name):return hashlib.sha256(name.read_bytes()).hexdigest()
def video(path):
    h=sha(path)
    metadata=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,nb_frames,duration,r_frame_rate','-of','json',str(path)]))['streams'][0]
    return dict(metadata,sha256=h)
evidence={'solo':video(solo),'additional':video(second)}
assert evidence['solo']['sha256']=='06a88b969e3dca8f28173ec94a03ee2509bccedac77c6b12754f56300e60bcd3'
raw=subprocess.check_output(['ffmpeg','-v','error','-threads','2','-i',str(solo),'-vf','scale=360:640','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-'])
video=np.frombuffer(raw,np.uint8).reshape(-1,640,360,3)
assert len(video)==204
def largest(mask):
    _,_,stats,centers=cv2.connectedComponentsWithStats(mask.astype('uint8'))
    i=np.argmax(stats[1:,4])+1
    return [*centers[i],stats[i,4]]
xy=[]
for x in video[85:187]:
    h,s,v=cv2.cvtColor(x,cv2.COLOR_RGB2HSV).transpose(2,0,1)
    y=np.arange(640)[:,None]
    knot=largest((h>32)&(h<82)&(s>95)&(v>95))
    star=largest((y>430)&(y<560)&(h>10)&(h<28)&(s>116)&(v>85)&(v<248))
    xy.append(knot+star)
xy=np.array(xy)
assert (xy[:,2]>110).all() and (xy[:,5]>400).all()
a,b=xy[:,:2],xy[:,3:5]
evidence['landmarks']=dict(first_zero_based=85,last_zero_based=186,frames=len(a),width=360,height=640,
    upper_extent=np.ptp(a,0).tolist(),waist_extent=np.ptp(b,0).tolist(),relative_extent=np.ptp(b-a,0).tolist(),
    x_correlation=float(np.corrcoef(a[:,0],b[:,0])[0,1]),largest_jump_px=float(np.linalg.norm(np.diff(xy[:,[0,1,3,4]],axis=0),axis=1).max()),
    upper_left_extrema=(find_peaks(-a[:,0],distance=24,prominence=22)[0]+85).tolist(),
    waist_left_extrema=(find_peaks(-b[:,0],distance=24,prominence=22)[0]+85).tolist())
src=vmd.read_bytes()
assert sha(vmd)==profile('bars')['vmd']
frames=np.frombuffer(src,dtype=[('b','S15'),('f','<u4'),('p','<3f'),('q','<4f'),('ip','V64')],count=int.from_bytes(src[50:54],'little'),offset=54)
data={}
for k,name in profile('bentham')['roles'].items():
    f=frames[frames['b']==name.encode('cp932')]
    if not len(f):
        data[k]={'keys':0}
        continue
    f=np.sort(f,order='f')
    data[k]=dict(keys=len(f),first=int(f['f'].min()),last=int(f['f'].max()),location_range=float(np.linalg.norm(np.ptp(f['p'],axis=0))))
    if len(f)>1:
        delta=np.degrees(2*np.arccos(np.clip(abs((f['q'][1:]*f['q'][:-1]).sum(1)),0,1)))
        data[k].update(max_key_step_deg=float(delta.max()),end_frame_zero_based=int(f['f'][delta.argmax()+1]))
evidence['vmd']=dict(sha256=sha(vmd),target=src[30:50].rstrip(b'\0').decode('cp932'),keys=len(frames),channels=data)
out.write_text(json.dumps(evidence,indent=2)+'\n')
print(evidence['landmarks'],data['root'])
