# cast-time offset (TC sheet Cast100ms vs advertised cast in ACT captures), observed start->effect, auto-attack spacing. read-only.
import sys, gzip, json, collections, statistics as st
ref = sys.argv[1]
def jl(p):
    with gzip.open(ref + '/' + p, 'rt', encoding='utf-8') as f:
        for line in f: yield json.loads(line)
sheet = {}
for r in jl('modules/jobs/data/actions.jsonl.gz'):
    f = r['fields']; sheet[r['action_id']] = (f.get('Cast100ms', 0) / 10.0, f.get('Recast100ms', 0) / 10.0, r.get('name'))
ctx = {r['context_id']: r['context'] for r in jl('modules/enemies/data/action_contexts.jsonl.gz')}
off = collections.Counter(); offlow = collections.Counter(); eff = []; per_year = collections.defaultdict(collections.Counter)
n = 0
for d in jl('modules/enemies/data/normalized_action_decisions.jsonl.gz'):
    if n == 0: print('decision keys', sorted(d.keys())); n = 1
    a = d.get('advertised_cast_seconds'); c = ctx.get(d['context_id'], {})
    if a is None or d['action_id'] not in sheet or d['anchor_kind'] != 'cast_start': continue
    s = sheet[d['action_id']][0]
    if s <= 0: continue
    k = round(s - a, 2); off[k] += 1; per_year[(c.get('capture_month') or '')[:4]][k] += 1
    if c.get('level') and 2 <= c['level'] <= 50: offlow[k] += 1
    if d.get('observed_start_to_end_seconds') and d['outcome'] == 'cast_effect_pair': eff.append(round(d['observed_start_to_end_seconds'] - s, 2))
print('sheet - advertised (all):', off.most_common(8), 'total', sum(off.values()))
print('lv2-50:', offlow.most_common(6))
for y in sorted(per_year): print(' ', y, per_year[y].most_common(4))
q = sorted(eff); print('observed start->effect minus sheet cast: n', len(q), 'p10', q[len(q)//10], 'median', st.median(q), 'p90', q[len(q)*9//10])
# auto-attack spacing
sp = collections.defaultdict(list); sp_ctx = collections.defaultdict(list)
for t in jl('modules/enemies/data/empirical_transition_observations.jsonl.gz'):
    c = ctx.get(t['context_id'], {})
    if t['from_action_id'] in (870, 871, 872, 873) and t['to_action_id'] == t['from_action_id'] and c.get('level') and c['level'] <= 50 and c['level'] >= 2:
        sp[t['from_action_id']].append(t['spacing_seconds']); sp_ctx[(c['territory_id'], c['bnpc_base_id'], c['bnpc_name_id'], c['level'])].append(t['spacing_seconds'])
for a, v in sp.items():
    v.sort(); print('auto', a, 'n', len(v), 'p10', v[len(v)//10], 'median', st.median(v), 'p90', v[len(v)*9//10], 'mode', collections.Counter(round(x, 1) for x in v).most_common(5))
for k, v in sorted(sp_ctx.items()):
    if len(v) >= 4: print('  ctx', k, 'n', len(v), 'median', round(st.median(v), 2), 'min', min(v))
# any damage fields?
for p in ('legacy/r5/monsters/data/enriched_action_occurrences.jsonl.gz', 'modules/enemies/data/target_geometry_observations.jsonl.gz'):
    for r in jl(p): print(p, sorted(r.keys())); break
