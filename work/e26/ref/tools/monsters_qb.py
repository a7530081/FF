import sys, gzip, json, collections, os, glob
ref = sys.argv[1]
qb = collections.defaultdict(dict)
for line in gzip.open(ref + '/modules/enemies/data/quest_battle_spawn_links.jsonl.gz', 'rt', encoding='utf-8'):
    r = json.loads(line); qb[r['quest_battle_id']][r['instance_id']] = r
p40 = json.load(open('data/original-client/quest-battles/40.json', encoding='utf-8'))
print(json.dumps(p40['enemies'], ensure_ascii=False)[:1500]); print(json.dumps(p40['layoutIdentityCandidates'], ensure_ascii=False)[:900])
tot = collections.Counter()
for f in glob.glob('data/original-client/quest-battles/*.json'):
    d = json.load(open(f, encoding='utf-8')); q = d['questBattleId']
    s = json.dumps(d['enemies'], ensure_ascii=False)
    en = d['enemies']; lst = en if isinstance(en, list) else en.get('layout', []) if isinstance(en, dict) else []
    for e in lst:
        if not isinstance(e, dict): continue
        lr = e.get('levelRow'); tot['proj_enemy_rows'] += 1
        nm = e.get('bnpcNameId') or (e.get('name') or {}) if isinstance(e.get('name'), dict) else e.get('bnpcNameId')
        has = bool(e.get('bnpcNameId'))
        tot['proj_named' if has else 'proj_unnamed'] += 1
        r = qb.get(q, {}).get(lr)
        if r:
            tot['ref_hit'] += 1
            if not has: tot['ref_hit_for_unnamed'] += 1
            elif e.get('bnpcNameId') == r['bnpc_name_id']: tot['agree'] += 1
            else: tot['disagree'] += 1
            if e.get('bnpcBaseId') not in (None, r['bnpc_base_id']): tot['base_differs'] += 1
print(dict(tot))
