from loot import Coffers
from native import ROOT,rows,require_blocked
import json
doc=json.loads((ROOT/"data/original-client/duties/cfc-4.json").read_bytes())
table=next(row for row in doc["coffers"]["observedLootTables"] if row["treasureRow"]==93)
pool=set(table["itemIds"])
items=rows("Item",["Name","IsUnique","StackSize"],pool)
assert len(items)==len(pool) and rows("Treasure",["SGB"],{93})[93]["SGB"]>0
choice=next(i for i in pool if items[i]["StackSize"]>1)
bag=[]
def claim(service,which=choice,capacity=1,allowed=True,chest=93):return service.claim(101,chest,which,pool,bag,capacity,items,allowed)
require_blocked(lambda:claim(Coffers()))
s=Coffers(True)
require_blocked(lambda:claim(s,capacity=0));require_blocked(lambda:claim(s,which=-1));require_blocked(lambda:claim(s,allowed=False))
assert bag==[] and s.claimed=={}
assert claim(s) and not claim(s) and bag==[(choice,1)]
assert claim(s,chest=94) and bag==[(choice,2)]  # second synthetic instance of the same coffer table
print("PASS TC Treasure 93 / CFC4 observed pool, item stack, full inventory, retry, closed default")
unique=3781
bag[:]=[(unique,1)]
require_blocked(lambda:claim(s,which=unique,chest=95))
assert (101,95) not in s.claimed
