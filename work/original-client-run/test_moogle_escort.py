"""66726 through EventFlow and the memory bridge only. No game, persisted character or duty clear."""
import copy
import os
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import duty_test_kit as kit
import event_flow as flow
import quest_trial as trial
import range_flow as ranges
import station_flow as station
from test_archon_route import answer, bridge, entry, ops, ret, scenes, talk
from test_dawn_route import ENV as DAWN
from travel_flow import after_finish_steps

Q = 66726
ENV = dict(DAWN, OF_MOOGLE_ESCORT='1', OF_QUEST_EOBJ_SPAWN='1', OF_QUEST_TRIAL='69410,66726')
ISSUER, GUIDE, START, CONTACT = 1170796, 4491746, 4491855, 4491865
RANGE, DEST, WARD = 4500856, 4550125, 4516242
INSIDE = (-544.05, 12.721, 63.534)
OUTSIDE = (-544.05, 112.721, 63.534)


def make(seq, level=50, previous=(66725,)):
    return bridge(133 if seq < 2 else 152, 0, level=level, completed=previous,
                  other=[entry(seq, Q)] if seq else [])


def stand(b, site):
    table = b.evflow.table
    row = table.by_instance.get(site) or next(o for o in table.doc['eobjs'] if o['instanceId'] == site)
    b.pos = tuple(row['position'])


def click(b, site, target=None):
    talk(b, site, target=target, qid=Q)


def move(b, xyz):
    b.pos = xyz
    ranges.on_pos(b, xyz, 1.0)


def crossing(b, site=RANGE):
    b._events_client(ranges.C_WITHIN, struct.pack('<II3f', site, Q, *INSIDE) + bytes(4))


def reply(b, stage, **fields):
    data = dict(questId=Q, entry=entry(stage, Q) if stage else None, accepted=bool(stage))
    answer(b, ops(b)[-1], **dict(data, **fields))


def active(b):
    return (b.evflow.mirror.active.get(Q) or {}).get('seq', 0)


def projected(b):
    return {site for site in (DEST, WARD) if ('eobj', site) in b.evflow.table.entity_of}


def finishes(b):
    return [p[5] for name, _, p in b.c.sent if name == 'EventFinish' and struct.unpack_from('<I', p)[0] == Q]


