class Company:
    def __init__(self,enabled=False):
        self.enabled=enabled
        self.member=None
        self.seals=0
        self.rank=None
        self.used=set()

    def join(self,company,eligible,initial):
        if not self.enabled or self.member or not eligible or company not in (1,2,3):return False
        self.member=company
        self.rank=initial
        return True

    def award(self,company,entry,amount):
        if not self.enabled or not self.member or company!=self.member or entry in self.used or amount<=0:return False
        self.seals=min(self.rank["MaxSeals"],self.seals+amount)
        self.used.add(entry)
        return True

    def promote(self,new,price,quest_ok):
        if not self.enabled or not self.rank or not quest_ok or new["Order"]!=self.rank["Order"]+1 or price<0 or self.seals<price:return False
        self.seals-=price
        self.rank=new
        return True

    def exchange(self,company,order,item,cost,inventory):
        if not self.enabled or not self.member or self.member!=company or order in self.used or cost<=0 or cost>self.seals or item<=0:return False
        inventory[item]=inventory.get(item,0)+1
        self.seals-=cost
        self.used.add(order)
        return True
