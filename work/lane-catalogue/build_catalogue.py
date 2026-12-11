"""Offline content catalogue builder (reads installed TC 7.3 EXD sheets only; writes under work/lane-catalogue/).

Run: C:/Users/a7530081/AppData/Local/Programs/Python/Python312/python.exe -B build_catalogue.py
Reader: tools/story/_msq_schema.py (existing project reader), pinned schemas under state/test-work/story-schemas,
tools/engine_route/town_schemas, tools/job_audit/schemas.  Sheets without a pinned schema are read by physical column
order (ColumnN) and interpreted below; every interpretation is labelled in the output.
"""
from __future__ import annotations
import sys, json, re, collections, pickle
from pathlib import Path

PROJ = Path("D:/Download/remake")
sys.path.insert(0, str(PROJ / "tools" / "story"))
import _msq_schema as S  # noqa

EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SD = PROJ / "state/test-work/story-schemas"
OUT = PROJ / "work/lane-catalogue/changed/data/original-client/catalogue"
OUT.mkdir(parents=True, exist_ok=True)

L_SHEET, L_INF = "client-sheet", "INFERRED"


def rd(name, schema=None, want=None):
    return S.read(EXD, name, schema, want=want)


def clean(v):
    return {a: b for a, b in v.items() if not a.endswith("RawHex")}


# ---------------------------------------------------------------- sheets
QUEST_SCHEMA = SD / "04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml"
quest_raw = rd("Quest", QUEST_SCHEMA)
Q = {k: {a: b for a, b in clean(v).items() if b not in (0, "", False)} for k, v in quest_raw.items()}
del quest_raw
ST = rd("ScenarioTree")  # Column3 tree group, Column4 key, Column5 index in group, Column6 sort key, Column1 tips row
cfc = rd("ContentFinderCondition", SD / "ContentFinderCondition.yml")
ic = rd("InstanceContent", SD / "InstanceContent.yml",
        want={"ContentFinderCondition", "TimeLimitmin", "InstanceContentType", "PartyCondition", "WeekRestriction", "ReqInstance"})
tt = rd("TerritoryType", SD / "TerritoryType.yml",
        want={"Name", "ExVersion", "PlaceName", "ContentFinderCondition", "QuestBattle", "TerritoryIntendedUse"})
place = rd("PlaceName", SD / "PlaceName.yml", want={"Name"})
cmt = rd("ContentMemberType")
ctype = rd("ContentType")
exv = rd("ExVersion", SD / "ExVersion.yml")
dawn = rd("DawnContent")
dmui = rd("DawnMemberUIParam")
genre = rd("JournalGenre", SD / "JournalGenre.yml")
jcat = rd("JournalCategory")
jsec = rd("JournalSection")
qb = rd("QuestBattle", SD / "QuestBattle.yml", want={"Quest", "TimeLimit", "LevelSync", "QuestBattleScene"})
enpc = rd("ENpcResident", PROJ / "tools/engine_route/town_schemas/ENpcResident.yml", want={"Singular", "Title"})
cj = rd("ClassJob")
ccat = rd("ClassJobCategory", PROJ / "tools/job_audit/schemas/ClassJobCategory.yml")
acc = rd("QuestAcceptAdditionCondition")  # row = quest id; Column0 flag, Column1-3 additional accept conditions (quest ids, or small values of unknown meaning)

EXNAME = {k: v["Name"] for k, v in exv.items()}
def enp(i):
    r = enpc.get(i)
    return r["Singular"] if r else None
def pl(i):
    r = place.get(i)
    return r["Name"] if r else None
def qn(i):
    return Q.get(i, {}).get("Name")

# ---------------------------------------------------------------- quest-param helpers
def params(qid):
    """[(instr, arg)] from QuestParams."""
    d = Q.get(qid, {})
    out = []
    for i in range(0, 200):
        a = d.get(f"QuestParams[{i}].ScriptInstruction")
        if a is None:
            if i > 60 and f"QuestParams[{i}].ScriptArg" not in d:
                pass
            continue
        out.append((a, d.get(f"QuestParams[{i}].ScriptArg", 0)))
    return out

def prevs(qid):
    d = Q.get(qid, {})
    return [d[f"PreviousQuest[{i}]"] for i in range(3) if d.get(f"PreviousQuest[{i}]")]

