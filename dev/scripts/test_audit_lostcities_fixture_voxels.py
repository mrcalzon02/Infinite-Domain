import base64
import unittest
import zlib
from audit_lostcities_fixture_voxels import compare,parse
def lines(x=-1,z=-1,bits=1,y=0,cells=4096,n=None):
    count=bits.bit_count() if n is None else n
    data=base64.b64encode(zlib.compress(bits.to_bytes((bits.bit_length()+7)//8,'little'))).decode()
    return [f'ID_NATIVE_SECTION_DELTA origin={x},{z} minBuildY={y} cells={cells} changed={count} covered={count} unobserved=0',
            f'ID_NATIVE_VOXEL_MASK origin={x},{z} minBuildY={y} cells={cells} changed={count} removedMarkers=0 createdMarkers=0 encoding=zlib-bitset-le data={data}']
def fixture(bounds=(-16,0,-16,-12,2,-12)):
    return {'rows':[{'start':[-1,-1],'bounds':bounds,'status':'intact','decisions':['CONFLICT']}]}
class VoxelTests(unittest.TestCase):
    def test_negative_coords_exact_overlap(self):
        r=compare(lines(bits=(1<<0)|(1<<255)),fixture())
        self.assertTrue(r['voxelEvidencePassed'])
        self.assertEqual(r['counts']['intersected'],1)
        self.assertEqual(r['counts']['measuredNoNetChange'],74)
        self.assertFalse(r['placementAuthorized'])
    def test_broad_false_positive(self):
        r=compare(lines(bits=1<<255),fixture())
        self.assertEqual(r['counts']['broadConflictNoMeasuredIntersection'],1)
    def test_missing_and_mismatch(self):
        self.assertFalse(compare(lines(),fixture((0,0,0,4,2,4)))['voxelEvidencePassed'])
        self.assertFalse(compare(lines(n=2),fixture())['voxelEvidencePassed'])
        self.assertFalse(compare(lines()[:1],fixture())['voxelEvidencePassed'])
    def test_cross_chunk_partial(self):
        r=compare(lines(),fixture((-2,0,-2,2,2,2)))
        self.assertEqual(r['counts']['unmeasured'],63)
        self.assertFalse(r['voxelEvidencePassed'])
    def test_reject_oversized_and_duplicate(self):
        self.assertTrue(parse(lines(bits=1<<4096))[1])
        self.assertTrue(parse(lines()+lines())[1])
if __name__=='__main__':unittest.main()
