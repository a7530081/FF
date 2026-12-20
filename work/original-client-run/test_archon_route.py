"""70057 end-to-end front rehearsal, using real route files and an in-memory rules link.
No game, sockets, persisted characters or implied live battle result.
"""
import copy
import os
from pathlib import Path
import struct
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import duty_test_kit as kit
import event_flow as event
import event_packets as ep
import qb_prompt as qbp
import station_flow as station

Q = 70057
CFG = dict(OF_DUTY='1', OF_QUEST_TRIAL='70057', OF_SCENES_NEW='1', OF_QUEST_VARS='1',
           OF_QUEST_BATTLE='instance', OF_QB_PROMPT='1', OF_QB5060='1', OF_QUEST_EOBJ='1',
           OF_QUEST_EOBJ_SPAWN='1', OF_QUEST_INTRO='1', OF_QUEST_SCENE_FLAGS='1')


def entry(seq, qid=Q):
    return dict(slot=0, quest=qid, seq=seq, flags=0, acceptJob=7, vars=[0]*6, counters={})


def sync(b, seq, level=49, completed=(66058, 66236), other=()):
    b.on_rules(dict(type='quest-state', active=([entry(seq)] if seq else []) + list(other),
                    completed=list(completed), attuned=[], level=level, jobId=7))


def bridge(zone=140, seq=3, level=49, **kw):
    b = kit.bridge(zone)
    b.rules_player = 'synthetic'
    b.c.zs.chara['level'] = level
    kit.spawn(b)
    b._events_start()
    sync(b, seq, level=level, **kw)
    return b


def scenes(b):
    return [struct.unpack_from('<H', payload, 12)[0] for name, _, payload in b.c.sent if name == 'EventPlay']


def ops(b):
    return [m for m in b.link.msgs if m['type'] == 'quest-op']


def talk(b, site, target=None, qid=Q):
    b._events_client(766, struct.pack('<QII', (1 << 32) | site if target is None else target, qid, 0))


def ret(b, scene, *values, status=0, tail=(0xffffffff, 1), qid=Q):
    params = list(values + tail)
    op = next(code for cap, code, _ in ep.EVENT_RETURN if cap >= len(params))
    b._events_client(op, ep.encode_client(op, (qid, scene, status, params)))


def answer(b, req, **extra):
    msg = dict(type='quest-result', ctx=req['ctx'], questId=Q, op=req['op'], accepted=True,
               slot=0, entry=None, updated=[], reward=None, cleared=False, completeFlag=False)
    msg.update(extra)
    b.on_rules(msg)


def trigger(b, kind=11, qb=5060):
    return qbp.on_client_trigger(b, kit.ct(qbp.CMD, 0, kind, qb, 1))


def check_profiles():
    import content_profiles as profiles
    for city in ('uldah', 'gridania', 'limsa'):
        for phase in ('archon', 'finale'):
            profile = city + '-' + phase
            with patch.dict(os.environ, {}, clear=True):
                kit.env(**profiles.resolve({profiles.SELECTOR:profile}))
                b = bridge(140, 3)
                assert qbp.quest_served(Q) and b.evflow.plans.get(Q), profile
                talk(b, 4301817)
                assert scenes(b) == [7] and trigger(b) and ops(b)[-1]['questBattleId'] == 5060, profile
                if phase == 'finale':
                    b = bridge(1053, 0, level=50, other=[entry(6, 70058)])
                    talk(b, 9164247, qid=70058)
                    assert scenes(b) == [24] and trigger(b, qb=5061) and ops(b)[-1]['questBattleId'] == 5061, profile
    print('PASS all three cities with both resolved launcher profiles')


