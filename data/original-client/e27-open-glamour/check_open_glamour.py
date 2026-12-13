"""Checker for the open-glamour lane data. Offline, read-only. Run: python -I -B -X utf8 check_open_glamour.py [--rebuild]
Env REPO_ROOT = repo root (default: three levels above this file's data folder). --rebuild also regenerates in memory and compares."""
import json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get('REPO_ROOT') or HERE.parents[2])
bad = []


def ok(c, m):
    if not c:
        bad.append(m)


def jl(p):
    return json.load(open(p, encoding='utf-8'))


d = jl(HERE / 'glamour-dossier.json')
reg = jl(HERE / 'register.json')
ok(d['schema'] == 'e27-open-glamour-dossier/1', 'schema')
ok([q['questId'] for q in d['quests']] == [66957, 66958, 68553, 68554], 'quest ids')
for q in d['quests']:
    s = jl(ROOT / ('data/story/quests/quests/%d.json' % q['questId']))
    ok(q['name'] == s['name'] and q['nativeId'] == s['nativeId'], 'name/native %d' % q['questId'])
    ok(q['issuer']['name'] == s['issuer']['name'] and q['target']['name'] == s['target']['name'], 'npc names %d' % q['questId'])
    ok(q['level'] == 15, 'level %d' % q['questId'])
    ok(all(p['questHandlers'] for k in ('issuer', 'target') for p in q['placements'][k]), 'handler link %d' % q['questId'])
    ok(q['questRewardsJson'] == [{'item': i['itemId'], 'qty': i['count'], 'hq': False} for i in s['rewards']['items']], 'rewards json vs story %d' % q['questId'])
    ok(any('hand-over' in t for sc in q['scenes'] for t in sc['tags']), 'trade scene %d' % q['questId'])
ok({m for q in d['quests'] for m in (q['questLock'])} == {66957, 68553, 66958, 68554}, 'questLock cross-links')
sh = {s['shop']: s for s in jl(ROOT / 'data/original-client/items/shops.json')['shops']}
for s in d['vendors']['shops']:
    r = sh[s['shop']]
    ok(s['questGate'] == r['questGate'] and [(i['item'], i['name'], i['price']) for i in s['items']] == [(i['item'], i['name'], i['price']) for i in r['items']], 'shop %d' % s['shop'])
ok({s['questGate'] for s in d['vendors']['shops']} == {66958, 68554}, 'shop gates are the follow-up quests')
ok({n['enpc'] for n in d['vendors']['npcs']} == {1006970, 1024586}, 'vendors')
ok(d['prismBox']['placementsInNpcIndex'] == [], 'prism box placement claimed')
sys.path.insert(0, str(HERE))
import build_glamour_dossier as b
ok('hand-over' in d['frontServedCapabilities'] and b.served_caps() == d['frontServedCapabilities'], 'served capability mismatch')
ok(bool(d['sheets']), 'missing TC sources')
ids = {q['questId'] for q in d['quests']}
ok(len(reg['quests']) == len(ids) and {q['questId'] for q in reg['quests']} == ids and all(q['closedBy'] for q in reg['quests']), 'closed candidates')
ok(reg['unlockLinkGrant']['link'] == 15 and reg['unlockLinkGrant']['triggerQuests'] == [66957, 68553], 'grant scope')
ok(reg['prismBoxEobj']['placed'] is False and reg['prismBoxEobj']['eobj'] == 2009439, 'unplaced prism box')
for name in ('playable', 'definitions-e25c', 'definitions-e25d'):
    registered = {row['questId'] for row in jl(ROOT / 'data/original-client/quests' / (name + '.json'))['quests']}
    ok(not ids & registered, 'candidate already in ' + name)
if d['sheets']:
    ga, ct = d['sheets']['GeneralAction'], d['sheets']['CustomTalk']
    ok(ga['22']['Column0'] == '武具投影' and ga['25']['Column0'] == '投影範本', 'GeneralAction names')
    ok(ga['22']['Column4'] == ga['25']['Column4'] == ct['721347']['Column5'] == 15 and ct['721347']['Column4'] == 'REWARD_PROJECTION', 'unlock link 15 join')
    ok(d['sheets']['EObj']['2009439']['Column0'] == 721347 and d['sheets']['EObjName']['2009439']['Column0'] == '投影台', 'EObj 2009439 -> CustomTalk 721347')
    ok(d['sheets']['HowTo']['247']['Column0'] == '善用投影台', 'howto 247')
ok(all(q['offer'] is False for q in reg['quests']) and reg['unlockLinkGrant']['defaultOn'] is False, 'register must stay closed')
if '--rebuild' in sys.argv and not os.environ.get('TC_EXD'):
    ok(False, 'OPEN: --rebuild requires TC_EXD')
elif '--rebuild' in sys.argv:
    ok(json.loads(json.dumps(b.build(), ensure_ascii=False)) == d, 'rebuild differs from committed dossier')
print('FAIL' if bad else 'OK', '; '.join(bad) if bad else '(quest/NPC/shop/sheet joins, closed register)')
sys.exit(1 if bad else 0)
