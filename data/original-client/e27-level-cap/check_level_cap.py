"""E27 blocker lane blk-level-cap: checker for data/original-client/e27-level-cap (read-only; writes only into a temp dir it deletes).

Usage: python -I -B -X utf8 check_level_cap.py --root <repo> [--data <dir with the json>] [--abilities <tree with the five c5-*-jobs FINAL patches applied>]
                                               [--strict-inventory] [--negative]
1. Rebuild: runs build_level_cap.py into a temp dir and requires equal parsed JSON (re-derives every value from the TC sheets and repo data).
   Without --abilities the lane-table parts (abilities-index laneTables/missing/overlap, stages jobsWhoseFirstLaneTableIsThisStage) are skipped.
2. Independent anchors (do not trust the builder): ParamGrow ExpToNext 1..60 == quests/quest-exp.json, BaseSpeed/LevelModifier 1..50 ==
   level-health.json levelSub/levelDiv, Lv90 == level-health referenceLevels 90 (400/1900), derived cap == 100; ClassJob PLD 140/100/100/110/95/60/100
   and BLM INT 115 (level_packets.py value check) and the 19 HP/VIT modifiers of level-health.json; ContentFinderCondition levelSync == every
   data/original-client/duties/cfc-*.json; level-mods: T3 SUB/DIV agree with ParamGrow at 50..100, no value at an OPEN level (no interpolation),
   1..50 == level-health.json; quest-exp-1-100 rows 1..60 == quest-exp.json; every gauge gate agrees with the sheet.
3. Inventory: every cap-50 code pattern is still found (report; --strict-inventory makes a missing one fatal).
--negative: mutation cases that must each be caught.
"""
import copy
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

args = sys.argv[1:]


def opt(name, default=None):
    return args[args.index(name) + 1] if name in args else default


ROOT = Path(opt('--root', Path(__file__).resolve().parents[3])).resolve()
HERE = Path(__file__).resolve().parent
DATA = Path(opt('--data', str(HERE))).resolve()
ABIL = opt('--abilities')
NAMES = ['paramgrow.json', 'quest-exp-1-100.json', 'level-mods.json', 'classjob.json', 'traits.json', 'abilities-index.json',
         'gauges.json', 'duty-sync.json', 'inventory.json', 'stages.json']


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def strip_lane(name, o):
    o = copy.deepcopy(o)
    if name == 'abilities-index.json':
        o['laneTablesRead'] = None
        o['totals'] = None
        for v in o['jobs'].values():
            for k in ('laneTables', 'missing', 'outOfBand', 'overlap', 'extraNotSheetJobRow'):
                v.pop(k, None)
    if name == 'stages.json':
        for s in o['stages']:
            s.pop('jobsWhoseFirstLaneTableIsThisStage', None)
    return o


