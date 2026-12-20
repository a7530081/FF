"""Council front replay, adapted from test_qb_prompt. Synthetic rule replies only."""
import struct
import sys
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_banquet import audit, menu, need
from verify_aftermath_scenes import bridge, entry, talk, obj, ret, require, answer, ops, qbp, bf, evf

QUESTS = (66540, 66541, 66057, 66058)


def prompts():
    for item in ([], [2000766]):
        b = bridge(156, active=[(66540, 2)], level=46)
        talk(b, obj(4302067), 66540)
        ret(b, 66540, 11, item)
        require(b, [11], [], True)
    for quest, zone, seq, site, scene, battle, actor in (
        (66540, 156, 2, 4302067, 12, 63, 2002329),
        (66541, 156, 10, 4265705, 44, 64, 1006560),
        (66057, 335, 5, 4305420, 35, 65, 2002376),
    ):
        for choice in (0, 1):
            b = bridge(zone, active=[(quest, seq)], level=46)
            talk(b, obj(site), quest)
            if battle == 63:
                ret(b, quest, 11, [2000771])
            expected = [11, 12] if battle == 63 else [scene]
            require(b, expected, [])
            trigger = struct.pack('<H2x5IQ', qbp.CMD, 0, 10, battle, 1, 0, 0)
            qbp.on_client_trigger(b, trigger)
            require(b, expected, ['battle-check'])
            msg = answer(b)
            field = 'npc' if battle == 64 else 'eobj'
            need((msg['questId'], msg['seq'], msg[field]) == (quest, seq, actor), msg)
            ret(b, quest, scene, [choice, 0, 0])
            require(b, expected, ['battle-check'] + ['battle-enter'] * choice)
            if choice:
                actual = ops(b)[-1]
                need(actual[field] == actor and actual['questBattleId'] == battle, actual)
                if battle != 64:
                    need(actual['instance'] == site, actual)
                if battle == 63:
                    need(actual['eventItem'] == 2000771, actual)


def workshop():
    for quest, scene, done in ((66541, 2, 66540), (66057, 3, 66541)):
        for choose in (0, 1):
            b = bridge(156, completed=[done], level=46)
            talk(b, obj(4264514), quest)
            ret(b, quest, scene, [choose, 0, 0])
            require(b, [scene], [])
            moves = [m for m in b.link.msgs if m['type'] == 'workshop-entry']
            need(moves == [dict(type='workshop-entry', questId=quest, scene=scene)] * choose, moves)
    for seq, pos in enumerate(((-169.747, 14.219, -610.08), (-227.004, 13.919, -669.496),
                               (-66.03, 3.734, -633.148)), 5):
        b = bridge(156, active=[(66541, seq)], level=46)
        bf.rgf.on_pos(b, pos, 0)
        need(not ops(b), 'checkpoint on foot')
        b.r_travel_result(dict(type='travel-result', ctx=0, op='mount', accepted=True,
                               mounted=14, seats=1, order=-1))
        bf.rgf.on_pos(b, pos, 1)
        bf.rgf.on_pos(b, pos, 2)
        need([m['levelRow'] for m in ops(b)] == [4322851 + seq], ops(b))
        answer(b, accepted=False, reason='outside-workshop-range')
        bf.rgf.on_pos(b, pos, 3)
        need(len(ops(b)) == 2, 'missing retry')
        answer(b, entry=entry(66541, seq + 1))
        bf.rgf.on_pos(b, pos, 4)
        need(len(ops(b)) == 2 and b.evmirror.active[66541]['seq'] == seq+1, 'checkpoint credit')


def council():
    for status in (0, 1):
        b = bridge(130, active=[(66057, 6)], level=46, keep_entry=True)
        require(b, [40], [])
        need(b.evflow.escape_arrival() is None, 'duplicate landing')
        ret(b, 66057, 40, [0, 0], status=status)
        require(b, [40], [] if status else ['room-arrival'])
    for done in ([], [66057]):
        b = bridge(130, completed=done, level=46)
        need(bool(evf._available(b.evflow.plans, b.evmirror, 66058)) == bool(done), done)
        if done:
            talk(b, obj(4264487), 66058)
            ret(b, 66058, 0, [1, 0, 0])
            answer(b, entry=entry(66058, 1))
            ret(b, 66058, 1, [0, 0])
            require(b, [0, 1], ['accept'], True)
    for cancel in (3, 4, 5, None):
        b = bridge(131, active=[(66058, 1)], level=46)
        talk(b, obj(2621121), 66058)
        for scene in (3, 4, 5):
            ret(b, 66058, scene, [0, 0], status=53 if scene == cancel else 0)
            if scene == cancel:
                break
        require(b, list(range(3, (cancel or 5)+1)), [] if cancel else ['talk'])
    for quest, zone, site, scene in ((66540, 156, 4321520, 20), (66541, 156, 4321520, 50),
                                     (66057, 130, 4264487, 41), (66058, 212, 4259225, 6)):
        for choice in (0, 1):
            b = bridge(zone, active=[(quest, 255)], level=46)
            talk(b, obj(site), quest)
            ret(b, quest, scene, [choice, 0, 0])
            require(b, [scene], ['complete'] * choice)


def run(env):
    with audit.options(env), patch.object(qbp, 'TIMERS', False):
        for done in ([66537], [69407], [66537, 69407]):
            b = bridge(156, completed=done, level=46)
            need(set(QUESTS) <= set(b.evflow.plans.quests), b.build_logs[-8:])
            need(bool(evf._available(b.evflow.plans, b.evmirror, 66540)) == (len(done) == 2), done)
        prompts()
        workshop()
        council()


if __name__ == '__main__':
    for city in audit.menu.CITIES:
        env = menu.resolve({menu.SELECTOR: city + '-council'})
        run(env)
        print(city, 'PASS council: dual prerequisites, 3 prompts, workshop, ride, landing, scenes, 4 reports')
