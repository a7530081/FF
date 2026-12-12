x=mod.Listings();bag={7:2}
def place(owner="a"):return x.list_item("a",1,7,2,5,bag,{7},retainer=3,retainer_owners={3:owner})
assert not place();x.enabled=True;assert not place("b") and bag[7]==2;assert place() and not place() and x.search(7)==[(5,1,2)]
assert not x.withdraw("b",1,bag,lambda i,n:True) and not x.withdraw("a",1,bag,lambda i,n:False)
assert x.withdraw("a",1,bag,lambda i,n:True) and bag=={7:2} and not place() and not x.search(7)
