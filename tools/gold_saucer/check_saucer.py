"""Run from repo root: python -I -B -X utf8 -c "import sys;sys.path.insert(0,'.');import tools.gold_saucer.check_saucer" """
import json
from pathlib import Path
from .host import Ledger, SaucerHost, switch_on, MGP_ITEM_ID
from .saucer import BasicMatch, MiniTicket, paired_flips, weekly_matches

reg = json.loads(Path(__file__).with_name("register.json").read_bytes())
assert reg["switch"]["default"] == "off" and reg["switch"]["name"] == "OF_SAUCER"
assert reg["queued_for_integration"] is False and reg["enabled"] is False and reg["register"] == []
data = json.loads((Path(__file__).with_name("catalog.json")).read_text("utf-8"))
cards = {k: v["sides"] for k, v in data["cards"].items()}
assert len(cards) == 449
assert [weekly_matches("0123", w) for w in ["1234", "9993", "9923", "9123", "0123"]] == list(range(5))
assert paired_flips(4, [(0, 3, 3, True), (2, 4, 4, True)]) == {0, 2}
assert not switch_on({}) and not switch_on({"OF_SAUCER": "0"}) and switch_on({"OF_SAUCER": "1"}) and MGP_ITEM_ID == 29

h = SaucerHost()
ids = list(cards)
assert h.handle({"op": "triad.start", "id": "m", "decks": [ids[:5], ids[5:10]], "starter": 0})["ok"]
assert not h.handle({"op": "triad.start", "id": "m", "decks": [ids[:5], ids[5:10]], "starter": 0})["ok"]
assert not h.handle({"op": "triad.play", "id": "m", "actor": 1, "slot": 0, "cell": 0})["ok"]
assert not h.handle({"op": "triad.result", "id": "m"})["ok"]
n = 0
while h.matches["m"].turn is not None:
    assert h.handle({"op": "triad.npc", "id": "m"})["ok"]; n += 1
assert n == 9 and sum(h.handle({"op": "triad.result", "id": "m"})["score"]) == 10
assert not h.handle({"op": "triad.start", "id": "x", "decks": [ids[:5], ids[5:10]], "starter": 0, "rules": [4]})["ok"]
assert not h.handle({"op": "nope"})["ok"]
# ticket settlement credits MGP exactly once; no payouts -> refused
h.handle({"op": "mini.open", "id": "t", "numbers": list(range(1, 10)), "initial": 0})
for c in (1, 2, 3):
    h.handle({"op": "mini.reveal", "id": "t", "cell": c})
s = {"op": "mini.settle", "id": "t", "line": [0, 1, 2], "permitted": [[0, 1, 2]], "payouts": {}}
assert not h.handle(s)["ok"] and h.ledger.balance == 0
s["payouts"] = {"6": 8}  # FAKE test value, not game data
assert h.handle(s)["balance"] == 8 and not h.handle(s)["ok"] and h.ledger.balance == 8
l = Ledger(5)
assert l.apply("a", -5) == 0 and l.apply("a", -5) == 0
try:
    l.apply("b", -1); raise SystemExit("overdraft accepted")
except ValueError:
    pass
print("PASS gold-saucer host entry (inert, offline)")
