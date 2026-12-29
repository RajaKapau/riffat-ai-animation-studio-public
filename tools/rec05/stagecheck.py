import hashlib,sys,numpy as np,json
from pathlib import Path
w=Path.cwd()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def replace(target,old,new):
 text=target.read_text()
 assert text.count(old)==1
 target.write_text(text.replace(old,new))
if sys.argv[1]=='c':
 check=json.loads(Path('fabric/qc/D-capture.json').read_text())
 assert len(check['hashes'])==575 and check['fixed']==50227
 assert json.loads(Path('fabric/reference.json').read_text())['matched']==575
 assert json.loads(Path('fabric/plans/D.json').read_text())['repeat']
 assert np.isfinite(np.load('fabric/D/mesh.npy','r')).all()
 replace(w/'code/r54c/layers.py','4db48387677ab0fe7980af6c45f8f2829bc8a99a0f99e4047788c8586d3b85d2',sha(w/'fabric/out/Scene.blend'))
else:
 assert len(json.loads(Path('c/timeline.json').read_text())['mapping'])==575
 assert np.isfinite(np.load('c/bake.npz')['basis']).all()
 assert np.load('c/D.npz')['delta'].shape[0]==575
 replace(w/'code/r54c1/capture.py','18c4fd2f56a2f0db3a88e2993e00cf1e9302c3c997d7aea76db957ba9b411142',sha(w/'c/Scene.blend'))
