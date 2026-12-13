"""Tests for the x-shb-4 checker. Usage: python -I -B -X utf8 test_check.py [repo root [lane folder]]   (plain asserts, exit 0 = all passed).
Every mutation works on a temporary copy of the lane folder; nothing in the repo is written."""
import copy
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[3]
LANE = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / 'data' / 'original-client' / 'quests' / 'e27-x-shb-4'
sys.path.insert(0, str(HERE))
import check as C  # noqa: E402

passed = 0


def ok(cond, msg):
    global passed
    assert cond, msg
    passed += 1


def mutate(fn, name='inventory.json', expect=None):
    """Copy the lane folder, apply fn(obj) to one json file, run the checker, require a problem containing `expect`."""
    tmp = Path(tempfile.mkdtemp(prefix='xshb4-'))
    try:
        d = tmp / 'lane'
        shutil.copytree(LANE, d)
        obj = json.load(open(d / name, encoding='utf-8'))
        fn(obj)
        json.dump(obj, open(d / name, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        problems, _ = C.check(ROOT, d)
        ok(any(expect in p for p in problems), 'expected a problem containing %r, got %s' % (expect, problems))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


problems, info = C.check(ROOT, LANE)
ok(problems == [], 'baseline must pass: %s' % problems)
reg = json.load(open(LANE / 'register.json', encoding='utf-8'))
inv = json.load(open(LANE / 'inventory.json', encoding='utf-8'))
ok(len(reg['slice']['ids']) == 39 and reg['slice']['sizes'] == [40, 39, 39, 39] and reg['slice']['firstPosition'] == 119 and reg['slice']['lastPosition'] == 157, 'slice shape')
ok(reg['slice']['ids'][0] == 69299 and reg['slice']['ids'][-1] == 69602, 'slice ends')
ok(reg['registered'] is False and reg['enabled'] is False and reg['live'] is False, 'inert flags')
ok(len(reg['quests']) + len(reg['notRegistered']) == 39, 'every quest is registered or has a blocker entry')
ok(all(n['blockers'] for n in reg['notRegistered']), 'every open quest has a blocker text')


def q(o, qid):
    return next(x for x in o['quests'] if x['id'] == qid)


mutate(lambda o: q(o, 69546).__setitem__('name', 'x'), expect='name')
mutate(lambda o: q(o, 69546).__setitem__('level', 99), expect='level')
mutate(lambda o: q(o, 69546).__setitem__('previous', [1]), expect='previous quests')
mutate(lambda o: q(o, 69546)['issuer'].__setitem__('name', 'x'), expect='issuer name')
mutate(lambda o: q(o, 69546)['sceneMap'].__setitem__('complete', False), expect='sceneMap differs')
mutate(lambda o: q(o, 69299).__setitem__('unservedTerritories', [-1]), expect='unservedTerritories')
mutate(lambda o: q(o, 69301).__setitem__('closedCapabilities', ['not-real']), expect='closedCapabilities')
mutate(lambda o: q(o, 69299).__setitem__('blockerKinds', ['territory-not-served', 'scene-dispatch-open', 'scene-dispatch-inferred']), expect='mismatch')
mutate(lambda o: q(o, 69299).__setitem__('registrable', True), expect='registrable flag')
mutate(lambda o: o['slice'].__setitem__('ids', o['slice']['ids'][::-1]), expect='slice ids')
mutate(lambda o: o['quests'].pop(), expect='inventory quest ids')
mutate(lambda o: o.__setitem__('registered', True), name='register.json', expect='registered/enabled/live')
mutate(lambda o: o['quests'].append(69299), name='register.json', expect='listing in register.quests')
mutate(lambda o: o['notRegistered'].pop(), name='register.json', expect='notRegistered')
mutate(lambda o: o['servedCapabilities'].append('eobj-interact'), name='register.json', expect='servedCapabilities')
mutate(lambda o: o['territories'][0].__setitem__('placeName', 'x'), name='register.json', expect='placeName')
mutate(lambda o: next(t for t in o['territories'] if t['id'] == 813).__setitem__('npcData', not next(t for t in o['territories'] if t['id'] == 813)['npcData']), name='register.json', expect='npcData flag')
mutate(lambda o: o['slice'].__setitem__('sizes', [39, 39, 39, 40]), name='register.json', expect='slice sizes')
ok(reg['quests'] == [69546, 69549, 69550] and reg['draftsOnly'] == reg['quests'], 'exactly three quests need only served capabilities')
for qid in reg['quests']:
    x = q(inv, qid)
    ok(x['sceneMap']['complete'] and x['sceneMap']['basis'] != 'inferred-order' and not x['closedCapabilities'] and not x['unservedTerritories'], 'registrable %d' % qid)
    d = json.load(open(LANE / ('%d.json' % qid), encoding='utf-8'))
    ok(d['registered'] is False and d['enabled'] is False and d['questId'] == qid, 'draft flags %d' % qid)
mutate(lambda o: o.__setitem__('enabled', True), name='69546.json', expect='draft 69546')
ok(all(n['id'] not in reg['quests'] for n in reg['notRegistered']), 'notRegistered disjoint from quests')
ok(reg['onlyTerritoryBlocked'] == [], 'no file-only gap after the map merge')
held = sorted(x['id'] for x in inv['quests'] if x['blockerKinds'] == ['live-verification-open'])
ok(held == [69310, 69552, 69594], 'formerly file-blocked quests still await live verification')
for qid in held:
    x = q(inv, qid)
    ok(not x['registrable'] and not x['unservedTerritories'] and not x['closedCapabilities']
       and x['sceneMap']['complete'] and x['sceneMap']['basis'] != 'inferred-order', 'held despite file coverage')
qb = next(x for x in inv['quests'] if 'quest-battle' in x['capabilities'])
mutate(lambda o: q(o, qb['id'])['blockerKinds'].remove('quest-battle'), expect='independent quest-battle blocker')
print('x-shb-4 tests: %d checks passed' % passed)
