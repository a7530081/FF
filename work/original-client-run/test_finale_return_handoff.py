"""QB5061 relay through the real front with a fake link, zone and quest replies only."""
import os
from pathlib import Path
import struct
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import duty_test_kit as kit
import event_packets as ep
import qb_director

QUEST = 70058
ARENA, LOBBY, SANDS = 1052, 1053, 212


def sync(b, seq, qid=QUEST):
    row = dict(slot=0, quest=qid, seq=seq, flags=0, acceptJob=7, vars=[0]*6, counters={})
    b.on_rules(dict(type='quest-state', active=[row], completed=[], attuned=[], level=50, jobId=7))


def moves(b):
    return [(name, struct.unpack_from('<H', data, offset)[0])
            for name, _, data in b.c.sent
            for key, offset in (('PrepareZoning', 4), ('InitZone', 2)) if name == key]


def scenes(b):
    return [struct.unpack_from('<H', data, 12)[0] for name, _, data in b.c.sent if name == 'EventPlay']


def ops(b):
    return [m for m in b.link.msgs if m['type'] == 'quest-op']


def returned(b, status, scene=30, params=(0, 0), qid=QUEST):
    op = next(code for capacity, code, _ in ep.EVENT_RETURN if capacity >= len(params))
    b._events_client(op, ep.encode_client(op, (qid, scene, status, list(params))))


def arrival(dest, seq, scene, qid=QUEST):
    b = kit.bridge(dest)
    b.rules_player = 'synthetic'
    b.c.zs.chara['level'] = 50
    kit.spawn(b)
    b._events_start()
    sync(b, seq, qid)
    assert scenes(b) == [scene] and not ops(b) and b.evflow.open[qid].arg == dest
    return b


def check_request(b, seq, scene):
    req, = ops(b)
    assert req == dict(type='quest-op', op='room-arrival', questId=QUEST,
                       seq=seq, scene=scene, ctx=req['ctx']), req
    assert b.evflow.open[QUEST].pending_ctx == req['ctx']
    assert b.evmirror.active[QUEST]['seq'] == seq
    return req


def run_lobby(seq, scene):
    b = arrival(LOBBY, seq, scene)
    if seq == 5:
        # Old success and abort must not consume the new scene in the same territory.
        for status in (0, 53):
            returned(b, status, 10)
            assert not ops(b) and b.evflow.open[QUEST].cur['scene'] == scene
    returned(b, 0, scene, (0xffffffff, 1))  # The two quest tail words can be nonzero.
    req = check_request(b, seq, scene)
    for status in (0, 53):
        returned(b, status, scene)
        assert check_request(b, seq, scene) == req
    updated = dict(b.evmirror.active[QUEST], quest=QUEST, seq=seq + 1)
    b.on_rules(dict(type='quest-result', ctx=req['ctx'], op=req['op'], questId=QUEST,
                    accepted=True, slot=0, entry=updated, updated=[], cleared=False, completeFlag=False))
    returned(b, 0, scene)
    assert not b.evflow.open and ops(b) == [req] and scenes(b) == [scene]
    assert b.evmirror.active[QUEST]['seq'] == seq + 1
    print('PASS lobby arrival', seq, scene, 'one request including late replies')


def run_stale():
    b = arrival(LOBBY, 3, 10)
    sync(b, 5)  # Same territory, different step while 10 is still open.
    assert b.evflow.open[QUEST].cur['scene'] == 10
    returned(b, 0, 10)
    assert not ops(b) and not b.evflow.open and b.evmirror.active[QUEST]['seq'] == 5

    b = arrival(LOBBY, 5, 19)
    with patch.object(b.evflow.table, 'territory', SANDS):
        returned(b, 0, 19)
    assert not ops(b) and not b.evflow.open and b.evmirror.active[QUEST]['seq'] == 5
    print('PASS stale sequence and changed territory rejected')