def check_switches():
    row = station.instance_quests()[Q]
    assert qbp.quest_served(Q)
    for key in ('OF_DUTY', 'OF_SCENES_NEW', 'OF_QUEST_VARS', 'OF_QB_PROMPT', 'OF_QB5060',
                'OF_QUEST_EOBJ', 'OF_QUEST_EOBJ_SPAWN', 'OF_QUEST_BATTLE', 'OF_QUEST_TRIAL'):
        with patch.dict(os.environ, {key: '0'}):
            assert not qbp.quest_served(Q), key
    for key, bad in (('OF_DUTY_COMBAT', '0'), ('OF_QB_BIND', 'strict'), ('OF_QB_WIRE', 'seq=early'),
                     ('OF_QB_WIRE', 'companions, NoEnemies'), ('OF_QB_WIRE', 'names=candidate'),
                     ('OF_QB_PROMPT_WIRE', 'check=none'), ('OF_QB_PROMPT_WIRE', 'yes=ct823')):
        with patch.dict(os.environ, {key: bad}):
            assert not qbp.battle_entry_served(row), (key, bad)
    for field in ('questBattleId', 'requestKind', 'hostTerritoryId', 'territoryTypeId', 'cfc', 'promptScene',
                  'promptActors', 'scriptWaves', 'enemies'):
        assert not qbp.battle_entry_served(dict(row, **{field: None})), field
    for field in ('bnpcNameId', 'bnpcBaseId', 'levelRow', 'status', 'bindingLevel', 'param'):
        broken = copy.deepcopy(row)
        broken['enemies'][2][field] = None
        assert not qbp.battle_entry_served(broken), field
    for disabled in (dict(OF_QB5060='0'), dict(OF_NO_TRAVEL='1')):
        with patch.dict(os.environ, disabled):
            b = bridge(140, 4)
            assert not b.evflow.plans.get(Q) and not scenes(b) and not ops(b)
    import quest_trial
    isfile = os.path.isfile
    def missing_model(path):
        return os.path.basename(path) != 'bnpc-models-trials.json' and isfile(path)
    with patch.object(os.path, 'isfile', missing_model):
        assert not quest_trial.archon_route(quest_trial.load(Q))
    print('PASS opt-in, prompt, stage and bound-enemy requirements')


def check_story():
    for opts in (dict(level=48), dict(completed=[66058]), dict(completed=[66236]),
                 dict(other=[entry(1, 66572)]), dict(completed=[66058], other=[entry(1, 66237)])):
        b = bridge(212, 0, **opts)
        assert not event._available(b.evflow.plans, b.evmirror, Q)
        talk(b, 4259225)
        assert not ops(b) and not scenes(b)
    for mount in (66236, 66237, 66238):
        b = bridge(212, 0, completed=[66058, mount])
        talk(b, 4259225)
        ret(b, 0, 1)
        assert scenes(b) == [0, 1] and not ops(b)
        ret(b, 0, 1, status=53)  # late cancellation from scene 0
        ret(b, 1, status=53 if mount == 66237 else 0)
        if mount == 66237:
            assert not ops(b) and not b.evflow.open
            continue
        req, = ops(b)
        assert req == dict(type='quest-op', questId=Q, ctx=req['ctx'], op='accept', seq=0, result=1,
                           scene=1, npc=1006690, instance=4259225)
        answer(b, req, entry=entry(1))
        assert not b.evflow.open and b.evmirror.active[Q]['seq'] == 1
    b = bridge(140, 1)
    for seq, npc, site, scene in ((1, 1006578, 4265821, 2), (2, 1006633, 4265831, 3)):
        talk(b, site)
        ret(b, scene)
        req = ops(b)[-1]
        assert req == dict(type='quest-op', questId=Q, ctx=req['ctx'], op='talk', seq=seq,
                           result=1, scene=scene, npc=npc, instance=site)
        ret(b, scene)
        assert b.evmirror.active[Q]['seq'] == seq and len(ops(b)) == seq
        answer(b, req, entry=entry(seq + 1))
    assert scenes(b) == [2, 3] and b.evmirror.active[Q]['seq'] == 3
    print('PASS offer, prerequisite variants, delayed acceptance, both NPC stages and object spawn')
    return b


