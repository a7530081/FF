"""Optional host adapter for personal housing. It never computes a sale price."""
from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path

from estate_lottery import Standing


@dataclass(frozen=True)
class Character:
    actor: str
    levels: tuple
    company: int
    rank: int
    completed: frozenset


@dataclass(frozen=True)
class Offer:
    actor: str
    plot: tuple
    territory: int
    placard: int
    price: int
    round_id: int | None
    approved: bool


@lru_cache(maxsize=1)
def _catalogue():
    data=json.loads(Path(__file__).with_name("personal_plots.json").read_bytes())
    return {(group,slot):(zone,board,size,prereq) for group,slot,zone,board,size,prereq in data}


def qualified(actor,character,*,enabled=False):
    """Only the level and current Grand Company requirements common to both purchases."""
    if enabled is not True or type(character) is not Character or type(actor) is not str or not actor.strip():
        return None
    if type(character.actor) is not str or character.actor!=actor:
        return None
    if (type(character.levels) is not tuple or type(character.rank) is not int or
            type(character.company) is not int or character.company not in (1,2,3) or
            not 1<=character.rank<=19):
        return None
    jobs={}
    for item in character.levels:
        if type(item) is not tuple or len(item)!=2:
            return None
        job,level=item
        if (type(job) is not int or not 1<=job<=42 or job in jobs or
                type(level) is not int or not 0<=level<=100):
            return None
        jobs[job]=level
    if not jobs:
        return None
    return character.rank>=9 and max(jobs.values())>=50


def private_room(actor,character,fee,balance,*,room_authorized=False,enabled=False):
    """Host confirms the guild house, membership, available room, and current offer separately."""
    if room_authorized is not True or type(fee) is not int or fee<=0 or type(balance) is not int or balance<0:
        return None
    decision=qualified(actor,character,enabled=enabled)
    return decision if decision is not True else balance>=fee


def _valid_plot(plot):
    return type(plot) is tuple and len(plot)==3 and all(type(n) is int for n in plot) and plot[0]>0


class PersonalSales:
    """All arguments are authoritative snapshots. Call only under the host's transaction."""
    def __init__(self,world,*,enabled=False):
        self.world=world
        self.enabled=enabled

    def _check(self,actor,person,offer,round_id):
        if qualified(actor,person,enabled=self.enabled) is not True:
            raise ValueError("level, rank, or identity")
        if (type(offer) is not Offer or type(offer.actor) is not str or offer.actor!=actor or
            offer.approved is not True or not _valid_plot(offer.plot) or type(offer.territory) is not int or
            type(offer.placard) is not int or type(offer.price) is not int or offer.price<=0 or
            type(offer.round_id) is not type(round_id) or offer.round_id!=round_id):
            raise ValueError("unverified offer")
        entry=_catalogue().get(offer.plot[1:])
        if not entry or (offer.territory,offer.placard,self.world.store.kinds.get(offer.plot))!=entry[:3]:
            raise ValueError("placard or land size")
        if (type(person.completed) is not frozenset or any(type(q) is not int or q<=0 for q in person.completed) or
            (entry[3] and entry[3] not in person.completed)):
            raise ValueError("district quest")
        if round_id is not None:
            sale=self.world.lottery.rounds.get(round_id)
            if (not sale or not _valid_plot(sale.plot) or sale.plot!=offer.plot or sale.price!=offer.price or
                sale.use not in ("personal","either")):
                raise ValueError("round mismatch")

    def _funds(self,actor,offer):
        balance=self.world.lottery.purse.get(actor)
        if type(balance) is not int or balance<offer.price:
            raise ValueError("insufficient balance")

    def enter(self,actor,person,offer,ticket,now):
        with self.world.lottery.lock:
            rid=getattr(offer,"round_id",None)
            if type(rid) is not int or rid<=0 or type(now) is not int:
                raise ValueError("round required")
            self._check(actor,person,offer,rid)
            self._funds(actor,offer)
            return self.world.enter(rid,offer.plot,actor,"personal",Standing(True),ticket,now)

    def claim(self,actor,person,offer,now):
        with self.world.lottery.lock:
            rid=getattr(offer,"round_id",None)
            if type(rid) is not int or rid<=0 or type(now) is not int:
                raise ValueError("round required")
            self._check(actor,person,offer,rid)
            pending=self.world.lottery.pending.get(actor)
            bid=self.world.lottery.bids.get(pending)
            if bid is None or bid.tenure!="personal" or bid.actor!=actor or pending[0]!=rid:
                raise ValueError("personal bid required")
            return self.world.claim(rid,offer.plot,actor,Standing(True),now)

    def direct(self,actor,person,offer):
        with self.world.lottery.lock:
            self._check(actor,person,offer,None)
            self._funds(actor,offer)
            return self.world.direct(actor,offer.plot,offer.price,True,_catalogue())
