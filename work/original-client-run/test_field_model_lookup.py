"""Offline tests. No front, live state, game, sockets, or writes."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import field_model_lookup as m

SUPPLY = (397, 4803, 3471)
RESERVED = (397, 4376, 3893)
PATROL = ((401, 4380, 3896), (401, 4381, 3895), (401, 4382, 3897))


class LookupTests(unittest.TestCase):
    def setUp(self):
        self.engine = m.FieldModelLookup()
        self.env = dict(OF_SCENES_NEW='1', OF_E27_EXPANSION_NPCS='1', OF_QUEST_VARS='1',
                        OF_HW_SUPPLY_397='1', OF_HW_PATROL_397='1', OF_HW_PATROL_401='1',
                        OF_EXPANSION_QUEST_TRIAL='67121,67128', OF_QUEST_ITEM_RECEIPTS='1',
                        OF_QUEST_ALLOW_HANDOVER='1', OF_QUEST_EOBJ='1', OF_QUEST_EOBJ_SPAWN='1',
                        OF_QUEST_EVENT_ENEMIES='1')
        env = SimpleNamespace(environ=self.env)
        self.enterContext(mock.patch.object(m, 'os', env))
        self.enterContext(mock.patch.object(m.expansion_quests, 'os', env))
        self.enterContext(mock.patch.object(m.expansion_quests.fields, 'os', env))

    def test_expansion_catalog_numeric_models_and_gates(self):
        import json
        import msq_runtime
        self.env.update(dict.fromkeys(msq_runtime.GATES, '1'))
        self.enterContext(mock.patch.object(msq_runtime, 'os', m.os))
        seen = set()
        doc = json.loads(m._FIELDS.read_bytes())
        known = {int(k): v for k, v in json.loads((m._FIELDS.parent / 'bnpc-models.json').read_bytes())['bases'].items()}
        for z, pairs in doc['zones'].items():
            for base, name in pairs:
                zone = int(z)
                value = self.engine.lookup(known, zone, base, name)
                if base in known:
                    self.assertFalse(value)
                else:
                    self.assertEqual(value, doc['models'][str(base)], (zone, base, name))
                    seen.add(base)
        self.assertEqual(len(seen), 616)
        key = (818, 10316, 8631)
        self.assertEqual(self.engine.lookup(known, *key)['modelType'], 3)
        self.assertFalse(self.engine.lookup(known, 817, 10316, 8631))
        self.assertFalse(self.engine.lookup(known, 818, 10316, 8632))
        self.assertFalse(self.engine.lookup({10316: {}}, *key))
        for k in msq_runtime.GATES:
            with mock.patch.dict(self.env, {k: '0'}):
                self.assertFalse(self.engine.lookup(known, *key))
        with mock.patch.dict(self.env, {'OF_HW_SUPPLY_397': '0'}):
            self.assertFalse(self.engine.lookup(known, *SUPPLY))
        with mock.patch.dict(m._DIGEST, {m._FIELDS: '0' * 64}):
            self.assertFalse(m.FieldModelLookup().lookup(known, *key))

    def test_unregistered_67120_does_not_fall_back_even_with_its_switch(self):
        self.env['OF_EXPANSION_QUEST_TRIAL'] = '67120'
        self.assertNotIn(67120, m.expansion_quests.ALLOWED)
        self.assertEqual(self.engine.lookup({}, *RESERVED), {})
        self.assertFalse(self.engine._cache)

    def test_identity_for_reserved_pair_only_under_mock_registration(self):
        self.env['OF_EXPANSION_QUEST_TRIAL'] = '67120'
        with mock.patch.object(m.expansion_quests, 'ids', return_value=(67120,)):
            self.assertEqual(self.engine.lookup({}, *RESERVED), dict(modelChara=382, modelType=3, scale=1))
        self.assertEqual(self.engine.lookup({}, *RESERVED), {})

    def test_selector_remains_authoritative(self):
        self.assertEqual(m.expansion_quests.ids(), (67121, 67128))
        for pair, options in ((SUPPLY, dict(OF_QUEST_ITEM_RECEIPTS='0', OF_QUEST_ALLOW_HANDOVER='0',
                                           OF_QUEST_VARS_SEED='off')),
                              (PATROL[0], dict(OF_QUEST_EOBJ='0', OF_QUEST_EOBJ_SPAWN='0',
                                               OF_QUEST_EVENT_ENEMIES='0', OF_QUEST_VARS_COMPLETE='first'))):
            for key, value in options.items():
                with mock.patch.dict(self.env, {key: value}):
                    self.assertEqual(self.engine.lookup({}, *pair), {}, key)
        for value in ('', '67121,67121', '67121,99999', '67121,', '067121', '67128', '67125'):
            self.env['OF_EXPANSION_QUEST_TRIAL'] = value
            self.assertEqual(self.engine.lookup({}, *SUPPLY), {}, value)
        self.assertFalse(self.engine._cache)

    def test_every_gate_rechecked_even_after_positive_lookup(self):
        for pair, switch in ((SUPPLY, 'OF_HW_SUPPLY_397'), (PATROL[0], 'OF_HW_PATROL_401')):
            for key in (switch, 'OF_SCENES_NEW', 'OF_E27_EXPANSION_NPCS', 'OF_QUEST_VARS',
                        'OF_EXPANSION_QUEST_TRIAL'):
                self.assertTrue(self.engine.lookup({}, *pair))
                original = self.env.pop(key)
                self.assertEqual(self.engine.lookup({}, *pair), {}, key)
                self.env[key] = 'yes'
                self.assertEqual(self.engine.lookup({}, *pair), {}, key)
                self.env[key] = original

    def test_existing_mapping_and_bad_input_fail_before_io(self):
        for key in (4803, '4803'):
            for value in ({}, None, dict(modelChara=0), dict(modelChara=841)):
                registry = {key: value}
                self.assertEqual(self.engine.lookup(registry, *SUPPLY), {})
                self.assertIs(registry[key], value)
        self.assertEqual(self.engine.lookup(None, *SUPPLY), {})
        for triple in ((401, 4803, 3471), (397, 4803, 3893), (397, 4376, 3471), (401, 4380, 3895),
                       (401, 4381, 3897), (401, 4382, 3896), (397, 4803, 0), (397.0, 4803, 3471),
                       (397, 4803.0, 3471), (397, '4803', 3471), (397, 4803, 3471.0), (397, 4803, [])):
            self.assertEqual(self.engine.lookup({}, *triple), {}, triple)
        self.assertFalse(self.engine._cache)

    def test_local_397_identity_and_cache(self):
        known = {}
        with mock.patch.object(Path, 'read_bytes', autospec=True, side_effect=Path.read_bytes) as read:
            one = self.engine.lookup(known, *SUPPLY)
            self.assertEqual(one, dict(modelChara=841, modelType=3, scale=1))
            one.clear()
            self.assertEqual(self.engine.lookup(known, *SUPPLY)['modelChara'], 841)
            self.assertEqual(read.call_count, 3)
        self.assertEqual(known, {})
        self.assertNotIn(m._APPEARANCE, self.engine._cache)

    def test_local_401_numeric_appearances_are_independent(self):
        for triple, main, off, legs in zip(PATROL, (30064902445, 4297525001, 51539674089),
                                          (30064902495, 4297525051, 0), (65542, 65542, 65543)):
            expected = dict(modelChara=1101, modelType=2, scale=1, main=main, off=off,
                            gear=[0, 65542, 0, legs, 0, 0, 0, 0, 0, 0])
            actual = self.engine.lookup({}, *triple)
            self.assertEqual(actual, expected)
            actual['gear'].clear()
            self.assertEqual(self.engine.lookup({}, *triple), expected)
        self.assertNotIn(m._AMBIENT, self.engine._cache)

    def test_missing_linked_or_changed_data_stays_closed(self):
        for path in (m._TABLE, m._AMBIENT, m._APPEARANCE, m._XDEF / '67121.json', m._XDEF / '67128.json'):
            triple = PATROL[0] if path in (m._APPEARANCE, m._XDEF / '67128.json') else SUPPLY
            with mock.patch.dict(m._DIGEST, {path: '0' * 64}):
                self.assertEqual(m.FieldModelLookup().lookup({}, *triple), {}, path)
        with mock.patch.object(Path, 'read_bytes', side_effect=FileNotFoundError):
            self.assertEqual(self.engine.lookup({}, *SUPPLY), {})
        with mock.patch.object(Path, 'is_symlink', return_value=True):
            self.assertEqual(self.engine.lookup({}, *PATROL[0]), {})
        self.assertTrue(self.engine.lookup({}, *SUPPLY))
        # Simulate a replaced file between two spawns, without touching the checked-in tables.
        self.engine._cache[m._TABLE] = ((), self.engine._cache[m._TABLE][1])
        with mock.patch.object(Path, 'read_bytes', return_value=b'{}'):
            self.assertEqual(self.engine.lookup({}, *SUPPLY), {})

    def test_malformed_appearance_never_yields_bare_type_two_model(self):
        read = self.engine._read
        for rows in ([], [{'appearance': {'equipmentSource': 'NpcEquip/934', 'complete': False}}]):
            def invalid(path):
                return {'territory': 401, 'npcs': rows} if path == m._APPEARANCE else read(path)
            with mock.patch.object(self.engine, '_read', side_effect=invalid):
                self.assertEqual(self.engine.lookup({}, *PATROL[0]), {})


if __name__ == '__main__':
    unittest.main(verbosity=2)
