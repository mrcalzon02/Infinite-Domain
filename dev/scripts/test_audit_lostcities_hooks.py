"""Synthetic Java 21 fixture regression; does not authorize native placement."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import warnings
import zipfile
from unittest.mock import patch

import audit_lostcities_hooks as hooks


class HookAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.root = Path(cls.tmp.name)
        sources = []
        for name, methods in hooks.TARGETS.items():
            package, simple = name.rsplit('.', 1)
            p = cls.root / (simple + '.java')
            body = ''.join(f'public static int {m}(int value) {{ return value; }}' for m in methods)
            body += 'public static String objectResult(int value) { return String.valueOf(value); } public static String[] arrayResult() { return new String[0]; }'
            p.write_text(f'package {package}; public class {simple} {{ {body} }}', encoding='utf-8')
            sources.append(str(p))
        cls.classes = cls.root / 'classes'
        subprocess.run(['javac', '--release', '21', '-d', str(cls.classes), *sources], check=True)
        cls.jar = cls.root / 'lostcities-fixture.jar'
        cls.pack(cls.jar)

    @classmethod
    def pack(cls, destination, omit=None):
        with zipfile.ZipFile(destination, 'w') as archive:
            for p in cls.classes.rglob('*.class'):
                if p.stem != omit:
                    archive.write(p, p.relative_to(cls.classes).as_posix())

    def test_complete_descriptors_and_hash(self):
        r = hooks.audit(self.jar)
        self.assertTrue(r['inspectionComplete'])
        self.assertFalse(r['placementAuthorized'])
        self.assertEqual(r['sha256'], hashlib.sha256(self.jar.read_bytes()).hexdigest())
        multi = next(t for t in r['targets'] if t['class'].endswith('.MultiChunk'))
        self.assertIn('(I)I', [s['descriptor'] for s in multi['signatures']])

    def test_object_and_array_return_descriptors(self):
        r = hooks.audit(self.jar)
        self.assertTrue(r['inspectionComplete'])
        for target in r['targets']:
            signatures = {s['declaration']: s['descriptor'] for s in target['signatures']}
            self.assertEqual(signatures['public static java.lang.String objectResult(int);'],
                             '(I)Ljava/lang/String;')
            self.assertEqual(signatures['public static java.lang.String[] arrayResult();'],
                             '()[Ljava/lang/String;')

    def test_exact_dependency_pin(self):
        sha1 = hashlib.sha1(self.jar.read_bytes()).hexdigest()
        report = hooks.audit(self.jar, expected_sha1=sha1.upper())
        self.assertTrue(report['inspectionComplete'])
        self.assertEqual(report['sha1'], sha1)
        self.assertEqual(report['expectedSha1'], sha1.upper())
        self.assertFalse(report['placementAuthorized'])

    def test_wrong_dependency_never_disassembles(self):
        with patch.object(hooks.subprocess, 'run') as run:
            with self.assertRaisesRegex(ValueError, 'SHA1 mismatch'):
                hooks.audit(self.jar, expected_sha1='0' * 40)
            run.assert_not_called()

    def test_cli_rejects_malformed_pin(self):
        p = subprocess.run([sys.executable, hooks.__file__, '--jar', str(self.jar),
                            '--expected-sha1', 'bad'], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertFalse(json.loads(p.stdout)['placementAuthorized'])

    def test_missing_class(self):
        jar = self.root / 'missing.jar'
        self.pack(jar, omit='MultiChunk')
        r = hooks.audit(jar)
        self.assertFalse(r['inspectionComplete'])
        self.assertEqual(r['targets'][0]['status'], 'missing_class')

    def test_duplicate_zip_entry(self):
        jar = self.root / 'duplicate.jar'
        shutil.copyfile(self.jar, jar)
        with warnings.catch_warnings(), zipfile.ZipFile(jar, 'a') as archive:
            warnings.simplefilter('ignore', UserWarning)
            entry = archive.namelist()[0]
            archive.writestr(entry, archive.read(entry))
        with self.assertRaisesRegex(ValueError, 'duplicate ZIP entries'):
            hooks.audit(jar)

    def test_changed_jar_rejected(self):
        jar = self.root / 'changed.jar'
        shutil.copyfile(self.jar, jar)
        original = hooks.subprocess.run
        def mutate(*args, **kwargs):
            result = original(*args, **kwargs)
            with zipfile.ZipFile(jar, 'a') as archive:
                if 'changed.txt' not in archive.namelist():
                    archive.writestr('changed.txt', 'changed')
            return result
        with patch.object(hooks.subprocess, 'run', side_effect=mutate):
            with self.assertRaisesRegex(ValueError, 'JAR changed during inspection'):
                hooks.audit(jar)

    def test_ambiguous_install(self):
        mods = self.root / 'mods'
        mods.mkdir()
        for n in ('lostcities-a.jar', 'lostcities-b.jar'):
            shutil.copyfile(self.jar, mods / n)
        p = subprocess.run([sys.executable, hooks.__file__, '--mods', str(mods)], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertFalse(json.loads(p.stdout)['placementAuthorized'])

    def test_missing_javap(self):
        p = subprocess.run([sys.executable, hooks.__file__, '--jar', str(self.jar), '--javap', str(self.root / 'missing-javap')], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertFalse(json.loads(p.stdout)['inspectionComplete'])

    def test_missing_jar(self):
        p = subprocess.run([sys.executable, hooks.__file__, '--jar', str(self.root / 'missing-file.jar')], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertFalse(json.loads(p.stdout)['inspectionComplete'])


if __name__ == '__main__':
    unittest.main()
