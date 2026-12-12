class Dresser:
    def __init__(self,enabled=False):
        self.enabled=enabled
        self.look={}
        self.used=set()

    def project(self,slot,base,appearance,equipped,owned,compatible):
        if not self.enabled or equipped.get(slot)!=base or appearance not in owned or (base,appearance) not in compatible:return False
        self.look[slot]=(base,appearance,None)
        return True

    def dye(self,slot,base,stain,receipt,equipped,dye_cost,bag):
        if not self.enabled or receipt in self.used or equipped.get(slot)!=base or self.look.get(slot,(None,))[0]!=base:return False
        item=dye_cost.get(stain["id"])
        if not item or bag.get(item,0)<=0:return False
        bag[item]-=1
        self.look[slot]=(base,self.look[slot][1],stain["id"])
        self.used.add(receipt)
        return True
