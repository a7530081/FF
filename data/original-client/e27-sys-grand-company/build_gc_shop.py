"""Build gc-shop.json: the Grand Company seal exchange list from the installed TC sheets (read-only).

Run (only to regenerate; the checker and the front adapter do not need the install):
  REPO_ROOT=<repo> python -I -B -X utf8 build_gc_shop.py --out gc-shop.json
Reads: installed TC EXD GCShop, GCShopItemCategory, GCScripShopCategory,
       GCScripShopItem (subrow sheet), Item (names, rows used only). Writes only the --out file. Never scans the install.

Field meanings (labels kept in the output):
  GCScripShopCategory physical columns (int8 x3) = GrandCompany, Tier, SubCategory   -- names REFERENCE xivdev EXDSchema
  GCScripShopItem by offset: +0 u32 CostGCSeals, +4 i32 Item, +8 i32 RequiredGrandCompanyRank, +12 u8 SortKey
                                                                                     -- names REFERENCE xivdev EXDSchema (fields listed
                                                                                        in offset order), values MEASURED
  SubCategory 1/2/3 -> GCShopItemCategory rows 1/2/3 軍用品/武器/防具: INFERRED (same index range); SubCategory 4 -> row 4 has an
  empty name: OPEN.  Tier meaning (UI tab / rank band): OPEN.
"""
import argparse, json, os, sys
from pathlib import Path

REPO = Path(os.environ.get("REPO_ROOT", Path(__file__).resolve().parents[3]))
TC = Path(os.environ.get("E27_TC") or REPO.parent / "FINAL FANTASY XIV TC")
EXD = Path(os.environ.get("E27_EXD") or os.environ.get("TC_EXD") or TC / "素材提取/named_tables/exd").resolve()
sys.path.insert(0, str(REPO / "tools/job_audit"))
import local_excel as L                                  # noqa: E402
from _skilldefs_sheets import read_subrow_sheet          # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    gc = L.read_sheet(EXD, "GrandCompany")
    shop = L.read_sheet(EXD, "GCShop")
    subcat = L.read_sheet(EXD, "GCShopItemCategory")
    cat = L.read_sheet(EXD, "GCScripShopCategory")
    items = read_subrow_sheet(EXD, "GCScripShopItem")

    # offset-ordered columns of the subrow reader -> schema names (assert the physical layout this builder relies on)
    lay = {c["offset"]: (c["name"], c["type"], c["sourceColumn"]) for c in items.columns}
    assert lay[0][1] == 7 and lay[4][1] == 6 and lay[8][1] == 6 and lay[12][1] == 3, lay
    name_at = {lay[0][0]: "seals", lay[4][0]: "itemId", lay[8][0]: "requiredRank", lay[12][0]: "sortKey"}

    entries, item_ids = [], set()
    for cid, subs in sorted(items.rows.items()):
        if cid == 0:
            continue
        for sid, v in sorted(subs.items()):
            e = {name_at[k]: v[k] for k in name_at}
            e.update(category=cid, subrow=sid)
            entries.append(e)
            item_ids.add(e["itemId"])
    names = L.read_sheet(EXD, "Item", row_ids=item_ids | {20, 21, 22})

    categories = {}
    for cid, v in sorted(cat.rows.items()):
        if cid == 0:
            continue
        g, tier, sub = v["Column0"], v["Column1"], v["Column2"]
        sname = subcat.rows.get(sub, {}).get("Column0", "")
        categories[str(cid)] = {"grandCompany": g, "grandCompanyName": gc.rows[g]["Column0"], "tier": tier, "subCategory": sub,
                                "subCategoryName": sname or None}
    for e in entries:
        e["name"] = names.rows[e["itemId"]]["Column0"]
        e["grandCompany"] = categories[str(e["category"])]["grandCompany"]
    out = {
        "schema": "e27-sys-grand-company/gc-shop/1",
        "evidence": {
            "MEASURED": "sheet rows (sources below); item names Item.Column0 verbatim",
            "REFERENCE": "column names from xivdev EXDSchema copy in work/world-evidence-pack/.../xivdev__EXDSchema/source",
            "INFERRED": "subCategory 1-3 = GCShopItemCategory rows 1-3 (軍用品/武器/防具)",
            "OPEN": "tier meaning; subCategory 4 name (GCShopItemCategory row 4 is empty); window/packet flow of handler 0x16",
        },
        "sources": {s: L.read_sheet(EXD, s).sources for s in ("GCShop", "GCShopItemCategory", "GCScripShopCategory")},
        "subrowSources": items.sources,
        "shops": {str(k): {"grandCompany": v["Column0"]} for k, v in sorted(shop.rows.items())},
        "sealItems": {str(g): {"itemId": 19 + g, "name": names.rows[19 + g]["Column0"]} for g in (1, 2, 3)},
        "categories": categories,
        "items": entries,
    }
    for src in [src for group in out["sources"].values() for src in group] + out["subrowSources"]:
        src["path"] = "exd/" + Path(src["path"]).relative_to(EXD).as_posix()
    if Path(a.out).exists() or Path(a.out).is_symlink():
        raise SystemExit("use a fresh scratch output file")
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
    print(f"wrote {a.out}: {len(categories)} categories, {len(entries)} entries, {len(item_ids)} distinct items")


if __name__ == "__main__":
    main()
