"""E27 lane class-PGL: build inert per-quest blocker definitions for the PGL class quests of Lv5-30.

Reads (read-only): data/original-client/quests/class-PGL-MNK.json (client-sheet rows), data/original-client/spawns/<terr>.json
(legacy_layout_candidate, runtime_ready=false), the installed TC BNpcName / ENpcResident / EObjName sheets (names verbatim).
Writes: data/original-client/quests/e27-class-PGL/<id>.json and register.json under --out (default: the repo itself).
Nothing here is loaded by QuestCatalog; every record is registrable=false until each capability it lists is served.
"""
from __future__ import annotations
import argparse, glob, json, math, os, re, sys
from pathlib import Path

QUESTS = [66090, 66091, 66234, 66094, 66098, 66102, 66103]
SCHEMA = "e27-class-pgl-quest/1"
TABLES = Path(os.environ.get('E27_TC_EXD') or (Path(os.environ.get('E27_TC') or Path(__file__).resolve().parents[3] / 'FINAL FANTASY XIV TC') / '素材提取/named_tables/exd'))
# Capabilities event_flow.SUPPORTED_CAPABILITIES lists; accept/talk/report/kill-by-name need none.
SERVED = {"guild-join", "scene-zone-move", "hand-over", "cutscene", "quest-battle", "event-abort-cleanup", "quest-var-sync"}
STEP_CAP = {"interact-eobj": "eobj-interact", "wait-at-location": "eobj-interact", "deliver-item": "hand-over", "quest-battle": "quest-battle"}


def jload(p):
    return json.loads(Path(p).read_text("utf-8"))


def sheet_names(repo: Path, tables: Path):
    sys.path.insert(0, str(repo / "tools" / "job_audit"))
    from local_excel import read_sheet
    return {n: read_sheet(tables, n, source_columns={0}) for n in ("BNpcName", "ENpcResident", "EObjName")}


def sname(sheets, sheet, rid):
    return (sheets[sheet].rows.get(rid) or {}).get("Column0") or None


def spawn_index(repo: Path):
    """{terr: {'ambient': [group], 'quest': [group]}} from spawns/<terr>.json (legacy_layout_candidate)."""
    out = {}
    for f in sorted(glob.glob(str(repo / "data/original-client/spawns/[0-9]*.json"))):
        d = jload(f)
        t = d["territory"]["territoryType"]
        out[t] = {"ambient": d.get("ambient", []), "quest": d.get("separate", {}).get("legacyQuest", [])}
    return out


def gview(g):
    return {"groupKey": g["groupKey"], "bnpcBase": g["bnpcBase"]["value"], "bnpcNameId": g["bnpcName"]["id"]["value"],
            "tcName": g["bnpcName"]["tcName"]["value"], "levelRange": g["levelRange"]["value"] if isinstance(g["levelRange"], dict) else g["levelRange"],
            "pointCount": len(g.get("points", [])), "instanceIds": [p["instanceId"] for p in g.get("points", [])],
            "positions": [p["position"] for p in g.get("points", [])]}


def step_capabilities(step):
    """Capability tags a step needs beyond accept/talk/report/kill-by-BNpcName (derivation shared with the checker)."""
    caps = set()
    t = step["type"]
    if t in STEP_CAP:
        caps.add(STEP_CAP[t])
    for a in step.get("alsoTypes") or []:
        if a in STEP_CAP:
            caps.add(STEP_CAP[a])
    for k in step.get("kills", []):
        if k["conditionType"] == 3:
            caps.add("event-enemies")
        if k["conditionType"] == 0:
            caps.add("combo-credit")
    return caps


