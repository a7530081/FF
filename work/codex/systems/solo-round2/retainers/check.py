from retainers import Retainer
from native import rows,require_blocked
task=rows("RetainerTask",["ClassJobCategory","RetainerLevel","VentureCost","MaxTimemin","Task","RequiredItemLevel","RequiredGathering","IsRandom"],{1})[1]
reward=rows("RetainerTaskNormal",["Item"]+[f"Quantity[{i}]" for i in range(5)],{task["Task"]})
assert reward[1]["Quantity[0]"]==5 and rows("Item",["Name"],{reward[1]["Item"]})[5291]["Name"]
ret=Retainer("owner",True);bag={5291:5}
require_blocked(lambda:Retainer("owner").transfer("owner",bag,5291,5,True,5))
require_blocked(lambda:ret.transfer("other",bag,5291,4,True,4))
ret.transfer("owner",bag,5291,4,True,4)
ret.transfer("owner",bag,5291,2,False,2)
assert bag=={5291:3} and ret.stock=={5291:2}
submit=lambda cats,tokens:ret.send("owner",task,cats,1,0,0,tokens,100,60)
require_blocked(lambda:submit({1},2));require_blocked(lambda:submit({34},0))
assert submit({34},2)==1
require_blocked(lambda:submit({34},1))
claim=lambda when,room:ret.collect("owner",when,reward,0,bag,room)
require_blocked(lambda:claim(3699,5));require_blocked(lambda:claim(3700,4))
assert claim(3700,5)==(5291,5) and bag=={5291:8}
require_blocked(lambda:claim(3700,5))
print("PASS TC normal venture 1, owner transfer, fee/level/class, duration, full bag & duplicate")
