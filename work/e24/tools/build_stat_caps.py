"""E24 gear audit (a)5: per-slot stat caps = ItemLevel[ilvl][BaseParam id - 1] x BaseParam[param][slot column] / 1000 (T1 TC sheets
ItemLevel/BaseParam read-only via work/item-data/_lib.py; column join and rounding INFERRED, work/lane-gear-audit/audit.md 5).
Writes data/original-client/items/stat-caps.json. Usage: venv python -B work/e24/tools/build_stat_caps.py"""
import sys, json
sys.path.insert(0, 'D:/Download/remake/work/item-data')
from _lib import by_src, OUT  # noqa: E402
PARAMS = (1, 2, 3, 4, 5, 6, 19, 22, 27, 44, 45, 46)
il, _ = by_src("ItemLevel", schema=False)
bp, _ = by_src("BaseParam", schema=False)
CAT_TO_COL = {1: 4, 2: 5, 3: 6, 4: 7, 5: 8, 6: 9, 7: 10, 8: 11, 9: 12, 10: 13, 11: 14, 12: 15, 13: 16, 15: 18, 16: 19, 18: 21, 19: 22, 20: 23, 21: 24, 22: 25, 23: 26}
doc = {
    "schema": "original-client-stat-caps/1",
    "rule": "cap(ilvl, param, EquipSlotCategory) = round(itemLevel[ilvl][param] x percent[param][slotCat] / 1000)",
    "tier": "T1 sheet values (ItemLevel, BaseParam); slot-category-to-column join and rounding INFERRED (work/lane-gear-audit/audit.md 5)",
    "generator": "work/e24/tools/build_stat_caps.py",
    "itemLevel": {str(lv): {str(p): int(il[lv][p - 1] or 0) for p in PARAMS} for lv in range(1, 131) if lv in il},
    "percent": {str(p): {str(cat): int(bp[p].get(col) or 0) for cat, col in CAT_TO_COL.items()} for p in PARAMS},
}
json.dump(doc, open(OUT / "stat-caps.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("ilvl rows", len(doc["itemLevel"]), "ilvl 30 INT", doc["itemLevel"]["30"]["4"], "pct INT body", doc["percent"]["4"]["4"])
