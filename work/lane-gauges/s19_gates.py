# Resolve every client gate id (traits from vf[9]/helpers/ticks, actions from 0x9e6360 helpers, statuses from 0x861320
# helpers) against the TC sheets. -> gates.json
import sys, os, json, re; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _sheets import *
sys.stdout.reconfigure(encoding='utf-8')
TR, AC, ST, TT = sheet('Trait'), sheet('Action'), sheet('Status', False), sheet('TraitTransient')
H = json.load(open(os.path.join(LG,'helpers.json'))); V = json.load(open(os.path.join(LG,'gauge_traits.json')))
K = json.load(open(os.path.join(LG,'ticks.json')))
traits, actions, statuses = set(), set(), set()
for h in H.values():
    traits.update(t for t in h['traits'] if t)
    for c in h['calls']:
        m = re.match(r'action\((\d+)\)', c)
        if m: actions.add(int(m.group(1)))
        m = re.match(r'(?:hasStatus|status)\((\d+)\)', c)
        if m: statuses.add(int(m.group(1)))
for v in V.values():
    for kind, L in v['lists']:
        if kind == 'traits': traits.update(L)
        elif kind == 'statuses': statuses.update(L)
        else: actions.update(L)
def tt(i):
    r = TT.rows.get(i); 
    if not r: return None
    return next((v for k, v in r.items() if isinstance(v, str) and not k.endswith('RawHex')), None)
out = {'traits': {}, 'actions': {}, 'statuses': {}}
for t in sorted(traits):
    r = TR.rows.get(t)
    out['traits'][t] = r and dict(name=r['Name'], classJob=r['ClassJob'], classJobCategory=r['ClassJobCategory'], level=r['Level'], quest=r['Quest'], text=(tt(t) or '')[:160])
for a in sorted(actions):
    r = AC.rows.get(a)
    out['actions'][a] = r and dict(name=r['Name'], classJob=r['ClassJob'], level=r['ClassJobLevel'], classJobCategory=r['ClassJobCategory'], unlockLink=r['UnlockLink'], isPvP=r['IsPvP'])
for s in sorted(statuses):
    r = ST.rows.get(s); out['statuses'][s] = r and dict(name=r['Column0'], text=r['Column1'][:120])
json.dump(out, open(os.path.join(LG,'gates.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
for k in out:
    for i, v in out[k].items(): print(k, i, v and {x: y for x, y in v.items() if x != 'text'})
