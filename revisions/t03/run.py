import hashlib,json,subprocess,sys,wave
from pathlib import Path
import numpy as np

here=Path(__file__).resolve().parent
cfg=json.loads((here/'config.json').read_text())
src=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
out.mkdir(exist_ok=True,parents=True)
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(src)==(sys.argv[3] if len(sys.argv)>3 else '2aded8fdc766cdada931b8b89a91bcba2010ea7d13a936294ab0a38621282d6b')
R=48000
def decode(p):
    return np.frombuffer(subprocess.check_output(['ffmpeg','-loglevel','error','-i',p,'-ac','1','-ar',str(R),'-f','f32le','-']),'<f4')
bank=[]
for i,(url,digest) in enumerate(cfg['samples'].items()):
    p=out/f'{i}.wav'
    if not p.exists():
        subprocess.run(['curl','-fsSL',url,'-o',p],check=True)
    assert sha(p)==digest
    a=decode(p)
    a=a/abs(a).max()
    a=a[max(0,np.argmax(abs(a)>.08)-96):][:20000]
    a[-2400:]*=np.linspace(1,0,2400)
    bank.append(a)
mix=np.zeros(4*R)
for i,k in enumerate(cfg['pattern']):
    start=3200+24000*i
    mix[start:start+len(bank[k])]=bank[k]*[.85,.54,.67,.63][k]
sound=out/'pulse.wav'
with wave.open(str(sound),'wb') as w:
    w.setparams((1,2,R,0,'NONE','NONE'))
    w.writeframes((mix*32767).astype('<i2').tobytes())
def detect(a):
    hits=[]
    for x in np.flatnonzero(abs(a)>.04):
        if not hits or x-hits[-1]>R*.45:
            hits.append(int(x))
    return hits
hits=detect(decode(sound))
assert len(hits)==8
(out/'input.json').write_text(json.dumps(dict(source=sha(src),audio=sha(sound),samples=hits)))
subprocess.run(['blender','-b','-Y',src,'--python-exit-code','1','-P',here/'stage.py','--',out],check=True)
movie=out/'Kirana-Pulse.mp4'
subprocess.run(['ffmpeg','-loglevel','error','-y','-framerate','30','-start_number','1','-i',out/'%04d.png','-i',sound,'-frames:v','120','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k',movie],check=True)
actual=detect(decode(movie))
rows=json.loads((out/'frames.json').read_text())
beats=[r for r in rows if r['beat']]
errors=[round((x/48000-(r['frame']-1)/30)*1000,3) for x,r in zip(actual,beats,strict=True)]
(out/'sync.json').write_text(json.dumps(dict(aac_samples=actual,errors_ms=errors,movie=sha(movie))))
assert len(rows)==120 and max(map(abs,errors))<=16.667
