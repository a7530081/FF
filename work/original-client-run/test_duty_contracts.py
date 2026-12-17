"""Check the local trial offer gates without loading the bridge or a character."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json
import os
import unittest

import quest_trial


TRIAL = Path(quest_trial.TRIAL_DIR).resolve()
DUTIES = TRIAL.parent.parent / 'duties'
SELECTION = ('65611', '65620')
CONTRACT = {q: DUTIES / 'result-contracts' / f'{c}.json' for q, c in ((65611, 27), (65620, 79))}


def offered(selection=SELECTION, missing=(), **overrides):
    baseline = dict(OF_QUEST_TRIAL=','.join(selection), OF_SCENES_NEW='1', OF_DUTY='1',
                    OF_QUEST_VARS='1', OF_ICE='1', OF_SNOW='1')
    env = dict(baseline, **overrides)
    traces = []
    plans = SimpleNamespace(scenes_new=True, quests={},
                            _scenes_from_interactions=lambda s: traces.append(s['seq']))
    # Keep the real fixtures intact. Hide only the specified dependencies in memory.
    absent = set(missing)
    original = os.path.isfile

    def visible(file):
        return Path(os.path.abspath(file)) not in absent and original(file)

    with patch.object(os, 'environ', env), patch.object(os.path, 'isfile', visible):
        result = quest_trial.apply(plans, root=str(TRIAL))
    return result, list(plans.quests), traces


class DutyContracts(unittest.TestCase):
    def expect(self, expected, **kwargs):
        offered_ids, added, automatic = offered(**kwargs)
        self.assertEqual(expected, offered_ids)
        self.assertEqual(expected, added)
        # Completion and return are host-only. Neither may become ordinary dialogue.
        self.assertEqual([0, 1, 2, 3, 255] * len(expected), automatic)

    def test_contract_identity(self):
        for q, cfc, zone, party in [(65611, 27, 1062, 4), (65620, 79, 377, 8)]:
            with self.subTest(quest=q):
                row = json.loads(CONTRACT[q].read_bytes())
                self.assertEqual((q, cfc, zone, party, [4]),
                                 (row['quest'], row['cfc'], row['territory'], row['partySize'],
                                  row['clearSequence']))
                self.assertEqual([(4, 5010000, [zone], True), (5, 5020000, [155], False)],
                                 [(s['seq'], s['result'], s['territories'], s['acceptsClear'])
                                  for s in row['objectives']])

    def test_each_contract_is_independent(self):
        self.expect([65611, 65620])
        self.expect([65611], missing=[CONTRACT[65620]])
        self.expect([65620], missing=[CONTRACT[65611]])
        self.expect([], missing=list(CONTRACT.values()))
        self.expect([65620, 65611], selection=('65620', '65611'))

    def test_each_scene_and_duty_is_independent(self):
        for quest, cfc, other in [(65611, 27, 65620), (65620, 79, 65611)]:
            for path in (TRIAL / 'scenes' / f'{quest}.json', DUTIES / f'cfc-{cfc}.json'):
                with self.subTest(file=path.name):
                    self.expect([other], missing=[path])

    def test_gates_stay_closed(self):
        self.expect([], selection=())
        self.expect([65611], OF_ICE='0')
        self.expect([65620], OF_SNOW='0')
        for key, value in (('OF_DUTY', '0'), ('OF_SCENES_NEW', '0'), ('OF_DUTY_COMBAT', '0'),
                           ('OF_QUEST_VARS', '0'), ('OF_QUEST_VARS_SEED', 'off'),
                           ('OF_QUEST_VARS_COMPLETE', ' first ')):
            with self.subTest(flag=key):
                self.expect([], **{key: value})

    def test_unbound_trials_cannot_fall_back_to_dialogue(self):
        # Host-only fixtures remain inspectable. They have no front-end arrival handlers.
        for q in (65902, 65905):
            self.assertEqual(q, quest_trial.load(q, str(TRIAL))['questId'])
        blocked = ('65902', '65905')
        for switch in ('0', '1'):
            with self.subTest(enabled=switch):
                self.expect([], selection=blocked, OF_TOWER=switch, OF_RIFT=switch)
                self.expect([65611, 65620], selection=blocked + SELECTION, OF_TOWER=switch, OF_RIFT=switch)

    def test_reading_a_trial_twice_does_not_reoffer_it(self):
        plans = SimpleNamespace(scenes_new=True, quests={}, _scenes_from_interactions=lambda s: None)
        env = dict(OF_QUEST_TRIAL='65620,65902,65611,65905,65620', OF_SCENES_NEW='1',
                   OF_DUTY='1', OF_QUEST_VARS='1', OF_ICE='1', OF_SNOW='1')
        with patch.object(os, 'environ', env):
            self.assertEqual([65620, 65611], quest_trial.apply(plans, root=str(TRIAL)))
            earlier = dict(plans.quests)
            self.assertEqual([], quest_trial.apply(plans, root=str(TRIAL)))
            self.assertEqual(earlier, plans.quests)

    def test_unbound_trials_do_not_override_scene_documents(self):
        class BaseDocs:
            def __init__(self, root):
                self.root = root
                self._cache = {}

            def get(self, quest):
                return self._cache.get(quest, 'base')

        env = dict(OF_QUEST_TRIAL='65902,65905,65620,65611', OF_SCENES_NEW='1', OF_DUTY='1',
                   OF_QUEST_VARS='1', OF_ICE='1', OF_SNOW='1', OF_RIFT='1', OF_TOWER='1')
        with patch.object(os, 'environ', env):
            docs = quest_trial.scene_docs(BaseDocs('base'), root=str(TRIAL))
            for q in (65902, 65905):
                self.assertEqual('base', docs.get(q))
            for q in (65620, 65611):
                self.assertEqual(json.loads((TRIAL / 'scenes' / f'{q}.json').read_bytes()), docs.get(q))
            self.assertEqual({65611, 65620}, set(docs._cache))


if __name__ == '__main__':
    unittest.main()