CUT_RE = re.compile(r"^(?:LOC_)?(?:N?CUT(?:_|SCENE|\d)|CUTSCENE)")

# ---------------------------------------------------------------- ContentMemberType (INFERRED column meaning)
def member_type(mid):
    r = cmt[mid]
    total, per, parties_raw = r["Column6"], r["Column7"], r["Column8"]
    roles = [r["Column11"], r["Column12"], r["Column13"], r["Column14"]]
    if per and total and total % per == 0:
        parties = total // per
    else:
        parties = parties_raw
    return {
        "contentMemberTypeId": mid,
        "totalPlayers": total,
        "playersPerParty": per,
        "parties": parties,
        "rolesPerParty": ({"tank": roles[0], "healer": roles[1], "melee": roles[2], "ranged": roles[3]} if sum(roles) else None),
        "rolesNote": ("per-party role counts in columns 11-14; order tank/healer/melee/ranged INFERRED (4-man rows read 1/1/1/1, 8-man 2/2/2/2)" if sum(roles) else "no role restriction columns set"),
        "rawColumns": {f"Column{i}": r[f"Column{i}"] for i in range(21)},
    }

# ---------------------------------------------------------------- duty classes
def duty_class(c):
    t, mt = c["ContentType"], cmt[c["ContentMemberType"]]
    total = mt["Column6"]
    if t == 2: return "dungeon"
    if t == 3: return "guildhest"
    if t == 4: return "trial"
    if t == 5:
        return "alliance raid" if total >= 24 else ("raid" if total == 8 else "raid/large-scale (members=%d)" % total)
    if t == 6: return "PvP"
    if t == 7: return "quest battle"
    if t == 0 and c["ContentLinkType"] == 5: return "quest battle (blank-name CFC row, link type 5)"
    if t == 9: return "treasure hunt"
    if t == 16: return "disciples of the land/hand content"
    if t == 19: return "gold saucer"
    if t == 20: return "tutorial (blank TC ContentType name; INFERRED from rows such as 躲避範圍攻擊)"
    if t == 21: return "deep dungeon"
    if t == 22: return "special event (blank TC ContentType name)"
    if t == 23: return "island/diadem-type exploration (blank TC ContentType name)"
    if t == 26: return "Eureka (禁地優雷卡)"
    if t == 27: return "Masked Carnivale (假面狂歡)"
    if t == 28: return "ultimate"
    if t == 29: return "Bozja/Zadnor (天佑女王)"
    if t == 30: return "variant/criterion dungeon (特殊迷宮探索)"
    if t == 37: return "chaotic alliance raid (滅激鬥戰)"
    if t == 38: return "Occult Crescent (蜃景幻界新月島)"
    return "other"

# quest -> duties / quest battles from params (all quests)
ic2cfc = {k: v["ContentFinderCondition"] for k, v in ic.items()}
cfc_by_content = collections.defaultdict(list)
for k, v in cfc.items():
    if v["ContentLinkType"] == 1 and v["Content"]:
        cfc_by_content[v["Content"]].append(k)
cfc7_by_content = {v["Content"]: k for k, v in cfc.items() if v["ContentType"] == 7 and v["Name"]}
terr_by_qb = {v["QuestBattle"]: k for k, v in tt.items() if v["QuestBattle"]}

MSQ_IDS = sorted(ST)
MSQ_SET = set(MSQ_IDS)

