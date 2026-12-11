"""lane-leves builder: data inventory of every guildleve (理符) in the installed TC 7.3 client.  Offline, read-only inputs.
Run: C:/Users/a7530081/AppData/Local/Programs/Python/Python312/python.exe -I -B build_leves.py   -> writes under work/lane-leves/ only.

Readers: tools/story/_msq_schema (EXDSchema flattener over the installed TC EXD).  Leve* schemas are copies of EXDSchema ymls from
work/world-evidence-pack (untrusted data; each is validated by exact column-count equality against the local EXH).  Shared sheets use the
repository's pinned schemas.  The checker (check_leves.py) re-reads with a DIFFERENT reader (physical Column names, and the pack CSV exports).

Tags: sheet (installed TC EXD row), client-layout (data/original-client/* derived from the client), evidence-pack(path), inferred, missing.
"""
import sys, json, re, collections, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.stdout.reconfigure(encoding="utf-8")
from common import *   # noqa

R = ROOT
BANDS = [(65536, 131072, "battle"), (131072, 196608, "gathering"), (196608, 262144, "grand-company"), (917504, 1000000, "crafting")]


def dtype(d):
    for lo, hi, n in BANDS:
        if lo <= d < hi:
            return n, d - lo
    return None, None


def short(x):
    return x


LV = sheet("Leve")
CLIENT = sheet("LeveClient"); ASSIGN = sheet("LeveAssignmentType"); REWI = sheet("LeveRewardItem"); REWG = sheet("LeveRewardItemGroup")
LSTR = sheet("LeveString"); BL = sheet("BattleLeve"); BLR = sheet("BattleLeveRule"); CL = sheet("CraftLeve"); GL = sheet("GatheringLeve")
GLR = sheet("GatheringLeveRoute"); GLRULE = sheet("GatheringLeveRule"); GLB = sheet("GatheringLeveBNpcEntry"); COM = sheet("CompanyLeve")
COMRULE = sheet("CompanyLeveRule"); GA = sheet("GuildleveAssignment"); GAC = sheet("GuildleveAssignmentCategory"); VFX = sheet("LeveVfx")
SYSDEF = sheet("LeveSystemDefine"); TOWN = sheet("Town")
LEVEL = sheet("Level")
ENR = sheet("ENpcResident", want={"Singular", "Title"})
ENB = sheet("ENpcBase", want={f"ENpcData[{i}]" for i in range(32)})
BNN = sheet("BNpcName", want={"Singular"})
PLN = sheet("PlaceName", want={"Name"})
TT = sheet("TerritoryType", want={"Name", "PlaceName", "ExVersion"})
EXV = sheet("ExVersion", want={"Name"})
JG = sheet("JournalGenre", want={"Name"})
CJC = sheet("ClassJobCategory", want={"Name"})
EITEM = sheet("EventItem", want={"Singular"})
EOBJ = sheet("EObjName", want={"Singular"})
QUEST = sheet("Quest", want={"Name", "ClassJobLevel[0]", "PreviousQuest[0]", "PreviousQuest[1]", "PreviousQuest[2]", "PlaceName", "Expansion", "JournalGenre"})
_IT = S.read(EXD, "Item", None, want={"Column9"})   # Item Singular (physical Column9; verified against known rows by the jobquests lane)
ITEMS = {k: v["Column9"] for k, v in _IT.items()}

# ---- repository client-derived data (served status)
served_npc = {}      # enpcBaseId -> [territory]
served_terr = set()
for f in (R / "data/original-client/npcs").glob("*.json"):
    j = jload(f)
    served_terr.add(int(f.stem))
    for n in j["npcs"]:
        served_npc.setdefault(n["enpcBaseId"], []).append({"territory": int(f.stem), "position": n["position"], "layer": n.get("layer"), "spawnPolicy": (n.get("spawn") or {}).get("policy")})
spawn_names = collections.defaultdict(set)   # bnpcName id -> {territory}
spawn_base = collections.defaultdict(lambda: collections.defaultdict(int))   # bnpcBase id -> {territory: ambient point count}
spawn_terr = set()
for f in (R / "data/original-client/spawns").glob("*.json"):
    if not f.stem.isdigit():
        continue
    spawn_terr.add(int(f.stem))
    for g in jload(f).get("ambient", []):
        bn = g["bnpcName"]["id"]
        bn = bn["value"] if isinstance(bn, dict) else bn
        spawn_names[bn].add(int(f.stem))
        bb = g["bnpcBase"]; bb = bb["value"] if isinstance(bb, dict) else bb
        spawn_base[bb][int(f.stem)] += g.get("count", 0)


