import unittest

import hp_grid as grid
import pack_peers as peers


class PackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = peers.hp.load()[0]

    def test_normal(self):
        self.assertEqual(peers.scenario(self.rows,1041,32,1289,1043), (2258,[1287,1288],3,6))
        self.assertIsNone(peers.scenario(self.rows,1041,32,1295,1049))
        self.assertEqual(peers.scenario(self.rows,1041,32,1295,1049,1), (3360,[1294],1,9))
        self.assertIsNone(peers.scenario(self.rows,1041,32,1293,1047,1))
        for name, base in [(1672,1462),(1673,1463),(1674,1464)]:
            self.assertIsNone(peers.scenario(self.rows,1042,41,name,base))
            self.assertEqual(peers.scenario(self.rows,1042,41,name,base,1)[:2],(3542,[1675]))

    def test_mixed_or_repeated_name_is_not_two_votes(self):
        pool = ({(32,9):{30,50}, (32,8):{30}, (32,7):{30}, (32,5):{900}},
                {(32,9):{1}, (32,8):{1,2}, (32,7):{2}, (32,5):{2}})
        self.assertIsNone(peers.predict(32,5,{1,2},pool))
        self.assertEqual(peers.predict(32,5,{2},pool),(30,[7,8]))
        self.assertIsNone(peers.predict(32,8,{2},pool))
        self.assertIsNone(peers.predict(31,5,{2},pool))
        with self.assertRaises(ValueError):
            peers.predict(32,5,set(),pool)

    def test_validation(self):
        total, valid = peers.assess()
        self.assertEqual((total,len(valid)), (41,15))
        self.assertTrue(all(h == predicted and name not in donors and len(donors)>=2
                            for _,name,h,predicted,donors in valid))
        self.assertEqual({z for z,*_ in valid}, {1037,1038,1041})
        packs = peers.stage_packs(1036)
        names, data = peers.groups(self.rows,1036,packs)
        target = data[15,346]
        self.assertIsNone(peers.predict(15,346,target,(names,data)))
        # Silently dropping a multi-tier peer would turn an abstention into a wrong estimate.
        del names[15,1205]
        self.assertEqual(peers.predict(15,346,target,(names,data))[0],905)


class GridTests(unittest.TestCase):
    def test_grid(self):
        self.assertEqual(grid.percent(2589,62291),2406)
        self.assertEqual(grid.percent(2589,349333),13493)
        self.assertIsNone(grid.percent(2589,386308))
        self.assertIsNone(grid.percent(2008,47300))
        self.assertEqual(grid.nearest(2589,9548),9553)
        self.assertEqual(grid.nearest(2589,62291),62291)
        for value in (-1,0,True,1.5):
            with self.assertRaises(ValueError):
                grid.percent(value,100)
            with self.assertRaises(ValueError):
                grid.percent(100,value)
        with self.assertRaises(ValueError):
            grid.candidates((19055,19055,1673788))

    def test_controls_are_not_anchors(self):
        tests = grid.marks()
        self.assertEqual([r[:2] for r in tests.values()],
                         [(2589,1),(11068,4),(22392,9),(42687,6),(69200,11),(188300,16)])
        self.assertTrue(all(r[2]==r[3] for r in tests.values()))
        self.assertEqual(grid.contrast(2589), {2588:9,2589:32,2590:2})
        self.assertEqual(grid.local()[50,'mapped'],(2589,12,[]))
        self.assertEqual(grid.local()[44,'rows'],(2008,1,[47300]))


if __name__ == '__main__':
    unittest.main()
