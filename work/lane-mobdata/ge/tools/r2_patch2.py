p='tools/build_ge.py'
t=open(p,encoding='utf-8').read()
old="    for s in rg:\n        for lvl, hpv"
new="    for s in [x for x in rg if x['levelLo'] != x['levelHi']]:\n        for lvl, hpv"
assert old in t
open(p,'w',encoding='utf-8').write(t.replace(old,new))
