"""Package only the explicit payload. Call from a private work directory."""
from pathlib import Path
import hashlib
import json
import shutil
import sys
from zipfile import ZipFile, ZIP_STORED

HERE = Path(__file__).resolve().parent
NAME = 'Gratia-NewYear67-Final'


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def package(scene,license_file,output):
    folder = Path(NAME)
    folder.mkdir()
    sources = {k:HERE/k for k in ('run','Render-Profiles.json','scripts/requirements.txt',
               'scripts/setup.sh','scripts/sequence.py','scripts/production.py')}
    sources.update({'Artist-Controls.json':HERE/'gratia.json','README.md':HERE/'VAST.md',
                    'Scene.blend':scene,'assets/Cinzel-OFL.txt':license_file,
                    'scripts/performance.py':HERE.parent/'bentham/r61/scripts/performance.py'})
    assert digest(license_file)==json.loads((HERE/'registry.json').read_text())['font']['license_sha256']
    rows = []
    for rel,path in sorted(sources.items()):
        dest = folder/rel
        dest.parent.mkdir(exist_ok=True)
        shutil.copy2(path,dest)
        rows.append(digest(dest)+'  '+rel+'\n')
    (folder/'SHA256SUMS.txt').write_text(''.join(rows))
    with ZipFile(output,'x',compression=ZIP_STORED) as archive:
        for rel in sorted([*sources,'SHA256SUMS.txt']):
            archive.write(folder/rel,(Path(NAME)/rel).as_posix())
    with ZipFile(output) as archive:
        if archive.testzip() is not None or len(archive.namelist())!=len(sources)+1:
            raise ValueError('ZIP integrity')
    print(output,output.stat().st_size,digest(output))


if __name__=='__main__':
    package(*map(Path,sys.argv[1:]))
