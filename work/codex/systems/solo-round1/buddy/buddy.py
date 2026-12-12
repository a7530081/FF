class ChocoboTravel:
    def __init__(self,enabled=False):
        self.enabled=enabled
        self.trip=None
        self.companion=None
        self.xp=0
        self.credited=set()

    def hire(self,actor,origin,row,open_routes,wallet):
        if not self.enabled or self.trip or not actor or (origin,row["id"]) not in open_routes or self.companion:
            raise ValueError("route unavailable")
        fare=row["Fare"]
        if fare<0 or wallet.get(actor,0)<fare:raise ValueError("fare unavailable")
        wallet[actor]-=fare
        self.trip=(actor,row["Location"])

    def arrive(self,actor,stop):
        if not self.enabled or self.trip!=(actor,stop):return False
        self.trip=None
        return True

    def summon(self,bird,owned):
        if not self.enabled or self.trip or self.companion or bird not in owned: return False
        self.companion=bird
        return True

    def train(self,bird,event,exp):
        if not self.enabled or not bird or self.companion!=bird or event in self.credited or exp<=0:return False
        self.xp+=exp
        self.credited.add(event)
        return True
