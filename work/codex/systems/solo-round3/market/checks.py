x=mod.Listings();bag={7:2}
def place():return x.list_item("a",1,7,2,5,bag,{7})
assert not place();x.enabled=True;assert place() and not place() and x.search(7)==[(5,1,2)]
assert not x.withdraw("b",1,bag,lambda i,n:True) and not x.withdraw("a",1,bag,lambda i,n:False)
assert x.withdraw("a",1,bag,lambda i,n:True) and bag=={7:2} and not place() and not x.search(7)
