import unittest
from audit_lostcities_planner_grid import audit
def grid(occupied=4,owners=1,verified='true'):
    return f'ID_NATIVE_PLANNER_GRID dim=minecraft:overworld origin=-8,0 side=8 occupied={occupied} owners={owners} verified={verified} issues=0'
def lot(local='1,2',size='2,2'):
    return f'ID_NATIVE_PLANNER_LOT dim=minecraft:overworld origin=-8,0 asset=lostcities:test local={local} size={size}'
class GridTests(unittest.TestCase):
    def test_negative_absolute_bounds(self):
        r=audit([grid(),lot()])
        self.assertTrue(r['nonemptyGridEvidence'])
        self.assertEqual(r['rows'][0]['lots'][0]['chunkBounds'],[-7,2,-6,3])
        self.assertFalse(r['placementAuthorized'])
    def test_empty_not_clearance(self):
        r=audit([grid(0,0)])
        self.assertTrue(r['gridEvidencePassed'])
        self.assertFalse(r['nonemptyGridEvidence'])
        self.assertFalse(r['placementAuthorized'])
    def test_reject_bad_counts_overlap_and_outside(self):
        for lines in ([grid(5),lot()],[grid(4,2),lot(),lot()],[grid(),lot('7,7')],[grid(4,1,'false'),lot()],[lot()],[grid(),grid(),lot()]):
            self.assertFalse(audit(lines)['gridEvidencePassed'])
if __name__=='__main__':unittest.main()
