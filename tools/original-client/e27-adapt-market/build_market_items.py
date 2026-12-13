"""E27 adapt-market: build data/original-client/e27-adapt-market/market-items.json from read-only local data.

Inputs (never written):
  - TC Item sheet (named_tables/exd, read through tools/job_audit/local_excel.py by EXH source column):
      9 Name, 16 ItemSearchCategory, 20 StackSize, 22 IsUntradable, 25 PriceMid, 26 PriceLow, 27 CanBeHq
    (column names come from tools/territory/npcs/schemas_expanded/Item.yml, the same reader docs/original-client-items.md uses)
  - data/original-client/items/shops.json (GilShopItem buy prices = Item.PriceMid of the stocked rows) -> lowest vendor price per item
  - TC Addon sheet: row 532 "僱員" (the neutral seller label) and row 548 "市場"

Selection (INFERRED, community rule "only items with an ItemSearchCategory appear on the market board"): Name not empty,
ItemSearchCategory > 0, IsUntradable false. Rows are stored as ids and numbers only; names stay in the TC sheet.

Usage (set E27_TC_EXD to named_tables/exd first):
  python -I -B -X utf8 build_market_items.py --out <file>        write
  python -I -B -X utf8 build_market_items.py --check [<file>]    rebuild in memory and compare with the committed file (exit 1 on drift)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(os.environ.get("E27_MARKET_REPO") or Path(__file__).resolve().parents[3])   # repo root (read-only inputs)
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

_exd = os.environ.get("E27_TC_EXD")
if not _exd:
    raise SystemExit("Set E27_TC_EXD to the read-only named_tables/exd directory")
EXD = Path(_exd)
SCH = ROOT / "tools/territory/npcs/schemas_expanded"
SHOPS = ROOT / "data/original-client/items/shops.json"
DEFAULT_OUT = ROOT / "data/original-client/e27-adapt-market/market-items.json"
COLS = {"Name": 9, "ItemSearchCategory": 16, "StackSize": 20, "IsUntradable": 22, "PriceMid": 25, "PriceLow": 26, "CanBeHq": 27}
ADDON_ROWS = {532: "僱員", 548: "市場"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def by_src(sheet: str, schema: bool = True) -> dict[int, dict[int, object]]:
    sh = read_sheet(EXD, sheet, SCH if schema else None)
    m = {c["name"]: c["sourceColumn"] for c in sh.columns}
    return {rid: {m[k]: x for k, x in v.items() if k in m} for rid, v in sh.rows.items()}, {c["sourceColumn"]: c["name"] for c in sh.columns}


def build() -> dict:
    items, names = by_src("Item")
    for want, col in COLS.items():
        if names.get(col) != want:
            raise SystemExit(f"Item column drift: source column {col} is {names.get(col)!r}, expected {want!r}")
    addon, _ = by_src("Addon", schema=False)
    labels = {}
    for row, text in ADDON_ROWS.items():
        got = addon.get(row, {}).get(0)
        if got != text:
            raise SystemExit(f"Addon {row} is {got!r}, expected {text!r}")
        labels[str(row)] = got

    shops = json.loads(SHOPS.read_text("utf-8"))
    vendor: dict[int, int] = {}
    for s in shops["shops"]:
        for it in s["items"]:
            p = it.get("price")
            if isinstance(p, int) and p >= 0:
                i = it["item"]
                vendor[i] = min(vendor.get(i, p), p)

    rows = []
    counts = {"named": 0, "searchable": 0, "untradableSkipped": 0, "noPriceBasis": 0, "vendorStocked": 0}
    for rid in sorted(items):
        r = items[rid]
        name = r.get(9) or ""
        if not name:
            continue
        counts["named"] += 1
        cat = int(r.get(16) or 0)
        if cat <= 0:
            continue
        if r.get(22):
            counts["untradableSkipped"] += 1
            continue
        counts["searchable"] += 1
        mid, low = int(r.get(25) or 0), int(r.get(26) or 0)
        if mid <= 0 and low <= 0:
            counts["noPriceBasis"] += 1
        v = vendor.get(rid, -1)
        if v >= 0:
            counts["vendorStocked"] += 1
        # [id, ItemSearchCategory, StackSize, PriceMid, PriceLow, CanBeHq 0/1, lowest GilShop price or -1]
        rows.append([rid, cat, int(r.get(20) or 1), mid, low, 1 if r.get(27) else 0, v])

    item_exh = EXD / "Item.exh"
    return {
        "schema": "e27-adapt-market-items/1",
        "label": "TC sheet data (engineering-checked, NOT verified in the original client); selection rule INFERRED",
        "generator": "tools/original-client/e27-adapt-market/build_market_items.py",
        "rowFields": ["id", "itemSearchCategory", "stack", "priceMid", "priceLow", "canHq", "vendorMin"],
        "itemSourceColumns": COLS,
        "sellerLabel": {"addonRow": 532, "text": labels["532"],
                        "note": "neutral label (MEASURED Addon 532). The original shows player-chosen retainer names; no retainer-name sheet exists locally. CharaMakeName (character-creation name parts, 50 columns, meaning unmapped) is the only name-style candidate: OPEN"},
        "marketLabel": {"addonRow": 548, "text": labels["548"]},
        "sources": {
            "itemExh": {"path": item_exh.relative_to(EXD).as_posix(), "sha256": sha(item_exh)},
            "shopsJson": {"path": "data/original-client/items/shops.json", "sha256": sha(SHOPS)},
        },
        "counts": dict(counts, rows=len(rows)),
        "rows": rows,
    }


def dump(doc: dict) -> str:
    head = {k: v for k, v in doc.items() if k != "rows"}
    text = json.dumps(head, ensure_ascii=False, indent=1)[:-2]
    body = ",\n".join(json.dumps(r, separators=(",", ":")) for r in doc["rows"])
    return text + ',\n "rows": [\n' + body + "\n ]\n}\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--check", nargs="?", const=str(DEFAULT_OUT))
    a = ap.parse_args()
    text = dump(build())
    if a.check:
        old = Path(a.check).read_text("utf-8")
        ok = old == text
        print("market-items rebuild == committed:", ok)
        return 0 if ok else 1
    out = Path(a.out) if a.out else DEFAULT_OUT
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(text.encode("utf-8"))
    print("wrote", out, len(text), "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
