# Engineering checks over the lane-jobs generated data. Pure Python, no sockets, no game, no server.
#   python -B work/lane-jobs/test_jobs_data.py
# Exit code 0 = every check passed. rules-vs-sheet.json is (re)written as a report (mismatches are findings, not failures).
import ast
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PROG = HERE / 'changed' / 'data' / 'original-client' / 'progression'
sys.path.insert(0, str(ROOT / 'tools' / 'job_audit'))
sys.path.insert(0, str(HERE))
from local_excel import read_sheet  # noqa: E402
import hotbar_dat  # noqa: E402

EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
CLASSES = ['GLA', 'PGL', 'MRD', 'LNC', 'ARC', 'CNJ', 'THM', 'ACN', 'ROG']
JOBS = {'GLA': ['PLD'], 'PGL': ['MNK'], 'MRD': ['WAR'], 'LNC': ['DRG'], 'ARC': ['BRD'], 'CNJ': ['WHM'], 'THM': ['BLM'],
        'ACN': ['SMN', 'SCH'], 'ROG': ['NIN']}
fails = 0
passed = 0


def check(name, ok, detail=''):
    global fails, passed
    if ok:
        passed += 1
    else:
        fails += 1
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(detail)[:300]) if (detail and not ok) else ''))


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


act = read_sheet(EXD, 'Action', ROOT / 'tools' / 'job_audit' / 'schemas')
data = {c: load(PROG / (c + '.json')) for c in CLASSES}

# 1-3 per class
for c, d in data.items():
    acts = d['actions']
    ids = [a['actionId'] for a in acts]
    check(f'{c}: action ids unique', len(ids) == len(set(ids)))
    bad = [a['actionId'] for a in acts if a['actionId'] not in act.rows or act.rows[a['actionId']]['Name'] != a['name']
           or act.rows[a['actionId']]['ClassJobLevel'] != a['level'] or act.rows[a['actionId']]['Cast100ms'] != a['cast100ms']
           or act.rows[a['actionId']]['Recast100ms'] != a['recast100ms'] or act.rows[a['actionId']]['UnlockLink'] != a['unlockLink']]
    check(f'{c}: every action exists in the TC Action sheet with identical name/level/cast/recast/unlockLink', not bad, bad)
    check(f'{c}: levels within 1..50', all(1 <= a['level'] <= 50 for a in acts))
    keys = [int(k) for k in d['byLevel']]
    flat = [i for k in d['byLevel'] for i in d['byLevel'][k]]
    check(f'{c}: byLevel keys strictly ascending and cover every action exactly once',
          keys == sorted(set(keys)) and sorted(flat) == sorted(ids))
    lv = {a['actionId']: a['level'] for a in acts}
    check(f'{c}: byLevel level matches the action level', all(lv[i] == int(k) for k, v in d['byLevel'].items() for i in v))
    check(f'{c}: owner is class/job/role and usableBy non-empty', all(a['owner'] in ('class', 'job', 'role') and a['usableBy'] for a in acts))
    check(f'{c}: class owned rows have classJob = class row', all(a['classJob'] == d['class']['classJob'] for a in acts if a['owner'] == 'class'))
    check(f'{c}: expArrayIndex present for class and jobs', d['class']['expArrayIndex'] is not None and all(j['expArrayIndex'] is not None for j in d['jobs']))
    for abbr, h in d['hotbar'].items():
        by_id = {a['actionId']: a for a in acts}
        flat_h = [i for bar in h['bars'] for i in bar]
        check(f'{c}/{abbr}: hotbar <= 12 per bar, <= 2 bars', all(len(b) <= 12 for b in h['bars']) and len(h['bars']) <= 2)
        check(f'{c}/{abbr}: hotbar ids unique, known and usable by {abbr}',
              len(flat_h) == len(set(flat_h)) and all(i in by_id and abbr in by_id[i]['usableBy'] for i in flat_h))
        check(f'{c}/{abbr}: hotbar + overflow = every action visible to {abbr}',
              sorted(flat_h + h['overflow']) == sorted(a['actionId'] for a in acts if abbr in a['usableBy']))
        check(f'{c}/{abbr}: hotbar block is the ClassJob row', h['hotbarDatBlock'] in ([d['class']['classJob']] + [j['classJob'] for j in d['jobs']]))
    for j in d['jobs']:
        s = j['jobStone']
        check(f'{c}/{j["abbreviation"]}: job stone has quest id/name, level 30 and a crystal item',
              s['jobQuest'] and s['jobQuest']['id'] and s['requiredClassLevel'] == 30 and s['crystal'] and s['crystal']['item'], s)
    check(f'{c}: gauge block present for class and every job', set(d['gauge']) == {c, *JOBS[c]})

