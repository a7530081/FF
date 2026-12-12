"""Opt-in deal and turn constraints. Random outcomes and eligibility arrive from an authoritative host."""
from collections import Counter
from cards_tickets import SpecialMatch

def choose_cards(pool, slots):
    slots=tuple(slots)
    if len(slots)!=5 or any(type(i) is not int or not 0<=i<len(pool) for i in slots) or len(set(slots))!=5:
        raise ValueError("five distinct offered slots required")
    return [pool[i] for i in slots]

def npc_deck_allowed(fixed, variable, proposed):
    # NPC sheet fields constrain the multiset; their physical column order is not a deal order.
    if len(proposed)!=5 or Counter(fixed)-Counter(proposed):
        return False
    return not ((Counter(proposed)-Counter(fixed))-Counter(variable))

class DealMatch:
    def __init__(self,cards,decks,starter,rules,*,enabled=False,owned=None,offers=None,
                 selections=None,swap_slots=None,reveal_slots=None,orders=None):
        if not enabled:raise ValueError("disabled")
        rules=frozenset(rules)
        if rules-{2,3,4,6,7,8,9,10,11,14,15} or any(pair<=rules for pair in ({2,3},{7,15},{8,9})):
            raise ValueError("unresolved rule set")
        if 14 in rules and rules & {3,7,15}:
            raise ValueError("deal operations with unresolved relative order")
        if 7 in rules or 15 in rules:
            if (7 in rules and offers is not None) or (15 in rules and owned is not None):raise ValueError("unexpected pool")
            pool=owned if 7 in rules else offers
            if pool is None or selections is None or len(pool)!=2 or len(selections)!=2 or decks is not None:
                raise ValueError("two confirmed collections or draft offers required")
            hands=[choose_cards(pool[a],selections[a]) for a in (0,1)]
        else:
            if selections is not None or owned is not None or offers is not None or decks is None or len(decks)!=2:
                raise ValueError("two approved decks required")
            hands=[list(d) for d in decks]
        if any(len(h)!=5 for h in hands):raise ValueError("invalid hand size")
        if 14 in rules:
            if swap_slots is None or len(swap_slots)!=2 or any(type(i) is not int or not 0<=i<5 for i in swap_slots):
                raise ValueError("two confirmed swap slots required")
            a,b=swap_slots
            hands[0][a],hands[1][b]=hands[1][b],hands[0][a]
        elif swap_slots is not None:raise ValueError("no swap rule")
        self._game=SpecialMatch(cards,hands,starter,rules & {4,6,10,11},enabled=True)
        self._ids=[list(range(5)),list(range(5))]
        if 9 in rules:
            if orders is None or len(orders)!=2 or any(len(o)!=5 or any(type(i) is not int for i in o) or set(o)!=set(range(5)) for o in orders):
                raise ValueError("two confirmed slot permutations required")
            self._order=[tuple(o) for o in orders]
        else:
            if orders is not None:raise ValueError("unexpected random order")
            self._order=[tuple(range(5))]*2 if 8 in rules else None
        if 3 in rules:
            if reveal_slots is None or len(reveal_slots)!=2 or any(len(s)!=3 or any(type(i) is not int or not 0<=i<5 for i in s) or len(set(s))!=3 for s in reveal_slots):
                raise ValueError("three distinct shown slots per side required")
            self._open=[set(s) for s in reveal_slots]
        else:
            if reveal_slots is not None:raise ValueError("unexpected disclosure slots")
            self._open=[set(range(5)) if 2 in rules else set() for _ in (0,1)]

    @property
    def turn(self):return self._game.turn

    @property
    def board(self):return tuple(self._game.board)

    def hands_for(self,viewer):
        if type(viewer) is not int or viewer not in (0,1):raise ValueError("invalid viewer")
        return tuple(tuple((s,card if viewer==owner or s in self._open[owner] else None)
                           for s,card in zip(self._ids[owner],self._game.hands[owner])) for owner in (0,1))

    def legal_slots(self,actor):
        if type(actor) is not int or actor not in (0,1) or self.turn!=actor:return ()
        ids=self._ids[actor]
        if self._order is None:return tuple(ids)
        return (next(s for s in self._order[actor] if s in ids),)

    def play(self,actor,slot,cell):
        if type(slot) is not int or slot not in self.legal_slots(actor):raise ValueError("unavailable slot")
        idx=self._ids[actor].index(slot)
        changes=self._game.play(actor,idx,cell)
        self._ids[actor].pop(idx)
        return changes

    def result(self):return self._game.result()
