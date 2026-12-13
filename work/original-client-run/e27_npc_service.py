# E27 c5-sys-npc: barber (hair) and rename as a two-step preview/confirm transaction. DEFAULT OFF, no caller, no wire.
# Derived from Codex proposal work/codex/systems/solo-round3/npc/npc.py (same two-step idea), changed so that:
#  - nothing is accepted unless fee and the allowed-value test come from a verified source (both OPEN, see STATUS.md);
#  - a rename uses the project's one name rule (chara_lobby.name_problem / name_taken) instead of a caller lambda;
#  - a pending request can be aborted (client disconnect), and a finished token is never usable again.
# Single player: one actor, no multi-human handling.
from copy import deepcopy

KINDS = ('hair', 'rename')


class Service:
    def __init__(self, enabled=False, name_problem=None, name_taken=None):
        self.enabled = enabled
        self.name_problem = name_problem    # chara_lobby.name_problem
        self.name_taken = name_taken        # chara_lobby.name_taken (casefold unique)
        self.pending = {}
        self.used = set()

    def preview(self, actor, token, kind, before, after, allowed, fee):
        """fee: int gil >= 0 from a verified source (OPEN: no local sheet gives the barber price).
        allowed(before, after) -> bool from verified data (hair: HairMakeType/CharaMakeCustomize rows; OPEN mapping)."""
        if self.enabled is not True or kind not in KINDS or type(fee) is not int or fee < 0:
            raise ValueError('service unavailable')
        if not actor or not token or token in self.used or actor in self.pending or before == after:
            raise ValueError('invalid change')
        if kind == 'rename':
            if not isinstance(after, str) or not self.name_problem or not self.name_taken:
                raise ValueError('invalid change')
            if self.name_problem(after) or (after.casefold() != str(before).casefold() and self.name_taken(after)):
                raise ValueError('invalid change')
        elif not callable(allowed) or allowed(before, after) is not True:
            raise ValueError('invalid change')
        self.pending[actor] = (token, kind, deepcopy(before), deepcopy(after), fee)

    def abort(self, actor):
        """Drop an unfinished request (disconnect). The token stays unused."""
        return self.pending.pop(actor, None) is not None

    def finish(self, actor, token, confirm, characters, purses):
        request = self.pending.get(actor)
        if self.enabled is not True or not request or token != request[0]:
            return False
        _, kind, before, after, fee = request
        if type(confirm) is not bool:
            return False
        if confirm:
            if characters[actor].get(kind) != before or purses.get(actor, 0) < fee:
                return False        # request stays pending; caller may confirm again or abort
            characters[actor][kind] = after
            purses[actor] -= fee
        self.used.add(token)
        del self.pending[actor]
        return True