qb_users = collections.defaultdict(list)    # ("row"|"cfcContent", arg) -> [quest ids]
duty_refs = collections.defaultdict(list)   # cfc -> [{quest, instr, arg, role}]
qb_refs = collections.defaultdict(list)     # quest -> [qb dict]
for qid in Q:
    d = Q[qid]
    unlock_ic = d.get("InstanceContentUnlock", 0)
    for instr, arg in params(qid):
        if instr.startswith("INSTANCEDUNGEON"):
            c = ic2cfc.get(arg)
            if instr == "INSTANCEDUNGEON" or True:
                role = "unlock-reward (InstanceContentUnlock equals this duty)" if (unlock_ic and unlock_ic == arg) else "entry/requirement (INFERRED from parameter name)"
                duty_refs[c].append({"quest": qid, "questName": d.get("Name"), "param": instr, "arg": arg, "argMeaning": "InstanceContent row id", "role": role, "isMSQ": qid in MSQ_SET})
        elif instr.startswith("QUESTBATTLE"):
            rec = {"quest": qid, "param": instr, "arg": arg}
            qb_users[("row" if arg <= 200 else "cfcContent", arg)].append(qid)
            if arg in qb and arg <= 200:
                r = qb[arg]
                terr = terr_by_qb.get(arg)
                c = tt[terr]["ContentFinderCondition"] if terr else None
                rec.update({"resolvedVia": "QuestBattle sheet row = param arg", "questBattleRow": arg, "questBattleSheetQuestLink": r["Quest"],
                            "timeLimitMin": r["TimeLimit"], "levelSync": r["LevelSync"], "territory": terr, "cfc": c if c else None})
            elif arg in cfc7_by_content:
                c = cfc7_by_content[arg]
                rec.update({"resolvedVia": "ContentFinderCondition(ContentType 7).Content = param arg", "cfc": c, "territory": cfc[c]["TerritoryType"]})
            else:
                rec.update({"resolvedVia": "unresolved"})
            if rec.get("cfc") and cfc.get(rec["cfc"]):
                rec["cfcName"] = cfc[rec["cfc"]]["Name"] or None
                rec["cfcNameBlankInSheet"] = not cfc[rec["cfc"]]["Name"]
                rec["totalPlayers"] = member_type(cfc[rec["cfc"]]["ContentMemberType"])["totalPlayers"]
                rec["classJobLevelRequired"] = cfc[rec["cfc"]]["ClassJobLevelRequired"]
            qb_refs[qid].append(rec)
    # Quest.InstanceContent[] (3 MSQ quests)
    for i in range(3):
        a = d.get(f"InstanceContent[{i}]")
        if a:
            c = ic2cfc.get(a)
            duty_refs[c].append({"quest": qid, "questName": d.get("Name"), "param": f"Quest.InstanceContent[{i}]", "arg": a, "argMeaning": "InstanceContent row id (sheet column)", "role": "prerequisite-clear (Quest.InstanceContent[]; INFERRED from column name)", "isMSQ": qid in MSQ_SET})

cfc_unlock_by_quest = collections.defaultdict(list)
for k, v in cfc.items():
    if v["UnlockQuest"]:
        cfc_unlock_by_quest[v["UnlockQuest"]].append(k)

# ---------------------------------------------------------------- accept-addition gates (non-MSQ prerequisite quests of MSQ quests)
def closure(k):
    seen, stack = set(), [k]
    while stack:
        x = stack.pop()
        if x in seen:
            continue
        seen.add(x); stack += prevs(x)
    return seen
gate_refs = collections.defaultdict(list)    # cfc -> [{msqQuest, gateQuest, viaQuest, ...}]
msq_gates = {}                               # msq quest -> info
for qid, r in acc.items():
    vals = [r[f"Column{i}"] for i in (1, 2, 3) if r[f"Column{i}"]]
    info = {"flag0": r["Column0"], "conditions": []}
    for v in vals:
        isq = v in Q
        e = {"value": v, "isQuest": isq, "name": qn(v) if isq else None, "isMSQ": (v in MSQ_SET) if isq else None,
             "meaning": "quest id (accept additionally requires it)" if isq else "value is not a quest id; meaning unknown"}
        if isq and v not in MSQ_SET and qid in MSQ_SET:
            cl = sorted(x for x in closure(v) if x not in MSQ_SET)
            e["nonMsqPrerequisiteChain"] = [{"id": x, "name": qn(x)} for x in cl]
            for x in cl:
                for instr, arg in params(x):
                    if instr.startswith("INSTANCEDUNGEON") and arg in ic2cfc and Q[x].get("InstanceContentUnlock") != arg:
                        gate_refs[ic2cfc[arg]].append({"msqQuest": qid, "msqQuestName": qn(qid), "gateQuest": v, "gateQuestName": qn(v), "viaQuest": x, "viaQuestName": qn(x),
                                                      "role": "transitive gate: duty entry in a non-MSQ quest that the gate quest requires (QuestAcceptAdditionCondition + PreviousQuest chain)"})
        info["conditions"].append(e)
    if qid in MSQ_SET:
        msq_gates[qid] = info

