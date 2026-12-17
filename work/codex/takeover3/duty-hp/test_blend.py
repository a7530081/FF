import unittest

import blend
import fit_groups
from check_references import PROFILE, read
import check_duty_strength as strength


class BlendedPlacementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = blend.estimate_hp.load()[0]
        cls.anchors = (66977,77022,62291)
        cls.ref = read(PROFILE)
        cls.table, _ = fit_groups.compile_table()

    def test_half_step_and_fresh_targets(self):
        self.assertEqual(blend.rounded(1750,500),2000)
        expected = {4302710:108500,4305469:75000,4305650:94000}
        self.assertEqual(blend.level50(self.raw,self.anchors),expected)
        actual = {i:g['hp'] for z in self.table['zones'] for g in z['groups']
                  for i in g['instances'] if i in expected}
        self.assertEqual(actual,expected)
        # Perturb CFC 15 and ensure CFC 16's final does not inherit an inferred Nero.
        moved = blend.level50(self.raw,(66977,69000,62291))
        self.assertNotEqual(moved[4305469],expected[4305469])
        self.assertEqual(moved[4305650],expected[4305650])
        for invalid in ((0,1,2),(True,77022,62291),(66977,62291)):
            with self.assertRaises(ValueError):
                blend.level50(self.raw,invalid)

    def test_roles_and_exclusions(self):
        for z in self.table['zones']:
            t = z['territory']
            off = strength.candidates(self.ref,t,False)
            on = strength.candidates(self.ref,t,True)
            for g in z['groups']:
                if g['method']!='blend':
                    continue
                for site in g['instances']:
                    self.assertNotIn(site,off)
                    self.assertEqual(on[site],((g['base'],g['name'],g['level']),g['hp'],'cohort'))
                if g['role']=='normal':
                    self.assertFalse(any('boss' in s.lower() for s in g['layers']))
        room = strength.candidates(self.ref,1044,True)
        self.assertEqual(room[4326208][1],1812)
        for alternate in (4329501,4312515,4305689,4305719,4329522):
            self.assertNotIn(alternate,room)
        self.assertNotIn(4249676,strength.candidates(self.ref,1043,True))
        self.assertNotIn(3992795,strength.candidates(self.ref,1041,True))
        self.assertNotIn(2790250,strength.candidates(self.ref,1038,True))

    def test_stone_vigil_excludes_alternate(self):
        on = strength.candidates(self.ref,1042,True)
        self.assertEqual(sum(row[1]==3550 for row in on.values()),31)
        self.assertNotIn(4270034,on)
        self.assertEqual(on[4001014][1],47684)


if __name__ == '__main__':
    unittest.main()
