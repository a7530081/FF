"""E25-A offline checks of duty_sastasha.py (the Sastasha director state machine). Engineering only."""
import json
import os
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import duty_sastasha as ds  # noqa: E402

ok = fail = 0


def check(name, cond, detail=''):
    global ok, fail
    if cond:
        ok += 1
    else:
        fail += 1
        print('FAIL', name, detail)


doc = ds.load(4)
check('director-4.json loads', doc is not None)
with open(os.path.join(ds.DATA, 'cfc-4.json'), encoding='utf-8') as f:
    objects = json.load(f)['eventObjects']
with open(os.path.join(ds.DATA, 'eobj-gimmicks.json'), encoding='utf-8') as f:
    gimmicks = json.load(f)['eobjs']
check('entry lock binding', [(o['instanceId'], o['boundInstanceId']) for o in objects
                             if o['eobjBase'] == 2000182] == [(4096707, 4096706)])
with patch.dict(os.environ, {'OF_DUTY_SASTASHA_GATE': '1'}):
    for foreign in (dict(doc, cfc=5), dict(doc, territory=999)):
        other = ds.Sastasha(foreign)
        other.setup()
        check('gate scoped to CFC4/1036', other.entry_skips() == set(doc['skipAtEntry']) and not other.commence())
    for color, memo in doc['memo'].items():
        gate = ds.Sastasha(doc, color=color)
        check('no release before setup', gate.commence() == [])
        skips = gate.entry_skips()
        active = [o['eobjBase'] for o in objects if o['eobjBase'] not in skips
                  and int(gimmicks.get(str(o['eobjBase']), {}).get('popType') or 1) == 1]
        check('gate present with room for both keys', active.count(2000182) == 1 and len(active) + 2 <= 32, active)
        check('only chosen memo present', set(active).intersection(doc['memo'].values()) == {memo})
        check('gate visible at setup', ('hide', 2000182) not in gate.setup())
        check('release only entrance', gate.commence() == [('hide', 2000182)])
        check('no duplicate release or objective change', not gate.commence() and gate.objective_row() == 2500)
with patch.dict(os.environ, {'OF_DUTY_SASTASHA_GATE': '0'}):
    baseline = ds.Sastasha(doc)
    baseline.setup()
    check('default skip list unchanged', baseline.entry_skips() == set(doc['skipAtEntry']) and not baseline.commence())
with patch.dict(os.environ, {'OF_DUTY_SASTASHA_GATE': '0'}):
    m = ds.Sastasha(doc, color='red')
a = m.setup()
check('setup hides four walls', sum(1 for x in a if x[0] == 'hide' and x[1] in (2001504, 2001506, 2001539, 2001508)) == 4, a)
check('setup hides wrong memos only', ('hide', 2000212) in a and ('hide', 2001549) in a and ('hide', 2001548) not in a, a)
check('setup hides switch', ('hide', 2000216) in a)
check('objective row 2500 at start', m.objective_row() == 2500)
check('next step: red coral', m.next_step(set()) == ('gimmick', 2000214))

