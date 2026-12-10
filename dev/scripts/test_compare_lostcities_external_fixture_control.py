import unittest
from compare_lostcities_external_fixture_control import compare,select,select_balanced,compare_orientation
from audit_lostcities_template_transforms import ROTATIONS, projected_bounds, transform
from create_lostcities_external_fixture import ASSET, marker_at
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

class PairedTests(unittest.TestCase):
    def fixtures(self):
        rows=[]
        orient=[]
        transforms=[]
        cells={}
        for i,r in enumerate(ROTATIONS):
            start=[i*4,0];origin=[i*64,64,0]
            bounds=projected_bounds((5,3,5),origin,r)
            rows.append({'start':start,'status':'intact','bounds':bounds})
            orient.append({'start':start,'status':'exact','rotation':r})
            transforms.append({'start':start,'origin':origin,'rotation':r,'bounds':bounds})
            for x in range(5):
                for y in range(3):
                    for z in range(5):
                        cells[transform((x,y,z),origin,r)]=marker_at((x,y,z))
        return {'rows':rows},{'orientationEvidencePassed':True,'rows':orient},{
            'asset':ASSET,'transformEvidencePassed':True,'rows':transforms},cells

    def test_balanced_budget(self):
        t,o,_,_=self.fixtures()
        self.assertEqual(len(select_balanced(t,o,4)),4)
        with self.assertRaises(ValueError):select_balanced(t,o,3)

    def test_all_paired_rotations(self):
        t,o,tr,cells=self.fixtures()
        r=compare_orientation(t['rows'],tr,o,tr,loader,lambda c,x,y,z:cells.get((x,y,z)))
        self.assertTrue(r['pairedOrientationEvidencePassed'])
        self.assertEqual(r['counts']['both_exact'],4)

    def test_different_transform(self):
        t,o,tr,cells=self.fixtures()
        import copy
        c=copy.deepcopy(tr);c['rows'][0]['origin']=[1,64,0]
        r=compare_orientation(t['rows'],tr,o,c,loader,lambda c,x,y,z:cells.get((x,y,z)))
        self.assertFalse(r['pairedOrientationEvidencePassed'])
        self.assertEqual(r['counts']['different_transform'],1)

    def test_missing_control_start(self):
        t,o,tr,cells=self.fixtures()
        c=dict(tr,rows=tr['rows'][1:])
        r=compare_orientation(t['rows'],tr,o,c,loader,lambda c,x,y,z:cells.get((x,y,z)))
        self.assertFalse(r['pairedOrientationEvidencePassed'])
        self.assertEqual(r['counts']['missing_control_transform'],1)

    def test_wrong_saved_marker(self):
        t,o,tr,cells=self.fixtures()
        cells[(0,64,0)]=MARKER
        r=compare_orientation(t['rows'],tr,o,tr,loader,lambda c,x,y,z:cells.get((x,y,z)))
        self.assertFalse(r['pairedOrientationEvidencePassed'])

if __name__=='__main__':unittest.main()