def rebuild():
    tmp = Path(tempfile.mkdtemp(prefix='lvcap-check-'))
    try:
        cmd = [sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / 'build_level_cap.py'), str(ROOT), str(tmp)]
        if ABIL:
            cmd += ['--abilities', ABIL]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
        d = tmp / 'data/original-client/e27-level-cap'
        return {n: load(d / n) for n in NAMES}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def check(D, R):
    err = []
    for n in NAMES:
        a, b = (D[n], R[n]) if ABIL else (strip_lane(n, D[n]), strip_lane(n, R[n]))
        if a != b:
            err.append('rebuild differs: ' + n)
    pg = D['paramgrow.json']
    rows = pg['rows']
    qx = load(ROOT / 'data/original-client/quests/quest-exp.json')
    lh = load(ROOT / 'data/original-client/level-health.json')
    if len(rows) != 100 or [r['level'] for r in rows] != list(range(1, 101)):
        err.append('paramgrow: rows are not 1..100')
    if [r['ExpToNext'] for r in rows[:60]] != qx['expToNext']:
        err.append('paramgrow: ExpToNext 1..60 != quest-exp.json')
    if [r['ScaledQuestXP'] for r in rows[:60]] != qx['scaledQuestXp'] or [r['QuestExpModifier'] for r in rows[:60]] != qx['questExpModifier']:
        err.append('paramgrow: ScaledQuestXP/QuestExpModifier 1..60 != quest-exp.json')
    if [r['BaseSpeed'] for r in rows[:50]] != lh['levelSub'] or [r['LevelModifier'] for r in rows[:50]] != lh['levelDiv']:
        err.append('paramgrow: SUB/DIV 1..50 != level-health.json')
    ref90 = lh['referenceLevels']['90']
    if (rows[89]['BaseSpeed'], rows[89]['LevelModifier']) != (ref90['sub'], ref90['div']):
        err.append('paramgrow: Lv90 SUB/DIV != level-health referenceLevels 90')
    if pg['cap']['derivedCap'] != 100:
        err.append('paramgrow: derived cap is not 100')
    q = D['quest-exp-1-100.json']
    for field, source in [('expToNext', 'ExpToNext'), ('scaledQuestXp', 'ScaledQuestXP'), ('questExpModifier', 'QuestExpModifier')]:
        if q.get(field, [])[:60] != qx[field] or q.get(field) != [r[source] for r in rows]:
            err.append('quest-exp-1-100: ' + field + ' differs from base 1..60 or ParamGrow 1..100')
    if [m['level'] for m in D['level-mods.json']['levels']] != list(range(1, 101)):
        err.append('level-mods: expected 1..100')
    for m in D['level-mods.json']['levels']:
        lv = m['level']
        if 'referenceSubDivAgree' in m and not m['referenceSubDivAgree']:
            err.append('level-mods: T3 SUB/DIV disagree with ParamGrow at %d' % lv)
        if lv > 50 and lv % 10 and any(m.get(k) is not None for k in
                                  ('main', 'levelHp', 'kTank', 'kOther', 'atkSlopeTank', 'atkSlopeOther')):
            err.append('level-mods: value at OPEN level %d (interpolation not allowed)' % lv)
        if lv % 10 == 0 and lv >= 50 and m['main'] is None:
            err.append('level-mods: reference level %d lost' % lv)
        if lv <= 50 and m['main'] != lh['levelMain'][lv - 1]:
            err.append('level-mods: Lv%d MAIN != level-health.json' % lv)
    cj = {j['abbr']: j for j in D['classjob.json']['jobs']}
    pm = cj['PLD']['modifiers']
    if [pm[k] for k in ('HP', 'MP', 'STR', 'VIT', 'DEX', 'INT', 'MND')] != [140, 100, 100, 110, 95, 60, 100] or cj['BLM']['modifiers']['INT'] != 115:
        err.append('classjob: PLD/BLM anchor values wrong')
    for ab, hp in lh['classJobHpModifier'].items():
        if cj[ab]['modifiers']['HP'] != hp or cj[ab]['modifiers']['VIT'] != lh['classJobVitModifier'][ab]:
            err.append('classjob: %s HP/VIT != level-health.json' % ab)
    if len(cj) != 31:
        err.append('classjob: expected 31 combat jobs, got %d' % len(cj))
    ds = D['duty-sync.json']
    sync = {d['cfc']: d['levelSync'] for d in ds['duties']}
    for p in sorted((ROOT / 'data/original-client/duties').glob('cfc-*.json')):
        cid = int(p.stem.split('-')[1])
        if load(p)['duty'].get('levelSync') != sync.get(cid):
            err.append('duty-sync: cfc %d != %s' % (cid, p.name))
    for g in D['gauges.json']['classes']:
        for x in g['gates']:
            if not x['sheetAgrees']:
                err.append('gauges: %s %s %d disagrees with the sheet' % ('/'.join(g['abbr']), x['kind'], x['id']))
    st = D['stages.json']['stages']
    ab = D['abilities-index.json']['jobs']
    for s in st:
        if s['sheetActionRows'] != sum(v['sheetRowsByStage'][s['stage']] for v in ab.values()):
            err.append('stages: %s action count inconsistent' % s['stage'])
        if s['traitRows'] != D['traits.json']['counts'][s['stage']]:
            err.append('stages: %s trait count inconsistent' % s['stage'])
    if ABIL and D['abilities-index.json']['laneTablesRead'] is not True:
        err.append('abilities-index: lane tables not read')
    inv_missing = [c for c in D['inventory.json']['code'] if not c['lines']]
    return err, inv_missing


