"""QB59: real static plans and event selection, synthetic player and rules answers only."""
from copy import deepcopy
import os
from pathlib import Path
import struct
import sys
from threading import Lock
from types import SimpleNamespace
from unittest.mock import mock_open, patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import event_flow as ev
import qb_prompt as qb
import quest_trial
import station_flow

DATA = HERE.parents[1] / 'data/original-client'
Q = 66347
ENABLED = dict(OF_QB59_CONTEST='1', OF_SCENES_NEW='1', OF_QB_PROMPT='1', OF_DUTY='1',
               OF_QUEST_BATTLE='instance')
SITES = {0: (135, 1006264, 4259850, 0), 1: (135, 1006265, 4259892, 2), 255: (137, 1006266, 4258355, 5)}


def entry(seq):
    return dict(quest=Q, seq=seq, slot=0, vars=[0]*6)


def flow(seq=0, zone=None, level=30, completed=(66346,)):
    plans = ev.QuestPlans.load(DATA / 'quests/playable.json')
    quest_trial.apply(plans)
    station_flow.apply(plans, ev.served_capabilities())
    docs = quest_trial.scene_docs(ev.sf.SceneDocs(DATA / 'quests/scenes'))
    mirror = ev.QuestMirror()
    mirror.level, mirror.completed = level, set(completed)
    if seq:
        mirror.apply_entry(entry(seq))
    return ev.EventFlow(ev.NpcTable.load(DATA / f'npcs/{zone or SITES[seq][0]}.json'), plans, mirror, scene_docs=docs)


def interact(f, seq, expected=True, target=None):
    _, _, site, scene = SITES[seq]
    step = f.on_talk(target or ((1 << 32) | site), Q)
    assert not any('flow error' in n for n in step.notes), step.notes
    assert not step.rules
    assert [struct.unpack_from('<H', p, 12)[0] for name, _, p in step.packets if name == 'EventPlay'] == (
        [scene] if expected else []), step.notes
    assert bool(f.open) == expected


def answer(f, seq, *args, status=0):
    step = f.on_scene_return(Q, SITES[seq][3], status, [*args, 0, 0])
    assert not any('flow error' in n for n in step.notes), step.notes
    for op in step.rules:
        _, npc, instance, scene = SITES[seq]
        assert (op['questId'], op['seq'], op['npc'], op['instance'], op['scene']) == (Q, seq, npc, instance, scene)
    return step.rules


def prompt(f, kind=10):
    checks, replies = [], []
    b = SimpleNamespace(evflow=f, lock=Lock(), L=lambda _: None,
                        c=SimpleNamespace(ipc=lambda name, p, opcode: replies.append(name)),
                        link=SimpleNamespace(send=lambda **msg: checks.append(msg)))
    packet = struct.pack('<H2x5IQ', qb.CMD, 0, kind, 59, 1, 0, 0)
    assert qb.on_client_trigger(b, packet)
    if kind != 10:
        assert not checks and not f.open
        return
    assert qb.on_client_trigger(b, packet)
    check, = checks
    assert not replies
    assert (check['op'], check['questId'], check['seq'], check['npc'], check['instance'], check['scene'],
            check['questBattleId'], check['kind'], check['eobj']) == ('battle-check', Q, 1, 1006265, 4259892, 2, 59, 10, 0)
    return b, check, replies


