"""E25-D task 2: install the bindings decided by kill_evidence.py into data/original-client/quests/kill-bindings.json (append only; the 98 E25-C
rows stay byte-equal as JSON objects) and write data/original-client/quests/kill-bindings-e25d.json (the E25-D rows alone).  Idempotent: rows
already added by E25-D are replaced, never duplicated.  NOTE: re-running work/e25c/tools/kill_bindings.py rewrites kill-bindings.json without
these rows; run this tool again afterwards.  Atomic writes (temp + rename).  Display names = TC BNpcName column 0 (taken from the evidence
file, which read it from the sheet; check_e25c_names.py re-checks)."""
import json, os, sys
from pathlib import Path
ROOT = str(Path(__file__).resolve().parents[3])
Q = ROOT + '/data/original-client/quests/'
ev = json.load(open(ROOT + '/work/e25d/out/kill-evidence.json', encoding='utf-8'))
kb = json.load(open(Q + 'kill-bindings.json', encoding='utf-8'))
old = [b for b in kb['bindings'] if b.get('addedBy') != 'E25-D']
have = {(b['questId'], b['seq'], b['bnpcBaseId']) for b in old}
new = []
for o in ev['rows']:
    if o['decision'] not in ('bind', 'bind-sole'):
        continue
    key = (o['questId'], o['seq'], o['bnpcBaseId'])
    if key in have or key in {(b['questId'], b['seq'], b['bnpcBaseId']) for b in new}:
        continue
    n = str(o['bnpcNameId'])
    chain = [o['why']]
    if o['E2_sapphire'].get(n):
        chain.append('corroborated: Sapphire 3.3 ' + o['E2_sapphire'][n] + ' (reference)')
    if o['E3_garlandZone'].get(n):
        chain.append('corroborated: Garland zone %s = step territory PlaceName' % o['E3_garlandZone'][n]['zones'])
    new.append(dict(questId=o['questId'], seq=o['seq'], bnpcBaseId=o['bnpcBaseId'], layoutLevelRow=o['layoutLevelRow'], bnpcNameId=o['bnpcNameId'],
                    name=o['name'], territories=o['territories'], evidence='; '.join(chain),
                    tier=('T1 local (TC quest text %s, step-scoped) + pairing' % o['textSheet']) if o['decision'] == 'bind' else 'T3 community (Garland sole BNpcBase pairing; hold-out %s), INFERRED' % ev['soleHoldout']['counts'],
                    rule='IC-E25D-KILL-1', label='MEASURED-static text match' if o['decision'] == 'bind' else 'INFERRED', addedBy='E25-D'))

# Audit E4: only reviewed (quest, sequence, base) tuples; inference from the legacy
# quest layout plus an independent community pairing, never a name in native Level.
APPROVED = {
    (65583, 3, 26): (3777654, 148, 592, (3777654,)),
    (65792, 6, 1390): (4148249, 140, 1178, (4148249,)),
    (65996, 6, 39): (4264454, 139, 39, (4264454, 4264456, 4264457)),
    (66587, 2, 12): (4295566, 137, 2011, (4295566, 4295568, 4295569)),
    (66591, 2, 18): (4302782, 146, 2018, (4302782, 4302786)),
    (66591, 2, 19): (4302787, 146, 2019, (4302787,)),
    (66593, 1, 383): (4302963, 145, 2021, (4302963, 4302966, 4302970, 4302971, 4302973)),
    (66604, 1, 58): (4307741, 155, 2032, (4307741,)),
    (66605, 1, 11): (4307756, 155, 2033, (4307756,)),
    (66609, 1, 305): (4308050, 145, 2038, (4308050, 4308051, 4308052)),
    (66610, 1, 21): (4308253, 146, 2039, (4308253, 4308254, 4308257)),
    (66611, 3, 182): (4308519, 140, 242, (4308519,)),
    (66637, 2, 46): (4306098, 139, 2056, (4306098, 4306102)),
    (66882, 2, 2853): (4620255, 140, 2670, (4620255, 4620256)),
}