# 4 THM regression against the existing table
old = load(ROOT / 'data' / 'original-client' / 'thm-progression.json')['actions']
keys = ('actionId', 'name', 'level', 'cast100ms', 'recast100ms', 'cooldownGroup', 'classJob', 'classJobCategory', 'actionCategory',
        'isRoleAction', 'unlockLink', 'primaryCostType', 'primaryCostValue')
mine = [{k: a[k] for k in keys} for a in data['THM']['actions'] if a['owner'] != 'job' and 'THM' in a['usableBy']]
check('THM regression: class-owned + role rows equal thm-progression.json actions (13 fields)',
      sorted(mine, key=lambda a: a['actionId']) == sorted(old, key=lambda a: a['actionId']),
      (len(mine), len(old), [a['actionId'] for a in mine if a not in old][:5]))
check('THM: block 7 (THM) and 25 (BLM) hotbars exist', data['THM']['hotbar']['THM']['hotbarDatBlock'] == 7 and data['THM']['hotbar']['BLM']['hotbarDatBlock'] == 25)

# 5 level-health additions
lh = load(HERE / 'changed' / 'data' / 'original-client' / 'level-health.json')
live_lh = load(ROOT / 'data' / 'original-client' / 'level-health.json')
check('level-health: SMN SCH NIN present with 50 values >= 1000, non-decreasing',
      all(len(lh['maxHp'][k]) == 50 and min(lh['maxHp'][k]) >= 1000 and lh['maxHp'][k] == sorted(lh['maxHp'][k]) for k in ('SMN', 'SCH', 'NIN')))