def run():
    for opts in [*({key: '0'} for key in ENABLED), {'OF_QB_BIND': 'strict'}, {'OF_DUTY_COMBAT': '0'},
                 {'OF_QUEST_BATTLE': 'aid-win'}, {'OF_QB_PROMPT_WIRE': 'check=none'}, {'OF_QB_PROMPT_WIRE': 'yes=ct823'},
                 *({'OF_QB_WIRE': t} for t in ('seq=early', 'noenemies', 'names=candidate'))]:
        with patch.dict(os.environ, opts):
            assert not qb.quest_served(Q), opts
            interact(flow(), 0, False)
            interact(flow(1), 1, False)
    assert qb.quest_served(Q)
    # The host and front must reject the same changed file without suppressing other battles.
    source = DATA / 'quest-battles/instance-qb59.json'
    raw = source.read_bytes().replace(b'\r\n', b'\n')
    original = open
    for image, accepted in ((raw.replace(b'\n', b'\r\n'), True), (b'\xef\xbb\xbf'+raw, False),
                            (raw+b' ', False), (b'{}', False)):
        station_flow._qb_cache.clear()
        def read(path, *args, **kwargs):
            return mock_open(read_data=image)() if Path(path).name == source.name else original(path, *args, **kwargs)
        with patch.object(station_flow, 'open', read, create=True):
            assert qb.quest_served(Q) == accepted and 66086 in station_flow.instance_quests()
    station_flow._qb_cache.clear()
    binding = station_flow.instance_quests()[Q]
    for key in ('promptActors', 'enemies', 'levelSync', 'resultSequence', 'advanceOn', 'scriptWaves'):
        modified = deepcopy(binding)
        del modified[key]
        assert not qb.battle_entry_served(modified)
    interact(flow(completed=()), 0, False)
    interact(flow(level=29), 0, False)
    interact(flow(completed=(Q,)), 0, False)
    interact(flow(1, zone=137), 1, False)
    interact(flow(1), 0, False)
    interact(flow(1), 1, False, target=((1 << 32) | 1006265))
    interact(flow(255), 1, False)
    damaged = flow()
    damaged.scene_docs.get(Q)['interactions'][1]['scenes'][0]['startsQuestBattle']['questBattleId'] = 60
    interact(damaged, 0, False)

    for seq in SITES:
        for value, status in ((0, 0), (1, 0x35), (2, 0)):
            f = flow(seq)
            interact(f, seq)
            assert not answer(f, seq, value, status=status) and not f.open
    for case in ('no-check', 'wrong-kind', 'pending', 'rejected', 'decline', 'moved', 'stale', 'wrong-reply'):
        f = flow(1)
        interact(f, 1)
        if case == 'wrong-kind':
            prompt(f, 11)
            continue
        if case != 'no-check':
            b, req, replies = prompt(f)
            if case != 'pending':
                assert qb.on_rules(b, dict(type='quest-result', op='battle-check', ctx=req['ctx'],
                                           questId=Q + int(case == 'wrong-reply'), accepted=case != 'rejected'))
            if case == 'moved':
                f.table = ev.NpcTable.load(DATA / 'npcs/137.json')
            if case == 'stale':
                f.mirror.active[Q]['seq'] = 255
        assert not answer(f, 1, int(case != 'decline')) and not f.open, case

    with patch.dict(os.environ, OF_QUEST_TRIAL='66348', OF_QUEST_EOBJ='1', OF_QUEST_EVENT_ENEMIES='1',
                    OF_QUEST_REPORT_TRADE='1', OF_QUEST_ALLOW_HANDOVER='1', OF_QUEST_VARS='1'):
        check_followup()
    print('PASS 66347 contest gate, placements, precheck, refusal, stale state, return and 66348 offer')


def check_followup():
    f = flow()
    assert f.plans.get(66348) and not ev._available(f.plans, f.mirror, 66348)
    interact(f, 0)
    offer, = answer(f, 0, 1)
    assert offer['op'] == 'accept' and not {'kind', 'won', 'questBattleId'}.intersection(offer)
    f.on_rules(dict(type='quest-result', op='accept', questId=Q, ctx=offer['ctx'], accepted=True, entry=entry(1), slot=0))
    assert f.mirror.active[Q]['seq'] == 1 and not f.open
    interact(f, 1)
    b, check, replies = prompt(f)
    assert qb.on_rules(b, dict(type='quest-result', op='battle-check', ctx=check['ctx'], questId=Q, accepted=True))
    assert len(replies) == 1
    enter, = answer(f, 1, 1)
    assert enter['op'] == 'battle-enter' and all(enter[k] == v for k, v in check.items() if k not in ('ctx', 'op'))
    assert not answer(f, 1, 1)
    invalid = f.on_rules(dict(type='quest-result', op='battle-enter', questId=Q, ctx=enter['ctx'],
                              accepted=True, entry=entry(255)))
    assert invalid.ignored_reply and f.mirror.active[Q]['seq'] == 1 and f.open
    f.on_rules(dict(type='quest-result', op='battle-enter', questId=Q, ctx=enter['ctx'], accepted=True))
    assert not f.open and f.mirror.active[Q]['seq'] == 1
    # Only a synthetic host return moves this front-end mirror to the report step.
    f.on_rules(dict(type='quest-result', ctx=0, op='battle-result', questId=Q, accepted=True, entry=entry(255), slot=0))
    f.table = ev.NpcTable.load(DATA / 'npcs/137.json')
    assert not ev._available(f.plans, f.mirror, 66348)
    interact(f, 255)
    report, = answer(f, 255, 1, 0)
    assert report['op'] == 'complete' and report['choice'] == -1
    assert not {'kind', 'won', 'questBattleId'}.intersection(report)
    f.on_rules(dict(type='quest-result', op='complete', questId=Q, ctx=report['ctx'], accepted=True,
                    cleared=True, completeFlag=True, slot=0))
    assert Q in f.mirror.completed and Q not in f.mirror.active and not f.open
    interact(f, 255, False)
    # Same character and receiver, with no extra journal grant.
    assert ev._available(f.plans, f.mirror, 66348)
    f.on_talk((1 << 32) | 4258355, 66348)
    accept, = f.on_scene_return(66348, 0, 0, [1, 0, 0]).rules
    assert (accept['questId'], accept['op'], accept['npc']) == (66348, 'accept', 1006266)


if __name__ == '__main__':
    with patch.dict(os.environ, ENABLED, clear=True), patch.object(qb, 'TIMERS', False):
        run()
