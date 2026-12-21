"""No sockets or saves. Exercise the installed event path with independent journal mirrors."""
from collections import Counter, defaultdict
from copy import deepcopy
import os
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import event_flow as ev
import msq_runtime as rt
import quest_trial
import station_flow


SWITCHES = dict.fromkeys((*rt.GATES, 'OF_QUEST_EOBJ', 'OF_QUEST_EOBJ_SPAWN'), '1')
NPC_DIR = rt.DIRECTORY.parents[1] / 'npcs'


def plans_for_test():
    plans = ev.QuestPlans({'quests': []}, scenes_new=True)
    quest_trial.apply(plans)
    return plans


def stage_entry(plans, q, seq):
    entry = dict(quest=q, seq=seq, slot=1, vars=[0]*6)
    stage = plans.msq_runtime.stages[q, seq]
    if seq == 6 and q == 69929:
        entry.update(counters={'UI8CL': 1}, vars=[0, 0, 1, 0, 0, 0])
    if seq == 255 and 'objectives' in stage:
        counts = {t['reportCounter']: t['quantity'] for t in stage['objectives'] if t['item']}
        entry.update(counters=counts, vars=list(ev.quest_vars(counts)))
    if stage.get('batchItem') or any('eventItem' in v for v in stage['sites']):
        held = len(stage['sites']) if stage['op'] == 'deliver' else 1
        entry.update(counters={'UI8BH': held}, vars=[0, held << 4, 0, 0, 0, 0])
    if 'batchDelivery' in stage:
        var, count, _ = stage['batchDelivery']
        entry.update(counters={var:count}, vars=list(ev.quest_vars({var:count})))
    if 'batchCollection' in stage:
        var, count, _ = stage['batchCollection']
        counts = {var: count} if count else {}
        entry.update(counters=counts, vars=list(ev.quest_vars(counts)))
    if 'batchSelection' in stage:
        var, count = stage['batchSelection']
        entry.update(counters={var:count}, vars=list(ev.quest_vars({var:count})))
    if q == 68022 and seq in (3, 255):
        counts = {'UI8BL': 1}
        if seq == 255:
            counts['UI8BH'] = 1
        entry.update(counters=counts, vars=list(ev.quest_vars(counts)))
    return entry


def stage_flow(plans, table, q, seq=0):
    row = plans.msq_runtime.routes[q]
    done = set(row['previous'])
    if q in (67199, 69307):
        done.add(66236)
    if q == 69307:
        done.add(66031)
    if q == 69186 and seq == 255:
        done.add(68784)
    mirror = ev.QuestMirror()
    active = [stage_entry(plans, q, seq)] if seq else []
    mirror.apply_sync(dict(jobId=19, level=row['level'], classBlocked=[], completed=sorted(done),
                           active=active, dutyClears=row['clears']))
    flow = ev.EventFlow(table, plans, mirror, scene_docs=object())
    stage = plans.msq_runtime.stages[q, seq]
    if stage['sites']:
        flow.attune_position = tuple(stage['sites'][0]['position'])
    return flow


def click(flow, q, site):
    return flow.on_talk((1 << 32) | site['instance'], q)


def reply_args(op, i):
    if op in ('accept', 'deliver') and i == 0:
        return [1, 0, 0]
    if op == 'complete':
        return [1, 0, 0, 0]
    return [0, 0]


def placement(territory):
    return ev.NpcTable.load(str(NPC_DIR / ('%d.json' % territory)))


def answered(flow, req):
    """Isolated host-shaped fixture. This is a response check, not proof of a host grant."""
    q = req['questId']
    result = dict(type='quest-result', questId=q, ctx=req['ctx'], op=req['op'], accepted=True,
                  entry=None, slot=1, cleared=False, completeFlag=False, updated=[], reward=None)
    if req['op'] != 'complete':
        result['entry'] = stage_entry(flow.plans, q, flow.plans.next_seq(q, req['seq']))
        stage = flow.plans.msq_runtime.stages[q, req['seq']]
        if 'counter' in stage:
            seen = sorted([*flow.mirror.active[q].get('batchSeen', []), req['instance']])
            if len(seen) < len(stage['sites']):
                counts = dict(Counter(s['flag'] for s in stage['sites'] if 'flag' in s and s['instance'] in seen))
                if stage['counter']:
                    counts[stage['counter']] = len(seen)
                if 'batchDelivery' in stage:
                    var, amount, units = stage['batchDelivery']
                    counts[var] = amount - units * len(seen)
                elif stage['op'] == 'deliver':
                    counts['UI8BH'] = len(stage['sites']) - len(seen)
                if 'batchCollection' in stage:
                    var, count, instance = stage['batchCollection']
                    counts[var] = count + (int(instance in seen) if instance else len(seen))
                elif stage.get('batchItem'):
                    counts['UI8BH'] = 1
                if 'batchSelection' in stage:
                    var, count = stage['batchSelection']
                    counts[var] = count - len(seen)
                result['entry'].update(seq=req['seq'], vars=list(ev.quest_vars(counts)), batchSeen=seen,
                                       counters=counts)
        return result
    pay = flow.plans.msq_runtime.routes[q]['rewards']
    grants = list(pay['items'])
    if pay['optional']:
        grants.append(pay['optional'][req['choice']])
    drops = [dict(item=r['id'], qty=r['count']) for r in grants]
    changes = [dict(c=0, s=i, item=r['id'], qty=r['count'], hq=r['hq']) for i, r in enumerate(grants)]
    balance = 500 + pay['gil']
    if pay['gil']:
        changes.append(dict(c=2000, s=0, item=1, qty=balance, hq=False))
    loot = dict(type='inv-loot', source='quest', accepted=True, drops=drops, changed=changes, gil=balance)
    result.update(cleared=True, completeFlag=True, reward=dict(exp=0, gil=pay['gil'], items=drops, loot=loot))
    return result