def check_battle(b):
    site = 4301817
    target = b.evflow.table.entity_of[('eobj', site)]
    talk(b, site, target)
    ret(b, 8, 1)
    assert scenes(b) == [2, 3, 7] and len(ops(b)) == 2 and Q in b.evflow.open
    assert trigger(b) and trigger(b)
    assert len(ops(b)) == 3
    req = ops(b)[-1]
    assert req == dict(type='quest-op', questId=Q, ctx=req['ctx'], op='battle-check', seq=3, scene=7,
                       questBattleId=5060, npc=0, instance=site, eobj=2002252, kind=11)
    for bogus in (dict(ctx=req['ctx']+9), dict(questId=70058), dict(accepted=1), dict(entry=entry(4))):
        answer(b, req, **bogus)
        assert b.evflow.open[Q].ctx['qbPrompt']['phase'] == 'checking' and b.evmirror.active[Q]['seq'] == 3
    answer(b, req)
    ret(b, 7, 1)
    enter = ops(b)[-1]
    assert enter == dict(req, ctx=enter['ctx'], op='battle-enter', result=1)
    ret(b, 7, 1)
    answer(b, enter, entry=entry(4))
    assert len(ops(b)) == 4 and b.evmirror.active[Q]['seq'] == 3 and Q in b.evflow.open
    answer(b, enter)
    assert not b.evflow.open and b.evmirror.active[Q]['seq'] == 3
    assert b.evflow.archon_arrival() is None
    for conditions in ('wrong-object', 'low-level', 'already-used', 'no-check', 'wrong-kind',
                       'pending', 'refused', 'empty', 'cancelled', 'bad-tail', 'stale'):
        b = bridge(level=48 if conditions == 'low-level' else 49)
        if conditions == 'already-used':
            b.evmirror.active[Q]['vars'][0] = 1
        talk(b, site, target=2002252 if conditions == 'wrong-object' else None)
        if conditions in ('wrong-object', 'low-level', 'already-used'):
            assert not scenes(b) and not ops(b), conditions
            continue
        if conditions != 'no-check':
            trigger(b, kind=10 if conditions == 'wrong-kind' else 11)
            if conditions == 'wrong-kind':
                assert not ops(b)
                continue
            req, = ops(b)
            if conditions != 'pending':
                answer(b, req, accepted=conditions != 'refused')
            if conditions == 'stale':
                b.evmirror.active[Q]['seq'] = 2
        ret(b, 7, *(() if conditions == 'empty' else (0 if conditions == 'cancelled' else 1,)),
            tail=() if conditions == 'bad-tail' else (0, 0))
        assert all(m['op'] == 'battle-check' for m in ops(b)) and not b.evflow.open, conditions
    print('PASS exact EObj, one host preflight, no implicit victory, cancellation and stale guards')


def check_return():
    for zone, seq in ((1049, 4), (147, 4), (140, 3), (140, 255)):
        b = bridge(zone, seq)
        assert not scenes(b) and not ops(b)
    for mode in ('cancelled', 'stale', 'normal'):
        b = bridge(140, 4)
        assert scenes(b) == [11] and not ops(b)
        ret(b, 8, 1)
        if mode == 'stale':
            sync(b, 3)
        ret(b, 11, status=53 if mode == 'cancelled' else 0)
        if mode != 'normal':
            assert not ops(b) and not b.evflow.open
            continue
        req, = ops(b)
        assert req == dict(type='quest-op', questId=Q, ctx=req['ctx'], op='room-arrival', seq=4, scene=11)
        ret(b, 11)
        assert ops(b) == [req] and b.evmirror.active[Q]['seq'] == 4
        answer(b, req, entry=entry(255))
        assert b.evmirror.active[Q]['seq'] == 255 and not b.evflow.open
        talk(b, 4265821)
        ret(b, 12, 1, 3)
        done = ops(b)[-1]
        assert done == dict(type='quest-op', questId=Q, ctx=done['ctx'], op='complete', seq=255, scene=12,
                            npc=1006578, instance=4265821, result=1, choice=3)
        answer(b, done, cleared=True, completeFlag=True)
        assert Q in b.evmirror.completed and not b.evflow.open
    for values in ((), (1,), (0, 0), (1, 4), (1, 3183), (1, 0), (1, 0, 1)):
        b = bridge(140, 255)
        talk(b, 4265821)
        ret(b, 12, *values)
        assert [m['choice'] for m in ops(b)] == ([values[1]] if values in ((1, 3183), (1, 0)) else []), values
    print('PASS fresh host stage only, return cutscene, report choice and completion acknowledgement')


