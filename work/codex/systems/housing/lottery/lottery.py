"""Offline TC land lottery rules. Only the trusted host creates rounds, sees the clock,
sets character eligibility, supplies a ticket and publishes a winner. No selection algorithm."""
from dataclasses import dataclass
from threading import RLock

DAY = 86_400

@dataclass(frozen=True)
class Round:
    plot: tuple
    price: int
    use: str
    opens: int
    result: int
    closes: int

@dataclass(frozen=True)
class Bid:
    actor: str
    tenure: str
    guild: str | None
    ticket: int

@dataclass(frozen=True)
class Standing:
    allowed: bool
    guild: str | None = None
    members: int = 0
    joined: int = 0
    can_buy_for_guild: bool = False

class Lottery:
    def __init__(self, rounds, purse, gil_max, vacant, enabled=False):
        self.rounds = dict(rounds)
        if type(gil_max) is not int or gil_max <= 0:
            raise ValueError("invalid currency limit")
        for r in self.rounds.values():
            if (len(r.plot) != 3 or type(r.price) is not int or r.price <= 0 or
                r.use not in ('personal','guild','either') or not r.opens < r.result < r.closes < r.result + 90*DAY):
                raise ValueError("invalid round")
        self.purse, self.gil_max, self.vacant = purse, gil_max, vacant
        self.enabled = enabled
        self.bids, self.winners, self.pending, self.owners = {}, {}, {}, {}
        self.lock = RLock()

    def _require(self, condition, text):
        if not self.enabled or not condition:
            raise ValueError(text)

    def _eligible(self, tenure, status, now):
        return status.allowed is True and (tenure=='personal' or
            (tenure=='guild' and status.can_buy_for_guild is True and status.guild
             and status.members>=4 and now-status.joined>=30*DAY))

    def enter(self, round_id, plot, actor, tenure, status, ticket, now):
        with self.lock:
            r = self.rounds[round_id]
            self._require(bool(actor) and r.opens<=now<r.result and r.plot==plot and plot in self.vacant,"entry unavailable")
            self._require(tenure in ('personal','guild') and r.use in ('either',tenure)
                          and self._eligible(tenure,status,now),"ineligible")
            self._require(actor not in self.pending and type(ticket) is int and ticket>0
                          and (round_id,ticket) not in self.bids,"existing entry or invalid ticket")
            self._require(self.purse.get(actor,0)>=r.price,"insufficient gil")
            bid=Bid(actor,tenure,status.guild if tenure=='guild' else None,ticket)
            self.purse[actor]-=r.price
            self.bids[round_id,ticket]=bid
            self.pending[actor]=(round_id,ticket)
            return ticket

    def publish(self, round_id, winning_ticket, now):
        with self.lock:
            r=self.rounds[round_id]
            self._require(now>=r.result and type(winning_ticket) is int
                          and (round_id,winning_ticket) in self.bids,"unknown result")
            self._require(self.winners.get(round_id,winning_ticket)==winning_ticket,"immutable result")
            self.winners[round_id]=winning_ticket

    def _lookup(self, round_id, plot, actor, now):
        r=self.rounds[round_id]
        entry=self.pending.get(actor)
        self._require(entry and entry[0]==round_id and r.plot==plot and now>=r.result
                      and round_id in self.winners,"no published result for this application")
        bid=self.bids[entry]
        return r,bid,bid.ticket==self.winners[round_id]

    def inspect(self, round_id, plot, actor, now):
        with self.lock:
            r,bid,won=self._lookup(round_id,plot,actor,now)
            if now>=r.result+90*DAY:return 'expired'
            if not won:return 'full-refund'
            return 'claim' if now<r.closes else 'half-refund'

    def claim(self, round_id, plot, actor, status, now):
        with self.lock:
            r,bid,won=self._lookup(round_id,plot,actor,now)
            self._require(won and now<r.closes and plot in self.vacant and plot not in self.owners,"not claimable")
            self._require(self._eligible(bid.tenure,status,now) and
                          (bid.tenure=='personal' or status.guild==bid.guild),"eligibility changed")
            owner=bid.guild if bid.tenure=='guild' else actor
            self.owners[plot]=(bid.tenure,owner)
            self.vacant.remove(plot)
            del self.pending[actor]
            return self.owners[plot]

    def settle(self, round_id, plot, actor, now):
        with self.lock:
            outcome=self.inspect(round_id,plot,actor,now)
            r=self.rounds[round_id]
            self._require(outcome!='claim',"winner must claim or wait for deadline")
            if outcome=='half-refund':
                self._require(r.price%2==0,"native half-gil rounding unknown")
            refund={'expired':0,'half-refund':r.price//2,'full-refund':r.price}[outcome]
            self._require(self.purse[actor]+refund<=self.gil_max,"refund would exceed gil limit")
            self.purse[actor]+=refund
            del self.pending[actor]
            return refund
