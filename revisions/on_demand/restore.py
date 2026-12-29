"""Offline restore of an independently approved local delivery into a fresh directory."""
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

FILES = {'Scene.blend','music.wav','mix.wav','preview.mp4','B-A05-report.md',
         'base-review.json','config.json','review.json','job.json','metrics.json'}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def restore(archive,approved,out):
    p=Path(archive)
    if p.is_symlink() or not p.is_file() or p.stat().st_size>16*1024*1024:
        raise ValueError('delivery size/path')
    data=p.read_bytes()
    if sha(data)!=approved:
        raise ValueError('delivery approval')
    expected=FILES
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if 'manifest.json' in z.namelist():
            expected=(FILES-{'B-A05-report.md','config.json'}) | {
                'manifest.json','meta.json','cmu.json','VRM-license.html','README.md','contact.json'}
        if (set(z.namelist())!=expected|{'inventory.json'} or len(z.namelist())!=len(expected)+1
                or sum(i.file_size for i in z.infolist())>32*1024*1024):
            raise ValueError('inventory')
        inventory=json.loads(z.read('inventory.json'))
        files={k:z.read(k) for k in expected}
        if inventory['files']!={k:sha(v) for k,v in files.items()}:
            raise ValueError('member changed')
        files['inventory.json']=z.read('inventory.json')
    target=Path(out)
    target.mkdir(mode=0o700)
    for name,b in files.items():
        (target/name).write_bytes(b)
    print('RESTORED',inventory['template'],approved,len(files),'local only')


if __name__=='__main__':
    restore(*sys.argv[1:])
