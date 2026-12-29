"""Negative-only tests using disposable copies of the internal plus example."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
src=Path(sys.argv[1])


def digest(b):
    return hashlib.sha256(b).hexdigest()


def check(name,reason,edit=None,**overrides):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)/'input'
        out=Path(tmp)/'result'
        shutil.copytree(src,root)
        cfg=json.loads((root/'job.json').read_bytes())
        review=json.loads((root/'review.json').read_bytes())
        asset=next(a for a in review['assets'] if a['path']==cfg['motion'])
        path=root/asset['path']
        if edit:
            rows=json.loads(path.read_bytes())
            edit(rows)
            data=json.dumps(rows).encode()
            path.write_bytes(data)
            asset.update(sha256=digest(data),byte_size=len(data))
        if name=='hash':
            path.write_bytes(b'{}')
        if name=='rights':
            asset['internal_allowed']=False
        if name=='upstream':
            review['assets'][-1]['internal_allowed']=False
        if name=='audio':
            next(a for a in review['assets'] if a['kind']=='audio')['internal_allowed']=False
        raw=json.dumps(review).encode()
        (root/'review.json').write_bytes(raw)
        cfg.update(review_sha256=digest(raw),**overrides)
        raw=json.dumps(cfg).encode()
        (root/'job.json').write_bytes(raw)
        # Test only the failure path after the outer integrity check.
        pin='0'*64 if name=='approval' else digest(raw)
        p=subprocess.run([sys.executable,'-IB',HERE/'run.py',root/'job.json',pin,out],
                         capture_output=True,text=True)
        log=(out/'process.log').read_text() if (out/'process.log').exists() else ''
        if p.returncode!=2 or reason not in p.stderr+log or list(out.glob('sample*')) or (
                out/'verified.json').exists():
            raise RuntimeError(name,p.stderr,log)
        print('REJECT',name,reason)


def flip(rows):
    for key in rows:
        if 'J_Bip_L_LowerArm' in key:
            rows[key][45]*=-1


def floating(rows):
    rows['pose.bones["J_Bip_C_Hips"].location:1']=[1.99]*120


check('approval','approval job.json')
check('hash','hash mismatch')
check('rights','local review')
check('upstream','local review')
check('audio','local review')
check('fps','normalized format',fps=24)
check('frames','normalized format',frames=121)
check('path','normalized format',motion='../other.json')
check('schema','normalized schema',lambda r:r.update(wrong=r.pop(next(iter(r)))))
check('short','Pixiv channels',lambda r:r[next(iter(r))].pop())
check('nonfinite','Pixiv channels',lambda r:r[next(iter(r))].__setitem__(1,float('nan')))
check('nonunit','unit rotation',lambda r:r[next(iter(r))].__setitem__(1,0.3))
check('sign flip','quaternion continuity',flip)
check('position','normalized bounds',lambda r:r['pose.bones["J_Bip_C_Hips"].location:1'].__setitem__(3,3))
check('geometry','Salsa framing',floating)
