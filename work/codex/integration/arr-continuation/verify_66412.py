"""66412 offline EventFlow replay. Rules replies are synthetic, not host victory evidence."""
from itertools import permutations
import os
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'original-client-run'))
from test_sastasha_quest import entry, ev, flow, scenes
import quest_vars

Q = 66412
DRIVER = 4265609
TRIPS = {
    2: ((4313439, 4313440, 4313441, 4313442), (11, 13, 15, 17), 27, [(2000685, 4)]),
    4: ((4313448, 4313436, 4313450, 4313453), (36, 38, 48, 50), 52, [(2001067, 3), (2000686, 1)]),
}
FLAGS = dict(OF_QUEST_TRIAL=str(Q), OF_QUEST_VARS='1', OF_QUEST_ALLOW_HANDOVER='1',
             OF_SCENES_NEW='1', OF_QUEST_VARS_SEED='1')


def talk(front, site):
    step = front.on_talk((1 << 32) | site, Q)
    assert not step.rules, step.notes
    return scenes(step)


def reply(front, op, seq, counts, reason=None):
    state = entry(seq, Q)
    state.update(vars=list(ev.quest_vars(counts)), counters=counts.copy())
    step = front.on_rules(dict(type='quest-result', ctx=op['ctx'], questId=Q, op=op['op'],
                               accepted=reason is None, reason=reason, entry=state,
                               cleared=False, updated=[]))
    assert not step.rules, step.notes
    assert front.mirror.active[Q]['seq'] == seq
    assert list(front.mirror.active[Q]['vars']) == state['vars']
    return scenes(step)


def pickup(front, site, scene, npc, seq):
    assert talk(front, site) == [scene]
    op, = front.on_scene_return(Q, scene, 0, [0, 0]).rules
    assert (op['op'], op['questId'], op['seq'], op['npc']) == ('talk', Q, seq, npc)
    return op


def trip(front, seq, order):
    sites, heads, trade, items = TRIPS[seq]
    targets = {t['levelRow']: t['enpcBaseId'] for t in front.plans.step(Q, seq)['targetEnpc']}
    assert set(targets) == set(sites) and len(set(targets.values())) == 4
    row = quest_vars.seq_row(Q, seq)
    counts = {}
    for number, i in enumerate(order, 1):
        # No driver handover at 0, 1, 2 or 3 distinct pickups.
        assert not talk(front, DRIVER) and not front.open
        assert not talk(front, TRIPS[6-seq][0][i]) and not front.open
        site, scene = sites[i], heads[i]
        npc = targets[site]
        assert talk(front, site) == [scene]
        assert not front.on_scene_return(Q, scene, 0x32, [0, 0]).rules and not front.open
        op = pickup(front, site, scene, npc, seq)
        if number == 4:
            counts = {'UI8BH': 4} if seq == 2 else {'UI8BH': 1, 'UI8BL': 3}
            assert not reply(front, op, seq+1, counts) and not front.open
            assert not talk(front, site) and not front.open
            break
        if seq == 2:
            counts.update(UI8AL=number, UI8BH=number)
        else:
            counts['UI8AH'] = number
            counts[quest_vars.target_of(row, npc)['var']] = 1
            key = 'UI8CL' if npc == 1006344 else 'UI8DH'
            counts[key] = counts.get(key, 0) + 1
        assert not reply(front, op, seq, counts) and not front.open
        if seq == 2:
            # Aggregate count only. Exercise the front's handling of the rejection
            # from ClientQuests.cs rather than pretending it can identify duplicates.
            duplicate = pickup(front, site, scene, npc, seq)
            assert not reply(front, duplicate, seq, counts, 'already-credited') and not front.open
        else:
            assert not talk(front, site) and not front.open

    assert talk(front, DRIVER) == [trade]
    assert not front.on_scene_return(Q, trade, 0, [0, 0, 0]).rules and not front.open
    assert talk(front, DRIVER) == [trade]
    op, = front.on_scene_return(Q, trade, 0, [1, 0, 0]).rules
    assert (op['op'], op['seq'], op['npc']) == ('hand-over', seq+1, 1006362)
    assert [(it['eventItemId'], it['count']) for it in op['items']] == items
    assert reply(front, op, 4 if seq == 2 else 255, {}) == [trade+1]
    assert not front.on_scene_return(Q, trade+1, 0, [0, 0]).rules and not front.open
    assert not talk(front, DRIVER) and not front.open


def main():
    if not __debug__:
        raise RuntimeError('Run without -O to keep assertions enabled')
    with patch.dict(os.environ, FLAGS, clear=True):
        front = flow(140, 2, done=(69403,), level=35, quest=Q)
        for order in permutations(range(4)):
            front.mirror.apply_entry(entry(2, Q))
            trip(front, 2, order)
            trip(front, 4, order[::-1])
    print('PASS 66412 front only: 24 orders per trip, 192 pickups, 48 handovers, '
          'partial loads, wrong trips, cancellations, duplicate handling; synthetic rules replies')


if __name__ == '__main__':
    main()
