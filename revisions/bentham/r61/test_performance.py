import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'scripts'))
from performance import Composer, pin_backend, select_gpu, thread_budget
from run import report
import media


class Policy(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def test_log(self):
        from performance import milestones
        lines = ["Fra:3 Mem:8M | Time:01:01.22 | Scene | Sample 0/2",
                 "Fra:3 Mem:9M | Time:01:02.22 | Scene | Sample 1/2",
                 "Time: 01:03.00 (Saving: 00:00.12)"]
        self.assertEqual(milestones(lines), {3: dict(sampling=61.22, save_duration=0.12)})

    def test_budget(self):
        quota = self.folder / 'quota'
        quota.write_text('100000 100000')
        self.assertEqual(thread_budget(0, quota), 1)
        with self.assertRaises(ValueError):
            thread_budget(2, quota)
        quota.write_text('max 100000')
        self.assertEqual(thread_budget(0, quota), len(os.sched_getaffinity(0)))

    def test_lock(self):
        pin_backend(self.folder, 'a', 'CUDA')
        pin_backend(self.folder, 'a', 'CUDA')
        for key, backend in [('a', 'OPTIX'), ('b', 'CUDA')]:
            with self.assertRaises(RuntimeError):
                pin_backend(self.folder, key, backend)

    def test_gpu(self):
        devices = [SimpleNamespace(id=i, type=t, name='test', use=True)
                   for i, t in enumerate(('CPU', 'CUDA'))]
        prefs = SimpleNamespace(devices=devices, refresh_devices=lambda: None,
                                get_devices_for_type=lambda backend: devices,
                                has_active_device=lambda: True)
        cycles = SimpleNamespace()
        with self.assertRaises(RuntimeError):
            select_gpu(prefs, cycles, ['OPTIX'])
        self.assertEqual(select_gpu(prefs, cycles, ['OPTIX', 'CUDA'])[0], 'CUDA')
        self.assertEqual([d.use for d in devices], [False, True])
        self.assertEqual(cycles.device, 'GPU')
        prefs.has_active_device = lambda: False
        with self.assertRaises(RuntimeError):
            select_gpu(prefs, cycles, ['CUDA'])

    def test_warm(self):
        events = [dict(event='ready', init_s=2), dict(event='start', time=2),
                  dict(event='frame', time=12, total_s=10), dict(event='start', time=12),
                  dict(event='frame', time=15, total_s=3)]
        self.assertEqual(report(events, [], 3600, 5)['estimated_cost'], 24)

    def test_stream(self):
        compare(self.folder, (54, 96), 2)


def compare(folder, size, frames):
    scripts = folder / 'scripts'
    scripts.mkdir()
    shutil.copy(ROOT / 'scripts/media.py', scripts)
    (folder / 'PRODUCTION_CONFIG.json').write_text(json.dumps(dict(background='.')))
    rng = np.random.default_rng(42)
    w, h = size
    plate = folder / 'plate.png'
    rgba = rng.integers(0, 65536, (h, w, 4), dtype=np.uint16)
    rgba[:2, 0, 3] = [0, 65535]
    assert media.cv.imwrite(str(plate), rgba)
    for i in range(frames):
        bg = np.full((960, 540, 3), 30 + i, 'u1')
        assert media.cv.imwrite(str(folder / f'{i:04}.webp'), bg)
    reference = []
    for reuse in (False, True):
        start = time.monotonic()
        client = Composer([sys.executable, scripts / 'media.py'], reuse)
        try:
            for i in range(frames):
                out = folder / f'{reuse}-{i}.png'
                stages = client.submit(plate, out, i, w, h, 'test')
                assert stages['png_receipt_s'] > 0 and media.good(out, 'test', size)
                if reuse:
                    assert media.sha(out) == reference[i]
                else:
                    reference.append(media.sha(out))
        finally:
            client.close()
        print(size, frames, 'reuse', reuse, 'seconds', time.monotonic() - start)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        compare(Path(tmp), (1080, 1920), 4)
