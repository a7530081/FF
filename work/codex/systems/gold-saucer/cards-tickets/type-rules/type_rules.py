"""Offline proposal for Triple Triad Ascension and Descension."""
from collections import Counter
from cards_tickets import SpecialMatch


class OpenTiming(ValueError):
    """The current card changes the capture depending on increment timing."""


class TypeMatch(SpecialMatch):
    def __init__(self, cards, types, decks, starter, rules, *, enabled=False):
        selected = frozenset(rules)
        modifiers = selected & {12, 13}
        if not enabled or len(modifiers) != 1 or selected - {10, 11, 12, 13}:
            raise ValueError("unsupported type rules")
        super().__init__(cards, decks, starter, selected - modifiers, enabled=True)
        self.types = {card: types.get(card) for card in self.cards}
        if any(type(kind) is not int or kind not in range(5) for kind in self.types.values()):
            raise ValueError("unresolved card type")
        self.direction = 1 if 12 in modifiers else -1

    def _counts(self):
        return Counter(self.types[piece[1]] for piece in self.board if piece)

    def _adjust(self, value, kind, counts):
        delta = self.direction * counts[kind] if kind else 0
        return min(10, max(1, value + delta))

    def effective_sides(self, card):
        counts = self._counts()
        return tuple(self._adjust(value, self.types[card], counts) for value in self.cards[card])

    def _captures(self, card, cell):
        before = self._counts()
        after = before.copy()
        kind = self.types[card]
        after[kind] += 1
        flips = []
        for n, attack, defense, enemy in self.neighbors(card, cell):
            if not enemy:
                continue
            defender_kind = self.types[self.board[n][1]]
            outcomes = [self.beats(self._adjust(attack, kind, counts),
                                   self._adjust(defense, defender_kind, counts))
                        for counts in (before, after)]
            if outcomes[0] != outcomes[1]:
                raise OpenTiming("increment timing changes capture")
            if outcomes[0]:
                flips.append(n)
        return sorted(flips)
