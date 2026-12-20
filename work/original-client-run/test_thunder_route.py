"""69421 front-end integration. Synthetic character and mock link only, no client or victory injection."""
import copy
import os
import struct
import unittest
from unittest.mock import patch

import content_profiles as profiles
import duty_finder as finder
import duty_test_kit as kit
import event_flow as events
import event_packets as ep
import quest_trial as trials
import range_flow as ranges
from test_sastasha_quest import entry, flow, scenes

Q, SITE, RANGE = 69421, 4841613, 8361398
INSIDE = (197.8656, -27.6116, -221.8607)
OUTSIDE = (INSIDE[0] + 14, *INSIDE[1:])
WIRE = frozenset(('spawnid', 'acs-late', 'finder', 'finder-929', 'finder-only-77'))
SW = dict(OF_QUEST_TRIAL=str(Q), OF_DUTY='1', OF_DUTY_COMBAT='1', OF_DUTY_THUNDER_TRIAL='1',
          OF_QUEST_RANGE='1', OF_QUEST_RANGE_FALLBACK='1', OF_SCENES_NEW='1')
ENV = dict(SW, OF_EVENTS='1', OF_DUTY_WIRE=','.join(sorted(WIRE)), OF_DUTY_FINDER_TIMEOUT_S='0')


def sync(b, seq, quest=Q):
    active = [dict(entry(seq, quest), flags=0, acceptJob=7)] if seq else []
    b.on_rules(dict(type='quest-state', active=active, completed=[66984], attuned=[], level=50, jobId=7))


def bridge(seq, quest=Q):
    b = kit.bridge(152)
    b.rules_player = 'synthetic'
    b.c.zs.chara['level'] = 50
    kit.spawn(b)
    b._events_start()
    sync(b, seq, quest)
    return b


def played(b):
    return [struct.unpack_from('<H', data, 12)[0] for name, _, data in b.c.sent if name == 'EventPlay']


def requests(b):
    return [m for m in b.link.msgs if m['type'] in ('quest-op', 'duty-op')]


def respond(b, scene, *params, status=0):
    values = [*params, 0xffffffff, 1]  # Two existing quest trailer words can both be non-zero.
    op = next(code for cap, code, _ in ep.EVENT_RETURN if cap >= len(values))
    b._events_client(op, ep.encode_client(op, (Q, scene, status, values)))


def move(b, where):
    b.pos = where
    ranges.on_pos(b, where, 100.0)


def crossing(b, quest=Q, site=RANGE, point=INSIDE):
    b._events_client(ranges.C_WITHIN, struct.pack('<II3f', site, quest, *point) + bytes(4))


def answer(b, op, stage, accepted=True, **extra):
    msg = dict(type='quest-result', ctx=op['ctx'], questId=Q, op=op['op'], slot=0, accepted=accepted,
               entry=entry(stage, Q) if accepted and stage else None, cleared=accepted and not stage,
               completeFlag=accepted and not stage, updated=[])
    b.on_rules(dict(msg, **extra))


def queue(b, *cfcs):
    p = bytearray(40)
    struct.pack_into('<%dH' % len(cfcs), p, 0x1a, *cfcs)
    return finder.on_client(b, finder.C_QUEUE_DUTIES, p, WIRE)


