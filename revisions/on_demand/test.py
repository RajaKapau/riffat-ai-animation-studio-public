"""Local tests on owner-approved sample inputs. Assertions here are test oracles only."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
src = Path(sys.argv[1])
motion = Path(sys.argv[2])


def sha(data):
    return hashlib.sha256(data).hexdigest()


def test(name, reason, *, job=None, change=None, music=None, channels=None, pin=True):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        cfg = json.loads((HERE/'T01.json').read_bytes())
        review = json.loads((HERE/'review.json').read_bytes())
        shutil.copyfile(src/cfg['scene'],root/cfg['scene'])
        data = (src/'music.wav').read_bytes()
        (root/'music.wav').write_bytes(data if music is None else music)
        if change:
            change(review)
        if job:
            cfg.update(job)
        if channels is not None:
            cfg['action']='motion.json'
            b=json.dumps(channels).encode()
            (root/'motion.json').write_bytes(b)
            review['scene'].append('motion')
            review['assets'].append(dict(review['assets'][0],asset_id='motion',kind='motion',
                path='motion.json',byte_size=len(b),sha256=sha(b),depends_on=['scene'],
                role='Internal CMU 61_01 channel regression only',format='JSON'))
        raw=json.dumps(review).encode()
        (root/'review.json').write_bytes(raw)
        cfg['review_sha256']=sha(raw)
        raw=json.dumps(cfg).encode()
        (root/'job.json').write_bytes(raw)
        out=root/'out'
        p=subprocess.run([sys.executable,'-IB',HERE/'run.py',root/'job.json',
                          sha(raw) if pin else '0'*64,out],capture_output=True,text=True)
        log=(out/'process.log').read_text() if (out/'process.log').exists() else ''
        if reason:
            assert p.returncode==2 and reason in p.stderr+log, (name,p.stderr,log)
            assert not (out/'verified.json').exists() and not list(out.glob('sample*.png'))
            print('REJECT',name,reason,flush=True)
        else:
            assert p.returncode==0 and (out/'verified.json').exists(),(p.stderr,log)
            print('CHANNEL ROUNDTRIP',p.stdout,flush=True)


if __name__=='__main__':
    test('unapproved','approval job.json',pin=False)
    test('unknown template','contract',job={'template':'T04'})
    test('unknown rig','contract',job={'character':'unreviewed'})
    test('action traversal','contract',job={'action':'../external'})
    test('render override','contract',job={'engine':'OTHER'})
    test('music hash','hash mismatch',music=b'changed')
    test('audio denied','local review',change=lambda d:d['assets'][1].update(internal_allowed=False))
    test('missing dependency','missing record',change=lambda d:d['assets'][0].update(depends_on=['missing']))
    test('unreachable audio','dependencies',change=lambda d:d.update(scene=['scene']))
    rows=json.loads(motion.read_bytes())
    test('incomplete motion','motion channels',channels={})
    altered=dict(rows)
    altered['bogus']=altered.pop(next(iter(rows)))
    test('wrong channel','retarget contract',channels=altered)
    invalid=dict(rows)
    invalid[next(k for k in rows if 'rotation_quaternion' in k)]=[3]*120
    test('nonunit rotation','quaternion',channels=invalid)
    test('real CMU action',None,channels=rows)
