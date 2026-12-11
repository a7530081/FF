"""lane-duty-data builder: per-duty data for the MSQ-required ARR 2.x duties and the HW 3.x duties.
Reads (read-only): installed TC EXD sheets via tools/story/_msq_schema.py, data/original-client/catalogue/{duties,msq}.json, data/original-client/spawns/encounters
(existence only), state/conversion-cache/territories/<bg>/scene/markers.json (only where the bg directory equals the territory's own bg), and
work/lane-duty-data-2/build/extract.json (filtered rows of the untrusted evidence pack, see extract.py/extract2.py).
Writes only under work/lane-duty-data-2/duties/.
Run: C:/Users/a7530081/AppData/Local/Programs/Python/Python312/python.exe -I -B work/lane-duty-data-2/tools/build.py

Tier vocabulary (every value carries one of these in the section's "src" map as "<tier>|<ref>"):
  sheet          installed TC sheet value (or the catalogue generated from those sheets), name text verbatim
  evidence-pack  row of the world evidence pack (path in ref); community/Global/observation, never an official TW script
  inferred       join or reading made here, rule stated in ref
  missing        not found; ref lists the paths checked
"""
from __future__ import annotations
import json, re, struct, sys, collections
from pathlib import Path

sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path("D:/Download/remake")
sys.path.insert(0, str(ROOT / "tools" / "story"))
import _msq_schema as S  # noqa: E402

EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SD = ROOT / "state/test-work/story-schemas"
LANE = ROOT / "work/lane-duty-data-2"
OUT = LANE / "duties"
OUT.mkdir(parents=True, exist_ok=True)
GEN = "lane-duty-data-2/2026-12-07.1"
TABLES = "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/"

SB = [238, 243, 240, 241, 263, 242, 247, 239, 279, 537, 585, 611]
SHB = [676, 649, 657, 651, 656, 659, 666, 652, 687, 692, 714, 737, 738, 746, 777]
EW = [783, 785, 802, 789, 787, 786, 790, 792, 796, 844, 869, 870, 896, 886, 822, 949, 823, 964]
DT = [826, 824, 832, 829, 831, 825, 995, 827, 984, 1008, 1027, 1030, 1028, 1061]
NEW = SB + SHB + EW + DT
DEEP = set()   # duties that already have the deep lane-duty files (rooms, groups, EObjs)

cat = {d["id"]: d for d in json.load(open(ROOT / "data/original-client/catalogue/duties.json", encoding="utf8"))["duties"]}
msqs = json.load(open(ROOT / "data/original-client/catalogue/msq.json", encoding="utf8"))["quests"]
X = json.load(open(LANE / "build/extract.json", encoding="utf8"))

ic = S.read(EXD, "InstanceContent", SD / "InstanceContent.yml")
ictext = S.read(EXD, "InstanceContentTextData")
bnn = S.read(EXD, "BNpcName", SD / "BNpcName.yml", want={"Singular"})
action = S.read(EXD, "Action", SD / "Action.yml", want={"Name", "Cast100ms", "Recast100ms", "EffectRange", "CastType", "Omen"})
eobjn = S.read(EXD, "EObjName")


def bname(i):
    r = bnn.get(i) if i else None
    return (r or {}).get("Singular") or None


def act(aid):
    r = action.get(aid)
    if not r:
        return {"actionId": aid, "tcRow": False}
    return {"actionId": aid, "tcRow": True, "tcName": r["Name"] or None, "castSec": r["Cast100ms"] / 10, "recastSec": r["Recast100ms"] / 10,
            "effectRange": r["EffectRange"], "castType": r["CastType"], "omen": r["Omen"]}


def norm(s):
    s = re.sub(r"[^a-z0-9]+", " ", (s or "").casefold()).strip()
    return re.sub(r"^the ", "", s)


_ROM = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7, "viii": 8, "ix": 9, "x": 10, "xi": 11, "xii": 12, "xiii": 13, "xiv": 14, "xv": 15, "xx": 20, "xxi": 21, "xxii": 22, "xxiii": 23, "xxiv": 24, "xxv": 25}


def norm2(s):
    """looser name key for module-class-label vs Lodestone English: splits letters/digits, roman numerals -> int, leading zeros dropped"""
    s = re.sub(r"([a-z])(\d)|(\d)([a-z])", lambda m: (m.group(1) or m.group(3)) + " " + (m.group(2) or m.group(4)), (s or "").casefold())
    toks = []
    for t in norm(s).split():
        t = _ROM.get(t, t)
        toks.append(str(int(t)) if str(t).isdigit() else str(t))
    return " ".join(toks)


def src(d, tier, ref, *fields):
    d.setdefault("src", {}).setdefault(f"{tier}|{ref}", []).extend(fields)
    return d


def rnd(v, n=3):
    return round(float(v), n)


# ------------------------------------------------------------------ indexes over the extract
nid_en = {int(k): v for k, v in X["aku_nid_en"].items()}
en_nids = collections.defaultdict(set)
for k, v in nid_en.items():
    en_nids[norm(v)].add(k)
aku_by_zone = collections.defaultdict(list)
for r in X["aku_battle"]:
    aku_by_zone[r["zone"]].append(r)
exits_by_zone = collections.defaultdict(list)
for r in X["aku_exit"]:
    exits_by_zone[r["zone"]].append(r)
sap_by_terr = collections.defaultdict(list)
for r in X["sapphire"]:
    for t in set([r["territory_id"]] if r["territory_id"] else []) | set(r["tw_territory_candidate_ids"] or []):
        sap_by_terr[t].append(r)
cfc_of = lambda s: {int(c) for c in json.loads(s)}  # noqa: E731
lode_by_cfc = collections.defaultdict(list)
for r in X["lodestone_boss_refs"]:
    for c in cfc_of(r["content_finder_condition_ids"]):
        lode_by_cfc[c].append(r)
mods_by_cfc = collections.defaultdict(list)
for m in X["bossmod_modules"]:
    mods_by_cfc[m["group_id"]].append(m)
