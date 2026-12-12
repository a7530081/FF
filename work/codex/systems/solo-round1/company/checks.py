x=mod.Company()
assert not x.join(1,True,r);x.enabled=True
assert x.join(1,True,r) and not x.join(2,True,r)
assert x.award(1,1,999999) and x.seals==r["MaxSeals"] and not x.award(1,1,30)
bag={};assert not x.exchange(2,2,1,10,bag) and x.exchange(1,2,1,10,bag) and not x.exchange(1,2,1,10,bag)
n=rows[1];assert n["Order"]==r["Order"]+1 and x.promote(n,r["RequiredSeals"],True)
