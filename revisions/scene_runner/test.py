"""Invoke from repo root with a fresh absolute test directory."""
from datetime import date
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

here = Path(__file__).resolve().parent
base = Path(sys.argv[1])
base.mkdir(mode=0o700)
(base/'wave.json').write_text('[[1,10],[4,74],[7,26],[10,68],[12,20]]')
(base/'fixture.py').write_bytes((here/'fixture.py').read_bytes())
subprocess.run(['blender','-b','--factory-startup','--disable-autoexec','--python-exit-code',
                '2','-P',here/'fixture.py'], cwd=base, check=True)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def record(kind, filename, deps):
    data = (base/filename).read_bytes()
    return dict(asset_id=kind, kind=kind, role='original engineering fixture '+kind,
                source_url='urn:riffat:wave:'+kind, author='Codex for Riffat',
                rights_holder='Riffat internal fixture project', license_url='README.md#fixture',
                license_checked_at=date.today().isoformat(), verification_status='verified',
                attribution='Riffat wave fixture', format=filename.split('.')[-1],
                byte_size=len(data), sha256=digest(data), path=filename,
                internal_allowed=True, private_repository_allowed=False,
                third_party_render_allowed=False, restrictions='Internal fixture tests only',
                depends_on=deps)


for case, reason in [('approval','review digest'),('rights','local preflight'),
                     ('hash','hash mismatch'),('missing','missing record'),
                     ('weights','weights'),('framing','framing'),('physics','unsupported physics'),
                     ('external','external paths'),('good','')]:
    scene = case if case in ('weights','framing','physics','external') else 'good'
    items = [record('scene',scene+'.blend',['character']),
             record('character','fixture.py',['motion']),record('motion','wave.json',[])]
    if case == 'rights':
        items[-1]['internal_allowed'] = False
    if case == 'hash':
        items[-1]['sha256'] = '0'*64
    if case == 'missing':
        items.pop()
    data = json.dumps(dict(scene=['scene'],assets=items), indent=2).encode()
    (base/'review.json').write_bytes(data)
    start = time.monotonic()
    result = subprocess.run([sys.executable,'-IB',here/'run.py',base,
                             '0'*64 if case == 'approval' else digest(data),case+'-out'],
                            capture_output=True, text=True)
    out = base/(case+'-out')
    print(case,result.returncode,round(time.monotonic()-start,3),result.stderr,flush=True)
    if reason:
        assert result.returncode == 2 and reason in (result.stderr + ((out/"job.log").read_text() if out.exists() else ""))
        assert not list(out.glob('*.png')) and not (out/'verified.json').exists()
        if scene == 'good':
            assert not out.exists()
    else:
        assert result.returncode == 0 and (out/'verified.json').exists()
