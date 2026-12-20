"""2.1 NPCs through the normal bridge, with a local in-memory link and synthetic quest replies."""
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import duty_test_kit as kit
import event_flow as flow
from test_archon_route import answer, bridge, entry, ops, ret, scenes, talk

ENV = dict(OF_DAWN='1', OF_CHASE='1', OF_QUEST_TRIAL='69410', OF_QUEST_RANGE='1',
           OF_QUEST_EVENT_ENEMIES='1', OF_SCENES_NEW='1', OF_QUEST_VARS='1',
           OF_QUEST_ALLOW_HANDOVER='1', OF_QUEST_EOBJ='1')
PRIOR = {69410:66711, 69411:69410, 69412:69411, 69413:69412, 66725:69413}
SITES = [
    (69410,   0, 212, 1006693, 4497337, 0, 1),
    (69410,   1, 212, 1007722, 4497327, 2, 2),
    (69410,   2, 137, 1006273, 4258385, 3, 3),
    (69410,   3, 137, 1006309, 4258213, 5, 3),
    (69410,   3, 137, 1006306, 4258196, 6, 3),
    (69410,   4, 137, 1006305, 4258062, 7, 5),
    (69410,   6, 137, 1007738, 4500963, 13, 255),
    (69410, 255, 137, 1007752, 4497680, 14, None),
    (69411,   0, 137, 1007739, 4497684, 0, 255),
    (69411, 255, 212, 1006693, 4497337, 4, None),
    (69412,   0, 212, 1006693, 4497337, 0, 1),
    (69412,   1, 212, 1006693, 4497337, 3, 255),
    (69412, 255, 156, 1006530, 4264514, 5, None),
    (69413,   0, 156, 1006530, 4264514, 0, 1),
    (69413,   1, 140, 1003785, 3985698, 2, 2),
    (69413,   2, 212, 1006693, 4497337, 4, 255),
    (69413, 255, 132, 1000168, 1141151, 6, None),
    (66725,   0, 132, 1000168, 1141151, 0, 1),
    (66725,   1, 205, 1003027, 3877984, 2, 255),
    (66725, 255, 133, 1000692, 1170796, 8, None),
]


def state(qid, seq, receipt=0, item=1):
    e = entry(seq, qid)
    if qid == 69410 and seq == 3:
        e['counters'] = dict(chaseMask=0)
    if qid == 69412 and seq == 255:
        e.update(reportTradeConfirmed=receipt)
        e['vars'][1] = item << 4
    return e


def make(qid, seq, zone, site, receipt=0, item=1, other=(), level=50):
    active = [state(qid, seq, receipt, item)] if seq else []
    b = bridge(zone, 0, level=level, completed=[PRIOR[qid]], other=active + list(other))
    npc = b.evflow.table.by_instance.get(site)
    if npc:
        b.pos = tuple(npc['position'])
    return b


def delivery(**kw):
    return make(69412, 255, 156, 4264514, **kw)


def check_npcs():
    for qid, seq, zone, npc, site, scene, nxt in SITES:
        b = make(qid, seq, zone, site, receipt=1006530 if (qid, seq) == (69412, 255) else 0)
        pos = b.pos
        b.pos = (pos[0], pos[1] + 6.02, pos[2])
        talk(b, site, qid=qid)
        assert not scenes(b) and not ops(b), (qid, seq, site, 'distant')
        b.pos = pos
        talk(b, site, target=npc, qid=qid)
        assert not scenes(b) and not ops(b), (qid, seq, site, 'base only')
        talk(b, site, qid=qid)
        assert scenes(b) == [scene] and not ops(b), (qid, seq, b.logs[-3:])
        args = [1] if not seq else [1, 2] if seq == 255 else []
        ret(b, scene, *args, qid=qid)
        req, = ops(b)
        action = {0:'accept', 255:'complete'}.get(seq, 'talk')
        expected = dict(type='quest-op', questId=qid, op=action, seq=seq, scene=scene,
                        npc=npc, instance=site, result=1, ctx=req['ctx'])
        if seq == 255:
            expected['choice'] = 2
        assert req == expected, (req, expected)
        if qid == 69410:
            continue  # test_chase covers masks, proof, range and the retry loop.
        ret(b, scene, *args, qid=qid)
        assert ops(b) == [req] and qid in b.evflow.open
        if nxt is None:
            answer(b, req, questId=qid, cleared=True, completeFlag=True)
            assert qid in b.evmirror.completed
        else:
            answer(b, req, questId=qid, entry=state(qid, nxt))
            assert b.evmirror.active[qid]['seq'] == nxt
            if not seq:
                for n in ([1, 2] if qid == 69412 else [1]):
                    assert scenes(b)[-1] == n, (req, b.logs[-2:])
                    ret(b, n, qid=qid)
        assert not b.evflow.open and ops(b) == [req], (qid, seq, b.logs[-4:])
    print('PASS 20 NPC stages, scene order, 3D distance, placement, command and reply')


