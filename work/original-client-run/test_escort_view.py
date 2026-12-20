"""Offline checks for the optional 66726 actor view. No service or client."""
import os
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bridge_front as bf
from duty_test_kit import bridge

FIRST = 'escort-' + '1' * 32
NEXT = 'escort-' + '2' * 32


class EscortView(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = bf.load_json('bnpc-models.json')['bases']['2482']
        cls.npcs = bf.load_json('npcs/152.json')

    def setUp(self):
        flags = patch.dict(os.environ, OF_MOOGLE_ESCORT='1', OF_DAWN='1',
                           OF_QUEST_TRIAL='70057, 66726', OF_NPC_SPAWN='0', OF_QUEST_EOBJ_SPAWN='0')
        flags.start()
        self.addCleanup(flags.stop)
        b = self.b = bridge(152)
        b.models = {2482: dict(self.model)}
        b.hate = set()
        b.rules_player = 'test'
        b.evmirror = bf.evf.QuestMirror()
        b.evmirror.active[66726] = dict(seq=4)
        b.evflow = SimpleNamespace(table=bf.evf.NpcTable(self.npcs), mirror=b.evmirror, plans={66726: {'trial': True}})
        self.origin = b.evflow.table.by_instance[4491855]['position']
        x, y, z = self.origin
        self.start = dict(type='spawn', id=FIRST, kind='escort', quest=66726, territory=152, placement=4515258,
                          bnpcBase=2482, bnpcName=2358, level=50, name='Test', hp=120, hpMax=200,
                          x=x, y=y, z=z, rot=0.5)
        self.out = dict(self.start, x=x + 5)
        self.sent = []
        b.send = lambda name, payload, src=None: self.sent.append((name, bytes(payload), src))

    def move(self, offset, actor=FIRST):
        x, y, z = self.origin
        self.b.on_rules(dict(type='move', id=actor, x=x + offset, y=y, z=z, rot=0.25))

    def names(self):
        return [p[0] for p in self.sent]

    def test_fail_closed(self):
        b = self.b
        for key, value in [('OF_MOOGLE_ESCORT', '0'), ('OF_DAWN', '0'), ('OF_QUEST_TRIAL', '166726,667260')]:
            with patch.dict(os.environ, {key: value}):
                b.on_rules(self.out)
        for field, value in [('quest', 66725), ('placement', 4491855), ('territory', 133), ('hp', 0), ('hp', 201),
                             ('hpMax', 0), ('level', 51), ('bnpcBase', 2483), ('bnpcName', 2359),
                             ('bnpcBase', 2482.0), ('name', ''), ('x', float('nan')), ('rot', float('inf')),
                             ('kind', 'enemy'), ('kind', 'ally'), ('id', 'enemy-1'), ('id', 'escort-' + 'g' * 32)]:
            b.on_rules(dict(self.out, **{field: value}))
        for seq in (3, 5, 7, 255):
            b.evmirror.active[66726]['seq'] = seq
            b.on_rules(self.out)
        b.evmirror.active[66726]['seq'] = 4
        with patch.object(b.a, 'territory', 133):
            b.on_rules(self.out)
        with patch.object(b.evflow.table, 'territory', 133):
            b.on_rules(self.out)
        with patch.dict(b.evflow.plans, {66726: {}}):
            b.on_rules(self.out)
        with patch.dict(b.evflow.table.by_instance, {4491855: None}):
            b.on_rules(self.out)
        for model in (None, dict(self.model, modelChara=0), dict(self.model, npcEquip=0), dict(self.model, gear=[])):
            with patch.dict(b.models, {2482: model}):
                b.on_rules(self.out)
        self.assertFalse(self.sent)
        self.assertFalse(b.actors)
        self.assertFalse(getattr(b, '_escort', None))
        self.assertEqual(b.free, list(range(1, 200)))
        self.assertEqual(b.next_id, 0x40000100)

    def test_spawn_move_health_and_overlap(self):
        b = self.b
        b.on_rules(self.start)
        self.move(0.5)
        b.on_rules(dict(type='hp', id=FIRST, hp=100))
        self.assertFalse(self.sent)
        self.assertEqual(len(b.free), 199)
        self.move(5)
        aid = b.actors[FIRST]['id']
        expected = bytearray(bf.e3.p_npc_spawn(aid, 1, 2, bf.ALLY_SUBKIND_NAMED,
            (self.out['x'], self.out['y'], self.out['z']), 0.25, 'Test', 200, 50,
            model_chara=8, bnpc_base=2482, bnpc_name=2358, battalion=0, aggression=0))
        struct.pack_into('<I', expected, 0x10 + 0x50, 100)
        bf.dress(memoryview(expected)[0x10:0x10 + 626], gear=self.model['gear'])
        self.assertEqual(self.sent, [('NpcSpawn', bytes(expected), aid)])
        self.assertIsNone(b.rules_id(aid))
        self.assertEqual(b.actor_id(FIRST), aid)
        self.assertEqual(b.actors[FIRST]['kind'], 'escort')
        b.on_rules(self.out)
        self.move(float('nan'))
        self.assertEqual(len(self.sent), 1)
        self.move(9)
        b.on_rules(dict(type='hp', id=FIRST, hp=92))
        self.assertEqual(self.sent[-1], ('UpdateHpMpTp', bf.e3.p_update_hp(92, 0), aid))
        self.move(0)
        self.assertEqual(self.sent[-1], ('DeleteActor', bf.e3.p_delete_actor(1, aid), aid))
        self.assertNotIn(FIRST, b.actors)
        self.move(6)
        self.assertEqual(b.actors[FIRST]['hp'], 92)
        self.assertNotEqual(b.actors[FIRST]['id'], aid)
        self.assertEqual(self.names(), ['NpcSpawn', 'ActorMove', 'UpdateHpMpTp', 'DeleteActor', 'NpcSpawn'])
        self.assertFalse(b.hate)
        self.assertFalse(b.party_ids)
        self.assertEqual(b.evflow.table.resolve_target((1 << 32) | 4491855)[1]['enpcBaseId'], 1008276)

    def test_refresh_and_other_actors(self):
        b = self.b
        b.on_rules(dict(self.out, id='other', kind='enemy'))
        other = dict(b.actors['other'])
        b.party_ids = ['unchanged']
        b.on_rules(self.out)
        b.r_party(dict(members=[dict(id=FIRST)]))
        self.assertEqual(b.party_ids, ['unchanged'])
        b.on_rules(dict(self.out, id=NEXT))
        b.on_rules(dict(type='despawn', id=FIRST))
        b.on_rules(self.out)
        self.move(10)
        self.assertEqual(set(b.actors), {'other', NEXT})
        self.assertEqual(b.actors['other'], other)
        self.assertEqual(b.rules_id(other['id']), 'other')
        self.assertEqual(self.names(), ['NpcSpawn', 'NpcSpawn', 'DeleteActor', 'NpcSpawn'])
        b.evmirror.active[66726]['seq'] = 5
        b._events_spawn()
        b.on_rules(dict(type='despawn', id=NEXT))
        self.move(11, NEXT)
        self.assertEqual(self.names()[-1], 'DeleteActor')
        self.assertEqual(len(self.sent), 5)
        self.assertEqual(b.actors, {'other': other})
        self.assertFalse(b.hate)
        self.assertEqual(len(set(b.free)), 198)

    def test_hidden_cancel_and_zone_reset(self):
        b = self.b
        b.on_rules(self.start)
        b.on_rules(dict(type='despawn', id=FIRST))
        self.move(6)
        b.on_rules(dict(self.start, id=NEXT))
        b._events_reset()
        self.move(6, NEXT)
        self.assertFalse(self.sent)
        self.assertFalse(b.actors)
        self.assertIsNone(getattr(b, '_escort', None))
        self.assertIsNone(getattr(b, '_escort_retired', None))

    def test_death_and_late_traffic(self):
        b = self.b
        for rid, event in [(FIRST, dict(type='death')), (NEXT, dict(type='hp', hp=0))]:
            b.on_rules(dict(self.out, id=rid))
            b.on_rules(dict(event, id=rid))
            self.move(10, rid)
            b.on_rules(dict(type='despawn', id=rid))
        self.assertEqual(self.names(), ['NpcSpawn', 'DeleteActor'] * 2)
        self.assertEqual(sorted(b.free), list(range(1, 200)))
        self.assertFalse(b.actors)

    def test_owner_change_and_late_respawn(self):
        b = self.b
        b.on_rules(self.out)
        b.on_rules(dict(type='raise', id=FIRST, hp=100))
        b.on_rules(dict(type='entered', characterId='test'))
        self.assertEqual(self.names(), ['NpcSpawn'])
        b.on_rules(dict(type='entered', characterId='other-owner'))
        b.on_rules(self.out)
        self.assertEqual(self.names(), ['NpcSpawn', 'DeleteActor'])
        self.assertEqual(b.rules_player, 'other-owner')
        self.assertFalse(b.actors)

    def test_zone_transition_and_fresh_attempt(self):
        b = self.b
        table = b.evflow
        b.on_rules(self.out)
        with patch.dict(os.environ, OF_WEATHER='0'), patch('threading.Timer'):
            b.on_rules(dict(type='zone', territory=133, x=1, y=1, z=1, rot=0))
        self.assertEqual(self.names(), ['NpcSpawn', 'DeleteActor'])
        self.assertTrue(b.zoning)
        self.assertIsNone(getattr(b, '_escort', None))
        self.assertFalse(b.actors)
        self.assertEqual(len(b.free), 199)
        b.on_rules(self.out)
        b.zoning = False
        b.in_world = True
        b.a.territory = 152
        b.evflow = table
        self.move(7)
        b.on_rules(dict(self.out, id=NEXT))
        self.assertEqual(self.names(), ['NpcSpawn', 'DeleteActor', 'NpcSpawn'])
        self.assertEqual(set(b.actors), {NEXT})

    def test_retry_after_no_free_slot(self):
        b = self.b
        b.free.clear()
        b.on_rules(self.out)
        self.assertFalse(self.sent)
        b.free.append(5)
        self.move(7)
        self.assertEqual(self.names(), ['NpcSpawn'])
        self.assertEqual(b.actors[FIRST]['index'], 5)
        self.assertEqual(b.actors[FIRST]['pos'][0], self.origin[0] + 7)


if __name__ == '__main__':
    unittest.main()
