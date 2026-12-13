"""Grand Company membership / seals / rank rules as a pure, side-effect-free module. Optional adapter disabled by default.

State (JSON-able dict): {"active": 0|1|2|3, "rank": {"1": n, "2": n, "3": n}, "seals": {"1": n, "2": n, "3": n}}
(GC ids = GrandCompany sheet rows: 1 黑渦團, 2 雙蛇黨, 3 不滅隊; rank 0 = not enlisted. Kawari GrandCompanyInfo carries
active_company_id + one rank byte per company in the order maelstrom, twin adder, immortal flames = ids 1, 2, 3 -- INFERRED
from the Kawari field names, the TC 7.3 packet is not mapped: OPEN.)

Every rule below is labelled. Nothing here claims client behaviour.
"""
from __future__ import annotations
import json
from pathlib import Path

TABLE = json.loads((Path(__file__).with_name("gc-table.json")).read_text("utf-8"))
RANKS = {r["rank"]: r for r in TABLE["ranks"]}
MAX_RANK = max(RANKS)
SEAL_ITEM = {int(g): v["seal"]["itemId"] for g, v in TABLE["grandCompanies"].items()}   # MEASURED items.json 20/21/22
SEAL_HARD_CAP = 200000                                                                  # MEASURED: Item stack of the three seal items
ENLIST_QUESTS = {2: (66216, 66219), 1: (66217, 66220), 3: (66218, 66221)}               # MEASURED ids; GC by quest-name suffix (INFERRED mapping of quest->GC effect)
FIRST_RANK = 1                                                                          # INFERRED: GCRank text row 1 = 二等甲兵/牙兵/鬥兵 is the lowest named rank


def new_state() -> dict:
    return {"active": 0, "rank": {"1": 0, "2": 0, "3": 0}, "seals": {"1": 0, "2": 0, "3": 0}}


def enlist(st: dict, gc: int) -> bool:
    """Join gc at FIRST_RANK. Refused when already active in any company (a second company is a separate OPEN rule: transfers cost
    seals/an item in the original; the cost is not in a local sheet that was read)."""
    if gc not in SEAL_ITEM or st["active"]:
        return False
    st["active"] = gc; st["rank"][str(gc)] = FIRST_RANK
    return True


def seal_cap(rank: int) -> int:
    return RANKS[rank]["maxSealsCol0"] if rank in RANKS else 0                          # Column0 meaning INFERRED


def add_seals(st: dict, amount: int) -> int:
    """Add seals to the active company, clipped to the rank cap (INFERRED) and never above the item stack. Returns the amount applied."""
    g = st["active"]
    if not g or amount <= 0:
        return 0
    cap = min(seal_cap(st["rank"][str(g)]), SEAL_HARD_CAP)
    have = st["seals"][str(g)]
    new = min(have + amount, cap)
    st["seals"][str(g)] = max(have, new)
    return st["seals"][str(g)] - have


def promotion_quest(gc: int, target_rank: int):
    """Quest id stored on the GrandCompanyRank row of target_rank (rows 8, 9 only). The row-keyed meaning is INFERRED."""
    row = RANKS.get(target_rank)
    return (row or {}).get("questByGc", {}).get(str(gc))


def promotion_cost(rank: int, basis: str) -> int:
    """Column1 of the row 'current' (rank being left) or 'target' (rank reached). The correct basis is OPEN: the caller must say which."""
    if basis not in ("current", "target"):
        raise ValueError("basis must be 'current' or 'target' (OPEN which one the original uses)")
    row = RANKS.get(rank if basis == "current" else rank + 1)
    return row["promotionSealsCol1"] if row else 0


def can_promote(st: dict, done_quests: set, basis: str) -> tuple[bool, str]:
    g = st["active"]
    if not g:
        return False, "not-enlisted"
    r = st["rank"][str(g)]
    if r >= MAX_RANK:
        return False, "max-rank"
    cost = promotion_cost(r, basis)
    if cost == 0:
        return False, "cost-not-in-sheet"                                               # rows 10+: promotion cost is 0 in the sheet = OPEN, refuse
    q = promotion_quest(g, r + 1)
    if q and q not in done_quests:
        return False, f"quest-{q}-not-done"
    if st["seals"][str(g)] < cost:
        return False, "seals"
    return True, "ok"


def promote(st: dict, done_quests: set, basis: str) -> bool:
    ok, _ = can_promote(st, done_quests, basis)
    if not ok:
        return False
    g = st["active"]
    st["seals"][str(g)] -= promotion_cost(st["rank"][str(g)], basis)
    st["rank"][str(g)] += 1
    return True


def rank_name(gc: int, rank: int, female: bool) -> str:
    return RANKS[rank]["names"][str(gc)]["female" if female else "male"]
