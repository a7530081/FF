from _s import *
import re
s=rd("ENpcResident")
print(len(s.rows),[(c['name']) for c in s.columns][:4])
pat=re.compile("冒險者|見習|學徒|公會|會員|新手|新人|成員|戰士|劍術|幻術|咒術|槍術|弓術|格鬥|矛術|雙劍")
out=[(k,v['Singular']) for k,v in s.rows.items() if pat.search(v['Singular'])]
print(len(out))
for k,n in out[:200]: print(k,n)
