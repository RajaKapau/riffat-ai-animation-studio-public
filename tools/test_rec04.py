import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from rec04 import digest, expected, files, intake


class IntakeTest(unittest.TestCase):
    def test_historical(self):
        for kind in ('motion', 'bars', 'model', 'r53', 'r4'):
            self.assertRegex(expected(kind), '^[0-9a-f]{64}$')

    def test_parts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            parts = [root / '001', root / '002']
            parts[0].write_bytes(b'one')
            parts[1].write_bytes(b'two')
            store = root / 'store'
            with patch('rec04.expected', return_value=digest(b'onetwo')):
                with self.assertRaisesRegex(ValueError, 'order'):
                    intake('model', parts[::-1], store)
                self.assertFalse((store / 'sources/model').exists())
                a = intake('model', parts, store)
                self.assertEqual(a, intake('model', parts, store))
                file = store / 'sources/model/direct.7z'
                file.write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError, 'stored copy'):
                    intake('model', parts, store)
                self.assertEqual(file.read_bytes(), b'changed')

    def test_paths(self):
        for name in ('../file', 'dir/../file', '/etc/file', 'a\\b'):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, 'w') as z:
                z.writestr(name, b'x')
            with zipfile.ZipFile(buf) as z, self.assertRaises(ValueError):
                files(z)