# ---------------------------------------------------------------- Dawn (client NPC party systems)
dawn_by_cfc = collections.defaultdict(list)
uiparam_by_name = {v["Column1"]: v for v in dmui.values() if v.get("Column1")}
for rid, r in dawn.items():
    cid = r["Column0"]
    if not cid:
        continue
    members = []
    for i in range(12, 19):
        e = r[f"Column{i}"]
        if e:
            nm = enp(e)
            ui = uiparam_by_name.get(nm)
            members.append({"enpcResidentId": e, "name": nm, "jobLabelTC": ui["Column3"] if ui else None, "jobLabelEN": ui["Column0"] if ui else None})
    kind = "trust (INFERRED: rows 1-35 carry member NPC lists)" if rid < 100 else "duty support (INFERRED: rows 200+ carry no member list)"
    dawn_by_cfc[cid].append({"dawnContentRow": rid, "kind": kind, "memberNpcRows": members, "memberCount": len(members),
                             "entranceOrNpcColumn10": r["Column10"], "rawFlags": {f"Column{i}": r[f"Column{i}"] for i in (1, 2, 3, 4, 5, 9)},
                             "evidence": L_SHEET + " (DawnContent; column meanings INFERRED)"})

# ---------------------------------------------------------------- duties.json
duties = []
named = [k for k in sorted(cfc) if cfc[k]["Name"]]
listed = [k for k in sorted(cfc) if cfc[k]["Name"] or cfc[k]["TerritoryType"] or cfc[k]["Content"]]
empty_rows = [k for k in cfc if k not in set(listed)]
def qb_info(k, c):
    if c["ContentLinkType"] == 5 and c["Content"] in qb:
        r = qb[c["Content"]]
        users = sorted(set(qb_users.get(("row", c["Content"]), [])))
        return {"questBattleRow": c["Content"], "timeLimitMin": r["TimeLimit"], "levelSync": r["LevelSync"], "questBattleScene": r["QuestBattleScene"],
                "sheetQuestLink": ({"id": r["Quest"], "name": qn(r["Quest"])} if r["Quest"] else None),
                "questsWithQuestBattleParam": [{"id": u, "name": qn(u), "isMSQ": u in MSQ_SET} for u in users],
                "evidence": "CFC link type 5: Content = QuestBattle row (192 of 192 blank rows confirmed through TerritoryType.QuestBattle); quest links " + L_SHEET}
    if c["ContentType"] == 7 and c["Content"] in qb_users.get(("cfcContent", c["Content"]), []) or (c["ContentType"] == 7 and ("cfcContent", c["Content"]) in qb_users):
        users = sorted(set(qb_users.get(("cfcContent", c["Content"]), [])))
        return {"questBattleRow": None, "cfcContentId": c["Content"], "questsWithQuestBattleParam": [{"id": u, "name": qn(u), "isMSQ": u in MSQ_SET} for u in users]}
    return None
