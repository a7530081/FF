import json, sys
from pathlib import Path
from _s import *
from local_excel import read_sheet as RS
STORY = Path("D:/Download/remake/state/test-work/story-schemas")
OUT = Path("D:/Download/remake/data/original-client/appearance-tc.json")
def clean(v): return {a: b for a, b in v.items() if not a.endswith("RawHex")}
def wp(u): return {"id": u & 0xFFFF, "base": (u >> 16) & 0xFFFF, "variant": (u >> 32) & 0xFFFF, "dye": (u >> 48) & 0xFF, "raw": u}
def gp(u): return {"id": u & 0xFFFF, "variant": (u >> 16) & 0xFF, "raw": u}
doc = {"tool": "work/original-client-run/sheets/build.py", "date": "2026-12-06",
       "sources": "D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd (TC sheets, read-only) via tools/job_audit/local_excel.read_sheet; schemas tools/territory/npcs/schemas_expanded"}

# ---------- 1. THM starting equipment
cj = rd("ClassJob", {1, 6, 7})
race = rd("Race", {1})
R = race.rows[1]
item_ids = {cj.rows[7]["Column12"], R["RSEMBody"], R["RSEMHands"], R["RSEMLegs"], R["RSEMFeet"]}
items = rd("Item", item_ids)
esc = RS(EXD, "EquipSlotCategory", None).rows
def item_rec(i, kind, src):
    r = items.rows[i]
    m = r["ModelMain"]
    return {"itemRow": i, "name": r["Name"], "EquipSlotCategory": r["EquipSlotCategory"],
            "equipSlotCategoryRow": {k: v for k, v in esc[r["EquipSlotCategory"]].items() if v not in (0, False) and not k.endswith("RawHex")},
            "ModelMain": m, "ModelMainDecoded": wp(m) if kind == "weapon" else gp(m),
            "ModelSub": r["ModelSub"], "ModelSubDecoded": wp(r["ModelSub"]) if kind == "weapon" else gp(r["ModelSub"]),
            "LevelEquip": r["LevelEquip"], "EquipRestriction": r["EquipRestriction"], "ClassJobCategory": r["ClassJobCategory"],
            "ClassJobUse": r["ClassJobUse"], "Icon": r["Icon"], "source": src}
