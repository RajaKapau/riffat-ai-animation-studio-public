"""Write a local profile only after matching structural and motion evidence."""
import bpy as b,numpy as np,sys,json,hashlib,os
from pathlib import Path
root=Path(os.environ['B'])
work=Path(os.environ['W'])
stage=sys.argv[-1]
d=root/stage
sys.path.insert(0,str(root/'r54b'))
from scene import action,snapshot,arm,src,mesh,s
assert not s.render.use_sequencer and len(mesh.data.vertices)==79313
assert all(fc.driver.is_valid for fc in mesh.data.shape_keys.animation_data.drivers)
before=json.loads((work/'base/static.json').read_text())
for k in ('uv','assets','rest','skin','topology','materials','original_curves','constraints','physics','view'):
 assert snapshot[k]==before[k],k
spec=json.loads((d/'profiles/source.json').read_text())
assert arm.animation_data.action.name==spec['action']
prev='r54b' if stage=='r54b1' else 'r54b1'
prefix='R5.4B • ' if stage=='r54b1' else 'R5.4B.1 • '
ref=json.loads((root/prev/'evidence'/('verify.json' if prev=='r54b' else 'verified.json')).read_text())
for tag,record in ref['actions'].items():
 a=b.data.actions[prefix+tag]
 print(tag,action(a),record['action_sha'])
 assert len(a.fcurves)==record['curves']
 if stage=='r54b1': assert action(a)==record['action_sha'],tag
if stage=='r54b2':
 def compare(a,b):
  if isinstance(a,dict):
   assert a.keys()==b.keys()
   for k in a: compare(a[k],b[k])
  elif isinstance(a,list):
   for x,y in zip(a,b,strict=True): compare(x,y)
  elif isinstance(a,float): assert abs(a-b)<0.001,(a,b)
  else: assert a==b
 compare(json.loads((root/'r54b1/evidence/E.json').read_text()),json.loads((work/'hair/qc/E.json').read_text()))
 spec['action_sha']=action(arm.animation_data.action)
sha=hashlib.sha256(src.read_bytes()).hexdigest()
print('reconstructed',stage,sha)
spec['sha256']=sha
(work/'code'/stage/'profiles/source.json').write_text(json.dumps(spec))
