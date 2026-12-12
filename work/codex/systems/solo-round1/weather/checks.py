x=mod.Forecast()
reject(lambda:x.update(1,0,r,0));x.enabled=True
for roll in range(100):
    expected=next(r[f"Weather[{i}]"] for i in range(8) if roll<sum(r[f"Rate[{j}]"] for j in range(i+1)))
    assert x.update(1,roll,r,roll)==expected and x.update(1,roll,r,99)==expected
reject(lambda:x.update(1,0,r,2))
