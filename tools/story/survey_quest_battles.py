"""Survey of every QuestBattle referenced by the 1,035-quest main-story chain (read-only, local data only).

Output: data/story/msq/quest-battle-survey.json (one row per quest/QuestBattle pair; docs/server-v31.md "Quest battle survey").
Inputs: data/story/msq/quests/*.json (content.questBattles, requirements, text), data/story/msq/chain.json (route membership),
        data/territories/served-index.json, state/conversion-cache/territories/<bg> (presence only),
        installed TC sheets (read-only): QuestBattle (params), Level, BNpcBase, BNpcName, TerritoryType.
Nothing is invented: a placement counts as "resolved" only when its Level row is Type 9 (BNpc) in the battle's own TerritoryType.
"""
import json
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
OUT = PROJECT / "data/story/msq/quest-battle-survey.json"
CACHE = PROJECT / "state/conversion-cache/territories"
LEVEL_COLS = ["x", "y", "z", "yaw", "radius", "object", "eventId", "map", "territory", "type"]


def r3(v):
    return round(float(v), 3)


def classify(key):
    if key.startswith("INIT_NOTAR_P_POP"):
        return "party-untargetable"
    if key.startswith("INIT_NOTAR_POP"):
        return "enemy-untargetable"
    if key.startswith("INIT_P_POP"):
        return "party"
    if key.startswith("INIT_POP"):
        return "enemy"
    if key.startswith("WARP"):
        return "warp"
    if key.startswith("LOC_POS"):
        return "marker"
    if key.startswith("CUT_SCENE"):
        return "cutscene"
    return None


_IDS = {}


def layer_instance_ids(key):
    """Instance ids present in the baked layer dumps (bg, planevent, planmap, planlive) of a pack: where a Level row could also be an LGB object."""
    if key not in _IDS:
        ids = set()
        for layer in ("bg", "planevent", "planmap", "planlive"):
            f = CACHE / key / "scene/layers" / (layer + ".json")
            if f.is_file():
                ids |= {int(m) for m in re.findall(r'"[Ii]nstanceId":\s*(\d+)', f.read_text(encoding="utf-8"))}
        _IDS[key] = ids
    return _IDS[key]