# ---------------------------------------------------------------- name helpers
def n_enpc(i):
    r = ENR.get(i)
    return {"id": i, "name": r["Singular"], "title": r["Title"]} if r else {"id": i, "name": None, "title": None}


def n_bnpcname(i):
    if not i:
        return None
    r = BNN.get(i)
    return {"id": i, "name": r["Singular"] if r else None, "nameRawHex": r["SingularRawHex"] if r else None}


def n_place(i):
    r = PLN.get(i) if i else None
    return {"id": i, "name": r["Name"]} if r else ({"id": i, "name": None} if i else None)


def n_item(i):
    return {"id": i, "name": ITEMS.get(i)}


def n_eitem(i):
    if not i:
        return None
    r = EITEM.get(i)
    return {"id": i, "name": r["Singular"] if r else None}


def n_quest(i):
    r = QUEST.get(i)
    return {"id": i, "name": r["Name"] if r else None, "classJobLevel": r["ClassJobLevel[0]"] if r else None, "expansion": r["Expansion"] if r else None}


def terr_info(tid):
    r = TT.get(tid)
    if not r:
        return {"territory": tid, "code": None, "placeName": None, "exVersion": None}
    ex = EXV.get(r["ExVersion"])
    return {"territory": tid, "code": r["Name"], "placeName": (n_place(r["PlaceName"]) or {}).get("name"), "exVersion": r["ExVersion"], "exVersionName": ex["Name"] if ex else None}


def level_row(rid):
    if not rid:
        return None
    r = LEVEL.get(rid)
    if not r:
        return {"levelRow": rid, "resolved": False}
    o = {"levelRow": rid, "resolved": True, "x": round(r["X"], 3), "y": round(r["Y"], 3), "z": round(r["Z"], 3), "yaw": round(r["Yaw"], 4), "radius": r["Radius"],
         "objectType": r["Type"], "object": r["Object"], "map": r["Map"]}
    o.update(terr_info(r["Territory"]))
    return o


# ---------------------------------------------------------------- levemete NPC handlers (ENpcBase.ENpcData ranges)
HANDLER_NAMES = {0x6: "GuildLeveAssignment", 0xC: "CompanyLeveOfficer", 0xE: "CraftLeveClient"}
npc_handlers = {}
for nid, r in ENB.items():
    hs = []
    for i in range(32):
        v = r.get(f"ENpcData[{i}]", 0)
        if v and (v >> 16) in HANDLER_NAMES:
            hs.append({"handlerId": v, "kind": HANDLER_NAMES[v >> 16], "row": v & 0xFFFF})
    if hs:
        npc_handlers[nid] = hs

GATE_BY_HANDLER = {}
for _rid, _g in GA.items():
    GATE_BY_HANDLER[_rid] = {"handlerId": _rid, "row": _rid & 0xFFFF, "type": _g["Type"], "quests": [n_quest(_g["Quest[0]"]), n_quest(_g["Quest[1]"])]}


def gate_for(npc, t):
    if t == "crafting":
        return {"status": "missing", "note": "craft/fisher leves: the data names the delivery client; the issuing guild levemete (GuildLeveAssignment row for the matching category) is not linked per leve; unlock quest unknown"}
    if not npc:
        return {"status": "missing"}
    hs = [h for h in npc["handlers"] if h["kind"] == "GuildLeveAssignment"]
    if not hs:
        return {"status": "missing", "note": "no 0x6 handler on the levemete NPC"}
    g = GATE_BY_HANDLER.get(hs[0]["handlerId"])
    return {"status": "sheet", "handler": g, "tag": "sheet:ENpcBase.ENpcData -> GuildleveAssignment.Quest[0..1]; the leve's own gate is ClassJobLevel"}


