# follow-up checks: (4) why/step-text of the 35 resolvable rows; (5) reference Action export vs project sheet values; action 7 count; (6) Lv19-21 rows
import sys, gzip, json, collections, glob, os
ref = sys.argv[1]
inst = {}
for f in glob.glob('data/original-client/spawns/*.json'):
    if not os.path.basename(f)[:-5].isdigit(): continue
    d = json.load(open(f, encoding='utf-8'))
    for g in d.get('separate', {}).get('legacyQuest', []) + d.get('ambient', []):
        b = g['bnpcBase']['value']; n = g['bnpcName']['id']['value']
        for p in g['points']: inst[p.get('instanceId')] = (b, n)
ke = json.load(open('work/e25d/out/kill-evidence.json', encoding='utf-8'))
c = collections.Counter(); held = []
for r in ke['rows']:
    if r['decision'] != 'candidate': continue
    h = inst.get(r.get('layoutLevelRow'))
    if not h or h[0] != r['bnpcBaseId'] or str(h[1]) not in (r.get('pairs') or {}): continue
    other = r.get('stepNamesOtherMonsters') or []
    c['clean' if not other else 'step-names-other'] += 1
    c['why: ' + r['why'][:60]] += 1
    if other: held.append((r['questId'], r['seq'], r['bnpcBaseId'], h[1], other, r['why']))
print(dict(c)); [print('HELD', x) for x in held]
# (5)
refa = {}
n7 = 0; tot = 0
for line in gzip.open(ref + '/modules/jobs/data/actions.jsonl.gz', 'rt', encoding='utf-8'):
    r = json.loads(line); f = r['fields']; refa[r['action_id']] = (f.get('Cast100ms', 0) / 10.0, f.get('Recast100ms', 0) / 10.0, f.get('CastType'), f.get('EffectRange'), f.get('XAxisModifier'), r['name'])
j = json.load(open('work/e24/mob-action-join.json', encoding='utf-8'))
seen = {}; 
for m in j['mobs'].values():
    for a in m['actions']: seen[a['action_id']] = a['sheet']
    for u in m.get('unadopted_actions', []):
        for cnd in u.get('candidates_by_name', []) or []: seen.setdefault(cnd['action_id'], {'tc_name': cnd.get('tc_name')})
ok = bad = nameok = namebad = 0
for aid, s in seen.items():
    ra = refa.get(aid)
    if not ra: bad += 1; print('missing in ref', aid); continue
    if 'cast_sec' in s:
        same = (abs(s['cast_sec'] - ra[0]) < 1e-6 and abs(s['recast_sec'] - ra[1]) < 1e-6 and s['cast_type_raw'] == ra[2] and s['effect_range'] == ra[3] and s['x_axis_modifier'] == ra[4] and s['tc_name'] == ra[5])
        ok += same; bad += (not same)
        if not same: print('DIFF', aid, s['tc_name'], s['cast_sec'], s['recast_sec'], s['cast_type_raw'], s['effect_range'], ra)
    else:
        if s.get('tc_name') == ra[5]: nameok += 1
        else: namebad += 1; print('NAMEDIFF', aid, s.get('tc_name'), ra[5])
print('project sheet rows vs reference Action export: full-equal', ok, 'different', bad, '| name-only equal', nameok, 'diff', namebad)
for k in (870, 871, 872, 873, 390, 971, 31, 9, 97, 101, 588): print(k, k in seen, seen.get(k, {}).get('tc_name'), refa[k][5], refa[k][0])
cnt = collections.Counter()
for line in gzip.open(ref + '/modules/enemies/data/normalized_action_decisions.jsonl.gz', 'rt', encoding='utf-8'):
    a = json.loads(line)['action_id']
    if a in (7, 870, 871, 872, 873): cnt[a] += 1
print('auto ids over all 43170 NPC decisions', dict(cnt))
hp = json.load(open('data/original-client/monster-hp-v3.json', encoding='utf-8'))['maxHpByLevel']
for r in hp[18:21]: print({k: r[k] for k in ('level', 'maxHp', 'baseObserved', 'baseSource')})
