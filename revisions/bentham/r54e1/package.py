"""One small delta for D2, including the approved D4 integration, no character assets."""
from pathlib import Path
import sys,hashlib
from zipfile import ZipFile,ZIP_DEFLATED,ZipInfo
here=Path(__file__).resolve().parent
w=Path(sys.argv[1])
files=[here/name for name in ['REPLAY.md','apply_bounce.py','graphics.py','stage.frag','looks.json','films_e1.py']]
files.extend(here.parent/'r54d3'/name for name in ['actor.py','retime.py'])
files.append(here.parent/'r54d4/activate.py')
files.extend(w.parent/'R5.4D.4'/name for name in ['maps.json','integrated.npz','directions.npz','calibration.json'])
files.extend(w/name for name in ['bounce.npz','score.csv'])
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
target=w/'E1-Delta.zip'
with ZipFile(target,'x') as z:
    for p in files:z.writestr(ZipInfo(p.name),p.read_bytes(),compress_type=ZIP_DEFLATED)
    z.writestr(ZipInfo('SHA256SUMS.txt'),''.join(f'{sha(p)}  {p.name}\n' for p in files))
with ZipFile(target) as z:
    assert z.testzip() is None
    z.extractall(w/'extracted')
assert all(sha(p)==sha(w/'extracted'/p.name) for p in files)
assert target.stat().st_size<=28*1024**2
print(target.stat().st_size,sha(target))