def build_step(s, spawns, sheets):
    targets, seen = [], set()
    for a in s.get("actors", []):
        key = (a["id"], a["kind"], a["role"])
        if key in seen or a["kind"] == "BNpcBase":
            continue
        seen.add(key)
        if a["role"] not in ("target", "area-target", "issuer"):
            continue
        sh = {"ENpcResident": "ENpcResident", "EObj": "EObjName"}.get(a["kind"])
        targets.append({"kind": a["kind"], "id": a["id"], "name": a.get("name"), "sheetName": sname(sheets, sh, a["id"]) if sh else None,
                        "territoryId": a.get("territoryId"), "position": a.get("position"), "levelRow": a.get("levelId"),
                        "placementLabel": a.get("placementLabel")})
    todos = [{"index": t["todoIndex"], "text": t["text"], "qty": t["qty"], "counter": (t.get("luaCounter") or {}).get("var"),
              "counterMax": (t.get("luaCounter") or {}).get("max"),
              "area": [{"territoryId": r["territoryId"], "position": r["position"], "radius": r["radius"], "levelType": r["levelType"], "object": r["object"]}
                       for r in t.get("areaLevelRows", [])]} for t in s.get("todos", [])]
    kills, by_base = [], {}
    for k in s.get("kill", []):
        by_base.setdefault(k["bnpcBaseId"], k)
    for base, k in by_base.items():
        rows = sorted({(r["conditionType"], r["conditionValue"]) for r in k["rawListenerRows"]})
        ctype = rows[0][0]
        vals = [v for _, v in rows]
        rec = {"bnpcBaseId": base, "conditionType": ctype, "conditionValues": vals, "bnpcNameId": None, "name": None, "nameEvidence": "OPEN",
               "spawn": None, "layoutLevelRowDetail": k.get("layoutLevelRowDetail")}
        if ctype == 1:    # listener names a BNpcName row directly (class file labels the reading INFERRED)
            nid = vals[0]
            rec.update(bnpcNameId=nid, name=sname(sheets, "BNpcName", nid), nameEvidence="listener ConditionType 1 -> BNpcName row (reading INFERRED in class file); string verbatim from TC sheet")
            hits = [(t, gview(g)) for t, d in spawns.items() for g in d["ambient"] if g["bnpcBase"]["value"] == base and g["bnpcName"]["id"]["value"] == nid]
            rec["spawn"] = [{"territoryId": t, "tier": "legacy_layout_candidate", "runtimeReady": False, **{x: v for x, v in h.items() if x not in ("instanceIds", "positions")}, "positions": h["positions"]} for t, h in hits]
        elif ctype == 3:  # listener names Level rows; match them to legacyQuest instanceIds
            want = set(vals)
            hit = [(t, gview(g)) for t, d in spawns.items() for g in d["quest"] if g["bnpcBase"]["value"] == base and want <= set(gview(g)["instanceIds"])]
            if hit:
                t, h = hit[0]
                rec.update(bnpcNameId=h["bnpcNameId"], name=sname(sheets, "BNpcName", h["bnpcNameId"]),
                           nameEvidence=f"listener Level rows == legacyQuest instanceIds of {h['groupKey']} (exact set match); name via legacy export (tier legacy_layout_candidate, INFERRED for 7.3)")
                rec["spawn"] = [{"territoryId": t, "tier": "legacy_layout_candidate", "runtimeReady": False,
                                 **{x: v for x, v in h.items() if x != "instanceIds"}, "matchedInstanceIds": sorted(want & set(h["instanceIds"]))}]
        else:             # ctype 0: no BNpcName in the row; list ambient candidates for the base, select none
            c = [{"territoryId": t, **{x: v for x, v in gview(g).items() if x not in ("instanceIds", "positions")}} for t, d in spawns.items() for g in d["ambient"] if g["bnpcBase"]["value"] == base]
            rec["nameCandidates"] = c
        kills.append(rec)
    return {"seq": s["seq"], "type": s["type"], "alsoTypes": s.get("alsoTypes") or [], "journalText": (s.get("journalText") or {}).get("text"),
            "journalMapping": "INFERRED (SEQ_nn text row = nn-th sequence; verified by hand on 65882 only)",
            "targets": targets, "todos": todos, "kills": kills, "scenesMapped": (s.get("scenes") or {}).get("mapped"),
            "sceneBasis": (s.get("scenes") or {}).get("basis"), "killCountPerTarget": s.get("killCountPerTarget"),
            "eventItems": s.get("luaEventItems"), "tradeItems": s.get("luaTradeItems")}


