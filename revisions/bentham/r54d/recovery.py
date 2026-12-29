"""Write private inventory outside Git. Only local files, no outbound services."""
from pathlib import Path
import hashlib,sys,json,zipfile
def sha(f):return hashlib.file_digest(f,'sha256').hexdigest()
def record(p):
    with p.open('rb') as f:return dict(name=p.name,location=str(p),bytes=p.stat().st_size,sha256=sha(f))
def audit(parent,stage,reg):
    previous=json.loads((stage/'recovery.json').read_text())
    hist={}
    for k in ('r541','r542','r54c','r54c1','r54c2'):
        manifest=reg/(k+'.json')
        if not manifest.is_file() and k=='r54c2':manifest=reg/'current.json'
        status=json.loads(manifest.read_text())
        for name,v in status['assets'].items():
            if not name.endswith(('Scene.zip','Recovery.zip')):continue
            p=parent/name
            if not p.exists():
                hist[name]={'available':False}
                continue
            info=record(p)
            info['matches_registry']=info['sha256']==v['sha256'] and info['bytes']==v['bytes']
            hist[name]=info
            print(name,info['matches_registry'],flush=True)
    data={'history':hist,'C1_preflight':previous,'external_backup_verified':False,
          'scope':'Private current Cloud workspace. No verified storage outside this runtime. Retain the complete D archive before terminating the runtime.'}
    z=parent/'R54D-Scene.zip'
    if z.exists():
        data['D_archive']=record(z)
        with zipfile.ZipFile(z)as f:
            files=json.loads(f.read('manifest.json'))
            for path,d in files.items():
                with f.open(path) as fp:assert sha(fp)==d['sha256']
                d['location']=str(z)+'!/'+path
            data['D_files']=files
            data['working_scene']=record(stage/'src/D.blend')
            assert data['working_scene']['sha256']==files['Scene.blend']['sha256']
    (parent/'R54D-Recovery.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
if __name__=='__main__':audit(*[Path(v).resolve()for v in sys.argv[1:]])
