import unittest
from compare_lostcities_control_world import select_chunks, compare

def row(x,z,status='matches_observed_after',saved='minecraft:stone'):
    return {'position':[x,-1,z],'status':status,'transitions':[['minecraft:dirt','minecraft:stone']],'savedBlock':saved}

def loader(block):
    return lambda x,z: ({'xPos':x,'zPos':z,'Status':'minecraft:full','sections':[{'Y':-1,'block_states':{'palette':[{'Name':block}]}}]},None)

class ControlTests(unittest.TestCase):
    def test_select_discrepancies_first_and_bound(self):
        r={'outcomes':[row(0,0),row(-1,-1,'different_saved_block','minecraft:air'),row(32,0,'chunk_not_full')]}
        self.assertEqual(select_chunks(r,1),[(-1,-1)])
        self.assertEqual(select_chunks(r,4),[(-1,-1),(0,0)])
    def test_control_before_treatment_after(self):
        r=compare({'outcomes':[row(-1,-1)]},{(-1,-1)},loader('minecraft:dirt'))
        self.assertEqual(r['counts'],{'control_before_treatment_after':1})
        self.assertFalse(r['placementAuthorized'])
        self.assertFalse(r['independentBlockDeltaVerified'])
    def test_same_final_and_different_control(self):
        r={'outcomes':[row(0,0)]}
        self.assertEqual(compare(r,{(0,0)},loader('minecraft:stone'))['counts'],{'same_final_block':1})
        self.assertEqual(compare(r,{(0,0)},loader('minecraft:grass_block'))['counts'],{'different_control_treatment_after':1})
    def test_missing_is_not_empty(self):
        r=compare({'outcomes':[row(0,0)]},{(0,0)},lambda x,z:(None,'missing'))
        self.assertEqual(r['counts'],{'control_unavailable':1})
        self.assertEqual(r['comparablePositions'],0)
    def test_unresolved_final_difference(self):
        r=compare({'outcomes':[row(0,0,'different_saved_block','minecraft:air')]},{(0,0)},loader('minecraft:dirt'))
        self.assertEqual(r['counts'],{'different_final_unresolved':1})
if __name__=='__main__':
    unittest.main()
