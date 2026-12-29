from pathlib import Path
import sys,hashlib
from zipfile import ZipFile,ZIP_DEFLATED,ZipInfo
here=Path(__file__).resolve().parent
w=Path(sys.argv[1])
files=[here/'REPLAY.md',here/'activate.py',here.parent/'r54d3/actor.py',here.parent/'r54d3/retime.py']
files.extend(w/name for name in ['maps.json','integrated.npz','directions.npz','calibration.json'])
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
target=w/'D4-Delta.zip'
with ZipFile(target,'x') as z:
    for p in files:z.writestr(ZipInfo(p.name),p.read_bytes(),compress_type=ZIP_DEFLATED)
    z.writestr(ZipInfo('SHA256SUMS.txt'),''.join(f'{sha(p)}  {p.name}\n' for p in files))
with ZipFile(target) as z:
    assert z.testzip() is None
    z.extractall(w/'extracted')
assert all(sha(p)==sha(w/'extracted'/p.name) for p in files)
assert target.stat().st_size<=28*1024**2
print(target.stat().st_size,sha(target))