def check_gates():
    for key in ENV:
        if key == 'OF_QUEST_EOBJ':
            continue
        with patch.dict(os.environ, {key: '0'}):
            b = make(69411, 0, 137, 4497684)
            assert not flow._available(b.evflow.plans, b.evmirror, 69411), key
            talk(b, 4497684, qid=69411)
            assert not scenes(b) and not ops(b), key
            b = delivery(receipt=1006530)
            talk(b, 4264514, qid=69412)
            ret(b, 5, 1, 0, qid=69412)
            assert not scenes(b) and not ops(b), key
    for qid, other, zone, site in ((69411, 66714, 137, 4497684), (69412, 66715, 212, 4497337),
                                   (69413, 66717, 156, 4264514)):
        b = make(qid, 0, zone, site, other=[entry(1, other)])
        talk(b, site, qid=qid)
        assert not scenes(b) and not ops(b), (qid, other)
    for bad in ('zone', 'zoning', 'missing', 'nan', 'stale', 'distance'):
        b = delivery()
        talk(b, 4264514, qid=69412)
        assert scenes(b) == [4]
        if bad == 'zone':
            b.a.territory = 140
        elif bad == 'zoning':
            b.zoning = True
        elif bad == 'missing':
            b.pos = None
        elif bad == 'nan':
            b.pos = (float('nan'),) * 3
        elif bad == 'stale':
            b.evmirror.active[69412]['seq'] = 1
        else:
            b.pos = (b.pos[0] + 4.3, b.pos[1] + 4.3, b.pos[2])
        ret(b, 4, 1, qid=69412)
        # During zoning the bridge suppresses all events before dispatch.
        assert not ops(b) and (bad == 'zoning' or not b.evflow.open), bad
    print('PASS disabled switches, legacy conflicts, missing position, stale stage, zone and range at return')


def submit():
    b = delivery()
    b.pos = (b.pos[0] + 6.0, b.pos[1], b.pos[2])
    talk(b, 4264514, qid=69412)
    assert scenes(b) == [4]
    ret(b, 5, 1, 2, qid=69412)
    assert not ops(b)
    ret(b, 4, 1, qid=69412)
    req, = ops(b)
    assert req == dict(type='quest-op', questId=69412, op='hand-over', seq=255, scene=4, result=1,
                       npc=1006530, instance=4264514, eventItem=2002997,
                       items=[dict(eventItemId=2002997, count=1)], raw=[1], ctx=req['ctx'])
    ret(b, 4, 1, qid=69412)
    ret(b, 5, 1, 0, qid=69412)
    talk(b, 4264514, qid=69412)
    assert ops(b) == [req] and scenes(b) == [4]
    return b, req