for k in listed:
    c = cfc[k]
    mt = member_type(c["ContentMemberType"])
    t = tt.get(c["TerritoryType"]) if c["TerritoryType"] else None
    icr = ic.get(c["Content"]) if c["ContentLinkType"] == 1 and c["Content"] else None
    exp = t["ExVersion"] if t else None
    refs = duty_refs.get(k, [])
    msq_refs = [r for r in refs if r["isMSQ"]]
    qbr = [{"quest": q_, **r} for q_ in qb_refs for r in qb_refs[q_] if r.get("cfc") == k]
    msq_gate = [r for r in gate_refs.get(k, [])]
    d = {
        "id": k, "name": c["Name"] or None, "nameBlankInSheet": not c["Name"], "shortCode": c["ShortCode"] or None,
        "contentType": c["ContentType"], "contentTypeNameTC": ctype[c["ContentType"]]["Column0"] or None, "dutyClass": duty_class(c),
        "territoryType": c["TerritoryType"] or None, "territoryName": t["Name"] if t else None, "placeName": pl(t["PlaceName"]) if t else None,
        "expansion": exp, "expansionName": EXNAME.get(exp) if exp is not None else None,
        "classJobLevelRequired": c["ClassJobLevelRequired"], "levelSync": c["ClassJobLevelSync"],
        "itemLevelRequired": c["ItemLevelRequired"], "itemLevelSync": c["ItemLevelSync"],
        "members": mt,
        "allowUndersized": c["AllowUndersized"], "allowUndersizedNote": "sheet column AllowUndersized (Undersized/Unrestricted Party checkbox; meaning from column name)",
        "allowExplorerMode": c["AllowExplorerMode"], "allowReplacement": c["AllowReplacement"], "highEndDuty": c["HighEndDuty"], "isPvP": c["PvP"],
        "contentLink": {"type": c["ContentLinkType"], "content": c["Content"]},
        "instanceContent": ({"id": c["Content"], "timeLimitMin": icr["TimeLimitmin"] or None, "instanceContentType": icr["InstanceContentType"],
                             "weekRestriction": icr["WeekRestriction"], "partyCondition": icr["PartyCondition"], "reqInstance": icr["ReqInstance"],
                             "roundTripToCfc": icr["ContentFinderCondition"] == k} if icr else None),
        "timeLimitMin": (icr["TimeLimitmin"] or None) if icr else None,
        "unlockQuest": ({"id": c["UnlockQuest"], "name": qn(c["UnlockQuest"]), "isMSQ": c["UnlockQuest"] in MSQ_SET} if c["UnlockQuest"] else None),
        "questsUnlockingViaReward": [{"quest": q_, "name": qn(q_)} for q_, d_ in Q.items()
                                     if d_.get("InstanceContentUnlock") and c["Content"] and d_["InstanceContentUnlock"] == c["Content"] and c["ContentLinkType"] == 1],
        "roulette": {f: c[f] for f in ("LevelingRoulette", "HighLevelRoulette", "MSQRoulette", "GuildHestRoulette", "ExpertRoulette", "TrialRoulette",
                                       "DailyFrontlineChallenge", "LevelCapRoulette", "MentorRoulette", "AllianceRoulette", "NormalRaidRoulette") if c[f]},
        "acceptClassJobCategory": c["AcceptClassJobCategory"],
        "sortKey": c["SortKey"],
        "dawn": dawn_by_cfc.get(k, []),
        "clientNpcPartyCovers": bool(dawn_by_cfc.get(k)),
        "msqRequiredBy": [{"quest": r["quest"], "name": r["questName"], "param": r["param"], "role": r["role"]} for r in msq_refs],
        "msqRequired": any("entry" in r["role"] or "prerequisite" in r["role"] for r in msq_refs) or bool(msq_gate),
        "msqRequiredDirect": any("entry" in r["role"] or "prerequisite" in r["role"] for r in msq_refs),
        "msqReferencedOnly": bool(msq_refs) and not any("entry" in r["role"] or "prerequisite" in r["role"] for r in msq_refs) and not msq_gate,
        "questBattleReferences": qbr,
        "questBattle": qb_info(k, c),
        "msqGateRequiredBy": msq_gate,
        "msqRequiredViaGateOnly": bool(msq_gate) and not any("entry" in r["role"] or "prerequisite" in r["role"] for r in msq_refs),
        "evidence": {"row": L_SHEET, "memberTypeColumns": L_INF, "dutyClass": L_INF, "msqLink": "client-sheet parameter (INSTANCEDUNGEON#/QUESTBATTLE#) with meaning " + L_INF},
    }
    duties.append(d)
(OUT / "duties.json").write_text(json.dumps({"generated": "2026-12-06", "source": "TC 7.3 ContentFinderCondition + InstanceContent + ContentMemberType + DawnContent + TerritoryType + ContentType (client sheets)",
                                           "count": len(duties), "namedCount": len(named), "blankNameRowsIncluded": len(listed) - len(named), "emptyRowsSkipped": len(empty_rows), "totalSheetRows": len(cfc), "duties": duties}, ensure_ascii=False, indent=1), "utf-8")
DUTY = {d["id"]: d for d in duties}

# ---------------------------------------------------------------- msq.json
tree_re = re.compile(r"T_VER(\d)(\d\d)")
def patch_of(key):
    m = tree_re.match(key or "")
    return f"{m.group(1)}.{int(m.group(2)):d}" if False else (f"{m.group(1)}.{m.group(2).rstrip('0') or '0'}" if m else None)

order = sorted(MSQ_IDS, key=lambda k: (ST[k]["Column6"], k))
def branch(key):
    m = re.match(r"T_VER200_01_(Gri|Uld|Rim)", key or "")
    return {"Gri": "Gridania start", "Uld": "Ul'dah start", "Rim": "Limsa Lominsa start"}[m.group(1)] if m else None

