class AchievementBook:
    def __init__(self,enabled=False):
        self.enabled=enabled
        self.counts,self.events,self.claimed,self.titles={ },set(),set(),set()
        self.equipped=None

    def credit(self,row,event,observed,required):
        key=(row["id"],event)
        if not self.enabled or not observed or not event or required<=0 or key in self.events:
            return False
        self.events.add(key)
        self.counts[row["id"]]=min(required,self.counts.get(row["id"],0)+1)
        return True

    def claim(self,row,required):
        aid=row["id"]
        if not self.enabled or required<=0 or self.counts.get(aid,0)<required or aid in self.claimed:
            return None
        self.claimed.add(aid)
        if row["Title"]:self.titles.add(row["Title"])
        return row["Item"],row["Points"]

    def equip(self,title):
        if not self.enabled or title not in self.titles:raise ValueError("unearned title")
        self.equipped=title
