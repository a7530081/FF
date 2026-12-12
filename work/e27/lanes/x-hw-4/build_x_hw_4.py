"""E27 lane x-hw-4: build the lane data for Heavensward main story slice 4 of 4 (read-only on the repo).
Usage: python -I -B -X utf8 build_x_hw_4.py <repo root> <output root>
Reads: data/story/quests/quests, data/story/scenes, data/original-client/{npcs,duties,quests/playable.json,quests/definitions-e25d.json},
the installed TC sheets (Quest, ScenarioTree, TerritoryType, PlaceName, ContentFinderCondition, QuestBattle) through tools/story/_msq_schema.py,
`git ls-files` / `git rev-parse HEAD` (read-only). Writes only under <output root>."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import core  # noqa: E402

ROOT, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, os.path.join(ROOT, 'tools', 'story'))
import _msq_schema as sheets  # noqa: E402

EXD = Path(os.path.dirname(ROOT)) / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd'
LANE_DIR = 'e27-x-hw-4'
DST = os.path.join(OUT, 'data', 'original-client', 'quests', LANE_DIR)
TOOLS = os.path.join(OUT, 'tools', 'original-client', 'quests', 'e27_x_hw_4')


def dump(obj, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


def git(*a):
    return subprocess.run(['git', '-C', ROOT] + list(a), capture_output=True, encoding='utf-8', check=True).stdout


LAYOUT = core.load(os.path.join(ROOT, 'tools', 'story', 'tc-layout.json'))['sheets']


def read_sheet(name, fields):
    lay = LAYOUT[name]['fields']
    physical = {(k, o): n for n, k, o, _ in sheets.named_columns(EXD, name, None)[1]}
    col = {physical[tuple(v)]: k for k, v in lay.items() if k in fields}
    sheets.MISSING_PAGES.clear()
    rows = sheets.read(EXD, name, want=set(col))
    assert not sheets.MISSING_PAGES, (name, sheets.MISSING_PAGES)
    return {i: {col[c]: v for c, v in r.items() if c in col} for i, r in rows.items()}


# ---- 1. order: projections vs the sheets (direct) ---------------------------------------------------------------------------------------
O = core.order_from_projection(ROOT)
lq = LAYOUT['Quest']
assert hashlib.sha256((EXD / 'Quest.exh').read_bytes()).hexdigest() == lq['headerSha256']
Q = read_sheet('Quest', set(lq['fields']))
TREE = sheets.read(EXD, 'ScenarioTree', want={'Column0', 'Column6'})
src = [i for i in TREE if i in Q and Q[i]['Expansion'] == 1 and Q[i]['JournalGenre'] in (3, 4, 5)]
src.sort(key=lambda i: (TREE[i]['Column6'], i))
assert src == O['all'], 'projection order differs from the sheet order'
SLICE, START = O['slice'], O['start']
for i in SLICE:
    p = core.load(os.path.join(ROOT, 'data', 'story', 'quests', 'quests', '%d.json' % i))
    assert p['name'] == Q[i]['Name'] and p['requirements']['classJobLevel'] == Q[i]['ClassJobLevel.0']
    assert [x['id'] for x in p['requirements']['previousQuests']] == [Q[i]['PreviousQuest.%d' % j] for j in range(3) if Q[i]['PreviousQuest.%d' % j]]
    assert p['scenarioTree']['orderKey'] == TREE[i]['Column6']
print('order ok: total %d sizes %s slice %d..%d (%d quests)' % (O['total'], O['sizes'], SLICE[0], SLICE[-1], len(SLICE)))

# ---- 2. facts, blockers, registration ---------------------------------------------------------------------------------------------------
served = core.Served(ROOT)
tracked = set(git('ls-files', 'data/original-client/duties', 'data/original-client/quest-battles', 'data/original-client/npcs').split())
HEAD = git('rev-parse', 'HEAD').strip()
PLAY = {q['questId'] for q in core.load(os.path.join(ROOT, 'data', 'original-client', 'quests', 'playable.json'))['quests']}
DEFS = {q['questId'] for q in core.load(os.path.join(ROOT, 'data', 'original-client', 'quests', 'definitions-e25d.json'))['quests']}
F = {q: core.facts(ROOT, q, served, START + k + 1) for k, q in enumerate(SLICE)}
B = {q: core.blockers(F[q], tracked) for q in SLICE}
REG = [q for q in SLICE if not B[q] and q not in PLAY]
installed = [q for q in SLICE if q in PLAY]
print('registered', REG, 'installed', installed)

# ---- 3. sheet rows for the blocker lists ------------------------------------------------------------------------------------------------
terr_ids = sorted({int(t) for q in SLICE for t, v in F[q]['territories'].items() if not v['served']})
TT = read_sheet('TerritoryType', {'PlaceName', 'Name', 'Bg'})
PN = read_sheet('PlaceName', {'Name'})
CFC = read_sheet('ContentFinderCondition', {'Name', 'TerritoryType', 'Content'})
QB = sheets.read(EXD, 'QuestBattle', want={'Column0'})
terr_rows = []
for t in terr_ids:
    r = TT[t]
    users = [q for q in SLICE if str(t) in F[q]['territories'] and not F[q]['territories'][str(t)]['served']]
    needed = [q for q in users if F[q]['territories'][str(t)]['needed']]
    terr_rows.append(dict(territoryType=t, name=PN[r['PlaceName']]['Name'], placeNameRow=r['PlaceName'], territoryName=r['Name'], bg=r['Bg'], neededByQuests=needed,
                          scriptOnlyForQuests=[q for q in users if q not in needed]))
duty_rows = []
for q in SLICE:
    for i in F[q]['instances']:
        c = CFC[i['cfcId']]
        duty_rows.append(dict(quest=q, cfcId=i['cfcId'], name=i['name'], nameSheet=c['Name'], instanceContentId=i['instanceContentId'], territoryId=i['territoryId'],
                              territoryFromCfc=c['TerritoryType'], contentFromCfc=c['Content'], contentType=i['contentType'], levelRequired=i['levelRequired'],
                              dutyFileTracked=('data/original-client/duties/cfc-%d.json' % i['cfcId']) in tracked))
qb_rows = []
for q in SLICE:
    for b in F[q]['questBattles']:
        hits = [dict(cfcId=k, name=v['Name'], territoryType=v['TerritoryType']) for k, v in CFC.items() if v['Content'] == b['questBattleId']]
        qb_rows.append(dict(quest=q, questBattleId=b['questBattleId'], inQuestBattleSheet=b['questBattleId'] in QB, contentFinderConditionRowsWithContent=hits))
print('territories unserved', terr_ids, 'duties', len(duty_rows), 'qb', qb_rows)

# ---- 4. registered quests ---------------------------------------------------------------------------------------------------------------
registered = []
for q in REG:
    prev = F[q]['previous']
    grant = [p for p in prev if p not in REG and p not in PLAY]
    d, smap = core.build_registered(ROOT, F[q], served, grant, all(p in REG or p in PLAY for p in prev))
    d['e27'] = dict(lane='x-hw-4', station=F[q]['position'], of=O['total'],
                    status='REGISTRATION CANDIDATE (engineering data). Nothing was played in the original client.',
                    source='data/story/quests/quests/%d.json (TC sheets projection), data/story/scenes/%d.json (client script, static), npcs files; built by core.build_registered' % (q, q),
                    sceneMapFile='scenes/%d.json (NEW file; copy to data/original-client/quests/scenes/%d.json when merging)' % (q, q),
                    counterNote='todos[].counter UI8AL / counterMax 0 follow the ARR talk-step convention (INFERRED; the Lua counter var of these quests was not read)',
                    routeOrderNote='routeOrder = 1-based position in the 138-quest Expansion 1 main story order (not an ARR route index)')
    dump(d, os.path.join(DST, '%d.json' % q))
    dump(smap, os.path.join(DST, 'scenes', '%d.json' % q))
    registered.append(d)

# ---- 5. register.json -------------------------------------------------------------------------------------------------------------------
not_reg = []
for q in SLICE:
    if q in REG or q in installed:
        continue
    not_reg.append(dict(questId=q, name=F[q]['name'], station=F[q]['position'], blockerKinds=sorted({k for k, _ in B[q]}), blockers=[t for _, t in B[q]]))
reg = dict(schema='e27-x-hw-4-register/1', lane='x-hw-4', head=HEAD,
           note='Engineering data; nothing played in the client. Inert until the integrator merges it. definitions follow the playable-entry shape (work/e25c/tools/build_playable_e25c.py plan()).',
           slice=dict(of=core.SLICES, number=core.SLICE_NO, sizes=O['sizes'], total=O['total'], firstStation=START + 1, lastStation=O['total'], ids=SLICE,
                      previousSliceLast=O['previousSliceLast'], rule='138 quests of Expansion 1 genres 3/4/5 present in ScenarioTree, sorted by (ScenarioTree.Column6, id); divmod(138,4) -> 35,35,34,34'),
           quests=[dict(questId=d['questId'], name=d['name'], station=d['routeOrder'], file='%d.json' % d['questId'], sceneMap='scenes/%d.json' % d['questId'],
                        needsTestGrant=d['needsTestGrant'], prerequisitesInList=d['prerequisitesInList'], sceneDispatch=d['sceneDispatch'], capabilities=d['capabilities']) for d in registered],
           installed=installed, notRegistered=not_reg, unservedTerritories=terr_rows, duties=duty_rows, questBattleIds=qb_rows,
           merge=['append the quests[] files to data/original-client/quests/playable.json (set order after the previous quest)',
                  'copy scenes/<id>.json to data/original-client/quests/scenes/<id>.json (SceneDocs reads only that folder); also list them in scenes/index.json if the integrator keeps that index',
                  'run the checker (--merged afterwards) and test_check.py',
                  'regenerating playable.json from definitions-e25d.json drops this merge'])
dump(reg, os.path.join(DST, 'register.json'))

# ---- 6. inventory.md --------------------------------------------------------------------------------------------------------------------
def tname(f):
    return ', '.join('%s %s%s' % (t, v['name'], '' if v['served'] else '*') for t, v in f['territories'].items())


def stepdesc(f):
    out = []
    for s in f['steps']:
        t = '+'.join(s['kinds']) or '-'
        names = '/'.join(sorted({x['name'] for x in s['targets'] if x.get('name')}))
        out.append('%s:%s%s' % ('R' if s['seq'] == 255 else s['seq'], t, '[%s]' % names if names else ''))
    return ' '.join(out)


lines = ['| st | id | TC name | Lv | issuer -> receiver | steps (seq:kind[targets]) | territories (*=not served) | caps (closed in bold) | duty / QB | status |', '|---|---|---|---|---|---|---|---|---|---|']
for q in SLICE:
    f = F[q]
    caps = ', '.join(('**%s**' % c if c in f['closedCapabilities'] else c) for c in f['capabilities']) or '-'
    zm = []
    if f['popRanges']: zm.append('POPRANGE x%d' % len(f['popRanges']))
    if f['territoryParams']: zm.append('TERRITORYTYPE %s' % f['territoryParams'])
    if f['fadeOutScenes']: zm.append('fade-out-no-in scenes %s' % f['fadeOutScenes'])
    if f['sceneEndsFadedOut']: zm.append('scenes ending FadeOut %s' % f['sceneEndsFadedOut'])
    if zm: caps += ' [zone-move hints: ' + '; '.join(zm) + ']'
    duty = '; '.join('%s (CFC %d, IC %d, %s)' % (i['name'], i['cfcId'], i['instanceContentId'], i['contentType']) for i in f['instances'])
    qb = '; '.join('QUESTBATTLE0 %d' % b['questBattleId'] for b in f['questBattles'])
    st = 'REGISTERED' if q in REG else 'installed' if q in installed else 'OPEN: ' + ', '.join(sorted({k for k, _ in B[q]}))
    lines.append('| %d | %d | %s | %d | %s@%s -> %s@%s | %s | %s | %s | %s | %s |' % (
        f['position'], q, f['name'], f['level'], f['issuer']['name'], f['issuer']['territory'], f['receiver']['name'], f['receiver']['territory'], stepdesc(f), tname(f), caps,
        '; '.join(x for x in (duty, qb) if x) or '-', st))
open(os.path.join(OUT, 'inventory.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
dump(dict(head=HEAD, order=O['slice'], blockers={str(q): B[q] for q in SLICE}), os.path.join(OUT, 'blockers.json'))
print('done: registered', REG, 'not registered', len(not_reg))

# ---- 7. tools (checker + tests) copied into the patch tree ------------------------------------------------------------------------------
import shutil  # noqa: E402
os.makedirs(TOOLS, exist_ok=True)
for fn in ('core.py', 'check.py', 'test_check.py'):
    src_p = os.path.join(HERE, fn)
    if os.path.isfile(src_p):
        shutil.copyfile(src_p, os.path.join(TOOLS, fn))
