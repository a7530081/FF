"""Tests for the x-sb-4 checker. Usage: python -I -B -X utf8 test_check.py [repo root [lane folder]]   (plain asserts, exit 0 = all passed).
Every mutation works on a temporary copy of the lane folder; nothing in the repo is written."""
import copy
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[3]
LANE = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / 'data' / 'original-client' / 'quests' / 'e27-x-sb-4'
sys.path.insert(0, str(HERE))
import check as C  # noqa: E402

passed = 0


def ok(cond, msg):
    global passed
    assert cond, msg
    passed += 1


def mutate(fn, name='inventory.json', expect=None):
    """Copy the lane folder, apply fn(obj) to one json file, run the checker, require a problem containing `expect`."""
    tmp = Path(tempfile.mkdtemp(prefix='xsb4-'))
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
ok(len(reg['slice']['ids']) == 40 and reg['slice']['sizes'] == [41, 41, 40, 40] and reg['slice']['firstPosition'] == 123 and reg['slice']['lastPosition'] == 162, 'slice shape')
ok(reg['slice']['ids'][0] == 68498 and reg['slice']['ids'][-1] == 68721, 'slice ends')
ok(reg['registered'] is False and reg['enabled'] is False and reg['live'] is False, 'inert flags')
ok(len(reg['quests']) + len(reg['notRegistered']) == 40, 'every quest is registered or has a blocker entry')
ok(all(n['blockers'] for n in reg['notRegistered']), 'every open quest has a blocker text')


def q(o, qid):
    return next(x for x in o['quests'] if x['id'] == qid)


mutate(lambda o: q(o, 68501).__setitem__('name', 'x'), expect='name')
mutate(lambda o: q(o, 68501).__setitem__('level', 99), expect='level')
mutate(lambda o: q(o, 68501).__setitem__('previous', [1]), expect='previous quests')
mutate(lambda o: q(o, 68501)['issuer'].__setitem__('name', 'x'), expect='issuer name')
mutate(lambda o: q(o, 68501)['steps'][0]['targets'][0].__setitem__('name', 'x'), expect='not equal to ENpcResident')
mutate(lambda o: q(o, 68501)['sceneMap'].__setitem__('complete', False), expect='sceneMap differs')
mutate(lambda o: q(o, 68498).__setitem__('unservedTerritories', []), expect='unservedTerritories')
mutate(lambda o: q(o, 68498).__setitem__('closedCapabilities', []), expect='closedCapabilities')
mutate(lambda o: q(o, 68498).__setitem__('blockerKinds', ['scene-dispatch-open']), expect='mismatch')
mutate(lambda o: q(o, 68501).__setitem__('registrable', True), expect='registrable flag')
mutate(lambda o: o['slice'].__setitem__('ids', o['slice']['ids'][::-1]), expect='slice ids')
mutate(lambda o: o['quests'].pop(), expect='inventory quest ids')
mutate(lambda o: o.__setitem__('registered', True), name='register.json', expect='registered/enabled/live')
mutate(lambda o: o['quests'].append(68501), name='register.json', expect='listing in register.quests')
mutate(lambda o: o['notRegistered'].pop(), name='register.json', expect='notRegistered')
mutate(lambda o: o['servedCapabilities'].append('eobj-interact'), name='register.json', expect='servedCapabilities')
mutate(lambda o: o['territories'][0].__setitem__('placeName', 'x'), name='register.json', expect='placeName')
mutate(lambda o: next(t for t in o['territories'] if t['id'] == 621).__setitem__('npcData', True), name='register.json', expect='npcData flag')
mutate(lambda o: o['slice'].__setitem__('sizes', [40, 40, 41, 41]), name='register.json', expect='slice sizes')
mutate(lambda o: o.__setitem__('enabled', True), name='68503.json', expect='registered=false enabled=false')
mutate(lambda o: o.__setitem__('name', 'x'), name='68504.json', expect='id/name')
ok(all(x in reg['draftsOnly'] for x in (68501, 68503, 68504)) and len(reg['draftsOnly']) == 17, 'the 17 served-capability quests are drafts')
ok(not set(reg['draftsOnly']) & set(reg['quests']), 'drafts are not registered')
# every quest that only waits for territories must be complete and non-inferred in the scene map (that is why it is listed)
for n in reg['onlyTerritoryBlocked']:
    x = q(inv, n['id'])
    ok(x['sceneMap']['complete'] and x['sceneMap']['basis'] != 'inferred-order' and not x['closedCapabilities'], 'onlyTerritoryBlocked %d' % n['id'])
print('x-sb-4 tests: %d checks passed' % passed)
