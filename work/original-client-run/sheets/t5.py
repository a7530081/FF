from _s import *
import json
ids=[1010430,1008798,1046043,1001610,1005694,1002296,1002306,1000515,1004703,1005993,1010355,1010356,1010357,1010358,1003053,1003054,1004145,1004146,1004626,1004627,1007684,1007685]
b=rd("ENpcBase",set(ids)); r=rd("ENpcResident",set(ids))
for i in ids:
    v=b.rows[i]
    print(i,r.rows[i]['Singular'],{a:x for a,x in v.items() if not a.startswith("ENpcData") and not a.endswith("RawHex") and x not in (0,False)})
