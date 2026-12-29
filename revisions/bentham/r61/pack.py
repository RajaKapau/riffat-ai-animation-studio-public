"""Assemble an explicit allowlist, verify binary parts and clean extraction."""
import hashlib,json,shutil,sys,zipfile
from pathlib import Path
here=Path(__file__).resolve().parent
h=Path(sys.argv[1]).resolve()
z=h.parent
release=z/'transfer'
release.mkdir(exist_ok=False)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def copy(p,name):
    dest=h/name
    dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(p,dest)
for name in ['PRODUCTION_CONFIG.json','README.md','ASSET_CREDITS.md','QC_REPORT.md','run',
             'scripts/setup.sh','scripts/requirements.txt','scripts/worker.py','scripts/performance.py','scripts/media.py','scripts/run.py',
             'presets/profiles.json','evidence/native.json']:
    copy(here/name,name)
copy(here.parent/'r54e1/evidence/score.csv','presets/score.csv')
copy(here.parent/'r54e2/evidence/reflection.csv','presets/reflection.csv')
v3=json.loads((here.parent/'r54e2/profiles.json').read_text())['V3']
(h/'presets/V3.json').write_text(json.dumps(v3,indent=2)+'\n')
files=sorted(p for p in h.rglob('*') if p.is_file())
assert len(files)==620,len(files)
assert len(list((h/'assets/MG-B').glob('*.webp')))==575
inventory={str(p.relative_to(h)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in files}
deps=dict(system=['Linux x86_64','Python 3.10-3.12','Blender 4.3.2 Cycles, OpenImageDenoise',
    'NVIDIA RTX, OptiX or CUDA','nvidia-smi','FFmpeg libx264 AAC, ffprobe','bash, coreutils'],
    python=(h/'scripts/requirements.txt').read_text().splitlines(),files=inventory)
(h/'DEPENDENCIES.json').write_text(json.dumps(deps,indent=2)+'\n')
files.append(h/'DEPENDENCIES.json')
(h/'SHA256SUMS.txt').write_text(''.join(f'{sha(p)}  {p.relative_to(h)}\n' for p in files))
files.append(h/'SHA256SUMS.txt')
archive=release/'Bentham-Final-V3-VastAI.zip'
with zipfile.ZipFile(archive,'x') as f:
    for p in files:
        info=zipfile.ZipInfo(str(p.relative_to(z)))
        info.external_attr=(0o100755 if p.name=='run' else 0o100644)<<16
        f.writestr(info,p.read_bytes(),compress_type=zipfile.ZIP_STORED if p.suffix in ('.blend','.webp','.png') else zipfile.ZIP_DEFLATED)
parts=[]
with archive.open('rb') as f:
    while data:=f.read(28*1024**2):
        part=release/(archive.name+f'.{len(parts)+1:03d}')
        with part.open('xb') as dst:dst.write(data)
        parts.append(part)
hashes={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in [archive,*parts]}
(release/'SHA256SUMS.txt').write_text(''.join(f"{v['sha256']}  {p}\n" for p,v in hashes.items()))
(z/'release.json').write_text(json.dumps(hashes,indent=2)+'\n')
joined=z/'joined.zip'
with joined.open('xb') as out:
    for p in parts:
        with p.open('rb') as src:shutil.copyfileobj(src,out)
assert sha(joined)==sha(archive)
target=z/'clean'
target.mkdir()
with zipfile.ZipFile(joined) as f:
    assert f.testzip() is None
    f.extractall(target)
assert all(sha(p)==sha(target/p.relative_to(z)) for p in files)
print(hashes[archive.name],len(parts),len(files))