def exact_legacy_bindings():
    sys.path.insert(0, ROOT + '/tools/job_audit')
    from local_excel import read_sheet
    tables = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
    names = read_sheet(tables, 'BNpcName', source_columns={0}, row_ids={a[2] for a in APPROVED.values()})
    levels = read_sheet(tables, 'Level', Path(ROOT) / 'tools/engine_route/town_schemas',
                        row_ids={v for a in APPROVED.values() for v in a[3]})
    records = json.loads((Path(ROOT) / 'work/quest-data/cache/records.json').read_bytes())
    points = {}
    for territory in sorted({a[1] for a in APPROVED.values()}):
        doc = json.loads((Path(ROOT) / f'data/original-client/spawns/{territory}.json').read_bytes())
        if doc['territory']['territoryType'] != territory:
            raise ValueError(f'wrong territory in spawn file {territory}')
        for g in doc['separate']['legacyQuest']:
            identity = (g['bnpcBase']['value'], g['bnpcName']['id']['value'])
            for pt in g['points']:
                points.setdefault((territory, pt['instanceId']), set()).add(identity)
    rows = []
    for (q, seq, base), (first, territory, name_id, ids) in APPROVED.items():
        evidence, = [o for o in ev['rows'] if (o['questId'], o['seq'], o['bnpcBaseId']) == (q, seq, base)]
        pair = evidence['pairs'].get(str(name_id), {})
        name = names.rows[name_id]['Column0']
        step, = [st for st in records[str(q)]['steps'] if st.get('seq') == seq]
        raw = {v['conditionValue'] for k in step.get('kill', []) if k['bnpcBaseId'] == base
               for v in k['rawListenerRows'] if (v['listener'], v['actorSpawnSeq'], v['conditionType']) == (base, seq, 3)}
        if (evidence['decision'] != 'candidate' or evidence['stepNamesOtherMonsters'] or pair.get('name') != name
                or not any(e.startswith('Garland mob ') for e in pair.get('evidence', []))
                or evidence['layoutLevelRow'] != first or first not in raw or raw != set(ids)
                or evidence['territories'] != [territory] or (q, seq, base) in have):
            raise ValueError(f'E4 evidence changed for {q}/{seq}/{base}')
        for level in raw:
            row = levels.rows[level]
            if ((row['Type'], row['Object'], row['Territory']) != (9, base, territory)
                    or points.get((territory, level)) != {(base, name_id)}):
                raise ValueError(f'E4 ambiguous native or legacy placement {q}/{seq}/{level}')
        rows.append(dict(questId=q, seq=seq, bnpcBaseId=base, layoutLevelRow=first, bnpcNameId=name_id,
                         name=name, territories=[territory], evidence=f'Quest same-stage Level rows {sorted(raw)}; '
                         f'legacyQuest instance/base and Garland pairing agree on BNpcName {name_id}',
                         tier='T3 legacy quest layout instance + Garland pairing, INFERRED',
                         rule='IC-E25D-KILL-E4', label='INFERRED', addedBy='E25-D'))
    return rows


new.extend(exact_legacy_bindings())
kb['bindings'] = old + new
kb['e25d'] = dict(note='rows with addedBy=E25-D come from work/e25d/tools/kill_evidence.py + apply_kill_bindings.py (rule IC-E25D-KILL-1); re-run apply_kill_bindings.py after kill_bindings.py',
                  added=len(new))


def dump(doc, path):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


dump(kb, Q + 'kill-bindings.json')
dump(dict(schema='e25d-kill-bindings/1', generatedBy='work/e25d/tools/apply_kill_bindings.py', rule='IC-E25D-KILL-1 (see work/e25d/tools/kill_evidence.py)',
          soleHoldout=ev['soleHoldout'], bindings=new), Q + 'kill-bindings-e25d.json')
print('E25-C rows kept', len(old), 'E25-D rows', len(new), 'by tier', {t: sum(1 for b in new if b['tier'].startswith(t)) for t in ('T1', 'T3')})
