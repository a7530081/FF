# join project kill-evidence rows (candidate / none) to reference spawn_candidates + quest_battle_spawn_links. read-only.
# usage: bind.py <refroot> <projroot> <out.json>
import sys, gzip, json, os, collections
ref, proj, out = sys.argv[1:4]
def jl(p):
    with gzip.open(os.path.join(ref, p), 'rt', encoding='utf-8') as f:
        for line in f: yield json.loads(line)
sc_by_inst = collections.defaultdict(list); sc_by_base = collections.defaultdict(list)
for r in jl('modules/enemies/data/spawn_candidates.jsonl.gz'):
    sc_by_inst[r['instance_id']].append(r); sc_by_base[r['bnpc_base_id']].append(r)
qb_by_inst = collections.defaultdict(list)
for r in jl('modules/enemies/data/quest_battle_spawn_links.jsonl.gz'):
    qb_by_inst[r['instance_id']].append(r)
print('spawn_candidates instances', len(sc_by_inst), 'bases', len(sc_by_base), 'territory codes', len({r['territory_code'] for v in sc_by_inst.values() for r in v}))
ke = json.load(open(os.path.join(proj, 'work/e25d/out/kill-evidence.json'), encoding='utf-8'))
res = []
cnt = collections.Counter()
for row in ke['rows']:
    inst = row.get('layoutLevelRow'); base = row['bnpcBaseId']
    hit_i = sc_by_inst.get(inst, []) if inst else []
    hit_b = sc_by_base.get(base, [])
    names_i = sorted({(h['bnpc_base_id'], h['bnpc_name_id'], h['level'], h['territory_code'], h['layer_name']) for h in hit_i})
    names_b = collections.Counter((h['bnpc_name_id'], h['territory_code']) for h in hit_b)
    pairs = sorted(int(k) for k in (row.get('pairs') or {}))
    r = dict(questId=row['questId'], quest=row['quest'], seq=row['seq'], base=base, inst=inst, terr=row['territories'], decision=row['decision'],
             projName=row.get('bnpcNameId'), projPairs=pairs, refByInstance=names_i, refByBase=[[k[0], k[1], v] for k, v in names_b.most_common(8)],
             e2=bool(row.get('E2_sapphire')), qb=[(q['quest_battle_id'], q['bnpc_name_id']) for q in qb_by_inst.get(inst, [])] if inst else [])
    res.append(r)
    key = row['decision'] + ('|inst-hit' if names_i else '|inst-miss' if inst else '|no-inst') + ('|base-hit' if hit_b else '|base-miss')
    cnt[key] += 1
for k, v in sorted(cnt.items()): print(v, k)
json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for r in res:
    if r['decision'] in ('candidate', 'none'):
        print(r['questId'], r['seq'], 'base', r['base'], 'inst', r['inst'], 'terr', r['terr'], 'pairs', r['projPairs'][:6], '| refInst', r['refByInstance'][:3], '| refBase', r['refByBase'][:4])
