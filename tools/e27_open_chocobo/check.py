"""E27 open-chocobo checks (engineering only; nothing was played in the client).
python -I -B -X utf8 tools/e27_open_chocobo/check.py   (run from the repo root; the TC install is optional: sheet re-reads are SKIPPED without it)
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REPO = Path(os.environ.get('E27_REPO') or ROOT)
sys.path.insert(0, str(HERE))
import gate  # noqa: E402

fails = []
def check(name, ok, detail=''):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ' ' + str(detail)))
    if not ok:
        fails.append(name)

D = ROOT / 'data' / 'original-client' / 'e27-open-chocobo'
uq = json.load(open(D / 'unlock-quests.json', encoding='utf-8'))
por = json.load(open(D / 'porters.json', encoding='utf-8'))
bud = json.load(open(D / 'buddy-sheets.json', encoding='utf-8'))
reg = json.load(open(D / 'register.json', encoding='utf-8'))
defs = {q['questId']: q for q in json.load(open(REPO / 'data/original-client/quests/definitions-e25d.json', encoding='utf-8'))['quests']}
play = {q['questId'] for q in json.load(open(REPO / 'data/original-client/quests/playable.json', encoding='utf-8'))['quests']}
Q = {q['questId']: q for q in uq['quests']}

check('all files default-off', uq['enabled'] is False and por['enabled'] is False and bud['enabled'] is False and reg['enabled'] is False)
check('five quests', sorted(Q) == [66236, 66237, 66238, 66698, 67096] and len(uq['quests']) == len(Q))
check('no unlock quest registered', not play.intersection(Q) and all(q['inRepo']['playable.json'] is False for q in Q.values())
      and sorted(q['questId'] for q in reg['blockedQuests'] if q['needs']) == sorted(Q))
for qid in (66236, 66237, 66238, 67096):                       # cross-check against the independent E25d definitions
    d, q = defs[qid], Q[qid]
    check('%d name/level/issuer/target' % qid, d['name'] == q['name'] and d['level'] == q['level'] and d['issuer']['enpcBaseId'] == q['issuer']['enpc'] and d['receiver']['enpcBaseId'] == q['target']['enpc'] and d['issuer']['name'] == q['issuer']['name'])
    check('%d reward items' % qid, [(i['itemId'], i['name']) for i in d['rewards']['items']] == [(i['itemId'], i['name']) for i in q['rewardItems']])
    check('%d not playable (unchanged)' % qid, qid not in play)
check('66698 absent from the 521-quest set (OPEN gap recorded)', 66698 not in defs and Q[66698]['inRepo']['definitions-e25d'] is False)
check('GC ids 2/1/3 and exclusive locks', [(Q[i]['grandCompany'], sorted(Q[i]['questLock'])) for i in (66236, 66237, 66238)] == [(2, [66237, 66238]), (1, [66236, 66238]), (3, [66236, 66237])])
check('hand-over vouchers 6018/6017/6019', [Q[i]['handOverItem']['itemId'] for i in (66236, 66237, 66238)] == [6018, 6017, 6019])
check('companion quest prerequisites any-of GC chocobo quests', Q[66698]['previousQuests'] == [66236, 66237, 66238] and Q[66698]['previousQuestJoin'] == 2 and Q[67096]['previousQuests'] == [66698])
check('護巢席茲 kill bound to BNpcName 221', Q[66698]['enemy0']['conditionValue'] == 221 and Q[66698]['enemy0']['bnpcName'] == '護巢席茲')
# porters: every stand NPC placement matches the transports file
n = 0
for s in por['standsWithNpc']:
    if not isinstance(s['source'], str) or not s['source'].endswith('.json') or Path(s['source']).name != s['source']:
        check('porter source filename', False)
        continue
    t = json.load(open(REPO / 'data/territories/transports' / s['source'], encoding='utf-8'))
    hit = [p for p in t['chocoboTaxi'] if p['stand'] == s['stand'] and p['source']['baseId'] == s['enpcBase']]
    n += bool(hit)
    check('porter targets match transports %d' % s['stand'], bool(hit) and hit[0]['targets'] == s['targets'])
check('9 porter stands match transports files', n == len(por['standsWithNpc']) == 9, (n, len(por['standsWithNpc'])))
pa = por.get('placementAudit') or {}
unpl = [s['stand'] for s in por['standsWithNpc'] if s['position'] is None]
check('porter placement audit: 7 with a layout instance, 8 with a ChocoboTaxiStand handler',
      (pa.get('transportEntries'), pa.get('transportInstances'), pa.get('npcHandlers')) == (9, 7, 8) and pa.get('missingTransportInstances') == unpl == [1179669, 1179650]
      and pa.get('missingNpcHandler') == [1179661], pa)
check('porter fares are positive and routes have minutes', all(r['fare'] > 0 and r['minutes'] >= 0 for s in por['standsWithNpc'] for r in s['targets']))
check('buddy sheet row counts', {k: v['rows'] for k, v in bud['sheets'].items()} == {'Buddy': 2, 'BuddyAction': 8, 'BuddyRank': 21, 'BuddySkill': 11, 'BuddyItem': 21, 'BuddyEquip': 112})
check('buddy action names verbatim', [bud['sheets']['BuddyAction']['data'][str(i)]['Column0'] for i in (2, 3, 4, 5)][:3] == ['離開', '跟隨', '自由戰術'])
# gate helper
q = gate.load(D / 'unlock-quests.json')
check('gate: GC derived from enlistment order', gate.grand_company([66221, 66219]) == 2 and gate.grand_company([]) == 0)
check('gate: 66236 needs GC 2 and level 20', gate.can_offer(q[66236], [66219], 20)[0] and 'grand-company' in gate.can_offer(q[66236], [66220], 20)[1] and 'level' in gate.can_offer(q[66236], [66219], 19)[1])
check('gate: membership passed from gc_rules wins over the derivation', gate.can_offer(q[66236], [], 20, active_gc=2)[0] and 'grand-company' in gate.can_offer(q[66236], [66219], 20, active_gc=1)[1])
check('gate: a chosen chocobo quest locks the others', 'quest-lock' in gate.can_offer(q[66237], [66220, 66236], 20)[1])
ok, why = gate.can_offer(q[66698], [66219, 66236], 30, mount_unlocked=True)
check('gate: 66698 after any GC chocobo quest', ok, why)
check('gate: 66698 needs the mount', 'mount-required' in gate.can_offer(q[66698], [66219, 66236], 30)[1])
check('gate: 67096 needs 66698', 'previous-quest' in gate.can_offer(q[67096], [66236], 30)[1] and gate.can_offer(q[67096], [66236, 66698], 30)[0])
# regeneration is deterministic (needs the TC install)
_exd = os.environ.get('E27_TC_EXD') or os.environ.get('FFXIV_TC_EXD')
EXD = Path(_exd) if _exd else None
if EXD is not None and EXD.is_dir():
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / 'build.py'), '--out', tmp], env={**os.environ, 'E27_REPO': str(REPO)}, capture_output=True, text=True, encoding='utf8')
        same = r.returncode == 0 and all((Path(tmp) / f).read_text('utf8') == (D / f).read_text('utf8') for f in ('unlock-quests.json', 'porters.json', 'buddy-sheets.json'))
        check('regeneration identical after newline normalization', same, r.stderr[-300:])
else:
    print('SKIP regeneration (no TC install)')
print('FAILED: %s' % fails if fails else 'ALL PASS')
sys.exit(1 if fails else 0)