def main():
    quests = {}
    for f in (PROJECT / "data/story/msq/quests").glob("*.json"):
        q = json.loads(f.read_text(encoding="utf-8"))
        if q["content"]["questBattles"]:
            quests[q["id"]] = q
    chain = json.loads((PROJECT / "data/story/msq/chain.json").read_text(encoding="utf-8"))
    routes = {k: {qid: i for i, qid in enumerate(v)} for k, v in chain["routes"].items()}
    served = json.loads((PROJECT / "data/territories/served-index.json").read_text(encoding="utf-8"))["territories"]
    served_by_id = {v["territoryId"]: (k, v["served"]) for k, v in served.items()}

    qb_ids = {b["questBattleId"] for q in quests.values() for b in q["content"]["questBattles"]}
    sheet = read_sheet(EXD, "QuestBattle", row_ids=qb_ids)
    pairs = []
    for c in sheet.columns:
        if 4 <= c["sourceColumn"] < 224:
            v = next(v for v in sheet.columns if v["sourceColumn"] == c["sourceColumn"] + 220)
            pairs.append((c["name"], v["name"]))
    cols = sorted(sheet.columns, key=lambda c: c["sourceColumn"])[:4]

    def params(qb):
        r = sheet.rows.get(qb)
        return {r[k]: r[v] for k, v in pairs if r[k]} if r else None

    all_params = {qb: params(qb) for qb in qb_ids}
    level_ids = {v for p in all_params.values() if p for k, v in p.items() if classify(k) in
                 ("party-untargetable", "enemy-untargetable", "party", "enemy", "warp", "marker")}
    levels = read_sheet(EXD, "Level", row_ids=level_ids)

    def L(i):
        r = levels.rows.get(i)
        return dict(zip(LEVEL_COLS, [r[f"Column{n}"] for n in range(10)])) if r else None

    base_ids = {L(i)["object"] for i in level_ids if L(i) and L(i)["type"] == 9}
    bases = read_sheet(EXD, "BNpcBase", row_ids=base_ids)
    tt_ids = {t for q in quests.values() for b in q["content"]["questBattles"] for t in b["territoryIds"]}
    tts = read_sheet(EXD, "TerritoryType", row_ids=tt_ids)

    out = []
    for q in sorted(quests.values(), key=lambda q: q["order"]):
        text = {e["key"]: e["text"] for v in q["text"].values() if isinstance(v, list) for e in v if isinstance(e, dict) and "key" in e}
        for b in q["content"]["questBattles"]:
            qb, terr = b["questBattleId"], (b["territoryIds"] or [None])[0]
            p = all_params.get(qb)
            row = {"questId": q["id"], "questName": q["name"], "order": q["order"], "expansion": q["expansion"]["id"],
                   "questLevel": q["requirements"].get("classJobLevel"), "questBattleId": qb, "territoryTypeId": terr,
                   "routes": {k: r[q["id"]] for k, r in routes.items() if q["id"] in r}}
            missing = []
            if p is None:
                row.update(sheetRow=False)
                missing.append("QuestBattle %d has no row in the installed sheet" % qb)
                out.append({**row, "missing": missing})
                continue
            row["sheetRow"] = True
            row["header"] = [sheet.rows[qb][c["name"]] for c in cols]
            if terr is None:
                missing.append("the quest names no TerritoryType for this QuestBattle (content.questBattles[].territoryIds empty); "
                               "ids >= 5000 are not rows of the territory-bound QuestBattle table the other duties use (no TerritoryType column 13 link)")
            else:
                t = tts.rows[terr]
                bg = t["Column1"]
                key = bg.split("/level/")[0].split("/")[-1]
                baked = (CACHE / key / "collision/collision.rcol").is_file() and (CACHE / key / "scene").is_dir()
                row.update(territoryName=t["Column0"], bg=bg, bgKey=key, intendedUse=t["Column19"], territoryQuestBattleColumn=t["Column13"],
                           baked=baked, served=(served.get(key) or {}).get("served"), servedTerritoryId=(served.get(key) or {}).get("territoryId"))
                if not baked:
                    missing.append("bg pack %s is not baked in state/conversion-cache/territories" % key)
            place = {"enemy": [], "party": [], "enemy-untargetable": [], "party-untargetable": [], "warp": [], "marker": []}
            cut = {}
            for k, v in p.items():
                c = classify(k)
                if c == "cutscene":
                    cut[k] = v
                elif c:
                    lv = L(v)
                    if lv is None:
                        place[c].append({"param": k, "levelId": v, "resolved": False, "why": "Level row not in the installed sheet"})
                        continue
                    ent = {"param": k, "levelId": v, "type": lv["type"], "territory": lv["territory"], "position": [r3(lv["x"]), r3(lv["y"]), r3(lv["z"])],
                           "yaw": r3(lv["yaw"]), "radius": r3(lv["radius"]), "object": lv["object"]}
                    ent["resolved"] = (lv["territory"] == terr) and (lv["type"] == 9 if c != "marker" and c != "warp" else True)
                    if lv["type"] == 9 and lv["object"] in bases.rows:
                        bb = bases.rows[lv["object"]]
                        ent.update(bNpcBaseId=lv["object"], modelChara=bb["Column3"], scale=bb["Column0"])
                    if not ent["resolved"]:
                        ent["why"] = "Level row is territory %s type %s, not a BNpc in territory %s" % (lv["territory"], lv["type"], terr)
                    place[c].append(ent)
            row["placements"] = place
            if terr is not None and row.get("baked"):
                ids = layer_instance_ids(row["bgKey"])
                allp = [e for c in ("enemy", "party", "enemy-untargetable", "party-untargetable", "warp", "marker") for e in place[c]]
                row["lgbLayerHits"] = {"checkedLayers": ["bg", "planevent", "planmap", "planlive"], "placements": len(allp),
                                       "withInstanceInLayers": sum(1 for e in allp if e["levelId"] in ids),
                                       "note": "Level id compared with InstanceId of every object in the baked layer dumps of the host pack; planner.lgb is not baked "
                                               "(docs/territory-pipeline.md records its BattleNPC entries as NameId 0)"}
            row["cutscenes"] = cut
            row["counts"] = {c: len(v) for c, v in place.items()}
            row["unresolvedPlacements"] = [e["param"] for c in ("enemy", "party") for e in place[c] if not e["resolved"]]
            row["otherParams"] = sorted(k for k in p if classify(k) is None and not k.startswith(("FACE_GRAPHIC", "BGM", "DEF_", "LOC_ACTOR", "ACTOR", "ACTION_", "HOW_TO", "LOC_TALK", "BNPC_NAME")))
            row["objectiveTexts"] = {k: v for k, v in text.items() if k.startswith(("QIB_TODO", "QIB_ENEMY")) or k.endswith(("_QIB_TODO", "QIB_TODO001", "QIB_TODO_001", "QIB_TODO002"))}
            row["battleTalkKeys"] = sum(1 for k in text if "BATTLETALK" in k)
            if not place["enemy"]:
                missing.append("no INIT_POP* enemy placement in the QuestBattle params (win condition and enemies are in the QuestBattle script, not local data)")
            if row["unresolvedPlacements"]:
                missing.append("placements not tied to a BNpc Level row of the battle's own territory: " + ", ".join(row["unresolvedPlacements"]))
            if place["enemy"] and not row["objectiveTexts"]:
                missing.append("no QIB_TODO objective text in the quest text")
            missing.append("BNpcBase -> BNpcName has no client link; names only from the objective text rule (推定) or stay unconfirmed")
            missing.append("QuestBattle script (waves, triggers, win/lose, timer) is not in local data")
            row["missing"] = missing
            out.append(row)
    doc = {"schemaVersion": 1, "generatedBy": "tools/story/survey_quest_battles.py", "date": "2026-12-05",
           "scope": "every content.questBattles entry of the 1,035-quest chain (data/story/msq/quests)",
           "evidence": "engineering only: local sheets and decoded quest data; nothing run", "battles": out}
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for r in out:
        print(r["order"], r["questId"], r["questBattleId"], r["territoryTypeId"], r.get("bgKey"), "baked" if r.get("baked") else "-", r.get("counts"),
              r.get("unresolvedPlacements"), sorted(r.get("routes", {})))


if __name__ == "__main__":
    main()
