"""Compare a source bake with an edited timeline in source frame units."""
import numpy as np, json, subprocess as sp, cv2, hashlib
from pathlib import Path
def read(p):return json.loads(Path(p).read_text())
def save(p,data):Path(p).write_text(json.dumps(data,ensure_ascii=False,indent=1))
def audio(p):
    return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(p),'-vn','-ac','1','-ar','48000','-f','f32le','-']),'<f4')
def offsets(a,b):
    from scipy.signal import correlate
    n=48000
    out=[]
    for t in range(0,min(len(a),len(b))//n,3):
        i=t*n
        x=a[i:i+n]
        j=max(i-n,0)
        y=b[j:i+2*n]
        k=int(correlate(y,x,'valid',method='fft').argmax())
        out.append([t,j+k-i,float(np.corrcoef(y[k:k+n],x)[0,1])])
    return out
def landmarks(g,x,names):
    w=g['weights']
    for label in names:
        r=w[w[:,1]==list(g['names']).index(label)]
        yield np.average(x[:,r[:,0].astype(int)],axis=1,weights=r[:,2])
def turns(l,r,p):
    axis=r-l
    velocity=np.gradient(np.degrees(np.unwrap(np.arctan2(axis[:,1],axis[:,0]))))
    result=[]
    for lo,hi in p['turn_search']:
        s=np.abs(velocity[lo-1:hi])
        idx=np.flatnonzero(s>p['threshold'])
        result.append([int(lo+idx[0]),int(lo+idx[-1]),int(lo+s.argmax()),round(float(max(s)),2)])
    return result
def probe(path):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=time_base,avg_frame_rate,duration,start_time,width,height:frame=best_effort_timestamp_time','-select_streams','v:0','-of','json',str(path)]))
def run(w,ref,control,master,geo,mesh,old,p,analysis):
    g=np.load(geo)
    cv2.setNumThreads(1)
    x=np.load(mesh,'r')
    l,r,a,b,h=landmarks(g,x,p['landmarks'])
    spins=turns(l,r,p)
    print('turns',spins,flush=True)
    m=np.array(read(old)['mapping'])
    n=p['count'];f=np.arange(1,n+1)
    assert len(x)==len(m)==n
    rows=np.c_[f,f,(f-1)/p['fps'],m,a[:,2],b[:,2]]
    src=probe(ref)
    pts=[float(i['best_effort_timestamp_time']) for i in src['frames']]
    cap=cv2.VideoCapture(str(ref));boxes=[];prev=None
    while True:
        ok,frame=cap.read()
        if not ok:break
        gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
        mask=cv2.inRange(gray,0,124)
        pts2=cv2.findNonZero(mask)
        boxes.append([len(boxes)+1,*cv2.boundingRect(pts2),float(cv2.absdiff(gray,prev).mean()) if prev is not None else 0])
        prev=gray
    assert len(boxes)==len(pts)
    art=read(analysis)
    assert hashlib.sha256(Path(ref).read_bytes()).hexdigest()==art['reference_sha256']
    save(w/'REFERENCE_CAMERA_ANALYSIS.json',dict(A_dark_proxy='frame,x,y,width,height,MAE. Includes background and shadow. Not body segmentation.',A=boxes,B=None))
    wav=audio(master)
    save(w/'REFERENCE_AUDIO_ALIGNMENT.json',dict(rate=48000,units='start_sec, master_minus_clip_samples, Pearson',A=offsets(audio(ref),wav),control=offsets(audio(control),wav),B=None,prior_spectral_analysis=art['audio']))
    save(w/'REFERENCE_TIMELINE.json',dict(A=src['streams'],pts=pts,A_transitions=p['transitions'],B=None,rotation_speed_windows=spins,columns='output,source,audio_seconds,D_source,left_wrist_z_m,right_wrist_z_m',rows=rows.tolist()))
    print('changed',sum(abs(f-m)>1e-6),'fractional',sum(abs(m-m.round())>1e-6),'delta',min(m-f),max(m-f),'jumps',[(i+2,m[i],m[i+1]) for i in np.where(np.diff(m)>1.1)[0]])
    for i,j in [(1,63),(204,323),(458,575)]:
        print(i,np.median(a[i-1:j,2]),np.median(b[i-1:j,2]))
if __name__=='__main__':
    import sys
    root=Path(sys.argv[1]);d=Path(__file__).parent
    run(root/'d1',root/'art54a/ref.mp4',root/'R542-7-Utuh.mp4',root/'fabric542/finish/waw 2.wav',root/'c54/geometry.npz',root/'fabric542/D/mesh.npy',root/'c541/timeline.json',read(d/'profile.json'),d/'../r54a/evidence/reference.json')
