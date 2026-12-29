"""Portable private release. Only the named relative dependencies and review helpers are shipped."""
import hashlib,json,numpy as np,subprocess,sys,zipfile,tempfile
from pathlib import Path
def record(p):
    with p.open('rb') as fp:return dict(bytes=p.stat().st_size,sha256=hashlib.file_digest(fp,'sha256').hexdigest())
def bundle(w,scene,archive,docs):
    metadata=json.loads((w/'recovery.json').read_text())
    data={key:w/'src'/key for name in metadata['files'] for key in [Path(name).relative_to(w/'src').as_posix() if Path(name).is_relative_to(w/'src') else ''] if key.startswith('tex/') or key=='waw 2.wav'}
    assert len(data)==28
    for k,v in data.items():assert record(v)['sha256']==metadata['files'][str(v)]['sha256']
    data['Scene.blend']=scene
    frames=np.array([1,15,73,75,86,95,107,117,163,194,208,209,321,324,332,341,348,349,450,452,460,575])
    X=np.load(w/'after.npy','r')
    np.savez(w/'evidence.npz',frames=frames,cams=np.load(w/'after-pose.npz')['cams'][frames-1],hashes=[hashlib.sha256(X[f-1].tobytes()).hexdigest() for f in frames])
    data['evidence.npz']=w/'evidence.npz'
    data['check_package.py']=Path(__file__).with_name('check_package.py')
    for p in docs:data[p.name]=p
    with zipfile.ZipFile(archive,'x') as z:
        for key,p in data.items():z.write(p,key)
        z.writestr('manifest.json',json.dumps({k:record(p) for k,p in data.items()},indent=2))
    with tempfile.TemporaryDirectory(dir=w) as d,zipfile.ZipFile(archive)as z:
        assert z.testzip() is None
        z.extractall(d)
        subprocess.run(['blender','-b','--factory-startup','--disable-autoexec',str(Path(d)/'Scene.blend'),'-t','2','--python-exit-code','1','-P',str(Path(d)/'check_package.py')],cwd=d,check=True)
    print('Reopened',archive,record(archive),flush=True)
if __name__=='__main__':bundle(*(Path(v).resolve() for v in sys.argv[1:4]),list(map(Path,sys.argv[4:])))
