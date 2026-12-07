"""Regression for a source repair not yet present in the packaged companion JAR."""
import io
import json
import unittest
import zipfile

from build_release import LOSTCITIES_MIXIN_CONFIG, verify_lostcities_compat


class LostCitiesReleaseGuardTest(unittest.TestCase):
    config = json.dumps({
        "package": "infinitedomain.lostcitiescompat.mixin",
        "mixins": ["SpawnerPlacementMixin"],
    }).encode()

    def jar(self, config=None, cls=True):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as archive:
            if config is not None:
                archive.writestr(LOSTCITIES_MIXIN_CONFIG, config)
            if cls:
                archive.writestr(
                    "infinitedomain/lostcitiescompat/mixin/SpawnerPlacementMixin.class",
                    b"fixture",
                )
        return buf.getvalue()

    def test_matching_jar(self):
        verify_lostcities_compat(self.jar(self.config), self.config)

    def test_old_config(self):
        with self.assertRaisesRegex(ValueError, "config differs"):
            verify_lostcities_compat(self.jar(b"{}"), self.config)

    def test_missing_config(self):
        with self.assertRaisesRegex(ValueError, "config differs"):
            verify_lostcities_compat(self.jar(), self.config)

    def test_missing_compiled_mixin(self):
        with self.assertRaisesRegex(ValueError, "missing compiled mixin"):
            verify_lostcities_compat(self.jar(self.config, False), self.config)


if __name__ == "__main__":
    unittest.main()
