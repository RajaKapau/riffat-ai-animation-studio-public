from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,sys,json
w=Path(sys.argv[1]);out=Path(sys.argv[2]);here=Path(__file__).parent
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def pack(label,files):
    target=out/('D2-'+label+'.zip')
    with ZipFile(target,'w',compression=ZIP_DEFLATED,compresslevel=1) as z:
        manifest={}
        for path,name in files:
            assert name not in manifest and path.is_file()
            z.write(path,name);manifest[name]=sha(path)
        z.writestr('SHA256SUMS.txt',''.join(f'{s}  {p}\n' for p,s in manifest.items()))
    with ZipFile(target) as z:
        assert z.testzip() is None
        if label=='Scene':
            dest=w/'extracted';z.extractall(dest)
            assert all(sha(dest/k)==v for k,v in manifest.items())
    print(target,sha(target))
if sys.argv[3]=='scene':
    files=[(w/p,p) for p in ('Scene.blend','waw 2.wav')]+[(here/p,p) for p in ('README.md','select_d2.py','soft_profile.json','camera.json')]
    pack('Scene',files+[(p,str(p.relative_to(w))) for p in sorted((w/'tex').rglob('*')) if p.is_file()])
else:
    files=[(p,p.name) for p in sorted((w/'review').glob('*')) if p.is_file()]
    docs=here.resolve().parents[2]/'knowledge'/'r54d2'
    pack('Phone',files+[(docs/'QC.md','QC.md')])
    for folder,prefix in [(w/'compareA','Cycles/A-raw'),(w/'soft/compareA','Cycles/A-OIDN'),(w/'cycles','Cycles/raw'),(w/'soft/cycles','Cycles/OIDN'),(w/'qc','QC'),(docs,'Reports')]:
        files.extend((p,prefix+'/'+p.name) for p in sorted(folder.iterdir()) if p.is_file() and p.suffix in ('.md','.json','.csv','.png') and 'Final' not in p.name)
    pack('Visual',files)
