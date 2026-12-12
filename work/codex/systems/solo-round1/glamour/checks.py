x=mod.Dresser();eq={1:35};bag={67:1}
def project():return x.project(1,35,36,eq,{36},{(35,36)})
assert not project();x.enabled=True;assert project()
def dye():return x.dye(1,35,r,8,eq,{r["id"]:67},bag)
assert dye() and not dye() and bag=={67:0} and eq=={1:35} and x.look[1]==(35,36,r["id"])
