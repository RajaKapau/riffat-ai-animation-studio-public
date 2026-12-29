from pathlib import Path
import tempfile
import unittest
import wave
from timeline import inspect_audio, sample_frames


class TimelineTest(unittest.TestCase):
    def test_range(self):
        frames = sample_frames(1, 575, 24)
        self.assertEqual((frames[0], frames[-1], len(set(frames))), (1, 575, 24))
        self.assertEqual(frames, sorted(frames))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            sample_frames(1, 4, 5)

    def test_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.wav"
            with wave.open(str(path), "wb") as stream:
                stream.setparams((1, 2, 48000, 0, "NONE", ""))
                stream.writeframes(bytes(2 * 47500))
            self.assertEqual(inspect_audio(path, 1, 30, 30)["pad_samples"], 500)


if __name__ == "__main__":
    unittest.main()
