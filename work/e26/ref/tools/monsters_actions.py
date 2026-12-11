# join project mob-action-join (name id + bases) against reference: observed ACT action decisions (by base/name/territory/level) and
# BossMod author declarations (base->action). read-only. usage: actions.py <refroot> <out.json>
import sys, gzip, json, collections
ref, out = sys.argv[1], sys.argv[2]
def jl(p):
    with gzip.open(ref + '/' + p, 'rt', encoding='utf-8') as f:
        for line in f: yield json.loads(line)
ctx = {r['context_id']: r['context'] for r in jl('modules/enemies/data/action_contexts.jsonl.gz')}
obs = collections.defaultdict(lambda: collections.defaultdict(lambda: dict(n=0, cast=collections.Counter(), kinds=collections.Counter())))  # (base,name) -> action -> stats
obs_ctx = collections.defaultdict(set)
for d in jl('modules/enemies/data/normalized_action_decisions.jsonl.gz'):
    c = ctx.get(d['context_id'])
    if not c: continue
    k = (c['bnpc_base_id'], c['bnpc_name_id'])
    s = obs[k][d['action_id']]; s['n'] += 1; s['kinds'][d['anchor_kind']] += 1
    if d.get('advertised_cast_seconds') is not None: s['cast'][d['advertised_cast_seconds']] += 1
    obs_ctx[k].add((c['territory_id'], c['level'], c['capture_month']))
decl = collections.defaultdict(lambda: collections.defaultdict(list))  # base -> action -> [(snapshot, ns, cast)]
for d in jl('modules/enemies/data/actor_action_declarations.jsonl.gz'):
    decl[d['bnpc_base_id']][d['action_id']].append((d['snapshot'], d['namespace'], d.get('cast_seconds_candidate'), d.get('is_global73_era')))
lowctx = [(k, v) for k, v in obs_ctx.items() if any(2 <= lv <= 50 for _, lv, _ in v)]
print('observed (base,name) keys', len(obs), 'with level 2-50', len(lowctx), '| declaration bases', len(decl))
j = json.load(open('work/e24/mob-action-join.json', encoding='utf-8'))
res = []; c = collections.Counter()
for nid, m in j['mobs'].items():
    nid = int(nid); bases = sorted({p['bnpcBase'] for p in m['placements']})
    proj = {a['action_id']: a for a in m['actions']}
    o = {}; octx = set()
    for b in bases:
        for aid, s in obs.get((b, nid), {}).items():
            o.setdefault(aid, dict(n=0, cast=collections.Counter(), kinds=collections.Counter()))
            o[aid]['n'] += s['n']; o[aid]['cast'].update(s['cast']); o[aid]['kinds'].update(s['kinds'])
        octx |= obs_ctx.get((b, nid), set())
    dc = {}
    for b in bases:
        for aid, lst in decl.get(b, {}).items(): dc.setdefault(aid, []).extend(lst)
    ge_cands = set()
    for u in m.get('unadopted_actions', []):
        for cnd in u.get('candidates_by_name', []) or u.get('candidates', []) or []:
            if isinstance(cnd, dict) and 'action_id' in cnd: ge_cands.add(cnd['action_id'])
    r = dict(name=nid, tc=m['name_tc'], bases=bases, proj=sorted(proj), obs={a: dict(n=s['n'], cast=dict(s['cast']), kinds=dict(s['kinds'])) for a, s in o.items()},
             obsCtx=sorted(octx), decl={a: sorted({(x[0], x[1].split('.')[-1]) for x in l})[:3] for a, l in dc.items()}, unadoptedCands=sorted(ge_cands))
    res.append(r)
    c['mobs'] += 1
    if o: c['mobs_with_ACT_observation'] += 1
    if dc: c['mobs_with_declaration'] += 1
    if not proj and o: c['noproj_but_observed'] += 1
    if not proj and dc: c['noproj_but_declared'] += 1
    if proj and o:
        c['both'] += 1
        if set(proj) & set(o): c['both_overlap'] += 1
        if set(o) - set(proj): c['observed_extra_ids'] += 1
    if ge_cands & set(o): c['unadopted_cand_confirmed_by_obs'] += 1
    if ge_cands & set(dc): c['unadopted_cand_confirmed_by_decl'] += 1
print(dict(c))
json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
for r in res:
    if r['obs'] or r['decl']:
        print(r['name'], r['tc'], 'bases', r['bases'], '| proj', r['proj'], '| obs', {a: (s['n'], s['cast']) for a, s in r['obs'].items()}, '| ctx', r['obsCtx'][:3], '| decl', {a: v[:1] for a, v in list(r['decl'].items())[:6]}, '| cands', r['unadoptedCands'][:8])
