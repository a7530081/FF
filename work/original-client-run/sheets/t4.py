from _s import *
res=rd("ENpcResident").rows
for k,v in res.items():
    if v['Singular'] in ("阿爾菲諾","阿莉塞") or v['Singular'].startswith(("阿爾菲諾","阿莉塞")): print(k,v['Singular'],v['Title'])
b=rd("ENpcBase",{1010430})
print([(c['name'],c['sourceColumn']) for c in b.columns][:60])
