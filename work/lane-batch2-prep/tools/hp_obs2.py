import gzip,json,collections
P='work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/stats_monster_hp_context_groups_community.jsonl.gz'
rows=[json.loads(l) for l in gzip.open(P,'rt',encoding='utf8')]
F=set(range(128,157))|{180}
by=collections.defaultdict(collections.Counter)
for r in rows:
    if r['fate_id']!='0' or int(r['territory_id']) not in F: continue
    L=int(r['level'])
    if 1<=L<=50: by[L][int(r['observed_hp_max'])]+=1
for L in range(1,51): print(L,sorted(by[L].items()))
