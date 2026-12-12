"""Checker for data/original-client/quests/e27-gap-order-5 (lane gap-order-5).  Reads only.  Exit 0 = no issue.
  check_gap_order5.py [--root REPO] [--lane-dir DIR_WITH_THE_E27_FILES] [--no-sheet]
Checks: register slice/ids vs work/codex/arr-base/quest-status.json (order-dp reason, index % 6 == 4); every <id>.json: file name = questId,
definition equals definitions-e25d except for the replaced interactions; every e27-static-pin row: scene exists in data/story/scenes/<id>.json,
the replaced row was order-dp, the unit scenes equal the scenes map, the scenes map row agrees; actor / EObj names equal the installed TC sheets
(ENpcResident / EObjName); the gates text lists exactly the sequences that still hold an order-dp row; a file marked complete holds no order-dp row;
the register's pinned-row count equals the pins in the files."""
import sys, os, json, re, argparse
from pathlib import Path
ap = argparse.ArgumentParser()
ap.add_argument('--root', default='D:/Download/remake')
ap.add_argument('--lane-dir', default=None)
ap.add_argument('--no-sheet', action='store_true')
a = ap.parse_args()
ROOT = Path(a.root)
LD = Path(a.lane_dir) if a.lane_dir else ROOT / 'data/original-client/quests/e27-gap-order-5'
TABLES = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
issues = []
J = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))
sheet = None
if not a.no_sheet and TABLES.is_dir():
    sys.path.insert(0, str(ROOT / 'tools/job_audit'))
    from local_excel import read_sheet
    sheet = {n: {k: v.get('Column0') for k, v in read_sheet(TABLES, n, source_columns={0}).rows.items()} for n in ('ENpcResident', 'EObjName')}
reg = J(LD / 'register.json')
st = {e['id']: e for e in J(ROOT / 'work/codex/arr-base/quest-status.json')}
grp = sorted(e['id'] for e in st.values() if 'order-dp' in (e.get('reason') or '') or 'order alone' in (e.get('reason') or ''))
sl = [q for i, q in enumerate(grp) if i % 6 == 4]
listed = sorted([x['questId'] for x in reg['quests']] + [x['questId'] for x in reg['covered']])
if listed != sl:
    issues.append('register quests %s != slice %s' % (listed, sl))
defs = {d['questId']: d for d in J(ROOT / 'data/original-client/quests/definitions-e25d.json')['quests']}
pins_total = 0
for x in reg['quests']:
    q = x['questId']
    pinned = [r for r in x['rows'] if r['result'] == 'PINNED']
    if x['pinnedRows'] != len(pinned) or x['totalRows'] != len(x['rows']):
        issues.append('%d: row counts disagree' % q)
    if x['resolved'] != (bool(x['rows']) and len(pinned) == len(x['rows'])):
        issues.append('%d: resolved flag wrong' % q)
    for r in x['rows']:
        if r['result'] == 'PINNED' and r.get('tier') != 'strict':
            issues.append('%d: pinned row without strict tier (seq %s)' % (q, r['sequence']))
        if r['result'] == 'OPEN' and 'head' in r:
            issues.append('%d: open row carries head' % q)
    f = LD / ('%d.json' % q)
    if not pinned:
        if f.exists():
            issues.append('%d: file present without pins' % q)
        continue
    pins_total += len(pinned)
    if not f.exists():
        issues.append('%d: pins but no definition file' % q); continue
    d = J(f); sm = J(LD / 'scenes' / ('%d.json' % q))
    if d['questId'] != q or sm['questId'] != q:
        issues.append('%d: questId mismatch' % q)
    lua = J(ROOT / 'data/story/scenes' / ('%d.json' % q))
    scenes = {s['scene'] for s in lua['scenes']}
    base = defs[q]
    npin = 0; left = set()
    for si, stp in enumerate(d['steps']):
        bstp = base['steps'][si]
        if stp['seq'] != bstp['seq'] or len(stp['interactions']) != len(bstp['interactions']):
            issues.append('%d: step shape changed (seq %s)' % (q, stp['seq'])); continue
        for di, bi in zip(stp['interactions'], bstp['interactions']):
            if di['confidence'] == 'e27-static-pin':
                npin += 1
                if bi['confidence'] != 'order-dp':
                    issues.append('%d seq %s: pin replaced a %s row' % (q, stp['seq'], bi['confidence']))
                if di['headScene'] not in scenes:
                    issues.append('%d seq %s: scene %s not in the decoded script' % (q, stp['seq'], di['headScene']))
                if di.get('e27Previous', {}).get('headScene') != bi['headScene']:
                    issues.append('%d seq %s: e27Previous does not equal the base head' % (q, stp['seq']))
                if [p['scene'] for p in di['playPlan']][:1] != [di['headScene']]:
                    issues.append('%d seq %s: playPlan does not start at the head' % (q, stp['seq']))
                if sheet:
                    nm = (sheet['ENpcResident'] if di['actorId'] < 2000000 else sheet['EObjName']).get(di['actorId'])
                    if di.get('actorName') and nm != di['actorName']:
                        issues.append('%d seq %s: actor %s name %r != sheet %r' % (q, stp['seq'], di['actorId'], di.get('actorName'), nm))
            else:
                if di != bi:
                    issues.append('%d seq %s: untouched row changed' % (q, stp['seq']))
                if di['confidence'] == 'order-dp':
                    left.add(stp['seq'])
    gate = [g for g in d['gates'] if 'order-dp' in g]
    exp = ['steps %s are mapped by order alone (order-dp): measure in the client first' % sorted(left)] if left else []
    if gate != exp:
        issues.append('%d: order-dp gate %s != expected %s' % (q, gate, exp))
    if d['e27GapOrder5']['complete'] != (not left):
        issues.append('%d: complete flag wrong' % q)
    if npin != len(pinned):
        issues.append('%d: pins in file %d != register %d' % (q, npin, len(pinned)))
    srows = [i for i in sm['interactions'] if i['confidence'] == 'e27-static-pin']
    if len(srows) != len(pinned):
        issues.append('%d: scenes map pins %d != %d' % (q, len(srows), len(pinned)))
    for i in srows:
        if i['headScene'] not in scenes or any(s['scene'] not in scenes for s in i['scenes']):
            issues.append('%d: scenes map scene missing in script' % q)
if reg['summary']['rowsPinned'] != pins_total:
    issues.append('summary rowsPinned %s != %d' % (reg['summary']['rowsPinned'], pins_total))
for i in issues:
    print('ISSUE', i)
print('checked %d quests (%d covered by other lanes), %d pinned rows, %d issues%s' % (len(reg['quests']), len(reg['covered']), pins_total, len(issues), '' if sheet else ' (sheets skipped)'))
sys.exit(1 if issues else 0)
