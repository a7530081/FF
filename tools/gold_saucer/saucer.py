"""Pure rule fragments; callers must provide confirmed schedules and payout tables."""
from dataclasses import dataclass, field


def weekly_matches(ticket, draw):
    for value in (ticket, draw):
        if not isinstance(value,str) or len(value)!=4 or not value.isascii() or not value.isdecimal():
            raise ValueError("A four-digit ticket is required")
    matches = 0
    for a,b in zip(reversed(ticket),reversed(draw)):
        if a!=b:
            break
        matches += 1
    return matches


@dataclass
class MiniTicket:
    numbers: tuple
    initial: int
    revealed: set = field(init=False)
    settled: bool = field(default=False,init=False)

    def __post_init__(self):
        if sorted(self.numbers)!=list(range(1,10)) or self.initial not in range(9):
            raise ValueError("Invalid fixture")
        self.revealed = {self.initial}

    def reveal(self, cell):
        if self.settled or cell not in range(9) or cell in self.revealed or len(self.revealed)>=4:
            raise ValueError("Cell cannot be revealed")
        self.revealed.add(cell)
        return self.numbers[cell]

    def settle(self, line, permitted, payouts):
        if self.settled or len(self.revealed)!=4 or line not in permitted:
            raise ValueError("Cannot settle")
        if len(set(line))!=3 or len(line)!=3 or any(i not in range(9) for i in line):
            raise ValueError("Invalid line")
        total = sum(self.numbers[i] for i in line)
        prize = payouts[total]
        if type(prize) is not int or prize < 0:
            raise ValueError("Invalid prize")
        self.settled = True
        return prize


def paired_flips(rule, adjacent):
    """adjacent entries are (position, played side, opposite side, opponent-owned)."""
    if rule not in (4,6):
        raise ValueError("Unsupported special rule")
    seen = set()
    groups = {}
    for position, attack, defense, opponent in adjacent:
        if position in seen or not (1<=attack<=10 and 1<=defense<=10):
            raise ValueError("Duplicate neighbor or invalid side")
        seen.add(position)
        if rule==4 and attack!=defense:
            continue
        key = 0 if rule==4 else attack+defense
        groups.setdefault(key,[]).append((position,opponent))
    return {position for group in groups.values() if len(group)>=2 for position,opponent in group if opponent}


def ordered_play(hand):
    if not hand:
        raise ValueError("Empty hand")
    return hand[0]


class BasicMatch:
    """Run a basic match with two pre-approved decks. Starter is an external draw."""
    def __init__(self, cards, decks, starter, special_rules=()):
        if special_rules or type(starter) is not int or starter not in (0, 1):
            raise ValueError("Unsupported rules or starting player")
        if len(decks) != 2 or any(len(deck) != 5 for deck in decks):
            raise ValueError("Each player needs five cards")
        self.cards = {}
        for deck in decks:
            for card in deck:
                sides = cards.get(card)
                if sides is None or len(sides) != 4 or any(type(n) is not int or not 1 <= n <= 10 for n in sides):
                    raise ValueError("Unknown card or invalid side")
                self.cards[card] = tuple(sides)
        self.hands = [list(deck) for deck in decks]
        self.board = [None] * 9
        self.turn = starter

    def _captures(self, card, cell):
        row, col = divmod(cell, 3)
        flips = []
        for dr, dc, side, opposite in ((-1,0,0,1),(1,0,1,0),(0,-1,2,3),(0,1,3,2)):
            r, c = row + dr, col + dc
            if 0 <= r < 3 and 0 <= c < 3:
                neighbor = r * 3 + c
                piece = self.board[neighbor]
                if piece and piece[0] != self.turn and self.cards[card][side] > self.cards[piece[1]][opposite]:
                    flips.append(neighbor)
        return flips

    def play(self, actor, hand_slot, cell):
        if self.turn is None or type(actor) is not int or actor != self.turn:
            raise ValueError("Not this player's turn")
        hand = self.hands[actor]
        if type(hand_slot) is not int or not 0 <= hand_slot < len(hand) or type(cell) is not int or not 0 <= cell < 9:
            raise ValueError("Invalid hand slot or cell")
        if self.board[cell] is not None:
            raise ValueError("Cell already occupied")
        card = hand[hand_slot]
        flips = self._captures(card, cell)
        hand.pop(hand_slot)
        self.board[cell] = (actor, card)
        for n in flips:
            self.board[n] = (actor, self.board[n][1])
        self.turn = 1 - actor if None in self.board else None
        return flips

    def solo_move(self, actor):
        """Choose strongest immediate flip count, then lowest hand slot and empty cell."""
        if self.turn is None or type(actor) is not int or actor != self.turn:
            raise ValueError("Not this player's turn")
        _, slot, cell = min((-len(self._captures(card, cell)), slot, cell)
                            for slot, card in enumerate(self.hands[actor])
                            for cell, piece in enumerate(self.board) if piece is None)
        self.play(actor, slot, cell)
        return slot, cell

    def result(self):
        if self.turn is not None:
            raise ValueError("Match is still running")
        score = [len(hand) for hand in self.hands]
        for owner, _ in self.board:
            score[owner] += 1
        winner = None if score[0] == score[1] else int(score[1] > score[0])
        return tuple(score), winner
