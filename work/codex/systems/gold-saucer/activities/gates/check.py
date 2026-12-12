from native import read
from gates import *
guide=read("custom/002/CmnGscEstablishmentGuidance_00241",[1])
for row,names in POOLS.items():
    assert all(name in guide[row][0] for name in names)
text=read("GoldSaucerTextData",[0]);talk=read("GoldSaucerTalk",[17])
assert "10次" in text[63][0] and "4種" in talk[37][0]
p=[[1,2,3,4]]*4
assert dance(p,[[1,2,3,4]]*2+[[1,2,None,None],[None]*4])==(10,True)
assert dance(p,[[1,2,3,4]]*2+[[1,None,None,None],[None]*4])==(9,False)
assert all(str(i)+"名工作人員" in talk[row][0] for i,row in [(1,97),(2,141),(3,144)])
assert courier(2,{"a","b"},[("deliver","a"),("deliver","a"),("deliver","b")])
assert not courier(2,{"a","b"},[("deliver","a"),("spotted",None),("deliver","b")])
assert "吹飛" in text[72][0] and "躲避" in text[184][0]
assert stage_survival(["safe","out","safe"])==(1,False) and stage_survival(["safe"]*3)==(3,True)
assert "時" in guide[49][0] and "拾取Gil堆" in guide[53][0]
addons=read("Addon",[0]);assert [addons[i][0] for i in (9718,9719,9720)]==["金仙人掌怪","銀仙人掌怪","銅仙人掌怪"]
assert leap(True,[(4,"金仙人掌怪"),(4,"金仙人掌怪"),(5,"銅仙人掌怪")])==(True,{"金仙人掌怪":1,"銅仙人掌怪":1})
scores={k:v[1] for k,v in read("RideShootingTargetType",[0,1]).items() if k}
assert scores=={1:300,2:100,3:50,4:-20}
assert shooting([10,10,11,12,13],{10:1,11:2,12:3,13:4},scores)==430
assert "小雛鳥" in text[91][0] and "救" in talk[21][0] and rescue(True,True) and not rescue(True,False)
assert "特製煙球" in text[82][0] and identify("same","same",True) and not identify("same","other",True)
print("PASS 3 native pools, 8 named event components, positive and negative cases")
