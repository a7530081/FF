"""Only process an existing trusted letter. No counterparties, sending or generated rewards."""
class Inbox:
    def __init__(self,enabled=False):
        self.enabled=enabled
        self.letters={}
        self.read=set()
        self.claimed=set()

    def ingest(self,uid,recipient,items):
        if not self.enabled or not uid or not recipient or uid in self.letters or any(k<=0 or type(q)is not int or q<=0 for k,q in items.items()):return False
        self.letters[uid]=(recipient,items.copy())
        return True

    def open(self,uid,reader):
        if not self.enabled or uid not in self.letters or self.letters[uid][0]!=reader:return False
        self.read.add(uid)
        return True

    def claim(self,uid,reader,bag,can_hold):
        if not self.enabled or uid not in self.read or uid in self.claimed or self.letters[uid][0]!=reader:return False
        new=bag.copy()
        for item,quantity in self.letters[uid][1].items():new[item]=new.get(item,0)+quantity
        if not can_hold(new):return False
        bag.update(new)
        self.claimed.add(uid)
        return True