by_ns = collections.defaultdict(lambda: collections.defaultdict(list))
for k in ("bossmod_all_actor_action_links", "bossmod_all_mechanic_evidence", "bossmod_all_state_evidence", "bossmod_all_enum_ids"):
    for r in X[k]:
        by_ns[k][r["namespace"]].append(r)
ts_by_terr = collections.defaultdict(list)
for t in X["cactbot_trigger_sets"]:
    for tt in t["territory_type_ids"]:
        ts_by_terr[tt].append(t)
tl_by_set = collections.defaultdict(list)
for e in X["cactbot_timeline_entries"]:
    for s in e["trigger_set_ids"]:
        tl_by_set[s].append(e)
trg_by_set = collections.defaultdict(list)
for e in X["cactbot_triggers"]:
    trg_by_set[e["trigger_set_id"]].append(e)
cov_by_terr = {r["territory_type_id"]: r for r in X["cactbot_zone_coverage"]}
live_inc = collections.defaultdict(list)
for r in X.get("live_npc_observation_incarnations", []):
    if r.get("npc_name_id"):
        live_inc[(r["territory_id"], r["npc_name_id"])].append(r)
live_sessions = {s["territory_id"]: s for s in X["live_zone_sessions"]}
live_sessions_all = collections.defaultdict(list)
for s_ in X["live_zone_sessions"]:
    live_sessions_all[s_["territory_id"]].append(s_["zone_session_id"])
rewards_by_cfc = collections.defaultdict(list)
for r in X["chest_boss_rewards"]:
    for c in cfc_of(r["content_finder_condition_ids"]):
        rewards_by_cfc[c].append(r)
dutycat = {r["duty_id"]: r for r in X["tw_duty_catalog"]}


# ------------------------------------------------------------------ markers (only the duty's own bg)
def own_markers(d):
    sc = d["shortCode"]
    bg = sc[:-3] if sc.endswith("_re") else sc
    p = ROOT / f"state/conversion-cache/territories/{bg}/scene/markers.json"
    if p.exists():
        return json.load(open(p, encoding="utf8"))["markers"], str(p.relative_to(ROOT)).replace("\\", "/"), bg
    return None, f"state/conversion-cache/territories/{bg}/scene/markers.json (absent)", bg


def pos(m):
    p = m.get("position") or m.get("pos")
    return [rnd(c, 4) for c in p] if p else None


