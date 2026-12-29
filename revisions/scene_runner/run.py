"""Private local preview. Requires an independently reviewed manifest digest."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
gate = runpy.run_path(str(HERE.parents[1] / 'phase09/preflight.py'))
need = gate['require']


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(root, approval, name):
    root = Path(root)
    need(root.is_absolute() and root.resolve(strict=True) == root, 'canonical root')
    review = root / 'review.json'
    need(not review.is_symlink() and review.is_file() and
         review.stat().st_nlink == 1 and review.stat().st_size <= 262144, 'review')
    raw = review.read_bytes()
    need(sha(raw) == approval, 'review digest')
    doc = json.loads(raw.decode(), object_pairs_hook=gate['unique'])
    records = gate['resolve'](doc)
    need(len(records) == len(doc['assets']) <= 64 and len(doc['scene']) == 1, 'graph')
    scene = next(a for a in records if a['asset_id'] == doc['scene'][0])
    need(scene['path'].endswith('.blend') and scene['kind'] == 'scene' and
         {'character', 'motion'} <= {a['kind'] for a in records}, 'inputs')
    for a in records:
        need(type(a['byte_size']) is int and 0 < a['byte_size'] <= 67108864, 'size')
    report = gate['check'](review, 'local')
    need(report['status'] == 'PASS' and review.read_bytes() == raw, 'local preflight')
    source = (root / scene['path']).read_bytes()
    need(sha(source) == scene['sha256'], 'scene changed')
    out = root / gate['identifier'](name)
    out.mkdir(mode=0o700)
    (out / 'source.blend').write_bytes(source)
    (out / 'review.json').write_bytes(raw)

    def call(*args):
        with (out / 'job.log').open('ab') as log:
            return subprocess.check_output(args, stderr=log, cwd=out, timeout=180,
                                           env=dict(PATH='/usr/bin:/bin', HOME=str(out),
                                                    TMPDIR=str(out)))

    for stage in ('pack', 'render'):
        log = call('blender', '-b', '--factory-startup', '--disable-autoexec', '-t', '2',
                   '--python-exit-code', '2', '-P', HERE / 'worker.py', '--', stage)
        (out / (stage + '.log')).write_bytes(log)
    info = json.loads((out / 'metrics.json').read_bytes())
    call('ffmpeg', '-v', 'error', '-nostdin', '-framerate', '24', '-i', '%04d.png',
         '-c:v', 'libx264', '-pix_fmt', 'yuv420p', 'preview.mp4')
    stream, = json.loads(call('ffprobe', '-v', 'error', '-count_frames', '-show_streams',
                              '-of', 'json', 'preview.mp4'))['streams']
    need((stream['codec_name'], stream['width'], stream['height'], stream['avg_frame_rate'],
          int(stream['nb_read_frames'])) == ('h264', 180, 320, '24/1', info['frames']), 'video')
    call('ffmpeg', '-v', 'error', '-xerror', '-i', 'preview.mp4', '-f', 'null', '-')
    receipt = dict(review=approval, local=report, metrics=info,
                   hashes={p.name: sha(p.read_bytes()) for p in out.iterdir() if p.is_file()})
    (out / 'verified.json').write_text(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    try:
        run(*sys.argv[1:])
    except Exception as exc:
        print('STOP', exc, getattr(exc, 'output', b'')[-800:], file=sys.stderr)
        sys.exit(2)
