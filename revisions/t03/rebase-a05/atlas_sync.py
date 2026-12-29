import json,hashlib,subprocess
from pathlib import Path
import numpy as np
p=Path('Kirana-A05-T03.mp4')
rows=json.loads(Path('frames.json').read_text())
a=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(p),'-map','0:a:0','-ac','1','-ar','48000','-f','f32le','-']),'<f4')
onsets=[]
for i in np.flatnonzero(abs(a)>.04):
 i=int(i)
 if not onsets or i-onsets[-1]>21600:
  onsets.append(i)
beats=[r['frame'] for r in rows if r['beat']]
d=[round((n/48000-(f-1)/30)*1000,3) for n,f in zip(onsets,beats,strict=True)]
assert len(beats)==8 and len(rows)==120 and max(map(abs,d))<=16.667
raw=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(p),'-map','0:v:0','-f','framemd5','-'],text=True)
hashes=[l.rsplit(',',1)[-1].strip() for l in raw.splitlines() if l and not l.startswith('#')]
assert len(hashes)==120 and len(set(hashes))>=117
data=dict(audio_onsets_samples=onsets,camera_beats=beats,errors_ms=d,peak_dbfs=float(20*np.log10(abs(a).max())),frames=len(hashes),unique=len(set(hashes)),mp4_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
Path('atlas_sync.json').write_text(json.dumps(data,indent=2))
print(data)