# ---------------------------------------------------------------- per-type payloads
def rewards(r):
    out = {"expReward": r["ExpReward"], "expFactor": round(r["ExpFactor"], 4), "gil": r["GilReward"], "rewardItemRow": r["LeveRewardItem"], "groups": []}
    ri = REWI.get(r["LeveRewardItem"])
    if not ri:
        out["missing"] = "LeveRewardItem row %s does not resolve" % r["LeveRewardItem"]
        return out
    for k in range(8):
        g = ri[f"LeveRewardItemGroup[{k}]"]
        p = ri[f"ProbabilityPercent[{k}]"]
        if not g and not p:
            continue
        grow = REWG.get(g)
        items = []
        if grow:
            for j in range(9):
                it = grow[f"Item[{j}]"]
                if it:
                    items.append({"item": n_item(it), "count": grow[f"Count[{j}]"], "hq": bool(grow[f"IsHQ[{j}]"])})
        out["groups"].append({"slot": k, "groupRow": g, "probabilityPercent": p, "items": items})
    return out


def battle_payload(row):
    b = BL.get(row)
    if not b:
        return None
    slots = []
    for k in range(8):
        pre = f"LeveData[{k}]."
        name = b[pre + "BNpcName"]; base = b[pre + "BaseID"]
        appear = [b[pre + f"NumOfAppearance[{j}]"] for j in range(8)]
        params = [b[pre + f"ToDoParam[{j}]"] for j in range(5)]
        s = {"slot": k, "bnpcName": n_bnpcname(name), "baseId": base, "baseIdKind": ("BNpcBase" if 0 < base < 1000000 else "EObj/EventItem-range" if base >= 2000000 else None),
             "enemyLevel": b[pre + "EnemyLevel"], "toDoNumberInvolved": b[pre + "ToDoNumberInvolved"], "toDoParam": params,
             "itemInvolved": n_eitem(b[pre + "ItemsInvolved"]), "itemInvolvedQty": b[pre + "ItemsInvolvedQty"], "itemDropRate": b[pre + "ItemDropRate"],
             "numOfAppearance": appear, "toDoSequence": b[f"ToDoSequence[{k}]"], "timeRaw": b[f"Time[{k}]"]}
        if base >= 2000000:
            e = EOBJ.get(base)
            s["eobjName"] = e["Singular"] if e else None
        if not (name or base or s["toDoNumberInvolved"] or any(params) or any(appear) or s["itemInvolved"]):
            continue
        slots.append(s)
    rule = b["Rule"]
    return {"battleLeveRow": row, "rule": {"id": rule, "name": (BLR.get(rule) or {}).get("Rule")}, "variant": b["Variant"], "helpRaw": [b["Help[0]"], b["Help[1]"]],
            "objectives": [{"leveString": b[f"Objectives[{i}]"], "text": (LSTR.get(b[f"Objectives[{i}]"]) or {}).get("Objective")} for i in range(3) if b[f"Objectives[{i}]"]],
            "slots": slots, "killTotalInferred": sum(sum(s["numOfAppearance"]) for s in slots if s["bnpcName"])}


def craft_payload(row):
    c = CL.get(row)
    if not c:
        return None
    return {"craftLeveRow": row, "leveBackRef": c["Leve"], "craftLeveTalk": c["CraftLeveTalk"], "repeats": c["Repeats"],
            "items": [{"item": n_item(c[f"Item[{i}]"]), "count": c[f"ItemCount[{i}]"]} for i in range(4) if c[f"Item[{i}]"]]}


def gather_payload(row):
    g = GL.get(row)
    if not g:
        return None
    routes = []
    for i in range(4):
        rr = g[f"Route[{i}]"]
        if not rr:
            continue
        route = GLR.get(rr)
        pts = []
        if route:
            for j in range(12):
                gp, pr = route[f"GatheringPoint[{j}]"], route[f"PopRange[{j}]"]
                if gp or pr:
                    pts.append({"gatheringPoint": gp, "popRange": level_row(pr)})
        routes.append({"slot": i, "route": rr, "points": pts})
    be = g["BNpcEntry"]
    return {"gatheringLeveRow": row, "rule": {"id": g["Rule"], "name": (GLRULE.get(g["Rule"]) or {}).get("Rule")}, "routes": routes,
            "requiredItems": [{"item": n_eitem(g[f"RequiredItem[{i}]"]), "quantity": g[f"RequiredItemQuantity[{i}]"]} for i in range(4) if g[f"RequiredItem[{i}]"]],
            "bnpcEntry": be, "bnpcEntryRaw": ({k: v for k, v in GLB[be].items() if not k.endswith("RawHex") and v} if be and be in GLB else None),
            "objectiveRaw": [g["Objective[0]"], g["Objective[1]"]], "itemNumber": g["ItemNumber"], "variant": g["Varient"], "useSecondaryTool": g["UseSecondaryTool"]}