ROADS = [
    (66573, 140,   0, 1006578, 4265821, 0),
    (66573, 147, 255, 1006638, 4268906, 2),
    (69408, 147,   0, 1006638, 4268906, 0),
    (69408, 147,   1, 1006647, 4269927, 2),
    (69408, 147, 255, 1006646, 4269938, 25),
    (69409, 147,   0, 1006646, 4269938, 0),
    (69409, 147,   1, 1006657, 4270118, 2),
    (69409, 147, 255, 1006657, 4270118, 13),
    (70058, 147,   0, 1006657, 4270118, 0),
    (70058, 147,   1, 1006668, 4270160, 2),
    (70058, 212, 255, 1006692, 4259227, 36),
    (66711, 212,   0, 1006693, 4497337, 0),
    (66711, 212,   1, 1007533, 4497361, 2),
    (66711, 212,   1, 1007534, 4497356, 3),
    (66711, 212,   1, 1007531, 4497357, 4),
    (66711, 212,   1, 1007530, 4309304, 5),
    (66711, 212,   1, 1007478, 4330030, 6),
    (66711, 212, 255, 1007722, 4497327, 8),
]


def check_followups():
    prior = {66573:70057, 69408:66573, 69409:69408, 70058:69409, 66711:70058}
    kit.env(**dict(CFG, OF_QUEST_TRIAL='70057,69408,69409,70058', OF_QUEST_EMOTE='1',
                   OF_DUTY_PRAETORIUM_TRIAL='1', OF_DUTY_CASTRUM_TRIAL='1',
                   OF_DUTY_ULTIMA_TRIAL='1', OF_QB5061='1'))
    for qid, zone, seq, npc, site, scene in ROADS:
        b = bridge(zone, 0, level=50, completed=[prior[qid]], other=[entry(seq, qid)] if seq else [])
        talk(b, site, qid=qid)
        assert scenes(b) == [scene], (qid, seq, b.logs[-3:])
        values = {0:(1,), 1:(), 255:(1, 0)}[seq]
        ret(b, scene, *values, qid=qid)
        req, = ops(b)
        expected = dict(type='quest-op', questId=qid, ctx=req['ctx'], seq=seq, npc=npc,
                        op={0:'accept', 1:'talk', 255:'complete'}[seq], scene=scene, instance=site, result=1)
        if seq == 255:
            expected['choice'] = -1 if qid in (66573, 70058) else 0
        assert req == expected, req
    b = bridge(140, 0, level=50, other=[entry(255, 66573)])
    talk(b, 4268906, qid=66573)
    ret(b, 2, 1, qid=66573)
    assert not ops(b)
    b = bridge(147, 0, level=50, other=[entry(2, 69408)])
    for site, npc in ((4269961, 1006648), (4269983, 1006649), (4269984, 1006650)):
        b._e19_trigger(kit.ct(b.CT_EMOTE, 30)[:24] + struct.pack('<Q', (1 << 32) | site))
        assert b.link.msgs[-1] == dict(type='emote', emote=30, target=str(npc))
        assert station.emote_target(b, npc) is None and station.emote_target(b, site) is None
    b = bridge(1053, 0, level=50, other=[entry(6, 70058)])
    talk(b, 9164247, qid=70058)
    assert scenes(b) == [24] and trigger(b, qb=5061)
    req, = ops(b)
    assert req == dict(type='quest-op', ctx=req['ctx'], questId=70058, op='battle-check', seq=6,
                       scene=24, kind=11, questBattleId=5061, npc=1039201, instance=9164247, eobj=0)
    answer(b, req, questId=70058)
    ret(b, 24, 1, qid=70058)
    assert ops(b)[-1] == dict(req, ctx=ops(b)[-1]['ctx'], op='battle-enter', result=1, eobj=0)
    print('PASS five follow-up quests, 18 NPC actions, three soldier emotes and QB5061')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with patch.dict(os.environ, {}, clear=True), patch.object(qbp, 'TIMERS', False):
        kit.env(**CFG)
        check_switches()
        check_battle(check_story())
        check_return()
        check_followups()
        check_profiles()
