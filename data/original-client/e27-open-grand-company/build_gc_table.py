"""Build gc-table.json: Grand Company facts from the installed TC sheets (read-only) and the repo's committed data.

Run (only needed to regenerate; the checker does not need the install):
  REPO_ROOT=<repo> python -I -B -X utf8 build_gc_table.py --out gc-table.json
Reads: installed TC EXD (GrandCompany, GrandCompanyRank, GCRank*Text, GCSupply*, Quest),
       <repo>/data/original-client/{npcs,items,quests}. Writes only the --out file. Never scans the install.
Evidence labels in the output: MEASURED (sheet row / repo file), INFERRED, OPEN.
"""
import argparse, glob, json, os, sys
from pathlib import Path

REPO = Path(os.environ.get("REPO_ROOT", Path(__file__).resolve().parents[3]))
TC = Path(os.environ.get("E27_TC") or REPO.parent / "FINAL FANTASY XIV TC")
EXD = Path(os.environ.get("E27_EXD") or os.environ.get("TC_EXD") or TC / "素材提取/named_tables/exd").resolve()
sys.path.insert(0, str(REPO / "tools/job_audit")); sys.path.insert(0, str(REPO / "tools/story"))
from local_excel import read_sheet            # noqa: E402
import _msq_schema as S                        # noqa: E402

QUEST_SCHEMA = REPO / "state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml"
GC_ORDER = (1, 2, 3)                           # GrandCompany rows: 1 黑渦團 (Limsa), 2 雙蛇黨 (Gridania), 3 不滅隊 (Ul'dah)
CITY = {1: "利姆薩・羅敏沙", 2: "格里達尼亞", 3: "烏爾達哈"}
TEXT_SHEET = {1: "Limsa", 2: "Gridania", 3: "Uldah"}
RANK_QUEST_COL = {1: "Column5", 2: "Column6", 3: "Column7"}


def jload(p):
    return json.loads(Path(p).read_text("utf-8"))


def npc_index():
    out = {}
    for f in sorted(glob.glob(str(REPO / "data/original-client/npcs/*.json"))):
        try:
            d = jload(f)
        except Exception:
            continue
        for n in d.get("npcs", []):
            out.setdefault(n["enpcBaseId"], []).append((d["territory"], n))
    return out