def company_payload(row):
    c = COM.get(row)
    if not c:
        return None
    slots = []
    for k in range(8):
        pre = f"CompanyLeveStruct[{k}]."
        name = c[pre + "BNpcName"]; base = c[pre + "BaseID"]
        params = [c[pre + f"ToDoParam[{j}]"] for j in range(6)]
        appear = [c[pre + f"NumOfAppearance[{j}]"] for j in range(8)]
        s = {"slot": k, "bnpcName": n_bnpcname(name), "baseId": base, "enemyLevel": c[pre + "EnemyLevel"], "toDoParam": params, "itemInvolved": n_eitem(c[pre + "ItemsInvolved"]),
             "itemInvolvedQty": c[pre + "ItemsInvolvedQty"], "itemDropRate": c[pre + "ItemDropRate"], "numOfAppearance": appear, "toDoSequence": c[f"ToDoSequence[{k}]"], "routePointTimeRaw": c[f"RoutePointTime[{k}]"]}
        if not (name or base or any(params) or any(appear) or s["itemInvolved"]):
            continue
        slots.append(s)
    rule = c["Rule"]; rr = COMRULE.get(rule) or {}
    return {"companyLeveRow": row, "rule": {"id": rule, "name": rr.get("Type"), "objectiveText": (LSTR.get(rr.get("Objective")) or {}).get("Objective") if rr else None,
                                            "helpText": (LSTR.get(rr.get("Help")) or {}).get("Objective") if rr and rr.get("Help") else None}, "ruleParam": c["RuleParam"], "slots": slots}


