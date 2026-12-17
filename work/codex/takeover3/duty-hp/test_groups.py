from copy import deepcopy
import unittest

from check_references import DATA, PROFILE, SPAWNS, read
import fit_groups as fit
import duty_hp_cohorts as hp
import check_duty_strength as strength


class TestGroups(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = fit.TARGET.read_bytes()
        cls.profile = read(PROFILE)

    def area(self, t):
        a = hp.read_area(self.raw,t)
        c = read(DATA/'duties'/f"cfc-{a['cfc']}.json")
        doc = read(SPAWNS/f'{t}.json')
        return a,c,doc

    def test_published_equals_reviewed(self):
        proposed, counts = fit.compile_table()
        self.assertEqual(fit.render(proposed),self.raw.decode().replace('\r\n','\n'))
        self.assertEqual(counts, {'layout-peer':2,'encounter':20,'consensus':61,'mapped':87,'blend':111})
        self.assertEqual(sum(len(a['groups']) for a in proposed['zones']),49)
        self.assertIsNone(hp.read_area(self.raw,1047))
        self.assertIsNotNone(hp.read_area(self.raw.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'),1043))
        with self.assertRaises(ValueError):
            hp.read_area(self.raw.replace(b'66977',b'66978'),1043)

    def test_source_counts_and_isolation(self):
        base, trial = (strength.compare(True,e,True) for e in (False,True))
        self.assertFalse(trial['options']['issues'])
        self.assertEqual(base['summary']['sources']['cohort'],0)
        self.assertEqual(trial['summary']['sources']['cohort'],281)
        self.assertEqual(trial['summary']['covered'],607)
        self.assertEqual(trial['summary']['fallback'],223)
        self.assertEqual(trial['summary']['unmatched'],0)
        released = {1036:2,1037:9,1039:41,1040:29,1041:25,1042:31,1043:79,1044:63,1048:2}
        for key,zone in trial['zones'].items():
            self.assertEqual(zone['sources']['cohort'],released.get(zone['territory'],0))
            for kind in ('reference','layout','observed-rank'):
                self.assertEqual(zone['sources'][kind],base['zones'][key]['sources'][kind])

    def test_consensus_is_not_a_vote_per_position(self):
        donors = self.profile['rows']
        self.assertEqual(fit.consensus(donors,1039,24),(1340,[154,155,438,441]))
        self.assertEqual(fit.consensus(donors,1040,28),(2420,[431,433,434,625]))
        self.assertIsNone(fit.consensus(donors*4,1039,24,target=154))
        self.assertIsNone(fit.consensus(donors,1041,32))
        self.assertIsNone(fit.consensus(donors,1039,17))
        self.assertIsNone(fit.consensus(donors,1039,24,target=151,minimum=5))
        r = next(x for x in donors if x['base']==1359 and x['territory']==1039)
        self.assertIsNone(fit.consensus([*donors,dict(r,hp=1339)],1039,24))
        for marker in ({'estimated':True},{'phase':2},{'role':'add'}):
            self.assertEqual(fit.consensus([*donors,dict(r,hp=1339,**marker)],1039,24)[0],1340)

    def test_ordinary_add_and_helper(self):
        three = hp.parse(*self.area(1037))
        self.assertEqual({i for i,(k,v,m) in three.items() if v==172},{1334975,1334976,2029118})
        self.assertEqual(sum(v==980 for k,v,m in three.values()),6)
        castrum = hp.parse(*self.area(1043))
        self.assertEqual(castrum[4248226],((1882,557,50),66977,'cohort'))
        room = hp.parse(*self.area(1044))
        self.assertNotIn(4329522,room)
        self.assertNotIn(4305689,room)
        self.assertEqual(room[4326208][1],1812)
        self.assertEqual(sum(v==8077 for _,v,_ in room.values()),10)
        self.assertEqual(sum(v==12116 for _,v,_ in room.values()),28)
        self.assertNotIn(4249676,castrum)

    def test_two_bodies_share_background_and_layout_ids(self):
        area,catalog,doc = self.area(1048)
        self.assertEqual(hp.parse(area,catalog,doc),{
            4305689: ((1974,2137,50),262421,'cohort'),4305719: ((1975,2137,50),244634,'cohort')})
        for flag in ('body','floor','incomplete','duplicate','other_area'):
            a,c = deepcopy(area),deepcopy(catalog)
            if flag=='body':
                a['groups'][0]['body'] = 14592
            elif flag=='floor':
                next(x for x in c['observedOnlyNames'] if x['bnpcBase']==14587)['centroid'][1] += 4
            elif flag=='incomplete':
                a['groups'].pop()
            elif flag=='duplicate':
                a['groups'][1]['instances'][0] = 4305689
            else:
                c=read(DATA/'duties/cfc-16.json')
            with self.subTest(flag=flag),self.assertRaises(ValueError):
                hp.parse(a,c,doc)

    def test_local_evidence_changes(self):
        a,c,doc = self.area(1043)
        first = a['groups'][0]
        for changes in (dict(level=51),dict(hp=True),dict(body=9020),dict(layers=['other']),
                        dict(instances=first['instances']*2),dict(role='phase'),dict(method='typo')):
            altered = deepcopy(a)
            altered['groups'][0].update(changes)
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                hp.parse(altered,c,doc)
        bad = deepcopy(c)
        bad['duty']['totalPlayers'] = 8
        with self.assertRaises(ValueError):
            hp.parse(a,bad,doc)
        src = next(g for g in c['monsterGroups'] if g['groupKey']=='1043.ambient.557.1882')
        src['placement']['level'] = [49,50]
        with self.assertRaises(ValueError):
            hp.parse(a,c,doc)

    def test_reject_whole_layer_not_direct_references(self):
        conflict = dict(territory=1039,instance=1513707)
        bad = dict(self.profile,heldRows=self.profile['heldRows']+[conflict])
        with self.assertRaisesRegex(ValueError,'held HP'):
            strength.candidates(bad,1039,True)
        failures = []
        combined = strength.candidates(bad,1039,True,historical=True,warnings=failures)
        self.assertEqual(len(failures),1)
        self.assertEqual(combined[3446839][2],'historical')
        self.assertEqual(combined[3641660][1:],(1340,'reference'))
        self.assertFalse(any(x[2]=='cohort' for x in combined.values()))
        self.assertIn(1334975,strength.candidates(bad,1037,True))
        with self.assertRaisesRegex(ValueError,'competing'):
            hp.apply(self.profile,SPAWNS,1039,{1513707: ((1353,151,24),1340,'reference')})


if __name__ == '__main__':
    unittest.main()
