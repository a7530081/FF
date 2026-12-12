x=mod.Service();chars={"a":{"hair":7,"rename":"A"}};money={"a":10}
def hair(order,old=7,new=8):return x.preview("a",order,"hair",old,new,lambda a,b:b in (7,8),10)
reject(lambda:hair("off"));x.enabled=True;hair("cancel")
assert x.finish("a","cancel",False,chars,money) and chars["a"]["hair"]==7
hair("confirm");assert x.finish("a","confirm",True,chars,money) and chars["a"]["hair"]==8 and money["a"]==0
assert not x.finish("a","confirm",True,chars,money)
x.preview("a","name","rename","A","B",lambda a,b:b=="B",0)
assert x.finish("a","name",True,chars,money) and chars["a"]["rename"]=="B"
