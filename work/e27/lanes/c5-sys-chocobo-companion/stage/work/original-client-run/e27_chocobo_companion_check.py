"""E27 lane c5-sys-chocobo-companion: data checker for data/original-client/e27-sys-chocobo-companion/companion-rules.json.

Re-reads the local TC sheets read-only (tools/job_audit/local_excel.py) and compares every value; also cross-checks the raw dump of the
open-chocobo lane (data/original-client/e27-open-chocobo/buddy-sheets.json) when that file is present, so there is one rule set.
Without the TC install the sheet part is reported as SKIP (not PASS).
Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/original-client-run/e27_chocobo_companion_check.py
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
DATA = REPO / 'data' / 'original-client' / 'e27-sys-chocobo-companion'
EXD = Path(os.environ.get('E27_TC_EXD', 'D:/Download/FINAL FANTASY XIV TC/\u7d20\u6750\u63d0\u53d6/named_tables/exd'))
SCH = REPO / 'tools' / 'territory' / 'npcs' / 'schemas_expanded'
OPEN_CHOCOBO = REPO / 'data' / 'original-client' / 'e27-open-chocobo' / 'buddy-sheets.json'


def main():
    fails, notes = [], []
    r = json.loads((DATA / 'companion-rules.json').read_text('utf-8'))
    reg = json.loads((DATA / 'register.json').read_text('utf-8'))
    if r.get('enabled') is not False or reg.get('enabled') is not False:
        fails.append('data must stay enabled:false')
    s = r['summonItem']
    if (s['item'], s['name'], s['itemActionType']) != (4868, '\u57fa\u6c99\u723e\u91ce\u83dc', 851):
        fails.append('summon item header')
    if (r['duration']['baseSeconds'], r['duration']['capFactor']) != (1800, 2) or '30\u5206' not in s['description'] or '2\u500d' not in s['description']:
        fails.append('duration must follow the Item 4868 text (30 min, x2)')
    if [c['commandId'] for c in r['commands']] != [901, 902, 906, 903, 904, 905]:
        fails.append('BuddyAction command ids / row order')
    if EXD.exists():
        sys.path.insert(0, str(REPO / 'tools' / 'job_audit'))
        from local_excel import read_sheet
        it = read_sheet(EXD, 'Item', SCH, row_ids={4868}).rows[4868]
        for k, col in (('name', 'Name'), ('description', 'Description'), ('itemAction', 'ItemAction'), ('castTimeSeconds', 'CastTimeSeconds')):
            if s[k] != it[col]:
                fails.append('Item 4868 %s: %r != sheet %r' % (col, s[k], it[col]))
        ia = read_sheet(EXD, 'ItemAction', SCH, row_ids={it['ItemAction']}).rows[it['ItemAction']]
        if (s['itemActionType'], s['itemActionData0']) != (ia['Column0'], ia['Column1']):
            fails.append('ItemAction %d Column0/1' % it['ItemAction'])
        q = read_sheet(EXD, 'Quest', row_ids={66698}).rows[66698]
        if r['unlockQuest']['name'] != q['Column0']:
            fails.append('Quest 66698 name')
        ba = read_sheet(EXD, 'BuddyAction').rows
        want = [dict(row=k, name=v['Column0'], description=v['Column1'], commandId=v['Column2'], icon=v['Column3'], order=v['Column5'])
                for k, v in sorted(ba.items()) if v['Column0']]
        if r['commands'] != want:
            fails.append('BuddyAction rows differ from the sheet')
        br = read_sheet(EXD, 'BuddyRank').rows
        if r['rankExp'] != [br[k]['Column0'] for k in sorted(br)]:
            fails.append('BuddyRank rows differ from the sheet')
        bs = read_sheet(EXD, 'BuddySkill').rows
        ids = {a['action'] for sk in r['skills'] for a in sk['actions']}
        act = read_sheet(EXD, 'Action', row_ids=ids).rows
        for sk in r['skills']:
            row = bs[sk['row']]
            if [a['action'] for a in sk['actions']] != [row['Column0'], row['Column1'], row['Column2']] or any(a['name'] != act[a['action']]['Column0'] for a in sk['actions']):
                fails.append('BuddySkill row %d' % sk['row'])
        notes.append('TC sheets re-read: Item, ItemAction, Quest, BuddyAction, BuddyRank, BuddySkill, Action')
    else:
        notes.append('SKIP TC sheet comparison (no %s)' % EXD)
    if OPEN_CHOCOBO.exists():
        oc = json.loads(OPEN_CHOCOBO.read_text('utf-8'))['sheets']
        if [oc['BuddyAction']['data'][str(c['row'])]['Column2'] for c in r['commands']] != [c['commandId'] for c in r['commands']]:
            fails.append('open-chocobo BuddyAction dump disagrees')
        if [oc['BuddyRank']['data'][str(i)]['Column0'] for i in range(len(r['rankExp']))] != r['rankExp']:
            fails.append('open-chocobo BuddyRank dump disagrees')
        notes.append('cross-checked with open-chocobo buddy-sheets.json')
    else:
        notes.append('SKIP open-chocobo cross-check (lane not integrated)')
    for n in notes:
        print('NOTE', n)
    for x in fails:
        print('FAIL', x)
    print('PASS e27_chocobo_companion_check' if not fails else 'FAILED %d' % len(fails))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
