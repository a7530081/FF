"""Synthetic cases for the audit-only placement lookup. No client, IO or fixture installation."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import npc_site, compare_layout


class PlacementTest(unittest.TestCase):
    def setUp(self):
        self.q = dict(questId=123, issuer=dict(territoryId=17), receiver=dict(territoryId=19),
                      steps=[dict(targetEnpc=[dict(enpcBaseId=22, territoryId=19)])])
        self.actor = dict(enpcBaseId=21)
        self.npc = dict(enpcBaseId=21, instanceId=4, layerClass='quest', levelRow=None,
                        handlers=[dict(kind='Quest', questId=123)], position=[1.1, 2.2, 3.3],
                        spawn=dict(policy='quest-gated', questIds=[123]))
        self.site = 19, 21, 4
        self.host = dict(map=True, actor=True, layer='quest', territory=19, npc=21, instance=4, levelRow=None,
                         position=[1.1000001, 2.2000001, 3.2999999])
        self.map = {17: [], 19: [self.npc]}

    def table(self, zone):
        rows = self.map.get(zone)
        if rows is None:
            return None
        return SimpleNamespace(territory=zone, npcs=rows, by_base={21: rows},
                               by_instance={n['instanceId']: n for n in rows})

    def test_unique_without_inventing_level(self):
        before = deepcopy((self.q, self.actor, self.npc))
        self.assertEqual(npc_site(self.q, self.actor, self.table), self.site)
        self.assertTrue(compare_layout(self.site, self.npc, self.host))
        self.assertEqual((self.q, self.actor, self.npc), before)

    def test_reserved_explicit_and_partial(self):
        self.assertEqual(npc_site(self.q, dict(self.actor, territoryId=17, levelRow=3), self.table), (17, 21, 3))
        for extra in (dict(territoryId=17), dict(levelRow=3)):
            self.assertIsNone(npc_site(self.q, dict(self.actor, **extra), self.table))

    def test_missing_or_ambiguous(self):
        self.map[17] = [dict(self.npc, instanceId=3)]
        self.assertIsNone(npc_site(self.q, self.actor, self.table))
        self.map.pop(17)
        self.assertIsNone(npc_site(self.q, self.actor, self.table))
        self.map[17] = []
        self.map[19].append(deepcopy(self.npc))
        self.assertIsNone(npc_site(self.q, self.actor, self.table))

    def test_invalid_front(self):
        for extra in [dict(layerClass='other'), dict(spawn={}), dict(instanceId=0), dict(handlers=[]),
                      dict(handlers=[dict(kind='Quest', questId=124)]), dict(enpcBaseId=22)]:
            self.map[19] = [dict(self.npc, **extra)]
            self.assertIsNone(npc_site(self.q, self.actor, self.table), extra)

    def test_host_disagreement(self):
        for extra in [dict(map=False), dict(actor=False), dict(layer='other'), dict(instance=3), dict(npc=22),
                      dict(territory=17), dict(levelRow=4), dict(position=[1.1, 2.2, 3.31]),
                      dict(position=[float('nan'), 2.2, 3.3]), dict(position=[1.1, 2.2])]:
            self.assertFalse(compare_layout(self.site, self.npc, dict(self.host, **extra)), extra)
        self.npc['levelRow'] = dict(territory=19, row=4)
        self.assertTrue(compare_layout(self.site, self.npc, dict(self.host, levelRow=4)))
        self.npc['levelRow']['territory'] = 17
        self.assertFalse(compare_layout(self.site, self.npc, dict(self.host, levelRow=4)))


if __name__ == '__main__':
    unittest.main()
