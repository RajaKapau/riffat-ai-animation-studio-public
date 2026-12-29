"""Use a fresh interpreter for each revision's local imports."""
import subprocess,sys,os,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
failed=[]
total=0
for folder in ['tools','phase09','revisions']:
 for p in sorted((root/folder).rglob('test*.py')):
    if 'unittest' not in p.read_text():continue
    proc=subprocess.run([sys.executable,'-B','-m','unittest',p.stem],cwd=p.parent,
       capture_output=True,text=True,env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(root/'revisions/bentham/r54c1') if p.parent.name in ('r54c2','r54d1') else str(p.parent),os.environ.get('PYTHONPATH','')]),OPENBLAS_NUM_THREADS='1'))
    name=str(p.relative_to(root))
    result=re.search(r'Ran (\d+) test',proc.stderr)
    if result:total+=int(result[1])
    if proc.returncode or not result:
        failed.append(name)
        print(name,proc.stderr,flush=True)
    else:print(name,result[1],proc.stderr.strip().splitlines()[-1],flush=True)
print(total,'tests. Failed suites',failed)
sys.exit(bool(failed))
