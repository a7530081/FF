"""c5-sys-fates: build the default-off FATE catalogue (lane tool; not part of the patch).

Inputs (all local, read-only):
  - Fate sheet: work/world-evidence-pack/v2/.../client_tables/sheets/fate_tc.jsonl.gz (audit export of exd/fate_0_tc.exd, values by EXH column index)
  - BNpcName sheet: same folder, bnpcname_tc.jsonl.gz (names re-read verbatim)
  - data/original-client/spawns/<territory>.json separate.observedFateRows (community Mappy observations: fate id <-> territory <-> monster)
  - optional raw check: D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd/Fate_0_tc.exd (name UTF-8 bytes must occur in it)
Output: stage/data/original-client/e27-sys-fates/fates-2x.json and register.json

Column indices are EXH indices (values[i]); the label next to each is the community CSV label from validated_csv_labels.json, whose
meanings are flagged there as not officially verified. Nothing is opened: every entry has open=false.
Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/e27/lanes/c5-sys-fates/build_catalog.py  (from repo root)
"""
import glob
import gzip
import hashlib
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
SHEETS = os.path.join(ROOT, 'work/world-evidence-pack/v2/FFXIV_TW_7_3_Official_Client_Audit/client_tables/sheets')
RAW_EXD = 'D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd/Fate_0_tc.exd'
OUT = os.path.join(os.path.dirname(__file__), 'stage/data/original-client/e27-sys-fates')

