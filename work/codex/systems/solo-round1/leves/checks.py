x=mod.LeveJournal(r["AllowanceCost"])
def accept():return x.accept(r,1,r["ClassJobLevel"],True)
assert not accept();x.enabled=True;assert accept() and not accept() and x.allowance==0
assert x.report(1,r["id"],False) is None and x.report(1,r["id"],True)==(r["ExpReward"],r["GilReward"])
assert x.report(1,r["id"],True) is None and not accept()
