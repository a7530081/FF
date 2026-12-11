# table of candidate rows resolved by exact Sapphire-3.3 layout instance id (reference spawn_candidates); names from local TC sheet export.
import sys, json
res = json.load(open('work/e26/ref/tools/monsters_bind_out.json', encoding='utf-8'))
tc = json.load(open('work/lane-blu/wakingsands/bnpcname-tc.json', encoding='utf-8'))
def nm(i):
    v = tc.get(str(i)) if isinstance(tc, dict) else None
    if isinstance(v, dict): v = v.get('name') or v.get('Singular') or str(v)
    return v
stats = dict(agree=0, baseMismatch=0, nameNotInPairs=0, noInst=0)
rows = []
for r in res:
    if r['decision'] not in ('candidate', 'none'): continue
    hits = r['refByInstance']
    if not hits: stats['noInst'] += 1; rows.append((r, None, 'no-instance-hit')); continue
    b, n, lv, terr, layer = hits[0]
    if b != r['base']: st = 'BASE-MISMATCH'; stats['baseMismatch'] += 1
    elif n not in r['projPairs']: st = 'name-not-in-project-pairs'; stats['nameNotInPairs'] += 1
    else: st = 'agree'; stats['agree'] += 1
    rows.append((r, hits, st))
print(stats)
for r, hits, st in rows:
    if hits:
        b, n, lv, terr, layer = hits[0]
        print(f"| {r['questId']} | {r['seq']} | {r['base']} | {r['inst']} | {r['terr']} | {b}/{n} {nm(n)} | Lv{lv} | {terr}:{layer} | {st} | multi={len(hits)} |")
    else:
        print(f"| {r['questId']} | {r['seq']} | {r['base']} | {r['inst']} | {r['terr']} | - | - | refBase={r['refByBase'][:3]} pairs={[(p, nm(p)) for p in r['projPairs'][:6]]} | {st} |")
# also check bind / bind-sole agreement
ag = dis = 0
for r in res:
    if r['decision'] in ('bind', 'bind-sole') and r['refByInstance']:
        b, n = r['refByInstance'][0][:2]
        if b == r['base'] and n == r['projName']: ag += 1
        else: dis += 1; print('DISAGREE', r['questId'], r['seq'], r['base'], r['projName'], nm(r['projName']), 'ref', b, n, nm(n), r['refByInstance'][0][2:])
print('bound rows with instance hit: agree', ag, 'disagree', dis)
