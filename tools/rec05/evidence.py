"""Summarize measured results and check the deliverables without re-simulating."""
import hashlib
import json
import os
from pathlib import Path
import re
from zipfile import ZipFile

import numpy as np

work = Path(os.environ['W'])
out = Path(os.environ['R']) / 'output/REC05'
qc = work / 'd2/qc'


def read(path):
    return json.loads(path.read_text())


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def record(path):
    return dict(bytes=path.stat().st_size, sha256=sha(path))


def arm(label, log):
    rows = np.loadtxt(qc / f'h1-area-{label}.csv', delimiter=',')
    assert len(rows) == 575 and np.isfinite(rows).all()
    m = re.search(rf'^{label} pairs (\d+)\.0 peak mm (\S+)', log, re.M)
    return dict(pairs=int(m[1]), peak_proxy_mm=float(m[2]),
                frames=int((rows[:, 0] > 0).sum()), visible_frames=int((rows[:, 2] > 0).sum()),
                visible_cm2_frames=float(rows[:, 2].sum()), visible_peak=int(rows[:, 2].argmax()+1))


if not __debug__:
    raise RuntimeError("assertions required")
release = np.load(work / 'd2/Release.npy', mmap_mode='r')
assert release.shape == (575, 79313, 3)
assert all(np.isfinite(frame).all() for frame in release)
cams = np.load(work / 'd2/Release-native.npz')['cams']
assert len(cams) == 575 and np.isfinite(cams).all()
native = read(qc / 'native.json')
assert native['surface']['inversions'] == 0 and native['NC_max'] == 0
assert native['world_max_mm'] < .01 and native['camera_max'] < 1e-5
for label in ('A', 'D', 'Release'):
    pairs = np.load(qc / f'pairs-{label}.npz')['data']
    assert len(pairs) == 575 and np.isfinite(pairs).all()
parts = sorted((out/'D2-Parts').glob('D2-Scene.zip.0*'))
bundle = out / 'D2-Scene.zip'
joined = hashlib.sha256()
for i, path in enumerate(parts, 1):
    assert path.name == f'{bundle.name}.{i:03}' and 0 < path.stat().st_size <= 28*1024**2
    joined.update(path.read_bytes())
assert joined.hexdigest() == sha(bundle)
with ZipFile(bundle) as z:
    lines = z.read('SHA256SUMS.txt').decode().splitlines()
    hashes = {line[66:]: line[:64] for line in lines}
    assert len(lines) == len(hashes) == len(z.infolist())-1
    assert set(hashes) == set(z.namelist()) - {'SHA256SUMS.txt'}
    for path, digest in hashes.items():
        assert sha(work/'d2/extracted'/path) == digest
    assert hashes['Scene.blend'] == sha(work/'d2/Scene.blend')
    assert hashes['waw 2.wav'] == sha(Path(os.environ['S'])/'waw 2.wav')
video = read(qc/'videos.json')
assert set(video) == {'01-Visible.mp4', '02-Hidden.mp4'}
for name, v in video.items():
    assert v['decoded'] == 575 and v['dimensions'] == [360, 640]
    assert len(v['audio_lags']) == 7 and all(lag == 0 and corr > .97 for _,lag,corr in v['audio_lags'])
    v.update(record(out/name))
results = dict(
    scene_sha256=hashes['Scene.blend'], wav_sha256=hashes['waw 2.wav'],
    bundle=record(bundle), internal_files=len(hashes), parts={p.name:record(p) for p in parts},
    frames=len(release), videos=video, native=native, reopen=read(qc/'reopen.json'),
    locked_fields=list(read(qc/'locks.json')), CU2=read(qc/'camera.json')['CU2']['CU'],
    c2_camera_error=read(work/'c1/qc/pose.json')['max_camera_CUB'],
    fabric_reference_frames=read(work/'fabric/reference.json')['matched'],
    hair_compression_rms_mm=read(work/'hair/qc/E.json')['rms_compression_mm'],
    arm_before=arm('A', (work/'h1vis.log').read_text()),
    arm_release=arm('Release', (work/'qc.log').read_text()),
    intermediates={p:sha(work/p) for p in ['base/out/Scene.blend','hair/out/Scene.blend',
        'fabric/out/Scene.blend','c/Scene.blend','c1/src/C2.blend','d1/Master.blend']})
(work/'results.json').write_text(json.dumps(results, indent=2, allow_nan=False)+'\n')
print('Verified', results['internal_files'], 'files and', len(parts), 'parts')