def check_receipt():
    for opts in (dict(item=0), dict(item=2), dict(receipt=1006693)):
        b = delivery(**opts)
        talk(b, 4264514, qid=69412)
        assert not ops(b) and not scenes(b)
    for values, status in (((), 0), ((0,), 0), ((1, 0), 0), ((1,), 53)):
        b = delivery()
        talk(b, 4264514, qid=69412)
        ret(b, 4, *values, status=status, qid=69412)
        assert not ops(b) and not b.evflow.open and scenes(b) == [4]
    b, req = submit()
    answer(b, req, questId=69412, accepted=False)
    assert not b.evflow.open and scenes(b) == [4]
    b, req = submit()
    confirmed = state(69412, 255, 1006530)
    b.pos = (0, 0, 0)
    answer(b, req, questId=69412, entry=confirmed)
    assert not b.evflow.open and scenes(b) == [4] and b.evmirror.active[69412]['reportTradeConfirmed'] == 1006530
    b, req = submit()
    for mismatch in (dict(ctx=req['ctx']+1), dict(questId=69411), dict(slot=1), dict(op='complete'), dict(accepted=1),
                     dict(entry=state(69412, 255)), dict(entry=state(69412, 255, 1006530, 0)),
                     dict(entry=dict(confirmed, slot=1)), dict(entry=dict(confirmed, seq=1)),
                     dict(entry=dict(confirmed, quest=69413)), dict(completeFlag=True)):
        answer(b, req, **dict(dict(questId=69412, entry=confirmed), **mismatch))
        assert scenes(b) == [4] and b.evmirror.active[69412]['reportTradeConfirmed'] == 0, mismatch
    answer(b, req, questId=69412, entry=confirmed)
    assert scenes(b) == [4, 5] and ops(b) == [req]
    ret(b, 5, 0, qid=69412)
    assert not b.evflow.open and ops(b) == [req]
    talk(b, 4264514, qid=69412)
    assert scenes(b) == [4, 5, 5] and ops(b) == [req]
    ret(b, 5, 1, 3, qid=69412)
    done = ops(b)[-1]
    assert (done['scene'], done['op'], done['choice']) == (5, 'complete', 3)
    answer(b, done, questId=69412, cleared=True, completeFlag=True)
    assert 69412 in b.evmirror.completed and not b.evflow.open
    for choice in (0, 1, 2, 3, 4383, 4384, 4387, 5824, 4, 4385, 2002997):
        b = delivery(receipt=1006530)
        talk(b, 4264514, qid=69412)
        assert scenes(b) == [5]
        ret(b, 5, 1, choice, qid=69412)
        assert [m['op'] for m in ops(b)] == ([] if choice in (4, 4385, 2002997) else ['complete']), choice
    print('PASS 69412 trade confirmation, cancellation, stale replies, exactly-once retry and relog reward choices')


def check_profiles(profiles):
    for city in ('uldah', 'gridania', 'limsa'):
        env = {profiles.SELECTOR:city + '-dawn'}
        env.update(profiles.resolve(env))
        with patch.dict(os.environ, {}, clear=True):
            kit.env(**env)
            b = make(69410, 0, 212, 4497337)
            talk(b, 4497337, qid=69410)
            assert scenes(b) == [0], (city, b.logs[-3:])
            b = delivery()
            talk(b, 4264514, qid=69412)
            ret(b, 4, 1, qid=69412)
            op, = ops(b)
            assert op['eventItem'] == 2002997 and scenes(b) == [4]
            answer(b, op, questId=69412, entry=state(69412, 255, 1006530))
            assert scenes(b) == [4, 5] and ops(b) == [op]
            b = make(66725, 1, 205, 3877984)
            talk(b, 3877984, qid=66725)
            assert scenes(b) == [2]
            ret(b, 2, qid=66725)
            op, = ops(b)
            assert (op['scene'], op['instance'], op['seq']) == (2, 3877984, 1)
    print('PASS three resolved Dawn profiles, chase offer, hand-over, receipt and 66725 cutscene')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with patch.dict(os.environ, {}, clear=True):
        kit.env(**ENV)
        check_npcs()
        check_gates()
        check_receipt()
        import content_profiles
        check_profiles(content_profiles)
