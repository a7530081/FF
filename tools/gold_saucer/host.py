"""Gold Saucer host entry (INERT). Nothing imports this; the front must call handle() only
when switch_on(os.environ) is true (OF_SAUCER=1, host-owned, never client data).
Transport-agnostic: takes/returns plain dicts. No packet opcodes are known (OPEN)."""
import json
from pathlib import Path
from .saucer import BasicMatch, MiniTicket, weekly_matches

SWITCH = "OF_SAUCER"
MGP_ITEM_ID = 29  # docs/original-client-store.md:13 (Item 29 = MGP coin); never write to gil (Item 1)
_CATALOG = Path(__file__).with_name("catalog.json")


def switch_on(env):
    return env.get(SWITCH) == "1"


class Ledger:
    """MGP balance with one-time operation ids (retransmit / relog safe)."""
    def __init__(self, balance=0):
        self.balance, self.done = int(balance), {}

    def apply(self, op_id, delta):
        if op_id in self.done:
            return self.done[op_id]
        if type(op_id) is not str or not op_id or type(delta) is not int or self.balance + delta < 0:
            raise ValueError("refused")
        self.balance += delta
        self.done[op_id] = self.balance
        return self.balance


class SaucerHost:
    def __init__(self, ledger=None, catalog=None):
        data = catalog or json.loads(_CATALOG.read_text("utf-8"))
        self.cards = {k: v["sides"] for k, v in data["cards"].items()}
        self.ledger = ledger or Ledger()
        self.matches = {}   # match id -> BasicMatch
        self.tickets = {}   # ticket id -> MiniTicket

    def handle(self, msg):
        """msg: {'op': ..., ...} -> {'ok': bool, ...}. Rule errors become ok=False, never raise."""
        try:
            return {"ok": True, **self._do(msg)}
        except (ValueError, KeyError, TypeError) as e:
            return {"ok": False, "error": str(e) or e.__class__.__name__}

    def _do(self, m):
        op = m["op"]
        if op == "triad.start":  # decks pre-approved by caller; starter drawn by host
            if m["id"] in self.matches:
                raise ValueError("duplicate-match")
            self.matches[m["id"]] = BasicMatch(self.cards, m["decks"], m["starter"], m.get("rules", ()))
            return {"turn": self.matches[m["id"]].turn}
        if op == "triad.play":
            g = self.matches[m["id"]]
            return {"flips": g.play(m["actor"], m["slot"], m["cell"]), "turn": g.turn}
        if op == "triad.npc":
            g = self.matches[m["id"]]
            return {"move": g.solo_move(g.turn if g.turn is not None else -1), "turn": g.turn}
        if op == "triad.result":
            score, winner = self.matches[m["id"]].result()
            return {"score": score, "winner": winner}  # no MGP: reward table OPEN
        if op == "weekly.matches":
            return {"matches": weekly_matches(m["ticket"], m["draw"])}
        if op == "mini.open":
            self.tickets[m["id"]] = MiniTicket(tuple(m["numbers"]), m["initial"])
            return {}
        if op == "mini.reveal":
            return {"value": self.tickets[m["id"]].reveal(m["cell"])}
        if op == "mini.settle":  # permitted lines + payouts MUST come from verified data (none shipped)
            t = self.tickets[m["id"]]
            prize = t.settle(tuple(m["line"]), {tuple(x) for x in m["permitted"]},
                             {int(k): v for k, v in m["payouts"].items()})
            return {"prize": prize, "balance": self.ledger.apply("mini:" + m["id"], prize)}
        raise ValueError("unknown-op")