# Hand-written blocker text; ids/rows are checked against the data by check_class_pgl.py.
BLOCKERS = {
    66090: {"capabilities": ["eobj-interact", "event-enemies", "hand-over"],
            "blockers": [
                "seq1 interact-eobj: EObj 2001280-2001283, 2001285 (古舊金幣) have no Level-row placement (placementLabel unknown); area rows are 4 radius-203 type-51 circles in terr 130, qty 5, counter UI8AH max 5",
                "seq3 event enemies: BNpcBase 131 spawned by EObj 2001541-2001544 (試煉之岩, no placement); 4 listener Level rows 4068746/4068756/4068761/4068766 equal legacyQuest layer QST_CLSPGL_050 instanceIds in spawns/140.json (土元精 BNpcName 113, Lv4-5); ToDo qty 5 / killCountPerTarget 5 but counter UI8AH max 4 and only 4 rows (OPEN which is right)",
                "seq2 deliver-item 古舊金幣 to 哈蒙 is the only served piece (hand-over, needs OF_QUEST_ALLOW_HANDOVER=1)",
                "scene dispatch: order-dp only (unassignedContentScenes 13,15,17,19,21)"],
            "open": ["BNpcName 113 for base 131 is legacy-export evidence only (client LGB has 0 BattleNPC)", "how the 試煉之岩 spawns its enemy after 連擊 (no data)"]},
    66091: {"capabilities": ["eobj-interact", "combo-credit"],
            "blockers": [
                "seq1 interact-eobj 木人 hit with 連擊 (Action 53): Level rows exist only for EObj 2001718-2001722 (terr 130, levelType 45); 2001514-2001518 and ENpc 1004382-1004392 are 'present' actors with no placement; ToDo qty 8 vs counter UI8AH max 5 vs journal 5 (OPEN)",
                "seq3 kill listener BNpcBase 771 ConditionType 0 (no BNpcName in the row); journal says 盧恩族護甲手 and area is terr 141 (-246.679,19.477,-105.581) r204; the only ambient 771 group in terr 141 is BNpcName 266 盧恩族護甲手 Lv9 (23 pts) but base 771 is also 盧恩族拍岸手 (terr 135) and 盧恩族搗亂者 (terr 148), so the name is INFERRED",
                "seq3 credit rule: 'three combo finisher 崩拳 (Action 56) hits', counter UI8BH max 3 vs kill qty 1: no data says how a hit is credited (needs the skill sequence from the rules side)"],
            "open": ["scene dispatch inferred-order for scenes 1,3,5,7,9 (seq1) and 27,28,45,46 (seq2)"]},
    66234: {"capabilities": ["eobj-interact", "combo-credit"],
            "blockers": [
                "seq1 interact-eobj 木人: Level rows only for EObj 2001798-2001802 (terr 130, levelType 45); 2001790-2001795 unplaced; ToDo qty 0 vs counter UI8AH max 5",
                "seq3 same 盧恩族護甲手 / 崩拳 x3 situation as 66091 (ToDo qty 0, killCountPerTarget [])"],
            "open": ["alternative of 66091 (either satisfies 66094); scenes 2,4,6,8,27 inferred-order"]},
    66094: {"capabilities": ["eobj-interact", "quest-battle", "hand-over"],
            "blockers": [
                "ALREADY LISTED in playable.json (tier D, needsTestGrant [66091,66234], front not served); this record adds nothing to the catalog",
                "seq5 wait-at-location EObj 2001349 指定地點 (EVENT_ACTION_WAITING_SHOR = 11): terr 141 (-241.4, 8.10, -32.2)",
                "seq6/quest battle 30 (terr 258): entry scene 14, enemy bases 690-694 unnamed, no skill schedule/win-lose/timer in any source",
                "scenes shared by 15 scenes across steps, unassigned 6 and 7"],
            "open": ["reward skills 鐵山靠 (25761, Quest reward column) and 鐵山鬥氣 (36940, jobQuest.unlockActions only); neither has a catalog ability"]},
    66098: {"capabilities": ["eobj-interact", "event-enemies", "hand-over", "quest-battle"],
            "blockers": [
                "seq2 interact-eobj 拳擊的痕跡 EObj 2001389-2001391 (no placement) hit with 連擊 (ACTION0 53); event enemies: 7 listener Level rows 3996145/3996150/3996230/3996232 (base 57), 4023653/4023654 (base 136), 4172347 (base 139) equal legacyQuest layer QST_CLSPGL_200 instanceIds in spawns/145.json: 黃蜂雲 (696) x6 and 毒水蜥 (950) x1",
                "seq3 deliver-item 黃蜂的毒針 (2000367) x15 to 哈蒙: hand-over served only with OF_QUEST_ALLOW_HANDOVER=1; seq4 talk with EObj 2001855 present (no placement)",
                "quest battle 31 (terr 259): entry scene 14, bases 695-697, ENpc 1004438; no schedule/win-lose/timer"],
            "open": ["name of base 139 (毒水蜥) does not appear in any ToDo/journal text: legacy export only", "ToDo qty 3, counter UI8AH max 3 vs 7 listener rows"]},
    66102: {"capabilities": ["eobj-interact", "quest-battle"],
            "blockers": [
                "seq3 interact-eobj: 4 x 指定地點 (EObj 2001522-2001525, terr 146, levelType 45 rows exist) where the event item 木人 (2000409) is set; counter UI8AH max 4",
                "seq2/seq4 talk 秋秋拓 (ENpc 1003829, terr 146 (-147.322,25.91,-359.736)) reached via zone travel; seq4 present EObj 2001856 unplaced",
                "quest battle 32 (terr 260): entry scene 12, bases 698-702 and 716, DEF_ACTION_MONSTER_WHISTLE slot 18 (呼喚 983) owner/schedule UNKNOWN",
                "scene dispatch incomplete: scenes 1,2,11 shared by three steps"],
            "open": []},
    66103: {"capabilities": ["quest-battle"],
            "blockers": [
                "quest battles 33 (terr 261, entry scene 5) and 34 (terr 251, entry scene 8): bases 879-881 and 703-710 unnamed; PC_ACTION_HOUKEN 崩拳 / DEF_ACTION_EXC_PBAE 銳鐵暴風 are parameter names only (owner/schedule UNKNOWN)",
                "scene dispatch incomplete: scenes 1,2,4,5 shared, unassigned 3 and 17 (two quest battles, two NCUT cutscenes 166/167)",
                "seq2 kill is servable by name (沙蠕蟲 BNpcName 290, listener ConditionType 1; spawns/146.json base 357, Lv31-32, 21 pts, legacy candidate) but ToDo qty 1 vs Lua counter max 5 vs journal 5 (OPEN)"],
            "open": ["seq1/seq3 talk with 哈蒙 ENpc 1003830 (terr 146 (-301.53,5.3,471.33)); step 4 talk 維格法爾 1003890 (terr 130 (-21.805,4.0,-145.159))"]},
}


