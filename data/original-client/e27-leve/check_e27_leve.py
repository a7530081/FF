"""E27 leve lane checker. Re-reads the installed TC sheets (read-only) with tools/story/_msq_schema and compares every dossier entry; also
structural and inertness checks. Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 check_e27_leve.py   (REPO_ROOT for a staged copy)
Exit 1 on any failure. Writes nothing."""
import re
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def find_repo():
    d = Path(os.environ.get('REPO_ROOT') or HERE)
    while True:
        if (d / 'docs' / 'MASTER-SPEC-V3.1.md').exists():
            return d
        if d.parent == d:
            raise SystemExit('repo root not found (set REPO_ROOT)')
        d = d.parent


ROOT = find_repo()
# installed TC sheets (read-only); override with E27_TC_EXD (same name as the class lanes) or TC_EXD
EXD = Path(os.environ.get('E27_TC_EXD') or os.environ.get('TC_EXD') or os.environ.get('E27_EXD') or
           Path(os.environ.get('E27_TC') or ROOT.parent / 'FINAL FANTASY XIV TC') / '素材提取/named_tables/exd')
sys.path.insert(0, str(ROOT / 'tools' / 'story'))
import _msq_schema as S   # noqa: E402

SCH = ROOT / 'work' / 'lane-leves' / 'schemas'
TOWN = ROOT / 'tools' / 'engine_route' / 'town_schemas'
fails = []
n = 0


def ok(cond, msg):
    global n
    n += 1
    if not cond:
        fails.append(msg)


D = json.loads((HERE / 'battle-leves.json').read_text(encoding='utf8'))
M = json.loads((HERE / 'levemetes.json').read_text(encoding='utf8'))
REG = json.loads((HERE / 'register.json').read_text(encoding='utf8'))
E = D['leves']

