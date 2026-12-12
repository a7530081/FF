"""E27 c5-sys-grand-company: default-off front adapter for 大國防聯軍 (Grand Company) membership, seals and the seal exchange list.

Switch: OF_E27_GC=1 (read per call in on()). With the switch unset every hook is a no-op and nothing is imported from the
rules lane, so the front behaves exactly as before.

ONE rule set: membership / seal cap / promotion are NOT implemented here. They come from the open-grand-company lane
(gc_rules.py + gc-table.json; folder = register.json "rulesDir"). This module only adds
  - the seal exchange list (data/original-client/e27-sys-grand-company/gc-shop.json, MEASURED GCScripShopItem rows) and the
    purchase check against it (rank gate + seal cost from the sheet, never from the caller),
  - the packet adapter for a seal balance, built only with inventory_packets builders (835 UpdateInventorySlot, documented in
    docs/original-client-inventory-packets.md 2.1 / 4.5).
OPEN and therefore inert:
  - the container-2000 SLOT of each seal item 20/21/22 is not in our packet docs (only gil = slot 0 is). Kawari is no help:
    its CurrencyStorage field order (gil, seal, wolf mark, ...) disagrees with its own get_slot_for_id (wolf mark 4, MGP 9).
    seal_slot(gc) stays None for every company unless OF_E27_GC_SEAL_SLOTS="s1,s2,s3" (slots for GC 1,2,3) is set for a live
    measurement, and with None no packet is produced.
  - GrandCompanyInfo (membership/rank display) has no TC 7.3 opcode in data/original-client/opcodes-tc-7.3.json: no packet.
  - the effect of completing 66219/66220/66221 (enlistment) is INFERRED (gc_rules.ENLIST_QUESTS); state is per front session only
    (no host store field), so it is a dry-run ledger until the host owns it.
Nothing here claims client behaviour.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("REPO_ROOT", HERE.parents[1]))
DATA = REPO / "data/original-client/e27-sys-grand-company"
SHOP_PATH = DATA / "gc-shop.json"
# No I/O at import: event_flow imports this module unconditionally. The rules lane's folder is registered in this lane's
# register.json ("rulesDir") and read only when the switch is on.
CURRENCY_CONTAINER = 2000          # MEASURED container table (docs/original-client-inventory-packets.md section 1)

_cache: dict = {}


def on() -> bool:
    return os.environ.get("OF_E27_GC") == "1"


def seal_slot(gc: int):
    """None = OPEN (no packet). Values only from OF_E27_GC_SEAL_SLOTS="s1,s2,s3" (GC 1,2,3), for the live measurement in STATUS.md."""
    v = [x.strip() for x in os.environ.get("OF_E27_GC_SEAL_SLOTS", "").split(",")]
    return int(v[gc - 1]) if 1 <= gc <= len(v) and v[gc - 1].isdigit() else None


def rules():
    """gc_rules from the open-grand-company lane, or None when that lane is not applied (then every hook only notes it)."""
    if "rules" not in _cache:
        mod = None
        try:
            rules_dir = REPO / json.loads((DATA / "register.json").read_text("utf-8"))["rulesDir"]
        except (OSError, ValueError, KeyError):
            rules_dir = None
        if rules_dir is not None and (rules_dir / "gc_rules.py").exists():
            sys.path.insert(0, str(rules_dir))
            try:
                import gc_rules as mod   # noqa: F811
            finally:
                sys.path.remove(str(rules_dir))
        _cache["rules"] = mod
    return _cache["rules"]


def shop():
    if "shop" not in _cache:
        _cache["shop"] = json.loads(SHOP_PATH.read_text("utf-8"))
    return _cache["shop"]


def ledger(flow) -> dict | None:
    """Per-session GC state attached to the flow object (dry run; persistence is a host gap)."""
    r = rules()
    if r is None:
        return None
    st = getattr(flow, "_e27_gc", None)
    if st is None:
        st = r.new_state()
        setattr(flow, "_e27_gc", st)
    return st


# ---------------------------------------------------------------- packets (documented builders only)
def seal_packets(st: dict) -> list:
    """835 for the active company's seal item with its new total. [] while the slot is OPEN or nobody is enlisted."""
    g = st.get("active", 0)
    slot = seal_slot(g) if g else None
    if slot is None:
        return []
    import inventory_packets as ip
    item = int(shop()["sealItems"][str(g)]["itemId"])
    qty = int(st["seals"][str(g)])
    return [("UpdateInventorySlot", ip.OP["UpdateInventorySlot"],
             ip.update_inventory_slot(0, CURRENCY_CONTAINER, slot, item, qty))]


# ---------------------------------------------------------------- hooks
def on_quest_complete(flow, quest_id: int, packets: list) -> list:
    """Hook after a quest's complete flag. Enlists on 66219/66220/66221 through gc_rules (INFERRED effect). Returns notes."""
    if not on():
        return []
    r = rules()
    if r is None:
        return ["E27 GC: open-grand-company rules not applied, quest %d ignored" % quest_id]
    gc = next((g for g, (_, done) in r.ENLIST_QUESTS.items() if done == quest_id), None)
    if gc is None:
        return []
    st = ledger(flow)
    if not r.enlist(st, gc):
        return ["E27 GC: quest %d complete, enlist(%d) refused (already active %d)" % (quest_id, gc, st["active"])]
    pk = seal_packets(st)
    packets.extend(pk)
    return ["E27 GC: quest %d complete -> enlisted %d rank %d (INFERRED effect; GrandCompanyInfo OPEN, %s)"
            % (quest_id, gc, st["rank"][str(gc)], "seal 835 sent" if pk else "seal slot OPEN, no packet")]


def offer(gc: int, rank: int) -> list:
    """Exchange entries the sheet lists for gc, filtered by the sheet's rank gate. Empty rows (item 0) are never offered."""
    return [e for e in shop()["items"]
            if e["grandCompany"] == gc and e["itemId"] and e["seals"] > 0 and 0 < e["requiredRank"] <= rank]


def buy(st: dict, category: int, subrow: int, quantity: int = 1) -> tuple[bool, str, dict | None]:
    """Seal exchange check + debit. Cost and rank gate come from gc-shop.json only. The item grant itself is not done here
    (inventory grant and the 0x16 shop window flow are OPEN); the caller gets the entry to hand to the inventory flow."""
    e = next((x for x in shop()["items"] if x["category"] == category and x["subrow"] == subrow), None)
    if e is None or not e["itemId"] or e["seals"] <= 0:
        return False, "no-such-entry", None
    g = st.get("active", 0)
    if not g:
        return False, "not-enlisted", e
    if e["grandCompany"] != g:
        return False, "other-company", e
    if not (0 < e["requiredRank"] <= st["rank"][str(g)]):
        return False, "rank", e
    if quantity < 1:
        return False, "quantity", e
    cost = e["seals"] * quantity
    if st["seals"][str(g)] < cost:
        return False, "seals", e
    st["seals"][str(g)] -= cost
    return True, "ok", e
