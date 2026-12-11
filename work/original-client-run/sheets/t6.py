from _s import *
ids=[1003053,1003054,1004145,1004146,1004626,1004627,1007684,1007685,1010355,1010356,1010357,1010358,1002296,1000515,1005993]
b=rd("ENpcBase",set(ids))
q=set()
for i in ids:
    v=b.rows[i]; d=[(k,x) for k,x in v.items() if k.startswith("ENpcData") and x]
    print(i,d); q|={x for k,x in d if 65536<=x<80000}
Q=rd("Quest",q)
print([(c['name']) for c in Q.columns][:3])
for k,v in Q.rows.items(): print(k,v.get("Name"),v.get("Id"))
