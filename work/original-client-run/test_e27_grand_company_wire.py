"""Offline replay for e27_grand_company_wire (E27 c5-sys-grand-company). No game, no server, no install, no state/.

Needs the open-grand-company lane applied (folder = register.json "rulesDir"): it is the single GC rule set.
Packets checked: 835 UpdateInventorySlot only (docs/original-client-inventory-packets.md 2.1, 4.5).
Run: python -I -B -X utf8 work/original-client-run/test_e27_grand_company_wire.py
"""
import os
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
for k in ("OF_E27_GC", "OF_E27_GC_SEAL_SLOTS"):
    os.environ.pop(k, None)

import e27_grand_company_wire as gcw   # noqa: E402
import inventory_packets as ip         # noqa: E402

n = 0


def ok(cond, what):
    global n
    if not cond:
        print("FAIL", what)
        sys.exit(1)
    n += 1


class Flow:   # stands in for event_flow's flow object (only attribute storage is used)
    pass


# 0. import has no I/O: an empty REPO_ROOT with the switch off must not crash the front (event_flow imports this unconditionally)
import subprocess, tempfile   # noqa: E402
with tempfile.TemporaryDirectory() as empty:
    code = "import sys; sys.path.insert(0, %r); import e27_grand_company_wire as g; print(g.on_quest_complete(object(), 66220, []))" % str(HERE)
    res = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "-c", code], capture_output=True, text=True,
                         env={**os.environ, "REPO_ROOT": empty})
ok(res.returncode == 0 and res.stdout.strip() == "[]", "empty REPO_ROOT, switch off: import ok, hook []: %s" % res.stderr[-200:])

# 1. switch off: nothing happens
f, pk = Flow(), []
ok(gcw.on() is False, "switch default off")
ok(gcw.on_quest_complete(f, 66220, pk) == [] and pk == [] and not hasattr(f, "_e27_gc"), "off: no notes, packets or state")
ok("rules" not in gcw._cache, "off: rules lane not even imported")
import json   # noqa: E402
reg = json.loads((gcw.DATA / "register.json").read_text("utf-8"))
ok(reg["defaultEnabled"] is False and reg["lane"] == "c5-sys-grand-company", "register default off")

# 2. data pinned to sheet rows (values re-read by build_gc_shop.py from the installed sheets)
s = gcw.shop()
ok({g: v["name"] for g, v in s["sealItems"].items()} == {"1": "黑渦團軍票", "2": "雙蛇黨軍票", "3": "不滅隊軍票"}, "seal item names verbatim")
ok({g: v["itemId"] for g, v in s["sealItems"].items()} == {"1": 20, "2": 21, "3": 22}, "seal item ids")
ok(s["shops"] == {"1441792": {"grandCompany": 0}, "1441793": {"grandCompany": 1}, "1441794": {"grandCompany": 2},
                  "1441795": {"grandCompany": 3}}, "GCShop rows -> GrandCompany")
ok(len(s["categories"]) == 36 and {c["grandCompany"] for c in s["categories"].values()} == {1, 2, 3}, "36 categories over 3 GCs")
ok(len(s["items"]) == 911, "911 subrows (row 0 excluded)")
vouchers = {e["itemId"]: e for e in s["items"] if e["itemId"] in (6017, 6018, 6019)}
ok({i: (e["name"], e["grandCompany"], e["seals"], e["requiredRank"]) for i, e in vouchers.items()} ==
   {6017: ("黑渦團陸行鳥券", 1, 200, 1), 6018: ("雙蛇黨陸行鳥券", 2, 200, 1), 6019: ("不滅隊陸行鳥券", 3, 200, 1)},
   "chocobo vouchers (open-chocobo gap b): 200 seals, rank 1")
ok(all(e["name"] for e in s["items"] if e["itemId"]), "every non-empty entry has a sheet name")

# 3. Both lanes must be installed for this replay. Never accept redirected rules.
ok(reg.get("register") == [], "no live entries")
ok(gcw._load_rules(dict(reg, rulesDir="../other")) is None, "reject redirected rules path")
ok(gcw._load_rules(dict(reg, defaultEnabled=True)) is None, "reject changed default")
ok(gcw.buy({}, 1, 1) == (False, "disabled", None), "no exchange with switch off")
r = gcw.rules()
ok(r is not None, "missing GC rule dependency")
ok(r.ENLIST_QUESTS[1][1] == 66220 and r.ENLIST_QUESTS[2][1] == 66219 and r.ENLIST_QUESTS[3][1] == 66221, "enlist quest map from gc_rules")

# 4. switch on, slot OPEN: state changes, no packet
os.environ["OF_E27_GC"] = "1"
f, pk = Flow(), []
ok(gcw.on_quest_complete(f, 65000, pk) == [] and pk == [], "unrelated quest: nothing")
notes = gcw.on_quest_complete(f, 66220, pk)
st = f._e27_gc
ok(st["active"] == 1 and st["rank"]["1"] == 1 and pk == [] and "slot OPEN" in notes[0], "66220 -> 黑渦團 rank 1, no packet")
ok("refused" in gcw.on_quest_complete(f, 66219, pk)[0] and st["active"] == 1 and pk == [], "second company refused")