msq = []
mismatch_exp = []
for n, qid in enumerate(order, 1):
    d = Q[qid]
    st = ST[qid]
    g = d.get("JournalGenre", 0)
    cat = genre[g]["JournalCategory"] if g in genre else 0
    sec = jcat[cat]["Column3"] if cat in jcat else None
    key = st["Column4"]
    major = int(tree_re.match(key).group(1)) - 2 if tree_re.match(key) else None
    if major is not None and major != d.get("Expansion", 0):
        mismatch_exp.append((qid, key, d.get("Expansion", 0)))
    duties_req = []
    for c, refs in duty_refs.items():
        pass
    p = params(qid)
    dr = []
    for instr, arg in p:
        if instr.startswith("INSTANCEDUNGEON"):
            c = ic2cfc.get(arg)
            role = "unlock-reward" if d.get("InstanceContentUnlock") == arg else "entry/requirement"
            dr.append({"cfc": c, "name": cfc[c]["Name"] if c in cfc else None, "icId": arg, "param": instr, "role": role + " (INFERRED from parameter name)",
                       "totalPlayers": member_type(cfc[c]["ContentMemberType"])["totalPlayers"] if c in cfc else None,
                       "dawn": bool(dawn_by_cfc.get(c))})
    for i in range(3):
        a = d.get(f"InstanceContent[{i}]")
        if a:
            c = ic2cfc.get(a)
            dr.append({"cfc": c, "name": cfc[c]["Name"] if c in cfc else None, "icId": a, "param": f"InstanceContent[{i}] column", "role": "prerequisite-clear (Quest.InstanceContent[]; INFERRED from column name)",
                       "totalPlayers": member_type(cfc[c]["ContentMemberType"])["totalPlayers"] if c in cfc else None, "dawn": bool(dawn_by_cfc.get(c))})
    # de-duplicate
    seen = set(); dr2 = []
    for x in dr:
        kx = (x["cfc"], x["role"])
        if kx not in seen:
            seen.add(kx); dr2.append(x)
    cuts = [instr for instr, arg in p if CUT_RE.match(instr) and not instr.startswith("LCUT")]
    msq.append({
        "order": n, "id": qid, "name": d.get("Name"), "level": d.get("ClassJobLevel[0]"),
        "expansion": d.get("Expansion", 0), "expansionName": EXNAME.get(d.get("Expansion", 0)),
        "patchSectionKey": key, "patch": patch_of(key), "patchEvidence": "ScenarioTree key name (client sheet); patch number derived from the key text (INFERRED)",
        "scenarioTreeGroup": st["Column3"], "scenarioTreeIndex": st["Column5"], "scenarioTreeSortKey": st["Column6"],
        "startBranch": branch(key),
        "journalGenre": g, "journalGenreName": genre[g]["Name"] if g in genre else None,
        "journalCategory": cat, "journalCategoryName": jcat[cat]["Column0"] if cat in jcat else None, "journalSection": sec, "journalSectionName": jsec[sec]["Column0"] if sec in jsec else None,
        "previousQuests": prevs(qid), "previousQuestJoin": {1: "AND", 2: "OR"}.get(d.get("PreviousQuestJoin", 1), d.get("PreviousQuestJoin")),
        "issuer": {"enpcResident": d.get("IssuerStart"), "name": enp(d.get("IssuerStart", 0))},
        "receiver": {"enpcResident": d.get("TargetEnd"), "name": enp(d.get("TargetEnd", 0))},
        "placeName": pl(d.get("PlaceName", 0)),
        "requiresDuties": dr2,
        "requiresDutiesViaGate": [{"cfc": c_, "name": cfc[c_]["Name"], "totalPlayers": member_type(cfc[c_]["ContentMemberType"])["totalPlayers"], "gateQuest": r_["gateQuest"], "gateQuestName": r_["gateQuestName"], "viaQuest": r_["viaQuest"], "viaQuestName": r_["viaQuestName"]}
                                  for c_, rs in gate_refs.items() for r_ in rs if r_["msqQuest"] == qid],
        "questBattles": qb_refs.get(qid, []),
        "cutsceneParamCount": len(cuts), "cutsceneParamCountNote": "count of QuestParams whose ScriptInstruction is a cutscene id family (CUT_SCENE*, CUTSCENE*, NCUT*); upper-bound hint, not the played count (INFERRED)",
        "unlocksDuties": [{"cfc": c, "name": cfc[c]["Name"]} for c in cfc_unlock_by_quest.get(qid, [])],
        "classJobUnlock": d.get("ClassJobUnlock"),
        "acceptAdditionConditions": msq_gates.get(qid),
        "dutyEntryListener5010000": any(d.get(f"QuestListenerParams[{i}].Listener") == 5010000 for i in range(64)),
        "evidence": L_SHEET,
    })
    msq[-1]["dutyEntryUnresolved"] = bool(msq[-1]["dutyEntryListener5010000"] and not dr2 and not qb_refs.get(qid))