# Parse source declarations only. Never import or start the live front.
cs = (ROOT / 'src/Reimagined.Runs/ClientQuests.cs').read_text(encoding='utf8')
py = (ROOT / 'work/original-client-run/event_flow.py').read_text(encoding='utf8')
host = set(re.findall(r'"([^"]+)"', re.search(r'FrontServedCapabilities\s*=[^{]*\{([^}]*)\}', cs).group(1)))
front = set(re.findall(r"'([^']+)'", re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', py, re.M).group(1)))
ok(bool(host) and host == front, 'host/front capability mismatch')
ok(not any(t.startswith(('leve-', 'levemete-', 'levequest-')) for t in host | front), 'leve capability now served: review closed lane')
print('host/front declared capabilities:', len(host), len(front), 'leve registration: disabled' if REG.get('enabled') is False else 'invalid')


leve = S.read(EXD, 'Leve', SCH / 'Leve.yml', rows={e['leveId'] for e in E})
bl = S.read(EXD, 'BattleLeve', SCH / 'BattleLeve.yml', rows={e['battleLeveRow'] for e in E})
levelrows = {e['start']['levelRow'] for e in E} | {e['levemete']['levelRow'] for e in E}
level = S.read(EXD, 'Level', TOWN / 'Level.yml', rows=levelrows)
names = {s['bnpcNameId'] for e in E for s in e['monsters'] if s['bnpcNameId']}
bn = S.read(EXD, 'BNpcName', SCH / 'BNpcName.yml', rows=names)
rewi = S.read(EXD, 'LeveRewardItem', SCH / 'LeveRewardItem.yml', rows={e['rewards']['rewardItemRow'] for e in E})
rule = S.read(EXD, 'BattleLeveRule', SCH / 'BattleLeveRule.yml')

ok(len(E) == 191, 'battle leve count %d' % len(E))
ok(len({e['leveId'] for e in E}) == len(E), 'duplicate leve ids')
ok(len(M['levemetes']) == D['summary']['levemetes'], 'levemete count')
ok(sum(m['leveCount'] for m in M['levemetes']) == len(E), 'levemete aggregate does not cover every leve')
for e in E:
    i = e['leveId']
    r = leve.get(i)
    ok(r is not None, 'Leve row %d missing' % i)
    if r is None:
        continue
    ok(r['Name'] == e['name'], 'name %d' % i)
    ok(r['DataId'] == e['battleLeveRow'] == e['leveDataId'], 'DataId %d' % i)
    ok(65536 <= r['DataId'] < 131072, 'band %d' % i)
    ok(r['ClassJobLevel'] == e['classJobLevel'], 'level %d' % i)
    ok(r['TimeLimit'] == e['timeLimitMinutes'] and r['AllowanceCost'] == e['allowanceCost'] and r['MaxDifficulty'] == e['maxDifficulty'], 'limits %d' % i)
    ok(abs(r['ExpFactor'] - e['rewards']['expFactor']) < 0.01 and r['ExpReward'] == e['rewards']['expReward'] and r['GilReward'] == e['rewards']['gil'], 'reward scalars %d' % i)
    ok(r['LeveRewardItem'] == e['rewards']['rewardItemRow'], 'reward row %d' % i)
    st = level.get(r['LevelStart'])
    ok(st is not None and st['Type'] == 51, 'LevelStart %d not a Type 51 row' % i)
    if st:
        ok(e['start']['levelRow'] == r['LevelStart'] and e['start']['territory'] == st['Territory'], 'start row/territory %d' % i)
        ok(all(abs(a - b) < 0.01 for a, b in zip(e['start']['position'], (st['X'], st['Y'], st['Z']))) and abs(e['start']['radiusM'] - st['Radius']) < 0.01, 'start position %d' % i)
    lm = level.get(r['LevelLevemete'])
    ok(lm is not None and e['levemete']['levelRow'] == r['LevelLevemete'] and e['levemete']['territory'] == lm['Territory'], 'levemete row %d' % i)
    if lm:
        ok(lm['Object'] == e['levemete']['npcId'], 'levemete npc id %d' % i)
    b = bl.get(r['DataId'])
    ok(b is not None, 'BattleLeve %d' % i)
    if b is None:
        continue
    ok(rule[b['Rule']]['Name'] == e['rule']['name'] if b['Rule'] in rule and 'Name' in rule[b['Rule']] else b['Rule'] == e['rule']['id'], 'rule %d' % i)
    ok(b['Variant'] == e['ruleVariant'], 'variant %d' % i)
    for s in e['monsters']:
        k = s['slot']
        nm = b['LeveData[%d].BNpcName' % k]
        ok(b['LeveData[%d].EnemyLevel' % k] == s['enemyLevel'], 'enemy level %d/%d' % (i, k))
        ok(b['LeveData[%d].ToDoNumberInvolved' % k] == s['toDoNumberInvolved'], 'todo num %d/%d' % (i, k))
        ok([b['LeveData[%d].NumOfAppearance[%d]' % (k, j)] for j in range(8)] == s['numOfAppearance'], 'appearance %d/%d' % (i, k))
        ok(b['LeveData[%d].BaseID' % k] == s['baseId'], 'baseid %d/%d' % (i, k))
        if s['slotKind'] == 'monster':
            ok(nm == s['bnpcNameId'] and nm in bn, 'BNpcName id %d/%d' % (i, k))
            ok(bn[nm]['Singular'] == s['displayName'] and s['displayName'], 'displayed name verbatim %d/%d' % (i, k))
            ok(s['spawnEvidence']['tier'] in ('A', 'B', 'C', 'none'), 'tier %d/%d' % (i, k))
        else:
            ok(nm == 0 and s['bnpcNameId'] is None and s['spawnEvidence']['tier'] == 'n/a', 'non-monster slot %d/%d' % (i, k))
    # reward groups: non-zero group rows only, probabilities from the sheet
    rr = rewi.get(r['LeveRewardItem'])
    if rr:
        exp = [(rr['LeveRewardItemGroup[%d]' % g], rr['ProbabilityPercent[%d]' % g]) for g in range(8) if rr['LeveRewardItemGroup[%d]' % g]]
        got = [(g['groupRow'], g['probabilityPercent']) for g in e['rewards']['groups']]
        ok(exp == got, 'reward groups %d' % i)
    ok(e['openStatus'] == 'closed' and e['closedReasons'], 'entry %d must stay closed' % i)
    ok(e['spawnTierWorst'] in ('A', 'B', 'C', 'none', 'n/a'), 'worst tier %d' % i)
ok(all(len(e['start']['position']) == 3 for e in E), 'start positions must contain exactly three coordinates')
ok(len({m['npcId'] for m in M['levemetes']}) == len(M['levemetes']), 'duplicate levemetes')
for m in M['levemetes']:
    count = sum(e['levemete']['npcId'] == m['npcId'] for e in E)
    ok(count > 0 and count == m['leveCount'], 'leve count for %d' % m['npcId'])
ok(sum(D['summary']['bySpawnTierWorst'].values()) == len(E), 'tier summary')
ok(REG.get('enabled') is False and REG.get('capabilities') == [], 'register must be inert')
ok(REG.get('openLeves') == [], 'no leve may be open')
print('checks: %d, failures: %d' % (n, len(fails)))
for f in fails[:40]:
    print('FAIL', f)
sys.exit(1 if fails else 0)