# ------------------------------------------------------------------ one duty
def build(cfc):
    d = cat[cfc]
    terr = d["territoryType"]
    mem = d["members"]
    gap = []
    doc = {"schemaVersion": 2, "tool": GEN,
           "status": "candidate-data; engineering only; nothing verified in the client; evidence-pack values are community/Global observations, never TW official scripts",
           "tierVocabulary": ["sheet", "evidence-pack", "inferred", "missing"]}
    # ---- duty block
    unlock = []
    for q in msqs:
        hit = [r for r in q["requiresDuties"] if r["cfc"] == cfc]
        gate = [r for r in q["requiresDutiesViaGate"] if r.get("cfc") == cfc] if q["requiresDutiesViaGate"] else []
        if hit or gate:
            unlock.append({"questId": q["id"], "tcName": q["name"], "patch": q["patch"], "order": q["order"], "level": q["level"], "param": (hit or gate)[0].get("param"), "viaGate": bool(gate and not hit)})
    for g in d.get("msqGateRequiredBy") or []:
        unlock.append({"questId": g["msqQuest"], "tcName": g["msqQuestName"], "viaGateQuest": g["gateQuest"], "viaGateQuestName": g["gateQuestName"], "viaGate": True})
    raw = mem["rawColumns"]
    per = mem["rolesPerParty"]
    tot = {"tank": per["tank"] * mem["parties"], "healer": per["healer"] * mem["parties"], "melee": per["melee"] * mem["parties"], "ranged": per["ranged"] * mem["parties"]}
    tot["dpsSlots"] = tot["melee"] + tot["ranged"]
    duty = {"cfc": cfc, "tcName": d["name"], "dutyClass": d["dutyClass"], "contentTypeTC": d["contentTypeNameTC"], "expansion": d["expansion"],
            "territoryType": terr, "territoryName": d["territoryName"], "placeName": d["placeName"], "placeNameNote": "PlaceName text of the TerritoryType row",
            "levelRequired": d["classJobLevelRequired"], "levelSync": d["levelSync"], "itemLevelRequired": d["itemLevelRequired"], "itemLevelSync": d["itemLevelSync"],
            "timeLimitMin": d["timeLimitMin"], "allowUndersized": d["allowUndersized"], "allowExplorerMode": d.get("allowExplorerMode"),
            "contentMemberTypeId": mem["contentMemberTypeId"], "totalPlayers": mem["totalPlayers"], "parties": mem["parties"], "playersPerParty": mem["playersPerParty"],
            "rolesPerPartySheet": per, "rolesTotalDerived": tot,
            "partyPlan": f"{mem['parties']} party x {mem['playersPerParty']}: per party tank {per['tank']}, healer {per['healer']}, dps slots {per['melee'] + per['ranged']} (melee {per['melee']} / ranged {per['ranged']} column meaning inferred); total {tot['tank']}T/{tot['healer']}H/{tot['dpsSlots']}DPS",
            "unlockMsq": unlock, "cfcUnlockQuest": d["unlockQuest"], "dawnRows": [{"dawnContentRow": x["dawnContentRow"], "kind": x.get("kind"), "memberCount": x.get("memberCount"), "memberNpcRows": x.get("memberNpcRows"), "entranceOrNpcColumn10": x.get("entranceOrNpcColumn10"), "rawFlags": x.get("rawFlags")} for x in d.get("dawn") or []],
            "clientNpcPartyCovers": d.get("clientNpcPartyCovers"), "dawnNote": "DawnContent row present = covered by the client's own NPC-party system (catalogue flag clientNpcPartyCovers); column meanings inferred" if d.get("dawn") else "no DawnContent row for this CFC in the catalogue (checked data/original-client/catalogue/duties.json dawn[])",
            "instanceContentRow": d["contentLink"]["content"], "bg": d["shortCode"], "deepDataFile": (f"work/lane-duty/changed/data/original-client/duties/cfc-{cfc}.json" if cfc in DEEP else None)}
    src(duty, "sheet", "ContentFinderCondition/TerritoryType/ContentMemberType via data/original-client/catalogue/duties.json (generated from the installed TC sheets 2026-12-06)",
        "cfc", "tcName", "territoryType", "territoryName", "placeName", "levelRequired", "levelSync", "itemLevelRequired", "itemLevelSync", "timeLimitMin", "allowUndersized", "contentMemberTypeId",
        "totalPlayers", "parties", "playersPerParty", "rolesPerPartySheet", "instanceContentRow", "bg", "expansion")
    src(duty, "inferred", "dutyClass/contentType from ContentType sheet text; role column order tank/healer/melee/ranged and dps = melee+ranged are INFERRED (catalogue rolesNote); totals = per party x parties", "dutyClass", "rolesTotalDerived", "partyPlan", "contentTypeTC")
    src(duty, "sheet", "Quest sheet INSTANCEDUNGEON#/QUESTBATTLE# params + ScenarioTree order via data/original-client/catalogue/msq.json; parameter meaning INFERRED", "unlockMsq", "cfcUnlockQuest")
    src(duty, "sheet" if d.get("dawn") else "missing", "DawnContent sheet row(s) + member ENpcResident names via data/original-client/catalogue/duties.json dawn[] (kind/column meanings inferred)" if d.get("dawn") else "DawnContent: no row for this CFC (data/original-client/catalogue/duties.json dawn[] empty)" , "dawnRows", "clientNpcPartyCovers", "dawnNote")
    if not unlock:
        gap.append("unlock quest not found in catalogue msq.json")
    if cfc in DEEP:
        src(duty, "evidence-pack", "pointer to the deep lane-duty file (rooms, monsterGroups, eventObjects, coffers); its schema is v1", "deepDataFile")
    else:
        src(duty, "missing", "no deep lane-duty file; this file is the shallow schema", "deepDataFile")
    doc["duty"] = duty
    # ---- instance content
    link = d["contentLink"]
    icd = {"readAndCrossChecked": None}
    icrow = ic.get(link["content"]) if link.get("type") == 1 else None
    final_nid = None
    texts = []
    if icrow:
        checked = {k: icrow[k] for k in ("TimeLimitmin", "WinBGM", "BGM", "ContentFinderCondition", "InstanceContentType")}
        checked["crossCheckOk"] = bool(checked["ContentFinderCondition"] == cfc and checked["TimeLimitmin"] == d["timeLimitMin"])
        infer = {k: icrow[k] for k in ("NewPlayerBonusGil", "NewPlayerBonusExp", "FinalBossExp", "BossExp[0]", "BossExp[1]", "BossExp[2]", "BossExp[3]", "BossExp[4]", "InstanceClearExp", "InstanceClearGil",
                                       "InstanceContentRewardItem", "Cutscene", "LGBEventRange", "BNpcBaseBoss", "ContentDirectorManagedSG", "ContentTodo", "ContentDirectorBattleTalk")
                 if k in icrow and icrow[k] not in (0, False)}
        final_nid = infer.get("BNpcBaseBoss") or None
        tk = ("InstanceContentTextDataBossStart", "InstanceContentTextDataBossEnd", "InstanceContentTextDataObjectiveStart", "InstanceContentTextDataObjectiveEnd")
        tids = [icrow[k] for k in tk if icrow[k]]
        if tids:
            for t in range(min(tids), max(tids) + 1):
                if t in ictext and ictext[t]["Column0"]:
                    texts.append({"id": t, "text": ictext[t]["Column0"], "linkedAs": [k.replace("InstanceContentTextData", "") for k in tk if icrow[k] == t]})
        icd = {"row": link["content"], "readAndCrossChecked": checked, "inferredColumns": infer, "finalBossNameId": final_nid, "finalBossTcName": bname(final_nid), "text": texts}
        src(icd, "sheet", "InstanceContent row (pinned schema story-schemas/InstanceContent.yml), cross-checked against the catalogue", "readAndCrossChecked")
        src(icd, "inferred", "column labels from the pinned schema; docs/dungeon-audio.md warns equal column counts do not prove alignment; BNpcBaseBoss holds a BNpcName id (final boss), INFERRED", "inferredColumns", "finalBossNameId", "finalBossTcName")
        src(icd, "sheet", "InstanceContentTextData rows linked from the InstanceContent row; text verbatim", "text")
    else:
        icd = {"row": link.get("content"), "note": "contentLink type is not an InstanceContent row"}
        src(icd, "missing", f"ContentFinderCondition contentLink={link}", "row")
        gap.append("no InstanceContent row")
    doc["instanceContent"] = icd
    # ---- entrance / exit
    mk, mk_path, bg = own_markers(d)
    ent = {}
    exits = sorted({(round(r["x"], 1), round(r["y"], 1), round(r["z"], 1)) for r in exits_by_zone.get(terr, [])})
    ent["exitObject"] = {"eobjBase": 2000139, "tcName": (eobjn.get(2000139) or {}).get("Column0"), "observedPositions": [list(p) for p in exits[:6]], "observedRows": len(exits_by_zone.get(terr, []))}
    if exits:
        src(ent, "evidence-pack", TABLES.replace("FFXIV_TW_7_3_World_Evidence/tables/", "") + "v5-objects/aku_track_observations/catalogue/all_game_object_observations.jsonl.gz (EventObj base 2000139, zone_id=territory); observation, not TW verified", "exitObject")
    else:
        src(ent, "missing", "Aku catalogue EventObj base 2000139 for this zone_id: none; markers: " + mk_path, "exitObject")
        gap.append("exit object position unknown")
    if mk:
        pops = [{"instanceId": m["InstanceId"], "layer": m["layer"], "position": pos(m)} for m in mk.get("popRanges", [])]
        evr = [{"instanceId": m["InstanceId"], "layer": m["layer"], "position": pos(m)} for m in mk.get("eventRanges", [])]
        match = [e for e in evr if icrow and e["instanceId"] == icrow.get("LGBEventRange")]
        ent["popRanges"] = pops
        ent["entranceCandidate"] = match[0] if match else None
        src(ent, "evidence-pack", mk_path + " (client LGB markers extracted by the earlier original-path conversion; the client's PopRange pick at arrival is unmeasured)", "popRanges")
        if match:
            src(ent, "inferred", "InstanceContent.LGBEventRange (inferred column) equals an EventRange marker; read as the entrance side (INFERRED in lane-duty)", "entranceCandidate")
        else:
            src(ent, "missing", "LGBEventRange matched no EventRange marker in " + mk_path, "entranceCandidate")
            gap.append("entrance marker not matched")
    else:
        ent["popRanges"] = None
        ent["entranceCandidate"] = None
        src(ent, "missing", "markers: " + mk_path + "; encounter file data/original-client/spawns/encounters/%d.json absent or not read; no scan was done" % terr, "popRanges", "entranceCandidate")
        gap.append("entry position unknown (no own-bg markers)")
    doc["entryExit"] = ent
    # ---- bosses
    zone_aku = aku_by_zone.get(terr, [])
    sess = live_sessions.get(terr)
    bosses = []
    seen_nid = {}

    def new_boss(role):
        return {"role": role, "bnpcNameId": None, "tcName": None, "identity": {}, "placement": {}, "hp": None, "adds": [], "mechanics": [], "mechanicsTiming": None, "components": [], "stateBuilderCalls": [], "drops": []}

    def set_name(b, nid, tier, ref):
        b["bnpcNameId"] = nid
        b["tcName"] = bname(nid)
        src(b, tier, ref, "bnpcNameId")
        if b["tcName"]:
            src(b, "sheet", "BNpcName.Singular, text verbatim", "tcName")
        else:
            src(b, "missing", f"BNpcName row {nid} has no TC text", "tcName")

    # 1) BossMod modules (name_id = BNpcName id)
    for m in sorted(mods_by_cfc.get(cfc, []), key=lambda m: m["module_class"]):
        if "Trash" in m["module_class"]:
            continue
        nid = m["name_id"]
        if nid in seen_nid:
            b = seen_nid[nid]
            b["identity"]["bossModModules"].append(m["module_class"])
            b["_ns"].add(m["namespace"])
            continue
        b = new_boss("module")
        b["_ns"] = {m["namespace"]}
        set_name(b, nid, "evidence-pack", f"{TABLES}bossmod_all_modules.jsonl.gz (module {m['module_class']} metadata NameID, GroupType CFC GroupID {cfc}, awgil/ffxiv_bossmod {m['source_commit'][:10]}, Global, community)")
        b["identity"] = {"bossModModules": [m["module_class"]], "bossModSource": m["source_url"]}
        src(b["identity"], "evidence-pack", f"{TABLES}bossmod_all_modules.jsonl.gz", "bossModModules", "bossModSource")
        seen_nid[nid] = b
        bosses.append(b)
    # 2) Lodestone boss list (English, Global) -> NameID via English-name join
    lode = sorted(lode_by_cfc.get(cfc, []), key=lambda r: int(r["boss_section_index"]))
    lnames = []
    for r in lode:
        if norm(r["boss_name_en"]) not in {norm(x) for x in lnames}:
            lnames.append(r["boss_name_en"])
    zone_en = collections.defaultdict(list)
    for r in zone_aku:
        if r["en"]:
            zone_en[norm(r["en"])].append(r)
    order = []
    for i, en in enumerate(lnames):
        n = norm(en)
        match = [b for b in bosses if b["bnpcNameId"] in en_nids.get(n, ())]
        how = "bossmod module nameId English name (Aku Singular_en) equals the Lodestone name"
        if not match:
            # module class label: D043SerCharibert -> 'ser charibert'
            for b in bosses:
                if b["role"] == "module" and "lodestoneEnglish" not in b["identity"]:
                    for mc in b["identity"]["bossModModules"]:
                        lab = norm(re.sub(r"([a-z])([A-Z])", r"\1 \2", re.sub(r"^[A-Z]+\d+", "", mc)))
                        if lab and (lab == n or norm2(lab) == norm2(en) or (len(norm2(en).split()) >= 2 and (" " + norm2(lab)).endswith(" " + norm2(en)))):
                            match = [b]; how = "BossMod module class label equals (after roman-numeral/zero-pad normalisation) or ends with the Lodestone name (inferred; Aku has no English name for this NameID)"
                            break
                if match:
                    break
        if not match:
            cand = sorted(zone_en.get(n, []), key=lambda r: -r["rows"])
            if cand:
                nid = cand[0]["nid"]
                b = new_boss("lodestone-listed")
                set_name(b, nid, "inferred", f"Lodestone English boss name '{en}' equals the Aku Singular_en of BNpcName {nid} observed in this territory (AkuTrack, {cand[0]['rows']} rows); join by name, not an id source")
                bosses.append(b); seen_nid[nid] = b
                match = [b]; how = "Aku zone-name join"
            elif len(en_nids.get(n, ())) == 1:
                nid = next(iter(en_nids[n]))
                b = new_boss("lodestone-listed")
                set_name(b, nid, "inferred", f"Lodestone English boss name '{en}' equals the Singular_en of BNpcName {nid} seen elsewhere in the Aku catalogue (not observed in this territory); weak join")
                bosses.append(b); seen_nid[nid] = b
                match = [b]; how = "Aku global-name join (unique)"
            else:
                b = new_boss("lodestone-listed")
                b["bnpcNameId"] = None
                src(b, "missing", f"no BNpcName id: English '{en}' not found in Aku Singular_en for zone {terr} and not unique globally ({sorted(en_nids.get(n, ()))[:5]}); checked bossmod modules of CFC {cfc}", "bnpcNameId", "tcName")
                bosses.append(b)
                match = [b]; how = "unresolved"
                gap.append(f"boss '{en}' has no BNpcName id")
        b = match[0]
        b["identity"].setdefault("lodestoneEnglish", en)
        b["identity"]["lodestoneOrder"] = i
        b["identity"]["lodestoneJoin"] = how
        b["identity"]["lodestoneUrl"] = next((r["boss_lodestone_url"] for r in lode if norm(r["boss_name_en"]) == n), None)
        src(b["identity"], "evidence-pack", f"{TABLES}stats_lodestone_duty_boss_references_global.jsonl.gz (Global Lodestone, English names, not TW)", "lodestoneEnglish", "lodestoneOrder", "lodestoneUrl")
        src(b["identity"], "inferred", "English-name equality join: " + how, "lodestoneJoin")
        order.append(b)
    # 3) InstanceContent final boss
    if final_nid and final_nid not in seen_nid and nid_en.get(final_nid) and any(norm(b["identity"].get("lodestoneEnglish")) == norm(nid_en[final_nid]) for b in bosses):
        tgt = next(b for b in bosses if norm(b["identity"].get("lodestoneEnglish")) == norm(nid_en[final_nid]))
        tgt["identity"]["alternateNameIds"] = [{"bnpcNameId": final_nid, "tcName": bname(final_nid), "basis": "InstanceContent.BNpcBaseBoss; same English name in Aku as the Lodestone boss"}]
        src(tgt["identity"], "inferred", "InstanceContent.BNpcBaseBoss id differs from the BossMod NameID but carries the same English name; read as the same boss under another BNpcName row", "alternateNameIds")
        tgt["role"] = "final"
        final_nid = None
    if final_nid:
        fb = seen_nid.get(final_nid)
        if not fb:
            fb = new_boss("final")
            set_name(fb, final_nid, "inferred", "InstanceContent.BNpcBaseBoss (inferred column holding a BNpcName id)")
            bosses.append(fb); seen_nid[final_nid] = fb
        fb["identity"]["instanceContentFinalBoss"] = True
        src(fb["identity"], "inferred", "InstanceContent.BNpcBaseBoss equals this BNpcName id", "instanceContentFinalBoss")
        fb["role"] = "final"
    # 4) deep lane-duty file bosses (names already verified there against the sheet)
    deep_note = None
    if cfc in DEEP:
        dp = ROOT / f"work/lane-duty/changed/data/original-client/duties/cfc-{cfc}.json"
        for ob in json.load(open(dp, encoding="utf8"))["bosses"]:
            n_ = ob.get("bnpcNameId")
            if n_ and n_ not in seen_nid:
                nb = new_boss("deep-" + str(ob.get("role")))
                set_name(nb, n_, "evidence-pack", f"work/lane-duty/changed/data/original-client/duties/cfc-{cfc}.json bosses[] role {ob.get('role')} (earlier lane: encounter/legacy placement; tier there: candidate)")
                bosses.append(nb); seen_nid[n_] = nb
            elif n_:
                seen_nid[n_]["identity"]["deepFileRole"] = ob.get("role")
                src(seen_nid[n_]["identity"], "evidence-pack", f"work/lane-duty/changed/data/original-client/duties/cfc-{cfc}.json", "deepFileRole")
        deep_note = "boss list includes the earlier lane-duty file"
    # ordering: lodestone order first, others after
    ordered = []
    for b_ in order + bosses:
        if not any(b_ is o for o in ordered):
            ordered.append(b_)
    # per-boss details
    for idx, b in enumerate(ordered):
        b["order"] = idx + 1
        src(b, "inferred", "order = Lodestone list order, then module order; not a verified encounter order", "order")
        nid = b["bnpcNameId"]
        # placement (separate from model): Aku + Sapphire
        pl = {}
        if nid:
            rows = [r for r in zone_aku if r["nid"] == nid]
            pl["akuObservations"] = [{"bnpcBase": r["base"], "rows": r["rows"], "centroid": r["centroid"], "hitRadius": r["hit_radius"]} for r in rows]
            sp = collections.Counter((r["bnpc_base_id"], r["group_name"]) for r in sap_by_terr.get(terr, []) if r["bnpc_name_id"] == nid)
            pl["legacyLayout"] = [{"bnpcBase": k[0], "group": k[1], "count": v} for k, v in sp.items()]
            pl["bossModBaseCandidates"] = []
            if pl["akuObservations"]:
                src(pl, "evidence-pack", "AkuTrack BattleNpc observations of this territory (zone_id) and nid; Global-collected, not TW verified", "akuObservations")
            else:
                src(pl, "missing", f"AkuTrack BattleNpc rows zone_id={terr} nid={nid}: none", "akuObservations")
            if pl["legacyLayout"]:
                src(pl, "evidence-pack", f"{TABLES}sapphire_legacy_layouts.jsonl.gz (Sapphire 3.3 export, legacy candidate)", "legacyLayout")
            else:
                src(pl, "missing", f"sapphire_legacy_layouts rows territory {terr} nid {nid}: none", "legacyLayout")
        else:
            pl["akuObservations"] = []; pl["legacyLayout"] = []
            src(pl, "missing", "no BNpcName id, so no placement join", "akuObservations", "legacyLayout")
        b["placement"] = pl
        b["placementNote"] = "placement evidence is kept apart from BNpcBase/ModelChara; a shared model or name proves nothing about placement"
        # mechanics from bossmod
        links, mech, state, enums = [], [], [], []
        for ns in sorted(b.get("_ns", ())):
            links += by_ns["bossmod_all_actor_action_links"].get(ns, [])
            mech += by_ns["bossmod_all_mechanic_evidence"].get(ns, [])
            state += by_ns["bossmod_all_state_evidence"].get(ns, [])
            enums += by_ns["bossmod_all_enum_ids"].get(ns, [])
        com = {(e["symbol"]): e.get("source_comment") for e in enums if e["enum_name"] == "AID"}
        seenk = set()
        for l in links:
            k = (l["action_id"], l["caster_symbol"])
            if k in seenk:
                continue
            seenk.add(k)
            a = act(l["action_id"])
            b["mechanics"].append({"bossModSymbol": l["source_action_symbol"], "caster": l["caster_symbol"], "casterOid": l["caster_oid_candidate"], "target": l["observed_target_category"],
                                   "bossModComment": com.get(l["source_action_symbol"]), "action": a, "timing": None, "url": l["source_url"]})
        has_mod = bool(b.get("_ns"))
        no_mod = f"no BossMod module for this boss (CFC {cfc} modules: {[m['module_class'] for m in mods_by_cfc.get(cfc, [])]}); checked bossmod_all_modules/actor_action_links/mechanic_evidence/state_evidence/enum_ids; TC Action sheet has no boss link"
        src(b, "evidence-pack" if b["mechanics"] else "missing", f"{TABLES}bossmod_all_actor_action_links.jsonl.gz (BossMod, Global, community; caster/target/shape comment only)" if b["mechanics"] else no_mod, "mechanics")
        b["mechanicsTimingNote"] = "no timing, phase order, targeting weight or enrage in BossMod; recast/cast in action rows are the TC Action sheet values"
        src(b, "missing", f"{TABLES}bossmod_all_state_evidence.jsonl.gz carries no numeric delays for this module (only ActivateOnEnter/TrivialPhase/DeathPhase/ComponentCondition); cactbot timeline: see duty-level 'timeline'", "mechanicsTiming")
        b["components"] = [{"component": r.get("component_class"), "base": r.get("component_base_expression"), "line": r["source_line"], "url": r["source_url"]} for r in mech if r.get("component_class")]
        src(b, "evidence-pack" if b["components"] else "missing", f"{TABLES}bossmod_all_mechanic_evidence.jsonl.gz" if b["components"] else no_mod, "components")
        b["stateBuilderCalls"] = sorted({s["state_builder_call"] for s in state})
        src(b, "evidence-pack" if b["stateBuilderCalls"] else "missing", f"{TABLES}bossmod_all_state_evidence.jsonl.gz" if b["stateBuilderCalls"] else no_mod, "stateBuilderCalls")
        # adds from OID enum (non-Boss, non-EObj symbols)
        adds = []
        for e in enums:
            if e["enum_name"] != "OID" or e["symbol"] == "Boss" or (e["numeric_value"] or 0) >= 2000000 or "Helper" in e["symbol"] or e["symbol"].startswith("Dummy"):
                continue
            cm = e.get("source_comment") or ""
            mm = re.search(r"NameID\s*(\d+)", cm)
            a = {"symbol": e["symbol"], "bnpcBaseCandidate": e["numeric_value"], "comment": cm or None, "bnpcNameId": None, "tcName": None}
            if mm:
                a["bnpcNameId"] = int(mm.group(1)); a["tcName"] = bname(a["bnpcNameId"])
                src(a, "evidence-pack", "BossMod OID comment 'NameID n'", "bnpcNameId")
                src(a, "sheet", "BNpcName.Singular", "tcName")
            else:
                j = [r for r in zone_aku if r["base"] == e["numeric_value"] and r["base"] not in (434, 9020)]
                if j:
                    j.sort(key=lambda r: -r["rows"])
                    a["bnpcNameId"] = j[0]["nid"]; a["tcName"] = bname(a["bnpcNameId"])
                    src(a, "inferred", f"BossMod OID {e['numeric_value']} equals BNpcBase of AkuTrack rows in zone {terr} ({j[0]['rows']} rows); OID=BNpcBase for ARR/HW modules is not verified for TW", "bnpcNameId")
                    if a["tcName"]:
                        src(a, "sheet", "BNpcName.Singular", "tcName")
                else:
                    src(a, "missing", f"OID comment has no NameID; AkuTrack zone {terr} has no BNpcBase {e['numeric_value']}", "bnpcNameId", "tcName")
            src(a, "evidence-pack", e["source_url"], "symbol", "bnpcBaseCandidate")
            adds.append(a)
        b["adds"] = adds
        src(b, "evidence-pack" if adds else "missing", f"{TABLES}bossmod_all_enum_ids.jsonl.gz (OID rows of the module; add counts and spawn times are not in any source)" if adds else (no_mod if not has_mod else f"BossMod module has no non-Boss OID rows (checked bossmod_all_enum_ids)"), "adds")
        if not b["mechanics"]:
            gap.append(f"no mechanic source for boss {b['tcName'] or b['identity'].get('lodestoneEnglish')}")
        # HP
        hp = None
        if nid and sess:
            inc = live_inc.get((terr, nid), [])
            byb = collections.defaultdict(set)
            for r in inc:
                for v in r.get("max_hp_values", []):
                    byb[r["npc_base_id"]].add(v)
            if byb:
                known = {x["bnpcBase"] for x in pl.get("akuObservations", [])} | {m_["casterOid"] for m_ in b["mechanics"] if m_["caster"] == "Boss"}
                pick = [bb for bb in byb if bb in known]
                if pick:
                    sel = max(max(byb[bb]) for bb in pick); rule = "base matches the AkuTrack placement base or the BossMod Boss OID"
                else:
                    sel = max(max(v) for v in byb.values()); rule = "no base match; largest value taken (INFERRED)"
                hp = {"maxHp": sel, "selectionRule": rule, "byBnpcBase": {str(k): sorted(v) for k, v in byb.items()}, "level": inc[0].get("level"),
                      "context": f"Global ACT log 2024-07-09 (sessions {live_sessions_all[terr]}, {sess['territory_name_log']}); Global 7.0-era values, level sync/patch may differ from TW 7.3; not TW verified; max over all incarnations in those sessions"}
        if hp:
            b["hp"] = hp
            src(b, "evidence-pack", "work/world-evidence-pack/v5-runtime/live_logs/normalized/npc_observation_incarnations.jsonl.gz", "hp")
        else:
            src(b, "missing", f"stats_monster_hp_context_groups/observations territory {terr}: 0 rows; live_logs zone_sessions: {'1 session but no row for this nid' if sess else 'no session for this territory'}; InstanceContent has no HP column", "hp")
        # drops
        del b["drops"]
        # tag the unresolved fields
        if not nid:
            src(b, "missing", "see identity", "placement")
        b.pop("_ns", None)
    doc["bosses"] = ordered
    secs = len({r["boss_section_index"] for r in lode})
    doc["bossCountBasis"] = {"lodestoneSections": secs, "lodestoneDistinctNames": len(lnames), "bossModBossModules": len([m for m in mods_by_cfc.get(cfc, []) if "Trash" not in m["module_class"]]),
                             "instanceContentFinalBossId": final_nid, "listedTotal": len(ordered), "deepFile": deep_note,
                             "note": "total = union of BossMod modules (non-trash), Lodestone distinct boss names, InstanceContent final boss and (for 5 duties) the deep file; Lodestone lists can include adds, and duplicate section names collapse (sections > distinct names means a boss may be missing here)"}
    src(doc["bossCountBasis"], "evidence-pack", f"{TABLES}stats_lodestone_duty_boss_references_global.jsonl.gz, bossmod_all_modules.jsonl.gz; InstanceContent sheet (inferred column)", "lodestoneSections", "lodestoneDistinctNames", "bossModBossModules")
    src(doc["bossCountBasis"], "inferred", "union rule stated in note", "listedTotal", "note")
    if secs > len(lnames):
        gap.append(f"Lodestone lists {secs} boss sections but {len(lnames)} distinct names: a same-named boss may be missing from the list")
    # ---- boss rewards (duty level)
    rw = []
    for r in rewards_by_cfc.get(cfc, []):
        rw.append({"context": r["reward_context"], "fightIndex": r["fight_index"], "itemId": r["item_id"], "itemNameTw": r["item_name_tw"], "bossNamesEn": r["boss_names_en"], "probability": r["probability"]})
    doc["bossRewards"] = {"rows": rw[:80], "rowCount": len(rw), "note": "boss/fight-level reward rows from Garland (Global); item_name_tw is the TC item name if the id exists in TW; quantity/probability mostly absent"}
    if rw:
        src(doc["bossRewards"], "evidence-pack", f"{TABLES}stats_duty_chest_boss_reward_details_community.jsonl.gz (Garland Tools duty data, Global, community)", "rows", "rowCount")
    else:
        src(doc["bossRewards"], "missing", "stats_duty_chest_boss_reward_details_community: no non-map-chest rows for this CFC", "rows", "rowCount")
    # ---- timeline (cactbot, territory level)
    tl = {"entries": [], "triggers": []}
    sets = ts_by_terr.get(terr, [])
    tl["triggerSets"] = [{"id": s["trigger_set_id"], "name": s["source_trigger_set_name"], "path": s["source_path"], "timelineFiles": s["timeline_source_paths"]} for s in sets]
    cov = cov_by_terr.get(terr)
    tl["dutyIdCheck"] = {"coverageDutyRecords": [r["duty_id"] for r in (cov or {}).get("tw_duty_records", [])], "matchesThisCfc": bool(cov and cfc in [r["duty_id"] for r in cov["tw_duty_records"]]), "note": "cactbot is joined by TerritoryType; the same territory can hold several duty ids (e.g. Normal/Hard) so a match on the duty id is a necessary check"}
    ents = []
    for s in sets:
        ents += tl_by_set.get(s["trigger_set_id"], [])
    ents.sort(key=lambda e: (e["source_path"], e["source_line"]))
    for e in ents:
        tl["entries"].append({"t": e["timeline_clock_seconds"], "label": e["label"], "kind": e["entry_kind"], "actionIds": e["action_ids_literal"],
                              "actionTcNames": [act(a).get("tcName") for a in e["action_ids_literal"]], "jump": e["jump_target_label"], "line": e["source_line"], "path": e["source_path"], "absoluteCombatClock": e["clock_is_absolute_combat_time"]})
    for s in sets:
        for t in trg_by_set.get(s["trigger_set_id"], []):
            tl["triggers"].append({"id": t["source_trigger_id"], "event": t["event_type"], "actionIds": t["action_ids_literal"], "actionTcNames": [act(a).get("tcName") for a in t["action_ids_literal"]], "line": t["source_line"], "path": t["source_path"]})
    tl["entryCount"] = len(tl["entries"]); tl["triggerCount"] = len(tl["triggers"])
    # blocks: cactbot timeline files concatenate one block per boss; a block ends where the clock resets (or jumps by 1000s)
    blocks, cur, prev = [], [], None
    for e in tl["entries"]:
        t = e["t"]
        if prev is not None and (t < prev - 0.001 or (t // 1000) != (prev // 1000)):
            blocks.append(cur); cur = []
        cur.append(e); prev = t
    if cur:
        blocks.append(cur)
    tl["blocks"] = [{"index": i, "entries": len(b_), "firstLine": b_[0]["line"], "lastLine": b_[-1]["line"], "spanSec": round(b_[-1]["t"] % 1000 - b_[0]["t"] % 1000, 1)} for i, b_ in enumerate(blocks)]
    if tl["entryCount"]:
        src(tl, "inferred", "block split rule: clock reset or a jump of 1000 s in the cactbot timeline file", "blocks")
    if tl["entryCount"] or tl["triggerCount"]:
        src(tl, "evidence-pack", f"{TABLES}cactbot_timeline_entries.jsonl.gz and cactbot_triggers.jsonl.gz (cactbot raidboss data, Global, community, overlay observation not a server scheduler; TW unverified)", "entries", "triggers", "entryCount", "triggerCount", "triggerSets")
    else:
        src(tl, "missing", f"cactbot_trigger_sets/timeline_entries/triggers for territory {terr}: none; bossmod state evidence has no delays; live_logs: " + ("1 session (HP/actions only)" if sess else "no session"), "entries", "triggers")
    src(tl, "inferred", "territory-level join; attribution of entries to one boss is not established unless the duty has a single boss", "dutyIdCheck")
    doc["timeline"] = tl
    # attribution of blocks to bosses
    if tl["entryCount"]:
        if not tl["dutyIdCheck"]["matchesThisCfc"]:
            for b in ordered:
                b["timeline"] = None
                src(b, "missing", "cactbot territory join does not list this duty id; no attribution", "timeline")
            gap.append("cactbot timeline territory does not list this duty id")
        elif len(ordered) == 1:
            ordered[0]["timeline"] = {"blocks": list(range(len(blocks))), "entries": tl["entryCount"], "basis": "single boss in the duty; territory-level cactbot timeline"}
            src(ordered[0], "inferred", "single-boss duty, cactbot timeline joined by territory and duty id", "timeline")
        else:
            bl_ids = [{a for e in blk for a in e["actionIds"]} | {a for t_ in tl["triggers"] for a in t_["actionIds"] if False} for blk in blocks]
            got = collections.defaultdict(list)
            for bi, ids in enumerate(bl_ids):
                best, bo = 0, None
                for b in ordered:
                    ov = len(ids & {m_["action"]["actionId"] for m_ in b["mechanics"]})
                    if ov > best:
                        best, bo = ov, b
                if bo is not None:
                    got[id(bo)].append((bi, best))
            for b in ordered:
                if got.get(id(b)):
                    b["timeline"] = {"blocks": [x[0] for x in got[id(b)]], "entries": sum(len(blocks[x[0]]) for x in got[id(b)]), "actionIdOverlap": [x[1] for x in got[id(b)]], "basis": "block's literal action ids intersect the boss's BossMod action ids (both Global community sources; block membership of the file is by clock reset)"}
                    src(b, "inferred", "cactbot block <-> BossMod action id overlap (max overlap wins)", "timeline")
                else:
                    b["timeline"] = None
                    src(b, "missing", f"no cactbot block shares an action id with this boss ({len(blocks)} blocks, {sum(1 for x in bl_ids if x)} with literal ids); no attribution by order", "timeline")
            if any(b["timeline"] is None for b in ordered):
                gap.append("cactbot timeline not attributable to every listed boss (action-id overlap rule)")
    else:
        for b in ordered:
            b["timeline"] = None
            src(b, "missing", f"no cactbot timeline for territory {terr}; BossMod has no delays", "timeline")
    # ---- live log action intervals (only territories with a zone session)
    live_iv = None
    if sess:
        iv = [r for r in X.get("live_npc_repeated_action_intervals", []) if r["territory_id"] == terr]
        agg = collections.defaultdict(list)
        for r in iv:
            agg[(r["npc_name_id"], r["action_id"], r["action_name_tw"])].append(r["delta_seconds"])
        live_iv = [{"npcNameId": k[0], "actionId": k[1], "actionNameTw": k[2], "n": len(v), "minSec": min(v), "medianSec": sorted(v)[len(v) // 2], "maxSec": max(v)} for k, v in sorted(agg.items(), key=lambda kv: -len(kv[1]))]
    doc["liveLog"] = {"session": sess, "castIntervals": live_iv}
    if sess:
        src(doc["liveLog"], "evidence-pack", f"work/world-evidence-pack/v5-runtime/live_logs/normalized (ACT log act_20240709_global sessions {live_sessions_all[terr]}; Global; intervals are not cooldowns)", "session", "castIntervals")
    else:
        src(doc["liveLog"], "missing", "live_logs zone_sessions: no session for this territory", "session", "castIntervals")
    # ---- boss aggro distance
    ag = [r for r in X["boss_aggro"] if r["territory_id"] == terr]
    doc["aggroDistances"] = {"rows": [{"nameId": r["bnpc_name_id"], "tcName": r["name_tw"], "yalms": r["aggro_distance_yalms_raw"]} for r in ag]}
    src(doc["aggroDistances"], "evidence-pack" if ag else "missing", f"{TABLES}boss_aggro_distances.jsonl.gz" if ag else f"boss_aggro_distances: no rows for territory {terr}", "rows")
    # ---- monster list of the territory (placement evidence; not deep)
    names = collections.Counter()
    for r in zone_aku:
        names[(r["nid"], r["base"])] += r["rows"]
    doc["territoryMonsterNamesObserved"] = {"rows": [{"bnpcNameId": k[0], "tcName": bname(k[0]), "bnpcBase": k[1], "observationRows": v} for k, v in sorted(names.items(), key=lambda kv: -kv[1])[:60]]}
    src(doc["territoryMonsterNamesObserved"], "evidence-pack", "AkuTrack BattleNpc observations of the territory (names from BNpcName sheet; placement only; includes hunt/ambient names)", "rows")
    # gaps
    for b in ordered:
        if b["hp"] is None:
            gap.append(f"HP missing for boss {b['tcName'] or b['identity'].get('lodestoneEnglish')}")
    if not doc["timeline"]["entryCount"]:
        gap.append("no timeline source (no cactbot timeline, BossMod has no delays)")
    doc["gaps"] = gap
    return doc


# ------------------------------------------------------------------ main
if __name__ == "__main__":
    idx = []
    for cfc in NEW:
        doc = build(cfc)
        (OUT / f"cfc-{cfc}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf8")
        bs = doc["bosses"]
        idx.append({"cfc": cfc, "tcName": doc["duty"]["tcName"], "file": f"cfc-{cfc}.json", "expansion": doc["duty"]["expansion"], "bosses": len(bs),
                    "bossesResolved": sum(1 for b in bs if b["bnpcNameId"] and b["tcName"]), "timelineEntries": doc["timeline"]["entryCount"], "gaps": len(doc["gaps"])})
        print(cfc, doc["duty"]["tcName"], len(bs), idx[-1]["bossesResolved"], doc["timeline"]["entryCount"])
    (OUT / "index.json").write_text(json.dumps({"schemaVersion": 2, "tool": GEN, "duties": idx}, ensure_ascii=False, indent=1), encoding="utf8")
