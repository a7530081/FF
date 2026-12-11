"""E24 duty EObj foundation: for every eventObjects row of data/original-client/duties/cfc-*.json, the TC EObj row (Data = event
handler id, column 0) and, for GimmickAccessor handlers (0x000F0000 | row), the GimmickAccessor row type (column 6; Kawari
GimmickAccessorType: 1 Interactable, 2 InfalliblePrompt, 3 FalliblePrompt, 4 Message, 5 Shortcut, 6 DutyExit, 7 Unknown7 - REF) and
params (columns 0..5). Source: TC EXD (local_excel, read-only). Output data/original-client/duties/eobj-gimmicks.json.
Run from work/original-client-run/sheets: python -B ../../e24/tools/sheetq/gen_duty_eobjs.py"""
import glob, json, sys
sys.path.insert(0, 'D:/Download/remake/work/original-client-run/sheets')
from pathlib import Path
from _s import EXD
from local_excel import read_sheet
SCH = Path("D:/Download/remake/state/test-work/story-schemas")
bases = set()
for f in glob.glob('D:/Download/remake/data/original-client/duties/cfc-*.json'):
    d = json.load(open(f, encoding='utf-8'))
    bases |= {o['eobjBase'] for o in d.get('eventObjects') or []}
    bases |= {o['eobjBase'] for o in (d.get('exit') or {}).get('observedExitObjects') or []}
eo = read_sheet(EXD, 'EObj', SCH, row_ids=bases).rows
ga_ids = {eo[b]['Column0'] & 0xFFFF for b in bases if b in eo and (eo[b]['Column0'] >> 16) == 0xF}
ga = read_sheet(EXD, 'GimmickAccessor', SCH, row_ids=ga_ids).rows if ga_ids else {}
out = {}
for b in sorted(bases):
    r = eo.get(b)
    if r is None:
        out[str(b)] = {'missing': True}; continue
    data = r['Column0']; e = {'eventHandler': data, 'handlerType': data >> 16, 'sgb': r.get('Column1', 0)}
    if data >> 16 == 0xF and (data & 0xFFFF) in ga:
        g = ga[data & 0xFFFF]
        e['gimmickAccessor'] = {'row': data & 0xFFFF, 'type': g['Column6'], 'params': [g['Column%d' % i] for i in range(6)]}
    out[str(b)] = e
doc = {'schema': 'duty-eobj-gimmicks-v1', 'source': 'TC EXD EObj (Data col 0, SGB col 1) + GimmickAccessor (type col 6), read-only local_excel',
       'typeNames': {'1': 'Interactable', '2': 'InfalliblePrompt', '3': 'FalliblePrompt', '4': 'Message', '5': 'Shortcut', '6': 'DutyExit', '7': 'Unknown7'},
       'typeNamesTier': 'REF Kawari servers/world/src/gamedata.rs GimmickAccessorType (column match: rows 5 -> 6 exit, 74 -> 5 shortcut)',
       'eobjs': out}
json.dump(doc, open('D:/Download/remake/data/original-client/duties/eobj-gimmicks.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('eobjs %d, gimmick accessors %d' % (len(out), sum(1 for v in out.values() if 'gimmickAccessor' in v)))
