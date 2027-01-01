"""Build from a prepared, private HAIR-04 handoff. Never write to the source."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'hair01'))
from interchange import PIN


def read(path):
    return json.loads(path.read_text())


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--bpy',required=True,type=Path)
    cli.add_argument('--anyhair',type=Path)
    cli.add_argument('--recalibrate',action='store_true')
    cli.add_argument('--review',choices=['C','D'])
    args=cli.parse_args()
    src=args.source.resolve()
    root=args.output.resolve()
    if root.is_relative_to(src):
        raise ValueError('use a separate fresh output')
    cfg=read(src/'mapping.json')
    paths=['mapping.json','design.json','blueprint.json','mesh.npz','positions.npz','A.blend']
    if not args.recalibrate:
        paths.append('fit.json')
    for view in cfg['views']:
        paths.extend(view[key] for key in ('mask','image','valid'))
    if any(Path(p).name!=p or not (src/p).is_file() for p in paths):
        raise ValueError('expected flat input bundle with all references')
    for shot in cfg['views_render']+read(src/'design.json')['clay']+read(src/'design.json')['detail']:
        if not shot[0].isalnum():
            raise ValueError('invalid shot')
    # Keep the venv path, even when its executable is a symlink.
    blender_python=args.bpy.absolute()
    subprocess.run([blender_python,'-c','import bpy, numpy'],check=True)
    root.mkdir(parents=True)
    for p in set(paths):
        shutil.copyfile(src/p,root/p)
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1')

    def run(script,*argv,blender=False):
        exe=blender_python if blender else sys.executable
        subprocess.run([exe,HERE/(script+'.py'),root,*argv],check=True,env=env)

    if args.recalibrate:
        run('compare','align')
    run('enhance')
    if args.anyhair:
        checkout=args.anyhair.resolve()
        def git(*argv):
            return subprocess.check_output(['git','-C',checkout,*argv],text=True).strip()
        if git('rev-parse','HEAD')!=PIN or git('diff','HEAD','--name-only'):
            raise ValueError('require reviewed AnyHair release')
        run('engine')
        folder=root/'solver'
        subprocess.run([sys.executable,HERE.parent/'hair01/interchange.py','solve',
                        folder/'locks.obj',folder/'groom.npz'],check=True,
                       env=dict(env,PYTHONPATH=str(checkout)))
    for k in 'BCD':
        run('build',k,blender=True)
    run('check05',*'ABCD',blender=True)
    run('attachment','C','D',blender=True)
    run('contact',*'ABCD',blender=True)
    checks=[read(root/(k+'-check.json')) for k in 'ABCD']
    for check in checks:
        if check['control']!=checks[0]['control'] or check['counts']['degenerate']>checks[0]['counts']['degenerate']:
            raise ValueError('integrity gate failed, retain A')
    run('compare',*'ABCD')
    run('regional',*'ABCD')
    if args.review:
        if read(root/(args.review+'-attachment.json'))['detached']:
            raise ValueError('disconnected review candidate')
        for key in 'ABCD':
            run('views',key,'all',blender=True)
        for key in ('A',args.review):
            run('views',key,'turn',blender=True)
        subprocess.run([sys.executable,HERE/'review.py',root,root/'review',args.review],check=True)
    run('results')
    files={str(p.relative_to(root)):digest(p) for p in sorted(root.rglob('*')) if p.is_file()}
    (root/'Recovery.json').write_text(json.dumps(files,indent=2))


if __name__=='__main__':
    main()