class RubyLoginTest(unittest.TestCase):
    @mock.patch.dict(os.environ, OF_MSQ_BATCH='1', OF_DIVE='1', OF_FLIGHT='0', OF_WEATHER='0', clear=True)
    def test_ruby_login_uses_only_a_confirmed_dive_unlock(self):
        import zone_c as zc
        chara = dict(content_id=1, actor_id=0x10000001, name='fixture', race=1, tribe=1, gender=0,
                     level=63, class_id=19, pos=(0, 0, 0))
        args = SimpleNamespace(bridge=1, territory=613, weather=1, initzone_flags=0, spawn_timeout=0,
                               finish_opcodes=set(), skip={'Initialize2', 'ContainerInfo', 'UpdateClassInfo',
                                                           'PlayerStats', 'PrepareZoning'})
        for mounts in ('0', '1'):
            for reply, taught in ((None, False), ({}, False), ({'diveUnlocked': False}, False),
                                  ({'diveUnlocked': 'true'}, False), ({'diveUnlocked': 1}, False),
                                  ({'diveUnlocked': True}, True)):
                with self.subTest(mounts=mounts, reply=reply), mock.patch.dict(os.environ, OF_MOUNT_LIST=mounts):
                    state = None if reply is None else dict(reply, type='travel-state', mountOrders=[9])
                    link = SimpleNamespace(request_travel=mock.Mock(return_value=state))
                    packets = {}
                    z = SimpleNamespace(stage='init_sent', a=args, e3=mock.Mock(), L=mock.Mock(),
                                        zs=SimpleNamespace(chara=chara, opcode=lambda name: None),
                                        ipc=lambda name, payload: packets.update({name: payload}))
                    with mock.patch.object(zc.bf, 'LINK', link):
                        zc.ZoneConn.burst_a(z, 'offline lesson check')
                    link.request_travel.assert_called_once_with(10, receiver=z.e3)
                    expected = bytearray(zc.p_player_setup(chara))
                    if taught:
                        expected[0x363 + 340 // 8] |= 1 << (340 % 8)
                    if mounts == '1' and state:
                        expected[0x2cc + 1] |= 2  # Mount.Order 9 is independent of UnlockLink 340.
                    self.assertEqual(packets['PlayerSetup'], expected)


class MsqBatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = mock.patch.dict(os.environ, SWITCHES, clear=True)
        env.start()
        cls.addClassCleanup(env.stop)
        cls.plans = plans_for_test()
        cls.batch = cls.plans.msq_runtime

    def start(self, q=67146, seq=0):
        stage = self.batch.stages[q, seq]
        site, = stage['sites']
        flow = stage_flow(self.plans, placement(site['territory']), q, seq)
        return flow, site

    def play(self, flow, q, site, op, answers=None, ctx=1):
        if op == 'arrival':
            flow.player_id = 0x10000001
            if 'halfHeight' in site:
                self.assertIsNone(self.batch.arrival(flow))
                flow.attune_position = tuple(site['position'])
                started = self.batch.arrival(flow, within=True)
            else:
                started = flow.plans.msq_runtime.arrival(flow)
            self.assertIsNotNone(started, (q, site['territory']))
        elif op in ('say', 'probe'):
            flow.player_id = 0x10000001
            value = 'test ' + site['sayText'] if op == 'say' else site['probeItem']
            started = self.batch.signal(flow, op, value, 10 if op == 'say' else None)
            self.assertIsNotNone(started, (q, site['instance']))
        else:
            started = click(flow, q, site)
        if 'eventAction' in site:
            self.assertEqual([p[0] for p in started.packets], ['EventStart'])
            begin, = started.rules
            expected = dict(type='quest-op', ctx=ctx, op='wait-begin', questId=q, npc=0,
                            seq=flow.mirror.active[q]['seq'], instance=site['instance'], eventAction=site['eventAction'])
            expected[site['kind']] = site['actor']
            self.assertEqual(begin, expected)
            cast = flow.on_rules(dict(type='quest-result', ctx=ctx, questId=q, op='wait-begin',
                                      accepted=True, waitNonce='a'*32))
            self.assertEqual([p[0] for p in cast.packets], ['ActorControl'])
            session = flow.open[q]
            with mock.patch.object(rt.time, 'monotonic', return_value=session.ctx['msq_due']):
                played = station_flow.cast_finish(flow, session)
            if not site['scenes']:
                self.assertEqual((site['eventAction'], op), (56, 'interact'))
                self.assertEqual([p[0] for p in played.packets], ['ActorControl'])
                req, = played.rules
                self.assertFalse({'scene', 'scenes', 'cutsceneDone'} & set(req))
                return req
            self.assertEqual([p[0] for p in played.packets], ['ActorControl', 'EventPlay'])
            self.assertFalse(played.rules)
        else:
            self.assertEqual([p[0] for p in started.packets], ['EventStart', 'EventPlay'], (q, started.notes))
            self.assertFalse(started.rules)
        for i, scene in enumerate(site['scenes']):
            args = answers[i] if answers else reply_args(op, i)
            if not answers:
                if scene == site.get('selectScene'):
                    args = [site['selectItem'], 0, 0]
                elif i == 0 and ('eventItem' in site or 'tradeItems' in site or site.get('prompt') == 'flag' or op == 'depart'):
                    args = [1, 0, 0]
                elif 'rewardScene' in site and scene != site['rewardScene']:
                    args = [0, 0]
            result = flow.on_scene_return(q, scene, 0, args)
            if i + 1 < len(site['scenes']):
                self.assertEqual([p[0] for p in result.packets], ['EventPlay'], (q, result.notes))
                self.assertFalse(result.rules)
                if op == 'complete' and 'rewardScene' not in site:
                    import struct
                    data = result.packets[0][2]
                    self.assertEqual(data[0x18], 2)
                    self.assertEqual(struct.unpack_from('<II', data, 0x1c), tuple(args[:2]))
        self.assertFalse(result.packets, (q, result.notes))
        self.assertEqual(len(result.rules), 1, (q, result.notes))
        return result.rules[0]

    def test_manifest_and_gates(self):
        rows = rt.load_manifest(rt.DIRECTORY)
        self.assertEqual(len(rows), 724)
        self.assertEqual(set(rows) - {66726}, self.plans.quests.keys())
        self.assertNotIn(66726, self.batch)
        self.assertFalse(rt.apply(self.plans))
        with mock.patch.object(rt, 'INDEX_SHA256', '0'*64), self.assertRaises(ValueError):
            rt.load_manifest(rt.DIRECTORY)
        for key in rt.GATES:
            with mock.patch.dict(os.environ, {key: '0'}):
                self.assertFalse(rt.apply(ev.QuestPlans({'quests': []}, scenes_new=True)))
                self.assertFalse(rt.enabled())
        with mock.patch.dict(os.environ, {'OF_QUEST_TRIAL': '69312,67146,66726'}):
            self.assertNotIn(69312, quest_trial.ids())
            self.assertNotIn(67146, quest_trial.ids())

    def test_territory_and_local_range_are_disjoint(self):
        flow, site = self.start(68018, 3)
        flow.player_id = 0x10000001
        x, y, z = site['position']
        self.assertIsNone(self.batch.arrival(flow))
        for pos in ((x+15.01,y,z), (x,y+13.01,z), (x,y-13.01,z), (x+11,y,z-11)):
            flow.attune_position = pos
            self.assertIsNone(self.batch.arrival(flow, within=True))
        flow.attune_position = (x+14, y+12, z)
        self.assertIsNotNone(self.batch.arrival(flow, within=True))
        self.assertEqual(flow.open[68018].arg, 6829506)
        self.assertEqual(flow.open[68018].ev_type, ev.ep.EVENT_TYPE['WithinRange'])
        self.assertIsNone(self.batch.arrival(flow, within=True))
        flow.open.clear()
        self.assertIsNone(self.batch.arrival(flow, within=True))
        flow.attune_position = (x+17,y,z)
        self.assertIsNone(self.batch.arrival(flow, within=True))
        flow.attune_position = (x,y,z)
        self.assertIsNotNone(self.batch.arrival(flow, within=True))
        for q, seq in ((67191,1), (67191,2)):
            flow, site = self.start(q,seq)
            flow.player_id = 0x10000001
            flow.attune_position = tuple(site['position'])
            self.assertIsNone(self.batch.arrival(flow, within=True))
            self.assertIsNotNone(self.batch.arrival(flow))
            self.assertEqual(flow.open[q].arg, site['territory'])

    def test_map_144_served_for_batch_only(self):
        data = str(NPC_DIR.parent)
        table = ev.NpcTable.load_runtime(data, 144)
        for q, seq in ((68504, 3), (68504, 255), (68505, 0)):
            site, = self.batch.stages[q, seq]['sites']
            self.assertEqual(site['territory'], 144)
            self.assertIn(site['instance'], table.by_instance)
        for gate in rt.GATES:
            self.assertIsNone(ev.NpcTable.runtime_path(data, 144, env={**SWITCHES, gate: '0'}))
        for zone in (250, 339, 340, 341, 388):
            self.assertIsNone(ev.NpcTable.runtime_path(data, zone, env=SWITCHES))

    def test_layout_contact_requires_exact_quest_and_instance(self):
        flow, site = self.start(70908, 3)
        table = flow.table
        n = table.by_instance[site['instance']]
        self.assertTrue(rt._same_actor(table, n, site))
        for change in (dict(layer=''), dict(spawn={'policy': 'standing'}), dict(handlers=[]),
                       dict(levelRow={'row': 11860975}), dict(evidence={}), dict(position=[0, 0, 0])):
            with self.subTest(change=change), mock.patch.dict(n, change):
                self.assertFalse(rt._same_actor(table, n, site))

    @mock.patch.dict(os.environ, OF_DIVE='1')
    def test_pinned_placements_and_actions(self):
        self.assertEqual(self._replay(), Counter(accept=723, talk=1204, interact=66, complete=643, wait=109,
                                                 arrival=51, deliver=24, say=7, probe=2))

    @mock.patch.dict(os.environ, OF_DIVE='1')
    def test_lamp_collectives_and_coda_contacts(self):
        routes = {68022, 68035, 68059, 68837, 70066, 70283, 70428}
        self.assertEqual(self._replay(only=routes), Counter(accept=7, talk=22, complete=7,
                                                           wait=2, probe=1))

    def test_ruby_lesson_requires_the_film_and_dive_option(self):
        q = 68020
        row = self.batch.routes[q]
        for seq, change in ((0, dict(instance=6873400)), (1, dict(scenes=[4], clips=[])),
                            (1, dict(move=dict(row['steps'][1]['sites'][0]['move'], pop=6841289))),
                            (255, dict(actor=1021614, instance=6873400, scenes=[9]))):
            edited = deepcopy(row)
            edited['steps'][seq if seq != 255 else -1]['sites'][0].update(change)
            with self.assertRaises(ValueError):
                rt._validate_row(edited)
        self.assertTrue(self.batch.eligible(self.start(q)[0].mirror, q))
        for seq in (1, 255):
            flow, site = self.start(q, seq)
            flow.current_mount = lambda: 0
            for target in (site, self.batch.stages[q, 255]['remount']):
                flow.attune_position = target['position']
                self.assertFalse(click(flow, q, target).rules or flow.open)
        with mock.patch.dict(os.environ, OF_DIVE='1'):
            self.assertEqual(self._replay(only={q}), Counter(accept=1, talk=1, complete=1))
            for reason in ('skip', 'cancel', 'mount', 'opt-out'):
                flow, site = self.start(q, 1)
                flow.current_mount = lambda: 0
                click(flow, q, site)
                if reason != 'skip':
                    self.assertFalse(flow.on_scene_return(q, 4, 0, [0, 0]).rules)
                if reason == 'mount':
                    flow.current_mount = lambda: 118
                with mock.patch.dict(os.environ, OF_DIVE='0' if reason == 'opt-out' else '1'):
                    result = flow.on_scene_return(q, 5, int(reason == 'cancel'), [0, 0])
                self.assertFalse(result.rules or flow.open)
                self.assertEqual(flow.mirror.active[q]['seq'], 1)

    @mock.patch.dict(os.environ, OF_DIVE='1')
    def test_ruby_remount_requires_yes_and_never_replaces_the_report(self):
        q = 68020
        flow, report = self.start(q, 255)
        guide = self.batch.stages[q, 255]['remount']
        plan = self.plans.step(q, 255)
        self.assertEqual([n['levelRow'] for n in plan['targetEnpc']], [6830042, 6873400])
        self.assertEqual(plan['scenes'], [7])
        self.assertIn(flow.table.by_instance[6873400], flow.table.visible(flow.mirror, self.plans))
        old = deepcopy(flow.mirror.active)
        for target in (report, guide):
            flow.attune_position = target['position']
            for value in (None, 118, 198, False):
                flow.current_mount = lambda: value
                self.assertFalse(click(flow, q, target).rules or flow.open)
            flow.current_mount = lambda: 0
            click(flow, q, target)
            flow.current_mount = lambda: 118
            self.assertFalse(flow.on_scene_return(q, target['scenes'][0], 0, [1, 0, 0]).rules or flow.open)
        flow.current_mount = lambda: 0
        for scene, status, args in ((9, 0, []), (9, 0, [0]), (9, 0, [1, 0]), (9, 1, [1]), (7, 0, [1])):
            start = click(flow, q, guide)
            self.assertEqual(ev.ep.decode_event_play(start.packets[1][2])['scene'], 9)
            self.assertFalse(flow.on_scene_return(q, scene, status, args+[1, 1]).rules or flow.open)
        req = self.play(flow, q, guide, 'remount', [[1, 0, 0]])
        self.assertEqual(req, dict(type='quest-op', questId=q, ctx=1, op='remount', seq=255, result=1,
                                   npc=1021614, instance=6873400, scene=9, scenes=[9]))
        echo = dict(type='quest-result', op='remount', questId=q, ctx=1, accepted=True, slot=1,
                    entry=dict(old[q], quest=q, counters={}))
        for bad in (dict(echo, completeFlag=True), dict(echo, reward=dict(mount=118)),
                    dict(echo, entry=dict(echo['entry'], seq=1)), dict(echo, op='complete')):
            self.assertTrue(flow.on_rules(bad).ignored_reply)
        self.assertEqual(flow.on_rules(echo).finished, [q])
        self.assertEqual(flow.mirror.active, old)
        flow.attune_position = report['position']
        self._replay_site(flow, q, 255, 'complete', report, 2)
        self.assertIn(q, flow.mirror.completed)

    def _ruby_bridge(self, seq):
        from bridge_front import BridgeConn
        b = object.__new__(BridgeConn)
        b.evflow, site = self.start(68020, seq)
        b.evmirror = b.evflow.mirror
        b.evflow.current_mount = lambda: getattr(b, 'ride_mount', 0)
        b.a, b.player, b.rules_player = SimpleNamespace(territory=613), 0x10000001, 'fixture'
        b.link = SimpleNamespace(conn=b, entered=dict(characterId=b.rules_player), send=mock.Mock())
        b.lock, b.L, b._events_apply, b._events_spawn = mock.MagicMock(), mock.Mock(), mock.Mock(), mock.Mock()
        b.c, b.send = SimpleNamespace(zs=SimpleNamespace(chara={}), ipc=mock.Mock()), mock.Mock()
        b.in_world, b.zoning, b.rot, b.travel_ctx = True, False, 0, {1: dict(op='other')}
        if seq == 1:
            req = self.play(b.evflow, 68020, site, 'talk')
            self.assertEqual((req['scenes'], req['cutsceneDone']), ([4, 5], [5]))
            reply = answered(b.evflow, req)
        else:
            guide = self.batch.stages[68020, seq]['remount']
            b.evflow.attune_position = guide['position']
            req = self.play(b.evflow, 68020, guide, 'remount', [[1, 0, 0]])
            reply = dict(type='quest-result', op='remount', questId=68020, ctx=req['ctx'], accepted=True,
                         slot=1, entry=stage_entry(self.plans, 68020, seq))
        loan = dict(type='travel-result', op='mount', accepted=True, mounted=118, order=-1, unlockedMount=0,
                    characterId='fixture', territory=613, ctx=req['ctx'], diving=seq==1,
                    waterMode='loan', waterState='dive' if seq==1 else 'foot')
        return b, reply, loan

    @mock.patch.dict(os.environ, OF_DIVE='1', OF_FLIGHT='0')
    def test_ruby_teaching_mount_waits_for_zone_finish_in_either_order(self):
        zone = dict(type='zone', characterId='fixture', territory=613)
        for early in (True, False):
            b, reply, loan = self._ruby_bridge(1)
            b.on_rules(loan)
            b.on_rules(dict(reply, ctx=42))
            self.assertFalse(hasattr(b, '_ruby_loan'))
            b.on_rules(reply)
            b.on_rules(loan)
            b.in_world, b.zoning = False, True
            b._e17_zone_change(zone, b'')
            if early:
                b.on_rules(loan)
            b._finish_zone_level()
            b.c.ipc.assert_not_called()
            b._travel_arrived()
            b.on_rules(loan)
            b._travel_arrived()
            self.assertEqual([c.args[0] for c in b.c.ipc.call_args_list], ['ActorControlSelf', 'Mount', 'Conditions'])
            self.assertEqual(struct.unpack_from('<HxxII', b.c.ipc.call_args_list[0].args[1]), (41, 340, 1))
            self.assertEqual(b.c.ipc.call_args.args[1][6], 8)
            self.assertEqual(b.ride_mount, 118)
            self.assertEqual(b.travel_ctx, {1: dict(op='other')})
            b.link.send.assert_not_called()

    @mock.patch.dict(os.environ, OF_DIVE='1', OF_FLIGHT='0')
    def test_ruby_loan_requires_the_same_owner_scene_and_zone(self):
        for fault in ('refused', 'other-zone', 'reselect', 'second-zone', 'abandoned'):
            b, reply, loan = self._ruby_bridge(1)
            b.on_rules(dict(reply, accepted=False, entry=None) if fault == 'refused' else reply)
            zone = dict(type='zone', characterId='fixture', territory=813 if fault=='other-zone' else 613)
            b._e17_zone_change(zone, b'')
            b.on_rules(loan)
            if fault == 'second-zone':
                b._e17_zone_change(zone, b'')
            if fault == 'reselect':
                b._reset_travel_sync()
            if fault == 'abandoned':
                b.evmirror.active.clear()
            b._travel_arrived()
            b.on_rules(loan)
            b.c.ipc.assert_not_called()
        b, reply, loan = self._ruby_bridge(255)
        b.on_rules(reply)
        for change in (dict(ctx=2), dict(accepted=False), dict(characterId='other'), dict(territory=813),
                       dict(mounted=198), dict(unlockedMount=118), dict(order=1), dict(diving=True),
                       dict(waterState='dive'), dict(ctx=True)):
            b.on_rules(dict(loan, **change))
        b.c.ipc.assert_not_called()
        b.on_rules(loan)
        b.on_rules(loan)
        self.assertEqual([c.args[0] for c in b.c.ipc.call_args_list], ['Mount'])
        self.assertEqual(b.ride_mount, 118)
        self.assertEqual(b.evmirror.active[68020]['seq'], 255)

    @mock.patch.dict(os.environ, OF_DIVE='1', OF_FLIGHT='0')
    def test_ruby_gate_moves_only_the_current_rider_and_preserves_other_conditions(self):
        for mounted in (0, 118):
            b, _, _ = self._ruby_bridge(1)
            b.ride_mount, b.cond_held = mounted, {1: 2}
            frame = dict(type='warp', territory=613, characterId='fixture', x=12, y=-130, z=34,
                         rot=-.7, reason='ruby gate', mounted=mounted, waterMode='gate', waterState='dive')
            for change in (dict(characterId='other'), dict(territory=813), dict(waterState='swim'),
                           dict(x=float('nan')), dict(mounted=118-mounted), dict(mounted=198)):
                b.on_rules(dict(frame, **change))
            with mock.patch.dict(os.environ, OF_DIVE='0'):
                b.on_rules(frame)
            b.send.assert_not_called()
            b.c.ipc.assert_not_called()
            for state, mask in (('dive', 8), ('foot', 0)):
                b.on_rules(dict(frame, waterState=state))
                self.assertEqual(b.send.call_args.args[0], 'ActorSetPos')
                self.assertEqual(struct.unpack_from('<3f', b.send.call_args.args[1], 8), (12, -130, 34))
                self.assertEqual(b.c.ipc.call_args.args[1][6], mask)
                self.assertEqual(b.cond_held[1], 2)
                self.assertEqual(b.ride_mount, mounted)
                self.assertEqual(b.c.zs.chara, dict(pos=(12, -130, 34), rot=-.7))

    def test_amaro_ride_requires_both_pinned_cylinders(self):
        q = 68840
        self.assertEqual(self._replay(only={q}), Counter(accept=1, talk=2, arrival=2, complete=1))
        row = self.batch.routes[q]
        for seq in (2, 3):
            stage = row['steps'][seq]
            self.assertNotIn('remount', stage)
            site, = stage['sites']
            self.assertNotIn('move', site)
            for bad in (dict(radius=7), dict(halfHeight=0), dict(radius=float('nan')),
                        dict(move=self.batch.stages[68018, 3]['sites'][0]['move']),
                        dict(fade=True), dict(clips=site['scenes']), dict(actor=5020000),
                        dict(instance=site['instance']+1), dict(position=[0, 0, 0])):
                with self.subTest(seq=seq, bad=bad), self.assertRaises(ValueError):
                    rt._validate_stage(q, dict(stage, sites=[dict(site, **bad)]))
            with self.assertRaises(ValueError):
                rt._validate_stage(q, dict(stage, seq=5-seq))
            with self.assertRaises(ValueError):
                rt._validate_stage(68018, stage)
            changed = deepcopy(row)
            changed['steps'][seq] = dict(seq=seq, op='blocked', sites=[], block='qualification-mount')
            with self.assertRaises(ValueError):
                rt._validate_row(changed)
        changed = deepcopy(row)
        changed['steps'][1]['sites'][0]['instance'] += 1
        with self.assertRaises(ValueError):
            rt._validate_row(changed)

    def test_amaro_arrival_checks_position_and_live_mount_twice(self):
        q = 68840
        for seq in (2, 3):
            flow, site = self.start(q, seq)
            flow.player_id = 0x10000001
            self.assertIsNone(self.batch.arrival(flow, within=True))
            flow.current_mount = lambda: mount
            for mount in (None, 0, 197, 198.0, '198', True):
                self.assertIsNone(self.batch.arrival(flow, within=True))
            mount = 198
            self.assertIsNone(self.batch.arrival(flow))
            x, y, z = site['position']
            r, h = site['radius'], site['halfHeight']
            outside = (x+r+.001, y, z)
            for pos in (outside, (x, y-h-.001, z), (x, y+h+.001, z), (x+.8*r, y, z-.8*r)):
                flow.attune_position = pos
                self.assertIsNone(self.batch.arrival(flow, within=True))
            for reason in ('dismount', 'outside', 'cancel', 'refused'):
                flow.attune_position = outside
                self.assertIsNone(self.batch.arrival(flow, within=True))
                flow.attune_position = (x+r-.001, y+h-.001, z)
                mount = 198
                self.assertIsNotNone(self.batch.arrival(flow, within=True))
                if reason == 'dismount':
                    mount = 0
                if reason == 'outside':
                    flow.attune_position = outside
                out = flow.on_scene_return(q, site['scenes'][0], int(reason == 'cancel'), [0, 0])
                if reason == 'refused':
                    req, = out.rules
                    out = flow.on_rules(dict(answered(flow, req), accepted=False, entry=None))
                self.assertFalse(out.rules or flow.open)
                self.assertEqual(flow.mirror.active[q]['seq'], seq)
                self.assertIsNone(self.batch.arrival(flow, within=True))

    def test_amaro_remount_echo_does_not_advance_or_reward(self):
        q = 68840
        for seq, npc, instance, scene in ((2, 1028945, 7921382, 5), (3, 1028946, 7921384, 12)):
            flow, marker = self.start(q, seq)
            guide = self.batch.stages[q, seq]['remount']
            self.assertEqual(self.plans.step(q, seq)['scenes'], marker['scenes'])
            self.assertEqual(self.plans.step(q, seq)['targetEnpc'], [
                dict(territoryId=813, levelRow=instance, enpcBaseId=npc, position=guide['position'])])
            self.assertIn(flow.table.by_instance[instance], flow.table.visible(flow.mirror, self.plans))
            old = deepcopy(flow.mirror.active)
            flow.current_mount = lambda: mount
            mount = 0
            self.assertFalse(click(flow, q, guide).rules or flow.open)
            flow.attune_position = tuple(guide['position'])
            for mount in (198, 42, None, False):
                self.assertFalse(click(flow, q, guide).rules or flow.open)
            mount = 0
            self.assertFalse(click(flow, q, self.batch.stages[q, 5-seq]['remount']).rules or flow.open)
            for reason in ('dismount-race', 'cancel', 'wrong-scene'):
                click(flow, q, guide)
                mount = 198 if reason == 'dismount-race' else 0
                out = flow.on_scene_return(q, scene + int(reason == 'wrong-scene'), int(reason == 'cancel'), [0, 0])
                self.assertFalse(out.rules or flow.open)
                self.assertEqual(flow.mirror.active, old)
                mount = 0
            for ctx in (1, 2):
                req = self.play(flow, q, guide, 'remount', ctx=ctx)
                self.assertEqual(req, dict(type='quest-op', ctx=ctx, op='remount', questId=q, seq=seq, npc=npc,
                                           instance=instance, scene=scene, scenes=[scene], result=1))
                self.assertFalse(click(flow, q, guide).packets)
                echo = dict(answered(flow, req), entry=dict(old[q], quest=q, counters={}))
                if ctx == 1:
                    result = flow.on_rules(dict(echo, accepted=False, entry=None))
                else:
                    for invalid in (answered(flow, req), dict(echo, reward={'mount': 198}),
                                    dict(echo, entry=dict(echo['entry'], flags=1)), dict(echo, op='arrival'),
                                    dict(echo, cleared=True), dict(echo, completeFlag=True), dict(echo, ctx=1)):
                        self.assertTrue(flow.on_rules(invalid).ignored_reply)
                    if seq == 2:
                        mount = 198  # travel-result may arrive before the quest echo
                    result = flow.on_rules(echo)
                    self.assertEqual([p[0] for p in result.packets], ['UpdateQuest', 'QuestTracker', 'EventFinish'])
                self.assertEqual(result.finished, [q])
                self.assertEqual(flow.mirror.active, old)
                self.assertNotIn(q, flow.mirror.completed)
                self.assertTrue(flow.on_rules(echo).ignored_reply)

    def test_amaro_bridge_forwards_position_and_preserves_the_open_scene(self):
        from bridge_front import BridgeConn
        q = 68840
        b = object.__new__(BridgeConn)
        b.a, b.player = SimpleNamespace(territory=813), 0x10000001
        b.evmirror = self.start(q, 1)[0].mirror
        b.actors, b.in_world, b.zoning, b.last_pos_sent = {}, True, False, 0
        b.L, b._tsteps, b._duty_exit_proximity = mock.Mock(), mock.Mock(), mock.Mock()
        sent = []
        b.link, b._events_apply = SimpleNamespace(send=lambda **frame: sent.append(frame)), sent.append
        plans = ev.QuestPlans(dict(quests=[rt._plan(self.batch.routes[q])]), scenes_new=True)
        plans.msq_runtime = self.batch
        with (mock.patch.object(ev.QuestPlans, 'load', return_value=plans),
              mock.patch.object(ev, 'load_shops', return_value={}),
              mock.patch.object(quest_trial, 'enabled', return_value=False),
              mock.patch.object(station_flow, 'any_on', return_value=False)):
            b.evflow = flow = b._events_build()
        self.assertEqual(flow.current_mount(), 0)
        lender, = self.batch.stages[q, 1]['sites']
        flow.attune_position = tuple(lender['position'])
        self._replay_site(flow, q, 1, 'talk', lender, 1)
        b.r_travel_result(dict(type='travel-result', op='mount', accepted=True, mounted=198))
        self.assertEqual(flow.current_mount(), 198)
        self.assertEqual(b._tsteps.call_args.args[0][0].name, 'Mount')
        for seq, marker, scene in ((2, 7943934, 4), (3, 7943955, 11)):
            pos = self.batch.stages[q, seq]['sites'][0]['position']
            sent.clear()
            b._forward_pos(dict(pos=pos, src='move', rot=0), 100+seq)
            movement, start = sent
            self.assertEqual(movement, dict(type='pos', x=pos[0], y=pos[1], z=pos[2], rot=0))
            self.assertEqual(start.packets[0][1:], ev.ep.event_start(b.player, q, 10, 0, marker))
            self.assertEqual(ev.ep.decode_event_play(start.packets[1][2])['scene'], scene)
            for op in (434, 364):
                duplicate = flow.on_client(op, struct.pack('<II3f4x', marker, q, *pos))
                self.assertFalse(duplicate.packets or duplicate.rules)
                self.assertIn(q, flow.open)
            req, = flow.on_client(710, struct.pack('<IHBBII', q, scene, 0, 2, 0, 0)).rules
            self.assertEqual(req, dict(type='quest-op', ctx=seq, op='arrival', seq=seq, questId=q, npc=0,
                                       arrival=5000000, instance=marker, scene=scene, scenes=[scene], result=1))
            self.assertEqual(flow.on_rules(answered(flow, req)).finished, [q])
            self.assertEqual(flow.mirror.active[q]['seq'], seq+1)
        b.r_travel_update(dict(type='travel-update', mounted=0))
        self.assertEqual(flow.current_mount(), 0)
        self.assertEqual(b._tsteps.call_args.args[0][0].name, 'ActorControl')

    def test_gateway_hinterlands_and_ruby_route(self):
        self.assertEqual(self._replay(only={67116,67119,67191,68018}),
                         Counter(accept=4, talk=7, arrival=5, complete=4))
        for q, seq in ((67116, 3), (67119, 2)):
            previous, = self.batch.stages[q, seq-1]['sites']
            arrived, = self.batch.stages[q, seq]['sites']
            self.assertEqual((previous['move']['territory'], previous['move']['pop']),
                             (arrived['territory'], arrived['instance']))
        site, = self.batch.stages[68018,3]['sites']
        for edit in (dict(halfHeight=0), dict(radius=146), dict(actor=5020000), dict(move={})):
            with self.assertRaises(ValueError):
                rt._validate_site(68018, 'arrival', dict(site, **edit))

    def test_paired_signals_and_timed_search(self):
        self.assertEqual(self._replay(only={68561, 68607, 69216, 69971}),
                         Counter(accept=4, talk=10, interact=1, wait=7, complete=4))
        table = placement(614)
        for site in self.batch.stages[68607, 1]['sites']:
            if site['instance'] == 6844068:
                row = table.by_instance[site['instance']]
                self.assertTrue(rt._layout_contact(row, site))
                self.assertFalse(rt._layout_contact(row, dict(site, instance=6844069)))
                self.assertFalse(rt._layout_contact(dict(row, handlers=[]), site))
                self.assertFalse(rt._layout_contact(dict(row, layer='QST_ENPC_001_HANDLER'), site))
        for cancel in (11, 13, 14):
            f, site = self.start(69216, 2)
            click(f, 69216, site)
            for scene in range(10, cancel+1):
                self.assertFalse(f.on_scene_return(69216, scene, 0x32 if scene == cancel else 0, [0, 0]).rules)
            self.assertEqual(f.mirror.active[69216]['seq'], 2)
            self.assertNotIn(69216, f.open)
        for seq, decoys in enumerate(((8962184, 8962185), (8962199, 8962200),
                                      (8962209, 8962210), (8962213, 8962214)), 1):
            for other in decoys:
                f, site = self.start(69971, seq)
                self.assertFalse(click(f, 69971, dict(site, instance=other)).rules)
                self.assertEqual(f.mirror.active[69971]['seq'], seq)
        f, site = self.start(68607, 255)
        first, = click(f, 68607, site).rules
        self.assertEqual((first['op'], first['eventAction']), ('wait-begin', 1))
        f.on_rules(dict(type='quest-result', ctx=first['ctx'], questId=68607, op='wait-begin',
                        accepted=True, waitNonce='f'*32))
        f.attune_position = tuple(v + 2 for v in site['position'])
        cast = f.open[68607]
        with mock.patch.object(rt.time, 'monotonic', return_value=cast.ctx['msq_due']):
            self.assertFalse(station_flow.cast_finish(f, cast).rules)
        self.assertNotIn(68607, f.open)
        self.assertEqual(f.mirror.active[68607]['seq'], 255)
        for q, seq, patch in ((68607, 255, {'eventAction': 41}), (69216, 2, {'snipeAgain': 12}),
                              (69216, 2, {'scenes': [10, 11, 14]})):
            st = self.batch.stages[q, seq]
            with self.assertRaises(ValueError):
                rt._validate_stage(q, dict(st, sites=[dict(st['sites'][0], **patch)]))

    def test_local_speech_and_item_use(self):
        self.assertEqual(self._replay(only={68846, 68875, 70405, 70406, 70465}), Counter(
            accept=5, talk=12, wait=2, complete=5, say=6, probe=1))
        for q, seq in ((68846, 1), (68846, 2), (68846, 3), (70406, 1)):
            stage = self.batch.stages[q, seq]
            site = stage['sites'][0]
            f = stage_flow(self.plans, placement(site['territory']), q, seq)
            f.player_id = 0x10000001
            for channel in (0, 11, 12, 14, '10'):
                self.assertIsNone(self.batch.signal(f, 'say', site['sayText'], channel))
            self.assertIsNone(self.batch.signal(f, 'say', 'other', 10))
            f.attune_position = [v+2 for v in site['position']]
            self.assertIsNone(self.batch.signal(f, 'say', site['sayText'], 10))
            f.attune_position = site['position']
            hint = click(f,q,site)
            self.assertFalse(hint.rules)
            self.assertEqual([p[0] for p in hint.packets], ['EventStart','EventPlay'])
            self.assertFalse(f.on_scene_return(q,site['sayHint'],0,[0,0]).rules)
            self.assertFalse(f.open)
            self.assertEqual(f.mirror.active[q]['seq'], seq)
        f, tool = self.start(68875,2)
        f.player_id = 0x10000001
        self.assertEqual(f.mirror.active[68875]['vars'][1],16)
        self.assertIsNone(self.batch.signal(f,'probe',2554))
        f.attune_position = list(tool['position'])
        f.attune_position[0] += 15.1
        self.assertIsNone(self.batch.signal(f,'probe',tool['probeItem']))
        self.assertFalse(f.open)
        f.attune_position[0] -= .2
        step = self.batch.signal(f,'probe',tool['probeItem'])
        self.assertFalse(step.rules)
        self.assertFalse(f.on_scene_return(68875,12,0x32,[0,0]).rules)
        self.assertEqual(f.mirror.active[68875]['seq'], 2)

    def test_transit_and_story_arrivals(self):
        ids = {67126,67879,69183,69315,69318,70433}
        self.assertEqual(self._replay(only=ids), Counter(accept=6, talk=14, wait=2, arrival=6, complete=6))
        self._guide_checks((q, n) for (q, n), stage in self.batch.stages.items()
                           if q in ids and 'departure' in stage)
        # The guard into the Ocular moves the player without visiting 351.
        route = self.batch.stages[69318,1]
        self.assertEqual((route['departure']['move']['territory'],route['sites'][0]['move']['territory']),
                         (844,351))
        f, site = self.start(69318,1)
        self.assertFalse(click(f,69318,site).rules)
        self.assertFalse(f.on_scene_return(69318,3,0x32,[0,0]).rules)
        self.assertNotIn(69318,f.open)
        self.assertEqual(f.mirror.active[69318]['seq'],1)

    def test_entry_choices_and_reentry(self):
        ids = {67130, 67772, 67893, 68012, 68083, 68681, 69182, 69988, 70286, 70400, 70448, 70489, 70780, 70903}
        self.assertEqual(self._replay(only=ids), Counter(
            accept=14, complete=14, talk=39, interact=1, arrival=8, wait=3))
        self._guide_checks((q, s) for (q, s), st in self.batch.stages.items()
                           if q in ids and 'departure' in st)
        self.assertEqual(rt.WAIT_SECONDS[55], 10)
        for q, seq in ((67130, 2), (67893, 2), (68012, 2), (69988, 2), (70286, 1), (70780, 3)):
            f, site = self.start(q, seq)
            self.assertEqual(site['prompt'], 'direct' if not site['fade'] and 'move' in site else 'normal')
            self.assertFalse(click(f, q, site).rules)
            self.assertIn(q, f.open)
            self.assertFalse(f.on_scene_return(q, site['scenes'][0], 0x32, [0, 0]).rules)
            self.assertNotIn(q, f.open)
            self.assertEqual(f.mirror.active[q]['seq'], seq)
        step = self.batch.stages[68012, 1]
        entry, = step['sites']
        self.assertEqual((entry['territory'], entry['move']['territory']), (639, 628))
        with self.assertRaises(ValueError):
            rt._validate_stage(68012, dict(step, sites=[dict(entry, move=dict(entry['move'], territory=639))]))
        self.assertEqual(self.batch.stages[68681, 255]['sites'][0]['rewardScene'], 22)

    def test_gather_and_report(self):
        ids = {67138, 67141, 68000, 68001, 68058, 68171, 68172, 68842, 68870, 69303, 69304}
        self.assertEqual(self._replay(only=ids), Counter(
            accept=11, talk=25, complete=11, wait=16, arrival=1))
        self.assertEqual((rt.WAIT_SECONDS[7], rt.WAIT_SECONDS[23]), (5, 1))
        for q, seq, total in ((67141, 1, 3), (68001, 2, 3), (68172, 2, 6), (68870, 2, 1)):
            stage = self.batch.stages[q, seq]
            report = self.batch.stages[q, 255]
            site = report['sites'][0]
            self.assertEqual(rt._interaction(report, site)['tradeItems'],
                             [dict(eventItemId=site['eventItem'], count=total)])
            self.assertEqual(stage_entry(self.plans, q, 255)['counters'], {'UI8BH': total})
            for spot in stage['sites']:
                received = int(spot['instance'] == 7819206) if q == 68870 else (3 if q == 68172 else 1)
                var = 'UI8CL' if q == 68870 else 'UI8BH'
                counts = {stage['counter']: 1, var: received}
                if 'flag' in spot:
                    counts[spot['flag']] = 1
                reply = dict(batchSeen=[spot['instance']], vars=list(ev.quest_vars(counts)), counters=counts)
                self.assertEqual(rt._progress(stage, reply, reply=True), (spot['instance'],))
                drift = {**counts, var: received + 1}
                self.assertIsNone(rt._progress(stage, dict(reply, counters=drift, vars=list(ev.quest_vars(drift))), reply=True))

    def test_split_deliveries_and_grouped_rescues(self):
        ids = {67159, 68026, 69176, 69918, 69928}
        self.assertEqual(self._replay(only=ids), Counter(
            accept=5, talk=14, wait=3, deliver=9, complete=5))
        for q, start, total, var, units in ((69176, 1, 15, 'UI8CH', 5), (69918, 2, 6, 'UI8DH', 1)):
            self.assertEqual(stage_entry(self.plans, q, start)['counters'], {'UI8BH': total})
            stage = self.batch.stages[q, 3]
            for n, site in enumerate(stage['sites']):
                handover = rt._interaction(stage, site)
                self.assertEqual(handover['tradeItems'], [dict(eventItemId=site['eventItem'], count=units)])
                seen = sorted(s['instance'] for s in stage['sites'][:n])
                held = {var: total - n * units, **{s['flag']: 1 for s in stage['sites'][:n]}}
                reply = dict(vars=list(ev.quest_vars(held)), counters=held)
                if seen:
                    reply.update(batchSeen=seen)
                self.assertEqual(rt._progress(stage, reply, reply=True), tuple(seen))
                drift = dict(held)
                drift[var] -= 1
                bad = dict(reply, counters=drift, vars=list(ev.quest_vars(drift)))
                self.assertIsNone(rt._progress(stage, bad, reply=True))
        self.assertEqual(stage_entry(self.plans, 69918, 4)['counters'], {'UI8BH': 1})
        stage = self.batch.stages[68026, 1]
        first, second, last = stage['sites']
        self.assertEqual([a.get('eventAction') for a in (first,second,last)], [26,26,None])
        self.assertEqual(rt.WAIT_SECONDS[26], 2)
        seen = sorted([first['instance'],second['instance']])
        journal = dict(batchSeen=seen, batchHeld=2, vars=[0,32,0,0,0,0])
        self.assertEqual(rt._progress(stage, journal), tuple(seen))
        self.assertIsNone(rt._progress(stage, dict(journal,batchSeen=seen[:1])))
        self.assertIsNone(rt._progress(stage, dict(journal,batchSeen=[seen[0]]*2)))


    def test_gear_deliveries(self):
        ids = {67773, 67774, 67775, 67776, 68864, 70282}
        self.assertEqual(self._replay(only=ids), Counter(
            accept=6, talk=15, interact=1, wait=1, deliver=1, complete=6))
        self.assertEqual({(q, seq) for (q, seq), st in self.batch.stages.items()
                          if q in ids and st['op'] == 'blocked'},
                         {(67775, 2), (67775, 3), (70282, 1), (70282, 2), (70282, 5)})
    def test_rescue_purchase_and_event_object_reports(self):
        ids = {65965, 67204, 68074, 68821, 68828, 68851, 69143, 69156, 69600, 70446}
        self.assertEqual(self._replay(only=ids), Counter(accept=10, talk=11, interact=2, complete=10, wait=13))
        self.assertEqual([rt.WAIT_SECONDS[k] for k in (1, 3, 35, 72)], [2, 5, 5, 5])
        for q, seq in ((68074, 2), (69143, 1)):
            stage = self.batch.stages[q, seq]
            first, second, third = stage['sites']
            for patch in (dict(fade=True), dict(scenes=first['scenes']), dict(eventAction=53)):
                with self.assertRaises(ValueError):
                    rt._validate_stage(q, dict(stage, sites=[first, dict(second, **patch), third]))
        f, target = self.start(68828, 2)
        self.assertEqual(f.mirror.active[68828].get('batchHeld'), 1)
        click(f, 68828, target)
        self.assertFalse(f.on_scene_return(68828, 4, 0, [0,0]).rules)
        self.assertEqual(f.on_scene_return(68828, 5, 0x32, [0,0]).finished, [68828])
        self.assertFalse(f.on_scene_return(68828, 6, 0, [0,0]).rules)
        self.assertEqual(f.mirror.active[68828].get('batchHeld'), 1)
        req = self.play(f, 68828, target, 'talk')
        self.assertEqual(req['snipeDone'], 5)
        self.assertTrue(set(req).isdisjoint(('eventItem', 'consumeItem', 'tradeResult')))
        f.on_rules(answered(f, req))
        self.assertEqual(f.mirror.active[68828]['seq'], 255)
        self.assertFalse(f.mirror.active[68828].get('batchHeld'))
        self.assertNotIn('move', self.batch.routes[67204]['steps'][-1]['sites'][0])

    def test_mount_only_on_validated_settlement(self):
        from travel_flow import mount_unlock_steps
        unlock, = mount_unlock_steps(35, 50)
        packet = (unlock.name, unlock.opcode, unlock.payload)
        for enabled in ('0', '1'):
            with mock.patch.dict(os.environ, OF_MOUNT_LIST=enabled):
                f, site = self.start(67204, 255)
                req = self.play(f, 67204, site, 'complete')
                msg = answered(f, req)
                for value in (None, dict(row=50.0, order=35), dict(row=35, order=50)):
                    msg['reward']['mount'] = value
                    invalid = f.on_rules(msg)
                    self.assertTrue(invalid.ignored_reply)
                    self.assertNotIn(packet, invalid.packets)
                    self.assertNotIn(67204, f.mirror.completed)
                msg['reward']['mount'] = dict(row=50, order=35)
                valid = f.on_rules(msg)
                self.assertIn(67204, f.mirror.completed)
                self.assertEqual(valid.packets.count(packet), int(enabled))
                self.assertNotIn(packet, f.on_rules(msg).packets)

    def test_survey_contacts_and_large_event_range(self):
        ids = {68036, 68048, 68502, 68609, 69145, 69899, 69984, 70274, 70396, 70426, 70458, 70463}
        self.assertEqual(self._replay(only=ids),
                         Counter(accept=12, talk=62, wait=12, complete=12, arrival=4, say=1, interact=1))
        for q, seq in ((68609, 2), (70463, 3), (70274, 3)):
            objects = {t['instance']: t['eventAction'] for t in self.batch.stages[q, seq]['sites'] if t['kind'] == 'eobj'}
            self.assertEqual({o['levelRow']: o['eventActionId'] for o in self.plans.step(q, seq)['targetEobj']}, objects)
        stage = self.batch.stages[70274, 3]
        a, b, c, d = stage['sites']
        for bad in ([a, b, c], [a, dict(b, flag=c['flag']), c, d], [a, b, dict(c, instance=d['instance']), d]):
            with self.assertRaises(ValueError):
                rt._validate_stage(70274, dict(stage, sites=bad))
        flow, site = self.start(69984, 6)
        flow.player_id = 0x10000001
        x, y, z = site['position']
        for pos in ((x+145.1,y,z), (x,y+25.1,z), (x,y-25.1,z), (x+103,y,z-103)):
            flow.attune_position = pos
            self.assertIsNone(self.batch.arrival(flow, within=True))
        flow.attune_position = (x+144, y+24, z)
        self.assertIsNotNone(self.batch.arrival(flow, within=True))
        self.assertEqual(flow.open[69984].arg, 8957095)
        self.assertIsNone(self.batch.arrival(flow, within=True))

    def test_mixed_wait_and_arrival_followups(self):
        ids = {67877, 68016, 68838, 68859, 69905, 69925}
        self.assertEqual(self._replay(only=ids), Counter(accept=6, talk=15, wait=7, arrival=2,
                                                       interact=2, deliver=1, complete=6))
        self.assertEqual([rt.WAIT_SECONDS[k] for k in (2, 31, 41, 54, 72)], [2, 2, 10, 5, 5])

    def test_mixed_targets_reverse_order_and_duplicates(self):
        for q, seq in ((68016, 4), (69905, 1), (69925, 1), (68502, 3), (70274, 3)):
            with self.subTest(q=q):
                stage = self.batch.stages[q, seq]
                self.assertEqual((stage['op'], stage['counter']), ('mixed', '' if q == 70274 else 'UI8AH'))
                sites = stage['sites']
                flow = stage_flow(self.plans, placement(sites[0]['territory']), q, seq)
                objects = {s['instance']: s['eventAction'] for s in sites if s['kind'] == 'eobj'}
                self.assertEqual({o['levelRow']: o['eventActionId']
                                  for o in self.plans.step(q, seq)['targetEobj']}, objects)
                front = SimpleNamespace(evflow=flow, a=SimpleNamespace(territory=flow.table.territory),
                                        in_world=True, zoning=False, next_id=0x40000030, free=[11, 12],
                                        c=mock.Mock(), L=mock.Mock(), send=mock.Mock())
                self.assertEqual(station_flow.spawn_objects(front), len(objects), front.L.call_args_list)
                seen, counts, ctx = [], {}, 1
                for site in reversed(sites):
                    flow.attune_position = tuple(site['position'])
                    op = 'talk' if site['kind'] == 'npc' else 'wait'
                    self._replay_site(flow, q, seq, op, site, ctx)
                    ctx += 2 if op == 'wait' else 1
                    seen.append(site['instance'])
                    counts[site['flag']] = counts.get(site['flag'], 0) + 1
                    if stage['counter']:
                        counts[stage['counter']] = len(seen)
                    self.assertEqual(station_flow.spawn_objects(front), 0)
                    self.assertEqual(set(flow.table.msq_spawned), set(objects) - set(seen))
                    active = flow.mirror.active[q]
                    if len(seen) < len(sites):
                        self.assertEqual((active['seq'], active['batchSeen']), (seq, sorted(seen)))
                        self.assertEqual(active['vars'], list(ev.quest_vars(counts)))
                        repeated = click(flow, q, site)
                        self.assertEqual(repeated.finished, [q])
                        self.assertFalse(repeated.rules)
                    else:
                        self.assertEqual(active['seq'], self.plans.next_seq(q, seq))
                        self.assertNotIn('batchSeen', active)
                        self.assertEqual(active['vars'], [0]*6)

    def test_mixed_and_npc_wait_reject_stale_or_moved_cast(self):
        for q, seq, slot, faults in ((69905, 1, 1, ('move', 'switch', 'progress')), (69925, 3, 0, ('move', 'slot'))):
            stage = self.batch.stages[q, seq]
            site = stage['sites'][slot]
            for fault in faults:
                with self.subTest(q=q, fault=fault):
                    flow = stage_flow(self.plans, placement(site['territory']), q, seq)
                    flow.attune_position = tuple(site['position'])
                    begin, = click(flow, q, site).rules
                    if site['kind'] == 'npc':
                        self.assertEqual((begin['npc'], begin['instance'], begin['eventAction']), (1037719, 8865489, 72))
                        self.assertNotIn('eobj', begin)
                    ticket = dict(type='quest-result', ctx=begin['ctx'], questId=q, op='wait-begin',
                                  accepted=True, waitNonce='a'*32)
                    self.assertTrue(flow.on_rules(dict(ticket, ctx=begin['ctx']+1)).ignored_reply)
                    flow.on_rules(ticket)
                    session = flow.open[q]
                    self.assertTrue(flow.on_rules(ticket).ignored_reply)
                    if fault == 'move':
                        x, y, z = flow.attune_position
                        flow.attune_position = (x+1.5, y, z)
                    elif fault == 'switch':
                        session.ctx['msq_site'] = stage['sites'][2]
                    elif fault == 'progress':
                        other = stage['sites'][0]
                        counters = {other['flag']: 1, 'UI8AH': 1}
                        flow.mirror.apply_entry(dict(quest=q, slot=1, seq=seq, counters=counters,
                                                     vars=list(ev.quest_vars(counters)), batchSeen=[other['instance']]))
                    else:
                        flow.mirror.active[q]['slot'] += 1
                    with mock.patch.object(rt.time, 'monotonic', return_value=session.ctx['msq_due']):
                        step = station_flow.cast_finish(flow, session)
                    self.assertEqual([p[0] for p in step.packets], ['ActorControl', 'EventFinish'])
                    self.assertFalse(step.rules or flow.open)
                    self.assertFalse(flow.on_scene_return(q, site['scenes'][-1], 0, [0, 0]).rules)
                    self.assertEqual(flow.mirror.active[q]['seq'], seq)

    def test_mixed_target_shape_and_fade_only_aim(self):
        stage = self.batch.stages[69905, 1]
        a, b, c, d = stage['sites']
        for bad in (dict(counter='UI8AL'), dict(sites=[a,b]), dict(sites=[a,dict(b, flag=a['flag']),c,d]),
                    dict(sites=[a,dict(b, eventAction=72),c,d]), dict(sites=[a,dict(b, eventAction=12),c,d]),
                    dict(sites=[a,b,dict(c, scenes=b['scenes']),d]), dict(sites=[dict(a, flag='UI8AH'),b,c,d])):
            with self.assertRaises(ValueError):
                rt._validate_stage(69905, dict(stage, **bad))
        q, seq = 68859, 2
        flow, site = self.start(q, seq)
        self.assertEqual((site['scenes'], site['snipeScene'], site['clips'], site['fade']), ([9,10,11], 10, [], True))
        self.assertNotIn('move', site)
        click(flow, q, site)
        self.assertFalse(flow.on_scene_return(q, 9, 0, [0,0]).rules)
        self.assertEqual(flow.on_scene_return(q, 10, 0x32, [0,0]).finished, [q])
        self.assertFalse(flow.on_scene_return(q, 11, 0, [0,0]).rules)
        req = self.play(flow, q, site, 'interact')
        self.assertEqual(req['snipeDone'], 10)
        self.assertNotIn('cutsceneDone', req)

    def test_shared_search_and_hunt_chains(self):
        ids = {67120, 67165, 67195, 67532, 67771, 69215, 69922, 69935, 69936, 69953, 70285}
        self.assertEqual(self._replay(only=ids),
                         Counter(accept=11, talk=29, interact=5, wait=2, complete=11))
        self.assertEqual(rt.WAIT_SECONDS[self.batch.stages[69936, 3]['sites'][0]['eventAction']], 5)
        self.assertNotIn('move', self.batch.stages[69922, 6]['sites'][0])

    def test_area_contact_and_cancelled_reply(self):
        for status in (0x32, 0x33):
            flow, site = self.start(67532, 1)
            click(flow, 67532, site)
            reply = flow.on_scene_return(67532, 2, status, [0, 0])
            self.assertFalse(reply.rules)
            self.assertEqual(flow.mirror.active[67532]['seq'], 1)
            self.assertNotIn(67532, flow.open)

    def test_multi_stage_routes(self):
        ids = {67139, 67187, 67188, 67692, 67889, 68866, 69312, 69993, 70494}
        self.assertEqual(self._replay(only=ids), Counter(accept=9, talk=20, interact=7, wait=2, complete=9))
        self._guide_checks(((67188, 1),))

    def test_chain_movements_reject_wrong_stages(self):
        key = 67188, 1
        st = self.batch.stages[key]
        visit, = st['sites']
        for site in (dict(visit, clips=[]), dict(visit, move=st['departure']['move']), dict(visit, fade=False)):
            with self.assertRaises(ValueError):
                rt._validate_stage(key[0], dict(st, sites=[site]))
        st = self.batch.stages[67692, 0]
        with self.assertRaises(ValueError):
            rt._validate_stage(67692, dict(st, sites=[dict(st['sites'][0], fade=False)]))
        f, site = self.start(70494, 1)
        click(f, 70494, site)
        self.assertFalse(f.on_scene_return(70494, site['scenes'][0], 0x32, [0, 0]).rules)
        self.assertEqual(f.mirror.active[70494]['seq'], 1)
        self.assertNotIn(70494, f.open)
        q = 69993
        old = self.batch.stages[q, 2]['sites'][0]
        f, site = self.start(q, 3)
        self.assertEqual(old['instance'], site['instance'])
        begin, = click(f, q, site).rules
        f.on_rules(dict(type='quest-result', ctx=begin['ctx'], questId=q, op='wait-begin',
                        accepted=True, waitNonce='c'*32))
        s = f.open[q]
        with mock.patch.object(rt.time, 'monotonic', return_value=s.ctx['msq_due']):
            self.assertIn('EventPlay', (p[0] for p in station_flow.cast_finish(f, s).packets))
        self.assertFalse(f.on_scene_return(q, old['scenes'][0], 0, [0, 0]).rules)
        self.assertEqual(f.mirror.active[q]['seq'], 3)
        self.assertNotIn(q, f.open)

    def test_aim_requires_normal_return_and_movie(self):
        q, seq = 68866, 4
        tail = [0, 0]
        for status, params, mode in ((0x32, tail, 'failure'), (0x33, tail, 'cancel'),
                                     (0, [1]+tail, 'wrong-args'), (0, tail, 'skip'),
                                     (0, tail, 'lost'), (0, tail, 'cancel-film')):
            with self.subTest(mode=mode):
                flow, site = self.start(q, seq)
                first, aim, film = site['scenes']
                self.assertEqual((site['snipeScene'], site['clips']), (aim, [film]))
                click(flow, q, site)
                self.assertFalse(flow.on_scene_return(q, first, 0, tail).rules)
                if mode != 'skip':
                    self.assertFalse(flow.on_scene_return(q, aim, status, params).rules)
                if mode == 'lost':
                    flow.open[q].ctx.pop('msq_aim')
                self.assertFalse(flow.on_scene_return(q, film, 0x32 if mode == 'cancel-film' else 0, tail).rules)
                self.assertEqual(flow.mirror.active[q]['seq'], seq)
                self.assertNotIn(q, flow.open)
        st = self.batch.stages[q, seq]
        for patch in (dict(snipeScene=8), dict(clips=[]), dict(fade=True), dict(scenes=[8, 10])):
            with self.assertRaises(ValueError):
                rt._validate_stage(q, dict(st, sites=[dict(st['sites'][0], **patch)]))

    def test_timed_objects_and_room_reports(self):
        # Exercise changed rows only. Some now have verified reward data but
        # remain blocked upstream. A single-stage replay cannot prove payout.
        ids = {65957, 67154, 67177, 67775, 67777, 67887, 67995, 68016,
               68498, 68558, 68612, 68684, 69602, 70134}
        self.assertEqual(self._replay(only=ids), Counter(accept=14, talk=20, complete=13, wait=7))
        self._guide_checks(((67177, 255), (68684, 3)))

    def test_timed_site_cannot_be_swapped(self):
        q, seq = 67154, 2
        stage = self.batch.stages[q, seq]
        one, two, _ = stage['sites']
        self.assertEqual([rt.WAIT_SECONDS[k] for k in (21, 41, 50)], [2, 10, 5])
        for invalid in ('instance', 'position', 'early'):
            f = stage_flow(self.plans, placement(one['territory']), q, seq)
            f.attune_position = tuple(one['position'])
            begin, = click(f, q, one).rules
            f.on_rules(dict(type='quest-result', ctx=begin['ctx'], questId=q, op='wait-begin',
                            accepted=True, waitNonce='a'*32))
            s = f.open[q]
            if invalid == 'instance':
                s.ctx['msq_site'] = two
            elif invalid == 'position':
                f.attune_position = tuple(two['position'])
            with mock.patch.object(rt.time, 'monotonic', return_value=s.ctx['msq_due'] - (.1 if invalid == 'early' else 0)):
                reply = station_flow.cast_finish(f, s)
            self.assertFalse(reply.rules)
            self.assertNotIn('EventPlay', (p[0] for p in reply.packets))
            self.assertEqual(f.mirror.active[q]['seq'], seq)
            self.assertNotIn('batchSeen', f.mirror.active[q])

    def test_room_prompt_cancellation(self):
        for q, seq in ((70134, 2), (70134, 255), (68684, 5)):
            f, site = self.start(q, seq)
            self.assertEqual(site['prompt'], 'normal')
            self.assertFalse(click(f, q, site).rules)
            self.assertIn(q, f.open)
            self.assertFalse(f.on_scene_return(q, site['scenes'][0], 0x32, [0, 0]).rules)
            self.assertNotIn(q, f.open)
            self.assertEqual(f.mirror.active[q]['seq'], seq)
            self.assertNotIn(q, f.mirror.completed)
        for q in (67177, 70134):
            st = self.batch.stages[q, 255]
            site, = st['sites']
            for bad in (dict(clips=[]), dict(scenes=site['scenes'][1:]), dict(fade=False)):
                with self.assertRaises(ValueError):
                    rt._validate_stage(q, dict(st, sites=[dict(site, **bad)]))

    def test_contact_and_passage_routes(self):
        ids = {65963, 67172, 67186, 67697, 67770, 67895, 68029, 68079, 68087, 68559, 68817,
               69213, 69302, 69911, 70064, 70067}
        self.assertEqual(self._replay(only=ids), Counter(accept=16, talk=40, complete=16, deliver=2))

    def test_target_flag_integrity(self):
        for key in ((67770, 1), (68029, 2), (68087, 4)):
            stage = self.batch.stages[key]
            last = next(t for t in stage['sites'] if t['flag'] == 'UI8BH')
            counters = {'UI8BH': 1}
            if stage['counter']:
                counters[stage['counter']] = 1
            entry = dict(batchSeen=[last['instance']], vars=list(ev.quest_vars(counters)), batchHeld=1)
            self.assertEqual(rt._progress(stage, entry), (last['instance'],))
            self.assertEqual(rt._progress(stage, dict(entry, counters=counters), reply=True), (last['instance'],))
            self.assertIsNone(rt._progress(stage, dict(entry, batchHeld=0)))
            self.assertIsNone(rt._progress(stage, dict(entry, batchSeen=[stage['sites'][0]['instance']])))
            self.assertIsNone(rt._progress(stage, dict(entry, counters=dict(counters, UI8AL=1)), reply=True))
            bad = dict(stage, sites=[dict(t, flag='UI8AL') for t in stage['sites']])
            with self.assertRaises(ValueError):
                rt._validate_stage(key[0], bad)

    def test_field_encounters(self):
        import field_model_lookup
        model = field_model_lookup.FieldModelLookup()
        ids = {67157, 67161, 67162, 67164}
        self.assertEqual(self._replay(only=ids), Counter(accept=4, talk=1, complete=4))
        total = 0
        for (q, seq), stage in self.batch.stages.items():
            if q not in ids or stage['op'] != 'kill':
                continue
            sites = stage['sites']
            for reverse in (False, True):
                flow = stage_flow(self.plans, placement(400), q, seq)
                seen = []
                for site in sorted(sites[::-1] if reverse else sites, key=lambda s: s['enemy']['wave']):
                    self.assertIs(self.batch._current(flow, q), stage)
                    row, e = site['instance'], site['enemy']
                    projected = model.lookup({}, 400, site['actor'], e['nameId'])
                    self.assertEqual(projected, dict(modelChara=e['model'], modelType=3, scale=e['scale']))
                    self.assertFalse(model.lookup({}, 400, site['actor'], 3668))
                    self.assertFalse(model.lookup({site['actor']: {}}, 400, site['actor'], e['nameId']))
                    self.assertFalse(model.lookup({}, 401, site['actor'], e['nameId']))
                    seen.append(row)
                    total += 1
                    following = len(seen) == len(sites)
                    after = self.plans.next_seq(q, seq) if following else seq
                    entry = stage_entry(self.plans, q, after)
                    if not following:
                        counts = Counter(s['enemy']['counter'] for s in sites
                                         if s['instance'] in seen and s['enemy']['counter'])
                        entry.update(batchSeen=sorted(seen), counters=dict(counts), vars=list(ev.quest_vars(counts)))
                    message = dict(type='quest-update', hunt=row, entry=entry)
                    before = dict(flow.mirror.active[q])
                    for bad in (dict(message, hunt=0), dict(message, reward={1: 1}),
                                dict(message, entry=dict(entry, vars=[0,0,0,0,0,1]))):
                        self.assertTrue(flow.on_rules(bad).ignored_reply)
                        self.assertEqual(before, flow.mirror.active[q])
                    self.assertFalse(flow.on_rules(message).ignored_reply)
                    self.assertTrue(flow.on_rules(message).ignored_reply)
                    self.assertEqual(after, flow.mirror.active[q]['seq'])
                    # A fresh mirror reconstructed from the server entry must make the same decision.
                    fresh = stage_flow(self.plans, placement(400), q, after)
                    fresh.mirror.apply_entry(entry)
                    self.assertEqual(flow.mirror.active[q], fresh.mirror.active[q])
                    self.assertIs(self.batch._current(fresh, q), self.batch.stages[q, after])
        self.assertEqual(total, 34)

    def _hunt_entry(self, q, seq, seen):
        stage = self.batch.stages[q, seq]
        enemies = stage['sites']
        if all(s['instance'] in seen for s in enemies + stage.get('triggers', [])):
            return stage_entry(self.plans, q, self.plans.next_seq(q, seq))
        counts = Counter(s['enemy']['counter'] for s in enemies if s['instance'] in seen and s['enemy']['counter'])
        counts.update(s['enemy']['subdueCounter'] for s in enemies
                      if s['instance'] in seen and 'subdueCounter' in s['enemy'])
        if any('subdueItem' in s['enemy'] for s in enemies):
            counts['UI8CL'] = 1
        if 'huntGroupCounter' in stage:
            groups = {s['instance'] for s in stage['triggers'] if s['instance'] in seen}
            counts.update(t['searchCounter'] for t in stage['triggers'] if 'searchCounter' in t and t['instance'] in seen)
            pending = {s['enemy']['range'] for s in enemies if s['instance'] not in seen}
            if groups - pending:
                counts['UI8AH'] = len(groups - pending)
        return dict(quest=q, seq=seq, slot=1, batchSeen=sorted(seen), counters=dict(counts),
                    vars=list(ev.quest_vars(counts)))

    def test_wild_death_mirror_and_delivery(self):
        for q in (67144, 67148, 68019, 68037, 68490, 68850, 69150, 69184):
            with self.subTest(q=q):
                stage, report = self.batch.routes[q]['steps'][-2:]
                objectives = stage['objectives']
                order = [t for t in reversed(objectives) for _ in range(t['quantity'])]
                seq = stage['seq']
                flow = stage_flow(self.plans, placement(objectives[0]['zone']), q, seq)
                counts = {}
                for i, t in enumerate(order, 1):
                    counts[t['counter']] = counts.get(t['counter'], 0)+1
                    final = i == len(order)
                    if final:
                        counts = {u['reportCounter']: u['quantity'] for u in objectives if u['item']}
                    entry = dict(slot=1, quest=q, seq=255 if final else seq, counters=dict(counts),
                                 vars=list(ev.quest_vars(counts)))
                    msg = dict(type='quest-update', hunt=3_981_800_240+i, entry=entry,
                               wild=[t['baseId'], t['nameId'], t['levels'][0]])
                    for wrong in (dict(msg, hunt=-1), dict(msg, wild=[t['baseId'], t['nameId'], 1]),
                                  dict(msg, entry=dict(entry, counters={'UI8AL':15})),
                                  dict(msg, entry=dict(entry, slot=2))):
                        self.assertTrue(flow.on_rules(wrong).ignored_reply)
                    self.assertFalse(flow.on_rules(msg).ignored_reply)
                    self.assertTrue(flow.on_rules(msg).ignored_reply)
                    self.assertIs(self.batch._current(flow, q), self.batch.stages[q, entry['seq']])
                site, = report['sites']
                flow = stage_flow(self.plans, placement(site['territory']), q, 255)
                flow.mirror.apply_entry(entry)
                if 'tradeItems' in site:
                    cancelled = click(flow, q, site)
                    self.assertFalse(cancelled.rules)
                    self.assertFalse(flow.on_scene_return(q, site['scenes'][0], 0, [0,0]).rules)
                    self.assertIn(q, flow.mirror.active)
                    self.assertNotIn(q, flow.open)
                sent = self.play(flow, q, site, 'complete')
                self.assertEqual(sent.get('eventItem'), site['tradeItems'][0] if 'tradeItems' in site else None)
                self.assertEqual(sent.get('tradeResult'), 1 if 'tradeItems' in site else None)
                self.assertEqual(sent['scene'], site['scenes'][-1])

    def test_waiting_and_wild_contacts(self):
        rows = {68019, 68037, 69960, 70434, 70836}
        self.assertEqual(self._replay(only=rows), Counter(accept=5, talk=10, interact=2, wait=4, complete=5))
        offer = self.batch.routes[70434]['steps'][0]
        self.assertEqual([s['role'] for s in rt._interaction(offer)['scenes']],
                         ['offer', 'talk', 'accepted', 'cutscene'])
        report = self.batch.routes[68037]['steps'][-1]
        plan = rt._interaction(report)
        self.assertEqual([(s['role'], s['isCutscene']) for s in plan['scenes']],
                         [('item-hand-over', False), ('talk', False), ('reward', True)])
        self.assertEqual(plan['playPlan'][1]['when'], dict(returnIndex=0, op='==', value=1))

    def test_waiting_and_wild_invalid_continuations(self):
        first = self.batch.routes[70434]['steps'][0]['sites'][0]
        for replacement in (dict(instance=10306963), dict(clips=[2]), dict(fade=False),
                            dict(move=dict(first['move'], pop=10307194))):
            with self.subTest(change=replacement), self.assertRaises(ValueError):
                rt._validate_site(70434, 'accept', dict(first, **replacement))
        with self.assertRaises(ValueError):
            rt._validate_site(70435, 'accept', first)
        for replacement in (dict(fade=True), dict(clips=[2]), dict(scenes=[2, 4])):
            row = deepcopy(self.batch.routes[68037])
            row['steps'][-1]['sites'][0].update(replacement)
            with self.subTest(change=replacement), self.assertRaises(ValueError):
                rt._validate_row(row)

    def test_wild_opening_contacts(self):
        for q, op in ((67148,'talk'),(69150,'wait')):
            flow, site = self.start(q, 1)
            result = self.play(flow, q, site, op)
            self.assertEqual(result['op'], op)
            if op == 'wait':
                self.assertEqual(result['eventAction'],53)

    def test_arr_investigation_and_station_handoff(self):
        ids = {65900, 65901, 65904, 65956, 65958, 65960, 65962}
        self.assertEqual(self._replay(only=ids), Counter(accept=7, talk=12, wait=7, complete=7, deliver=1))
        self._check_search_fights(ids)
        for q, seq, bad in ((65960, 2, dict(scenes=[], fade=False)),
                            (65962, 4, dict(clips=[])), (65962, 4, dict(eventAction=56))):
            st = self.batch.stages[q, seq]
            with self.assertRaises(ValueError):
                rt._validate_stage(q, dict(st, sites=[dict(st['sites'][0], **bad)]))
        self.assertEqual(self.batch.stages[65962, 255]['sites'][0]['heldFrom'], 255)

    def test_station_hunts_and_direct_watches(self):
        ids = {65954, 65959}
        self.assertEqual(self._replay(only=ids), Counter(accept=2, talk=11, complete=2))
        self._check_search_fights(ids)
        for seq, count in ((4, 3), (7, 3), (10, 5)):
            stage = self.batch.stages[65959, seq]
            t, = stage['triggers']
            self.assertEqual((t['eventAction'], t['scenes'], len(stage['sites'])), (56, [], count))
            for bad in (dict(t, scenes=[1, 2]), dict(t, eventAction=50), dict(t, fade=True)):
                with self.assertRaises(ValueError):
                    rt._validate_stage(65959, dict(stage, triggers=[bad]))
            for bad in (dict(scene=1), dict(wave=2), dict(counter='UI8AL')):
                enemies = [dict(e, enemy=dict(e['enemy'], **bad)) for e in stage['sites']]
                with self.assertRaises(ValueError):
                    rt._validate_stage(65959, dict(stage, sites=enemies))
            f = stage_flow(self.plans, placement(t['territory']), 65959, seq)
            f.attune_position = tuple(t['position'])
            begin, = click(f, 65959, t).rules
            f.on_rules(dict(type='quest-result', ctx=begin['ctx'], questId=65959, op='wait-begin',
                            accepted=True, waitNonce='a'*32))
            session = f.open[65959]
            f.attune_position = tuple(v + 2 for v in t['position'])
            with mock.patch.object(rt.time, 'monotonic', return_value=session.ctx['msq_due']):
                end = station_flow.cast_finish(f, session)
            self.assertEqual([p[0] for p in end.packets], ['ActorControl', 'EventFinish'])
            self.assertFalse(end.rules or f.open)
            self.assertEqual(f.mirror.active[65959]['seq'], seq)

    def test_search_sites_waves_and_human_appearance(self):
        ids = {67123, 67987, 69983, 70208}
        self.assertEqual(self._replay(only=ids), Counter(accept=4, talk=7, wait=1, complete=4))
        self._check_search_fights(ids)
        stage = self.batch.stages[70208, 2]
        a, b, c, d = stage['triggers']
        for invalid in ([a,b,c,dict(d, searchCounter='UI8AL')], [dict(a, eventAction=26),b,c,d],
                        [dict(a, searchOnly=True, searchCounter='UI8AL'),b,c,d]):
            with self.assertRaises(ValueError):
                rt._validate_stage(70208, dict(stage, triggers=invalid))

    def test_contact_fights_and_looks(self):
        ids = {67147, 68078, 68832, 69909}
        self.assertEqual(self._replay(only=ids), Counter(accept=4, talk=6, wait=2, complete=4))
        self._check_search_fights(ids)
        stage = self.batch.stages[69909, 1]
        npc, = stage['triggers']
        self.assertEqual((npc['kind'], npc['scenes']), ('npc', [2]))
        for change in (dict(eventAction=50), dict(scenes=[6,7]), dict(searchOnly=True, searchCounter='UI8AL')):
            with self.assertRaises(ValueError):
                rt._validate_stage(69909, dict(stage, triggers=[dict(npc, **change)]))
        first, *rest = stage['sites']
        for change in (dict(gear=[]), dict(customize26=[0]*25), dict(modelType=3), dict(main=-1)):
            patched = dict(first['enemy'], appearance=dict(first['enemy']['appearance'], **change))
            with self.assertRaises(ValueError):
                rt._validate_stage(69909, dict(stage, sites=[dict(first, enemy=patched)] + rest))

    def test_soldier_patrols_and_restraints(self):
        ids = {69924, 69929}
        self.assertEqual(self._replay(only=ids), Counter(accept=2, talk=13, complete=2))
        self._check_search_fights(ids)
        stage = self.batch.stages[69929, 6]
        self.assertEqual(rt._plan(self.batch.routes[69929])['steps'][6]['eventItemId'], 2003231)
        self.assertEqual([e['enemy'].get('subdueCounter') for e in stage['sites']], [None, 'UI8BL', 'UI8CH'])
        self.assertIsNone(rt._progress(stage, dict(vars=[0]*6)))
        first, second, third = stage['sites']
        for change in (dict(subdueItem=0), dict(subdueItem=2003251),
                       dict(subdueCounter='UI8CH'), dict(counter='UI8AL')):
            bad = dict(second, enemy=dict(second['enemy'], **change))
            with self.assertRaises(ValueError):
                rt._validate_stage(69929, dict(stage, sites=[first, bad, third]))

    def _check_search_fights(self, ids):
        import field_model_lookup
        models = field_model_lookup.FieldModelLookup()
        for (q, seq), stage in self.batch.stages.items():
            if q not in ids or stage['op'] != 'kill':
                continue
            enemies, triggers = stage['sites'], stage.get('triggers', [])
            zone = enemies[0]['territory']
            for s in enemies:
                e = s['enemy']
                row = models.lookup({}, zone, s['actor'], e['nameId'])
                self.assertEqual(row['modelChara'], e['model'])
                if 'appearance' in e:
                    self.assertEqual(row, e['appearance'])
                if e.get('human'):
                    self.assertEqual((row['modelType'], len(row['customize26'])), (1, 26))
                    row['gear'].clear()
                    self.assertEqual(len(models.lookup({}, zone, s['actor'], e['nameId'])['gear']), 10)
            for order in (triggers, triggers[::-1]) if len(triggers) > 1 else (triggers,):
                flow = stage_flow(self.plans, placement(zone), q, seq)
                seen = set()
                for i, t in enumerate(order or [None]):
                    group = [s for s in enemies if not t or s['enemy']['range'] == t['instance']]
                    for s in group:
                        if 'subdueItem' in s['enemy']:
                            rid = f"qq{q}.{seq}.{s['instance']}.11"
                            self.assertIsNone(self.batch.subdue(flow, 2003231, rid))
                    if t:
                        flow.attune_position = tuple(t['position'])
                        op = 'talk' if t['kind'] == 'npc' else 'interact'
                        if op == 'talk':
                            self.assertIn(flow.table.by_instance[t['instance']], flow.table.visible(flow.mirror, self.plans))
                        req = self.play(flow, q, t, op, ctx=2*i+1)
                        self.assertEqual(req['op'], op)
                        if 'eventAction' in t:
                            self.assertEqual((req['eventAction'], req['waitNonce']), (t['eventAction'], 'a'*32))
                        else:
                            self.assertNotIn('waitNonce', req)
                        seen.add(t['instance'])
                        entry = self._hunt_entry(q, seq, seen)
                        msg = dict(type='quest-result', ctx=req['ctx'], questId=q, op=op, slot=1,
                                   accepted=True, entry=entry)
                        self.assertEqual(flow.on_rules(msg).finished, [q])
                        self.assertTrue(flow.on_rules(msg).ignored_reply)
                        self.assertEqual(flow.mirror.active[q]['seq'], entry['seq'])
                    for s in sorted(group[::-1], key=lambda e: e['enemy']['wave']):
                        row = s['instance']
                        if s['enemy']['wave'] == 1:
                            for later in group:
                                if later['enemy']['wave'] > 1:
                                    fake = self._hunt_entry(q, seq, seen | {later['instance']})
                                    self.assertIsNone(rt._progress(stage, fake, reply=True))
                        seen.add(row)
                        entry = self._hunt_entry(q, seq, seen)
                        msg = dict(type='quest-update', hunt=row, entry=entry)
                        if 'subdueItem' in s['enemy']:
                            rid = f'qq{q}.{seq}.{row}.11'
                            frame = self.batch.subdue(flow, 2003231, rid)
                            self.assertEqual(frame, dict(type='quest-subdue', questId=q, seq=seq,
                                                        instance=row, target=rid, subdueItem=2003231))
                            self.assertIsNone(self.batch.subdue(flow, 2003232, rid))
                            self.assertIsNone(self.batch.subdue(flow, 2003231, rid+'.9'))
                            self.assertTrue(flow.on_rules(msg).ignored_reply)
                            self.assertTrue(flow.on_rules(dict(msg, target=rid, subdueItem=2003232)).ignored_reply)
                            msg.update(subdueItem=2003231, target=rid)
                        self.assertFalse(flow.on_rules(msg).ignored_reply, (q, row))
                        self.assertTrue(flow.on_rules(msg).ignored_reply)
                        fresh = ev.QuestMirror()
                        fresh.apply_entry(entry)
                        self.assertEqual(fresh.active[q], flow.mirror.active[q])
                        self.assertIs(self.batch._current(flow, q), self.batch.stages[q, entry['seq']])
                self.assertEqual(flow.mirror.active[q]['seq'], self.plans.next_seq(q, seq))

    def test_triggered_hunts(self):
        self._check_triggers(((67195, 2, 399, 3, {'UI8AL'}),
                              (67771, 1, 397, 5, {'UI8AL', 'UI8BH'}),
                              (67120, 2, 397, 7, {'UI8AL', 'UI8BH', 'UI8BL'})))

    def test_picked_items_and_successive_hunts(self):
        ids = {68843, 68874, 69171, 69211, 70439}
        self.assertEqual(self._replay(only=ids), Counter(accept=5, talk=13, interact=4, wait=2, arrival=1, complete=5))
        self._check_triggers(((69171, 2, 814, 1, {'UI8AL'}), (69171, 3, 814, 2, {''})))

    def test_picker_receipts(self):
        for q, seq in ((68843,1), (68874,2), (69211,4), (70439,5)):
            stage = self.batch.stages[q, seq]
            site = stage['sites'][0]
            f = stage_flow(self.plans, placement(site['territory']), q, seq)
            for values in ([], [1], [site['selectItem']+1], [site['selectItem'],1]):
                click(f, q, site)
                reply = f.on_scene_return(q, site['selectScene'], 0, [*values,0,0])
                self.assertFalse(reply.rules)
                self.assertEqual(reply.finished, [q])
                self.assertEqual(rt._progress(stage, f.mirror.active[q]), ())
            click(f, q, site)
            self.assertEqual(f.on_scene_return(q, site['selectScene'], 0x32, [0,0]).finished, [q])
            req = self.play(f, q, site, stage['op'])
            self.assertEqual(req['selectedItem'], site['selectItem'])
            self.assertNotIn('tradeResult', req)
            msg = answered(f, req)
            if len(stage['sites']) > 1:
                original = msg['entry']
                fake = {**original['counters'], site['selectCounter']:3}
                stale = dict(original, counters=fake, vars=list(ev.quest_vars(fake)))
                self.assertTrue(f.on_rules(dict(msg, entry=stale)).ignored_reply)
            self.assertFalse(f.on_rules(msg).ignored_reply)
            self.assertTrue(f.on_rules(msg).ignored_reply)
            sync = ev.QuestMirror()
            sync.apply_entry(msg['entry'])
            self.assertEqual(f.mirror.active[q], sync.active[q])

    def _check_triggers(self, cases):
        for q, seq, zone, size, meters in cases:
            with self.subTest(q=q):
                stage = self.batch.stages[q, seq]
                triggers, enemies = stage['triggers'], stage['sites']
                self.assertEqual((len(enemies), {s['enemy']['counter'] for s in enemies}), (size, meters))
                self.assertEqual({t['instance'] for t in triggers},
                                 {v['levelRow'] for v in self.plans.step(q, seq)['targetEobj']})
                flow = stage_flow(self.plans, placement(zone), q, seq)
                front = SimpleNamespace(evflow=flow, a=SimpleNamespace(territory=zone), in_world=True,
                                        zoning=False, next_id=0x40000030, free=[11,12,13],
                                        c=mock.Mock(), L=mock.Mock(), send=mock.Mock())
                self.assertEqual(station_flow.spawn_objects(front), len(triggers), front.L.call_args_list)
                seen = set()
                for i, trigger in enumerate(reversed(triggers), 1):
                    inst = trigger['instance']
                    group = [s['instance'] for s in enemies if s['enemy']['range'] == inst]
                    flow.attune_position = trigger['position']
                    # No object activation via a forged death, including a combined trigger/death update.
                    forbidden = self._hunt_entry(q, seq, seen | {inst, group[0]})
                    self.assertTrue(flow.on_rules(dict(type='quest-update', hunt=group[0], entry=forbidden)).ignored_reply)
                    aid = flow.table.entity_of['eobj', inst]
                    self.assertEqual([p[0] for p in flow.on_talk(aid, q).packets], ['EventStart', 'EventPlay'])
                    first, last = trigger['scenes']
                    follow = flow.on_scene_return(q, first, 0, [0, 0])
                    self.assertFalse(follow.rules)
                    self.assertEqual([p[0] for p in follow.packets], ['EventPlay'])
                    req, = flow.on_scene_return(q, last, 0, [0, 0]).rules
                    self.assertEqual(req, dict(type='quest-op', ctx=i, questId=q, op='interact', seq=seq, npc=0,
                                               eobj=trigger['actor'], instance=inst, scene=last, scenes=[first,last], result=1))
                    entry = self._hunt_entry(q, seq, seen | {inst})
                    msg = dict(type='quest-result', ctx=i, questId=q, op='interact', slot=1, accepted=True, entry=entry)
                    self.assertTrue(flow.on_rules(dict(msg, entry=forbidden)).ignored_reply)
                    self.assertTrue(flow.on_rules(dict(msg, op='kill')).ignored_reply)
                    self.assertEqual(flow.on_rules(msg).finished, [q])
                    self.assertTrue(flow.on_rules(msg).ignored_reply)
                    seen.add(inst)
                    self.assertEqual(flow.mirror.active[q]['batchSeen'], sorted(seen))
                    self.assertEqual(station_flow.spawn_objects(front), 0)
                    self.assertNotIn(('eobj', inst), flow.table.entity_of)
                    self.assertEqual(click(flow, q, trigger).finished, [q])
                    for row in reversed(group):
                        seen.add(row)
                        entry = self._hunt_entry(q, seq, seen)
                        message = dict(type='quest-update', hunt=row, entry=entry)
                        if entry['seq'] == seq:
                            next_entry = stage_entry(self.plans, q, self.plans.next_seq(q, seq))
                            self.assertTrue(flow.on_rules(dict(message, entry=next_entry)).ignored_reply)
                            fake = {**entry['counters'], 'UI8AH': entry['counters'].get('UI8AH', 0)+1}
                            bad = dict(entry, counters=fake, vars=list(ev.quest_vars(fake)))
                            self.assertTrue(flow.on_rules(dict(message, entry=bad)).ignored_reply)
                        self.assertFalse(flow.on_rules(message).ignored_reply)
                        self.assertTrue(flow.on_rules(message).ignored_reply)
                        fresh = ev.QuestMirror()
                        fresh.apply_entry(entry)
                        self.assertEqual(fresh.active[q], flow.mirror.active[q])
                        self.assertIs(self.batch._current(flow, q), self.batch.stages[q, entry['seq']])
                self.assertEqual(flow.mirror.active[q]['seq'], self.plans.next_seq(q, seq))
                self.assertNotIn('batchSeen', flow.mirror.active[q])

    def test_hunt_trigger_rejections(self):
        q, seq = 67771, 1
        stage = self.batch.stages[q, seq]
        a, b = stage['triggers']
        self.assertEqual([(s['actor'], s['instance'], s['scenes']) for s in (a,b)],
                         [(2006869, 6200208, [8,9]), (2006870, 6200209, [21,22])])
        for bad in (dict(triggers=[]), dict(triggers=[a,a]), dict(huntGroupCounter='UI8BL'),
                    dict(triggers=[a,dict(b, scenes=[8,9])]), dict(triggers=[a,dict(b, territory=399)]),
                    dict(triggers=[a,dict(b, position=a['position'])]), dict(triggers=[a,dict(b, fade=True)])):
            with self.assertRaises(ValueError):
                rt._validate_stage(q, dict(stage, **bad))
        first, *others = stage['sites']
        for change in (dict(radius=7), dict(wave=2), dict(scene=8), dict(range=1), dict(counter='')):
            with self.assertRaises(ValueError):
                rt._validate_stage(q, dict(stage, sites=[dict(first, enemy=dict(first['enemy'], **change)), *others]))
        flow = stage_flow(self.plans, placement(397), q, seq)
        flow.attune_position = a['position']
        self.assertEqual(click(flow, q, b).finished, [q])
        self.assertEqual(click(flow, q, first).finished, [q])
        self.assertFalse(click(flow, q, a).finished)
        self.assertEqual(flow.on_scene_return(q, 9, 0, [0, 0]).finished, [q])
        req = self.play(flow, q, a, 'interact')
        denial = dict(type='quest-result', op='interact', ctx=req['ctx'], questId=q, accepted=False)
        self.assertEqual(flow.on_rules(denial).finished, [q])
        unauthorized = self._hunt_entry(q, seq, {first['instance']})
        self.assertIsNone(rt._progress(stage, unauthorized, reply=True))
        flow.mirror.apply_entry(unauthorized)
        self.assertIsNone(self.batch._current(flow, q))

    def test_two_scene_report_landings(self):
        for q, zone, pop, order, prelude in ((67195,463,5860263,[15,16],False), (69935,959,8949267,[30,31],True)):
            flow, site = self.start(q, 255)
            stage = self.batch.stages[q,255]
            self.assertEqual((site['move']['territory'], site['move']['pop']), (zone, pop))
            self.assertEqual((site['scenes'], site['clips'], site['fade']), (order, order[-1:], False))
            self.assertEqual(site.get('rewardScene'), order[-1] if prelude else None)
            for bad in (dict(fade=True), dict(clips=order[:1]), dict(scenes=[order[0]-1, order[1]]),
                        dict(move=dict(site['move'], territory=463)) if prelude else dict(rewardScene=order[-1])):
                with self.assertRaises(ValueError):
                    rt._validate_stage(q, dict(stage, sites=[dict(site, **bad)]))
            request = self.play(flow, q, site, 'complete')
            self.assertEqual(request['cutsceneDone'], order[-1:])
            self.assertEqual(flow.on_rules(answered(flow, request)).finished, [q])

    def test_hunt_rejects_skip_and_bad_range(self):
        stage = self.batch.stages[67157, 1]
        first, other, last = stage['sites']
        flow = stage_flow(self.plans, placement(400), 67157, 1)
        entry = dict(stage_entry(self.plans, 67157, 1), batchSeen=[last['instance']])
        self.assertTrue(flow.on_rules(dict(type='quest-update', hunt=last['instance'], entry=entry)).ignored_reply)
        self.assertIsNone(rt._progress(stage, entry))
        for bad in (dict(first, enemy=dict(first['enemy'], radius=0)), first,
                    dict(last, enemy=dict(last['enemy'], wave=3)), dict(last, scenes=[1])):
            with self.assertRaises(ValueError):
                rt._validate_stage(67157, dict(stage, sites=[first, other, bad]))
        for q in (67162, 67164):
            flow, site = self.start(q, 255)
            click(flow, q, site)
            skipped = flow.on_scene_return(q, site['rewardScene'], 0, [1, 0, 0, 0])
            self.assertFalse(skipped.rules)
            self.assertNotIn(q, flow.mirror.completed)

    def test_gate_scene_paths(self):
        ids = {67155, 67169, 67769, 67882, 67886, 68054, 68062, 68504, 68606, 68685, 68717,
               68826, 68835, 69209, 69217, 70207, 70214, 70413, 70454, 70786, 70901, 70906}
        self.assertEqual(self._replay(only=ids), Counter(accept=22, talk=53, interact=3, arrival=2, complete=22))

    def test_no_credit_until_prompt_and_film_both_return(self):
        for q, seq, flag in ((67155, 2, False), (67169, 3, False), (67769, 1, False),
                             (68717, 1, True), (68826, 1, True), (70214, 1, False)):
            tail = [1, 42]  # a nonzero tail isn't an explicit answer
            good = [1] + tail if flag else tail
            for status, args, where in ((0x32, good, 'prompt'), (0x33, good, 'film'),
                                       (0, [0]+tail, 'prompt'), (0, tail if flag else [1]+tail, 'prompt'),
                                       (0, [1]+tail, 'film'), (0, tail, 'early')):
                with self.subTest(q=q, status=status, where=where, args=args):
                    f, site = self.start(q, seq)
                    first, end = site['scenes']
                    self.assertEqual(site['clips'], [end])
                    self.assertEqual(site['prompt'], 'flag' if flag else 'normal')
                    self.assertFalse(click(f, q, site).rules)
                    if where == 'film':
                        self.assertFalse(f.on_scene_return(q, first, 0, good).rules)
                        self.assertEqual(f.mirror.active[q]['seq'], seq)
                    result = f.on_scene_return(q, first if where == 'prompt' else end, status, args)
                    self.assertFalse(result.rules)
                    self.assertEqual(f.mirror.active[q]['seq'], seq)
                    self.assertFalse(f.on_scene_return(q, end, 0, tail).rules)

    def test_reward_prelude_never_selects_an_item(self):
        for q, scene in ((68504, 8), (68606, 11), (69209, 9)):
            for first, last in (([1, 0], [1, 0]), ([], [0, 0]), ([], []), ([], [1, 1000000])):
                with self.subTest(q=q, first=first, last=last):
                    f, site = self.start(q, 255)
                    self.assertEqual(site['rewardScene'], scene)
                    self.assertEqual([x['role'] for x in rt._interaction(self.batch.stages[q, 255])['scenes']],
                                     ['talk', 'reward'])
                    self.assertFalse(click(f, q, site).rules)
                    self.assertFalse(f.on_scene_return(q, scene-1, 0, first+[1, 0]).rules)
                    self.assertFalse(f.on_scene_return(q, scene, 0, last+[1, 0]).rules)
                    self.assertNotIn(q, f.mirror.completed)
                    self.assertEqual(f.mirror.active[q]['seq'], 255)

    def test_dialogue_and_delivery_paths(self):
        ids = {67168, 67173, 67693, 68023, 68050, 68720, 69180, 69300, 69316, 69951, 69952, 70273}
        self.assertEqual(self._replay(only=ids),
                         Counter(accept=12, talk=26, interact=2, arrival=2, deliver=5, complete=12))

    def test_order_independent_deliveries_and_reconnect(self):
        q, seq = 69952, 3
        stage = self.batch.stages[q, seq]
        sites = stage['sites']
        self.assertEqual([s['eventItem'] for s in sites], [2003237]*3)
        for order in ((2, 0, 1), (1, 2, 0)):
            f = stage_flow(self.plans, placement(957), q, seq)
            seen = []
            for index in order:
                site = sites[index]
                f.attune_position = tuple(site['position'])
                held = 3-len(seen)
                self.assertEqual(f.mirror.active[q]['batchHeld'], held)
                self.assertFalse(click(f, q, site).rules)
                self.assertFalse(f.on_scene_return(q, site['scenes'][0], 0, [0, 0, 0]).rules)
                self.assertFalse(f.open)
                self.assertEqual(f.mirror.active[q]['batchHeld'], held)
                req = self.play(f, q, site, 'deliver')
                reply = answered(f, req)
                self.assertFalse(f.on_rules(reply).ignored_reply)
                seen.append(site['instance'])
                if len(seen) == 3:
                    self.assertEqual(f.mirror.active[q]['seq'], 255)
                    self.assertFalse(f.mirror.active[q].get('batchHeld'))
                    break
                # Rebuild the login mirror from only the host journal entry.
                f = stage_flow(self.plans, placement(957), q, seq)
                row = self.batch.routes[q]
                f.mirror.apply_sync(dict(jobId=19, level=row['level'], classBlocked=[],
                                         completed=row['previous'], active=[reply['entry']], dutyClears=[]))
                f.attune_position = tuple(site['position'])
                entry = f.mirror.active[q]
                self.assertEqual(entry['batchSeen'], sorted(seen))
                self.assertEqual(entry['vars'][:2], [len(seen), (3-len(seen)) << 4])
                self.assertIsNone(rt._progress(stage, dict(entry, batchHeld=3)))
                self.assertIsNone(rt._progress(stage, dict(entry, batchSeen=seen+seen)))
                self.assertFalse(click(f, q, site).rules)
                self.assertFalse(f.open)

    def test_report_and_return_paths(self):
        ids = {67135, 67171, 68174, 68491, 68501, 68608, 68833, 68855,
               69893, 69902, 69917, 69944, 69955, 69986, 70070, 70453}
        self.assertEqual(self._replay(only=ids),
                         Counter(accept=16, talk=27, interact=3, wait=3, arrival=3, complete=16))

    def test_trade_cancel_stale_journal_and_reward(self):
        for q in (68174, 68491, 68833, 68855):
            for status, confirm, reward in ((1, [1], [1, 0]), (0, [], [1, 0]), (0, [0], [1, 0]),
                                            (0, [1], [0, 0]), (0, [1], [])):
                with self.subTest(q=q, status=status, confirm=confirm, reward=reward):
                    f, site = self.start(q, 255)
                    trade, final = site['scenes']
                    self.assertEqual(f.mirror.active[q]['batchHeld'], 1)
                    self.assertFalse(click(f, q, site).rules)
                    self.assertFalse(f.on_scene_return(q, trade, status, confirm+[1, 0]).rules)
                    self.assertFalse(f.on_scene_return(q, final, 0, reward+[1, 0]).rules)
                    self.assertNotIn(q, f.mirror.completed)
                    self.assertEqual(f.mirror.active[q]['batchHeld'], 1)
            f, site = self.start(q, 255)
            request = self.play(f, q, site, 'complete')
            invalid = answered(f, request)
            invalid['tradeDone'] = True
            self.assertTrue(f.on_rules(invalid).ignored_reply)
            self.assertNotIn(q, f.mirror.completed)
        for seq in (5, 6, 7, 255):
            f, site = self.start(68833, seq)
            entry = f.mirror.active[68833]
            self.assertEqual(entry.get('batchHeld', 0), int(seq >= 6))
            entry['batchHeld'] = int(seq < 6)
            self.assertFalse(click(f, 68833, site).rules)
            self.assertNotIn(68833, f.open)

    def test_guide_cannot_advance_or_pay(self):
        self._guide_checks(((70070, 2), (70070, 255), (67135, 1), (69893, 2), (69917, 2)))

    def test_confirmation_only_guides(self):
        self._guide_checks(((67186, 1), (67895, 1), (67895, 2), (68817, 255)))

    def test_cancelled_target_or_confirmation(self):
        for q, seq, idx in ((68029, 2, 2), (68079, 1, 0), (69911, 2, 0),
                            (65963, 1, 0), (68817, 1, 0), (68817, 5, 0)):
            site = self.batch.stages[q, seq]['sites'][idx]
            for code, args in ((0x32, [1, 42]), (0x33, [1, 42]), (0, [0, 1, 42])):
                with self.subTest(q=q, seq=seq, code=code):
                    f = stage_flow(self.plans, placement(site['territory']), q, seq)
                    f.attune_position = tuple(site['position'])
                    self.assertFalse(click(f, q, site).rules)
                    self.assertIn(q, f.open)
                    result = f.on_scene_return(q, site['scenes'][0], code, args)
                    self.assertFalse(result.rules)
                    self.assertEqual(f.mirror.active[q]['seq'], seq)
                    self.assertNotIn('batchSeen', f.mirror.active[q])
                    self.assertNotIn(q, f.open)

    def _guide_checks(self, cases):
        from test_msq_passage import echo
        for q, seq in cases:
            with self.subTest(q=q, seq=seq):
                stage = self.batch.stages[q, seq]
                guide = stage['departure']
                f = stage_flow(self.plans, placement(guide['territory']), q, seq)
                f.attune_position = tuple(guide['position'])
                self.assertIn(f.table.by_instance[guide['instance']], f.table.visible(f.mirror, f.plans))
                self.assertIsNone(self.batch.arrival(f))
                req = self.play(f, q, guide, 'depart')
                self.assertEqual(req['op'], 'depart')
                self.assertNotIn('choice', req)
                result = f.on_rules(echo(f, req))
                self.assertFalse(result.ignored_reply)
                self.assertEqual(f.mirror.active[q]['seq'], seq)
                self.assertNotIn(q, f.mirror.completed)
                self.assertFalse(click(f, q, guide).rules)
                self.assertFalse(f.open)

    def test_bad_gate_declarations(self):
        samples = [(68606, 255, [dict(rewardScene=10), dict(rewardScene=True), dict(clips=[10])]),
                   (68717, 1, [dict(prompt=True), dict(clips=[]), dict(scenes=[14, 18])]),
                   (68062, 1, [dict(fade=False), dict(clips=[6])]),
                   (68833, 255, [dict(eventItem=1), dict(heldFrom=0), dict(prompt='normal')]),
                   (69917, 2, [dict(fade=False), dict(clips=[9])]),
                   (69944, 4, [dict(prompt='flag'), dict(eventAction=11), dict(clips=[24])]),
                   (70070, 1, [dict(prompt='flag'), dict(fade=False)])]
        for q, seq, changes in samples:
            stage = self.batch.stages[q, seq]
            for bad in changes:
                with self.subTest(q=q, bad=bad), self.assertRaises(ValueError):
                    rt._validate_stage(q, dict(stage, sites=[dict(stage['sites'][0], **bad)]))

    def _replay(self, only=None):
        # Group by zone to load each table once. Each stage uses its own new mirror.
        zones, stats = defaultdict(list), Counter()
        for (q, seq), st in self.batch.stages.items():
            if only is not None and q not in only:
                continue
            if st['op'] in ('kill', 'wild'):
                # Field combat, including object activation, has separate tests.
                continue
            if st['op'] == 'blocked':
                self.assertTrue(st['block'])
                self.assertFalse(st['sites'])
                continue
            zones[st['sites'][0]['territory']].append((q, seq, st['op'], st['sites']))
        for zone, cases in zones.items():
            table = placement(zone)
            for q, seq, op, sites in cases:
                with self.subTest(q=q, seq=seq, zone=zone):
                    flow = stage_flow(self.plans, table, q, seq)
                    if q == 68840 and seq in (2, 3):
                        flow.current_mount = lambda: 198
                    if q == 68020:
                        flow.current_mount = lambda: 0
                    ctx = 1
                    for i, site in enumerate(sites, 1):
                        flow.attune_position = tuple(site['position'])
                        action = ('wait' if 'eventAction' in site else 'talk') if op == 'mixed' else op
                        self._replay_site(flow, q, seq, action, site, ctx)
                        ctx += 2 if 'eventAction' in site else 1
                        if i < len(sites):
                            self.assertEqual(flow.mirror.active[q]['seq'], seq)
                            self.assertEqual(flow.mirror.active[q]['batchSeen'], sorted(s['instance'] for s in sites[:i]))
                        elif op == 'complete':
                            self.assertIn(q, flow.mirror.completed)
                            self.assertNotIn(q, flow.mirror.active)
                        else:
                            self.assertEqual(flow.mirror.active[q]['seq'], self.plans.next_seq(q, seq))
                            self.assertNotIn('batchSeen', flow.mirror.active[q])
                        stats[action] += 1
        return stats

    def _replay_site(self, flow, q, seq, op, site, ctx):
        if site['kind'] == 'npc':
            npc = flow.table.by_instance[site['instance']]
            self.assertIn(npc, flow.table.visible(flow.mirror, self.plans))
        request = self.play(flow, q, site, op, ctx=ctx)
        expected = dict(type='quest-op', questId=q, op=op, seq=seq, result=1, ctx=ctx,
                        npc=0, instance=site['instance'], scenes=site['scenes'], scene=site['scenes'][-1])
        expected[site['kind']] = site['actor']
        if op == 'say':
            expected.update(sayText=site['sayText'], sayBit=site['sayBit'], channel=10)
        if op == 'probe':
            expected['probeItem'] = site['probeItem']
        if 'eventAction' in site:
            expected.update(ctx=ctx+1, eventAction=site['eventAction'], waitNonce='a'*32)
        if 'eventItem' in site:
            expected.update(eventItem=site['eventItem'], tradeResult=1)
        if 'tradeItems' in site:
            expected.update(eventItem=site['tradeItems'][0], tradeResult=1)
        if op == 'complete':
            expected['choice'] = 0 if self.batch.routes[q]['rewards']['optional'] else -1
        if site['clips']:
            expected['cutsceneDone'] = site['clips']
        if 'snipeScene' in site:
            expected['snipeDone'] = site['snipeScene']
            if 'snipeAgain' in site:
                expected['snipeDone'] = [site['snipeScene'], site['snipeAgain']]
        if 'selectItem' in site:
            expected['selectedItem'] = site['selectItem']
        self.assertEqual(request, expected)
        answer = flow.on_rules(answered(flow, request))
        self.assertEqual(answer.finished, [q], answer.notes)
        self.assertFalse(answer.ignored_reply)
        self.assertFalse(flow.open)

    def test_offer_requirements_and_locked_report(self):
        gate = self.batch.eligible
        for q, key in ((66992, 66991), (66992, 66990), (70127, 65955),
                       (70401, 70407), (70407, 70401)):
            f, _ = self.start(q)
            m = f.mirror
            m.active[key] = dict(seq=1, slot=0)
            self.assertFalse(gate(m, q))
            m.active.clear()
            m.completed.add(key)
            if q in (70401, 70407):
                self.assertFalse(gate(m, q))
                m.completed.add(70413 if q == 70401 else 70406)
            self.assertTrue(gate(m, q))
        for q, must in ((67199, 66236), (69307, 66236), (69307, 66031)):
            f, site = self.start(q)
            f.mirror.completed.remove(must)
            self.assertFalse(gate(f.mirror, q))
            self.assertEqual(click(f, q, site).finished, [q])
        f, site = self.start(65899)
        for bad in ([59, 60], [59, 60, True], '59,60,61', None):
            f.mirror.apply_sync(dict(dutyClears=bad, completed=[65625], classBlocked=[], jobId=19))
            self.assertFalse(gate(f.mirror, 65899))
        f, site = self.start(69186, 255)
        f.mirror.completed.remove(68784)
        self.assertEqual(click(f, 69186, site).finished, [69186])
        self.assertNotIn(69186, f.mirror.completed)
        f, _ = self.start(69186)
        self.assertTrue(gate(f.mirror, 69186))
        for kw in [dict(level=51), dict(job_id=36), dict(job_id=8), dict(job_id=0),
                   dict(job_id=True), dict(completed=set()), dict(class_blocked={67146}),
                   dict(active={100+i: dict(slot=i) for i in range(30)})]:
            f, site = self.start()
            f.mirror.__dict__.update(kw)
            self.assertFalse(gate(f.mirror, 67146))
            self.assertEqual(click(f, 67146, site).finished, [67146])

    def test_blocked_and_wrong_actor(self):
        f, site = self.start()
        q = 67146
        f.mirror.active[q] = dict(seq=2, slot=0, vars=[0]*6)
        reply = click(f, q, site)
        self.assertTrue(any('blocked: kill' in note for note in reply.notes))
        self.assertFalse(reply.rules)
        self.assertEqual(reply.finished, [q])
        f, site = self.start()
        for bad in [site['instance'], site['actor'], (1 << 32) | site['actor'], (1 << 32) | (site['instance']+1)]:
            self.assertEqual(f.on_talk(bad, q).finished, [q])
        for pos in (None, [0, 0, float('nan')], [0, float('inf'), 0], [10000, 10000, 10000]):
            f.attune_position = pos
            self.assertEqual(click(f, q, site).finished, [q])
        f, site = self.start()
        f.table.territory += 1
        self.assertEqual(click(f, q, site).finished, [q])

    def test_offer_cancel_invalid_duplicate_and_stale(self):
        q = 70446
        for scene, status, args in [(0, 1, [1, 0, 0]), (0, 0, [0, 0, 0]), (0, 0, [1, 0]),
                                    (0, 0, [1, 2, 0, 0]), (0, 0, [True, 0, 0]), (2, 0, [1, 0, 0])]:
            f, site = self.start(q)
            click(f, q, site)
            step = f.on_scene_return(q, scene, status, args)
            self.assertEqual(step.finished, [q])
            self.assertFalse(step.rules)
            self.assertFalse(f.mirror.active)
        for problem in ('position', 'late', 'cancel', 'owner', 'job', 'switched', 'clip', 'overlap'):
            f, site = self.start(q)
            click(f, q, site)
            self.assertFalse(click(f, q, site).packets)
            self.assertFalse(f.on_scene_return(q, 0, 0, [1, 0, 0]).rules)
            self.assertFalse(f.on_scene_return(q, 1, 0, [0, 0]).rules)
            if problem == 'position':
                f.attune_position = None
            elif problem == 'owner':
                f.open[q].target += 1
            elif problem == 'job':
                f.mirror.job_id = 36
            elif problem == 'clip':
                f.open[q].ctx['run'].by_scene[2]['isCutscene'] = False
            elif problem == 'overlap':
                f.mirror.active[q] = dict(slot=0, seq=1, vars=[0]*6)
            with mock.patch.dict(os.environ, {'OF_MSQ_BATCH': '0' if problem == 'switched' else '1'}):
                step = f.on_scene_return(q, 1 if problem == 'late' else 2, 0,
                                         [1, 0, 0] if problem == 'cancel' else [0, 0])
            self.assertEqual(step.finished, [q])
            self.assertFalse(step.rules)
            self.assertFalse(f.open)

    def test_pending_result_is_correlated(self):
        q = 67146
        f, site = self.start(q)
        req = self.play(f, q, site, 'accept')
        self.assertFalse(click(f, q, site).packets)
        self.assertFalse(f.on_scene_return(q, 1, 0, [0, 0]).rules)
        msg = answered(f, req)
        for change in (dict(type='quest-update'), dict(ctx=req['ctx']+1), dict(op='complete'),
                       dict(questId=67147), dict(accepted=1), dict(slot=True), dict(completeFlag=True),
                       dict(entry=dict(msg['entry'], seq=255)), dict(entry=dict(msg['entry'], vars=[1]*6))):
            self.assertTrue(f.on_rules(dict(msg, **change)).ignored_reply, change)
            self.assertFalse(f.mirror.active)
        self.assertEqual(f.on_rules(msg).finished, [q])
        self.assertTrue(f.on_rules(msg).ignored_reply)
        self.assertEqual(f.mirror.active[q]['seq'], 1)
        f, site = self.start(q)
        req = self.play(f, q, site, 'accept')
        msg = dict(type='quest-result', questId=q, ctx=req['ctx'], op='accept', accepted=False)
        self.assertEqual(f.on_rules(msg).finished, [q])
        self.assertFalse(f.mirror.active)

    def test_reward_round_trip_and_inventory_once(self):
        q = 67699
        for first, last in (([], []), ([1, 0], []), ([1, 0], [1, 1]), ([1, 99], None), ([0, 0], None)):
            f, site = self.start(q, 255)
            click(f, q, site)
            a, b = site['scenes']
            step = f.on_scene_return(q, a, 0, first + [0, 0])
            if f.open:
                step = f.on_scene_return(q, b, 0, last + [0, 0])
            self.assertFalse(step.rules)
            self.assertEqual(step.finished, [q])
        f, site = self.start(q, 255)
        inv = mock.Mock()
        f.unlock_inventory = lambda: inv
        item = self.batch.routes[q]['rewards']['optional'][0]['id']
        req = self.play(f, q, site, 'complete', [[1, item, 0, 0]]*2)
        self.assertEqual(req['choice'], 0)
        msg = answered(f, req)
        rw = msg['reward']
        loot = rw['loot']
        for bad in (dict(rw, gil=1), dict(rw, items=[]), dict(rw, loot=dict(loot, changed=[])),
                    dict(rw, loot=dict(loot, changed=loot['changed']*2))):
            self.assertTrue(f.on_rules(dict(msg, reward=bad)).ignored_reply)
            self.assertFalse(self.batch.sync_inventory(f, msg))
            inv.apply.assert_not_called()
        self.assertEqual(f.on_rules(msg).finished, [q])
        self.assertTrue(self.batch.sync_inventory(f, msg))
        self.assertFalse(self.batch.sync_inventory(f, msg))
        self.assertTrue(f.on_rules(msg).ignored_reply)
        inv.apply.assert_called_once_with(loot['changed'])

    def test_object_spawn_and_retire(self):
        q = 69312
        f, site = self.start(q)
        front = SimpleNamespace(evflow=f, a=SimpleNamespace(territory=f.table.territory), in_world=True,
                                zoning=False, next_id=0x40000030, free=[17], c=mock.Mock(), L=mock.Mock(), send=mock.Mock())
        self.assertEqual(station_flow.spawn_objects(front), 1, front.L.call_args_list)
        self.assertEqual(station_flow.spawn_objects(front), 0)
        front.c.ipc.assert_called_once()
        aid = f.table.entity_of['eobj', site['instance']]
        self.assertFalse(f.on_talk(aid, q).finished)
        self.assertFalse(f.on_scene_return(q, 0, 0, [1, 0, 0]).rules)
        req, = f.on_scene_return(q, 1, 0, [0, 0]).rules
        self.assertEqual((req['npc'], req['eobj']), (0, site['actor']))
        f.on_rules(answered(f, req))
        station_flow.spawn_objects(front)
        self.assertNotIn(aid, f.table.spawned)
        self.assertNotIn(('eobj', site['instance']), f.table.entity_of)
        front.send.assert_called_once()
        for key in ('OF_QUEST_EOBJ', 'OF_QUEST_EOBJ_SPAWN'):
            f, site = self.start(q)
            with mock.patch.dict(os.environ, {key: '0'}):
                self.assertFalse(self.batch.eligible(f.mirror, q))
                self.assertEqual(click(f, q, site).finished, [q])

    def test_single_issuer_projection(self):
        q = 67189
        f, site = self.start(q)
        npc = f.table.by_instance[site['instance']]
        self.assertIn(npc, f.table.visible(f.mirror, self.plans))
        f.mirror.completed.clear()
        self.assertNotIn(npc, f.table.visible(f.mirror, self.plans))
        f.mirror.completed.add(67188)
        npc['handlers'] = []
        self.assertNotIn(npc, f.table.visible(f.mirror, self.plans))
        self.assertEqual(click(f, q, site).finished, [q])


if __name__ == '__main__':
    unittest.main()
