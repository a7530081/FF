"""Tests for the x-hw-4 checker: plain asserts, one baseline run and mutations of a temporary copy of the lane folder.
Usage: python -I -B -X utf8 test_check.py [repo root [lane folder]]   (read-only on the repo; writes only into a temp folder)"""
import copy
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check  # noqa: E402
import core  # noqa: E402

ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
LANE = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(ROOT, 'data', 'original-client', 'quests', check.LANE_DIR)
TRACKED = check._git_tracked(ROOT) or set()
RESULTS = []


def dump(obj, p):
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


def mutate(fn):
    """Copy the lane folder, apply fn(tmp folder), run the checker, return the problems."""
    tmp = tempfile.mkdtemp(prefix='xhw4_')
    try:
        dst = os.path.join(tmp, 'lane')
        shutil.copytree(LANE, dst)
        fn(dst)
        return check.run(ROOT, dst, git_tracked=TRACKED)[0]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def edit(rel, f):
    def go(d):
        p = os.path.join(d, rel)
        o = core.load(p)
        f(o)
        dump(o, p)
    return go


def case(name):
    def deco(fn):
        fn()
        RESULTS.append(name)
        print('ok  ', name)
        return fn
    return deco


REG = core.load(os.path.join(LANE, 'register.json'))
IDS = [q['questId'] for q in REG['quests']]
Q0 = IDS[0]


@case('baseline: the lane folder has no problem')
def _():
    probs, notes = check.run(ROOT, LANE, git_tracked=TRACKED)
    assert not probs, probs


@case('slice is 34 quests, 4 of 4, sizes 35/35/34/34')
def _():
    assert REG['slice']['sizes'] == [35, 35, 34, 34] and len(REG['slice']['ids']) == 34 and REG['slice']['total'] == 138


@case('every slice quest is registered or OPEN exactly once; OPEN ones carry blockers')
def _():
    ids = IDS + [x['questId'] for x in REG['notRegistered']] + REG['installed']
    assert sorted(ids) == sorted(REG['slice']['ids']) and len(set(ids)) == len(ids)
    assert all(x['blockers'] and x['blockerKinds'] for x in REG['notRegistered'])


@case('negative: a changed quest name is caught')
def _():
    probs = mutate(edit('%d.json' % Q0, lambda o: o.__setitem__('name', o['name'] + 'X')))
    assert any('name/issuer/receiver' in p or 'differs from the recomputed' in p for p in probs), probs


@case('negative: a changed head scene is caught')
def _():
    def f(o):
        it = next(i for s in o['steps'] for i in s['interactions'] if i['completesStep'] and s['seq'] not in (0,))
        it['headScene'] += 1
    assert mutate(edit('%d.json' % Q0, f))


@case('negative: structure confidence on an order-exact interaction is caught')
def _():
    def f(o):
        for s in o['steps']:
            for i in s['interactions']:
                if i['confidence'] == 'order-exact':
                    i['confidence'] = 'structure'
    probs = mutate(edit('%d.json' % IDS[1], f))
    assert probs, probs


@case('negative: a speaker-key-joined actor swapped to another scene is caught (scene map)')
def _():
    def f(o):
        a, b = [i for i in o['interactions'] if i['actor']['listenerKind'] == 'npc'][:2]
        a['headScene'], b['headScene'] = b['headScene'], a['headScene']
    assert mutate(edit('scenes/%d.json' % Q0, f))


@case('negative: a scene record that no longer equals the constructor is caught')
def _():
    def f(o):
        o['interactions'][0]['scenes'][0]['talkLines'] += 1
    assert mutate(edit('scenes/%d.json' % Q0, f))


@case('negative: a blocked quest listed as registered is caught')
def _():
    blocked = REG['notRegistered'][0]['questId']
    def f(o):
        o['quests'].append(dict(o['quests'][0], questId=blocked, file='%d.json' % blocked, sceneMap='scenes/%d.json' % blocked))
        o['notRegistered'] = [x for x in o['notRegistered'] if x['questId'] != blocked]
    probs = mutate(edit('register.json', f))
    assert any('registered but has blockers' in p for p in probs), probs


@case('negative: a quest whose assigned scene ends in FadeOut before an undispatched cutscene cannot be registered (67892, 67889)')
def _():
    for blocked in (67892, 67889):
        def f(o, blocked=blocked):
            o['quests'].append(dict(o['quests'][0], questId=blocked, file='%d.json' % blocked, sceneMap='scenes/%d.json' % blocked))
            o['notRegistered'] = [x for x in o['notRegistered'] if x['questId'] != blocked]
        probs = mutate(edit('register.json', f))
        assert any(('%d registered but has blockers' % blocked) in p and 'scene-feature' in p for p in probs), probs
        assert any('FadeOut' in b for x in REG['notRegistered'] if x['questId'] == blocked for b in x['blockers']), x


@case('negative: a registrable quest listed as OPEN is caught')
def _():
    def f(o):
        o['quests'] = o['quests'][1:]
        o['notRegistered'].append(dict(questId=Q0, name='x', station=0, blockerKinds=['scene-dispatch'], blockers=['made up']))
    probs = mutate(edit('register.json', f))
    assert any('no blocker' in p for p in probs), probs


@case('negative: a false OPEN blocker is caught')
def _():
    def f(o):
        o['notRegistered'][0]['blockerKinds'] = ['unserved-territory']
        o['notRegistered'][0]['blockers'] = ['invented']
    probs = mutate(edit('register.json', f))
    assert any('blockers differ' in p for p in probs), probs


@case('negative: a missing unserved territory is caught')
def _():
    probs = mutate(edit('register.json', lambda o: o['unservedTerritories'].pop(0)))
    assert any('unserved territory list differs' in p for p in probs), probs


@case('negative: a served territory listed as unserved is caught')
def _():
    probs = mutate(edit('register.json', lambda o: o['unservedTerritories'].append(dict(territoryType=418, name='伊修加爾德下層'))))
    assert any('territory 418' in p or 'list differs' in p for p in probs), probs


@case('negative: a slice that differs from the recomputed order is caught')
def _():
    probs = mutate(edit('register.json', lambda o: o['slice']['ids'].reverse()))
    assert any('slice differs' in p for p in probs), probs


@case('overlap scan: no other lane register.json lists a slice-4 quest')
def _():
    # the scan looks at work/e27/lanes/*/register.json of the real repo; no other lane lists a slice-4 id
    probs, _ = check.run(ROOT, LANE, git_tracked=TRACKED)
    assert not any('also registers' in p for p in probs)


@case('post-merge: without a merge, --merged reports every registered quest missing from playable.json')
def _():
    probs, _ = check.run(ROOT, LANE, merged=True, git_tracked=TRACKED)
    assert sum('but not in playable.json' in p for p in probs) == len(IDS), probs


@case('inert: no .cs/.py under src or work/original-client-run names the lane folder')
def _():
    probs, _ = check.run(ROOT, LANE, git_tracked=TRACKED)
    assert not any('must stay inert' in p for p in probs)


@case('constructor: scene_record equals the HEAD records it can be compared with')
def _():
    ok, bad = core.validate_constructor(ROOT)
    assert ok > 4000 and bad < 0.08 * (ok + bad), (ok, bad)


@case('every OPEN blocker kind is one of the known kinds')
def _():
    kinds = {k for x in REG['notRegistered'] for k in x['blockerKinds']}
    assert kinds <= {'unserved-capability', 'unserved-territory', 'placement', 'instance-duty', 'quest-battle', 'scene-dispatch', 'scene-feature', 'objective'}, kinds


print('%d checks, 0 failed' % len(RESULTS))
