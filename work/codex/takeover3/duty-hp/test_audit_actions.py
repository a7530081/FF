"""Offline regression tests for the ARR snapshot and ambiguous bindings."""
import unittest

from audit_actions import audit, report


class AuditTests(unittest.TestCase):
    def test_snapshot(self):
        r = report()
        self.assertEqual(r['counts']['duties'], 23)
        self.assertEqual(r['counts']['castRange'], 150)
        self.assertEqual([(d['cfc'], d['staticMatch']) for d in r['duties'] if d['staticMatch']],
                         [(4, [351, 556])])

    def test_ambiguous(self):
        row = dict(cfc=1, territory=2)
        doc = dict(cfc=1, territoryType=2, actions=[dict(actionId=3, casterBase=4,
                                                        effectRange=5, castSec=6)])
        group = dict(groupKey='g', bnpcName={'id': {'value': 7}}, bnpcBase={'value': 4}, points=[{}])
        spawn = dict(territory=dict(territoryType=2), ambient=[group])
        action = dict(actionId=3, bases=[9], isAuto=False, castSeconds=6, effectRange=5)
        mobs = {'7': dict(bnpcNameId=7, actions=[action])}
        def check():
            return audit(row, [doc], mobs, spawn)
        self.assertEqual(audit(row, [doc], mobs, None)['unknown'], [3])
        self.assertEqual(check()['nameMatches'], [3])
        self.assertFalse(check()['overlap'])
        action['bases'] = []
        self.assertEqual(check()['overlap'], [3])
        self.assertFalse(check()['staticMatch'])
        action['bases'] = [4]
        self.assertEqual(check()['staticMatch'], [3])
        doc['actions'][0]['casterBase'] = 8
        self.assertFalse(check()['staticMatch'])
        doc['actions'][0]['casterBase'] = 4
        spawn['ambient'].append(dict(group, groupKey='g2'))
        self.assertFalse(check()['staticMatch'])
        spawn['ambient'].pop()
        doc['actions'].append(dict(doc['actions'][0], castSec=3))
        self.assertEqual(check()['conflicting'], [3])
        self.assertFalse(check()['staticMatch'])


if __name__ == '__main__':
    unittest.main()
