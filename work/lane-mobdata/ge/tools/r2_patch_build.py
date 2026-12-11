import re,sys
p='tools/build_ge.py'
t=open(p,encoding='utf-8').read()
t=t.replace("s['ordinaryFieldCandidate'] = s['inProjectOverlap'] and not any('(Zone)' in z for z in zones[:1]) and bool(zones)",
 "s['ordinaryFieldCandidate'] = s['inProjectOverlap'] and not any('(Zone)' in z for z in zones[:1]) and bool(zones) and 'Beacon' not in en")
old="""    rs = sorted(r['ratio'] for r in rows)
    cmp_out[name] = {'exactOrdinarySamples': len(ex), 'exactAnySamples': len(ex_all), 'rangeOrdinarySamples': len(rg), 'rows': rows,"""
new="""    ep = []
    for s in rg:
        for lvl, hpv in ((s['levelLo'], s['hpLo']), (s['levelHi'], s['hpHi'])):
            if lo <= lvl <= hi:
                o = ours_at(lvl); ep.append({'monster': s['monster'], 'level': lvl, 'ge': hpv, 'ours': round(o), 'ratio': round(hpv / o, 2), 'basis': 'range endpoint: min HP at min level, max HP at max level (assumption)'})
    eps = sorted(r['ratio'] for r in ep)
    rs = sorted(r['ratio'] for r in rows)
    cmp_out[name] = {'exactOrdinarySamples': len(ex), 'exactAnySamples': len(ex_all), 'rangeOrdinarySamples': len(rg), 'endpointSamples': len(ep),
                     'endpointRatioMedian': eps[len(eps) // 2] if eps else None, 'endpointRows': ep, 'rows': rows,"""
assert old in t
t=t.replace(old,new)
open(p,'w',encoding='utf-8').write(t)
