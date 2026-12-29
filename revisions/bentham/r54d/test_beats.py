"""Synthetic clock check and Bentham-specific regression checks, no WAV required."""
import json
import unittest
from pathlib import Path

import numpy as np
from beat_audit import pulses


class PulseTests(unittest.TestCase):
    def test_half_frame_pulse(self):
        frames = np.arange(1, 540, .125)
        strength = np.zeros(len(frames))
        strength[44::120] = 1
        grid, _, bpm, _ = pulses(frames, strength, 30)
        self.assertAlmostEqual(bpm, 120)
        self.assertAlmostEqual(grid[0], 6.5)

    def test_contract(self):
        folder = Path(__file__).resolve().parent
        path = folder / 'profiles' / 'beats.json'
        profile = json.loads((path if path.exists() else folder / 'beats.json').read_text())
        self.assertEqual(profile['source_samples'] + profile['pad_samples'], 920000)
        self.assertAlmostEqual(profile['frames']/profile['fps'], 920000/profile['sample_rate'])
        self.assertEqual([item['cut'] for item in profile['cuts']], [73,194,332,450])
        self.assertEqual(profile['transition_peaks'], [77,194,334,453])
        for item in profile['cuts']:
            self.assertLessEqual(abs(item['attack'] - item['accent']), .5)
        self.assertEqual(len(profile['beats']), 37)
        self.assertTrue(np.all(np.diff(profile['beats']) > 0))


if __name__ == '__main__':
    unittest.main()
