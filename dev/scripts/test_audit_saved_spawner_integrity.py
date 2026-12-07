"""Synthetic 1.21.1 chunk/region regression fixtures; never touch a player world."""
import pathlib
import struct
import tempfile
import unittest
import zlib
from audit_saved_spawner_integrity import audit, block_at


def string(s):
    b=s.encode()
    return struct.pack(">H",len(b))+b


def field(kind,name,data):
    return bytes([kind])+string(name)+data


def compound(*fields):
    return b"".join(fields)+b"\x00"


def list_of(kind,*items):
    return bytes([kind])+struct.pack(">i",len(items))+b"".join(items)


def text(name,value):
    return field(8,name,string(value))


def integer(name,value):
    return field(3,name,struct.pack(">i",value))


def fixture(state="minecraft:spawner",spawn=True):
    palette=compound(text("Name",state))
    states=compound(field(9,"palette",list_of(10,palette)))
    section=compound(field(1,"Y",struct.pack(">b",-1)),field(10,"block_states",states))
    fields=[text("id","minecraft:mob_spawner"),integer("x",-1),integer("y",-1),integer("z",-1)]
    if spawn:
        fields.append(field(10,"SpawnData",compound(field(10,"entity",compound(text("id","minecraft:zombie"))))))
    root=compound(text("Status","minecraft:full"),field(9,"sections",list_of(10,section)),field(9,"block_entities",list_of(10,compound(*fields))))
    return bytes([10])+string("")+root


def region(path,raw):
    payload=zlib.compress(raw)
    packet=struct.pack(">I",len(payload)+1)+bytes([2])+payload
    sectors=(len(packet)+4095)//4096
    header=struct.pack(">I",(2<<8)|sectors)+bytes(4096-4)+bytes(4096)
    path.write_bytes(header+packet+bytes(sectors*4096-len(packet)))


class AuditTests(unittest.TestCase):
    def check(self,raw):
        with tempfile.TemporaryDirectory() as temp:
            path=pathlib.Path(temp)/"r.-1.-1.mca"
            region(path,raw)
            return audit([path])

    def test_valid(self):
        result=self.check(fixture())
        self.assertEqual(result["status"],"passed")
        self.assertEqual(result["counts"]["spawners_with_spawn_data"],1)

    def test_air(self):
        result=self.check(fixture("minecraft:air"))
        self.assertEqual(result["status"],"failed")
        self.assertEqual(result["counts"]["invalid_spawners"],1)

    def test_missing_spawn_data(self):
        self.assertEqual(self.check(fixture(spawn=False))["status"],"failed")

    def test_truncated(self):
        self.assertEqual(self.check(fixture()[:-3])["status"],"failed")

    def test_empty(self):
        self.assertEqual(audit([])["status"],"inconclusive")

    def test_packed_palette_negative_coordinates(self):
        data=[0]*256
        data[255]=1<<60
        chunk={"sections":[{"Y":-1,"block_states":{"palette":[{"Name":"minecraft:air"},{"Name":"minecraft:spawner"}],"data":data}}]}
        self.assertEqual(block_at(chunk,-1,-1,-1),"minecraft:spawner")
        self.assertEqual(block_at(chunk,-2,-1,-1),"minecraft:air")


if __name__=="__main__":
    unittest.main()
