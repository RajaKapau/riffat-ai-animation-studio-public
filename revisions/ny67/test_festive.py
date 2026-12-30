"""Regression checks for the reusable celebration plate."""
import unittest

import numpy as np

from festive import Cues, Festive


class FestiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plate = Festive()

    def test_random_access(self):
        before = self.plate.frame(151)
        self.assertEqual(before.dtype, np.uint8)
        self.assertEqual(before.shape, (1920, 1080, 3))
        self.assertFalse(np.array_equal(before, self.plate.frame(239)))
        np.testing.assert_array_equal(before, self.plate.frame(151))

    def test_timeline(self):
        with self.assertRaises(ValueError):
            Cues(reaction=141)
        with self.assertRaises(ValueError):
            self.plate.frame(-1)

    def test_prop_contrast_and_celebration(self):
        delayed = Festive(cues=Cues(finale=228))
        pic = self.plate.frame(211)
        difference = pic != delayed.frame(211)
        self.assertGreater(difference[:700].sum(), 3000)
        # The central number band stays dark to carry a pale foreground.
        self.assertLess(pic[820:1350, 170:910].mean(), 90)
