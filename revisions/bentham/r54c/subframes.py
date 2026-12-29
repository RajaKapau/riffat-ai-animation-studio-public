"""Recover Blender-deformed mesh in the fractional handles for exact previews."""
from pathlib import Path
import json,sys,hashlib
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from source_qc import evaluated,s
w=Path(sys.argv[-1])
proof=json.loads((w/'qc/native.json').read_text())
t=json.loads((w/'timeline.json').read_text())
(w/'handles').mkdir(exist_ok=True)
assert s['C3 view']=='editD'
for f,u in enumerate(t['mapping'],1):
    if u==int(u):continue
    s.frame_set(f);y=evaluated()
    assert hashlib.sha256(y.tobytes()).hexdigest()==proof['edit'][f-1]
    np.save(w/'handles'/f'{f}.npy',y)
print(proof['fractional_count'],'verified')
