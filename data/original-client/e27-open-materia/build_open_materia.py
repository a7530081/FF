"""E27 lane open-materia builder (read-only on every source; writes only into --out).

Reads the installed TC sheets through tools/job_audit/local_excel.py (no rescan: bounded sheet reads) plus the already built
data/story quest/scene files and data/original-client/npcs, and writes:
  materia-table.json        Materia sheet joined with Item names and BaseParam names (12 grades per materia row)
  meld-rate-tables.json     MateriaGrade / MateriaJoinRate / MateriaJoinRateGatherCraft / MateriaParam raw columns + cross-checks
  item-materia-slots.json   Item source col 86/87 (MateriaSlotCount, bool col 87) grouped item id lists
  addon-texts.json          Addon rows (TC UI strings) that mention materia / meld / extract / spiritbond (精煉度)
  general-actions.json      GeneralAction rows 5/12/13/14 (+7/8 cross-check rows) with the UnlockLink column
  unlock-quests.json        the 2.0 quests that unlock melding / extraction / transmutation, NPC placements, blockers
  npc-services.json         the NPCs that carry materia handlers (CustomTalk/SwitchTalk labels verbatim)
  candidates/<id>.json      DISABLED playable-shaped definition + scene map for 66174 and 66999 (accept + report only)
Env: E27_TC_EXD points to the read-only named_tables/exd folder. REPO_ROOT optionally selects the repository.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("REPO_ROOT") or HERE.parents[2]).resolve()
_exd = os.environ.get("E27_TC_EXD") or os.environ.get("TC_EXD")
if not _exd:
    raise SystemExit("Set E27_TC_EXD to the read-only TC named_tables/exd folder")
EXD = Path(_exd)
sys.path.insert(0, str(ROOT / "tools" / "job_audit"))
from local_excel import read_sheet  # noqa: E402

UNLOCK_QUESTS = [65808, 66174, 66175, 66176, 66999]
POINTERS = {65688: "分解 (desynthesis, GeneralAction 5): other lane", 66998: "天球的光芒 (weapon enhancement chain, Lv50): other lane",
            65897: "大器晚成 (weapon enhancement chain, Lv50): other lane", 67633: "生命、精選，另一個答案 (Lv56, 酷酷薩姆, 精選): other lane"}
ADDON_KEYS = {397, 398, 499, 501, 502, 517, 901, 992, 993, 994, 1361, 1832, 1990, 4368, 4390, 4400, 4407, 4409, 4410, 4413, 4414, 4415, 4418, 4420}
ADDON_RE = re.compile("魔晶石|精煉度|鑲嵌|精製|惰性魔晶|禁忌鑲嵌|觸媒")


def jload(rel):
    return json.loads((ROOT / rel).read_text("utf-8"))


def dump(obj, out: Path, name):
    p = out / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=False) + "\n", "utf-8", newline="\n")


def sheet_src(sheet):
    return [{"file": Path(s["path"]).name, "bytes": s["bytes"], "sha256": s["sha256"]} for s in sheet.sources]


def pure(row):
    return {k: v for k, v in row.items() if not k.endswith("RawHex")}


def build_materia(out):
    mat = read_sheet(EXD, "Materia")
    bp = read_sheet(EXD, "BaseParam")
    phys = {c["name"]: (c["sourceColumn"], c["type"], c["offset"]) for c in mat.columns}
    item_ids = {v[f"Column{i}"] for v in mat.rows.values() for i in range(16)} - {0}
    items = read_sheet(EXD, "Item", row_ids=item_ids, source_columns={9, 11, 15})
    nm = {c["sourceColumn"]: c["name"] for c in items.columns}
    rows = []
    for rid in sorted(mat.rows):
        v = mat.rows[rid]
        ids = [v[f"Column{i}"] for i in range(16)]
        if not any(ids):
            continue
        base = v["Column32"]
        grades = []
        for g in range(16):
            if not ids[g]:
                continue
            it = items.rows[ids[g]]
            grades.append({"grade": g, "itemId": ids[g], "itemName": it[nm[9]], "itemLevel": it[nm[11]], "itemUICategory": it[nm[15]],
                           "value": v[f"Column{16 + g}"]})
        rows.append({"materiaRow": rid, "baseParamId": base,
                     "baseParamName": bp.rows[base]["Column0"] if base in bp.rows and base else None, "grades": grades})
    obj = {"schema": "e27-open-materia-table/1", "label": "MEASURED: sheet columns; INFERRED: item[g]/value[g] pairing by index and the BaseParam reading",
           "columns": {"items": "Materia source cols 0..15 (i32 @0..60) = Item row per grade index 0..15",
                       "values": "source cols 17..32 (i16 @64..94) = value per grade index (INFERRED to pair with item[g]: values rise with ilvl)",
                       "baseParam": "source col 16 (u8 @96) = BaseParam row (physical sort lists it last: local_excel name Column32)"},
           "gradeNote": "grade index 0..11 = TC names 壹..拾貳 (verbatim in grades[].itemName); several rows have only 6 or 1 grades",
           "sources": {"Materia": sheet_src(mat), "BaseParam": sheet_src(bp), "Item": sheet_src(items)}, "rows": rows}
    dump(obj, out, "materia-table.json")
    return obj


def build_rates(out):
    res = {"schema": "e27-open-materia-rates/1", "label": "MEASURED raw columns; column meaning INFERRED (see crossChecks)", "sheets": {}}
    sheets = {}
    for name in ("MateriaGrade", "MateriaJoinRate", "MateriaJoinRateGatherCraft", "MateriaParam"):
        s = read_sheet(EXD, name)
        sheets[name] = s
        res["sheets"][name] = {"columns": [{"name": c["name"], "sourceColumn": c["sourceColumn"], "type": c["type"], "offset": c["offset"]} for c in s.columns],
                               "rows": {str(k): [pure(v)[f"Column{i}"] for i in range(len(s.columns))] for k, v in s.rows.items()},
                               "sources": sheet_src(s)}
    g, j, gc = sheets["MateriaGrade"].rows, sheets["MateriaJoinRate"].rows, sheets["MateriaJoinRateGatherCraft"].rows
    rows_eq = {str(r): all(g[r][f"Column{i + 2}"] == j[r][f"Column{i}"] for i in range(8)) for r in sorted(j) if r in g}
    res["crossChecks"] = {
        "gradeCols2to9EqualJoinRateCols0to7_perRow": rows_eq,
        "joinRateEqualsGatherCraft": {str(r): all(j[r][f"Column{i}"] == gc[r][f"Column{i}"] for i in range(8)) for r in sorted(j) if r in gc},
        "reading": ("INFERRED: join-rate columns 0..3 = success percent for the 1st..4th over-meld position of a normal item, 4..7 = the same for "
                    "a high-quality item (values fall 80/40/20/10 and 90/48/28/16); which row belongs to which materia grade and whether a "
                    "slot inside the item's slot count is always 100% is OPEN (no local source read)."),
        "gradeRowsVsJoinRateRows": f"MateriaGrade has {len(g)} rows, MateriaJoinRate {len(j)}: rows >= {len(j)} have no join-rate row (OPEN)"}
    dump(res, out, "meld-rate-tables.json")
    return res


def build_item_slots(out):
    it = read_sheet(EXD, "Item", source_columns={9, 11, 15, 17, 85, 86, 87, 88})
    nm = {c["sourceColumn"]: c["name"] for c in it.columns}
    groups, hist, col85 = {}, {}, {}
    for rid, v in sorted(it.rows.items()):
        slots, flag, c85 = v[nm[86]], bool(v[nm[87]]), v[nm[85]]
        hist[slots] = hist.get(slots, 0) + 1
        col85[c85] = col85.get(c85, 0) + 1
        if slots or flag:
            groups.setdefault(f"slots={slots},col87={int(flag)}", []).append(rid)
    obj = {"schema": "e27-open-materia-item-slots/1",
           "label": ("MEASURED: Item source col 86 (u8) = MateriaSlotCount (documented by the item pipeline, data/original-client/items/items.json source note) and "
                     "col 87 (bool, bit 0 of byte 105) read from the sheet. INFERRED: col 87 = IsAdvancedMeldingPermitted (column type layout u8,u8,bool,bool,u8,bool matches "
                     "the public EXDSchema order; not traced in the client). Source col 85 (u8, 13 distinct values) is NOT interpreted: only its histogram is kept (OPEN)."),
           "histogramMateriaSlotCount": {str(k): v for k, v in sorted(hist.items())},
           "histogramCol85": {str(k): v for k, v in sorted(col85.items())},
           "itemsWithSlotsOrCol87": sum(len(v) for v in groups.values()),
           "groups": groups, "sources": sheet_src(it)}
    dump(obj, out, "item-materia-slots.json")
    return obj


def build_addon(out):
    a = read_sheet(EXD, "Addon")
    rows = {}
    for k, v in sorted(a.rows.items()):
        t = v["Column0"]
        if k in ADDON_KEYS or ADDON_RE.search(t):
            rows[str(k)] = t
    dump({"schema": "e27-open-materia-addon/1", "label": "MEASURED: TC Addon.Text verbatim (control bytes as decoded by local_excel); which window shows a row is OPEN",
          "selection": "id in the fixed key list or text matches " + ADDON_RE.pattern, "sources": sheet_src(a), "rows": rows}, out, "addon-texts.json")
    return rows


def build_general_actions(out):
    g = read_sheet(EXD, "GeneralAction")
    act = read_sheet(EXD, "Action", row_ids={5, 6}) if False else None
    rows = {}
    for k in (5, 7, 8, 12, 13, 14):
        v = g.rows[k]
        rows[str(k)] = {"name": v["Column0"], "description": v["Column1"], "column3_actionRow": v["Column3"], "column4_candidateUnlockLink": v["Column4"]}
    checks = {"teleport_ga7_col4_equals_Action5_UnlockLink4": g.rows[7]["Column4"] == 4, "return_ga8_col4_equals_Action6_UnlockLink1": g.rows[8]["Column4"] == 1}
    obj = {"schema": "e27-open-materia-general-actions/1",
           "label": "MEASURED: row values. INFERRED: column 4 is the UnlockLink (it equals 4 / 1 for 傳送 / 返回, whose Action rows 5 / 6 carry UnlockLink 4 / 1 per zone_c.py:150 'Action 5 Teleport = UnlockLink 4, Action 6 Return = UnlockLink 1'); no client trace of the GeneralAction reader",
           "crossChecks": checks, "rows": rows, "sources": sheet_src(g)}
    assert all(checks.values()), checks
    dump(obj, out, "general-actions.json")
    return obj


def place(n):
    if not n:
        return None
    p = n.get("placement") or {}
    return {"enpcBaseId": n.get("id"), "name": n.get("name"), "title": n.get("title"), "territoryId": p.get("territoryId"), "levelRow": p.get("levelId"),
            "position": p.get("position")}


def quest_record(qid, plain_json_ids):
    d = jload(f"data/story/quests/quests/{qid}.json")
    s = jload(f"data/story/scenes/{qid}.json")
    r = d["requirements"]
    ends = []
    for sc in s["scenes"]:
        seq = [(st["method"], [a.get("define") if isinstance(a, dict) else a for a in st.get("args", [])]) for st in sc["steps"]
               if st["kind"] in ("learn", "screen_image", "howto", "quest_reward", "quest_completed", "quest_accepted", "quest_offer")]
        if seq:
            ends.append({"scene": sc["scene"], "calls": [{"method": m, "args": a} for m, a in seq]})
    return {"questId": qid, "nativeId": d["nativeId"], "name": d["name"], "level": r["classJobLevel"], "journal": d["journal"]["category"],
            "previous": [{"id": p["id"], "name": p["name"]} for p in r["previousQuests"]], "previousJoin": r["previousQuestJoinMeaning"],
            "classJobCategory": r["classJobCategory"], "classJobRequired": r["classJobRequired"],
            "issuer": place(d["issuer"]), "target": place(d.get("target")),
            "rewards": {"gil": d["rewards"]["gil"], "expFactor": d["rewards"]["expFactor"], "items": d["rewards"]["items"],
                        "generalActions": d["rewards"]["generalActions"]},
            "unlockParams": d.get("unlockParams"), "todos": [t["text"] for t in d["objectives"]["todos"]],
            "listeners": [{"seq": q["seq"], "listeners": [(l["id"], l["name"], l["role"], l["uint8A"]) for l in q["listeners"]]} for q in d["objectives"]["sequences"]],
            "sceneCalls": ends, "inPlayableJson": qid in plain_json_ids, "source": [f"data/story/quests/quests/{qid}.json", f"data/story/scenes/{qid}.json"]}


CAPS = {
    65808: {"capabilitiesInDefinitions": ["hand-over"], "note": "already in playable.json (e25d definition), deliver-item 敏菲利亞的短劍 -> 繆塔米克斯, report with 鑲有魔晶石的短劍; served only with OF_QUEST_ALLOW_HANDOVER=1 (+ trade-multi); grants no GeneralAction"},
    66174: {"capabilitiesNeeded": [], "unservedNew": ["general-action-unlock: LearningAction(ACTION_KIND_GENERAL, 14) + ScreenImage UNLOCK_IMAGE_MATERIA 246 + HowTo 97 at the reward scene; no server code grants the GeneralAction UnlockLink"],
            "note": "accept + report at the same NPC (斯維因布魯斯 1001426 @141); reward 1級黑暗物質 x3; every playable-shaped step is plain talk"},
    66175: {"capabilitiesNeeded": [], "unservedNew": ["crafter class (ClassJobCategory 33 能工巧匠; route eligibility OPEN)", "general-action-unlock (GA 12 鑲嵌魔晶石)"],
            "note": "accept + report at 芙・霍芭絲 1001427 @141; needs 66174 and a crafter at Lv19"},
    66176: {"capabilitiesNeeded": ["meld-event: step listener 5010000 'content-result' pseudo listener uint8A=19 = the client reports a materia meld near 繆塔米克斯 (area Level row 4333204 type 51 radius 202)"],
            "unservedNew": ["meld request/result packets", "general-action-unlock (GA 13 鑲嵌魔晶石II)"], "note": "Lv25; requires 66175 so it also needs a crafter"},
    66999: {"capabilitiesNeeded": [], "unservedNew": ["unlock effect of UNLOCK_MATERIA_TRANSMUTATION 211 unknown (screen image only; no GeneralAction reward)"],
            "note": "酷酷薩姆 1001428 -> 繆塔米克斯 1001425, three scenes (offer 0, accept talk 1, reward 2); talk only"},
}


def build_quests(out):
    plain = {q["questId"] for q in jload("data/original-client/quests/playable.json")["quests"]}
    ga = jload_out(out, "general-actions.json")["rows"]
    recs = []
    for qid in UNLOCK_QUESTS:
        rec = quest_record(qid, plain)
        rec["capabilityAnalysis"] = CAPS[qid]
        for g in rec["rewards"]["generalActions"]:
            g["candidateUnlockLink"] = ga[str(g["id"])]["column4_candidateUnlockLink"] if str(g["id"]) in ga else None
        recs.append(rec)
    obj = {"schema": "e27-open-materia-unlock-quests/1",
           "label": "MEASURED: quest/scene fields from data/story (TC Quest sheet + decoded Lua); INFERRED: capability analysis (reads the step shapes against ClientQuests.FrontServedCapabilities = guild-join, scene-zone-move, hand-over, cutscene, quest-var-sync, quest-battle, event-abort-cleanup; static support only)",
           "chain": "65808 (MSQ Lv19, prev 66110) -> 66174 (all classes Lv19, no previous) -> 66175 (crafters Lv19, prev 66174) -> 66176 (Lv25, prev 66175); 66999 (Lv19, prev 65808)",
           "outOfLane": {str(k): v for k, v in POINTERS.items()}, "quests": recs}
    dump(obj, out, "unlock-quests.json")
    return obj


def jload_out(out, name):
    return json.loads((out / name).read_text("utf-8"))


def build_npcs(out):
    wanted = {1001425, 1001426, 1001427, 1001428, 1009295, 1017619, 1017620, 1017621}
    res = []
    for t in (129, 131, 133, 141):
        d = jload(f"data/original-client/npcs/{t}.json")
        for n in d["npcs"]:
            if n["enpcBaseId"] in wanted:
                res.append({"territory": t, "enpcBaseId": n["enpcBaseId"], "name": n["name"], "title": n.get("title"), "instanceId": n.get("instanceId"),
                            "position": n.get("position"), "spawn": n.get("spawn"),
                            "handlers": [{k: h.get(k) for k in ("kind", "handlerId", "label", "questId", "name", "role", "variations") if k in h} for h in n["handlers"]]})
    mat = [r for r in res if any("Materia" in str(h.get("label", "")) or "Materialize" in str(h.get("label", "")) for h in r["handlers"])]
    obj = {"schema": "e27-open-materia-npc-services/1",
           "label": "MEASURED: data/original-client/npcs/<territory>.json (TC ENpcBase/CustomTalk labels verbatim). What each CustomTalk does is OPEN: CustomTalk scenes are 'not traced' in event_flow.SCENE_UNSAFE_KINDS",
           "labelMeaning": {"CmnDefMateriaMeld": "INFERRED from the label: the melding window of the 魔晶石師傅", "CmnDefMateriaSlot / SlotTalk": "INFERRED: melding at 繆塔米克斯",
                            "RegWilMaterialize": "INFERRED: 精製魔晶石 (extraction) at 繆塔米克斯", "RegWilMateriaCatalysts": "INFERRED: 鑲嵌觸媒 (catalyst) sale at 酷酷薩姆"},
           "npcs": res, "materiaHandlerNpcCount": len(mat)}
    dump(obj, out, "npc-services.json")
    return obj


def candidate(qid, out):
    d = jload(f"data/story/quests/quests/{qid}.json")
    s = jload(f"data/story/scenes/{qid}.json")
    r = d["requirements"]
    iss, tgt = d["issuer"], d.get("target") or d["issuer"]

    def enpc(n):
        p = n["placement"]
        return {"enpcBaseId": n["id"], "name": n["name"], "territoryId": p["territoryId"], "levelRow": p["levelId"], "position": p["position"], "evidence": "client-sheet"}
    todos = d["objectives"]["todos"]
    steps = [{"seq": 0, "type": "accept", "targetEnpc": [enpc(iss)], "todos": [], "kills": [], "scenes": [{"scene": 0, "offer": True, "accepted": True, "reward": False, "completed": False}],
              "interactions": [{"actorId": iss["id"], "actorName": iss["name"], "trigger": "talk-issuer", "headScene": 0, "confidence": "structure",
                                "playPlan": [{"scene": 0, "playAfter": None, "when": None}], "hasCutscene": False, "handsOverItems": False, "tradeItems": [],
                                "startsQuestBattle": None, "completesStep": True}], "targetEobj": [], "areaRows": [], "journalText": None},
             {"seq": 255, "type": "report", "targetEnpc": [enpc(tgt)],
              "todos": [{"index": 0, "text": todos[0]["text"], "qty": 0, "counter": "UI8AL", "counterMax": 0}], "kills": [], "scenes": [],
              "interactions": [{"actorId": tgt["id"], "actorName": tgt["name"], "trigger": "talk", "headScene": 1 if qid == 66174 else 2, "confidence": "structure",
                                "playPlan": [{"scene": 1 if qid == 66174 else 2, "playAfter": None, "when": None}], "hasCutscene": False, "handsOverItems": False,
                                "tradeItems": [], "startsQuestBattle": None, "completesStep": True}], "targetEobj": [], "areaRows": [], "journalText": None}]
    rw = d["rewards"]
    definition = {"questId": qid, "name": d["name"], "nativeId": d["nativeId"], "level": r["classJobLevel"], "genre": d["expansion"]["name"],
                  "groups": [], "requirements": {"categoryName": r["classJobCategory"]["name"], "categoryId": r["classJobCategory"]["id"], "startClassJobId": None,
                                                  "previous": [p["id"] for p in r["previousQuests"]], "previousJoin": "all", "evidence": "client-sheet"},
                  "issuer": enpc(iss), "receiver": enpc(tgt), "steps": steps,
                  "rewards": {"gil": rw["gil"], "expFactor": rw["expFactor"], "expAmount": None,
                              "items": [{"itemId": i["itemId"], "name": i["name"], "count": i["count"]} for i in rw["items"]], "optionalItems": [],
                              "systemRewards": [], "evidence": "client-sheet"},
                  "sceneDispatch": "inferred", "clientEvidenceComplete": False, "routeOrder": None, "questBattles": [], "instances": [],
                  "capabilities": [], "tier": "C", "sceneMapFile": f"scenes/{qid}.json", "sceneSchema": 2, "gates": []}
    scenes = []
    for sc in s["scenes"]:
        rets = [{"cond": st.get("condition"), "args": json.dumps(st["args"], ensure_ascii=False)} for st in sc["steps"] if st["kind"] == "return"]
        roles = {st["kind"] for st in sc["steps"]}
        scenes.append({"scene": sc["scene"], "role": "offer" if "quest_offer" in roles else "reward" if "quest_reward" in roles else "talk", "returns": rets,
                       "offer": "quest_offer" in roles, "accepted": "quest_accepted" in roles, "reward": "quest_reward" in roles, "completed": "quest_completed" in roles})
    return {"enabled": False, "registered": False, "live": False,
            "why": ("OPEN: GeneralAction 14 grant and extraction UI" if qid == 66174 else "OPEN: UNLOCK_MATERIA_TRANSMUTATION 211 effect"),
            "definition": definition,
            "sceneMap": {"schema": "original-client-quest-scenes/1", "questId": qid, "nativeId": d["nativeId"], "name": d["name"], "level": r["classJobLevel"],
                         "label": "INFERRED: scene numbers read from data/story/scenes (decoded client Lua, scene id == handler OnScene0000n); NOT produced by scene_mapper.py",
                         "scenes": scenes}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE))
    out = Path(ap.parse_args().out)
    mat = build_materia(out)
    rates = build_rates(out)
    slots = build_item_slots(out)
    addon = build_addon(out)
    build_general_actions(out)
    quests = build_quests(out)
    npcs = build_npcs(out)
    for qid in (66174, 66999):
        dump(candidate(qid, out), out, f"candidates/{qid}.json")
    print("materia rows", len(mat["rows"]), "rates sheets", list(rates["sheets"]), "slot items", slots["itemsWithSlotsOrCol87"], "addon", len(addon),
          "quests", len(quests["quests"]), "npcs", len(npcs["npcs"]))


if __name__ == "__main__":
    main()
