"""Frame-synchronous music, rig, morph and MMD camera observations."""
from pathlib import Path
import json, struct, sys, wave
import numpy as np
from scipy.signal import find_peaks
from scipy.ndimage import gaussian_filter1d as smooth

def vmd(p):
    b=Path(p).read_bytes()
    if not b.startswith(b'Vocaloid Motion Data 0002'):raise ValueError(p)
    j=50
    for size in (111,23):
        j+=4+size*struct.unpack_from('<I',b,j)[0]
    n=struct.unpack_from('<I',b,j)[0]
    data=sorted(struct.unpack_from('<If6f24xIB',b,j+4+61*i) for i in range(n))
    return dict(keys=n,range=[data[0][0],data[-1][0]],degrees=sorted(set(r[-2] for r in data)),
                distance=[min(abs(r[1]) for r in data),max(abs(r[1]) for r in data)],
                ortho=sum(r[-1] for r in data),adjacent=[a[0] for a,b in zip(data,data[1:]) if b[0]-a[0]==1])

def peaks(x,n,space):
    i=find_peaks(x,distance=space)[0]
    return sorted((i[np.argsort(x[i])[-n:]]+1).tolist())

def audio(wav,fps,count):
    with wave.open(str(wav)) as f:
        sr=f.getframerate()
        if f.getsampwidth()!=2:raise ValueError("Use PCM16")
        v=np.frombuffer(f.readframes(f.getnframes()),'<i2').reshape(-1,f.getnchannels()).mean(1)/32768.
    hop=sr/fps
    size=round(hop*2)
    b=np.pad(v,(size//4,size+round(count*hop)))
    window=np.lib.stride_tricks.sliding_window_view(b,size)[np.rint(np.arange(count)*hop).astype(int)]
    spec=np.abs(np.fft.rfft(window*np.hanning(size)))
    onset=np.maximum(np.diff(np.log1p(spec[:,:min(640,size//2)]),axis=0,prepend=0),0).sum(1)
    z=onset-onset.mean()
    lag=np.arange(round(fps*60/155),round(fps*60/78)+1)
    def quality(step):
        return sum(z[:-i]@z[i:]/k for k in range(1,5) if (i:=round(step*k))<len(z))
    step=max(np.arange(lag.min(),lag.max()+.05,.05),key=quality)
    weights=smooth(onset,1)
    phase=max(range(round(step)),key=lambda x:np.interp(np.arange(x,count,step),np.arange(count),weights).mean())
    grid=np.rint(np.arange(phase,count-.5,step)).astype(int)+1
    return dict(bpm=round(fps*60/step,2),beats=grid.tolist(),accents=peaks(onset,24,7),
                rms=[round(float(np.mean(x*x)**.5),3) for x in np.array_split(window,max(1,count//round(fps)))])

def motion(rig,stage):
    names=list(rig['names'])
    v=rig['world'][:,:,:3,3]
    get=lambda name:v[:,names.index(name)]
    vec=get('eyeR')-get('eyeL')
    yaw=np.unwrap(np.arctan2(-vec[:,1],vec[:,0]))
    rate=np.gradient(smooth(yaw,2))
    hands=np.stack([get('wristL'),get('wristR')],1)
    speed=np.linalg.norm(np.gradient(hands,axis=0),axis=-1).max(1)
    acc=np.linalg.norm(np.gradient(np.gradient(hands,axis=0),axis=0),axis=-1).max(1)
    return dict(turn=peaks(abs(rate),5,35),direction=peaks(-abs(rate),16,23),
                acceleration=peaks(acc,10,22),gesture=peaks(speed,12,22),pause=peaks(-smooth(speed,2),14,26),
                expressions=peaks(np.linalg.norm(np.gradient(stage['morph'][:,[not any(s in k for s in ('Bodice','Hem','R5.3')) for k in stage['names']]],axis=0),axis=1),15,20))

if __name__=='__main__':
    rig,stage,wav,*sources=sys.argv[1:]
    r=np.load(rig)
    print(json.dumps(dict(music=audio(wav,float(r['fps']),len(r['world'])),motion=motion(r,np.load(stage)),
        vmd={Path(f).name:vmd(f) for f in sources}),ensure_ascii=False,indent=2))
