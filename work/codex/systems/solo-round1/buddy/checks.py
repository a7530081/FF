x=mod.ChocoboTravel()
wallet={"rider":r["Fare"]};hire=lambda:x.hire("rider",1,r,{(1,r["id"])},wallet)
reject(hire);x.enabled=True;hire();reject(hire)
assert wallet["rider"]==0 and not x.arrive("other",r["Location"]) and x.arrive("rider",r["Location"])
assert x.summon(3,{3}) and x.train(3,1,10) and not x.train(3,1,10) and x.xp==10
