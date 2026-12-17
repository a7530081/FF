"""Replay the two optional field stages against local placements. No live actors or network."""
import copy
import itertools
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import event_flow as ef
import expansion_quests as ex
import quest_trial as trial
import station_flow as stn

DATA = HERE.parents[1] / 'data/original-client'
FIELD = (67121, 67128)
ENV = {k: '1' for k in ('OF_SCENES_NEW', 'OF_QUEST_VARS', 'OF_E27_EXPANSION_NPCS', 'OF_HW_SUPPLY_397',
                        'OF_QUEST_ITEM_RECEIPTS', 'OF_QUEST_ALLOW_HANDOVER', 'OF_HW_PATROL_401',
                        'OF_QUEST_EOBJ', 'OF_QUEST_EOBJ_SPAWN', 'OF_QUEST_EVENT_ENEMIES')}
ENV[ex.SWITCH] = '67121,67128'


def journal(q, seq, *, mask=0, counts=(0, 0), supply=0):
    values = [0]*6
    if q == 67121:
        values[1] = supply << 4
    elif seq == 2:
        third = int(bool(mask & 4))
        values[0] = 16 * (counts.count(2) + third) + third
        values[1] = counts[0] + 16 * counts[1]
    e = dict(quest=q, slot=3, seq=seq, vars=values, flags=0, acceptJob=25)
    if q == 67128:
        e['patrolMask'] = mask
    return e


def result(request, entry=None):
    return dict(type='quest-result', ctx=request['ctx'], questId=request['questId'], op=request['op'],
                accepted=True, slot=3, entry=entry, cleared=entry is None, completeFlag=entry is None,
                updated=[], reward=None)


def update(entry):
    return dict(type='quest-update', entry=entry)


class ExpansionFieldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = patch.dict(os.environ, ENV, clear=True)
        env.start()
        cls.addClassCleanup(env.stop)
        cls.routes = ex._manifest()
        cls.plans = ef.QuestPlans.load(str(DATA / 'quests/playable.json'))
        cls.added = trial.apply(cls.plans)
        cls.tables = {zone: ef.NpcTable.load_runtime(str(DATA), zone) for zone in (397, 401)}

    def flow(self, q, current=None):
        route = self.routes[q]
        mirror = ef.QuestMirror()
        mirror.completed = set(route['previous'])
        mirror.level, mirror.job_id = 50, 25
        if current:
            mirror.apply_entry(current)
        zone = route['steps'][0]['territory']
        docs = trial.scene_docs(ef.sf.SceneDocs(str(DATA / 'quests/scenes')))
        return ef.EventFlow(ef.NpcTable(self.tables[zone].doc), self.plans, mirror, scene_docs=docs)

    def start(self, f, q, index, target=None):
        row = self.routes[q]['steps'][index]
        f.attune_position = list(row['position'])
        step = f.on_talk((1 << 32) | row['instance'] if target is None else target, q)
        self.assertFalse(step.rules)
        self.assertIn(q, f.open, step.notes)
        self.assertEqual(f.open[q].ctx['run'].cur, row['scenes'][0])
        return row

    def request(self, f, q, index, *, target=None, choice=3):
        before = copy.deepcopy(f.mirror.active)
        row = self.start(f, q, index, target)
        for scene in row['scenes']:
            reward = row['seq'] == 255 and scene == row['scenes'][-1]
            args = [1] if scene == 0 else [1, choice] if reward else []
            if (q, scene) == (67121, 5):
                args = [1, 2001572, 3, 0]
            returned = f.on_scene_return(q, scene, 0, args + [7, 9])
            self.assertFalse(returned.finished, returned.notes)
            if scene != row['scenes'][-1]:
                self.assertFalse(returned.rules)
        request, = returned.rules
        expected = dict(type='quest-op', questId=q, ctx=f.open[q].pending_ctx, op=row['op'], seq=row['seq'],
                        scene=scene, scenes=row['scenes'], instance=row['instance'], result=1)
        name = 'eobj' if row['op'] == 'interact-eobj' else 'npc'
        expected[name] = row[name]
        if name == 'eobj':
            expected.update(op='interact', npc=0)
        if row['seq'] == 255:
            expected['choice'] = 3 if choice == 5825 else choice
            if q == 67121:
                expected.update(items=[dict(eventItemId=2001572, count=3)], raw=[1, 2001572, 3, 0])
        self.assertEqual(request, expected)
        self.assertEqual(f.mirror.active, before)
        return request

    def begin(self, q):
        f = self.flow(q)
        for ix in (0, 1):
            request = self.request(f, q, ix)
            reply = result(request, journal(q, ix+1))
            self.assertEqual(f.on_rules(reply).finished, [q])
            self.assertTrue(f.on_rules(reply).ignored_reply)
        return f

    def rejected(self, f, message):
        before = copy.deepcopy(f.mirror.active)
        step = f.on_rules(message)
        self.assertTrue(step.ignored_reply, message)
        self.assertFalse(step.packets)
        self.assertEqual(f.mirror.active, before)

    def test_isolated_flags_and_offer_requirements(self):
        self.assertEqual(self.added, list(FIELD))
        self.assertNotIn('event-enemies', ef.served_capabilities())
        self.assertNotIn('eobj-interact', ef.served_capabilities())
        for q, previous in ((67121, 67120), (67128, 67127)):
            self.assertEqual(self.routes[q]['previous'], [previous])
            for key in ('OF_SCENES_NEW', 'OF_QUEST_VARS', 'OF_E27_EXPANSION_NPCS'):
                with patch.dict(os.environ, {key: '0'}):
                    self.assertFalse(ex.ids())
            for issue in ('previous', 'level', 'job'):
                f = self.flow(q)
                if issue == 'previous':
                    f.mirror.completed.clear()
                if issue == 'level':
                    f.mirror.level = 49
                if issue == 'job':
                    f.mirror.job_id = 36
                row = self.routes[q]['steps'][0]
                f.attune_position = row['position']
                self.assertEqual(f.on_talk((1 << 32) | row['instance'], q).finished, [q])
        for key in ('OF_QUEST_ALLOW_HANDOVER', 'OF_HW_SUPPLY_397', 'OF_QUEST_ITEM_RECEIPTS', 'OF_QUEST_VARS_SEED'):
            with patch.dict(os.environ, {key: 'off'}):
                self.assertEqual(ex.ids(), (67128,))
        for key in ('OF_HW_PATROL_401', 'OF_QUEST_EOBJ', 'OF_QUEST_EOBJ_SPAWN', 'OF_QUEST_EVENT_ENEMIES', 'OF_QUEST_VARS_COMPLETE'):
            with patch.dict(os.environ, {key: 'first'}):
                self.assertEqual(ex.ids(), (67121,))

    def test_supply_requires_three_individual_host_updates_and_a_chosen_reward(self):
        q = 67121
        f = self.begin(q)
        for count in (1, 2, 3):
            self.assertEqual(f.on_talk((1 << 32) | 5787644, q).finished, [q])
            reply = update(journal(q, 255 if count == 3 else 2, supply=count))
            self.assertFalse(f.on_rules(reply).ignored_reply)
            self.assertEqual(f.mirror.active[q]['vars'][1], count << 4)
            self.rejected(f, reply)
        request = self.request(f, q, -1, choice=5825)
        self.assertFalse(f.on_scene_return(q, 6, 0, [1, 0, 0, 0]).rules)
        reply = result(request)
        self.assertEqual(f.on_rules(reply).finished, [q])
        self.assertIn(q, f.mirror.completed)
        self.rejected(f, reply)

    def test_supply_malformed_early_and_cancelled_returns(self):
        q = 67121
        f = self.flow(q, journal(q, 2))
        for bad in [journal(q, 2, supply=2), journal(q, 255, supply=3), journal(q, 255, supply=1),
                    dict(journal(q, 2, supply=1), slot=4), dict(journal(q, 2), vars=[1,16,0,0,0,0])]:
            self.rejected(f, update(bad))
        for bad in ('item', 'count', 'scene', 'descriptor', 'cancel', 'cancel-reward', 'choice', 'depleted', 'repeat'):
            with self.subTest(bad=bad):
                f = self.flow(q, journal(q, 255, supply=3))
                self.start(f, q, -1)
                if bad == 'descriptor':
                    f.open[q].ctx['run'].it['tradeItems'][0]['count'] = 1
                raw = [1, 2001573 if bad == 'item' else 2001572, 1 if bad == 'count' else 3, 0]
                stage = f.on_scene_return(q, 6 if bad == 'scene' else 5, int(bad == 'cancel'), raw + [0, 0])
                self.assertFalse(stage.rules)
                if bad in ('cancel-reward', 'choice', 'depleted', 'repeat'):
                    self.assertFalse(stage.finished)
                    if bad == 'depleted':
                        f.mirror.active[q]['vars'][1] = 32
                    stage = f.on_scene_return(q, 5 if bad == 'repeat' else 6, int(bad == 'cancel-reward'),
                                              [1, 4 if bad == 'choice' else 0, 0, 0])
                self.assertFalse(stage.rules)
                self.assertEqual(stage.finished, [q])
                self.assertNotIn(q, f.mirror.completed)

    def test_patrol_all_140_interleavings(self):
        # Two independently unlocked pairs and the message-only station.
        q = 67128
        patterns = set(itertools.permutations('AAABBBC'))
        self.assertEqual(len(patterns), 140)
        for path in sorted(patterns):
            with self.subTest(path=path):
                f = self.begin(q)
                mask, counts = 0, [0, 0]
                for turn, action in enumerate(path):
                    index = 'ABC'.index(action)
                    bit = 1 << index
                    contact = not mask & bit
                    if contact:
                        request = self.request(f, q, index+2)
                        mask |= bit
                    else:
                        counts[index] += 1
                    e = journal(q, 255 if turn == 6 else 2, mask=mask, counts=counts)
                    message = result(request, e) if contact else update(e)
                    applied = f.on_rules(message)
                    self.assertFalse(applied.ignored_reply, (message, applied.notes))
                    self.assertEqual(f.mirror.active[q]['patrolMask'], mask)
                    self.assertEqual(f.mirror.active[q]['vars'], e['vars'])
                    self.rejected(f, message)
                self.assertEqual(f.mirror.active[q]['seq'], 255)
                self.assertEqual(f.on_rules(result(self.request(f, q, -1))).finished, [q])

    def test_patrol_refuses_wrong_sites_repeated_and_forged_transitions(self):
        q = 67128
        f = self.flow(q, journal(q, 2))
        self.rejected(f, update(journal(q, 2, mask=1, counts=(1,0))))
        for ix, row in enumerate(self.routes[q]['steps'][2:5]):
            f.attune_position = row['position']
            for target in (row['instance'], row['eobj'], (2 << 32) | row['instance'], (1 << 32) | row['eobj']):
                self.assertEqual(f.on_talk(target, q).finished, [q])
            self.start(f, q, ix+2)
            self.assertEqual(f.on_scene_return(q, row['scenes'][0], 0x32, object()).finished, [q])
            self.start(f, q, ix+2)
            self.assertEqual(f.on_scene_return(q, row['scenes'][0], 0, [1,0,0]).finished, [q])
        first = self.request(f, q, 2)
        for bad in (journal(q, 2), journal(q, 2, mask=2), journal(q, 2, mask=1, counts=(1,0)), journal(q,255, mask=7)):
            self.rejected(f, result(first, bad))
        self.assertEqual(f.on_rules(result(first, journal(q, 2, mask=1))).finished, [q])
        self.assertEqual(f.on_talk((1<<32) | 5857517, q).finished, [q])
        for bad in (journal(q, 2, mask=1, counts=(0,1)), journal(q, 2, mask=1, counts=(2,0)),
                    journal(q, 2, mask=3), journal(q,255, mask=7)):
            self.rejected(f, update(bad))

    def test_resync_keeps_activated_groups_and_cannot_revive_an_old_receipt(self):
        q = 67128
        f = self.flow(q, journal(q, 2))
        first = result(self.request(f, q, 2), journal(q, 2, mask=1))
        self.assertEqual(f.on_rules(first).finished, [q])
        f = self.flow(q)
        f.mirror.apply_sync(dict(level=50, jobId=25, completed=[67127],
                                 active=[journal(q, 2, mask=3, counts=(1, 0))]))
        self.rejected(f, first)
        self.assertEqual(f.mirror.active[q]['patrolMask'], 3)
        for row in self.routes[q]['steps'][2:4]:
            f.attune_position = row['position']
            self.assertEqual(f.on_talk((1 << 32) | row['instance'], q).finished, [q])
        # The first pair can finish while the message-only interaction is still open.
        self.start(f, q, 4)
        self.assertFalse(f.on_rules(update(journal(q, 2, mask=3, counts=(2, 0)))).ignored_reply)
        req, = f.on_scene_return(q, 17, 0, [0, 0]).rules
        self.rejected(f, result(req, journal(q, 2, mask=7, counts=(1, 0))))
        self.assertEqual(f.on_rules(result(req, journal(q, 2, mask=7, counts=(2, 0)))).finished, [q])
        self.assertEqual(f.mirror.active[q]['vars'][:2], [33, 2])
        for counts in ((2, 1), (2, 2)):
            message = update(journal(q, 255 if counts == (2, 2) else 2, mask=7, counts=counts))
            self.assertFalse(f.on_rules(message).ignored_reply)
        self.assertEqual(f.mirror.active[q]['seq'], 255)

    def test_recheck_gate_slot_position_and_all_reward_choices(self):
        q = 67128
        for bad in ('slot', 'zone', 'distance', 'missing-mask', 'switch', 'wrong-scene'):
            f = self.flow(q, journal(q, 2))
            self.start(f, q, 3)
            if bad == 'slot':
                f.mirror.active[q]['slot'] += 1
            if bad == 'zone':
                f.table.territory = 397
            if bad == 'distance':
                f.attune_position[1] += 6.1
            if bad == 'missing-mask':
                del f.mirror.active[q]['patrolMask']
            with patch.dict(os.environ, {'OF_HW_PATROL_401': '0'} if bad == 'switch' else {}):
                stop = f.on_scene_return(q, 5 if bad == 'wrong-scene' else 11, 0, [0, 0])
            self.assertEqual(stop.finished, [q], bad)
            self.assertFalse(stop.rules)
        for q in FIELD:
            for choice in (0, 1, 2, 3, 5825):
                f = self.flow(q, journal(q, 255, mask=7, supply=3))
                req = self.request(f, q, -1, choice=choice)
                self.assertEqual(f.on_rules(result(req)).finished, [q])
                self.assertIn(q, f.mirror.completed)

    def test_handoff_to_following_quest_requires_final_host_reply(self):
        with patch.dict(os.environ, OF_EXPANSION_QUEST_TRIAL='67121,67122,67127,67128,67129', OF_QUEST_EMOTE='1'):
            self.plans = ef.QuestPlans.load(str(DATA / 'quests/playable.json'))
            self.assertEqual(trial.apply(self.plans), [67121,67122,67127,67128,67129])
            for q, following in ((67121, 67122), (67127, 67128), (67128, 67129)):
                f = self.flow(q, journal(q, 255, mask=7, supply=3))
                self.assertFalse(ef._available(f.plans, f.mirror, following))
                req = self.request(f, q, -1, choice=0)
                self.assertFalse(ef._available(f.plans, f.mirror, following))
                self.assertEqual(f.on_rules(result(req)).finished, [q])
                self.assertTrue(ef._available(f.plans, f.mirror, following))
                self.assertNotIn(following, f.mirror.active)
                self.assertNotIn(following, f.mirror.completed)
                next_request = self.request(f, following, 0)
                next_entry = journal(following, 1)
                if following == 67122:
                    next_entry['vars'][1] = 16
                self.assertEqual(f.on_rules(result(next_request, next_entry)).finished, [following])
                self.assertEqual(f.mirror.active[following]['seq'], 1)

    def test_only_unopened_patrol_sites_are_visible(self):
        q = 67128
        f = self.flow(q, journal(q, 2))
        front = SimpleNamespace(evflow=f, a=SimpleNamespace(territory=401), in_world=True, zoning=False,
                                free=[10,11,12], next_id=0x40404444, L=lambda _: None,
                                c=SimpleNamespace(ipc=lambda *a, **kw: None), send=lambda *a, **kw: None)
        self.assertEqual(stn.spawn_objects(front), 3)
        self.assertEqual(stn.spawn_objects(front), 0)
        entity = f.table.entity_of[('eobj', 5857517)]
        first = self.request(f, q, 2, target=entity)
        self.assertEqual(f.on_rules(result(first, journal(q, 2, mask=1))).finished, [q])
        self.assertEqual(stn.spawn_objects(front), 0)
        self.assertNotIn(('eobj', 5857517), f.table.entity_of)
        self.assertEqual(len(f.table.entity_of), 2)
        f.mirror.apply_entry(journal(q, 255, mask=7))
        self.assertEqual(stn.spawn_objects(front), 0)
        self.assertFalse(f.table.entity_of)
        self.assertEqual(sorted(front.free), [10,11,12])


if __name__ == '__main__':
    unittest.main()
