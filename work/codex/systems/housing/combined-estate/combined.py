"""Opt-in in-memory housing integration. Only the server constructs and calls this object."""
from contextlib import contextmanager
from housing import Estate
from estate_services import EstateService
from native_storage import NativeStorage


class EstateWorld:
    def __init__(self, lottery, kinds, sale_mode, wallets, inventories, guild_authority,
                 catalogue, geometry, ordinary_withdrawal, enabled=False):
        if wallets is not lottery.purse:
            raise ValueError("separate ledgers")
        self.lottery = lottery
        self.service = EstateService(enabled=enabled)
        self.store = NativeStorage(self.service, dict(kinds), enabled=enabled)
        self.enabled = enabled
        self.mode = dict(sale_mode)
        self.inventories = inventories
        self.guild_authority = guild_authority
        self.catalogue, self.geometry, self.ordinary = catalogue, geometry, ordinary_withdrawal
        self.positions, self.used_tokens = {}, set()

    def _require(self, condition):
        if not self.enabled or not condition:
            raise ValueError("estate action unavailable")

    def _vacant(self, plot, mode):
        self._require(self.mode.get(plot)==mode and plot in self.lottery.vacant
                      and self.store.kinds.get(plot) in ('small','medium','large')
                      and plot not in self.service.estates and plot not in self.lottery.owners)

    def direct(self, actor, plot, price, eligible, plots):
        with self.lottery.lock:
            self._vacant(plot,'direct')
            estate=self.service.purchase(actor,plot,price,self.lottery.purse,plots,eligible,self.lottery.vacant)
            estate.owner=('personal',actor)
            self.lottery.owners[plot]=estate.owner
            return estate.owner

    def enter(self, round_id, plot, actor, tenure, standing, ticket, now):
        with self.lottery.lock:
            self._vacant(plot,'lottery')
            return self.lottery.enter(round_id,plot,actor,tenure,standing,ticket,now)

    def claim(self, round_id, plot, actor, standing, now):
        with self.lottery.lock:
            self._vacant(plot,'lottery')
            # Claim consumes the original escrow, then attaches the existing ownership
            # to the estate registry. Do not use EstateService.purchase for this path.
            owner=self.lottery.claim(round_id,plot,actor,standing,now)
            self.service.estates[plot]=Estate(owner,plot)
            return owner

    def _allow(self, actor, plot, action):
        estate=self.service.estates.get(plot)
        self._require(estate and plot not in self.lottery.vacant and self.lottery.owners.get(plot)==estate.owner)
        tenure,owner=estate.owner
        self._require((tenure=='personal' and owner==actor) or
                      (tenure=='guild' and self.guild_authority(actor,owner,action) is True))
        return estate

    @contextmanager
    def _at(self, actor, plot, action):
        estate=self._allow(actor,plot,action)
        # The original single-owner model has one cursor. Project the current
        # server-side character position under lock, then restore it after each call.
        position=self.positions.get(actor)
        self._require(position is None or position[0]==plot)
        estate.location=position[1] if position else 'outside'
        try:
            yield estate
        finally:
            estate.location='outside'

    def travel(self, actor, plot, destination):
        with self.lottery.lock, self._at(actor,plot,'travel') as estate:
            estate.travel(estate.owner,destination)
            if destination=='outside':
                self.positions.pop(actor,None)
            else:
                self.positions[actor]=(plot,destination)
            return destination

    def place(self, actor, plot, token, item, position):
        with self.lottery.lock, self._at(actor,plot,'place') as estate:
            self._require(token and (plot,token) not in self.used_tokens and actor in self.inventories)
            estate.place(estate.owner,token,item,position,self.inventories[actor],self.catalogue,self.geometry)
            self.used_tokens.add((plot,token))

    def deposit(self, actor, plot, token):
        with self.lottery.lock, self._at(actor,plot,'deposit') as estate:
            self.store.store(estate.owner,plot,token)

    def withdraw(self, actor, plot, token):
        with self.lottery.lock, self._at(actor,plot,'withdraw') as estate:
            held=self.service.storage.get((plot,estate.location),{})
            self._require(token in held and actor in self.inventories
                          and self.ordinary(estate.location,held[token]) is True)
            self.service.withdraw(estate.owner,plot,token,self.inventories[actor])
