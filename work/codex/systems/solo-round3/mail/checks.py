x=mod.Inbox();bag={};items={7:2}
assert not x.ingest(5,"a",items);x.enabled=True
assert x.ingest(5,"a",items) and not x.ingest(5,"b",items) and not x.open(5,"b")
assert not x.claim(5,"a",bag,lambda a:True) and x.open(5,"a")
assert not x.claim(5,"a",bag,lambda a:False) and bag=={}
assert x.claim(5,"a",bag,lambda a:True) and bag=={7:2} and not x.claim(5,"a",bag,lambda a:True)
