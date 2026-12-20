"""Offline profile switch with one synthetic journal. Synthetic host replies and zone changes only."""
import os
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import content_profiles as cp
import duty_finder as df
import duty_test_kit as kit
import event_flow as ev
from test_sastasha_quest import DATA, entry, flow, scenes
from test_tamtara_handoff import request, report

PASSES = {'uldah': 66064, 'gridania': 66043, 'limsa': 66082}
CAMP = 3967311


def profiles(city):
    source, target = city + '-copperbell-check', city + '-camp'
    first = cp.resolve({cp.SELECTOR: source})
    second = cp.resolve({cp.SELECTOR: target})
    assert first['OF_DUTY_WIRE'] == 'spawnid,acs-late,finder,finder-929,finder-only-3'
    assert first['OF_CITY_FLIGHT'] == first['OF_CITY_FLIGHT_CONFIRM'] == '1'
    assert second['OF_DUTY_WIRE'] == 'spawnid,acs-late'
    assert not {'OF_CITY_FLIGHT', 'OF_CITY_FLIGHT_CONFIRM'} & second.keys()
    assert first['OF_QB44'] == second['OF_QB44'] == '1'
    assert second['OF_QUEST_TRIAL'] == first['OF_QUEST_TRIAL'] + ',66154,66156,66157,66158,66110'
    for key in ('OF_CITY_FLIGHT', 'OF_CITY_FLIGHT_CONFIRM', 'OF_DUTY_WIRE', 'OF_QUEST_TRIAL'):
        try:
            cp.resolve({cp.SELECTOR: target, key: first[key]})
        except ValueError:
            continue
        raise AssertionError((target, 'accepted stale option', key))
    return first, second


def visit(f, zone):
    assert not f.open
    f.table = ev.NpcTable.load(DATA / f'npcs/{zone}.json')


def play(f, q, site):
    step = f.on_talk((1 << 32) | site, q)
    assert not step.rules, (q, site, step.rules)
    return scenes(step)


def finish(f, q, scene):
    step = f.on_scene_return(q, scene, 0, [0, 0])
    assert not step.rules and not scenes(step) and not f.open


def snapshot(f):
    assert not f.open
    m = f.mirror
    return dict(level=m.level, completed=sorted(m.completed),
                active=[dict(row, quest=q, vars=list(row['vars'])) for q, row in m.active.items()])


def reopen(zone, journal):
    f = flow(zone, done=(), level=1)
    f.mirror.apply_sync(journal)
    assert snapshot(f) == journal
    return f


def reject_old_events(f):
    before = snapshot(f)
    b = kit.bridge(130)
    b.evflow, b.evmirror = f, f.mirror
    tokens = set(os.environ['OF_DUTY_WIRE'].split(','))
    with b.lock:
        assert not df.register_guide(b, 3, tokens)
        late = dict(type='duty-result', ctx=df.FINDER_CTX, op='register', accepted=True,
                    action='ready', cfc=3, territory=1038)
        assert not df.on_result(b, late, tokens)
    assert not df.on_client(b, 929, bytes(8), tokens)
    assert df.state(b) == df.IDLE and not b.link.msgs
    assert not play(f, 131102, 4077455)
    assert not f.on_scene_return(131102, 0, 0, [1]).rules
    assert not f.on_scene_return(66196, 10, 0, [1, 0, 0]).rules
    assert snapshot(f) == before


def complete(f):
    # The QB44 prompt alone cannot issue a victory or unlock the following quest.
    assert not play(f, 66196, 3146810) and not play(f, 66045, 3146810)
    assert play(f, 66196, 4088929) == [10]
    finish(f, 66196, 10)
    assert f.mirror.active[66196]['seq'] == 4
    f.on_rules(dict(type='quest-update', entry=entry(255, 66196)))  # Synthetic QB44 victory
    assert not play(f, 66045, 3146810)
    report(f, 66196, 3146810, 13)  # Denied first, then accepted
    assert scenes(f.on_rules(request(f, 66045, 3146810, 0, 'accept', 1))) == [1]
    finish(f, 66045, 1)
    visit(f, 140)
    f.on_rules(request(f, 66045, 4106017, 2, 'talk', 255))
    visit(f, 212)
    assert not play(f, 66046, 4125415)
    assert play(f, 66045, 4147225) == [3]
    assert not f.on_scene_return(66045, 3, 0, [1, 99999, 0, 0]).rules and not f.open
    assert f.mirror.active[66045]['seq'] == 255
    assert play(f, 66045, 4147225) == [3]
    op, = f.on_scene_return(66045, 3, 0, [1, 0, 0, 0]).rules
    assert (op['op'], op['questId'], op['npc'], op['choice']) == ('complete', 66045, 1005012, 0)
    result = dict(type='quest-result', ctx=op['ctx'], questId=66045, op='complete',
                  accepted=True, slot=0, entry=None, updated=[], cleared=True, completeFlag=True)
    assert scenes(f.on_rules(result)) == [4]
    finish(f, 66045, 4)
    f.on_rules(request(f, 66046, 4125415, 0, 'accept', 1))
    assert play(f, 66046, 4170096) == [2]
    finish(f, 66046, 2)
    assert f.mirror.active[66046]['seq'] == 1
    f.on_rules(request(f, 66046, 4148852, 1, 'talk', 255))
    visit(f, 145)
    assert not play(f, 66154, CAMP)
    report(f, 66046, CAMP, 3)


def run(city):
    source, target = profiles(city)
    prior = {PASSES[city], 66213, 66214}
    with patch.dict(os.environ, source, clear=True):
        f = flow(130, 3, prior, 17, 66196)
        assert play(f, 131102, 4077455) == [0]
        assert not f.on_scene_return(131102, 0, 0, [0]).rules and not f.open
        assert not play(f, 66196, 3146810)
        f.on_rules(dict(type='quest-update', accepted=False, entry=entry(4, 66196)))
        assert f.mirror.active[66196]['seq'] == 3 and f.mirror.completed == prior
        f.on_rules(dict(type='quest-update', entry=entry(4, 66196)))  # Synthetic CFC 3 award
        assert f.mirror.active[66196]['seq'] == 4 and f.mirror.completed == prior
        at_prompt = snapshot(f)
        complete(f)
        assert not f.plans.get(66154) and not play(f, 66154, CAMP)
        at_camp = snapshot(f)
        assert not f.mirror.active and f.mirror.completed == prior | {66196, 66045, 66046}

    with patch.dict(os.environ, target, clear=True):
        # A fresh front at either checkpoint must converge on the same journal.
        f = reopen(130, at_prompt)
        reject_old_events(f)
        complete(f)
        assert snapshot(f) == at_camp
        f = reopen(145, at_camp)
        assert not play(f, 66154, CAMP + 1)
        assert play(f, 66154, CAMP) == [0]
        assert not f.on_scene_return(66154, 0, 0, [0, 0, 0]).rules
        assert snapshot(f) == at_camp
        assert scenes(f.on_rules(request(f, 66154, CAMP, 0, 'accept', 1))) == [1]
        finish(f, 66154, 1)
        assert list(f.mirror.active) == [66154] and f.mirror.active[66154]['seq'] == 1
        assert sorted(f.mirror.completed) == at_camp['completed']
    print('PASS', city, 'Copperbell -> camp, restart at QB44 or 66046, 66154 accepted, stale finder/desk rejected')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required for this regression')
    for city in PASSES:
        run(city)
