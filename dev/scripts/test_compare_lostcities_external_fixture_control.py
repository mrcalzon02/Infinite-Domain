import unittest
from compare_lostcities_external_fixture_control import compare,select
from create_lostcities_external_fixture import MARKER
B=[0,64,0,4,66,4]
def row(status='partial',start=(0,0)):
    return {'start':list(start),'status':status,'bounds':B}
def control(bounds=B):
    return {(0,0):{'bounds':bounds,'decisions':{'UNKNOWN'},'targets':{(0,0)}}}
def loader(x,z):
    return {'xPos':x,'zPos':z,'Status':'minecraft:full','sections':[{'Y':4,'block_states':{'palette':[{'Name':MARKER}]}}]},None
class ControlTests(unittest.TestCase):
    def test_control_intact(self):
        r=compare([row()],control(),[],loader)
        self.assertTrue(r['fixtureControlEvidencePassed'])
        self.assertEqual(r['counts']['control_intact_treatment_damaged'],1)
        self.assertFalse(r['placementAuthorized'])
    def test_identical_intact(self):
        r=compare([row('intact')],control(),[],loader)
        self.assertEqual(r['counts']['both_intact'],1)
    def test_exclude_unmatched(self):
        for c in ({},control([1,64,0,5,66,4])):
            self.assertFalse(compare([row()],c,[],loader)['fixtureControlEvidencePassed'])
        self.assertFalse(compare([row()],control(),[],lambda x,z:(None,'missing'))['fixtureControlEvidencePassed'])
    def test_selection(self):
        self.assertEqual(select({'rows':[row('intact'),row('incomplete'),row('absent',(1,0))]},1)[0]['status'],'absent')
if __name__=='__main__':unittest.main()