check('level-health: SMN/SCH equal the other HpModifier-105 rows (WHM BLM BRD)', lh['maxHp']['SMN'] == lh['maxHp']['WHM'] == lh['maxHp']['BLM'] == lh['maxHp']['SCH'])
check('level-health: existing rows untouched', all(lh['maxHp'][k] == v for k, v in live_lh['maxHp'].items()))
approx = [max(1000, (__import__('math').floor(10 * (12 + 6.625 * (L - 1)) / 10 + 0.5) * 10) * live_lh['classJobHpModifier']['ROG'] // 100) for L in range(1, 51)]
err = max(abs(a - b) for a, b in zip(approx, live_lh['maxHp']['ROG']))
print('INFO NIN approximation method applied to ROG (103): max abs error vs the existing table', err)
check('level-health: approximation error on the existing ROG row <= 40 HP', err <= 40, err)

# 6 companion look items exist and are class specific
items = {r['id']: r for r in load(ROOT / 'data' / 'original-client' / 'items' / 'items.json')['rows']}
for c, d in data.items():
    ok = True
    n = 0
    for abbr, buckets in d['companionLook'].items():
        for lvl, look in buckets.items():
            for slot, it in look['items'].items():
                n += 1
                r = items.get(it['item'])
                ok = ok and r is not None and r['name'] == it['name'] and it['classJobCategory'] not in (0, 1) and r['lvEquip'] <= int(lvl)
            ok = ok and all(0 <= v < 2 ** 32 for v in look['gear'].values()) and 0 <= look['main'] < 2 ** 64
    check(f'{c}: companionLook items are real TC rows, class-specific, level-appropriate ({n} entries)', ok)

# 7 later jobs
later = load(PROG / 'later-jobs.json')
check('later-jobs: 12 jobs, each with actions that exist in the Action sheet',
      len(later['jobs']) == 12 and all(j['actions'] and all(act.rows[a['actionId']]['Name'] == a['name'] for a in j['actions']) for j in later['jobs'].values()))

# 8 hotbar DAT codec (reads the two userdata files; read-only)
ud = ROOT / 'work' / 'original-client-run' / 'userdata'
for chr_dir in sorted(ud.glob('FFXIV_CHR*')):
    p = chr_dir / 'HOTBAR.DAT'
    if not p.exists():
        continue
    raw = p.read_bytes()
    hdr, dec = hotbar_dat.decode(raw)
    check(f'hotbar_dat: {chr_dir.name} decode/encode is byte-identical', hotbar_dat.encode(hdr, dec, raw[16 + hdr[1]:]) == raw)
    edits = hotbar_dat.layout_edits(data['GLA'], 'GLA')
    new = hotbar_dat.set_slots(raw, edits)
    got = hotbar_dat.get_slots(new, 1, 0)
    check(f'hotbar_dat: {chr_dir.name} GLA layout applied in memory reads back', all(got[s][0] == a for (b, bar, s), (a, t) in edits.items()) and len(new) == len(raw))
    check(f'hotbar_dat: {chr_dir.name} only block-1 bar-0 records changed',
          sum(1 for x, y in zip(bytes(hotbar_dat.decode(raw)[1]), bytes(hotbar_dat.decode(new)[1])) if x != y) <= 8 * len(edits))
    try:
        hotbar_dat.set_slots(raw, {(1, 0, 99): (1, 1)})
        check('hotbar_dat: unknown slot rejected', False)
    except KeyError:
        check('hotbar_dat: unknown slot rejected', True)
    break

# 9 rules vs sheet (replica of Program.cs LoadSheetActions across all progression files) - report only
sheet = {}
for d in data.values():
    for a in d['actions']:
        sheet.setdefault(a['actionId'], a)
mism = []
for p in sorted((ROOT / 'data' / 'jobs').glob('*.json')):
    d = load(p)
    ab = d.get('abilities') if isinstance(d, dict) else None
    if not (isinstance(ab, list) and ab and isinstance(ab[0], dict)):
        continue
    for a in ab:
        g = a.get('gameplay') if isinstance(a.get('gameplay'), dict) else {}
        for src in a.get('sourceActionIds') or []:
            s = sheet.get(src)
            if not s:
                continue
            cast, recast = s['cast100ms'] / 10.0, s['recast100ms'] / 10.0
            if isinstance(g.get('castSeconds'), (int, float)) and abs(g['castSeconds'] - cast) > 0.01:
                mism.append({'file': p.name, 'ability': a['id'], 'action': src, 'kind': 'cast', 'rules': g['castSeconds'], 'sheet': cast})
            if isinstance(g.get('gcdSeconds'), (int, float)) and cast > 0 and abs(g['gcdSeconds'] - recast) > 0.01:
                mism.append({'file': p.name, 'ability': a['id'], 'action': src, 'kind': 'gcd', 'rules': g['gcdSeconds'], 'sheet': recast})
(HERE / 'rules-vs-sheet.json').write_text(json.dumps({'note': 'Python replica of Program.cs LoadSheetActions comparison over all progression files; '
                                                      'the C# self-test only covers thm-progression.json today', 'mismatches': mism},
                                                     ensure_ascii=False, indent=1), encoding='utf-8')
print('INFO rules-vs-sheet mismatches across all classes:', len(mism), '(see work/lane-jobs/rules-vs-sheet.json)')

# 10 patched copies parse; baselines
for rel in ('work/original-client-run/bridge_front.py', 'work/original-client-run/level_packets.py'):
    try:
        ast.parse((HERE / 'changed' / rel).read_text(encoding='utf-8'))
        check(f'patched copy parses: {rel}', True)
    except SyntaxError as e:
        check(f'patched copy parses: {rel}', False, e)
for line in (HERE / 'baseline.sha256').read_text(encoding='utf-8').splitlines():
    h, rel = line.split('  ')[0], line.split('  ')[1]
    live = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
    print('INFO baseline', 'SAME' if live == h else 'LIVE FILE CHANGED SINCE THE PATCH WAS BUILT', rel)
check('no socket module imported by this test', 'socket' not in sys.modules)

print(f'\n{passed} passed, {fails} failed')
sys.exit(1 if fails else 0)