def build(repo: Path, tables: Path):
    cls = jload(repo / "data/original-client/quests/class-PGL-MNK.json")
    byid = {q["questId"]: q for q in cls["quests"]}
    spawns = spawn_index(repo)
    sheets = sheet_names(repo, tables)
    out = {}
    for qid in QUESTS:
        q = byid[qid]
        steps = [build_step(s, spawns, sheets) for s in q["steps"]]
        qb = [{"questBattleId": b["questBattleId"], "territoryIds": b["territoryIds"], "entryScenes": b["entryScenes"]["scenes"],
               "popBases": [{"param": r["param"], "bnpcBaseOrObject": r["bnpcBaseOrObject"]} for r in b["layoutRows"]],
               "bnpcNameBound": False, "enemyActionCandidates": b.get("enemyActionCandidates", [])} for b in q.get("questBattles", [])]
        derived = set().union(*(step_capabilities(s) for s in steps)) | ({"quest-battle"} if qb else set())
        r = q["rewards"]
        out[qid] = {
            "schema": SCHEMA, "status": "BLOCKED DEFINITION: inert, never loaded by QuestCatalog; nothing here was run in the client or the server",
            "registrable": False, "questId": qid, "name": q["name"], "nativeId": q["nativeId"], "level": q["level"],
            "requirements": {"previous": [p["id"] for p in q["requirements"]["previousQuests"]], "previousJoin": q["requirements"]["previousQuestJoin"], "evidence": "client-sheet"},
            "issuer": {k: q["issuer"][k] for k in ("id", "name", "territoryId", "levelId", "position")},
            "receiver": {k: q["receiver"][k] for k in ("id", "name", "territoryId", "levelId", "position")},
            "rewards": {"gil": r["gil"], "expFactor": r["expFactor"], "items": [(i["itemId"], i["name"], i["count"]) for i in r["items"]],
                        "choices": [(i["itemId"], i["name"], i["count"]) for i in r["optionalItems"]], "action": r["action"],
                        "unlockActions": [(a["id"], a["name"]) for j in q.get("jobQuest", [])[:1] for a in j["unlockActions"]], "evidence": "client-sheet"},
            "steps": steps, "questBattles": qb,
            "capabilitiesNeeded": sorted(set(BLOCKERS[qid]["capabilities"])), "capabilitiesDerived": sorted(derived),
            "capabilitiesMissing": sorted(set(BLOCKERS[qid]["capabilities"]) - SERVED),
            "blockers": BLOCKERS[qid]["blockers"], "open": BLOCKERS[qid]["open"],
            "inPlayableJson": qid == 66094,
        }
    return out


def register(defs):
    return {"schema": "e27-class-pgl-register/1", "enabled": False,
            "note": "All seven are held. Listed capabilities alone do not verify scene dispatch or battle outcomes.",
            "register": [],
            "blocked": [{"questId": q, "name": d["name"], "level": d["level"], "capabilitiesMissing": d["capabilitiesMissing"], "previous": d["requirements"]["previous"]} for q, d in defs.items()]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument("--out", default=None)
    ap.add_argument("--tables", default=str(TABLES))
    a = ap.parse_args()
    repo = Path(a.repo)
    out = Path(a.out) if a.out else repo
    defs = build(repo, Path(a.tables))
    d = out / "data/original-client/quests/e27-class-PGL"
    d.mkdir(parents=True, exist_ok=True)
    for q, v in defs.items():
        (d / f"{q}.json").write_text(json.dumps(v, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
    (d / "register.json").write_text(json.dumps(register(defs), ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
    print("wrote", len(defs) + 1, "files to", d)


if __name__ == "__main__":
    main()
