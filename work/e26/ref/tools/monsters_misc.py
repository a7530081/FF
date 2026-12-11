# misc checks: (a) reference names/hp cohorts for still-unresolved kill bases; (b) Sastasha timeline edges vs project join; (c) QB spawn links coverage vs project quest-battles
import sys, gzip, json, collections, os, glob
ref = sys.argv[1]
def jl(p):
    with gzip.open(ref + '/' + p, 'rt', encoding='utf-8') as f:
        for line in f: yield json.loads(line)
un = {3566, 724, 725, 726, 2864, 2865, 2866, 3569, 3570, 3571, 3572, 3573, 363, 2844, 130, 55, 9}
print('(a) hp_cohorts rows for unresolved bases (territory, base, name, level, hp, kind):')
for r in jl('modules/enemies/data/hp_cohorts.jsonl.gz'):
    if r['bnpc_base_id'] in {3566, 2864, 2865, 2866, 3569, 3570, 3571, 3572, 3573, 2844} or (r['bnpc_base_id'] in (724, 725, 726) and r['territory_id'] == 155) or (r['bnpc_base_id'] == 363 and r['territory_id'] == 145):
        print('  ', r['territory_id'], r['bnpc_base_id'], r['bnpc_name_id'], r.get('tw_name'), r['level'], r['observed_values'][:3], r['source_kinds'], 'fate', r.get('fate_id'))
print('(b) timeline edges:')
j = json.load(open('work/e24/mob-action-join.json', encoding='utf-8'))
projacts = collections.defaultdict(set)
for nid, m in j['mobs'].items():
    for p in m['placements']:
        for a in m['actions']: projacts[p['bnpcBase']].add(a['action_id'])
for e in jl('modules/enemies/data/legacy_timeline_action_edges.jsonl.gz'):
    b = e['bnpc_base_ids']; ok = all(e['action_id'] in projacts.get(x, set()) for x in b)
    print('  ', e['timeline'], e['actor_name'], 'bases', b, 'action', e['action_id'], 't', e['start_time_ms'], 'target', e['target_type'], 'inProject', ok)
print('(c) QB spawn links:')
qb = collections.defaultdict(list)
for r in jl('modules/enemies/data/quest_battle_spawn_links.jsonl.gz'): qb[r['quest_battle_id']].append(r)
have = {os.path.basename(f)[:-5] for f in glob.glob('data/original-client/quest-battles/*.json')}
print('  ref QBs with links', len(qb), 'project quest-battle files', len(have), 'ref QBs not in project files', sorted(k for k in qb if str(k) not in have)[:40])
p = json.load(open('data/original-client/quest-battles/40.json', encoding='utf-8'))
print('  project QB40 keys', list(p.keys())[:20]); print('  ', json.dumps(p, ensure_ascii=False)[:1200])
print('  ref QB40 links', [(r['symbol'], r['instance_id'], r['bnpc_base_id'], r['bnpc_name_id'], r['name_tw'], r['level']) for r in qb[40]][:12])
