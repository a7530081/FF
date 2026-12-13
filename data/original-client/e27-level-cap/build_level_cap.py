"""E27 blocker lane blk-level-cap: data needed to raise the level cap from 50 to 100 (read-only on the repo and the TC sheets).

Usage: python -I -B -X utf8 build_level_cap.py <repo root> <out root> [--abilities <root holding data/original-client/e27-{hw,sb,shb,ew,dt}-abilities>]
Writes <out>/data/original-client/e27-level-cap/*.json. Nothing here is loaded by any code (inert data; see HOOKS.md of the lane).

Reads (read-only):
  TC sheets ParamGrow, ClassJob, Action, Trait, ContentFinderCondition (named_tables/exd via tools/job_audit/local_excel.py;
  override the folder with FFXIV_TC_EXD). Column names: tools/job_audit/schemas (Action, Trait), EXDSchema copies in
  work/world-evidence-pack/v2/research_completion/combat_stats (ParamGrow order, ContentFinderCondition), ClassJob by raw offset
  (the same offsets work/original-client-run/level_packets.py uses, value-checked there).
  Repo data: data/original-client/{quests/quest-exp.json, level-health.json, monster-hp-v3.json, thm-progression.json, trait-damage.json,
  gauge-wire.json, progression/*.json, items/starter-and-progression.json, duties/cfc-*.json}, data/jobs/{generated,curated,strategies,
  spec-rotations}, and the source files named in CAP_PATTERNS (scanned for the cap-50 inventory).
  Lane ability tables (optional): the five FINAL c5-*-jobs patches applied into a scratch tree.
"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
ABIL = None
if '--abilities' in sys.argv:
    ABIL = Path(sys.argv[sys.argv.index('--abilities') + 1]).resolve()
DST = OUT / 'data' / 'original-client' / 'e27-level-cap'
if DST.exists() and any(DST.iterdir()):
    raise SystemExit('Refusing to overwrite a non-empty level-cap directory')
sys.path.insert(0, str(ROOT / 'tools' / 'job_audit'))
from local_excel import read_sheet  # noqa: E402

EXD = Path(os.environ.get('FFXIV_TC_EXD') or (ROOT.parent / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd'))
SCH = ROOT / 'tools' / 'job_audit' / 'schemas'
EXDS = ROOT / 'work/world-evidence-pack/v2/research_completion/combat_stats/repositories/xivdev__EXDSchema/source'
STAGES = [(51, 60, 'hw', '蒼天 (3.x)'), (61, 70, 'sb', '紅蓮 (4.x)'), (71, 80, 'shb', '漆黑 (5.x)'),
          (81, 90, 'ew', '曉月 (6.x)'), (91, 100, 'dt', '黃金 (7.x)')]
LANE = 'blk-level-cap'
PG_NAMES = ['ExpToNext', 'MpModifier', 'BaseSpeed', 'LevelModifier', 'HuntingLogExpReward', 'MonsterNoteSeals',
            'ScaledQuestXP', 'HpModifier', 'ItemLevelSync', 'ProperDungeon', 'ProperGuildOrder', 'CraftingLevel',
            'AdditionalActions', 'ApplyAction', 'QuestExpModifier']

# xiv-gear-planner packages/xivmath/src/xivconstants.ts LEVEL_STATS (T3 web reference, fetched 2026-12-12 from the master branch,
# licence not checked: OPEN). Only these six levels exist in that table; nothing between them is interpolated here.
GEAR_PLANNER = {50: (202, 341, 341, 1400, 15.5, 11.2, 56, 75), 60: (218, 354, 600, 1500, 17.5, 12.9, 91, 114),
                70: (292, 364, 900, 1700, 18.8, 14.0, 105, 125), 80: (340, 380, 1300, 2000, 26.6, 18.8, 115, 165),
                90: (390, 400, 1900, 3000, 34.6, 24.3, 156, 195), 100: (440, 420, 2780, 4000, 43.0, 30.1, 190, 237)}

# Places that assume Lv50 (or another cap below 100). Pattern = regex searched in the current file content; the builder records the
# line it is found on, the checker re-finds it by content (the tree is live, line numbers drift).
CAP_PATTERNS = [
    ('src/Reimagined.OriginalFront/Program.cs', r'var lvl = Math\.Clamp\(career\.Progress\.TryGetValue\(job, out var jp\) \? jp\.Level : 1, 1, 50\);',
     'code', 'player stat level clamped to 50 (PlayerStats packet / stat pipeline)'),
    ('src/Reimagined.OriginalFront/Program.cs', r'lvl = Math\.Clamp\(fieldRun\.PermanentLevelAtEntry, 1, 50\);',
     'code', 'field actor stat level clamped to 50'),
    ('src/Reimagined.OriginalFront/Program.cs', r'^\s*lvl = Math\.Clamp\(lvl, 1, 50\);', 'code', 'companion stat level clamped to 50'),
    ('src/Reimagined.OriginalFront/Program.cs', r'var job = run\.JobId; var lvl = Math\.Clamp\(run\.PermanentLevelAtEntry, 1, 50\);',
     'code', 'food VIT HP level clamped to 50'),
    ('src/Reimagined.Server/PlayerStatPipeline.cs', r'var slope = tanks\.Contains\(job\) && level >= 50 \? 56\.0 : 75\.0;', 'code',
     'fATK slope: 56/75 are the Lv50 values only; the T3 reference changes both from Lv60 (91/114 ... 190/237, level-mods.json)'),
    ('src/Reimagined.Server/PlayerStatPipeline.cs', r'highest listed level &lt;= the asked level \(1, 5, 10 \.\.\. 50\)', 'code',
     'recommended gear sets only to Lv50 (items/starter-and-progression.json levels)'),
    ('src/Reimagined.Server/PlayerStatPipeline.cs', r'level <= kr\.Length \? kr\[level - 1\] : 0', 'code',
     'reference damage per potency k: 50-entry arrays in level-health.json; above 50 the scale falls back to 1'),
    ('src/Reimagined.Runs/ClientQuests.cs', r'ExpToNext\[Math\.Clamp\(playerLevel, 1, ExpToNext\.Length\) - 1\]', 'code',
     'quest EXP clamps to the 60 rows of quest-exp.json'),
    ('src/Reimagined.Runs/RunService.cs', r'qx\.ExpToNext\[Math\.Clamp\(lvl, 1, qx\.ExpToNext\.Length\) - 1\]', 'code',
     'instance EXP conversion clamps to the 60 rows of quest-exp.json'),
    ('src/Reimagined.Runs/RunService.cs', r'while \(progress\.Level < 100 && progress\.Experience >= CareerExperienceToNext\(progress\.Level\)\)',
     'code-ok', 'the rules career cap is already 100 (project curve 100 x level); not a cap-50 site'),
    ('src/Reimagined.Combat/MonsterLevelScale.cs', r'g\[Math\.Clamp\(level, 1, g\.Length\) - 1\]', 'code',
     'player damage growth g(L) clamps to the 50 rows of monster-hp-v3.json maxHpByLevel'),
    ('src/Reimagined.Server/FieldMonsterHp.cs', r'health\[Math\.Clamp\(level, 1, health\.Length\) - 1\]', 'code-ok',
     'field monster HP reads monster-hp-v2.json (100 rows: levels51to100 present); v3 (50 rows) is the one in use by g(L): check which file the host loads'),
    ('src/Reimagined.Combat/JobResources.cs', r'actor\.PermanentLevel >= 35 \? 3 : actor\.PermanentLevel >= 20 \? 2 : 1', 'code-ok',
     'BLM element maximum fallback (20/35, Trait 458/459); only used when the kit has no elementalMaximumByLevel'),
    ('work/original-client-run/level_packets.py', r'def add_exp\(level, exp, gained, max_level=50\):', 'code', 'front EXP bar cap 50'),
    ('work/original-client-run/level_packets.py', r'def thm_actions_by_level\(max_level=50, include_role=True\):', 'code', 'THM hotbar/actions to 50'),
    ('work/original-client-run/level_packets.py', r'def actions_by_level\(abbr, max_level=50, include_role=True\):', 'code', 'per-job actions to 50'),
    ('work/original-client-run/level_packets.py', r'for lv in range\(1, 51\):', 'generator', 'thm-progression.json levels generated 1..50 only (MAIN from Sapphire 1..50)'),
    ('work/original-client-run/level_packets.py', r"if not \(1 <= r\['ClassJobLevel'\] <= 50\)", 'generator', 'thm-progression actions 1..50'),
    ('work/e25d/tools/build_playable_e25d.py', r'^MAX_LEVEL = 50$', 'generator', 'playable quest list cap (c5-*-jobs blocker level-above-list-cap)'),
]
DATA_CHECKS = [  # (path, json pointer as list, kind of measurement)
    ('data/original-client/level-health.json', ['levelHp'], 'len'),
    ('data/original-client/level-health.json', ['levelMain'], 'len'),
    ('data/original-client/level-health.json', ['levelSub'], 'len'),
    ('data/original-client/level-health.json', ['hpPerVit', 'tank'], 'len'),
    ('data/original-client/level-health.json', ['originalDamagePerPotency', 'k', 'BLM'], 'len'),
    ('data/original-client/level-health.json', ['originalDamagePerPotency', 'weaponDamage', 'BLM'], 'len'),
    ('data/original-client/level-health.json', ['maxHp'], 'keys'),
    ('data/original-client/monster-hp-v3.json', ['maxHpByLevel'], 'len'),
    ('data/original-client/monster-hp-v2.json', ['maxHpByLevel'], 'len'),
    ('data/original-client/quests/quest-exp.json', ['expToNext'], 'len'),
    ('data/original-client/thm-progression.json', ['levelRange'], 'value'),
    ('data/original-client/thm-progression.json', ['levels'], 'len'),
    ('data/original-client/thm-progression.json', ['classJobs'], 'keys'),
    ('data/original-client/trait-damage.json', ['jobs'], 'keys'),
    ('data/original-client/items/starter-and-progression.json', ['levels'], 'value'),
]


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def dump(o, name):
    p = DST / name
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
        f.write('\n')


def stage_of(level):
    for lo, hi, key, _ in STAGES:
        if lo <= level <= hi:
            return key
    return None


def fp(sheet):
    return [{'file': os.path.basename(x['path']), 'bytes': x['bytes'], 'sha256': x['sha256']} for x in sheet.sources]


def get(o, ptr):
    for k in ptr:
        o = o[k]
    return o


# ------------------------------------------------------------------ sheets
pg = read_sheet(EXD, 'ParamGrow')
assert len(pg.columns) == len(PG_NAMES)
cj = read_sheet(EXD, 'ClassJob')
act = read_sheet(EXD, 'Action', SCH)
tr = read_sheet(EXD, 'Trait', SCH)
cfc = read_sheet(EXD, 'ContentFinderCondition', EXDS)
gen = load(ROOT / 'data/jobs/generated/index.json')
JOBS = [j for j in gen['jobs']]
BYABBR = {j['abbr']: j for j in JOBS}
BYID = {j['id']: j for j in JOBS}


def cjv(row, off):
    return [row[c['name']] for c in cj.columns if c['offset'] == off][0]


# ------------------------------------------------------------------ 1 ParamGrow 1..100
qexp = load(ROOT / 'data/original-client/quests/quest-exp.json')
lh = load(ROOT / 'data/original-client/level-health.json')
rows = []
for lv in range(1, 101):
    vals = list(pg.rows[lv].values())
    rows.append(dict({'level': lv, 'stage': stage_of(lv) or 'arr'}, **dict(zip(PG_NAMES, vals))))
beyond = sorted(r for r in pg.rows if r > 100)
cap_actions = max(r['ClassJobLevel'] for r in act.rows.values() if r['IsPlayerAction'] and not r['IsPvP'])
cap_traits = max(r['Level'] for r in tr.rows.values())
dump({
    'schema': 'e27-level-cap-paramgrow/1', 'lane': LANE,
    'source': {'sheet': 'ParamGrow', 'files': fp(pg),
               'columnNames': 'xivdev EXDSchema ParamGrow.yml field order = physical offset order (copy: work/world-evidence-pack/v2/research_completion/combat_stats/schema7_3/ParamGrow.yml); names INFERRED, values MEASURED',
               'columns': [{'col': c['sourceColumn'], 'offset': c['offset'], 'type': c['type'], 'name': n} for c, n in zip(pg.columns, PG_NAMES)]},
    'use': {'ExpToNext': 'EXP from L to L+1 (original curve; the rules keep the project curve 100 x L and convert, RunService.CareerExperienceToNext)',
            'BaseSpeed': 'SUB(L): client cast-time reference and the sub-stat base (level_packets.py: MEASURED read 0x895a6d)',
            'LevelModifier': 'DIV(L): client cast-time divisor (MEASURED read 0x895a80); equal to SUB for 1..50, diverges from 51',
            'ScaledQuestXP/QuestExpModifier': 'quest EXP formula inputs (original-front-quest-exp-v1)',
            'ItemLevelSync': 'item level of the level sync at L (name INFERRED; used for gear sync, not modelled)',
            'HpModifier': 'NOT player HP (level-health.json disagreement note); unused here'},
    'cap': {'maxActionClassJobLevel': cap_actions, 'maxTraitLevel': cap_traits,
            'derivedCap': max(cap_actions, cap_traits),
            'rowsBeyondCap': {'count': len(beyond), 'first': beyond[0] if beyond else None, 'last': beyond[-1] if beyond else None,
                              'status': 'OPEN: meaning of ParamGrow rows above the player cap is not established; ExpToNext at 100 is non-zero, so the sheet itself does not mark the cap'}},
    'rows': rows,
}, 'paramgrow.json')

# quest-exp 1..100 in the shape of data/original-client/quests/quest-exp.json (drop-in candidate; HOOKS.md)
q100 = {k: v for k, v in qexp.items() if k not in ('expToNext', 'scaledQuestXp', 'questExpModifier', 'levels')}
q100.update({'schema': qexp['schema'], 'levels': '1..100', 'lane': LANE,
             'note': 'same columns as quest-exp.json (ParamGrow 0/6/14) extended to 1..100; rows 1..60 equal the current file (checker)',
             'expToNext': [r['ExpToNext'] for r in rows], 'scaledQuestXp': [r['ScaledQuestXP'] for r in rows],
             'questExpModifier': [r['QuestExpModifier'] for r in rows]})
dump(q100, 'quest-exp-1-100.json')

# ------------------------------------------------------------------ 2 stat growth: level modifiers (T1 SUB/DIV, T3 MAIN/HP/K/slope)
mods = []
for lv in range(1, 101):
    r = rows[lv - 1]
    e = {'level': lv, 'sub': r['BaseSpeed'], 'div': r['LevelModifier'], 'subDivTier': 'MEASURED (ParamGrow)'}
    if lv <= 50:
        e.update({'main': lh['levelMain'][lv - 1], 'levelHp': lh['levelHp'][lv - 1], 'kTank': lh['hpPerVit']['tank'][lv - 1],
                  'kOther': lh['hpPerVit']['other'][lv - 1], 'mainTier': 'as level-health.json (existing; T3 + INFERRED rescale)'})
    if lv in GEAR_PLANNER:
        g = GEAR_PLANNER[lv]
        e.update({'main': g[0], 'levelHp': g[3], 'kTank': g[4], 'kOther': g[5], 'atkSlopeTank': g[6], 'atkSlopeOther': g[7],
                  'mainTier': 'REFERENCE T3 xiv-gear-planner LEVEL_STATS', 'referenceSubDivAgree': g[1] == r['BaseSpeed'] and g[2] == r['LevelModifier']})
    if 'main' not in e:
        e.update({'main': None, 'levelHp': None, 'kTank': None, 'kOther': None, 'mainTier': 'OPEN (no local or fetched source; not interpolated)'})
    mods.append(e)
dump({'schema': 'e27-level-cap-level-mods/1', 'lane': LANE,
      'sources': {'subDiv': 'TC ParamGrow BaseSpeed/LevelModifier (paramgrow.json)',
                  'reference': {'url': 'https://raw.githubusercontent.com/xiv-gear-planner/gear-planner/master/packages/xivmath/src/xivconstants.ts',
                                'fetched': '2026-12-12', 'table': 'LEVEL_STATS (baseMainStat, baseSubStat, levelDiv, hp, hpScalar tank/other, mainStatPowerMod tank/other)',
                                'licence': 'OPEN (not checked)', 'use': 'values only'},
                  'lv1to50': 'data/original-client/level-health.json (levelMain/levelHp/hpPerVit)'},
      'open': 'MAIN, LevelHP, K and the fATK slope for 51-59, 61-69, 71-79, 81-89, 91-99 (45 levels) have no source; the T3 table only lists 50/60/70/80/90/100',
      'levels': mods}, 'level-mods.json')

# ClassJob modifiers for every combat job
cjrows = []
for j in JOBS:
    row = cj.rows[j['id']]
    cjrows.append({'id': j['id'], 'abbr': cjv(row, 4), 'name': cjv(row, 0), 'role': j['role'], 'parentId': cjv(row, 96),
                   'startingLevel': cjv(row, 101), 'expArrayIndex': cjv(row, 104), 'classJobCategory': cjv(row, 90),
                   'unlockQuest': cjv(row, 24), 'isLimitedJob': j['isLimitedJob'],
                   'modifiers': {'HP': cjv(row, 56), 'MP': cjv(row, 58), 'STR': cjv(row, 60), 'VIT': cjv(row, 62), 'DEX': cjv(row, 64),
                                 'INT': cjv(row, 66), 'MND': cjv(row, 68), 'PIE': cjv(row, 70)},
                   'inThmProgression': str(j['id']) in load(ROOT / 'data/original-client/thm-progression.json')['classJobs'],
                   'inLevelHealth': cjv(row, 4) in lh['classJobHpModifier']})
dump({'schema': 'e27-level-cap-classjob/1', 'lane': LANE,
      'source': {'sheet': 'ClassJob', 'files': fp(cj),
                 'offsets': 'Name@0 Abbreviation@4 UnlockQuest@24 modifiers HP@56 MP@58 STR@60 VIT@62 DEX@64 INT@66 MND@68 PIE@70 '
                            'ClassJobCategory@90 parent@96 StartingLevel@101 ExpArrayIndex@104 (level_packets.py offsets, value-checked; parent@96 and '
                            'UnlockQuest@24 by value check here: PLD->1, BLM->7, GNB->37, PCT->42; INFERRED names)'},
      'formula': 'attribute(L) = floor(MAIN(L) x modifier / 100) + tribe (existing rule, PlayerStatPipeline); only MAIN depends on L',
      'jobs': cjrows}, 'classjob.json')

# ------------------------------------------------------------------ 3 traits 51..100 (+ damage-up family)
td = load(ROOT / 'data/original-client/trait-damage.json')
dmg_names = sorted({t['name'] for v in td['jobs'].values() for t in v})
traits = []
for tid, t in sorted(tr.rows.items()):
    if t['ClassJob'] in BYID and 51 <= t['Level'] <= 100 and t['Name']:
        traits.append({'traitId': tid, 'name': t['Name'], 'job': BYID[t['ClassJob']]['abbr'], 'level': t['Level'], 'stage': stage_of(t['Level']),
                       'value': t['Value'], 'quest': t['Quest'], 'damageUpFamily': t['Name'] in dmg_names})
dmg_all = {}
for tid, t in sorted(tr.rows.items()):
    if t['ClassJob'] in BYID and t['Name'] in dmg_names and t['Level'] > 0:
        dmg_all.setdefault(BYID[t['ClassJob']]['abbr'], []).append({'trait': tid, 'name': t['Name'], 'level': t['Level'], 'percent': t['Value']})
dump({'schema': 'e27-level-cap-traits/1', 'lane': LANE, 'source': {'sheet': 'Trait', 'files': fp(tr)},
      'note': 'Trait rows of the 31 combat jobs (own ClassJob only; a job also inherits its base class rows) at Lv51-100. Effects are not assessed except the '
              'damage-up family: names already used by trait-damage.json; percent = Trait.Value as there (MEASURED column, rule INFERRED for jobs not in trait-damage.json).',
      'damageUpNames': dmg_names, 'traitDamageAllJobs': dmg_all,
      'jobsMissingFromTraitDamage': sorted(set(dmg_all) - set(td['jobs']) - {j['abbr'] for j in JOBS if j['isLimitedJob']}),
      'counts': {s[2]: sum(1 for t in traits if t['stage'] == s[2]) for s in STAGES}, 'traits': traits}, 'traits.json')

# ------------------------------------------------------------------ 4 abilities: reverse scan against the lane tables
sheet_rows = {}
for aid, a in act.rows.items():
    if not a['IsPlayerAction'] or a['IsPvP'] or not (51 <= a['ClassJobLevel'] <= 100) or not a['Name']:
        continue
    for j in JOBS:
        if j['isLimitedJob']:
            continue
        if a['ClassJob'] == j['id'] or (j['parentId'] and a['ClassJob'] == j['parentId']):
            sheet_rows.setdefault(j['abbr'], {})[aid] = (a['ClassJobLevel'], a['Name'])
lanes = {}
if ABIL:
    for lo, hi, key, _ in STAGES:
        d = ABIL / 'data/original-client' / ('e27-%s-abilities' % key)
        if not any(p.name != 'index.json' for p in d.glob('*.json')):
            raise SystemExit('OPEN: missing ability tables for ' + key)
        for p in sorted(d.glob('*.json')):
            if p.name == 'index.json':
                continue
            o = load(p)
            ids = [r.get('actionId', r.get('id')) for r in (o.get('rows') or o.get('actions') or [])]
            tids = [r.get('traitId', r.get('id')) for r in (o.get('traits') or [])]
            lanes.setdefault(p.stem, {})[key] = {'file': 'data/original-client/e27-%s-abilities/%s' % (key, p.name),
                                                 'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'actionIds': sorted(set(ids)), 'traitIds': sorted(set(tids))}
per_job = {}
for j in JOBS:
    if j['isLimitedJob'] or j['parentId'] is None and j['abbr'] in ('GLA', 'PGL', 'MRD', 'LNC', 'ARC', 'CNJ', 'THM', 'ACN', 'ROG'):
        continue
    ab = j['abbr']
    srows = sheet_rows.get(ab, {})
    lt = lanes.get(ab, {})
    band = {s[2]: sorted(a for a, (lv, _) in srows.items() if stage_of(lv) == s[2]) for s in STAGES}
    entry = {'startingLevel': j['startingLevel'], 'sheetRowsByStage': {k: len(v) for k, v in band.items()}}
    if ABIL:
        where = {}
        for k, t in lt.items():
            for a in t['actionIds']:
                where.setdefault(a, []).append(k)
        entry['laneTables'] = {k: {'file': t['file'], 'sha256': t['sha256'], 'actions': len(t['actionIds']), 'traits': len(t['traitIds'])} for k, t in sorted(lt.items())}
        entry['missing'] = sorted([{'actionId': a, 'name': srows[a][1], 'level': srows[a][0]} for a in srows if a not in where], key=lambda x: (x['level'], x['actionId']))
        entry['outOfBand'] = sorted([{'actionId': a, 'level': srows[a][0], 'in': where[a]} for a in srows if a in where and stage_of(srows[a][0]) not in where[a]], key=lambda x: x['actionId'])
        entry['overlap'] = sorted([{'actionId': a, 'in': v} for a, v in where.items() if len(v) > 1], key=lambda x: x['actionId'])
        entry['extraNotSheetJobRow'] = len([a for a in where if a not in srows])
    per_job[ab] = entry
dump({'schema': 'e27-level-cap-abilities-index/1', 'lane': LANE,
      'note': 'Index only: the tables stay in lanes c5-hw-jobs, c5-sb-jobs, c5-shb-jobs (FINAL/c5-shb-jobs-final.patch), c5-ew-jobs, c5-dt-jobs. Values are the TC 7.3 '
              'sheet per level band, not the kit each expansion had. Sheet rows = Action IsPlayerAction, not IsPvP, ClassJobLevel 51..100, ClassJob = job or its base class '
              '(role actions are ClassJob 0/-1 and not counted). missing = a sheet row no lane lists; outOfBand = listed only in a lane of another band '
              '(e.g. a job introduced later lists its start kit); overlap = listed by two lanes.',
      'source': {'sheet': 'Action', 'files': fp(act), 'adaptation': act.adaptation},
      'laneTablesRead': bool(ABIL),
      'totals': {'sheetRows': sum(len(v) for v in sheet_rows.values()),
                 'missing': sum(len(v.get('missing', [])) for v in per_job.values()),
                 'overlap': sum(len(v.get('overlap', [])) for v in per_job.values())} if ABIL else None,
      'jobs': per_job}, 'abilities-index.json')

# ------------------------------------------------------------------ 5 gauges per stage (gauge-wire client gates + resources.json gains)
gw = load(ROOT / 'data/original-client/gauge-wire.json')
res = load(ROOT / 'data/jobs/generated/resources.json')
gauges = []
pat = re.compile(r'(Trait|Action) (\d+) (\S+) \(Lv(\d+)')
for c in gw['classes']:
    gates = []
    for g in c.get('registered_traits', []) + c.get('registered_actions', []) + c.get('client_gates', []):
        for kind, rid, name, lv in pat.findall(g):
            sheet = tr if kind == 'Trait' else act
            row = sheet.rows.get(int(rid))
            okname = row is not None and row['Name'] == name
            oklv = row is not None and (row['Level'] if kind == 'Trait' else row['ClassJobLevel']) == int(lv)
            e = {'kind': kind, 'id': int(rid), 'name': name, 'level': int(lv), 'stage': stage_of(int(lv)) or 'arr', 'sheetAgrees': okname and oklv}
            if e not in gates:
                gates.append(e)
    named = []
    for ab in c['abbr']:
        for r in res['jobs'].get(ab, {}).get('resources', []):
            lvls = [x['fromLevel'] for x in r.get('gains', []) + r.get('spends', []) if isinstance(x.get('fromLevel'), int)]
            named.append({'job': ab, 'resource': r['resource'], 'firstLevelInText': min(lvls) if lvls else None,
                          'stage': (stage_of(min(lvls)) or 'arr') if lvls else None, 'provenBy': r.get('provenBy')})
    gauges.append({'abbr': c['abbr'], 'classjobs': c['classjobs'], 'fields': [f['name'] for f in c.get('fields', [])],
                   'gates': sorted(gates, key=lambda x: (x['level'], x['id'])), 'resources': named,
                   'stagesTouched': sorted({g['stage'] for g in gates} | {r['stage'] for r in named if r['stage']})})
dump({'schema': 'e27-level-cap-gauges/1', 'lane': LANE,
      'sources': {'gaugeWire': 'data/original-client/gauge-wire.json (static exe analysis; engineering only)', 'resources': 'data/jobs/generated/resources.json (gain/spend text, TC 7.3 descriptions)'},
      'note': 'Stage = band of the 7.3 unlock level of the trait/action that the client gauge filler reads, or of the first action text that gains/spends the resource. '
              'Which expansion first added a gauge is INFERRED from that level only (the level a mechanic had in its own expansion is not in local data).',
      'noGauge': gw['no_gauge_class'], 'classes': gauges}, 'gauges.json')

# ------------------------------------------------------------------ 6 level sync (ContentFinderCondition)
duty_files = {}
for p in sorted((ROOT / 'data/original-client/duties').glob('cfc-*.json')):
    o = load(p)
    duty_files[int(p.stem.split('-')[1])] = o['duty'].get('levelSync') if isinstance(o.get('duty'), dict) else None
syncs = []
for rid, r in sorted(cfc.rows.items()):
    if r['ClassJobLevelSync'] > 0 and r['Name']:
        syncs.append({'cfc': rid, 'name': r['Name'], 'levelRequired': r['ClassJobLevelRequired'], 'levelSync': r['ClassJobLevelSync'],
                      'itemLevelRequired': r['ItemLevelRequired'], 'itemLevelSync': r['ItemLevelSync'], 'contentType': r['ContentType'],
                      'stage': stage_of(r['ClassJobLevelSync']) or 'arr'})
dump({'schema': 'e27-level-cap-duty-sync/1', 'lane': LANE,
      'source': {'sheet': 'ContentFinderCondition', 'files': fp(cfc), 'columnNames': 'xivdev EXDSchema ContentFinderCondition.yml (98 fields = 98 columns)'},
      'existingRule': 'RunService.EnterFieldRun levelCap = ClassJobLevelSync: level min(level, sync) (E24); item level sync not modelled',
      'crossCheck': {str(k): v for k, v in duty_files.items()},
      'counts': {k: sum(1 for s in syncs if s['stage'] == k) for k in ['arr'] + [s[2] for s in STAGES]},
      'duties': syncs}, 'duty-sync.json')

# ------------------------------------------------------------------ 7 cap-50 inventory
inv = []
for path, rx, kind, note in CAP_PATTERNS:
    p = ROOT / path
    lines = p.read_text('utf-8-sig').split('\n') if p.exists() else []
    hits = [i + 1 for i, l in enumerate(lines) if re.search(rx, l)]
    inv.append({'file': path, 'pattern': rx, 'kind': kind, 'note': note, 'lines': hits})
datas = []
for path, ptr, kind in DATA_CHECKS:
    o = get(load(ROOT / path), ptr)
    v = len(o) if kind in ('len', 'keys') else o
    datas.append({'file': path, 'pointer': '/'.join(ptr), 'kind': kind, 'value': v})
cov = {}
for sub, glob in (('curated kits', 'data/jobs/curated/*.kit.json'), ('strategies', 'data/jobs/strategies/*.json'),
                  ('spec-rotations', 'data/jobs/spec-rotations/*.json'), ('progression', 'data/original-client/progression/*.json')):
    files = sorted(ROOT.glob(glob))
    e = {'files': len(files), 'jobs': sorted(f.name.split('.')[0].upper() for f in files)}
    if sub in ('strategies', 'spec-rotations'):
        e['maxToLevel'] = {f.name.split('.')[0].upper(): max([b.get('toLevel', 0) for b in load(f).get('brackets', [])] or [0]) for f in files}
    if sub == 'progression':
        e['levelRange'] = {f.stem: load(f).get('levelRange') for f in files}
    cov[sub] = e
combat_jobs = sorted(j['abbr'] for j in JOBS if not j['isLimitedJob'])
cov['jobsWithoutCuratedKit'] = sorted(set(combat_jobs) - set(cov['curated kits']['jobs']))
dump({'schema': 'e27-level-cap-inventory/1', 'lane': LANE,
      'summary': 'src/Reimagined.Combat has no literal level-50 cap; its caps are implicit (data tables that stop at 50 and clamp, and kits/strategies that exist only for the 19 ARR classes and jobs). '
                 'The rules career cap is already 100 (RunService). The literal 50s are in OriginalFront (4 clamps), PlayerStatPipeline (slope), level_packets.py and build_playable_e25d.py.',
      'code': inv, 'data': datas, 'coverage': cov}, 'inventory.json')

# ------------------------------------------------------------------ 8 staged plan
ab_idx = load(DST / 'abilities-index.json')
tr_idx = load(DST / 'traits.json')
plan = []
for lo, hi, key, label in STAGES:
    # jobs with StartingLevel > 1 whose first lane ability table is this stage (MEASURED from the lane tables when read)
    new_jobs = sorted(ab for ab, v in ab_idx['jobs'].items() if v['startingLevel'] > 1 and v.get('laneTables')
                      and [s[2] for s in STAGES if s[2] in v['laneTables']][0] == key)
    lvm = [m for m in mods if lo <= m['level'] <= hi]
    plan.append({'stage': key, 'cap': hi, 'expansion': label, 'levels': [lo, hi],
                 'jobsStartingAtPreviousCap': sorted(j['abbr'] for j in JOBS if j['startingLevel'] == lo - 1 and not j['isLimitedJob']),
                 'jobsWhoseFirstLaneTableIsThisStage': new_jobs,
                 'paramGrowRows': hi - lo + 1, 'expToNextSum': sum(rows[l - 1]['ExpToNext'] for l in range(lo, hi + 1)),
                 'statLevelsWithSource': [m['level'] for m in lvm if m['main'] is not None],
                 'statLevelsOpen': [m['level'] for m in lvm if m['main'] is None],
                 'sheetActionRows': sum(v['sheetRowsByStage'][key] for v in ab_idx['jobs'].values()),
                 'traitRows': tr_idx['counts'][key],
                 'dutiesSyncedInStage': load(DST / 'duty-sync.json')['counts'][key],
                 'gaugeClassesTouched': sorted('/'.join(g['abbr']) for g in load(DST / 'gauges.json')['classes'] if key in g['stagesTouched']),
                 'abilityLane': 'c5-%s-jobs' % key})
dump({'schema': 'e27-level-cap-stages/1', 'lane': LANE,
      'note': 'Counts are data presence. Order of work per stage is in the lane HOOKS.md; nothing here is a rule or a client measurement.',
      'stages': plan}, 'stages.json')
print('wrote', DST)
