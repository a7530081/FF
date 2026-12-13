"""E27 c5-sys-leves: builds leve-journal.json (battle leves + journal limits) straight from the installed TC 7.3 sheets (read-only).

Run (from anywhere): work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/e27-sys-leves/build_leve_journal.py
Reads: TC installation / 素材提取/named_tables/exd (read-only) through tools/story/_msq_schema.py, with the tracked
EXDSchema copies under work/lane-leves/schemas and tools/engine_route/town_schemas (Level, ENpcBase). Writes only leve-journal.json next to
this file. Nothing here is client behaviour; every value is a sheet value (MEASURED) unless the key says "inferred".
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def find_repo():
    d = os.environ.get('REPO_ROOT') or HERE
    while True:
        if os.path.exists(os.path.join(d, 'docs', 'MASTER-SPEC-V3.1.md')):
            return d
        n = os.path.dirname(d)
        if n == d:
            raise SystemExit('repo root not found (set REPO_ROOT)')
        d = n


REPO = find_repo()
TC = os.environ.get('E27_TC') or os.path.join(os.path.dirname(os.path.abspath(REPO)), 'FINAL FANTASY XIV TC')
EXD = (os.environ.get('E27_TC_EXD') or os.environ.get('TC_EXD') or os.environ.get('E27_EXD') or
       os.path.join(TC, '素材提取/named_tables/exd'))
SCH = os.path.join(REPO, 'work', 'lane-leves', 'schemas')
TOWN = os.path.join(REPO, 'tools', 'engine_route', 'town_schemas')
sys.path.insert(0, os.path.join(REPO, 'tools', 'story'))
import _msq_schema as S   # noqa: E402
from pathlib import Path   # noqa: E402

BATTLE_LO, BATTLE_HI = 65536, 131072          # Leve.DataId band of BattleLeve rows (BattleLeve_65536.exd)
GLA_TYPE = 0x06                               # handler type GuildleveAssignment (docs/original-client-event-packets.md section 4)
TEXT_ROWS = {                                 # client text rows the journal rules refer to (all MEASURED, re-read by the checker)
    'HowToPage': [501],
    'Addon': [469, 473, 468, 478, 582, 584, 587, 588, 606, 607],
    'LogMessage': [1372, 1373, 1374, 1375, 1431, 1432],
}
CLASSJOB_COLUMNS = ['GLA', 'PGL', 'MRD', 'LNC', 'ARC', 'CNJ', 'THM', 'PLD', 'MNK', 'WAR', 'DRG', 'BRD', 'WHM', 'BLM', 'ACN', 'SMN', 'SCH',
                    'ROG', 'NIN', 'MCH', 'DRK', 'AST', 'SAM', 'RDM', 'BLU', 'GNB', 'DNC', 'RPR', 'SGE', 'VPR', 'PCT']


def sheet(name, schema_dir=SCH, rows=None, want=None):
    return S.read(Path(EXD), name, Path(schema_dir) / (name + '.yml'), rows=rows, want=want)


def build():
    leve = sheet('Leve')
    named = {k: r for k, r in leve.items() if r.get('Name')}
    battle = {k: r for k, r in named.items() if BATTLE_LO <= int(r['DataId']) < BATTLE_HI}
    level = S.read(Path(EXD), 'Level', Path(TOWN) / 'Level.yml', rows={int(r['LevelLevemete']) for r in battle.values()})
    bases = {int(level[int(r['LevelLevemete'])]['Object']) for r in battle.values() if int(r['LevelLevemete']) in level}
    enb = S.read(Path(EXD), 'ENpcBase', Path(TOWN) / 'ENpcBase.yml', rows=bases, want={'ENpcData[%d]' % i for i in range(32)})
    resident = sheet('ENpcResident', TOWN, rows=bases)
    gla = sheet('GuildleveAssignment')
    lsd = sheet('LeveSystemDefine', rows={0, 1, 2, 3, 15, 16, 37})
    cats = sorted({int(r['ClassJobCategory']) for r in battle.values()})
    cjc = sheet('ClassJobCategory', rows=set(cats))
    texts = {}
    for name, ids in TEXT_ROWS.items():
        t = sheet(name, rows=set(ids))
        for i in ids:
            row = t[i]
            texts['%s:%d' % (name, i)] = row.get('Text[0]') if name == 'HowToPage' else row.get('Text')

    m = re.search(r'最多可以接受(\d+)個', texts['HowToPage:501'] or '')
    cap = int(m.group(1)) if m else None

    def handlers_of(base):
        r = enb.get(base) or {}
        out = []
        for i in range(32):
            v = int(r.get('ENpcData[%d]' % i, 0) or 0)
            if (v >> 16) == GLA_TYPE and v in gla:
                out.append(v)
        return out

    levemetes = {}
    leves = []
    for k in sorted(battle):
        r = battle[k]
        lv = level.get(int(r['LevelLevemete'])) or {}
        base = int(lv.get('Object', 0) or 0)
        hs = handlers_of(base)
        if base and base not in levemetes:
            levemetes[base] = {'enpcBaseId': base, 'name': (resident.get(base) or {}).get('Singular'), 'handlers': hs,
                               'territory': int(lv.get('Territory', 0) or 0)}
        leves.append({
            'id': k, 'name': r['Name'], 'classJobLevel': int(r['ClassJobLevel']), 'classJobCategory': int(r['ClassJobCategory']),
            'allowanceCost': int(r['AllowanceCost']), 'canCancel': bool(r['CanCancel']), 'timeLimitMinutes': int(r['TimeLimit']),
            'maxDifficulty': int(r['MaxDifficulty']), 'expReward': int(r['ExpReward']), 'expFactor': round(float(r['ExpFactor']), 6),
            'gilReward': int(r['GilReward']), 'dataId': int(r['DataId']), 'levelLevemete': int(r['LevelLevemete']),
            'levemete': base or None, 'handler': hs[0] if len(hs) == 1 else None, 'handlerCandidates': hs,
        })
    assignments = {}
    for h in sorted(gla):
        g = gla[h]
        if not g.get('Type'):
            continue
        q = [int(g['Quest[0]']), int(g['Quest[1]'])]
        assignments[str(h)] = {'type': g['Type'], 'assignmentTalk': int(g['AssignmentTalk']), 'quest': q,
                               'gateQuests': sorted({x for x in q if x > 65536})}
    doc = {
        'schema': 'e27-sys-leves/leve-journal/1',
        'source': 'installed TC 7.3 EXD (read-only) via tools/story/_msq_schema.py; schemas work/lane-leves/schemas + tools/engine_route/town_schemas',
        'evidence': 'MEASURED sheet values unless a key name says inferred; nothing here is client behaviour',
        'leveRowsNamed': len(named),
        'battleLeves': len(battle),
        'limits': {
            'acceptedCap': cap, 'acceptedCapSource': 'HowToPage:501 text',
            'allowanceCapInferred': int(lsd[37]['Unknown1']) if 37 in lsd else None,
            'allowanceRegenInferred': {'everyHours': int(lsd[15]['Unknown1']), 'amount': int(lsd[16]['Unknown1'])} if 15 in lsd and 16 in lsd else None,
            'allowanceNote': 'HowToPage:501 states +3 per 12 h (MEASURED text); LeveSystemDefine rows 15/16/37 have blank names, so their '
                             'binding to 12 h / 3 / cap 100 is INFERRED. Starting stock and regeneration are owner decisions (not applied).',
        },
        'sequence': {lsd[i]['Unknown0']: int(lsd[i]['Unknown1']) for i in (0, 1, 2, 3) if i in lsd},
        'classJobCategory': {str(c): {'name': cjc[c]['Name'], 'classJobs': [j for j in CLASSJOB_COLUMNS if cjc[c].get(j)]} for c in cats},
        'texts': texts,
        'assignments': assignments,
        'levemetes': [levemetes[b] for b in sorted(levemetes)],
        'leves': leves,
    }
    return doc


if __name__ == '__main__':
    doc = build()
    out = os.path.join(HERE, 'leve-journal.json')
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('wrote', out, 'battle leves', doc['battleLeves'], 'levemetes', len(doc['levemetes']), 'cap', doc['limits']['acceptedCap'])
