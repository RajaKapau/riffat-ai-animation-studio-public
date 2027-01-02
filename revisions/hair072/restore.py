"""Create a fresh review workspace from locally verified, owner-provided checkpoints."""
from pathlib import Path
import sys,json,hashlib,shutil


def sha(f):
    with f.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def recover(out,one,zero):
    first,original=[json.loads((d/'Recovery.json').read_text()) for d in (one,zero)]
    spec=json.loads(Path(__file__).with_name('recovery-manifest.json').read_text())
    if first['commit']!=spec['parent']['commit'] or first['parent']['manifest_sha256']!=sha(zero/'Recovery.json'):
        raise ValueError('unexpected checkpoint')
    if out.exists() and any(out.iterdir()):
        raise ValueError('destination must be empty')
    requested=spec['profile']+['Base.blend','rod.so']
    requested += [k+str(rate)+'.npy' for k in ('A','C2','C3') for rate in (60,120)]
    requested += [k+'-metrics.json' for k in ('A','C2','C3')]
    requested += [f'{k}/{f:03}.png' for k in ('A','C3') for f in range(121)]
    for name in requested:
        src=one/name if (one/name).exists() else zero/name
        expected=first['artifacts'].get(name,original['artifacts'].get(name))
        if expected is None or sha(src)!=expected['sha256']:
            raise ValueError(f'missing or unverified input {name}')
        dest=out/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(src,dest)
    if sha(one/'QC.json')!=first['files']['QC.json']['sha256']:
        raise ValueError('invalid parent QC')


if __name__=='__main__':
    recover(*map(Path,sys.argv[1:]))