class MoogleEscort(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, ENV, clear=True)
        env.start()
        self.addCleanup(env.stop)
        timers = patch.object(ranges, 'TIMERS', False)
        timers.start()
        self.addCleanup(timers.stop)

    def request(self, b, action, seq, site, scene, npc=0, eobj=0, **fields):
        msg = ops(b)[-1]
        # Exact keys: no client-supplied guard state, arrival, victory or reward.
        self.assertEqual(msg, dict(type='quest-op', op=action, questId=Q, seq=seq, npc=npc,
                                   eobj=eobj, instance=site, scene=scene, result=1, ctx=msg['ctx'], **fields))

    def restoration(self, b, expected=1):
        fade, = after_finish_steps('scene', 152, discover=False)
        hits = [i for i, p in enumerate(b.c.sent) if p == (fade.name, fade.opcode, fade.payload)]
        self.assertEqual(len(hits), expected)
        self.assertTrue(all(i > 0 and b.c.sent[i - 1][0] == 'EventFinish' for i in hits))

    def test_profiles(self):
        import content_profiles as profiles
        for city in ('uldah', 'gridania', 'limsa'):
            with self.subTest(city=city), patch.dict(os.environ, {}, clear=True):
                kit.env(**profiles.resolve({profiles.SELECTOR: city + '-escort'}))
                b = make(0)
                self.assertTrue(flow._available(b.evflow.plans, b.evflow.mirror, Q))
                stand(b, ISSUER)
                click(b, ISSUER)
                self.assertEqual(scenes(b), [0])
                self.assertFalse(ops(b))

    def test_gates_and_route_data(self):
        q = trial.load(Q)
        self.assertTrue(trial.moogle_route(q))
        for key in ENV:
            with self.subTest(key=key), patch.dict(os.environ, {key:'0'}):
                self.assertFalse(trial.moogle_enabled())
        for key, value in (('OF_QUEST_RANGE_FALLBACK', '0'), ('OF_QUEST_VARS_SEED', 'off'),
                           ('OF_QUEST_VARS_COMPLETE', 'first'), ('OF_QUEST_TRIAL', '66726')):
            with patch.dict(os.environ, {key:value}):
                self.assertFalse(trial.moogle_route(q))
        wrong = copy.deepcopy(q)
        wrong['steps'][4]['targetEobj'][0]['levelRow'] = WARD
        self.assertFalse(trial.moogle_route(wrong))
        wrong = copy.deepcopy(q)
        wrong['steps'][7]['interactions'] = [{'headScene':66}]
        self.assertFalse(trial.moogle_route(wrong))
        for options in ({'level':49}, {'previous':()}):
            b = make(0, **options)
            stand(b, ISSUER)
            click(b, ISSUER)
            self.assertFalse(scenes(b) or ops(b))
        with patch.dict(os.environ, {'OF_MOOGLE_ESCORT':'0'}):
            b = make(4)
            stand(b, DEST)
            click(b, DEST)
            self.assertFalse(scenes(b) or ops(b) or projected(b))

    def test_offer_and_guide(self):
        b = make(0)
        stand(b, ISSUER)
        for args in ((), (0,), (1, 1)):
            click(b, ISSUER)
            ret(b, 0, *args, qid=Q)
            self.assertFalse(ops(b))
        self.assertEqual(scenes(b), [0, 0, 0])
        click(b, ISSUER)
        ret(b, 0, 1, qid=Q)
        self.request(b, 'accept', 0, ISSUER, 0, npc=1000692)
        self.assertNotIn(1, scenes(b))
        reply(b, 0, reason='unavailable')
        self.assertNotIn(1, scenes(b))
        click(b, ISSUER)
        ret(b, 0, 1, qid=Q)
        reply(b, 1)
        self.assertEqual(scenes(b)[-1], 1)
        ret(b, 1, qid=Q)
        self.assertEqual(active(b), 1)
        stand(b, GUIDE)
        click(b, GUIDE)
        ret(b, 2, qid=Q)
        self.request(b, 'talk', 1, GUIDE, 2, npc=1008275)
        reply(b, 2)
        self.assertEqual(active(b), 2)
        self.assertEqual(len(ops(b)), 3)
        self.assertNotIn(Q, b.evflow.open)

    def test_box_then_follow_then_ward(self):
        b = make(2)
        move(b, OUTSIDE)
        crossing(b)
        crossing(b, 4516239)
        # Two unhandled client starts still require their safety finishes.
        self.assertEqual(len(finishes(b)), 2)
        self.assertFalse(scenes(b) or ops(b))
        move(b, INSIDE)
        crossing(b)
        move(b, INSIDE)
        self.assertEqual(scenes(b), [3])
        self.assertIn(Q, b.evflow.open)
        self.assertFalse(ops(b))
        ret(b, 3, qid=Q)
        self.request(b, 'range', 2, RANGE, 3, levelRow=RANGE, listener=5000000, territory=152, source='server-pos')
        self.restoration(b, 0)
        reply(b, 3)
        self.restoration(b)
        self.assertEqual(active(b), 3)
        stand(b, START)
        click(b, START)
        ret(b, 8, qid=Q)
        self.request(b, 'talk', 3, START, 8, npc=1008276)
        self.assertFalse(projected(b))
        reply(b, 4)
        self.assertEqual(projected(b), {DEST})
        stand(b, DEST)
        click(b, DEST, b.evflow.table.entity_of['eobj', DEST])
        self.request(b, 'interact', 4, DEST, 0, eobj=2003347)
        self.assertEqual(scenes(b), [3, 8])
        reply(b, 5)
        self.assertFalse(projected(b))
        ret(b, 9, qid=Q)
        self.assertEqual(finishes(b)[-1], 1)
        stand(b, CONTACT)
        click(b, CONTACT)
        ret(b, 20, qid=Q)
        self.request(b, 'talk', 5, CONTACT, 20, npc=1008277)
        reply(b, 6)
        self.assertEqual(projected(b), {WARD})
        stand(b, WARD)
        click(b, WARD, b.evflow.table.entity_of['eobj', WARD])
        ret(b, 25, qid=Q)
        self.assertEqual(scenes(b)[-1], 24)
        ret(b, 24, qid=Q)
        self.assertEqual(scenes(b), [3, 8, 9, 20, 24, 25])
        self.assertEqual(len(ops(b)), 4)
        ret(b, 25, qid=Q)
        self.request(b, 'interact', 6, WARD, 25, eobj=2003046)
        reply(b, 7)
        self.restoration(b, 2)
        self.assertEqual(active(b), 7)
        self.assertFalse(projected(b))
        self.assertEqual(finishes(b)[2:], [1] * 5)
        self.assertNotIn(Q, b.evmirror.completed)
        self.assertFalse([m for m in b.link.msgs if m.get('type', '').startswith('duty-')])

    def test_wait_loss_retry_and_stale_receipts(self):
        b = make(4)
        stand(b, DEST)
        click(b, DEST)
        pending, = ops(b)
        for kw in ({'op':'escort-retry'}, {'slot':1}, {'ctx':pending['ctx']+1}, {'entry':entry(7, Q)},
                   {'accepted':False}, {'entry':entry(5, Q+1)}, {'cleared':True}, {'completeFlag':True},
                   {'reward':{'gil':1}}, {'updated':[entry(7, Q)]}, {'entry':dict(entry(5, Q), vars=[0])}):
            reply(b, 5, **kw)
        ret(b, 9, qid=Q)
        click(b, DEST)
        self.assertFalse(scenes(b))
        self.assertEqual(ops(b), [pending])
        self.assertEqual(active(b), 4)
        reply(b, 0, reason='escort-waiting')
        ret(b, 10, qid=Q)
        click(b, DEST)
        reply(b, 0, reason='escort-lost')
        ret(b, 10, qid=Q)
        click(b, DEST)
        reply(b, 0, reason='too-far')
        self.assertEqual(scenes(b), [10, 10])
        stand(b, START)
        click(b, START)
        self.request(b, 'escort-retry', 4, START, 17, npc=1008276)
        reply(b, 0, reason='escort-active')
        click(b, START)
        reply(b, 5)
        self.assertEqual(scenes(b), [10, 10])
        reply(b, 4)
        self.assertEqual(scenes(b), [10, 10, 17])
        ret(b, 17, qid=Q)
        answer(b, pending, questId=Q, entry=entry(5, Q))
        self.assertEqual(active(b), 4)
        self.assertEqual(len(ops(b)), 5)
        self.assertNotIn(Q, b.evflow.open)

    def test_sites_and_wrong_carriers(self):
        for seq, site, actor in ((0, ISSUER, 1000692), (1, GUIDE, 1008275), (3, START, 1008276),
                                 (4, START, 1008276), (4, DEST, 2003347), (5, CONTACT, 1008277), (6, WARD, 2003046)):
            with self.subTest(seq=seq, site=site):
                b = make(seq)
                stand(b, site)
                x, y, z = b.pos
                b.pos = x, y+6.05, z
                click(b, site)
                b.pos = x, y, z
                click(b, site, (1 << 32) | actor)
                click(b, site, (2 << 32) | site)
                with patch.object(b.a, 'territory', 140):
                    click(b, site)
                with patch.object(b, 'zoning', True):
                    click(b, site)
                if site in (DEST, WARD):
                    click(b, DEST if site == WARD else WARD)
                    click(b, 4517325)
                    self.assertFalse(station.quest_for_object(b.evflow, actor))
                if seq:
                    b.evmirror.active[Q]['vars'][0] = 1
                    click(b, site)
                    b.evmirror.active[Q]['vars'][0] = 0
                    b.evmirror.completed.discard(66725)
                    click(b, site)
                self.assertFalse(scenes(b) or ops(b))
                self.assertNotIn(Q, b.evflow.open)

    def test_cancellation_and_timeout_restore(self):
        b = make(2)
        move(b, INSIDE)
        b.pos = OUTSIDE
        ret(b, 3, qid=Q)
        self.assertFalse(ops(b))
        self.restoration(b)
        move(b, OUTSIDE)
        move(b, INSIDE)
        self.assertEqual(scenes(b), [3, 3])
        ret(b, 3, status=1, qid=Q)
        self.restoration(b, 2)
        self.assertFalse(ops(b))
        b = make(6)
        stand(b, WARD)
        click(b, WARD)
        ret(b, 24, status=1, qid=Q)
        self.restoration(b, 0)
        click(b, WARD)
        ret(b, 24, qid=Q)
        ret(b, 25, 1, qid=Q)
        self.assertFalse(ops(b))
        self.restoration(b)
        click(b, WARD)
        ret(b, 24, qid=Q)
        ret(b, 25, qid=Q)
        reply(b, 0, reason='wrong-step')
        self.restoration(b, 2)
        click(b, WARD)
        ret(b, 24, qid=Q)
        ret(b, 25, qid=Q)
        b._events_apply(b.evflow.expire(float('inf')))
        reply(b, 7)
        self.restoration(b, 3)
        self.assertEqual(active(b), 6)
        self.assertNotIn(Q, b.evflow.open)

    def test_no_duty_or_reward_fallthrough(self):
        for seq in (7, 8, 255):
            b = make(seq)
            for site in (WARD, DEST, CONTACT, START):
                stand(b, site)
                click(b, site)
            ret(b, 66, 1, qid=Q)
            self.assertFalse(scenes(b) or ops(b) or projected(b))
            self.assertEqual(active(b), seq)
            self.assertNotIn(Q, b.evmirror.completed)


if __name__ == '__main__':
    unittest.main()
