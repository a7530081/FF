class LeveJournal:
    def __init__(self,allowance,enabled=False):
        self.enabled,self.allowance=enabled,allowance
        self.active={}
        self.closed=set()

    def accept(self,row,instance,level,eligible):
        if not self.enabled or not eligible or instance in self.closed or instance in self.active or level<row["ClassJobLevel"]:return False
        cost=row["AllowanceCost"]
        if cost<0 or self.allowance<cost:return False
        self.allowance-=cost
        self.active[instance]=row
        return True

    def cancel(self,instance):
        row=self.active.get(instance)
        if not self.enabled or not row or not row["CanCancel"]:return False
        self.closed.add(instance)
        del self.active[instance]
        return True

    def report(self,instance,quest,objectives_confirmed):
        row=self.active.get(instance)
        if not self.enabled or not row or row["id"]!=quest or not objectives_confirmed:return None
        self.closed.add(instance)
        del self.active[instance]
        return row["ExpReward"],row["GilReward"]
