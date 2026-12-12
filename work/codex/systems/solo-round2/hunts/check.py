import json
from hunts import Bill
from native import ROOT,rows,require_blocked
bill=rows("MobHuntOrderType",["OrderStart","OrderAmount","EventItem"],{0})[0]
lines=rows("MobHuntOrder",["Target","NeededKills","MobHuntReward"],{1})
targets=rows("MobHuntTarget",["Name","TerritoryType","FATE","PlaceName"],{v["Target"] for v in lines.values()})
maps=rows("Map",["TerritoryType"],{t["TerritoryType"] for t in targets.values()})
rewards=rows("MobHuntReward",["ExpReward","GilReward","CurrencyReward"],{1,2})
assert bill=={"OrderStart":1,"OrderAmount":50,"EventItem":2001361}
assert lines[1,0]["NeededKills"]==3 and targets[1]["Name"]==785 and maps[53]["TerritoryType"]==155
assert rows("TerritoryType",["Map"],{155})[155]["Map"]==53
d=json.loads((ROOT/"data/original-client/spawns/155.json").read_bytes())
assert any(g["bnpcName"]["id"]["value"]==785 for g in d["ambient"])
make=lambda num,enabled:Bill(bill,num,lines,"sample day",True,enabled)
require_blocked(lambda:make(1,False));require_blocked(lambda:make(51,True))
s=make(1,True);credit=lambda spawn,name,zone,fate:s.credit(0,spawn,name,zone,fate,targets,maps)
assert not credit(1,785,53,0) and not credit(1,785,155,5) and not credit(1,786,155,0)
assert credit(1,785,155,0) and not credit(1,785,155,0) and s.redeem(0,rewards) is None
assert credit(2,785,155,0) and credit(3,785,155,0) and not credit(4,785,155,0)
assert s.redeem(0,rewards)=={"ExpReward":0,"GilReward":1000,"CurrencyReward":8} and s.redeem(0,rewards) is None
print("PASS native order/type/subrow, Map 53 -> territory 155, 3 eligible kills, one native reward")
