x=mod.Fate(r,88,2);item=r["TurnInEventItem"];bag={item:2}
def turn(e):return x.deliver(88,"actor",e,item,1,bag)
assert not turn(1);x.enabled=True
assert turn(1) and not turn(1) and not x.claim(88,"actor") and turn(2)
assert not x.claim(89,"actor") and x.claim(88,"actor") and not x.claim(88,"actor") and bag[item]==0
