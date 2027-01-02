"""Verify the private parent before copying any data for an independent rebuild."""
from pathlib import Path
import shutil
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shd02'))
from recover import read,sha
from head import validate

HERE=Path(__file__).resolve().parent


def verify(src,delivery):
    spec=read(HERE/'recovery-manifest.json')
    manifest=delivery/'Recovery.json'
    if sha(manifest)!=spec['parent_manifest']:
        raise ValueError('wrong private recovery manifest')
    doc=read(manifest)
    if doc['commit']!=spec['parent']:
        raise ValueError('wrong parent')
    paths={delivery/f:doc['files'][f]['sha256'] for f in ('A.blend','B.blend','C.blend')}
    paths[src/'C.blend']=doc['files']['C.blend']['sha256']
    paths[src/'C/face.png']=doc['plates']['C/face.png']
    for f in ['mapping.json','fit.json']+[f'ref{i}.png' for i in range(17)]:
        paths[src/f]=doc['inputs'][f]['sha256']
    for f,expected in paths.items():
        if sha(f)!=expected:
            raise ValueError(f.name)
    return doc


def init(src,delivery,profile,root):
    verify(src,delivery)
    validate(read(profile),'B')
    root.mkdir(parents=True,exist_ok=False)
    for folder in ('A','B','C','probes'):
        (root/folder).mkdir()
    for name in ('mapping.json','fit.json','C/face.json','C/face.png','C.blend'):
        shutil.copyfile(src/name,root/('A'+name[1:] if name.startswith('C') else name))
    shutil.copyfile(profile,root/'head.json')


if __name__=='__main__':
    init(*map(Path,sys.argv[1:]))