# ---------------------------------------------------------------- build
leves, excluded = [], []
for lid in sorted(LV):
    r = LV[lid]
    if not r["Name"]:
        excluded.append({"id": lid, "reason": "blank Name in the TC sheet (placeholder row)", "tag": "sheet"})
        continue
    t, row = dtype(r["DataId"])
    atype = r["LeveAssignmentType"]
    lm = level_row(r["LevelLevemete"])
    npc = None
    if lm and lm.get("resolved") and lm["objectType"] == 8:
        npc = {**n_enpc(lm["object"]), "handlers": npc_handlers.get(lm["object"], []), "placedInClientLayout": served_npc.get(lm["object"], [])}
    start = level_row(r["LevelStart"])
    issue_terr = lm.get("territory") if lm and lm.get("resolved") else None
    ex_terr = terr_info(issue_terr)["exVersion"] if issue_terr else None
    rec = {
        "id": lid, "name": r["Name"], "nameRawHex": r["NameRawHex"], "description": r["Description"],
        "type": t, "dataId": r["DataId"], "typeRow": row, "assignmentType": {"id": atype, "name": (ASSIGN.get(atype) or {}).get("Name")},
        "journalGenre": {"id": r["JournalGenre"], "name": (JG.get(r["JournalGenre"]) or {}).get("Name")},
        "classJobCategory": {"id": r["ClassJobCategory"], "name": (CJC.get(r["ClassJobCategory"]) or {}).get("Name")},
        "classJobLevel": r["ClassJobLevel"], "town": {"id": r["Town"], "name": (TOWN.get(r["Town"]) or {}).get("Name")},
        "leveClient": {"id": r["LeveClient"], "name": (CLIENT.get(r["LeveClient"]) or {}).get("Name")},
        "levemete": {"levelRow": lm, "npc": npc, "role": ("delivery-client (CraftLeveClient 0xE0000 handler; the guild issuer is not named by the row)" if t == "crafting" else "issuer (GuildLeveAssignment handler)"),
                     "roleTag": "inferred (ENpcData handler class of the NPC; sheet)",
                     "gate": gate_for(npc, t)},
        "start": {"levelRow": start, "placeNameStart": n_place(r["PlaceNameStart"]), "placeNameStartZone": n_place(r["PlaceNameStartZone"]), "placeNameIssued": n_place(r["PlaceNameIssued"])},
        "timeLimitMinutes": r["TimeLimit"], "allowanceCost": r["AllowanceCost"], "maxDifficulty": r["MaxDifficulty"], "canCancel": r["CanCancel"], "lockedLeveFlag": r["LockedLeve"],
        "bgm": r["BGM"], "fishingSpot": r["FishingSpot"], "icons": {"cityState": r["IconCityState"], "issuer": r["IconIssuer"], "leveVfx": r["LeveVfx"], "leveVfxFrame": r["LeveVfxFrame"],
                                                                    "leveVfxEffect": (VFX.get(r["LeveVfx"]) or {}).get("Effect")},
        "unknownRaw": {"Unknown1": r["Unknown1"], "Unknown2": r["Unknown2"]},
        "rewards": rewards(r),
        "expansionByIssuingTerritory": ex_terr,
    }
    pay = {"battle": battle_payload, "gathering": gather_payload, "crafting": craft_payload, "grand-company": company_payload}[t](r["DataId"]) if t else None
    rec["objective"] = pay
    # served status (sheet vs repository client-derived data)
    srv = {"issuingTerritoryServed": bool(issue_terr in served_terr) if issue_terr else None,
           "levemeteNpcPlaced": bool(npc and npc["placedInClientLayout"]),
           "startTerritoryServed": bool(start and start.get("resolved") and start["territory"] in served_terr)}
    if t in ("battle", "grand-company") and pay:
        names = [s["bnpcName"]["id"] for s in pay["slots"] if s["bnpcName"]]
        sterr = start["territory"] if start and start.get("resolved") else None
        srv["bnpcNamesAmbientInStartTerritory"] = {str(n): (sterr in spawn_names.get(n, set())) for n in names} if sterr else None
        srv["bnpcNamesAmbientAnywhere"] = {str(n): sorted(spawn_names.get(n, [])) for n in names}
        bases = [s["baseId"] for s in pay["slots"] if s["bnpcName"] and 0 < s["baseId"] < 1000000]
        srv["bnpcBaseAmbientPointsInStartTerritory"] = {str(b): spawn_base.get(b, {}).get(sterr, 0) for b in bases} if sterr else None
    rec["served"] = srv
    miss = []
    if not lm or not lm.get("resolved"):
        miss.append("levemete Level row does not resolve")
    elif not npc:
        miss.append("levemete Level row is not an ENpcBase (Type %s)" % lm["objectType"])
    if t in ("battle", "grand-company", "gathering") and not (start and start.get("resolved")):
        miss.append("LevelStart is 0/unresolved")
    if pay is None:
        miss.append("payload row %s of type %s not found" % (r["DataId"], t))
    if t == "battle" and pay:
        for s in pay["slots"]:
            if s["bnpcName"] and not s["bnpcName"]["name"]:
                miss.append("slot %d BNpcName %d has an empty TC name" % (s["slot"], s["bnpcName"]["id"]))
    rec["missing"] = miss
    rec["tags"] = {"identity": "sheet:Leve", "type": "sheet:Leve.DataId range -> BattleLeve/GatheringLeve/CompanyLeve/CraftLeve row",
                   "levemete": "sheet:Level + ENpcResident/ENpcBase", "objective": "sheet:%s" % {"battle": "BattleLeve", "gathering": "GatheringLeve", "crafting": "CraftLeve", "grand-company": "CompanyLeve"}[t],
                   "rewards": "sheet:LeveRewardItem/LeveRewardItemGroup", "expansionByIssuingTerritory": "inferred (TerritoryType.ExVersion of the levemete's territory)",
                   "served": "npcs: client-layout (data/original-client/npcs); bnpc*Ambient*: legacy_layout_candidate (spawns files cite sapphire_33_reference; the client LGB has no BattleNPC objects)", "killTotalInferred": "inferred (sum of NumOfAppearance[0..7] over named slots; field semantics UNKNOWN)", "baseIdKind": "inferred"}
    leves.append(rec)

