"""Read-only checker for data/original-client/e27-hw-abilities (lane c5-hw-jobs, E27).

Usage: python -I -B -X utf8 check_hw_abilities.py [repo root [lane folder]]      exit 0 = no problem, 1 = problems printed

For every row of the 13 per-job tables it re-reads the installed TC Action sheet (tools/job_audit/local_excel.read_sheet) and compares
name, ClassJobLevel, Cast100ms, Recast100ms, PrimaryCostType/Value (and the derived mp), CooldownGroup, MaxCharges, Range, UnlockLink, IsRoleAction and
IsPlayerAction. It also re-derives, from data/jobs/generated/<job>/actions.json, that the row set is exactly the in-range, non-limit-break actions of the job
(existing jobs Lv51-60, MCH/DRK/AST Lv1-60), re-derives the combat.implemented flag from the catalog manifest + kit levelBindings, checks the unlock-quest
names against the Quest sheet, the potency brackets against the generated brackets and the counts in index.json.
If the TC sheet folder is absent the sheet checks are reported as SKIPPED (not passed).
"""
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parents[2]
FOLDER = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else HERE
EXD = Path(os.environ.get('HW_EXD') or os.environ.get('E27_TC_EXD') or ROOT.parent / 'FINAL FANTASY XIV TC/素材提取/named_tables/exd')
JOBS = ['PLD', 'MNK', 'WAR', 'DRG', 'BRD', 'WHM', 'BLM', 'SMN', 'SCH', 'NIN', 'MCH', 'DRK', 'AST']
NEW = {'MCH', 'DRK', 'AST'}
errs, notes = [], []


def err(m):
    errs.append(m)


