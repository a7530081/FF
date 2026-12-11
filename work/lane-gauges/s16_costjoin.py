# Join cost-type cases with the Action rows (player PvE actions) that use them. -> costtype_actions.json
import sys, os, json; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _sheets import *
sys.stdout.reconfigure(encoding='utf-8')
A = sheet('Action'); C = json.load(open(os.path.join(LG,'costcases.json')))
out = {'primary': {}, 'secondary': {}}
for rid, r in A.rows.items():
    if r['IsPvP'] or not r['IsPlayerAction'] or not r['ClassJobLevel']: continue
    for kind, col, vcol in (('primary','PrimaryCostType','PrimaryCostValue'), ('secondary','SecondaryCostType','SecondaryCostValue')):
        ct = r[col]
        if str(ct) in C[kind]:
            out[kind].setdefault(str(ct), []).append([rid, r['Name'], r['ClassJob'], r['ClassJobLevel'], r[vcol]])
json.dump(out, open(os.path.join(LG,'costtype_actions.json'),'w', encoding='utf-8'), ensure_ascii=False, indent=0)
for kind in out:
    for ct, L in sorted(out[kind].items(), key=lambda x: int(x[0])):
        c = C[kind][ct]
        print(kind, ct, 'cj', c['classjobs'], 'reads', [g.split(':')[0] for g in c['gauge_reads']][:6], 'tr', c['traits'], '|', [(a[0], a[1], a[2], a[3], a[4]) for a in L[:4]], len(L))