def npc_rec(terr, n):
    return {"enpcBaseId": n["enpcBaseId"], "name": n["name"], "territoryId": terr, "position": n["position"],
            "instanceId": n.get("instanceId"), "spawnPolicy": n["spawn"]["policy"],
            "handlers": [{k: h.get(k) for k in ("kind", "handlerId", "label", "questId", "role") if h.get(k) is not None} for h in n["handlers"]]}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    gc = read_sheet(EXD, "GrandCompany"); rank = read_sheet(EXD, "GrandCompanyRank")
    names = {g: gc.rows[g]["Column0"] for g in GC_ORDER}
    assert [names[g] for g in GC_ORDER] == ["黑渦團", "雙蛇黨", "不滅隊"], names
    texts = {}
    for g in GC_ORDER:
        for sex in ("Male", "Female"):
            sh = read_sheet(EXD, f"GCRank{TEXT_SHEET[g]}{sex}Text")
            texts[(g, sex)] = [sh.rows[i]["Column0"] for i in sorted(sh.rows)]
    items = {i["id"]: i for i in jload(REPO / "data/original-client/items/items.json")["rows"]}
    seal = {}
    for g, iid in zip(GC_ORDER, (20, 21, 22)):
        it = items.get(iid)
        assert it and names[g] in it["name"], (g, iid, it)
        seal[g] = {"itemId": iid, "name": it["name"], "stack": it["stack"]}
    quest = S.read(EXD, "Quest", QUEST_SCHEMA)
    ranks = []
    for r in sorted(rank.rows):
        v = rank.rows[r]
        row = {"rank": r, "maxSealsCol0": v["Column0"], "promotionSealsCol1": v["Column1"],
               "rawIconLikeCols2to4": [v["Column2"], v["Column3"], v["Column4"]],
               "tierCol8": v["Column8"], "rankNumberCol9": v["Column9"], "flagCol10": v["Column10"],
               "names": {str(g): {"male": texts[(g, "Male")][r], "female": texts[(g, "Female")][r]} for g in GC_ORDER},
               "questByGc": {str(g): v[RANK_QUEST_COL[g]] or None for g in GC_ORDER}}
        for g in GC_ORDER:
            q = row["questByGc"][str(g)]
            if q:
                qn = quest[q]["Name"]; assert names[g] in qn, (q, qn, g)
                qr = quest[q]
                row.setdefault("questFacts", {})[str(g)] = {"questId": q, "name": qn, "requiresGrandCompany": qr["GrandCompany"], "requiresRank": qr["GrandCompanyRank"], "level": qr["ClassJobLevel[0]"]}
        ranks.append(row)
    gated = []
    for q, v in sorted(quest.items()):
        if v.get("GrandCompany") or v.get("GCTypeReward"):
            gated.append({"questId": q, "name": v["Name"], "level": v["ClassJobLevel[0]"], "grandCompany": v["GrandCompany"] or None,
                          "grandCompanyRank": v["GrandCompanyRank"] or None, "gcTypeReward": v["GCTypeReward"] or None})
    idx = npc_index()
    qset = {g["questId"] for g in gated} | {66047, 66216, 66217, 66218, 66219, 66220, 66221}
    quest_npcs = {}
    for eid, lst in idx.items():
        for terr, n in lst:
            for h in n["handlers"]:
                if h.get("kind") == "Quest" and h.get("questId") in qset:
                    quest_npcs.setdefault(h["questId"], []).append({"enpcBaseId": eid, "name": n["name"], "territoryId": terr, "role": h.get("role"), "position": n["position"]})
    gc_npcs = {}
    for eid, lst in idx.items():
        for terr, n in lst:
            hs = [h for h in n["handlers"] if h.get("kind") == "GCShop" or str(h.get("label") or "").startswith(("ComDefGrandCompany", "ComDefGCSupply"))]
            if hs:
                gc_npcs.setdefault(eid, []).append(npc_rec(terr, n))
    duty = read_sheet(EXD, "GCSupplyDuty"); dutyrw = read_sheet(EXD, "GCSupplyDutyReward"); define = read_sheet(EXD, "GCSupplyDefine")
    cat = read_sheet(EXD, "GCShopItemCategory"); gcshop = read_sheet(EXD, "GCShop")
    out = {
        "schema": "e27-open-grand-company/1",
        "label": "engineering data from installed TC sheets (MEASURED per field unless stated); nothing here was played in the client",
        "grandCompanies": {str(g): {"id": g, "name": names[g], "city": CITY[g], "cityLabel": "INFERRED from the NPC territories 128/130/132 and the enlistment quests", "seal": seal[g],
                                    "rankTextSheet": f"GCRank{TEXT_SHEET[g]}(Male|Female)Text", "gcShopHandlerId": 0x160000 + g,
                                    "gcShopHandlerLabel": "MEASURED: GCShop sheet rows 1441793..1441795 (0x160001..3), npcs/*.json handler kind GCShop carries grandCompany"} for g in GC_ORDER},
        "ranks": ranks,
        "rankColumnMeaning": {
            "Column0": "INFERRED max seals held at that rank (10000,15000..50000,80000,90000,100000x3,150000x4,200000; last equals the Item stack 200000)",
            "Column1": "INFERRED seals to promote (rows 1..9 = 2000..10000; rows 10+ = 0). Whether it is keyed by the rank being left or the rank reached is OPEN",
            "Column2-4": "OPEN (83001.., 83051.., 83101.. per rank; icon-like ids, per GC order unverified)",
            "Column5-7": "MEASURED: quest ids; the Quest names end with 黑渦團/雙蛇黨/不滅隊 in that order (asserted by the builder)",
            "Column8-10": "OPEN (tier 1..6, rank number, flag set on rows 5 and 9)"},
        "promotionQuestRequirementNote": "MEASURED: row 8 quests (66664-6) require Quest.GrandCompanyRank 7; row 9 quests (66667-9) require 8. So a row's quest is accepted at rank row-1; that it promotes to rank row is INFERRED",
        "gcGatedQuests": gated,
        "questNpcs": {str(k): v for k, v in sorted(quest_npcs.items())},
        "gcNpcs": [r for _, lst in sorted(gc_npcs.items()) for r in lst],
        "supply": {"dutyRows": len(duty.rows), "dutyColumns": len(duty.columns), "rewardRows": len(dutyrw.rows),
                   "rewardFirstRows": {str(k): [dutyrw.rows[k][f"Column{i}"] for i in range(5)] for k in (1, 2, 3, 4, 5)},
                   "defineColumn0": [define.rows[k]["Column0"] for k in sorted(define.rows)],
                   "label": "MEASURED counts; the meaning of GCSupplyDuty/Reward/Define columns is OPEN"},
        "gcShopSheets": {"GCShopRows": sorted(gcshop.rows), "GCShopItemCategory": [cat.rows[k]["Column0"] for k in sorted(cat.rows)],
                         "GCShopItemSheet": "OPEN: no GCShopItem sheet exists in the local named_tables (checked: only GCShop, GCShopItemCategory, GCScripShop*)"},
        "sources": [s for sh in (gc, rank, define, cat, gcshop) for s in sh.sources],
    }
    for src in out["sources"]:
        src["path"] = "exd/" + Path(src["path"]).relative_to(EXD).as_posix()
    if Path(a.out).exists() or Path(a.out).is_symlink():
        raise SystemExit("use a fresh scratch output file")
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
    print("wrote", a.out, len(ranks), "ranks", len(gated), "gated quests", len(out["gcNpcs"]), "gc npc rows")


if __name__ == "__main__":
    main()
