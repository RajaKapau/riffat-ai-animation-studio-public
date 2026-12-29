"""Small D2-relative package. No cache, media or private history."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import sys,hashlib

root=Path(__file__).resolve().parent
w=Path(sys.argv[1])
files=[root/k for k in ('REPLAY.md','actor.py','apply.py','retime.py','surface_action.py')]
files.extend(w/k for k in ('maps.json','elastic.npz'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
target=w/'D3-Delta.zip'
with ZipFile(target,'x',compression=ZIP_DEFLATED) as z:
    for p in files:z.write(p,p.name)
    z.writestr('SHA256SUMS.txt',''.join(f'{sha(p)}  {p.name}\n' for p in files))
with ZipFile(target) as z:
    assert z.testzip() is None
    z.extractall(w/'extracted')
for p in files:assert sha(p)==sha(w/'extracted'/p.name)
assert target.stat().st_size<=28*1024**2
print(target.stat().st_size,sha(target))
