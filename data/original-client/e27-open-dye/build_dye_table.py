"""e27 open-dye: join existing repo data + TC sheets (read-only) into dye-table.json. Inert: nothing in src/ or the front reads it.
Usage: python -I -B -X utf8 build_dye_table.py [out.json]     env REPO_ROOT (default: 4 levels up from this file), TC_EXD (TC named_tables/exd)."""
import json, os, sys
from pathlib import Path

ROOT = Path(os.environ.get("REPO_ROOT") or Path(__file__).resolve().parents[3]).resolve()
EXD = Path(os.environ.get("TC_EXD") or os.environ.get("E27_TC_EXD") or os.environ.get("E27_EXD") or
           Path(os.environ.get("E27_TC") or ROOT.parent / "FINAL FANTASY XIV TC") / "素材提取/named_tables/exd")
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

QUEST = 66235
JUICE = 4745


def jl(p):
    return json.loads((ROOT / p).read_text("utf-8"))


def build():
    stain = read_sheet(EXD, "Stain", None).rows
    trans = read_sheet(EXD, "StainTransient", None).rows
    items = {r["id"]: r for r in jl("data/original-client/items/items.json")["rows"]}
    shops = jl("data/original-client/items/shops.json")["shops"]
    npcs = {}
    for f in sorted((ROOT / "data/original-client/npcs").glob("*.json")):
        d = json.loads(f.read_text("utf-8"))
        if not isinstance(d, dict) or "npcs" not in d:
            continue
        for n in d["npcs"]:
            npcs.setdefault(n["enpcBaseId"], []).append({"territory": d["territory"], "instanceId": n.get("instanceId"), "position": n.get("position"), "layer": n.get("layer")})

    def sellers(s):
        return [{"enpcBase": e["enpcBase"], "name": e["name"], "placements": npcs.get(e["enpcBase"], [])} for e in s["sellers"]]

    stains = []
    for sid in sorted(stain):
        s = stain[sid]
        stains.append({"stainRow": sid, "name": s["Column1"], "nameCol0": s["Column0"], "rgb": "%06X" % s["Column2"], "shade": s["Column3"], "subOrder": s["Column4"],
                       "flagCol5": s["Column5"], "flagCol6": s["Column6"], "dyeItem": trans[sid]["Column0"], "dyeItemCol1": trans[sid]["Column1"],
                       "dyeItemName": items.get(trans[sid]["Column0"], {}).get("name"), "buy": items.get(trans[sid]["Column0"], {}).get("buy")})
    dye_ids = {r["dyeItem"] for r in stains if r["dyeItem"]}

    dye_shops = []
    for s in shops:
        its = [i for i in s["items"] if i["item"] in dye_ids]
        if its:
            dye_shops.append({"shop": s["shop"], "nameTc": s["nameTc"], "questGate": s["questGate"], "festival": s["festival"], "count": len(its),
                              "items": [{"item": i["item"], "name": i["name"], "price": i["price"]} for i in its], "sellers": sellers(s)})
    juice = []
    for s in shops:
        for i in s["items"]:
            if i["item"] == JUICE:
                juice.append({"shop": s["shop"], "price": i["price"], "sellers": sellers(s)})
    q = jl(f"data/story/quests/quests/{QUEST}.json")
    qr = []
    for r in jl("data/original-client/items/quest-rewards.json")["quests"]:
        hit = [x for x in r["fixed"] + r["options"] if x["item"] in dye_ids]
        if hit:
            qr.append({"quest": r["quest"], "name": r["name"], "level": r["level"], "dyes": hit})
    issuer = q["issuer"]
    npc_doc = jl("data/original-client/npcs/%d.json" % issuer["placement"]["territoryId"])
    spawns = [n["spawn"] for n in npc_doc["npcs"] if n["enpcBaseId"] == issuer["id"]]
    if len(spawns) != 1 or spawns[0]["policy"] != "quest-gated" or spawns[0]["questIds"] != [68554]:
        raise ValueError("66235 issuer gate changed: re-evaluate closed status")
    action = read_sheet(EXD, "GeneralAction", None, row_ids={15}).rows[15]
    if action["Column4"] != 14 or action["Column0"] != q["rewards"]["generalActions"][0]["name"]:
        raise ValueError("GeneralAction 15 differs from dye unlock evidence")
    adj = {}
    for qid in (68553, 68554):
        a = jl(f"data/story/quests/quests/{qid}.json")
        adj[str(qid)] = {"name": a["name"], "level": a["requirements"]["classJobLevel"], "previous": [p["id"] for p in a["requirements"]["previousQuests"]],
                         "generalActions": a["rewards"]["generalActions"], "items": a["rewards"]["items"], "issuer": a["issuer"]["id"]}
    data = {
        "schema": "e27-open-dye/1",
        "status": "DATA ONLY; engineering join of existing repo data and TC sheets; nothing run in the client",
        "unlockQuest": {
            "questId": QUEST, "name": q["name"], "nativeId": q["nativeId"], "level": q["requirements"]["classJobLevel"],
            "classJobCategory": q["requirements"]["classJobCategory"], "previousQuests": q["requirements"]["previousQuests"], "questLock": q["requirements"]["questLock"],
            "issuer": {"enpcBaseId": q["issuer"]["id"], "name": q["issuer"]["name"], "territory": q["issuer"]["placement"]["territoryId"],
                       "levelRow": q["issuer"]["placement"]["levelId"], "position": q["issuer"]["placement"]["position"]},
            "requiredItem": {"script": "RITEM0", "item": JUICE, "name": items[JUICE]["name"], "buy": items[JUICE]["buy"], "note": "a real inventory item (Item row), NOT an EventItem"},
            "rewardItems": q["rewards"]["items"], "generalActionReward": q["rewards"]["generalActions"], "expFactor": q["rewards"]["expFactor"],
            "scriptParams": q["questParams"], "scenes": {"0": "offer", "1": "NpcTrade (item hand-over prompt)", "2": "thanks + QuestReward + LearningAction(general 15) + ScreenImage(249) + HowTo(95)", "3": "reminder"},
            "juiceVendors": juice,
            "issuerSpawnPolicyInNpcsFile": "quest-gated, questIds [68554] only (66235 not listed)",
        },
        "unlockLinkInference": {"generalAction": 15, "name": "染色", "sheetColumn4": 14, "label": "INFERRED",
                                "basis": "GeneralAction cols 4: row7 傳送=4, row8 返回=1 equal Action 5/6 UnlockLink (docs/original-client-play.md:1555); row15 col4=14. PlayerSetup 0x363 bit array: link n = byte 0x363+n//8 bit n%8 -> byte 0x364 mask 0x40.",
                                "open": "Whether the client dye window is gated by link 14 and whether LearningAction needs ACS 41 {14,1}: not measured."},
        "adjacentQuests": adj,
        "stains": stains,
        "dyeShops": dye_shops,
        "questRewardDyes": qr,
        "counts": {"stains": len(stains), "dyeItems": len(dye_ids), "dyeShops": len(dye_shops), "juiceShops": len(juice), "questRewardDyeQuests": len(qr)},
    }
    return data


if __name__ == "__main__":
    data = build()
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("dye-table.json")
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print("wrote", out, data["counts"])
