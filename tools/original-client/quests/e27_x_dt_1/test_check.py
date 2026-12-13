"""Tests for the x-dt-1 checker. Usage: python -I -B -X utf8 test_check.py [repo root [lane folder]]   (plain asserts, exit 0 = all passed).
Every mutation works on a temporary copy of the lane folder; nothing in the repo is written."""
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[4]
LANE = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / 'data' / 'original-client' / 'quests' / 'e27-x-dt-1'
sys.path.insert(0, str(HERE))
import check as C  # noqa: E402

passed = 0


def ok(cond, msg):
    global passed
    assert cond, msg
    passed += 1


def mutate(fn, name='inventory.json', expect=None):
    """Copy the lane folder, apply fn(obj) to one json file, run the checker, require a problem containing `expect`."""
    tmp = Path(tempfile.mkdtemp(prefix='xdt1-'))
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


# All mutations run against one fixed source tree. Cache that audit only, never the mutated files.
from functools import lru_cache
C.audit_sources = lru_cache(maxsize=1)(C.audit_sources)
problems, info = C.check(ROOT, LANE)
ok(problems == [], 'baseline must pass: %s' % problems)
reg = json.load(open(LANE / 'register.json', encoding='utf-8'))
inv = json.load(open(LANE / 'inventory.json', encoding='utf-8'))
ok(len(reg['slice']['ids']) == 42 and reg['slice']['sizes'] == [42, 42, 41] and reg['slice']['firstPosition'] == 1 and reg['slice']['lastPosition'] == 42, 'slice shape')
ok(reg['slice']['ids'][0] == 70396 and reg['slice']['ids'][-1] == 70437 and reg['slice']['nextSliceFirst'] == 70438, 'slice ends')
ok(reg['slice']['outsidePrevious'] == [70289], 'only outside previous quest is 70289')
ok(reg['registered'] is False and reg['enabled'] is False and reg['live'] is False, 'inert flags')
ok(len(reg['quests']) + len(reg['notRegistered']) == 42, 'every quest is registered or has a blocker entry')
ok(all(n['blockers'] for n in reg['notRegistered']), 'every open quest has a blocker text')
ok(reg['quests'] == [], 'nothing registered while no slice territory has default NPC visibility')
ok(all(not t['npcData'] for t in reg['territories']), 'no slice territory has default NPC visibility')


def q(o, qid):
    return next(x for x in o['quests'] if x['id'] == qid)


mutate(lambda o: q(o, 70406).__setitem__('name', '了解哈努族x'), expect='name')
mutate(lambda o: q(o, 70406).__setitem__('level', 99), expect='level')
mutate(lambda o: q(o, 70414).__setitem__('previous', [70406]), expect='previous quests')
mutate(lambda o: q(o, 70406)['issuer'].__setitem__('name', 'x'), expect='issuer name')
mutate(lambda o: q(o, 70406)['steps'][0]['targets'][0].__setitem__('name', 'x'), expect='not equal to ENpcResident')
mutate(lambda o: q(o, 70406)['sceneMap'].__setitem__('complete', True), expect='sceneMap differs')
mutate(lambda o: q(o, 70396).__setitem__('unservedTerritories', []), expect='unservedTerritories')
mutate(lambda o: q(o, 70396).__setitem__('closedCapabilities', ['unknown']), expect='closedCapabilities')
mutate(lambda o: q(o, 70396).__setitem__('blockerKinds', ['scene-dispatch-open']), expect='mismatch')
mutate(lambda o: q(o, 70424).__setitem__('registrable', True), expect='registrable flag')
mutate(lambda o: q(o, 70415)['instanceContent'][0].__setitem__('servedAtHead', True), expect='marked served')
mutate(lambda o: q(o, 70419).__setitem__('capabilities', ['cutscene', 'eobj-interact']), expect='not reflected in capabilities')
mutate(lambda o: o['slice'].__setitem__('ids', o['slice']['ids'][::-1]), expect='slice ids')
mutate(lambda o: o['quests'].pop(), expect='inventory quest ids')
mutate(lambda o: o.__setitem__('registered', True), name='register.json', expect='registered/enabled/live')
mutate(lambda o: o['quests'].append(70424), name='register.json', expect='listing in register.quests')
mutate(lambda o: o['notRegistered'].pop(), name='register.json', expect='notRegistered')
mutate(lambda o: o['servedCapabilities'].append('eobj-interact'), name='register.json', expect='servedCapabilities')
mutate(lambda o: o['territories'][0].__setitem__('placeName', 'x'), name='register.json', expect='placeName')
mutate(lambda o: next(t for t in o['territories'] if t['id'] == 1185).__setitem__('npcData', True), name='register.json', expect='npcData flag')
mutate(lambda o: o['slice'].__setitem__('sizes', [41, 42, 42]), name='register.json', expect='slice sizes')
mutate(lambda o: o['slice'].__setitem__('outsidePrevious', []), name='register.json', expect='outsidePrevious')
mutate(lambda o: o['slice'].__setitem__('nextSliceFirst', 70437), name='register.json', expect='nextSliceFirst')
mutate(lambda o: o['draftsOnly'].append(70396), name='register.json', expect='draftsOnly')
mutate(lambda o: o.__setitem__('enabled', True), name='70424.json', expect='registered=false enabled=false')
mutate(lambda o: o.__setitem__('name', 'x'), name='70431.json', expect='id/name')
mutate(lambda o: o['e27'].__setitem__('blockerKinds', []), name='70409.json', expect='blockerKinds differ')
mutate(lambda o: o['steps'].pop(), name='70435.json', expect='steps differ')
ok(sorted(reg['draftsOnly']) == [70406, 70409, 70413, 70416, 70418, 70424, 70425, 70431, 70432, 70435], 'the ten served-capability quests are drafts')
ok(not set(reg['draftsOnly']) & set(reg['quests']), 'drafts are not registered')
for qid in reg['draftsOnly']:
    ok('territory-not-served' in q(inv, qid)['blockerKinds'], 'draft %d still records the territory blocker' % qid)
# every quest that only waits for territories must be complete and non-inferred in the scene map (that is why it is listed)
for n in reg['onlyTerritoryBlocked']:
    x = q(inv, n['id'])
    ok(x['sceneMap']['complete'] and x['sceneMap']['basis'] != 'inferred-order' and not x['closedCapabilities'], 'onlyTerritoryBlocked %d' % n['id'])
print('x-dt-1 tests: %d checks passed' % passed)
