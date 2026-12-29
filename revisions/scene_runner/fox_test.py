"""Run from checkout with pinned Fox.glb and rights.md in a fresh private folder."""
from datetime import date
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import time

base = Path(sys.argv[1])
here = Path(__file__).resolve().parent
url = 'https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/6927e3f720516e33929f0361d564a2c075f4b3d2/Models/Fox/'
credit = ('Fox model © 2014 Public, PixelMannen CC0 1.0. Rigging and animation © 2014 '
          'tomkranis CC BY 4.0. glTF conversion © 2017 @AsoboStudio and @scurest CC BY 4.0. '
          'Riffat changes: Blender import, Walk only shifted +1 frame, helper removed, '
          'camera, lighting, packed scene and preview. See rights.md for license links.')


def sha(data):
    return hashlib.sha256(data).hexdigest()


glb = (base/'Fox.glb').read_bytes()
if sha(glb) != 'd97044e701822bac5a62696459b27d7b375aada5de8574ed4362edbba94771f7' or sha(
        (base/'rights.md').read_bytes()) != 'cf767a7943b12f3af0ea14a1b18947a45ed7a03c3e722678df33854d97df0f88':
    raise ValueError('unreviewed source')
size = struct.unpack_from('<I',glb,12)[0]
doc = json.loads(glb[20:20+size])
walk, = [a for a in doc['animations'] if a['name'] == 'Walk']
(base/'Walk.json').write_text(json.dumps(walk,sort_keys=True))
view = doc['bufferViews'][doc['images'][0]['bufferView']]
offset = 28 + size + view['byteOffset']
png = glb[offset:offset+view['byteLength']]
(base/'Image.png').write_bytes(png)
(base/'CREDIT.txt').write_text(credit+'\n'+url+'README.md\n')


def record(kind, filename, deps):
    data = (base/filename).read_bytes()
    return dict(asset_id=kind, kind=kind, role='Fox '+kind, source_url=url+(
                'README.md' if kind == 'rights' else 'glTF-Binary/Fox.glb'),
                author='PixelMannen, tomkranis, @AsoboStudio, @scurest',
                rights_holder='Public (model), tomkranis, @AsoboStudio, @scurest',
                license_url=url+'README.md#legal', license_checked_at=date.today().isoformat(),
                verification_status='verified', attribution=credit, format=filename.split('.')[-1],
                byte_size=len(data), sha256=sha(data), path=filename,
                internal_allowed=True, private_repository_allowed=False,
                third_party_render_allowed=False, restrictions='Internal test only. Retain credits.',
                depends_on=deps)


def blender(script):
    subprocess.run(['blender','-b','--factory-startup','--disable-autoexec',
                    '--python-exit-code','2','-P',here/script],cwd=base,check=True)


blender('fox_import.py')
for name in ('hold','conflict','walk'):
    items = [record('scene','Conflict.blend' if name=='conflict' else 'Fox.blend',['motion','texture']),
             record('motion','Walk.json',['character']),record('texture','Image.png',['character']),
             record('character','Fox.glb',['rights']),record('rights','rights.md',[])]
    if name == 'hold':
        items[-1]['internal_allowed'] = False
    review = json.dumps(dict(scene=['scene'],assets=items), indent=2).encode()
    (base/'review.json').write_bytes(review)
    start = time.monotonic()
    result = subprocess.run([sys.executable,'-IB',here/'run.py',base,sha(review),name],
                            capture_output=True,text=True)
    out = base/name
    print(name,result.returncode,round(time.monotonic()-start,3),result.stderr,flush=True)
    if name == 'hold':
        assert result.returncode == 2 and 'local preflight' in result.stderr and not out.exists()
    elif name == 'conflict':
        assert result.returncode == 2 and 'ValueError: rig' in (out/'job.log').read_text()
        assert not list(out.glob('*.png')) and not (out/'verified.json').exists()
    else:
        assert result.returncode == 0 and (out/'verified.json').exists()
blender('fox_check.py')
