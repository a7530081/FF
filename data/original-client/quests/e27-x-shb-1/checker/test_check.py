"""Tests for the x-shb-1 checker. Usage: python -I -B -X utf8 test_check.py [repo root [lane folder]]   (plain asserts, exit 0 = all passed).
Every mutation works on a temporary copy of the lane folder; nothing in the repo is written."""
import copy
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[4]
LANE = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / 'data' / 'original-client' / 'quests' / 'e27-x-shb-1'
sys.path.insert(0, str(HERE))
import check as C  # noqa: E402

passed = 0


def ok(cond, msg):
    global passed
    assert cond, msg
    passed += 1


def mutate(fn, name='inventory.json', expect=None):
    """Copy the lane folder, apply fn(obj) to one json file, run the checker, require a problem containing `expect`."""
    tmp = Path(tempfile.mkdtemp(prefix='xshb1-'))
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
ok(len(reg['slice']['ids']) == 40 and reg['slice']['sizes'] == [40, 39, 39, 39] and reg['slice']['firstPosition'] == 1 and reg['slice']['lastPosition'] == 40, 'slice shape')
ok(reg['slice']['ids'][0] == 68815 and reg['slice']['ids'][-1] == 68854 and reg['slice']['nextSliceFirst'] == 68855, 'slice ends')
ok(reg['slice']['previousSliceLast'] is None and reg['slice']['enteredFrom'] == 68721, 'slice 1 enters from the previous expansion')
ok(reg['registered'] is False and reg['enabled'] is False and reg['live'] is False, 'inert flags')
ok(len(reg['quests']) + len(reg['notRegistered']) == 40, 'every quest is registered or has a blocker entry')
ok(all(n['blockers'] for n in reg['notRegistered']), 'every open quest has a blocker text')


def q(o, qid):
    return next(x for x in o['quests'] if x['id'] == qid)


mutate(lambda o: q(o, 68835).__setitem__('name', '下雨之時天空並不知曉x'), expect='name')
mutate(lambda o: q(o, 68835).__setitem__('level', 99), expect='level')
mutate(lambda o: q(o, 68836).__setitem__('previous', [68835]), expect='previous quests')
mutate(lambda o: q(o, 68835)['issuer'].__setitem__('name', 'x'), expect='issuer name')
mutate(lambda o: q(o, 68835)['steps'][0]['targets'][0].__setitem__('name', 'x'), expect='not equal to ENpcResident')
mutate(lambda o: q(o, 68835)['sceneMap'].__setitem__('complete', False), expect='sceneMap differs')
mutate(lambda o: q(o, 68835).__setitem__('unservedTerritories', [-1]), expect='unservedTerritories')
mutate(lambda o: q(o, 68819).__setitem__('closedCapabilities', ['not-real']), expect='closedCapabilities')
mutate(lambda o: q(o, 68819).__setitem__('blockerKinds', ['territory-not-served', 'scene-dispatch-open', 'scene-dispatch-inferred']), expect='mismatch')
mutate(lambda o: q(o, 68835).__setitem__('registrable', True), expect='registrable flag')
mutate(lambda o: q(o, 68836)['instanceContent'][0].__setitem__('name', 'x'), expect='ContentFinderCondition')
mutate(lambda o: q(o, 68848)['instanceContent'][0].__setitem__('bossName', '水妖'), expect='boss name must stay OPEN')
mutate(lambda o: q(o, 68836)['instanceContent'][0].__setitem__('dutyDataFile', True), expect='dutyDataFile')
mutate(lambda o: q(o, 68841)['questBattles'][0].__setitem__('questBattleId', 1), expect='link back')
mutate(lambda o: next(t for s in q(o, 68819)['steps'] for t in s['targets'] if t['kind'] == 'BNpcBase').__setitem__('name', 'x'), expect='enemy names stay OPEN')
mutate(lambda o: q(o, 68847).__setitem__('capabilities', ['cutscene', 'eobj-interact', 'hand-over']), expect='enemy-target step')
mutate(lambda o: o['slice'].__setitem__('ids', o['slice']['ids'][::-1]), expect='slice ids')
mutate(lambda o: o['quests'].pop(), expect='inventory quest ids')
mutate(lambda o: o.__setitem__('registered', True), name='register.json', expect='registered/enabled/live')
mutate(lambda o: o['quests'].append(68835), name='register.json', expect='listing in register.quests')
mutate(lambda o: o['notRegistered'].pop(), name='register.json', expect='notRegistered')
mutate(lambda o: o['servedCapabilities'].append('eobj-interact'), name='register.json', expect='servedCapabilities')
mutate(lambda o: o['territories'][0].__setitem__('placeName', 'x'), name='register.json', expect='placeName')
mutate(lambda o: next(t for t in o['territories'] if t['id'] == 819).__setitem__('npcData', not next(t for t in o['territories'] if t['id'] == 819)['npcData']), name='register.json', expect='npcData flag')
mutate(lambda o: o['slice'].__setitem__('sizes', [39, 39, 39, 40]), name='register.json', expect='slice sizes')
mutate(lambda o: o['slice'].__setitem__('previousSliceLast', 69602), name='register.json', expect='previousSliceLast')
mutate(lambda o: o['slice'].__setitem__('enteredFrom', 68815), name='register.json', expect='enteredFrom')
mutate(lambda o: o['slice'].__setitem__('branches', []), name='register.json', expect='branches')
mutate(lambda o: o['slice'].__setitem__('codexRouteOrderIdentical', False), name='register.json', expect='codexRouteOrderIdentical')
mutate(lambda o: o['draftsOnly'].remove(68817), name='register.json', expect='draftsOnly')
mutate(lambda o: o.__setitem__('enabled', True), name='68835.json', expect='registered=false enabled=false')
mutate(lambda o: o.__setitem__('name', 'x'), name='68837.json', expect='id/name')
mutate(lambda o: o.__setitem__('unservedTerritories', [-1]), name='68826.json', expect='unservedTerritories differ')
ok(reg['draftsOnly'] == [68817, 68826, 68828, 68833, 68835, 68837], 'the six capability-clean quests are drafts')
ok(not set(reg['draftsOnly']) & set(reg['quests']), 'drafts are not registered')
for n in reg['onlyTerritoryBlocked']:
    x = q(inv, n['id'])
    ok(x['sceneMap']['complete'] and x['sceneMap']['basis'] != 'inferred-order' and not x['closedCapabilities'], 'onlyTerritoryBlocked %d' % n['id'])
ok(reg['onlyTerritoryBlocked'] == [], 'no file-only gap after the map merge')
held = sorted(x['id'] for x in inv['quests'] if x['blockerKinds'] == ['live-verification-open'])
ok(held == [68835], 'formerly file-blocked quests still await live verification')
for qid in held:
    x = q(inv, qid)
    ok(not x['registrable'] and not x['unservedTerritories'] and not x['closedCapabilities']
       and x['sceneMap']['complete'] and x['sceneMap']['basis'] != 'inferred-order', 'held despite file coverage')
qb = next(x for x in inv['quests'] if 'quest-battle' in x['capabilities'])
mutate(lambda o: q(o, qb['id'])['blockerKinds'].remove('quest-battle'), expect='independent quest-battle blocker')
print('x-shb-1 tests: %d checks passed' % passed)
