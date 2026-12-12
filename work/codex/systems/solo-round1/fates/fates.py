class Fate:
    def __init__(self,row,instance,goal,enabled=False):
        if goal<=0 or not instance:raise ValueError("invalid instance")
        self.id=row["id"]
        self.item=row["TurnInEventItem"]
        self.instance,self.goal,self.enabled=instance,goal,enabled
        self.progress=0
        self.contributions={}
        self.receipts=set()
        self.claims=set()

    def deliver(self,instance,actor,event,item,quantity,bag):
        if not self.enabled or self.instance!=instance or not actor or event in self.receipts or not item or item!=self.item:
            return False
        if quantity<=0 or quantity>self.goal-self.progress or bag.get(item,0)<quantity:return False
        bag[item]-=quantity
        self.progress+=quantity
        self.contributions[actor]=self.contributions.get(actor,0)+quantity
        self.receipts.add(event)
        return True

    def claim(self,instance,actor):
        if not self.enabled or instance!=self.instance or self.progress!=self.goal or not self.contributions.get(actor) or actor in self.claims:return False
        self.claims.add(actor)
        return True
