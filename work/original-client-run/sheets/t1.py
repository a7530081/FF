from _s import *
s=rd("ClassJob",{7,1,6})
for k,v in s.rows.items(): print(k,{a:b for a,b in v.items() if not a.endswith("RawHex")})
print([ (c['name'],c['sourceColumn']) for c in s.columns])
r=rd("Race",{1})
print(r.rows, [(c['name'],c['sourceColumn']) for c in r.columns])
