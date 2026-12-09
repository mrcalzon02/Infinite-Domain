import tempfile
import unittest
from pathlib import Path
import zipfile
from compile_native_reference_survey import TARGETS, compile_probe, digest


class CompilePreflightTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / 'NativeReferenceSurvey.java'
        self.source.write_text('package infinitedomain.lostcitiescompat; public class NativeReferenceSurvey { INVALID }')
        self.minecraft = self.jar('minecraft.jar', TARGETS)

    def jar(self, name, entries):
        path = self.root / name
        with zipfile.ZipFile(path, 'w') as archive:
            for entry in entries:
                archive.writestr(entry, b'not a real class')
        return path

    def denied(self, result, message):
        self.assertFalse(result['compilePassed'])
        self.assertFalse(result['runtimeVerified'])
        self.assertFalse(result['placementAuthorized'])
        self.assertIn(message, result['error'])

    def test_missing_jar(self):
        self.denied(compile_probe(self.source, self.root/'missing.jar', []), 'missing.jar')

    def test_duplicate_path(self):
        self.denied(compile_probe(self.source, self.minecraft, [self.minecraft]), 'duplicate classpath')

    def test_missing_classes(self):
        self.denied(compile_probe(self.source, self.jar('empty.jar', []), []), 'missing native survey target classes')

    def test_shadowing(self):
        self.denied(compile_probe(self.source, self.minecraft, [self.jar('shadow.jar', TARGETS[:1])]), 'shadows Minecraft')

    def test_wrong_hash(self):
        self.denied(compile_probe(self.source, self.minecraft, [], expected_sha256='0'*64), 'SHA256 mismatch')

    def test_actual_compiler_failure(self):
        result = compile_probe(self.source, self.minecraft, [], expected_sha256=digest(self.minecraft))
        self.denied(result, 'compilation failed')
        self.assertNotEqual(result['compilerExit'], 0)
        self.assertEqual(result['classpath'][0]['sha256'], digest(self.minecraft))
        self.assertFalse((self.root/'classes').exists())


if __name__ == '__main__':
    unittest.main()
