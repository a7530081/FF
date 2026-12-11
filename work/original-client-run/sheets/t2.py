from _s import *
ids={2055,2983,3520,3296,3750,2984}
s=rd("Item",ids)
print([(c['name'],c['sourceColumn']) for c in s.columns if any(k in c['name'] for k in ("Name","Model","Equip","Level","Slot","Class"))])
for k,v in s.rows.items(): print(k,{a:b for a,b in v.items() if not a.endswith("RawHex") and any(x in a for x in ("Name","Model","Equip","Level","Class","Stain","Icon"))})
