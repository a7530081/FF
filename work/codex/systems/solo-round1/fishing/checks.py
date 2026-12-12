x=mod.Cast();bag={100:1};item=r["Item[0]"]
def cast():return x.cast(1,r["TerritoryType"],r,100,{100},bag)
assert not cast();x.enabled=True;assert cast() and not cast()
assert not x.reel(1,-1,True,True,bag) and x.reel(1,item,True,True,bag)
assert not x.reel(1,item,True,True,bag) and bag=={100:0,item:1}
