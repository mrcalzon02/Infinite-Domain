"""Release packaging regression tests for repaired source trees and client mixins."""
import io
import json
import pathlib
import subprocess
import tempfile
import unittest
import zipfile
from unittest.mock import patch
import build_release as release


class ReleaseRepairTests(unittest.TestCase):
    def make_repo(self, root, bad=False):
        def git(*args):
            return subprocess.check_output(["git","-C",str(root),*args])
        git("init","-q")
        git("config","user.name","fixture")
        git("config","user.email","fixture@example.invalid")
        pack=root/"resourcepacks/LastDays"
        pack.mkdir(parents=True)
        for name in ("pack.mcmeta","LICENSE.txt","credits.txt"):
            (pack/name).write_text(name)
        asset=pack/"assets/minecraft/textures"
        asset.mkdir(parents=True)
        (asset/("bad name.png" if bad else "good_name.png")).write_bytes(b"original image bytes")
        git("add",".")
        git("commit","-qm","fixture")
        return git("rev-parse","HEAD").decode().strip()

    def test_committed_source_and_reproducibility(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            commit=self.make_repo(root)
            (root/"resourcepacks/LastDays/assets/minecraft/textures/good_name.png").write_bytes(b"uncommitted")
            with patch.object(release,"ROOT",root):
                a=release.build_tracked_resource_pack(commit,"resourcepacks/LastDays",root/"a.zip")
                b=release.build_tracked_resource_pack(commit,"resourcepacks/LastDays",root/"b.zip")
                self.assertEqual(a.read_bytes(),b.read_bytes())
                with zipfile.ZipFile(a) as z:
                    self.assertEqual(z.read("assets/minecraft/textures/good_name.png"),b"original image bytes")

    def test_invalid_path_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            commit=self.make_repo(root,bad=True)
            with patch.object(release,"ROOT",root), self.assertRaisesRegex(ValueError,"Invalid runtime resource path"):
                release.build_tracked_resource_pack(commit,"resourcepacks/LastDays",root/"bad.zip")

    def test_missing_client_mixin_rejected(self):
        cfg=json.dumps({"package":"fixture","mixins":["Common"],"client":["Client"]}).encode()
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:
            z.writestr(release.BOOT_COMPAT_MIXIN_CONFIG,cfg)
            z.writestr("fixture/Common.class",b"fixture")
        with self.assertRaisesRegex(ValueError,"missing compiled mixin fixture/Client.class"):
            release.verify_companion(buf.getvalue(),cfg,release.BOOT_COMPAT_JAR,release.BOOT_COMPAT_MIXIN_CONFIG)


if __name__=="__main__":
    unittest.main()
