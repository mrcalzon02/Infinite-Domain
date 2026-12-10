"""Fixture-only preflight tests; no Minecraft install or real mods mutation."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import build_lostcities_diagnostic as diagnostic

class DiagnosticBuildTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.libraries = self.root / 'libraries'
        self.libraries.mkdir()
        self.jar = self.root / 'lostcities.jar'
        self.jar.write_bytes(b'fixture')
        self.output = self.root / 'out'
        self.pin = hashlib.sha256(b'fixture').hexdigest()

    def test_reject_wrong_hash_before_output(self):
        with self.assertRaisesRegex(ValueError, 'SHA256'):
            diagnostic.build(self.libraries,self.jar,self.output)
        self.assertFalse(self.output.exists())

    def test_reject_mods_directories(self):
        for p in (diagnostic.ROOT/'mods',self.root/'mods',self.root/'Mods'/'subdir'):
            with self.subTest(p=p):
                with self.assertRaisesRegex(ValueError, 'mods directory'):
                    diagnostic.build(self.libraries,self.jar,p)

    def test_reject_missing_pinned_libraries(self):
        with patch.object(diagnostic,'PIN',self.pin):
            with self.assertRaisesRegex(ValueError, 'found 0/0'):
                diagnostic.build(self.libraries,self.jar,self.output)
        self.assertFalse(self.output.exists())

    def test_reject_existing_artifact_and_receipt(self):
        for name in (diagnostic.OUTPUT_NAME,'diagnostic-build-receipt.json'):
            (self.libraries/'neoforge-21.1.248-universal.jar').touch()
            (self.libraries/'server-1.21.1-20240808.144430-srg.jar').touch()
            self.output.mkdir(exist_ok=True)
            p=self.output/name
            p.write_bytes(b'preserve')
            with patch.object(diagnostic,'PIN',self.pin):
                with self.assertRaisesRegex(ValueError, 'not overwritten'):
                    diagnostic.build(self.libraries,self.jar,self.output)
            self.assertEqual(p.read_bytes(),b'preserve')
            p.unlink()

    def test_reject_ambiguous_minecraft_classpath(self):
        for n in ('neoforge-21.1.248-universal.jar','server-1.21.1-20240808.144430-srg.jar','client-1.21.1-20240808.144430-srg.jar'):
            (self.libraries/n).touch()
        with patch.object(diagnostic,'PIN',self.pin):
            with self.assertRaisesRegex(ValueError, 'found 1/2'):
                diagnostic.build(self.libraries,self.jar,self.output)
        self.assertFalse(self.output.exists())

if __name__=='__main__':
    unittest.main()
