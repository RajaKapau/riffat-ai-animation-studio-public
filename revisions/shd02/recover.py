"""Verify private, static HAIR-06 inputs without opening a dynamics bake."""
import hashlib
import json
import shutil
import sys
from pathlib import Path


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def read(p):
    return json.loads(p.read_text())


def write(p, data):
    p.write_text(json.dumps(data, indent=2, allow_nan=False)+'\n')


def recover(src, out):
    source=read(Path(__file__).with_name('recovery-manifest.json'))
    if sha(src/'Recovery.json')!=source['parent_manifest']:
        raise ValueError('HAIR-06 manifest')
    m=read(src/'Recovery.json')
    names=['C.blend','B-geom.npz','fit.json','mapping.json']+[f'ref{i}.png' for i in range(17)]
    records={**m['files'], **m['artifacts']}
    for f in names:
        if sha(src/f)!=records[f]['sha256']:
            raise ValueError(f)
    out.mkdir(exist_ok=True,parents=True)
    for f in names:
        dst=out/('A.blend' if f=='C.blend' else f)
        if dst.exists() or dst.is_symlink():
            raise FileExistsError(dst)
        shutil.copyfile(src/f,dst)
    write(out/'sources.json',{f:records[f] for f in names})


if __name__=='__main__':
    recover(*[Path(p) for p in sys.argv[1:]])