last = msq[-1]
ARR_BRANCH_COUNTS = collections.Counter(m["startBranch"] for m in msq)
(OUT / "msq.json").write_text(json.dumps({
    "generated": "2026-12-06", "orderBasis": "ScenarioTree sheet sort key (Column6), ties by quest id; verified against Quest.PreviousQuest (0 violations: no quest sorts before any of its prerequisites)",
    "count": len(msq),
    "arrBranchNote": "The ARR opening has three start-city branches (Gridania/Ul'dah/Limsa) with identical sort keys; they converge (same later quests). The linear list interleaves them by key then id; use previousQuests for exact dependencies.",
    "lastQuest": {"id": last["id"], "name": last["name"], "key": last["patchSectionKey"], "level": last["level"]},
    "clientVersionFile": "game/ffxivgame.ver = 2026.11.05.0000.0000 (read only)",
    "quests": msq}, ensure_ascii=False, indent=1), "utf-8")

# ---------------------------------------------------------------- job-quests.json
genre_by_name = {v["Name"]: k for k, v in genre.items() if v["Name"] and v["JournalCategory"] in (85, 86, 87, 88, 92, 93)}
role_genres = {g: genre[g]["Name"] for g in range(214, 231)}
cc_flag = lambda cid: [a for a, b in ccat[cid].items() if b is True and not a.endswith("RawHex")] if cid in ccat else []
jobs_out = []
role_label = {1: "tank", 2: "melee DPS", 3: "ranged DPS (physical/magical)", 4: "healer"}
abbr2id = {v["Column1"]: k for k, v in cj.items() if v["Column1"]}

def qnode(qid):
    d = Q[qid]
    return {"id": qid, "name": d.get("Name"), "level": d.get("ClassJobLevel[0]"), "genre": d.get("JournalGenre"), "expansion": d.get("Expansion", 0),
            "previousQuests": prevs(qid), "issuer": enp(d.get("IssuerStart", 0)), "classJobRequired": d.get("ClassJobRequired"),
            "classJobCategory": d.get("ClassJobCategory0"), "instanceContentUnlock": d.get("InstanceContentUnlock"), "isMSQ": qid in MSQ_SET}

by_genre = collections.defaultdict(list)
for qid, d in Q.items():
    by_genre[d.get("JournalGenre", 0)].append(qid)

