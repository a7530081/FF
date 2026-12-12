"""Opt-in card and lottery proposals using host-confirmed periods, amounts and draws."""
from dataclasses import dataclass, field
from saucer import BasicMatch, MiniTicket, weekly_matches, paired_flips

class SpecialMatch(BasicMatch):
    def __init__(self,cards,decks,starter,rules,*,enabled=False):
        if not enabled or not set(rules) <= {4,6,8,10,11}:
            raise ValueError("unavailable rules")
        super().__init__(cards,decks,starter)
        self.rules=frozenset(rules)

    def beats(self,a,b):
        if 11 in self.rules and {a,b} == {1,10}:
            return a == (10 if 10 in self.rules else 1)
        return a<b if 10 in self.rules else a>b

    def neighbors(self,card,cell):
        row,col=divmod(cell,3)
        for dr,dc,side,opposite in ((-1,0,0,1),(1,0,1,0),(0,-1,2,3),(0,1,3,2)):
            r,c=row+dr,col+dc
            if 0<=r<3 and 0<=c<3:
                n=r*3+c
                if self.board[n]:
                    owner,other=self.board[n]
                    yield n,self.cards[card][side],self.cards[other][opposite],owner!=self.turn

    def _captures(self,card,cell):
        adjacent=list(self.neighbors(card,cell))
        special=set()
        for rule in self.rules & {4,6}:
            special.update(paired_flips(rule,adjacent))
        captured=special | {n for n,a,b,enemy in adjacent if enemy and self.beats(a,b)}
        # The extracted TC rule descriptions establish the first flip. A secondary
        # flip needs its own rule evidence before this proposal changes the board.
        for n in special:
            if any(enemy and dest not in captured and self.beats(a,b)
                   for dest,a,b,enemy in self.neighbors(self.board[n][1],n)):
                raise ValueError("unconfirmed combo outcome")
        return sorted(captured)

    def play(self,actor,hand_slot,cell):
        if 8 in self.rules and hand_slot!=0:
            raise ValueError("ordered hand")
        return super().play(actor,hand_slot,cell)

    def solo_move(self,actor):
        if 8 not in self.rules:
            return super().solo_move(actor)
        if self.turn!=actor or self.turn is None:
            raise ValueError("wrong player")
        card=self.hands[actor][0]
        cell=min((i for i,p in enumerate(self.board) if p is None),key=lambda i:(-len(self._captures(card,i)),i))
        self.play(actor,0,cell)
        return 0,cell

@dataclass
class TicketBook:
    enabled: bool = False
    balance: int = 0
    tickets: dict = field(default_factory=dict)
    redeemed: set = field(default_factory=set)

    def buy(self,kind,period,serial,price,value):
        key=(kind,period,serial)
        if not self.enabled or kind not in {"mini","jumbo"} or period is None or key in self.tickets:
            raise ValueError("unavailable ticket")
        if type(price) is not int or not 0<=price<=self.balance:
            raise ValueError("invalid charge")
        if sum(k[:2]==key[:2] for k in self.tickets)>=3:
            raise ValueError("period limit")
        if kind=="mini":
            numbers,initial=value
            ticket=MiniTicket(tuple(numbers),initial)
        else:
            weekly_matches(value,"0000")
            ticket=value
        self.tickets[key]=ticket
        self.balance-=price
        return key

    def redeem(self,key,result,payouts,*,eligible,permitted_lines=()):
        if not self.enabled or not eligible or key in self.redeemed or key not in self.tickets:
            raise ValueError("ineligible claim")
        ticket=self.tickets[key]
        if key[0]=="mini":
            prize=ticket.settle(result,permitted_lines,payouts)
        else:
            prize=payouts[weekly_matches(ticket,result)]
            if type(prize) is not int or prize<0:
                raise ValueError("invalid prize")
        self.balance+=prize
        self.redeemed.add(key)
        return prize