# Restore from the unpatched host quest list, without granting seals or resetting a live ledger.
for company, pair in r.ENLIST_QUESTS.items():
    relog = Flow()
    gcw.restore_membership(relog, [pair[0]])
    ok(not hasattr(relog, "_e27_gc"), "rescue alone is not enlistment")
    gcw.restore_membership(relog, [pair[1]])
    ok(not hasattr(relog, "_e27_gc"), "missing rescue")
    gcw.restore_membership(relog, [66047, *pair])
    active = relog._e27_gc
    ok(active["active"] == company and active["rank"][str(company)] == 1 and not any(active["seals"].values()), "initial membership")
    r.add_seals(active, 20)
    gcw.restore_membership(relog, pair)
    ok(relog._e27_gc is active and active["seals"][str(company)] == 20, "same-character refresh")
    gcw.restore_membership(relog, [*pair, *r.ENLIST_QUESTS[company % 3 + 1]])
    ok(not hasattr(relog, "_e27_gc"), "conflicting company flags")
    relog.mirror = type("Mirror", (), {"completed": {pair[1]}})()
    gcw.on_quest_complete(relog, pair[1], [])
    ok(not hasattr(relog, "_e27_gc"), "completion without matching rescue")
    relog.mirror.completed.add(pair[0])
    gcw.on_quest_complete(relog, pair[1], [])
    ok(relog._e27_gc["active"] == company, "validated enlistment")
    gcw.restore_membership(relog, [])
    ok(not hasattr(relog, "_e27_gc"), "empty sync clears stale membership")

import event_flow as ef
class CompanyPlans(dict):
    aliases = {}

mirror = ef.QuestMirror()
mirror.level = 20
mirror.completed = {66047}
plans = CompanyPlans({q: dict(level=20, requirements=dict(previous=[66047], previousJoin="all"))
                      for q in (66216, 66217, 66218)})
for chosen in plans:
    other = next(q for q in plans if q != chosen)
    mirror.active[chosen] = {}
    ok(not ef._available(plans, mirror, other), "hide other active branch")
    mirror.active.clear()
    mirror.completed.add(chosen)
    ok(not ef._available(plans, mirror, other), "hide other completed branch")
    mirror.completed.remove(chosen)

# 5. exchange: sheet cost and rank only
v = vouchers[6017]
ok(gcw.buy(st, v["category"], v["subrow"]) == (False, "seals", v), "no seals -> refused")
ok(r.add_seals(st, 250) == 250, "gc_rules add_seals")
for quantity in (True, 0, -1, 0.5, "1"):
    ok(gcw.buy(st, v["category"], v["subrow"], quantity)[1] == "quantity" and st["seals"]["1"] == 250,
       "invalid quantity cannot debit")
ok(gcw.buy(st, v["category"], v["subrow"])[:2] == (True, "ok") and st["seals"]["1"] == 50, "voucher debits 200")
w = vouchers[6018]
ok(gcw.buy(st, w["category"], w["subrow"])[:2] == (False, "other-company"), "other company's list refused")
hi = next(e for e in s["items"] if e["grandCompany"] == 1 and e["requiredRank"] > 1 and e["itemId"])
r.add_seals(st, 5000)
ok(gcw.buy(st, hi["category"], hi["subrow"])[:2] == (False, "rank"), "rank gate from the sheet")
empty = next(e for e in s["items"] if not e["itemId"])
ok(gcw.buy(st, empty["category"], empty["subrow"])[:2] == (False, "no-such-entry"), "empty subrow never sold")
ok(all(e["requiredRank"] == 1 and e["grandCompany"] == 1 and e["itemId"] for e in gcw.offer(1, 1)) and gcw.offer(1, 1),
   "offer filters company, rank, empties")

# 6. slots given only for a live measurement (TEST values, not facts): 835 bytes come from the documented builder
os.environ["OF_E27_GC_SEAL_SLOTS"] = "1,2,3"
out = gcw.seal_packets(st)
ok(len(out) == 1 and out[0][:2] == ("UpdateInventorySlot", 835), "one 835")
p = out[0][2]
ok(p == ip.update_inventory_slot(0, 2000, 1, 20, st["seals"]["1"]), "payload == inventory_packets builder")
ok(struct.unpack_from("<HHII", p, 8) == (2000, 1, st["seals"]["1"], 20), "doc layout +8 container +0xa slot +0xc qty +0x10 item")
f2, pk2 = Flow(), []
gcw.on_quest_complete(f2, 66221, pk2)
ok(len(pk2) == 1 and struct.unpack_from("<HHII", pk2[0][2], 8) == (2000, 3, 0, 22), "enlist 不滅隊 -> 835 item 22 at its own slot, qty 0")
os.environ["OF_E27_GC_SEAL_SLOTS"] = "1,,3"
f3, pk3 = Flow(), []
gcw.on_quest_complete(f3, 66219, pk3)
ok(pk3 == [] and f3._e27_gc["active"] == 2, "slot unset for 雙蛇黨 -> no packet")

for malformed in ("1", "1,01,3", "65536,2,3", "a,2,3", "1,2,3,4"):
    os.environ["OF_E27_GC_SEAL_SLOTS"] = malformed
    ok(gcw.seal_packets(st) == [], "invalid measurement slots stay closed")
os.environ["OF_E27_GC_SEAL_SLOTS"] = "1,2,3"
os.environ.pop("OF_E27_GC")
ok(gcw.seal_packets(st) == [], "switch off suppresses packets even with slots")
print("OK %d checks" % n)
