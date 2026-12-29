"""Prepare private input lists. Never commit the output."""
import hashlib,json,sys,subprocess,zipfile
from pathlib import Path
w,out=map(Path,sys.argv[1:])
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
s=json.loads((out/'STATUS.json').read_text())
def sha(f):
    with f.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
r=w/'Review-D2-Recovered'
for k,v in s['assets'].items():
    f=next(p/k for p in (r,w/'D2-Parts') if (p/k).exists())
    assert f.stat().st_size==v['bytes'] and sha(f)==v['sha256']
print('Verified',len(s['assets']))
files=[]
def add(group,f,phase='R5.4D.2',rev=commit):
    assert f.is_file(),f
    files.append(dict(source=str(f),folder=group,phase=phase,character='Bentham',commit=rev,candidate='CU0-3 A-D' if group==3 and phase=='R5.4D.2' else 'review' if group==4 else 'source'))
for f in sorted(r.iterdir()):add(3 if f.name=='D2-Scene.zip' else 4,f)
add(1,w/'bent/direct.7z')
for f in (w/'attachments').glob('*/*'):
    if f.suffix=='.mp4' or f.name=='Benthem in game.zip':add(2,f)
    elif f.suffix=='.vmd' or f.name.startswith('Bars Motion +'):add(1,f)
add(3,w/'D1-Scene.zip','R5.4D.1')
for f in (w/'d2/kb').glob('*.zip'):add(8 if 'Starter' in f.name else 5,f)
add(9,out/'STATUS.json')
for z in r.glob('*.zip'):
    with zipfile.ZipFile(z) as archive:
        assert archive.testzip() is None
        if z.name=='D2-Scene.zip':
            assert {'Scene.blend','waw 2.wav','select_d2.py'}<=set(archive.namelist())
        (out/(z.stem+'.contents.json')).write_text(json.dumps({i.filename:i.file_size for i in archive.infolist()}))
(out/'inputs.json').write_text(json.dumps(files,indent=2))