def run_other_quest():
    with patch.dict(os.environ, OF_QUEST_TRIAL='66053'):
        b = arrival(SANDS, 2, 3, qid=66053)
        returned(b, 0, 3, qid=66053)
        req, = ops(b)
        assert req == dict(type='quest-op', op='room-arrival', questId=66053, ctx=req['ctx'])
        print('PASS 66053 room-arrival format unchanged')


def run(dest, status=0):
    b = kit.bridge(ARENA)
    b.rules_player = 'synthetic'
    b.in_duty_zone = True
    b.c.zs.chara['level'] = 50
    b.duty_director = qb_director.QuestBattleDirector(5061, ARENA, 867, 1800, 50)
    b.duty_director.init()
    b.on_rules(dict(type='quest-battle-state', questId=QUEST, questBattleId=5061,
                    phase='won', outcome='won', questSeq=7))
    # The return result identifies the launch. Only a subsequent zone selects the destination.
    launch = dict(kit.LEAVE, kind='quest-battle', cfc=867, questBattleId=5061,
                  outcome='won', returnTerritory=LOBBY, x=-690.0, y=-185.73, z=480.0)
    b.on_rules(launch)
    assert b.duty_director is None and b.a.territory == ARENA and not b.zoning
    assert not moves(b) and not ops(b) and not scenes(b)
    b.on_rules(dict(type='zone', territory=dest, x=1.0, y=2.0, z=3.0, rot=0.0))
    expected = [('PrepareZoning', dest), ('InitZone', dest)]
    assert moves(b) == expected and b.zoning and b.a.territory == dest
    assert b.pos == (1.0, 2.0, 3.0) and not scenes(b) and not ops(b)
    kit.spawn(b)
    b._events_start()
    sync(b, 7)
    assert b.evflow is not None and b.evmirror.active[QUEST]['seq'] == 7
    assert scenes(b) == ([30] if dest == SANDS else []) and not ops(b)
    assert b.evflow.finale_arrival() is None
    returned(b, status)
    if dest == SANDS and not status:
        req = check_request(b, 7, 30)
        returned(b, 0)  # Duplicate while waiting for the server
        assert check_request(b, 7, 30) == req
        # A room acknowledgement changes the mirror. Do not credit the quest or claim a reward.
        updated = dict(b.evmirror.active[QUEST], quest=QUEST, seq=255)
        b.on_rules(dict(type='quest-result', ctx=req['ctx'], op=req['op'], questId=QUEST,
                        accepted=True, slot=0, entry=updated, updated=[], cleared=False, completeFlag=False))
        assert b.evmirror.active[QUEST]['seq'] == 255 and QUEST not in b.evmirror.completed
        returned(b, 0)  # Late return after the acknowledgement
        sync(b, 255)
        assert len(ops(b)) == 1
    else:
        assert not ops(b) and b.evmirror.active[QUEST]['seq'] == 7
    assert not b.evflow.open and moves(b) == expected
    assert not b.in_duty_zone and b.duty_director is None
    assert scenes(b) == ([30] if dest == SANDS else [])
    print('PASS QB5061 return', dest, 'status', status, 'scene', scenes(b),
          'sequence', b.evmirror.active[QUEST]['seq'], 'requests', len(ops(b)))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with patch.dict(os.environ, {}, clear=True):
        kit.env(OF_DUTY='1', OF_DUTY_WIRE='spawnid,acs-late', OF_QUEST_BATTLE='instance',
                OF_DUTY_PRAETORIUM_TRIAL='1', OF_DUTY_ULTIMA_TRIAL='1', OF_QUEST_TRIAL='70058',
                OF_SCENES_NEW='1', OF_QUEST_VARS='1', OF_QB_PROMPT='1', OF_QB5061='1',
                OF_QUEST_INTRO='1', OF_QUEST_SCENE_FLAGS='1', OF_QUEST_ALLOW_HANDOVER='1')
        run_stale()
        run_lobby(3, 10)
        run_lobby(5, 19)
        run_other_quest()
        run(SANDS)
        run(SANDS, 53)
        run(LOBBY)
