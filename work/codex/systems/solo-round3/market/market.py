"""Offline owner escrow. A listing cannot produce a sale or a payout by itself."""
class Listings:
    def __init__(self,enabled=False):
        self.enabled=enabled
        self.open={}
        self.used=set()

    def list_item(self,actor,order,item,quantity,unit_price,bag,marketable,*,retainer,retainer_owners):
        if not self.enabled or not actor or not order or order in self.used or item not in marketable:return False
        if not retainer or retainer_owners.get(retainer)!=actor:return False
        if type(quantity)is not int or type(unit_price)is not int or min(quantity,unit_price)<=0 or bag.get(item,0)<quantity:return False
        self.open[order]=(actor,item,quantity,unit_price)
        self.used.add(order)
        bag[item]-=quantity
        return True

    def search(self,item):
        if not self.enabled:return []
        return sorted((row[3],order,row[2]) for order,row in self.open.items() if row[1]==item)

    def withdraw(self,actor,order,bag,can_hold):
        row=self.open.get(order)
        if not self.enabled or not row or row[0]!=actor or not can_hold(row[1],row[2]):return False
        bag[row[1]]=bag.get(row[1],0)+row[2]
        del self.open[order]
        return True