def jl(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


expected = {'index.json', 'check_hw_abilities.py', 'test_check_hw_abilities.py', '__pycache__'} | {j + '.json' for j in JOBS}
for f in os.listdir(FOLDER):
    if f not in expected:
        err('unexpected file in the lane folder: %s' % f)
for f in ['index.json'] + [j + '.json' for j in JOBS]:
    if not (FOLDER / f).exists():
        print('FAIL: %s missing' % f)
        sys.exit(1)

index = jl(FOLDER / 'index.json')
sheet = None
if (EXD / 'Action.exh').exists():
    sys.path.insert(0, str(ROOT / 'tools/job_audit'))
    from local_excel import read_sheet
    ids = set()
    docs = {j: jl(FOLDER / (j + '.json')) for j in JOBS}
    for d in docs.values():
        ids |= {r['actionId'] for r in d['rows']}
    sheet = read_sheet(EXD, 'Action', ROOT / 'tools/job_audit/schemas', row_ids=ids).rows
else:
    docs = {j: jl(FOLDER / (j + '.json')) for j in JOBS}
    notes.append('SKIPPED: Action sheet checks (TC export folder not found: %s)' % EXD)

QUEST = None
if (EXD / 'Quest.exh').exists():
    import hashlib
    sys.path.insert(0, str(ROOT / 'tools/story'))
    import _msq_schema as sheets
    layout = jl(ROOT / 'tools/story/tc-layout.json')['sheets']['Quest']
    if hashlib.sha256(open(EXD / 'Quest.exh', 'rb').read()).hexdigest() == layout['headerSha256']:
        physical = {(k, o): n for n, k, o, _ in sheets.named_columns(EXD, 'Quest', None)[1]}
        col = {physical[tuple(v)]: k for k, v in layout['fields'].items()}
        QUEST = {i: {col[c]: v for c, v in r.items() if c in col} for i, r in sheets.read(EXD, 'Quest', want=set(col)).items()}
    else:
        err('Quest.exh hash differs from tools/story/tc-layout.json')

# catalog / kit (implemented flag)
manifest = jl(ROOT / 'data/jobs/catalog-manifest.json')
CATALOG = defaultdict(list)
for f in manifest['files']:
    for a in jl(ROOT / 'data/jobs' / f).get('abilities', []):
        for aid in a.get('sourceActionIds') or []:
            CATALOG[aid].append((a['id'], a.get('jobIds', [])))

tot = defaultdict(int)
for ab in JOBS:
    d = docs[ab]
    w = ab
    gen = jl(ROOT / ('data/jobs/generated/%s/actions.json' % ab.lower()))
    gj = gen['job']
    lo, hi = (1, 60) if ab in NEW else (51, 60)
    if (d['range']['fromLevel'], d['range']['toLevel']) != (lo, hi) or d['job']['id'] != gj['id'] or d['job']['abbr'] != ab:
        err('%s: range or job header wrong' % w)
    want_ids = sorted(a['id'] for a in gen['actions'] if not a['flags']['limitBreakTier'] and lo <= a['sheet']['unlockLevel'] <= hi and a['sheet']['unlockLevel'] > 0)
    got_ids = sorted(r['actionId'] for r in d['rows'])
    if want_ids != got_ids:
        err('%s: row set differs from the generated in-range actions (missing %s, extra %s)' % (w, sorted(set(want_ids) - set(got_ids)), sorted(set(got_ids) - set(want_ids))))
    kp = ROOT / ('data/jobs/curated/%s.kit.json' % ab.lower())
    kit = jl(kp).get('levelBindings', []) if kp.exists() else []
    gen_by = {a['id']: a for a in gen['actions']}
    for r in d['rows']:
        ww = '%s %d %s' % (ab, r['actionId'], r['name'])
        if not (lo <= r['level'] <= hi):
            err('%s: level %d outside %d-%d' % (ww, r['level'], lo, hi))
        if ab not in NEW and r['bracket'] != 'hw-51-60':
            err('%s: bracket %s' % (ww, r['bracket']))
        if (r['level'] >= 51) != (r['bracket'] == 'hw-51-60'):
            err('%s: bracket %s disagrees with level %d' % (ww, r['bracket'], r['level']))
        # implemented flag
        kit_b = [b['abilityId'] for b in kit if b['actionId'] == r['actionId']]
        cat_mine = [a for a, j in CATALOG.get(r['actionId'], []) if ab in j]
        impl = bool(kit_b) or bool(cat_mine)
        if r['combat']['implemented'] != impl:
            err('%s: combat.implemented %s differs from the catalog/kit derivation (%s)' % (ww, r['combat']['implemented'], impl))
        if sorted(c['abilityId'] for c in r['combat']['catalogAbilities']) != sorted(cat_mine):
            err('%s: catalogAbilities differ from the manifest catalog' % ww)
        if sorted(r['combat']['kitLevelBindings']) != sorted(kit_b):
            err('%s: kitLevelBindings differ from %s' % (ww, kp.name))
        # potency brackets vs generated
        g = gen_by[r['actionId']]
        for key, lvl in (('potencyAtUnlockBracket', r['level']), ('potencyAtLv60Bracket', 60)):
            br = [b for b in g['parsed']['levelBrackets'] if b['fromLevel'] <= lvl <= b['toLevel']]
            if bool(br) != bool(r[key]):
                err('%s: %s presence differs from the generated brackets' % (ww, key))
            elif br and (br[0]['fromLevel'], br[0]['toLevel']) != (r[key]['fromLevel'], r[key]['toLevel']):
                err('%s: %s bracket range differs' % (ww, key))
        # sheet
        if sheet is not None:
            raw = sheet.get(r['actionId'])
            if raw is None:
                err('%s: not in the Action sheet' % ww)
                continue
            exp = {'name': raw['Name'], 'level': raw['ClassJobLevel'], 'castSeconds': raw['Cast100ms'] / 10.0, 'recastSeconds': raw['Recast100ms'] / 10.0,
                   'cooldownGroup': raw['CooldownGroup'], 'maxCharges': raw['MaxCharges'], 'range': raw['Range'], 'roleAction': raw['IsRoleAction'],
                   'playerAction': raw['IsPlayerAction']}
            for k, v in exp.items():
                if r[k] != v:
                    err('%s: %s %r != sheet %r' % (ww, k, r[k], v))
            if (r['cost']['type'], r['cost']['rawValue']) != (raw['PrimaryCostType'], raw['PrimaryCostValue']):
                err('%s: cost differs from the sheet' % ww)
            if ('mp' in r['cost']) != (raw['PrimaryCostType'] == 3) or ('mp' in r['cost'] and r['cost']['mp'] != raw['PrimaryCostValue'] * 100):
                err('%s: mp field wrong' % ww)
            if r['gcd'] != (raw['CooldownGroup'] == 58 or raw['AdditionalCooldownGroup'] == 58):
                err('%s: gcd flag wrong' % ww)
            ql = raw['UnlockLink']
            if bool(ql) != bool(r['unlockQuest']) or (ql and r['unlockQuest']['id'] != ql):
                err('%s: unlockQuest differs from Action.UnlockLink %s' % (ww, ql))
            elif ql and QUEST is not None and r['unlockQuest']['name'] != QUEST[ql]['Name']:
                err('%s: unlock quest name %r != Quest sheet %r' % (ww, r['unlockQuest']['name'], QUEST[ql]['Name']))
    c = d['counts']
    if (c['rows'], c['implemented'], c['questGranted'], c['traits']) != (len(d['rows']), sum(1 for r in d['rows'] if r['combat']['implemented']),
                                                                           sum(1 for r in d['rows'] if r['unlockQuest']), len(d['traits'])):
        err('%s: counts differ from the rows' % w)
    for t in d['traits']:
        if not (lo <= t['level'] <= hi):
            err('%s: trait %s level outside range' % (w, t['name']))
    ij = next(j for j in index['jobs'] if j['abbr'] == ab)
    if (ij['rows'], ij['implemented']) != (c['rows'], c['implemented']):
        err('%s: index.json differs from the table' % w)
    for k in ('rows', 'implemented', 'questGranted', 'traits'):
        tot[k] += c[k]
for k in ('rows', 'implemented', 'questGranted', 'traits'):
    if index['totals'][k] != tot[k]:
        err('index totals %s %d != %d' % (k, index['totals'][k], tot[k]))
if index.get('generatedVsSheetMismatches'):
    err('builder recorded generated-vs-sheet mismatches: %s' % index['generatedVsSheetMismatches'])

for n in notes:
    print('note:', n)
if errs:
    for m in errs[:60]:
        print('FAIL:', m)
    print('%d problem(s)' % len(errs))
    sys.exit(1)
print('OK: %d jobs, %d rows checked%s' % (len(JOBS), tot['rows'], '' if sheet is not None else ' (sheet checks skipped)'))