class ThunderRoute(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, ENV, clear=True)
        env.start()
        self.addCleanup(env.stop)
        timers = patch.object(ranges, 'TIMERS', False)
        timers.start()
        self.addCleanup(timers.stop)

    def test_guard_and_source(self):
        data = trials.load(Q)
        self.assertTrue(trials.thunder_route(data))
        for key in SW:
            with self.subTest(key=key), patch.dict(os.environ, {key: '0'}):
                self.assertFalse(trials.thunder_route(data))
                self.assertFalse(finder._allowed_selection(WIRE, (77,)))
        for stage, key, value in ((4, 'rangeLevelRow', 4841611), (5, 'dutyClearCfcId', 77),
                                  (6, 'arrivalTerritory', 374), (1, 'targetEnpc', [])):
            bad = copy.deepcopy(data)
            bad['steps'][stage][key] = value
            self.assertFalse(trials.thunder_route(bad))
        with patch.dict(os.environ, OF_QUEST_TRIAL='169421', OF_THUNDER_REPLAY='1'):
            self.assertFalse(trials.thunder_enabled())
            self.assertFalse(flow(152, 0, [66984], 50, Q).plans.get(Q))

    def test_missing_dependencies_and_travel(self):
        read = open

        def missing_model(path, *args, **kw):
            if os.path.basename(path) == 'bnpc-models-trials.json':
                raise FileNotFoundError(path)
            return read(path, *args, **kw)

        for guard in (patch.dict(os.environ, OF_NO_TRAVEL='1'),
                      patch.object(trials, 'open', missing_model, create=True)):
            with guard:
                self.assertFalse(trials.thunder_route(trials.load(Q)))
                f = flow(152, 0, [66984], 50, Q)
                self.assertFalse(f.plans.get(Q))
                self.assertFalse(f.scene_docs.get(Q))
                self.assertFalse(scenes(f.on_talk((1 << 32) | SITE, Q)))

    def test_issuer_visibility(self):
        # The unmodified NPC placement lacks this trial among its quest gates.
        for seq, prereqs, expected in ((0, [], False), (0, [66984], True), (255, [66984], True)):
            f = flow(152, seq, prereqs, 50, Q)
            n = f.table.by_instance[SITE]
            before = list(n['spawn']['questIds'])
            x, _, z = n['position']
            events.spawn_batch(f.table, f.mirror, events.SimpleAlloc(), plans=f.plans,
                               origin=(x, z), radius=3)
            self.assertEqual(('npc', SITE) in f.table.entity_of, expected)
            self.assertEqual(n['spawn']['questIds'], before)
            if expected:
                aid = f.table.entity_of['npc', SITE]
                self.assertEqual(scenes(f.on_talk(aid, Q)), [20 if seq else 0])

    def test_offer_preconditions_and_cancel(self):
        target = (1 << 32) | SITE
        for level, prior in ((49, [66984]), (50, [])):
            f = flow(152, 0, prior, level, Q)
            self.assertFalse(scenes(f.on_talk(target, Q)))
        f = flow(152, 0, [66984], 50, Q)
        f.mirror.apply_entry(entry(1, 66985))
        self.assertFalse(scenes(f.on_talk(target, Q)))
        f = flow(152, 0, [66984], 50, Q)
        for bad in ([], [1], [0, 0, 0], [True, 0, 0], [1, 2, 0, 0]):
            self.assertEqual(scenes(f.on_talk(target, Q)), [0])
            self.assertFalse(f.on_scene_return(Q, 0, 0, bad).rules)
            self.assertFalse(f.open)
        self.assertEqual(scenes(f.on_talk(target, Q)), [0])
        self.assertEqual(scenes(f.on_scene_return(Q, 0, 0, [1, 0, 0])), [1])
        self.assertFalse(f.on_scene_return(Q, 1, 53, []).rules)
        self.assertFalse(f.open)

    def test_dialogue(self):
        b = bridge(0)
        f = b.evflow
        for seq, site, npc, scene in ((0, SITE, 1009097, 1), (1, 4867981, 1009098, 2),
                                      (2, 8361396, 1033555, 4), (3, 4841604, 1009119, 6)):
            wrong = 4867981 if not seq else SITE
            self.assertFalse(scenes(f.on_talk((1 << 32) | wrong, Q)))
            self.assertEqual(scenes(f.on_talk((1 << 32) | site, Q)), [scene if seq else 0])
            if not seq:
                respond(b, 0, 1)
                self.assertEqual(played(b), [1])
                self.assertFalse(requests(b))
                respond(b, 0, status=53)
            respond(b, scene)
            req = requests(b)[-1]
            self.assertEqual((req['op'], req['seq'], req['instance'], req['npc'], req['scene'], req['result']),
                             ('talk' if seq else 'accept', seq, site, npc, scene, 1))
            respond(b, scene, status=53)
            self.assertFalse(scenes(f.on_talk((1 << 32) | site, Q)))
            answer(b, req, seq+1, ctx=req['ctx']+99)
            self.assertIn(Q, f.open)
            answer(b, req, seq+1)
            self.assertFalse(f.open)
            self.assertEqual(f.mirror.active[Q]['seq'], seq+1)
        self.assertEqual(len(requests(b)), 4)
        self.assertFalse(f.thunder_arrival())
        self.assertFalse(scenes(f.on_talk((1 << 32) | SITE, Q)))

    def test_range_and_registration(self):
        b = bridge(4)
        crossing(b)
        move(b, OUTSIDE)
        move(b, (INSIDE[0], INSIDE[1]+4.1, INSIDE[2]))
        self.assertFalse(requests(b))
        self.assertFalse(played(b))
        self.assertFalse(queue(b, 77))
        move(b, INSIDE)
        move(b, INSIDE)
        crossing(b)
        self.assertTrue(b.evflow.using_cutscene_hold())
        self.assertEqual(played(b), [11])
        respond(b, 12)  # No out-of-order advance.
        respond(b, 11)
        respond(b, 11, status=53)
        self.assertFalse(requests(b))
        self.assertEqual(played(b), [11, 12])
        respond(b, 12)
        req, = requests(b)
        self.assertEqual(req, dict(type='quest-op', questId=Q, seq=4, op='range', scene=12, listener=5000000,
                                   levelRow=RANGE, instance=RANGE, source='server-pos', npc=0,
                                   territory=152, ctx=req['ctx'], result=1))
        self.assertFalse(queue(b, 77))
        respond(b, 12)
        answer(b, req, 6)  # Even a matching context cannot skip the duty.
        self.assertEqual(b.evmirror.active[Q]['seq'], 4)
        answer(b, req, 5)
        answer(b, req, 5)
        move(b, INSIDE)
        self.assertFalse(b.evflow.open)
        self.assertEqual(requests(b), [req])
        self.assertFalse(b.evflow.thunder_arrival())
        self.assertFalse(queue(b, 2))
        self.assertFalse(queue(b, 77, 77))
        self.assertFalse(queue(b, 77, 2))
        self.assertTrue(queue(b, 77))
        self.assertFalse(queue(b, 77))
        self.assertEqual(requests(b)[-1], dict(type='duty-op', ctx=finder.FINDER_CTX, op='register', cfc=77))
        ready = dict(type='duty-result', ctx=finder.FINDER_CTX, op='register', accepted=True, action='ready', cfc=77)
        self.assertTrue(finder.on_result(b, ready, WIRE))
        self.assertTrue(finder.on_client(b, finder.C_929, bytes([1])+bytes(7), WIRE))
        self.assertEqual(requests(b)[-1]['answer'], 'withdraw')
        self.assertTrue(queue(b, 77))
        self.assertTrue(finder.on_result(b, ready, WIRE))
        self.assertTrue(finder.on_client(b, finder.C_929, bytes(8), WIRE))
        self.assertEqual(requests(b)[-1]['answer'], 'commence')
        self.assertEqual([r['op'] for r in requests(b)], ['range', 'register', 'commence', 'register', 'commence'])
        self.assertEqual(b.evmirror.active[Q]['seq'], 5)
        self.assertFalse(b.evflow.thunder_arrival())
        self.assertFalse(scenes(b.evflow.on_talk((1 << 32) | SITE, Q)))

    def test_range_repeat_and_control(self):
        b = bridge(4)
        b.evmirror.active[Q]['vars'][0] = 1
        move(b, INSIDE)
        b.evmirror.active[Q]['vars'][0] = 0
        with patch.dict(os.environ, OF_DUTY_THUNDER_TRIAL='0'):
            crossing(b)
            move(b, INSIDE)
            self.assertFalse(played(b))
        move(b, INSIDE)
        respond(b, 11, status=53)
        move(b, INSIDE)
        self.assertEqual(played(b), [11])
        move(b, OUTSIDE)
        move(b, INSIDE)
        respond(b, 11)
        respond(b, 12, 1)
        self.assertFalse(requests(b))
        self.assertFalse(b.evflow.open)
        move(b, OUTSIDE)
        move(b, INSIDE)
        respond(b, 11)
        respond(b, 12)
        req, = requests(b)
        answer(b, req, None, accepted=False)
        self.assertFalse(b.evflow.open)
        self.assertEqual(b.evmirror.active[Q]['seq'], 4)
        move(b, OUTSIDE)
        move(b, INSIDE)
        sync(b, 3)
        respond(b, 11)
        self.assertFalse(b.evflow.open)
        self.assertEqual(requests(b), [req])
        control = bridge(6, 65628)
        pt = next(r for r in ranges.RangeTable.load().rows if r['questId'] == 65628 and r['levelRow'] == 4195892)
        crossing(control, 65628, 4195892, pt['centre'])
        self.assertEqual([(x['questId'], x['op'], x['source']) for x in requests(control)], [(65628, 'range', 'client')])

    def test_finder_limits(self):
        self.assertTrue(finder._allowed_selection(WIRE, (77,)))
        for wrong in (WIRE - {'finder-929'}, WIRE | {'finder-auto'}, WIRE | {'finder-797'}, WIRE | {'finder-only-3'}):
            self.assertFalse(finder._allowed_selection(wrong, (77,)))
        self.assertTrue(finder._allowed_selection({'finder-929', 'finder-only-3'}, (3,)))
        self.assertTrue(finder._allowed_selection({'finder'}, (2, 3)))
        b = bridge(5)
        with patch.object(b.evflow.table, 'territory', 374):
            self.assertFalse(queue(b, 77))
        with patch.object(b, 'zoning', True):
            self.assertFalse(queue(b, 77))
        self.assertFalse(requests(b))

    def test_profile_and_content_refresh(self):
        options = profiles.resolve({profiles.SELECTOR: 'thunder-check'})
        with patch.dict(os.environ, dict(options, OF_DUTY_FINDER_TIMEOUT_S='0', OF_EVENTS='1'), clear=True):
            issuer = bridge(0)
            issuer.on_client_ipc(766, struct.pack('<QI4x', (1 << 32) | SITE, Q))
            self.assertEqual(played(issuer), [0])
            respond(issuer, 0, 1)
            self.assertFalse(requests(issuer))
            respond(issuer, 1)
            self.assertEqual([msg['op'] for msg in requests(issuer)], ['accept'])

            b = bridge(4)
            refresh = []
            b.link.request_content = refresh.append
            b._content_owner = object()
            b._content_rows = frozenset()
            move(b, INSIDE)
            respond(b, 11)
            respond(b, 12)
            req, = requests(b)
            self.assertFalse(refresh)
            answer(b, req, 5)
            self.assertEqual(refresh, [b])
            self.assertFalse(b._content_rows)
            b._apply_content_list(dict(type='duty-result', action='state', op='list',
                                       accepted=True, unlocked=[dict(cfc=77)]))
            self.assertEqual(b._content_rows, frozenset({20022}))
            for choice in (2, 77):
                payload = bytearray(40)
                struct.pack_into('<H', payload, 0x1a, choice)
                b.on_client_ipc(finder.C_QUEUE_DUTIES, payload)
            self.assertEqual(requests(b), [req, dict(type='duty-op', ctx=finder.FINDER_CTX, op='register', cfc=77)])
            b.on_rules(dict(type='duty-result', ctx=finder.FINDER_CTX, op='register', accepted=True,
                            action='ready', cfc=77))
            self.assertEqual(finder.state(b), finder.READY)
            b.on_client_ipc(finder.C_929, bytes(8))
            self.assertEqual(requests(b)[-1], dict(type='duty-op', ctx=finder.FINDER_CTX,
                                                   op='commence', answer='commence'))
            self.assertEqual(b.evmirror.active[Q]['seq'], 5)

    def test_host_return_then_report(self):
        # Independent host-provided stage on reconnect. This test never asks for a win.
        b = bridge(6)
        sync(b, 6)
        self.assertEqual(played(b), [18])
        self.assertEqual(b.evflow.open[Q].arg, 152)
        respond(b, 18, status=53)
        self.assertFalse(requests(b))
        with patch.object(b.evflow.table, 'territory', 374):
            self.assertFalse(b.evflow.thunder_arrival())
        self.assertEqual(scenes(b.evflow.thunder_arrival()), [18])
        respond(b, 18, 1)
        self.assertFalse(requests(b))
        self.assertEqual(scenes(b.evflow.thunder_arrival()), [18])
        respond(b, 18)
        respond(b, 18, status=53)
        req, = requests(b)
        self.assertEqual(req, dict(type='quest-op', op='scene-finished', questId=Q, seq=6, scene=18, result=1,
                                   npc=0, listener=5020000, territory=152, instance=374, ctx=req['ctx']))
        answer(b, req, 255)
        self.assertFalse(b.evflow.thunder_arrival())
        for bad in ([], [0], [1, 1]):
            self.assertEqual(scenes(b.evflow.on_talk((1 << 32) | SITE, Q)), [20])
            respond(b, 20, *bad)
            self.assertEqual(requests(b), [req])
        self.assertEqual(scenes(b.evflow.on_talk((1 << 32) | SITE, Q)), [20])
        respond(b, 20, 1, 0xffffffff)
        complete = requests(b)[-1]
        self.assertEqual((complete['op'], complete['seq'], complete['scene'], complete['choice'], complete['result']),
                         ('complete', 255, 20, -1, 1))
        answer(b, complete, None)
        self.assertIn(Q, b.evmirror.completed)
        self.assertNotIn(Q, b.evmirror.active)
        self.assertFalse(scenes(b.evflow.on_talk((1 << 32) | SITE, Q)))


if __name__ == '__main__':
    unittest.main()
