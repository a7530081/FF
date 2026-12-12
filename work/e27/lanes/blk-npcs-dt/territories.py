"""Territory set of lane blk-npcs-dt and its bg grouping (read-only inputs: work/map_inventory/territories.csv)."""
import csv
from pathlib import Path

REPO = Path("D:/Download/remake")
# Union of the territory tables of x-dt-1 (STATUS.md section 4), x-dt-2 (territories.md) and x-dt-3 (STATUS.md "Territory list"),
# all of them "NPC data NO, authority serves None". Re-derived by check_blk_npcs_dt.py from those lane files.
UNION = [962, 987, 1167, 1170, 1171, 1185, 1186, 1187, 1188, 1189, 1190, 1191, 1192, 1193, 1194, 1195, 1198, 1199, 1200, 1202, 1206,
         1207, 1208, 1210, 1211, 1212, 1213, 1219, 1220, 1221, 1222, 1242, 1244, 1254, 1266, 1268, 1270, 1274, 1275, 1292, 1295, 1299, 1312]


def rows():
    with open(REPO / "work/map_inventory/territories.csv", encoding="utf-8-sig", newline="") as f:
        return {int(r["territory_id"]): r for r in csv.DictReader(f)}


def bg_table():
    """bg code -> {bgDir, ids (all TerritoryType rows sharing the bg, csv), primary (row whose Name equals the bg code), wanted}."""
    rs = rows()
    out = {}
    for t in UNION:
        r = rs[t]
        parts = r["bg_path"].split("/level/")[0]          # ex5/02_ykt_y6/twn/y6t1
        bg = parts.split("/")[-1]
        d = out.setdefault(bg, {"bgDir": "bg/" + parts, "ids": sorted(k for k, v in rs.items() if v["bg_path"].split("/level/")[0] == parts),
                                "wanted": []})
        d["wanted"].append(t)
        prim = [k for k in d["ids"] if rs[k]["name"] == bg]
        d["primary"] = prim[0] if prim else d["ids"][0]
    return out
