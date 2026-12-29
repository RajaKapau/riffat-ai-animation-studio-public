from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import hashlib,sys
here=Path(__file__).resolve().parent
y=Path(sys.argv[1])
base=y.parent/'R5.4E.1/E1-Delta.zip'
digest=lambda x:hashlib.sha256(x).hexdigest()
assert digest(base.read_bytes())=='295bac13fc6329a40e3519109b2f2054fe45fdc96bcdfaa9316e5dfe8b0fc507'
items={}
with ZipFile(base) as z:
    for p in ('apply_bounce.py','activate.py','actor.py','retime.py','maps.json','integrated.npz',
              'directions.npz','bounce.npz','graphics.py','stage.frag','looks.json','score.csv'):
        items[p]=z.read(p)
for p in ('integrate.py','plate.py','materials.py','profiles.json','character.json','REPLAY.md'):
    items[p]=(here/p).read_bytes()
items['surface.py']=(here.parent/'r51c/surface.py').read_bytes()
items['reflection.csv']=(y/'reflection.csv').read_bytes()
items['SHA256SUMS.txt']=''.join(f'{digest(x)}  {name}\n' for name,x in items.items()).encode()
file=y/'E2-Delta.zip'
with ZipFile(file,'x') as z:
    for name,x in items.items():z.writestr(ZipInfo(name),x,compress_type=ZIP_DEFLATED)
with ZipFile(file) as z:
    assert z.testzip() is None
    z.extractall(y/'extracted')
assert file.stat().st_size<=28*1024**2 and all((y/'extracted'/p).read_bytes()==x for p,x in items.items())
print(file.stat().st_size,digest(file.read_bytes()))