# wrong coral (blue): event action, poison, jelly 4217968
a = m.answer(2000213, 2, [12], True)
check('coral yes -> event action 24', a == [('event_action', 2000213, 24, 2.0)], a)
check('coral no -> finish', m.answer(2000213, 2, [12], False) == [('finish',)])
a = m.cast_done(2000213)
check('wrong coral log 2035 + poison 18 120 s + jelly', ('log', 2035, []) in a and ('afflict', 18, '中毒', 120) in a and ('release', [4217968]) in a, a)
check('wrong coral keeps var0', m.var0 == 0)
a = m.cast_done(2000214)
check('right coral: vars 1, log 2034, switch shown', ('vars', 1) in a and ('log', 2034, []) in a and ('show', 2000216) in a, a)
check('objective row 2501', m.objective_row() == 2501)
# switch first press spawns Chopper (type 4 Message, functional)
a = m.answer(2000216, 4, [2033], True)
check('switch 1st: Chopper released + finish', ('release', [4035011]) in a and ('finish',) in a and ('bgm', 37) in a, a)
a = m.answer(2000216, 4, [2033], True)
check('switch while Chopper alive: log 2033', a == [('log', 2033, []), ('finish',)], a)
a = m.mob('engaged', 4035011)
check('Chopper aggro: log 2012 [662,15] + seal timer', ('log', 2012, [662, 15]) in a and ('seal_later', 2001504, 15) in a, a)
a = m.seal_due(2001504)
check('seal: log 2013 + wall/line shown', ('log', 2013, [662]) in a and ('show', 2001504) in a and ('show', 2001505) in a, a)
a = m.mob('dead', 4035011)
check('Chopper down: unseal 2014 + shortcut 4033741', ('log', 2014, [662]) in a and ('hide', 2001504) in a and ('shortcut', 4033741, [74.6958, 29.6415, -50.0124]) in a, a)
check('seal after death ignored', m.seal_due(2001504) == [])
a = m.answer(2000216, 4, [2033], True)
check('switch 2nd: event action', a == [('event_action', 2000216, 24, 2.0)], a)
a = m.cast_done(2000216)
check('switch cast: vars 3, Madison #1 + adds', ('vars', 3) in a and ('release', [3988325]) in a and ('release', [3981887, 3981888]) in a and ('hide', 2000217) in a, a)
check('objective row 2502', m.objective_row() == 2502)
a = m.mob('dead', 3988325)
check('Madison #1 down: vars 7, gangway hidden, keyholder', ('vars', 7) in a and ('hide', 2000225) in a and ('release', [3981878]) in a, a)
a = m.answer(2000227, 3, [44, 2068], True)
check('cq door without key: log 2068', a == [('log', 2068, []), ('finish',)], a)
a = m.mob('dead', 3981878, pos=[1.0, 2.0, 3.0])
check('keyholder down: key 2000250 at the death position', ('spawn', 2000250, [1.0, 2.0, 3.0]) in a, a)
check('next: pick key', m.next_step(set()) == ('gimmick', 2000250))
m.cast_done(2000250)
a = m.cast_done(2000227)
check('cq door: reaver', ('release', [3282344]) in a and ('hide', 2000227) in a, a)
check('door accessor needs yes', m.answer(2000227, 3, [44, 2068], False) == [('finish',)])
a = m.mob('dead', 3282344, pos=[4.0, 5.0, 6.0])
check('reaver down: key 2000255', ('spawn', 2000255, [4.0, 5.0, 6.0]) in a, a)
a = m.cast_done(2000255)
check('wr key: vars 15 + Madison #2 + adds', ('vars', 15) in a and ('release', [4035056]) in a and ('release', [3978797, 3988324]) in a, a)
check('next: waverider gate', m.next_step(set()) == ('gimmick', 2000231))
m.cast_done(2000231)
check('next: kill Madison #2', m.next_step(set()) == ('kill', 4035056))
check('Madison #2 hp 60: nothing', m.mob('hp', 4035056, 60) == [])
a = m.mob('hp', 4035056, 49)
check('Madison #2 hp 49: log 2038 + 4 hounds', ('log', 2038, [1382, 1205]) in a and ('release', [3988322, 4087814, 4087815, 3988323]) in a, a)
check('hounds once', m.mob('hp', 4035056, 30) == [])
a = m.mob('dead', 4035056)
check('Madison #2 down: Denn + final shortcut 4165184', ('release', [3978771]) in a and a.index(('shortcut', 4165184, [-181.5683, 6.2353, 239.1622])) > a.index(('shortcut', 11432972, [-297.274, 5.5767, 271.2852])), a)
check('Denn range', m.in_denn_range([-301.0, 12.0, 281.0]) and not m.in_denn_range([-301.0, 12.0, 290.0]))
check('Denn cutscene once', m.enter_range(4069552) == [('cutscene', 175)] and m.enter_range(4069552) == [])
a = m.mob('dead', 3978771)
check('Denn down: cutscene 176 + shortcut 7372594', ('cutscene', 176) in a and ('shortcut', 7372594, [-301.1796, 5.5767, 288.233]) in a, a)
check('sequence done', m.next_step(set()) is None)
check('dead twice ignored', m.mob('dead', 3978771) == [])
g = ds.Sastasha(doc, color='green')
g.setup()
a = g.cast_done(2000213)
check('green colour: wrong blue spawns blue jelly', ('release', [4217968]) in a, a)
a = g.cast_done(2000214)
check('green colour: wrong red spawns red jelly', ('release', [4217967]) in a, a)
b = ds.Sastasha(doc, color='blue'); b.setup()
a = b.cast_done(2000215)
check('blue colour: wrong green spawns nothing (layout OPEN)', not any(x[0] == 'release' for x in a), a)
check('held list covers every release', all(x in doc['held'] for x in [4035011, 3988325, 4035056, 3978771, 3981878, 3282344] + doc['hounds'] + doc['madison1Adds'] + doc['madison2Adds']))
print('test_duty_sastasha: %d/%d passed' % (ok, ok + fail))
sys.exit(1 if fail else 0)
