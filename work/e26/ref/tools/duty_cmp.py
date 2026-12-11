"""Read-only: compare reference CFC rows (required_cfc_evidence, dawn_content_joins, cfc_coverage) with the project's data/original-client/duties."""
import gzip, sys, json, os, csv
sys.stdout.reconfigure(encoding='utf-8')
ref, proj = sys.argv[1], sys.argv[2]
idx = json.load(open(os.path.join(proj, 'index.json'), encoding='utf-8'))
print('project index keys:', list(idx)[:8] if isinstance(idx, dict) else type(idx))
pd = {}
for fn in os.listdir(proj):
    if fn.startswith('cfc-'):
        d = json.load(open(os.path.join(proj, fn), encoding='utf-8'))['duty']
        pd[d['cfc']] = d
        print('project', d['cfc'], d.get('tcName') or d.get('name'), d['territoryType'], 'players', d['totalPlayers'], 'time', d.get('timeLimitMin'), 'dawnRow', d.get('dawnContentRow'), 'sync', d.get('levelSync') or d.get('syncLevel'), [k for k in d][:30])
print('--- ref required_cfc_evidence')
for line in gzip.open(os.path.join(ref, 'modules/duties/data/required_cfc_evidence.jsonl.gz'), 'rt', encoding='utf-8'):
    r = json.loads(line)
    if not hasattr(duty_keys := globals().setdefault('_k', []), 'x') and not _k:
        _k.append(1); print('keys', list(r)[:40])
    print({k: (v if not isinstance(v, (dict, list)) else '...') for k, v in r.items()} if r.get('cfc_id') in (4, 2) else (r.get('cfc_id'), r.get('name_tw'), r.get('territory_id')))
print('--- ref dawn joins for project cfcs')
for line in gzip.open(os.path.join(ref, 'legacy/r6/encounters/data/dawn_content_joins.jsonl.gz'), 'rt', encoding='utf-8'):
    r = json.loads(line)
    if r['cfc_id'] in pd:
        print(r['dawn_content_id'], r['cfc_id'], r['name_tw'], r['territory_id'], r['required_level'], [c.get('candidate_enpc_name') for c in r['participable_candidates']])
