class Cast:
    def __init__(self,enabled=False):
        self.enabled=enabled
        self.line=None
        self.completed=set()

    def cast(self,token,zone,row,bait,compatible,bag):
        if not self.enabled or self.line or token in self.completed or zone!=row["TerritoryType"] or bait not in compatible or bag.get(bait,0)<=0:return False
        self.line=(token,tuple(row[f"Item[{i}]"] for i in range(10)),bait)
        return True

    def reel(self,token,item,bite_confirmed,consume_bait,bag):
        if not self.enabled or not self.line or self.line[0]!=token:return False
        _,fish,bait=self.line
        if not bite_confirmed or not item or item not in fish or (consume_bait and bag.get(bait,0)<=0):return False
        if consume_bait:bag[bait]-=1
        bag[item]=bag.get(item,0)+1
        self.line=None
        self.completed.add(token)
        return True

    def cancel(self,token):
        if not self.enabled or not self.line or self.line[0]!=token:return False
        self.line=None
        self.completed.add(token)
        return True
