"""Isolated Linux CLI and NumPy interchange, pinned to the reviewed AnyHair source."""
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time
import numpy as np

PIN = '5b5aa91734ba721471f22a47e1fc0a5d9053ea27'
PARAMS = dict(seed=71,thread_count=1,front_axis='NEG_Y',strand_count=1200,points_per_strand=20)


def run(folder, source):
    folder.mkdir()
    repo = Path(os.environ['ANYHAIR']).resolve()
    def git(*args):
        return subprocess.check_output(['git','-C',str(repo),*args],text=True).strip()
    if git('rev-parse','HEAD')!=PIN or git('diff','HEAD','--name-only'):
        raise ValueError('require clean AnyHair v1.4.3 source')
    env = dict(os.environ,PYTHONPATH=str(repo),OPENBLAS_NUM_THREADS='1')
    def invoke(key,*args):
        start = time.monotonic()
        with (folder/(key+'.json')).open('w') as out:
            subprocess.run([sys.executable,'-m','anyhair',*map(str,args),'--json'],
                           cwd=folder,env=env,stdout=out,check=True)
        return time.monotonic()-start
    invoke('doctor','doctor')
    invoke('inspection','inspect',source,'--backend','standalone','--up-axis','z')
    bound = (source.parent/'scalp.obj').exists()
    opt = ['--head',source.parent/'head.obj','--scalp',source.parent/'scalp.obj'] if bound else []
    wall = invoke('output','groom',source,'--backend','standalone','--up-axis','z',
                  *opt,'--scale','1','--preset','LIGHT','--format','ue-abc,xgen,scalp-obj',
                  '--params-json',json.dumps(PARAMS),'-o',folder/'exports')
    for i in (1,2):
        subprocess.run([sys.executable,Path(__file__).resolve(),'solve',source,folder/f'{i}.npz'],
                       cwd=folder,env=env,check=True)
    with np.load(folder/'1.npz') as a,np.load(folder/'2.npz') as b:
        for key in a:
            np.testing.assert_array_equal(a[key],b[key])
        report = dict(pin=PIN,explicit_scalp=bound,params=PARAMS,cli_wall_s=wall,curves=len(a['offsets'])-1,
                      points=len(a['points']),guides=int(a['guides'].sum()),repeat_equal=True,
                      input_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                      coordinates_sha256=hashlib.sha256(a['points'].tobytes()).hexdigest(),
                      exports={str(p.relative_to(folder)):p.stat().st_size
                               for p in (folder/'exports').rglob('*') if p.is_file()})
    report.update(json.loads((folder/'1.json').read_text()))
    (folder/'summary.json').write_text(json.dumps(report,indent=2))


def solve(source, dst):
    start = time.process_time()
    from anyhair.mesh_io import load_mesh
    from anyhair.commands import _groom_config
    from anyhair.model import solve_groom_mesh
    mesh = load_mesh(source,up_axis='z',meters_per_unit=1.)
    opts = {}
    if (source.parent/'scalp.obj').exists():
        for key in ['scalp','head']:
            opts[key] = load_mesh(source.parent/(key+'.obj'),up_axis='z',meters_per_unit=1.)
    groom = solve_groom_mesh(mesh,_groom_config(PARAMS,'LIGHT'),full_fields=False,**opts)
    np.savez(dst, points=groom.points['positions_xyz'].reshape(-1,3),
             offsets=groom.curves['offsets'], radii=groom.points['radius'],
             guides=groom.curves['groom_guide'], locks=groom.curves['lock_id'])
    dst.with_suffix('.json').write_text(json.dumps(dict(abi=groom.abi_version,
        cpu_s=time.process_time()-start,peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)))


if __name__=='__main__':
    if sys.argv[1]=='solve':
        solve(Path(sys.argv[2]),Path(sys.argv[3]))
    else:
        run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
