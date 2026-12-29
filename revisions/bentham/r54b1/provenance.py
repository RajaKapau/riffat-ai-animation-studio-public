"""Identify the actual Bebas tile through pinned production artifacts."""
from pathlib import Path
import json,sys,numpy as np,cv2,hashlib
from PIL import Image
from plan import solve
z,w=map(Path,sys.argv[1:3])
sha=lambda a:hashlib.sha256(a).hexdigest()
out=json.loads((w/'qc/original.json').read_text())['actions']['C']
assert out['action_sha']=='b554314e60e82a0949ea15c74d7a3815af4a22dcf761712917c6a320f06d6951'
config=json.loads((z/'openScene/profiles/bentham.json').read_text())
p=solve(dict(np.load(z/'geometry.npz')),dict(np.load(z/'A/poses.npz')),config,'C')
b=np.load(z/'openScene/plans/C.npz')
assert all(np.array_equal(b[k],v) for k,v in p.items())
q=np.load(z/'C/poses.npz')
assert np.array_equal(q['rot'][:,b['ids']],b['rot'])
assert q['hashes'].tolist()==json.loads((z/'openScene/evidence/basis.json').read_text())['C']
video=z/'openScene/Review/04-ABCD.mp4'
cap=cv2.VideoCapture(str(video))
mae=[]
for view,a,f,repeat in json.loads((z/'qc/video.json').read_text())['04-ABCD']['segments']:
    for i in range(a,f+1):
        x=np.stack([np.array(Image.open(z/'images'/tag/view/f'{i:04d}.jpg').resize((400,400),Image.Resampling.LANCZOS)) for tag in 'ABCD'])
        for j in range(repeat):
            ok,frame=cap.read()
            assert ok
            pane=frame[502:902,:400,::-1]
            mae.append(np.mean(abs(x.astype('i2')-pane),axis=(1,2,3)))
mae=np.array(mae)
out.update(config=config['presets']['C'],plan_sha=sha(b['rot'].tobytes()),matches_by_tile=np.bincount(mae.argmin(1),minlength=4).tolist(),mae=mae.mean(0).tolist(),frames=len(mae),video_sha=sha(video.read_bytes()),scene_sha=sha((z/'openScene/Scene.blend').read_bytes()))
print(out)
(w/'qc/proof.json').write_text(json.dumps(out,indent=2))
