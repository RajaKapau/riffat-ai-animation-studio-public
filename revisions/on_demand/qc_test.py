"""Targeted rejections. Inputs are owner QA examples, never real job approvals."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
src=Path(sys.argv[1])


def sha(b):
    return hashlib.sha256(b).hexdigest()


def reject(case,reason,**options):
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)/'input'
        out=Path(tmp)/'out'
        shutil.copytree(src,d)
        cfg=json.loads((d/'job.json').read_bytes())
        cfg.update(options)
        review=json.loads((d/'review.json').read_bytes())
        scene,audio,action=review['assets']
        if case=='denied':
            action['internal_allowed']=False
        if case=='unreachable':
            review['scene']=['scene','audio']
        if case=='corrupted':
            (d/action['path']).write_bytes(b'{}')
        if case=='wrong-take':
            p=d/action['path']
            rows=json.loads(p.read_bytes())
            rows[next(iter(rows))][0]=.375
            data=json.dumps(rows).encode()
            p.write_bytes(data)
            action.update(sha256=sha(data),byte_size=len(data))
        if case=='silence':
            p=d/audio['path']
            data=p.read_bytes()[:44]+bytes(384000)
            p.write_bytes(data)
            audio.update(sha256=sha(data))
        if case=='wrong-source':
            p=d/scene['path']
            p.write_bytes(b'bad')
            scene.update(sha256=sha(b'bad'),byte_size=3)
        raw=json.dumps(review).encode()
        (d/'review.json').write_bytes(raw)
        cfg['review_sha256']=sha(raw)
        raw=json.dumps(cfg).encode()
        (d/'job.json').write_bytes(raw)
        result=subprocess.run([sys.executable,'-IB',HERE/'run.py',d/'job.json',sha(raw),out],
                              capture_output=True,text=True)
        log=(out/'process.log').read_text() if (out/'process.log').exists() else ''
        if not (result.returncode==2 and reason in result.stderr+log and
                not list(out.glob('sample*')) and not (out/'verified.json').exists()):
            raise RuntimeError(case,result.stderr,log)
        print('REJECT',case,reason,flush=True)


reject('cache','contract',secondary='//cache')
reject('live','contract',secondary='live')
reject('untrusted-bake','contract',secondary='baked')
reject('script','contract',script='run.py')
reject('unknown-rig','contract',character='Unknown')
reject('wrong-role','contract',motion='Dance.blend')
reject('wrong-action','contract',action='Other')
reject('denied','local review')
reject('unreachable','dependencies')
reject('corrupted','hash mismatch')
reject('wrong-source','QC archive')
reject('silence','eight pulse cues')
reject('wrong-take','corrected take')
