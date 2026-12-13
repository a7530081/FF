"""Checks for tools/e27/class_gla.py (engineering checks only; nothing here ran in a client).
Run: python -I -B -X utf8 tools/e27/test_class_gla.py   (env E27_ROOT / E27_LANE override the repo root / the folder holding blockers.json + register.json)
"""
import ast
import copy
import re
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import class_gla as cg  # noqa: E402

ROOT = os.environ.get('E27_ROOT') or cg.ROOT0
LANE = os.environ.get('E27_LANE') or os.path.join(ROOT, cg.LANE)
EXD = cg.EXD0 if os.path.isdir(cg.EXD0) else None
passed = failed = 0


def check(cond, name):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
        print('FAIL', name)


B = json.load(open(os.path.join(LANE, 'blockers.json'), encoding='utf-8'))
G = json.load(open(os.path.join(LANE, 'register.json'), encoding='utf-8'))

R = cg.run_check(ROOT, B, EXD, G)
check(not R.fail, 'real data check has no failure: %s' % R.fail[:3])
check(R.ok > 200, 'real data check ran many assertions (%d)' % R.ok)
check(cg.build(ROOT) == cg.build(ROOT), 'build is deterministic')
check(cg.build(ROOT) == B, 'stored blockers.json equals a fresh build')
served = cg.served_capabilities(ROOT)
with open(os.path.join(ROOT, 'work/original-client-run/event_flow.py'), encoding='utf-8') as f:
    match = re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*(\{[^}]*\})', f.read(), re.M)
front = ast.literal_eval(match[1]) if match else set()
expected = {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene', 'quest-var-sync', 'quest-battle', 'event-abort-cleanup'}
check(set(served) == front == expected, 'served capabilities in rules and front match the current baseline')
check(G['held'] == {qid: 'unserved capabilities: ' + ', '.join(rec['unservedCapabilities'])
                     for qid, rec in B['quests'].items()}, 'held reasons match blockers')
check(G['register'] == [] and sorted(int(k) for k in G['held']) == sorted(cg.SCOPE), 'nothing registered, every scope quest held')
check(all(rec['unservedCapabilities'] for rec in B['quests'].values()), 'every scope quest has an unserved capability')
check(B['quests']['65792']['unservedCapabilities'] == ['emote', 'event-enemies'], '65792 blockers are emote + event-enemies')
check(sorted(B['quests']) == sorted(str(q) for q in cg.SCOPE), 'scope quests present')

# negative: a quest with unserved capabilities in the register list must fail
g2 = copy.deepcopy(G)
g2['register'] = [65792]
g2['held'].pop('65792')
r = cg.run_check(ROOT, B, EXD, g2)
check(any('unserved capabilities' in m for m in r.fail), 'registering 65792 is rejected')
# negative: a scope quest that is neither registered nor held must fail
g3 = copy.deepcopy(G)
g3['held'].pop('65801')
check(any('cover every scope quest' in m for m in cg.run_check(ROOT, B, EXD, g3).fail), 'missing quest in register.json is rejected')
# negative: stale blockers
b2 = copy.deepcopy(B)
b2['quests']['65800']['eventEnemies'][0]['name'] = 'x'
check(any('stale' in m for m in cg.run_check(ROOT, b2, EXD, G).fail), 'edited blockers.json is reported stale')
if EXD:
    # a wrong name must also be caught against the TC sheet even if the stale check were bypassed
    b3 = copy.deepcopy(B)
    b3['quests']['65800']['eventEnemies'][0]['name'] = '鉗蠍幫貞潔術士X'
    r = cg.run_check(ROOT, b3, EXD, G)
    check(any('BNpcName 1305 sheet' in m for m in r.fail), 'wrong displayed enemy name is caught by the BNpcName sheet')
    b4 = copy.deepcopy(B)
    b4['quests']['65792']['emotes'][0]['emoteName'] = '行禮'
    check(any('Emote 23' in m for m in cg.run_check(ROOT, b4, EXD, G).fail), 'wrong emote name is caught by the Emote sheet')
    b5 = copy.deepcopy(B)
    b5['quests']['65798']['eventEnemies'][0]['levelRow'] = 3986472
    check(any('Level row 3986472' in m for m in cg.run_check(ROOT, b5, EXD, G).fail), 'wrong Level row is caught')
    check(not any('NOT run' in m for m in R.open), 'sheet checks ran')
else:
    print('NOTE TC exd folder missing: sheet-backed negative checks skipped')
check(any('929 ' in m for m in R.open), 'the three 65801 enemies stay OPEN with reference candidates only')
print('class-GLA tests: %d passed, %d failed' % (passed, failed))
sys.exit(1 if failed else 0)