# EXH index -> (key, community label)
COLS = {7: ('rule', 'Rule'), 8: ('fateRuleEx', 'FateRuleEx'), 9: ('locationInstance', 'Location'),
        10: ('classJobLevel', 'ClassJobLevel'), 11: ('classJobLevelMax', 'ClassJobLevel{Max}'),
        16: ('iconObjective', 'Icon{Objective}'), 17: ('iconMap', 'Icon{Map}'), 19: ('music', 'Music'),
        21: ('screenImageAccept', 'ScreenImage{Accept}'), 22: ('screenImageComplete', 'ScreenImage{Complete}'),
        23: ('screenImageFailed', 'ScreenImage{Failed}'), 39: ('turnInEventItemCol39', 'TurnInEventItem'),
        40: ('eventItemCol40', '(no label)')}


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def read_sheet(name):
    rows = {}
    with gzip.open(os.path.join(SHEETS, name), 'rt', encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            rows[r['row_id']] = r['values']
    return rows


def text(v):
    if isinstance(v, str):
        return v
    if isinstance(v, dict):
        return v.get('preview_utf8')
    return None


def main():
    fate = read_sheet('fate_tc.jsonl.gz')
    bnpc = read_sheet('bnpcname_tc.jsonl.gz')
    raw = open(RAW_EXD, 'rb').read() if os.path.exists(RAW_EXD) else None
    observed = {}
    spawn_files = sorted(glob.glob(os.path.join(ROOT, 'data/original-client/spawns/[0-9]*.json')))
    for path in spawn_files:
        t = json.load(open(path, encoding='utf-8'))
        terr = t['territory']['territoryType']
        for o in t['separate'].get('observedFateRows') or []:
            e = observed.setdefault(o['fateId'], {'territories': set(), 'monsters': {}})
            e['territories'].add(terr)
            nid = o['bnpcNameId']
            tc = bnpc.get(nid, [None])[0] if nid in bnpc else None
            m = e['monsters'].setdefault((nid, o['bnpcBase']), {'bnpcNameId': nid, 'bnpcBase': o['bnpcBase'],
                                                                  'tcName': tc if isinstance(tc, str) else None,
                                                                  'spawnFileName': o.get('tcName'), 'rows': 0})
            m['rows'] += o.get('rows', 0)
    entries, problems = [], []
    for fid in sorted(observed):
        v = fate.get(fid)
        if v is None:
            problems.append(f'fate {fid} observed but not in sheet')
            continue
        name = v[0] if isinstance(v[0], str) else None
        raw_hit = None if raw is None or not name else (name.encode('utf-8') in raw)
        mons = sorted(observed[fid]['monsters'].values(), key=lambda m: (m['bnpcNameId'], m['bnpcBase']))
        for m in mons:
            if m['tcName'] != m['spawnFileName']:
                problems.append(f'fate {fid} bnpcName {m["bnpcNameId"]}: sheet {m["tcName"]!r} != spawn file {m["spawnFileName"]!r}')
        e = {'fateId': fid, 'name': name, 'nameInRawExd': raw_hit,
             'objective': text(v[2]),
             'columns': {k: v[i] for i, (k, _) in COLS.items()},
             'observedTerritories': sorted(observed[fid]['territories']),
             'observedMonsters': [dict({k: m[k] for k in ('bnpcNameId', 'bnpcBase', 'tcName', 'rows')},
                                      **({'excluded': 'empty-tc-name (docs/gap-ledger.md N09: never spawn)'} if not m['tcName'] else {}))
                                 for m in mons],
             'open': False,
             'openItems': ['centre/radius: Location is an LGB instance id, not a Level row (absent from level.jsonl.gz)',
                           'goal and progress per kill/turn-in', 'duration', 'rewards (EXP/gil/seals)',
                           'start/progress/end packets', 'monster placement and BNpc fate field',
                           'level sync behaviour']}
        entries.append(e)
    os.makedirs(OUT, exist_ok=True)
    rules = {}
    for e in entries:
        rules[e['columns']['rule']] = rules.get(e['columns']['rule'], 0) + 1
    cat = {'schema': 'e27-sys-fates/fates-2x/1', 'generatedBy': 'work/e27/lanes/c5-sys-fates/build_catalog.py',
           'scope': 'FATE rows observed (community Mappy, data/original-client/spawns separate.observedFateRows) in the spawn territories',
           'sources': {'fateSheet': {'path': 'work/world-evidence-pack/v2/FFXIV_TW_7_3_Official_Client_Audit/client_tables/sheets/fate_tc.jsonl.gz',
                                     'sha256': sha(os.path.join(SHEETS, 'fate_tc.jsonl.gz')), 'rows': len(fate),
                                     'tier': 'client_sheet (audit export of exd/fate_0_tc.exd)'},
                       'bnpcNameSheet': {'path': 'work/world-evidence-pack/v2/FFXIV_TW_7_3_Official_Client_Audit/client_tables/sheets/bnpcname_tc.jsonl.gz',
                                         'sha256': sha(os.path.join(SHEETS, 'bnpcname_tc.jsonl.gz'))},
                       'rawExd': {'path': RAW_EXD, 'sha256': sha(RAW_EXD) if raw is not None else None},
                       'observations': {'files': [os.path.relpath(p, ROOT).replace('\\', '/') for p in spawn_files],
                                        'tier': 'observation (community; territory link and monster set, no version)'}},
           'columnLabels': {str(i): lab for i, (_, lab) in COLS.items()},
           'labelNote': 'labels are community CSV labels (validated_csv_labels.json: semantic_meanings_are_not_officially_verified); values are by EXH index',
           'counts': {'entries': len(entries), 'byRuleCol7': {str(k): rules[k] for k in sorted(rules)},
                      'observedMonsterPairs': sum(len(e['observedMonsters']) for e in entries),
                      'excludedEmptyName': sum(1 for e in entries for m in e['observedMonsters'] if m.get('excluded'))},
           'problems': problems,
           'fates': entries}
    with open(os.path.join(OUT, 'fates-2x.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(cat, f, ensure_ascii=False, indent=1)
        f.write('\n')
    reg = {'lane': 'c5-sys-fates', 'enabled': False, 'switch': 'OF_E27_FATES',
           'catalog': 'data/original-client/e27-sys-fates/fates-2x.json',
           'host': 'src/Reimagined.OriginalFront/E27/FateSession.cs', 'front': 'work/original-client-run/e27_fates_wire.py',
           'test': 'work/original-client-run/e27_fates_replay_test.py',
           'openFates': [], 'note': 'No FATE is open. Opening one needs goal, duration, centre/radius, monster placement and a documented start/progress/end carrier.'}
    with open(os.path.join(OUT, 'register.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(reg, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(json.dumps(cat['counts'], ensure_ascii=False), 'problems', len(problems))
    for p in problems[:20]:
        print(' ', p)
    return 0


if __name__ == '__main__':
    sys.exit(main())