def main():
    D = {n: load(DATA / n) for n in NAMES}
    R = rebuild()
    err, inv_missing = check(D, R)
    for c in D['inventory.json']['code']:
        print('INVENTORY %-46s %-10s lines %s' % (c['file'], c['kind'], c['lines'] or 'NOT FOUND'))
    if '--strict-inventory' in args and inv_missing:
        err += ['inventory pattern not found: %s %s' % (c['file'], c['pattern']) for c in inv_missing]
    if '--negative' in args:
        cases = [
            ('ExpToNext changed', lambda d: d['paramgrow.json']['rows'][10].__setitem__('ExpToNext', 1)),
            ('SUB changed', lambda d: d['paramgrow.json']['rows'][20].__setitem__('BaseSpeed', 1)),
            ('Lv90 DIV changed', lambda d: d['paramgrow.json']['rows'][89].__setitem__('LevelModifier', 1)),
            ('cap changed', lambda d: d['paramgrow.json']['cap'].__setitem__('derivedCap', 90)),
            ('interpolated MAIN', lambda d: d['level-mods.json']['levels'][54].__setitem__('main', 210)),
            ('reference level dropped', lambda d: d['level-mods.json']['levels'][69].__setitem__('main', None)),
            ('quest-exp row', lambda d: d['quest-exp-1-100.json']['expToNext'].__setitem__(5, 2)),
            ('Lv60 modifier', lambda d: d['quest-exp-1-100.json']['questExpModifier'].__setitem__(59, -1)),
            ('Lv60 scaled XP', lambda d: d['quest-exp-1-100.json']['scaledQuestXp'].__setitem__(59, -1)),
            ('Lv60 exp to next', lambda d: d['quest-exp-1-100.json']['expToNext'].__setitem__(59, -1)),
            ('interpolated HP', lambda d: d['level-mods.json']['levels'][54].__setitem__('levelHp', 210)),
            ('PLD modifier', lambda d: [j for j in d['classjob.json']['jobs'] if j['abbr'] == 'PLD'][0]['modifiers'].__setitem__('VIT', 100)),
            ('duty sync', lambda d: d['duty-sync.json']['duties'][0].__setitem__('levelSync', 99)),
            ('gauge gate', lambda d: d['gauges.json']['classes'][6]['gates'][0].__setitem__('sheetAgrees', False)),
            ('trait dropped', lambda d: d['traits.json']['traits'].pop(3)),
            ('stage count', lambda d: d['stages.json']['stages'][2].__setitem__('sheetActionRows', 1)),
        ]
        for name, f in cases:
            m = copy.deepcopy(D)
            f(m)
            e, _ = check(m, R)
            a, _ = check(m, m)   # anchors alone (rebuild comparison neutralised)
            print('NEGATIVE %-26s %s | anchors alone: %s' % (name, 'caught' if e else 'MISSED', 'caught' if a else 'rebuild-only'))
            if (name.startswith('Lv60 ') or name.startswith('interpolated ')) and not a:
                err.append('independent anchor missed: ' + name)
            if not e:
                err.append('negative case missed: ' + name)
    if err:
        print('FAIL')
        for e in err:
            print(' ', e)
        sys.exit(1)
    ai = D['abilities-index.json']
    print('OK paramgrow 1..100 cap', D['paramgrow.json']['cap']['derivedCap'], '| lane tables', 'read' if ABIL else 'skipped',
          '| totals', ai['totals'], '| inventory not found', len(inv_missing))


main()
