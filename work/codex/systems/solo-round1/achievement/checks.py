x=mod.AchievementBook()
assert not x.credit(r,1,True,2)
x.enabled=True
assert x.credit(r,1,True,2) and not x.credit(r,1,True,2) and x.claim(r,2) is None
assert x.credit(r,2,True,2) and x.claim(r,2)==(r["Item"],r["Points"]) and x.claim(r,2) is None
x.equip(r["Title"]);assert x.equipped==r["Title"]
