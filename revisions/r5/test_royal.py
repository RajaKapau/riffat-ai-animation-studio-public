"""No assets, GPU or Blender required. Exercise the packaged controller policies."""
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from celebration import PHASES, digit_tracks
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE/'scripts'),str(HERE.parent/'bentham/r61/scripts')]
from sequence import accept, encode, missing, png, sha, verify_video
from performance import pin_backend
from production import choose


class Royal(unittest.TestCase):
    def test_lock(self):
        cfg = json.loads((HERE/'gratia.json').read_text())
        locked = json.loads((HERE.parent/'r4/gratia.json').read_text())
        for key in ('body_size','vertical_bounce','elastic_controls','elastic_flexibility','motion',
                    'camera','cloth_dynamics','hair_dynamics','rabbit_ear_dynamics','accessory_dynamics',
                    'thigh_dynamics','facial_expression','end_pose','calibration'):
            self.assertEqual(cfg[key],locked[key])
        self.assertEqual(cfg['typography']['font']['weight'],700)
        self.assertEqual([f for _,a,b in PHASES for f in range(a,b+1)],list(range(240)))
        self.assertEqual([a for _,a,_ in PHASES],[0,141,157,184,202])

    def test_digit_binding(self):
        bone = np.repeat([1,2,3],2)
        points = np.zeros((240,6,3))
        points[:,4:,0] = np.arange(240)[:,None]*.01125
        tracks = digit_tracks(points,bone)
        np.testing.assert_allclose(tracks[3][:,0]-tracks[3][0,0],np.arange(240))
        points[202,4,2] = .07
        with self.assertRaises(ValueError):
            digit_tracks(points,bone)

    def test_resume(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            pin_backend(folder,'version1','OPTIX')
            for k in (0,2):
                path = folder/'temp.png'
                Image.linear_gradient('L').resize((54,96)).convert('RGB').save(path)
                accept(path,folder/f'{k:04}.png',(54,96),'version1')
            self.assertEqual(missing(folder,'version1',(54,96),3),[1])
            (folder/'0000.png').write_bytes(b'partial')
            self.assertEqual(missing(folder,'version1',(54,96),3),[0,1])
            self.assertFalse(png(folder/'0002.png',(1080,1920)))
            with self.assertRaises(RuntimeError):
                pin_backend(folder,'version1','CUDA')
            with self.assertRaises(RuntimeError):
                missing(folder,'version2',(54,96),3)

    def test_smoke_fallback(self):
        fake = NS(context=NS(preferences=NS(addons={'cycles':NS(preferences=None)})))
        with patch('production.select_gpu',side_effect=[('OPTIX','mock'),('CUDA','mock')]), \
             patch('production.smoke',side_effect=[RuntimeError('mock'),None]):
            self.assertEqual(choose(fake,NS(cycles=None),['OPTIX','CUDA'])[0],'CUDA')

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg needed')
    def test_silent(self):
        cfg = json.loads((HERE/'Render-Profiles.json').read_text())
        with TemporaryDirectory() as temp:
            folder = Path(temp)/'frames'
            folder.mkdir()
            for k in range(6):
                path = folder/'temp.png'
                Image.linear_gradient('L').resize((54,96)).convert('RGB').save(path)
                accept(path,folder/f'{k:04}.png',(54,96),'test')
            out = encode(folder,'test',(54,96),6,30,cfg['encode'])
            self.assertEqual(out.with_suffix('.mp4.sha256').read_text().split(),[sha(out),'Final.mp4'])
            with self.assertRaises(ValueError):
                verify_video(out,(54,96),7,30)

    def test_terminal_relief(self):
        from celebration import glove_clearance
        original = np.array([[0,10,2],[1,30,3],[4,45,7],[6,60,7],[6,72,7]],dtype='f')
        class Points:
            def __len__(self):
                return len(original)

            def foreach_get(self,attr,target):
                target[:] = original.ravel()

            def foreach_set(self,attr,value):
                self.corrected = value.reshape(-1,3)
        mesh = NS(vertices=Points(),update=lambda:None)
        glove_clearance(mesh)
        actual = mesh.vertices.corrected
        np.testing.assert_array_equal(actual[:,1],[10,30,43,56,68])
        np.testing.assert_array_equal(actual[:,[0,2]],original[:,[0,2]])
