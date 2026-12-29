"""Metadata only. Python 3 and Pillow, run after audit.sh."""
from pathlib import Path
from PIL import Image
import json, hashlib, sys
base, out = map(Path,sys.argv[1:])
src = base/'src/Bentham_MMD'
def hashfile(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
slots=json.loads((out/'slots.json').read_text())
used={Path(path).name for _,images,_ in slots for path,_ in images}
bundle={p.name:hashfile(p) for p in (out/'copy/tex').glob('*') if p.is_file()}
rows=[]
for path in sorted(src.rglob('*.png')):
    digest=hashfile(path)
    with Image.open(path) as img:
        img.load()
        rows.append([str(path.relative_to(src)),*img.size,img.mode,digest,bundle.get(path.name)==digest,path.name in used and bundle.get(path.name)==digest])
print('png, bundled names, slot images',len(rows),len(bundle),len(used))
assert used<=bundle.keys()
assert set(bundle.values())<={r[4] for r in rows}
(out/'textures.json').write_text('[\n'+',\n'.join(map(json.dumps,[['file','width','height','mode','sha256','bundled','slot_image']]+rows))+'\n]\n')
