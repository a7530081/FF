# HP by level from reference hp_cohorts, split by source kind / capture date; compare with project monster-hp-v3.json. read-only.
import sys, gzip, json, collections
ref = sys.argv[1]
proj = {r['level']: r for r in json.load(open('data/original-client/monster-hp-v3.json', encoding='utf-8'))['maxHpByLevel']}
rows = [json.loads(l) for l in gzip.open(ref + '/modules/enemies/data/hp_cohorts.jsonl.gz', 'rt', encoding='utf-8')]
print('cohorts', len(rows), collections.Counter(tuple(r['source_kinds']) for r in rows).most_common(8))
print('keys', sorted(rows[0].keys()))
by = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
act_rows = []
for r in rows:
    lv = r['level']
    if not lv or lv > 50 or r.get('fate_id'): continue
    kind = 'mappy' if any('mappy' in k.lower() for k in r['source_kinds']) else 'act'
    for v in r['observed_values']:
        by[kind][lv][v] += 1
    if kind == 'act': act_rows.append(r)
ge = {45: 2255, 47: 2464, 48: 2569, 49: 2673, 50: 2778, 38: 1550, 32: 965, 10: 192, 22: 493, 28: 714, 25: 610}
print('lv | proj | mappy mode (n/total distinct) | top3 mappy | act values | GE')
for lv in range(1, 51):
    m = by['mappy'][lv]; a = by['act'][lv]
    top = m.most_common(3)
    print(lv, '|', proj[lv]['maxHp'], '|', (top[0] if top else None), sum(m.values()), '|', top, '|', a.most_common(4), '|', ge.get(lv, ''))
print('--- ACT (dated) cohorts level<=50 non-FATE:')
for r in sorted(act_rows, key=lambda r: (r['level'], r['territory_id'])):
    print(r['level'], 'terr', r['territory_id'], 'base', r['bnpc_base_id'], 'name', r['bnpc_name_id'], r.get('tw_name'), r['observed_values'][:4], r['capture_dates'][:2], r['source_ids'][:1], r.get('mode_json'))
