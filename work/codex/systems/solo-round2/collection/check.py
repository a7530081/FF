from native import rows,require_blocked
from collection import Collection
roll=rows("Item",["ItemAction","Name","AdditionalData"],{36374});songs=rows("Orchestrion",["Name"],{502})
assert roll[36374]["AdditionalData"]==502 and songs[502]["Name"]=="昏暗的深處"
adv=rows("Adventure",["Level","Emote","MinTime","MaxTime","Name"],{2162689})[2162689]
assert adv["Name"]=="阿斯塔利西亞號海盜船" and adv["Emote"]==22
bag={36374:2};s=Collection(True)
require_blocked(lambda:Collection().use_roll(36374,roll,songs,bag))
assert s.use_roll(36374,roll,songs,bag) and not s.use_roll(36374,roll,songs,bag) and bag[36374]==1
for hh,want in [(1759,False),(1800,True),(459,True),(500,False)]:
    instance=Collection(True)
    look=lambda pos,action,weather:instance.sight(2162689,adv,pos,action,hh,weather)
    assert not look(0,22,True) and not look(4876859,1,True) and not look(4876859,22,False)
    assert look(4876859,22,True)==want and not look(4876859,22,True)
print("PASS actual roll 36374 -> song 502, duplicate grant; sightseeing 4876859/emote22 and overnight boundaries")