doc["thmStart"] = {
  "classJobRows": {str(k): {"name": cj.rows[k]["Column0"], "abbr": cj.rows[k]["Column1"], "ItemStartingWeaponMainHand(Column12,src col 31)": cj.rows[k]["Column12"],
                    "ItemStartingWeaponOffHand(Column13,src col 32)": cj.rows[k]["Column13"], "StartingTown(Column39,src col 34; inferred: 3=Ul`dah GLA/THM, 2=Gridania CNJ)": cj.rows[k]["Column39"]} for k in (1, 6, 7)},
  "weapon": item_rec(cj.rows[7]["Column12"], "weapon", "ClassJob row 7 physical-column 31 (TC ClassJob has 50 columns vs 51-field upstream schema, so read unnamed; value 2055 is the item id and matches project EncounterSet.cs starter.thm.staff,2055,風化咒杖)"),
  "raceRow1_Hyur": {"RSEMBody": R["RSEMBody"], "RSEMHands": R["RSEMHands"], "RSEMLegs": R["RSEMLegs"], "RSEMFeet": R["RSEMFeet"], "RSEFBody": R["RSEFBody"], "RSEFHands": R["RSEFHands"], "RSEFLegs": R["RSEFLegs"], "RSEFFeet": R["RSEFFeet"],
                    "sourceColumns": {"RSEMBody": 2, "RSEMHands": 3, "RSEMLegs": 4, "RSEMFeet": 5, "RSEFBody": 6, "RSEFHands": 7, "RSEFLegs": 8, "RSEFFeet": 9}},
  "gear": {s: item_rec(R[k], "gear", f"Race row 1 {k}") for s, k in (("body", "RSEMBody"), ("hands", "RSEMHands"), ("legs", "RSEMLegs"), ("feet", "RSEMFeet"))},
  "note": "Race/Tribe-keyed starter clothes are class-independent (same set for every class of that race); only the weapon comes from ClassJob. Hyur RSE rows apply to both Midlander and Highlander (Race row 1 = 人族). The lobby DEFAULT_CUSTOMIZE has Race=1 Gender=0 Tribe=1 (Midlander male).",
  "projectBinding": {"id": "starter.thm.staff", "files": ["data/jobs/blackmage-v31.json:13", "config/dungeons/totorak-study.json:42", "src/Reimagined.Server/EncounterSet.cs:44"], "itemRow": 2055, "name": "風化咒杖", "agreesWithClassJob": True},
}
(Path(__file__).parent / "_part1.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), "utf-8")
print(json.dumps(doc["thmStart"]["weapon"], ensure_ascii=False))

# ---------- 2. companions
CZ_ORDER = ["Race","Gender","BodyType","Height","Tribe","Face","HairStyle","HasHighlights","SkinColor","RightEyeColor","HairColor","HighlightsColor","FacialFeatures","FacialFeatureColor","Eyebrows","LeftEyeColor","EyeShape","Nose","Jaw","Mouth","LipColor","RaceFeatureSize","RaceFeatureType","BustSize","FacePaint","FacePaintColor"]
CZ_SRC = ["Race","Gender","BodyType","Height","Tribe","Face","HairStyle","HairHighlight","SkinColor","EyeHeterochromia","HairColor","HairHighlightColor","FacialFeature","FacialFeatureColor","Eyebrows","EyeColor","EyeShape","Nose","Jaw","Mouth","LipColor","BustOrTone1","ExtraFeature1","ExtraFeature2OrBust","FacePaint","FacePaintColor"]
SLOTS = ["MainHand","OffHand","Head","Body","Hands","Legs","Feet","Ears","Neck","Wrists","LeftRing","RightRing"]
CAND = {
 1010355: ("GLA", "Sastasha-quest adventurer party (4 jobs, same quest)"),
 1010356: ("CNJ", "same party"),
 1010357: ("ARC", "same party"),
 1010358: ("THM", "same party"),
 1002296: ("GLA", "Gladiator job quest NPC"),
 1000515: ("CNJ", "Conjurer MSQ quest NPC"),
 1005993: ("GLA", "generic lower-grade gladiator (no placement in project data)"),
 1004703: ("CNJ", "generic conjurer trainee (no placement in project data)"),
 1008798: ("any", "Ul'dah confused adventurer"),
 1005694: ("any", "generic fresh adventurer (no placement in project data)"),
}
ALPH = [1003053, 1003054, 1004145, 1004146, 1004626, 1004627, 1007684, 1007685]
ids = set(CAND) | set(ALPH)
B = rd("ENpcBase", ids); RES = rd("ENpcResident", ids).rows
neq = {r["NpcEquip"] for r in B.rows.values() if r["NpcEquip"]}
NE = rd("NpcEquip", neq).rows
# project placement lookup
import glob
place = {}
for f in sorted(glob.glob("D:/Download/remake/data/territories/npcs/*.json")):
    if any(x in f for x in ("appearance", "index", "model-paths")): continue
    d = json.load(open(f, encoding="utf8"))
    for n in d.get("npcs", []):
        if n["baseId"] in ids and n["baseId"] not in place:
            bs = d["bases"][str(n["baseId"])]
            place[n["baseId"]] = {"bg": d["bg"], "territoryType": d["territoryId"], "layer": n["layer"], "layerClass": n["layerClass"], "position": n["position"],
                                  "levelRow": n.get("levelRow"), "links": bs["links"], "functions": bs["functions"], "file": f"data/territories/npcs/{d['bg']}.json"}
ALLITEMS = rd("Item").rows
by_model = {}
for iid, r in ALLITEMS.items():
    if r["ModelMain"]:
        by_model.setdefault((r["EquipSlotCategory"], r["ModelMain"]), []).append((iid, r["Name"]))
SLOTCAT = {"MainHand": (1, 13), "Head": 3, "Body": 4, "Hands": 5, "Legs": 7, "Feet": 8}
def item_guess(slot, val, is_weapon):
    if not val or val in (0xFFFFFFFF, 0xFFFFFFFFFFFFFFFF): return []
    out = []
    for (cat, m), lst in by_model.items():
        if m == val and ((is_weapon and cat in (1, 13, 2)) or (not is_weapon and cat == SLOTCAT.get(slot))):
            out += lst
    return out[:6]
people = {}
for i in sorted(ids):
    b = B.rows[i]
    via = b["NpcEquip"] != 0 and b["ModelBody"] == 0 and b["ModelLegs"] == 0
    eq = NE[b["NpcEquip"]] if via else b
    cz = [b[k] for k in CZ_SRC]
    equip = {}
    for s in SLOTS:
        v = eq["Model" + s]
        dec = None if v in (0, 0xFFFFFFFF, 0xFFFFFFFFFFFFFFFF) else (wp(v) if s in ("MainHand", "OffHand") else gp(v))
        equip[s] = {"raw": v, "decoded": dec, "dye": eq.get("Dye" + s), "dye2": eq.get("Dye2" + s),
                    "itemWithSameModelSlot(inferred)": item_guess(s, v, s in ("MainHand", "OffHand")) if s in ("MainHand", "Head", "Body", "Hands", "Legs", "Feet") else []}
    for s in SLOTS[2:7]:
        equip[s]["dye"] = eq.get("Dye" + s)
    people[i] = {"enpcBaseRow": i, "enpcResidentName": RES[i]["Singular"], "residentTitle": RES[i]["Title"], "role": CAND.get(i, ("", ""))[0], "note": CAND.get(i, ("", ""))[1],
                 "ModelChara": b["ModelChara"], "NpcEquipRow": b["NpcEquip"], "equipmentFrom": f"NpcEquip/{b['NpcEquip']}" if via else f"ENpcBase/{i}", "equipmentRule": "NpcEquip when ENpcBase.NpcEquip!=0 and ModelBody==0 and ModelLegs==0 (same rule as tools/engine_route/prepare_territory_npcs.py:177)",
                 "scale": b["Scale"], "customize26": cz, "customizeOrder": CZ_ORDER, "customizeNamed": dict(zip(CZ_ORDER, cz)),
                 "equipment": equip, "invisibilityRaw": b["Invisibility"], "enpcData": [x for k, x in b.items() if k.startswith("ENpcData") and x],
                 "placement(project data)": place.get(i)}
doc["customizeMapping"] = {"clientOrder26": CZ_ORDER, "enpcBaseColumns": CZ_SRC, "evidence": "Order: FFXIVClientStructs CustomizeData (memory, not re-fetched: no network); consistency check: lobby_b.DEFAULT_CUSTOMIZE has 50 at index 3 (Height) and 50 at index 21 (RaceFeatureSize). ENpcBase BustOrTone1/ExtraFeature1/ExtraFeature2OrBust -> idx 21/22/23 INFERRED; values like HairHighlight 129 and Mouth 130 carry a 0x80 flag bit that the CustomizeData also uses (copied raw).",
                         "status": "inferred (order), values verified (sheet reads)"}
doc["companionCandidates"] = {str(i): people[i] for i in CAND}
doc["alphinaudAlisaieRows"] = {str(i): people[i] for i in ALPH}
(Path(__file__).parent / "_part2.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), "utf-8")

# ---------- 3. monsters
chk = {}
BB = RS(EXD, "BNpcBase", STORY, row_ids={351})
BN = RS(EXD, "BNpcName", STORY, row_ids={262})
MC = rd("ModelChara", {26})
chk["BNpcBase351"] = {k: v for k, v in clean(BB.rows[351]).items() if v not in (0, False)}
chk["BNpcName262"] = BN.rows[262]["Singular"]
chk["ModelChara26"] = {k: v for k, v in clean(MC.rows[26]).items() if v not in (0, False)}
sp = json.load(open("D:/Download/remake/state/conversion-cache/territories/w1f1/spawns/spawns.json", encoding="utf8"))
seen = {}
for g in sp["groups"]:
    key = (g["bnpcName"]["id"], g["bnpcBase"]["id"])
    e = seen.setdefault(key, {"bnpcName": key[0], "name": g["bnpcName"]["tcName"], "bnpcBase": key[1], "categories": set(), "points": 0, "levels": set()})
    e["categories"].add(g["category"]); e["points"] += g["count"]; e["levels"] |= set(g["levelRange"])
bn = RS(EXD, "BNpcName", STORY, row_ids={k[0] for k in seen}).rows
bb = RS(EXD, "BNpcBase", STORY, row_ids={k[1] for k in seen}).rows
rows = []
for (n, b), e in sorted(seen.items(), key=lambda x: -x[1]["points"]):
    mc = bb[b]["ModelChara"]
    rows.append({"bnpcName": n, "name": e["name"], "sheetName": bn[n]["Singular"], "nameMatches": bn[n]["Singular"] == e["name"], "bnpcBase": b, "modelChara": mc,
                 "categories": sorted(e["categories"]), "points": e["points"], "levelRange": [min(e["levels"]), max(e["levels"])]})
chk["w1f1_distinctNameBasePairs"] = len(rows); chk["w1f1_distinctBNpcNameIds"] = len({r["bnpcName"] for r in rows}); chk["w1f1_allNamesMatchSheet"] = all(r["nameMatches"] for r in rows)
chk["w1f1_rows_top40"] = rows[:40]
doc["monsterCheck"] = chk
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1), "utf-8")
print("done", len(rows))