# ---------------------------------------------------------------- levemetes + unlock gates
lm_index = {}
for l in leves:
    n = l["levemete"]["npc"]
    if n:
        e = lm_index.setdefault(n["id"], {"enpcBaseId": n["id"], "name": n["name"], "title": n["title"], "handlers": n["handlers"], "placedInClientLayout": n["placedInClientLayout"],
                                         "levelRows": set(), "territories": set(), "leves": 0, "types": collections.Counter()})
        lr = l["levemete"]["levelRow"]
        e["levelRows"].add(lr["levelRow"]); e["territories"].add((lr["territory"], lr["code"], lr["placeName"]))
        e["leves"] += 1; e["types"][l["type"]] += 1
levemetes = []
for k, e in sorted(lm_index.items()):
    e["levelRows"] = sorted(e["levelRows"]); e["territories"] = [{"territory": a, "code": b, "placeName": c} for a, b, c in sorted(e["territories"], key=lambda z: z[0])]
    e["types"] = dict(e["types"])
    levemetes.append(e)
# all NPCs carrying a leve handler even if no leve names them
other = [{"enpcBaseId": nid, "name": n_enpc(nid)["name"], "title": n_enpc(nid)["title"], "handlers": hs, "referencedByLeves": nid in lm_index} for nid, hs in sorted(npc_handlers.items())]
gates = []
for rid, g in sorted(GA.items()):
    gates.append({"handlerId": rid, "kind": "GuildLeveAssignment", "row": rid & 0xFFFF, "type": g["Type"], "assignmentTalk": g["AssignmentTalk"],
                  "quests": [n_quest(g["Quest[0]"]), n_quest(g["Quest[1]"])],
                  "unknownRaw": {f"Unknown{i}": g[f"Unknown{i}"] for i in range(7)},
                  "clientStructsNames": {"Unknown0": "(byte, +0x10)", "Unknown1": "RequiredGrandCompanyRank (+0x11, REF ClientStructs GuildleveAssignmentEventHandler)", "Unknown2..6": "packed bools (+0x12)"},
                  "npcs": [n for n, hs in npc_handlers.items() if any(h["handlerId"] == rid for h in hs)]})
unlock_quests = []
for qid, q in sorted(QUEST.items()):
    if re.search("理符", q["Name"]):
        unlock_quests.append({"quest": n_quest(qid), "previousQuest": n_quest(q["PreviousQuest[0]"]) if q["PreviousQuest[0]"] else None, "previousQuests": [n_quest(q[f"PreviousQuest[{i}]"]) for i in range(3) if q[f"PreviousQuest[{i}]"]], "placeName": n_place(q["PlaceName"]),
                              "journalGenre": {"id": q["JournalGenre"], "name": (JG.get(q["JournalGenre"]) or {}).get("Name")}, "tag": "sheet:Quest (name contains 理符)"})
cat = [{"row": k, "categories": [{"id": v[f"Category[{i}]"], "name": (ASSIGN.get(v[f"Category[{i}]"]) or {}).get("Name")} for i in range(8) if v[f"Category[{i}]"]]} for k, v in sorted(GAC.items())]

# ---------------------------------------------------------------- write
HERE = Path(__file__).resolve().parent
legend = {"sheet": "installed TC EXD row read by tools/story/_msq_schema", "client-layout": "data/original-client/* (client-derived)", "inferred": "derived by this lane", "missing": "not found"}
jdump({"schema": "lane-leves/1", "generated": time.strftime("%Y-%m-%d"), "source": "installed TC 7.3 EXD (read-only); schemas: work/world-evidence-pack EXDSchema copies validated by column count",
       "tagLegend": legend, "count": len(leves), "leves": leves}, HERE / "leves.json", indent=None)
jdump({"excluded": excluded}, HERE / "out/excluded.json")
jdump({"levemetesReferencedByLeves": levemetes, "allNpcsWithLeveHandlers": other}, HERE / "out/levemetes.json")
jdump({"gates": gates, "assignmentCategories": cat, "unlockQuestsByName": unlock_quests, "note": "per-tier unlock = Quest rows named ...理符開放 (sheet); the leve rows carry only ClassJobLevel as a gate"}, HERE / "out/unlock-gates.json")
jdump({"LeveSystemDefine": {str(k): {"name": v["Unknown0"], "value": v["Unknown1"]} for k, v in SYSDEF.items()}}, HERE / "out/leve-system-define.json")
print("leves", len(leves), "excluded", len(excluded), "levemetes", len(levemetes), "npcs with handlers", len(other))
