#!/usr/bin/env python3
"""Regression tests for already-converted ruined NBT structure audits."""
import gzip
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import audit_ruined_functional_blocks as audit
from build_structure_qa_world import NbtList, Tag


class RuinedStructureAuditTests(unittest.TestCase):
    def check_fixture(self, source, has_nbt, apply=False):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "fixture.nbt"
            state = {}
            audit.set_state_tag(state, source, {"facing": "north"})
            block = {"state": Tag(3, 0)}
            if has_nbt:
                block["nbt"] = Tag(10, {"id": Tag(8, "minecraft:furnace")})
            document = Tag(10, {
                "palette": Tag(9, NbtList(10, [Tag(10, state)])),
                "blocks": Tag(9, NbtList(10, [Tag(10, block)])),
            })
            path.write_bytes(gzip.compress(audit.encode_root("", document), mtime=0))
            before = path.read_bytes()
            violations = []
            with patch.object(audit, "ROOT", root):
                result = audit.audit_nbt(path, apply, violations)
            after = path.read_bytes()
            _, decoded = audit.Reader(gzip.decompress(after)).root()
            return result, violations, before, after, decoded.value

    def test_already_ruined_with_nbt_is_reported(self):
        result, violations, before, after, _ = self.check_fixture("kubejs:ruined_furnace", True)
        self.assertIsNone(result)
        self.assertEqual(len(violations), 1)
        self.assertIn("retains block-entity NBT", violations[0]["reason"])
        self.assertEqual(before, after)

    def test_clean_ruined_structure_passes_without_mutation(self):
        result, violations, before, after, _ = self.check_fixture("kubejs:ruined_furnace", False)
        self.assertIsNone(result)
        self.assertEqual(violations, [])
        self.assertEqual(before, after)

    def test_vanilla_conversion_still_strips_nbt(self):
        result, violations, before, after, doc = self.check_fixture("minecraft:furnace", True, apply=True)
        self.assertEqual(violations, [])
        self.assertEqual(result["stripped_block_entity_payloads"], 1)
        self.assertNotEqual(before, after)
        self.assertEqual(doc["palette"].value.values[0].value["Name"].value, "kubejs:ruined_furnace")
        self.assertNotIn("nbt", doc["blocks"].value.values[0].value)


if __name__ == "__main__":
    unittest.main()