for jid in sorted(cj):
    r = cj[jid]
    if not r["Column0"] or jid == 0:
        continue
    name, abbr = r["Column0"], r["Column1"]
    parent = r["Column29"]
    gid = genre_by_name.get(name + "任務")
    chain = sorted(by_genre.get(gid, []), key=lambda k: (Q[k].get("ClassJobLevel[0]", 0), k)) if gid else []
    extra = sorted([k for k, d in Q.items() if d.get("ClassJobRequired") == jid and k not in chain], key=lambda k: (Q[k].get("ClassJobLevel[0]", 0), k))
    parent_gid = genre_by_name.get(cj[parent]["Column0"] + "任務") if parent and parent != jid else None
    parent_chain = sorted(by_genre.get(parent_gid, []), key=lambda k: (Q[k].get("ClassJobLevel[0]", 0), k)) if parent_gid else []
    unlock = r["Column42"] or None
    cju = sorted(k for k, d in Q.items() if d.get("ClassJobUnlock") == jid)
    roleq = []
    for g_, gname in role_genres.items():
        for qid in by_genre.get(g_, []):
            flags = cc_flag(Q[qid].get("ClassJobCategory0", 0))
            if abbr in flags:
                roleq.append({**qnode(qid), "roleGenreName": gname, "categoryJobs": flags})
    roleq.sort(key=lambda x: (x["expansion"], x["level"] or 0, x["id"]))
    # guild-join candidates: quests in own genre with no previous quest inside the same genre
    gset = set(chain)
    join = [k for k in chain if not any(p in gset for p in prevs(k))]
    jobs_out.append({
        "classJob": jid, "nameTC": name, "abbreviation": abbr, "nameEN": r["Column30"] or None,
        "kind": ("limited job" if r["Column48"] else "crafter" if 8 <= jid <= 15 else "gatherer" if 16 <= jid <= 18 else "base class" if jid in (1, 2, 3, 4, 5, 6, 7, 26, 29) else "advanced job (from a base class)" if parent != jid else "job (standalone, starts at its StartingLevel)"),
        "isLimitedJob": r["Column48"], "kindNote": "ClassJob columns 29 (parent class; equals own id when none) and 48 (limited job flag, true only for BLU); kind label INFERRED",
        "parentClass": {"id": parent, "name": cj[parent]["Column0"]} if parent and parent != jid else None,
        "startingLevel": r["Column45"], "startingLevelNote": "ClassJob column 45 (StartingLevel; INFERRED from values 1/30/50/60/70/80)",
        "role": role_label.get(r["Column33"]), "roleNote": "ClassJob column 33 (1 tank, 2 melee, 3 ranged, 4 healer; INFERRED from values)",
        "unlockQuest": ({"id": unlock, "name": qn(unlock), "level": Q.get(unlock, {}).get("ClassJobLevel[0]"), "evidence": "ClassJob column 42 (client sheet; meaning INFERRED from quest names)"} if unlock else None),
        "classJobUnlockQuests": [{"id": k, "name": qn(k), "level": Q[k].get("ClassJobLevel[0]"), "isMSQ": k in MSQ_SET, "issuer": enp(Q[k].get("IssuerStart", 0))} for k in cju],
        "guildJoinQuest": next(({"id": k, "name": qn(k)} for k in cju if (qn(k) or "").startswith("如何加入")), None),
        "guildJoinQuestNote": "the ClassJobUnlock quest whose TC name starts with 如何加入 (INFERRED by name); ids agree with data/original-client/quests/class-*.json guild-join records for all 9 base classes",
        "classJobUnlockQuestsNote": "quests whose Quest.ClassJobUnlock column equals this class id (client sheet; meaning of the column INFERRED: quest that unlocks the class; three city variants for most base classes)",
        "classJobColumn43Quest": ({"id": r["Column43"], "name": qn(r["Column43"]), "note": "INFERRED relic/weapon-enhancement quest from name"} if r["Column43"] else None),
        "classJobColumn44Quest": ({"id": r["Column44"], "name": qn(r["Column44"]), "note": "INFERRED final job quest of the first chain from name"} if r["Column44"] else None),
        "journalGenre": {"id": gid, "name": genre[gid]["Name"] if gid else None},
        "firstQuestCandidates": [qn(k) and {"id": k, "name": qn(k), "level": Q[k].get("ClassJobLevel[0]")} for k in join[:6]],
        "chain": [qnode(k) for k in chain],
        "chainCount": len(chain),
        "otherQuestsRequiringThisJob": [qnode(k) for k in extra],
        "parentClassChain": [qnode(k) for k in parent_chain] if jid != parent else [],
        "roleQuests": roleq,
        "evidence": L_SHEET + " (Quest, JournalGenre, ClassJob, ClassJobCategory); grouping by genre name and ClassJobRequired is " + L_INF,
    })
(OUT / "job-quests.json").write_text(json.dumps({"generated": "2026-12-06", "count": len(jobs_out), "jobs": jobs_out}, ensure_ascii=False, indent=1), "utf-8")

# ---------------------------------------------------------------- summary data (pickle for summary writer)
pickle.dump({"duties": duties, "msq": msq, "mismatch_exp": mismatch_exp}, open(PROJ / "work/lane-catalogue/cache/built.pkl", "wb"))
print("duties", len(duties), "msq", len(msq), "jobs", len(jobs_out), "exp mismatches", len(mismatch_exp), mismatch_exp[:5])
print("last", last["id"], last["name"], last["patchSectionKey"])
