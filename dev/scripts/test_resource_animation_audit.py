import json
import struct
import unittest
from audit_resource_animations import inspect_metadata, audit, REPAIRED


def png(w, h):
    return b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + struct.pack(">II", w, h)


class AnimationAuditTests(unittest.TestCase):
    def inspect(self, frames, w=32, h=64, **kwargs):
        return inspect_metadata(json.dumps({"animation": {"frames": frames, **kwargs}}), png(w, h))

    def test_invalid_index_and_valid_timing_object(self):
        result = self.inspect([0, {"index": 1, "time": 25}, 2])
        self.assertEqual(result["capacity"], 2)
        self.assertEqual(result["invalid"], [{"position": 2, "index": 2}])

    def test_explicit_rectangular_frames(self):
        self.assertEqual(self.inspect([3], w=64, h=32, width=16, height=32)["capacity"], 4)
        self.assertEqual(self.inspect([1], w=64, h=32, width=32)["invalid"], [])

    def test_malformed_frames(self):
        with self.assertRaises(ValueError):
            self.inspect([0], width=30)
        self.assertEqual(len(self.inspect([True, -1, {"time": 2}])["invalid"]), 3)

    def test_missing_targets_and_nonblocking_other_diagnostics(self):
        other = "assets/example/textures/block/other.png.mcmeta"
        names = set(REPAIRED) | {other}
        result = audit(names, lambda n: json.dumps({"animation": {"frames": [2 if n == other else 0]}}),
                       lambda n: png(16, 16), full=True)
        self.assertEqual(len(result["target_failures"]), 0)
        self.assertEqual(len(result["other_diagnostics"]), 1)
        result = audit([], lambda n: None, lambda n: None)
        self.assertEqual(len(result["target_failures"]), 13)


if __name__ == "__main__":
    unittest.main()
