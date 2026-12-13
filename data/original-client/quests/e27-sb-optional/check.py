"""E27 lane c5-sb-optional checker (Stormblood named non-main quests, Codex optional list as CLUE). Read-only; writes nothing.

Usage (venv python -I -B -X utf8):
  check.py [--root REPO] [--lane DIR] [--sheets]
    --root    repo root (default: three folders above this file)
    --lane    folder holding register.json / inventory.json (default: this file's folder)
    --sheets  also re-read the installed TC sheets (Quest, ENpcResident, EObjName, TerritoryType, PlaceName, QuestBattle, Level, ParamGrow)
Exit 0 = no problem, 1 = problems (printed), 2 = input missing.

Checks:
  - scope: every id is a named Expansion-2 record in data/story whose genre is not 紅蓮解放者 / 解放戰爭戰後 (those belong to x-sb-1..4);
    ids unique; codexJobGroupLeftOut disjoint from ids
  - served sets equal the repo now (npcs/<T>.json files; ClientQuests.FrontServedCapabilities == event_flow.SUPPORTED_CAPABILITIES)
  - every quest is in notRegistered with >= 1 blocker, or in quests[] with none; every territory blocker names an unserved territory; every
    quest touching an unserved territory carries that blocker; unserved capability blockers match the served set; the quest-exp-table
    blocker is present iff the level is above data/original-client/quests/quest-exp.json
  - tags are recomputed from the inventory (delivery iff a deliver-item step, instance/emote/system unlock iff the reward features)
  - registered quests must have a definition file and touch served territories/capabilities only (none in this lane at generation time)
  - draft definition files (notRegistered[].definitionFile) exist, are registered:false, use served capabilities only, have no untyped or
    kill step and a mappedForPlay scene map; with --sheets their Level rows place each ENpc where the file says
  - names: inventory names equal data/story records (and the TC sheets with --sheets)
  - quest-exp-61-70.json: 10 rows, strictly increasing expToNext; with --sheets equal to ParamGrow raw columns 0/3/7 and the installed
    quest-exp.json equals the same columns at levels 1..60
  - no overlap with playable.json, definitions-e25c/e25d or another lane's register.json quests[]; nothing under src/ or
    work/original-client-run names the folder
"""
import json, sys, re, glob, math
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'work/codex/takeover3/sb-audit'))
from sb_profile import STATIC, OPT_IN, defaults, exd_path


HERE = Path(__file__).resolve().parent
FOLDER = "e27-sb-optional"
MAIN_GENRES = {"紅蓮解放者", "解放戰爭戰後"}
TAGS = {"raid-alliance-chain", "instance-unlock", "emote-unlock", "system-unlock", "beast-tribe", "custom-delivery-unlock", "custom-delivery-quest", "repeatable", "hand-over-step", "crafter-gatherer-category", "side-quest"}


def jl(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


from functools import lru_cache
@lru_cache(maxsize=1)
def derive_universe(root):
    """Every named Expansion-2 quest record in data/story whose genre is not the main-scenario genres (6/7)."""
    story = {}
    for f in glob.glob(str(root / "data/story/quests/quests/*.json")):
        d = jl(f)
        if d["expansion"]["id"] == 2 and d["journal"]["genre"] not in MAIN_GENRES and d.get("name"):
            story[d["id"]] = d
    return story


def served_now(root):
    terr = sorted(int(Path(f).stem) for f in glob.glob(str(root / "data/original-client/npcs/*.json")) if Path(f).stem.isdigit())
    cs = open(root / "src/Reimagined.Runs/ClientQuests.cs", encoding="utf-8").read()
    rc = set(re.findall(r'"([a-z-]+)"', re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}", cs).group(1)))
    ef = open(root / "work/original-client-run/event_flow.py", encoding="utf-8").read()
    fc = set(re.findall(r"'([a-z-]+)'", re.search(r"^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", ef, re.M).group(1)))
    return sorted(defaults(root)), sorted(rc), sorted(fc)


def check(root, lane, sheets=False):
    probs = []
    P = probs.append
    reg = jl(lane / "register.json")
    inv = jl(lane / "inventory.json")
    story = derive_universe(root)
    sc = reg["scope"]
    ids = sc["ids"]
    if sc["total"] != len(ids) or len(set(ids)) != len(ids):
        P("scope.total %s != len(ids) %d or duplicate ids" % (sc["total"], len(ids)))
    if [i for i in ids if i not in story]:
        P("scope ids not named Expansion-2 non-main records in data/story: %s" % [i for i in ids if i not in story][:10])
    if set(ids) & set(sc["codexJobGroupLeftOut"]):
        P("scope ids overlap codexJobGroupLeftOut")
    order = ids
    terr, rc, fc = served_now(root)
    if any(reg.get(k) is not False for k in ('enabled', 'live', 'registered')) or reg.get('quests') != []:
        P("registration must remain off")
    if rc != fc:
        P("served capability lists differ: rules %s front %s" % (rc, fc))
    if reg["served"]["territories"] != terr:
        P("served.territories %s != npcs/<T>.json now %s" % (reg["served"]["territories"], terr))
    if reg["served"]["capabilities"] != rc:
        P("served.capabilities %s != FrontServedCapabilities %s" % (reg["served"]["capabilities"], rc))
    SYS_KINDS = set(reg["systemsChecked"])
    sys_absent = set()
    scan = glob.glob(str(root / "src/**/*.cs"), recursive=True) + glob.glob(str(root / "work/original-client-run/*.py"))
    scan = [f for f in scan if "/obj/" not in f.replace("\\", "/") and "/bin/" not in f.replace("\\", "/")]
    texts = {f: open(f, encoding="utf-8", errors="replace").read() for f in scan}
    for k, v in reg["systemsChecked"].items():
        files = sorted(str(Path(f).relative_to(root)).replace("\\", "/") for f, t in texts.items() if re.search(v["pattern"], t))
        if files != v["files"]:
            P("system %s handler files %s != recorded %s (re-evaluate its blockers)" % (k, files, v["files"]))
        if not files or v.get("status", "").startswith("OPEN:"):
            sys_absent.add(k)
    QEXP_LEVELS = len(jl(root / "data/original-client/quests/quest-exp.json")["scaledQuestXp"])
    served_t = set(terr)
    served_c = set(rc) - OPT_IN
    unserved_rows = {x["territoryId"]: x for x in reg["unservedTerritories"]}
    for t, x in unserved_rows.items():
        if t in served_t:
            P("territory %d listed unserved but npcs/%d.json exists" % (t, t))
        if x.get("served"):
            P("territory %d row says served in the unserved list" % t)
    invq = {q["questId"]: q for q in inv["quests"]}
    regq = {q["questId"]: q for q in reg["quests"]}
    nr = {q["questId"]: q for q in reg["notRegistered"]}
    if set(invq) != set(order):
        P("inventory ids differ from scope.ids")
    if set(regq) & set(nr):
        P("quests both registered and not registered: %s" % sorted(set(regq) & set(nr)))
    if set(regq) | set(nr) != set(order):
        P("register does not cover every scope quest exactly: missing %s" % sorted(set(order) - set(regq) - set(nr)))
    for qid, q in invq.items():
        s = story[qid]
        if q["name"] != s["name"]:
            P("%d name %r != data/story %r" % (qid, q["name"], s["name"]))
        if q["level"] != s["requirements"]["classJobLevel"]:
            P("%d level %s != data/story %s" % (qid, q["level"], s["requirements"]["classJobLevel"]))
        if sorted(q["previous"]) != sorted(p["id"] for p in s["requirements"]["previousQuests"]):
            P("%d previous differ from data/story" % qid)
        ts = {int(t) for t in q["territories"]}
        un = sorted(t for t in ts if t not in served_t)
        if un != q["unservedTerritories"]:
            P("%d unservedTerritories %s != recomputed %s" % (qid, q["unservedTerritories"], un))
        for t in un:
            if t not in unserved_rows:
                P("%d territory %d missing from unservedTerritories list" % (qid, t))
        ucap = sorted(set(q["capabilities"]) - served_c)
        if ucap != q["unservedCapabilities"]:
            P("%d unservedCapabilities %s != recomputed %s" % (qid, q["unservedCapabilities"], ucap))
        if q["genreId"] in (6, 7):
            P("%d is a main-scenario genre (belongs to x-sb-1..4)" % qid)
        for tg in q["tags"]:
            if tg not in TAGS:
                P("%d unknown tag %s" % (qid, tg))
        isdel = any(st["type"] == "deliver-item" or "deliver-item" in (st["alsoTypes"] or []) for st in q["steps"])
        if ("hand-over-step" in q["tags"]) != isdel:
            P("%d tag hand-over-step disagrees with the steps" % qid)
        if ("beast-tribe" in q["tags"]) != bool(q["beastTribe"]) or ("repeatable" in q["tags"]) != bool(q["isRepeatable"]):
            P("%d tags beast-tribe/repeatable disagree with the inventory fields" % qid)
        if ("custom-delivery-quest" in q["tags"]) and not q["satisfactionNpc"]:
            P("%d tag custom-delivery-quest without satisfactionNpc" % qid)
        for sn in q["systemNeeds"]:
            if sn["system"] not in SYS_KINDS:
                P("%d unknown system need %s" % (qid, sn["system"]))
        if qid in nr:
            want = sorted({sn["system"] for sn in q["systemNeeds"] if sn["system"] in sys_absent})
            have = sorted({x["system"] for x in nr[qid]["blockers"] if x["kind"] == "system"})
            if want != have:
                P("%d system blockers %s != needs of absent systems %s" % (qid, have, want))
            ends_ok = all(e and e.get("id") and 1000000 <= e["id"] < 2000000 and e.get("territoryId") for e in (q["issuer"], q["receiver"]))
            kinds = {x["kind"] for x in nr[qid]["blockers"]}
            if ends_ok == (("no-npc-issuer" in kinds) or ("non-npc-receiver" in kinds)):
                P("%d NPC end blockers disagree with issuer/receiver" % qid)
            complete = q["stepListComplete"] and any(st["seq"] == 255 for st in q["steps"])
            if complete == ("incomplete-steps" in kinds):
                P("%d incomplete-steps blocker disagrees with stepListComplete / step 255" % qid)
        rf = q["rewardFeatures"]
        has_inst = bool(rf.get("instanceContentUnlock")) or any(u.get("kind") == "instance" for u in rf.get("unlocks") or [])
        if ("instance-unlock" in q["tags"]) != has_inst:
            P("%d tag instance-unlock disagrees with the reward features" % qid)
        if ("emote-unlock" in q["tags"]) != bool(rf.get("emote")):
            P("%d tag emote-unlock disagrees with the reward features" % qid)
        if qid in nr and nr[qid]["tags"] != q["tags"]:
            P("%d register tags differ from the inventory" % qid)
        if (q["level"] > QEXP_LEVELS) != any(x["kind"] == "quest-exp-table" for x in (nr[qid]["blockers"] if qid in nr else [])):
            P("%d quest-exp-table blocker disagrees with Lv%d vs quest-exp.json levels 1..%d" % (qid, q["level"], QEXP_LEVELS))
        if qid in nr:
            b = nr[qid]["blockers"]
            if not b:
                P("%d not registered without a blocker" % qid)
            if sorted({x["kind"] for x in b}) != nr[qid]["blockerKinds"]:
                P("%d blockerKinds do not match blockers" % qid)
            bt = sorted(x["territoryId"] for x in b if x["kind"] == "territory")
            if bt != un:
                P("%d territory blockers %s != unserved territories %s" % (qid, bt, un))
            bc = sorted(x["detail"] for x in b if x["kind"] == "capability")
            if bc != ucap:
                P("%d capability blockers %s != unserved capabilities %s" % (qid, bc, ucap))
            for x in b:
                if x["kind"] == "untyped-step" and not any(st["seq"] == x["seq"] and st["type"] == "unknown" for st in q["steps"]):
                    P("%d untyped-step blocker seq %s has no unknown step" % (qid, x.get("seq")))
        if qid in regq:
            if un or ucap:
                P("%d registered but touches unserved territories %s / capabilities %s" % (qid, un, ucap))
            if not (lane / ("%d.json" % qid)).exists():
                P("%d registered without a definition file" % qid)
            if any(st["type"] == "unknown" for st in q["steps"]):
                P("%d registered with an untyped step" % qid)
        if qid in nr and nr[qid].get("definitionFile"):
            df = lane / nr[qid]["definitionFile"]
            sm = lane / nr[qid]["sceneMapFile"]
            if not df.exists() or not sm.exists():
                P("%d draft definition or scene map file missing" % qid)
            else:
                d = jl(df)
                if d["questId"] != qid or d["name"] != q["name"] or d["level"] != q["level"]:
                    P("%d draft id/name/level differ from the inventory" % qid)
                if (d.get("e27") or {}).get("registered") is not False:
                    P("%d draft must carry e27.registered false" % qid)
                if set(d["capabilities"]) - served_c:
                    P("%d draft has an unserved capability %s" % (qid, sorted(set(d["capabilities"]) - served_c)))
                for e in (d["issuer"], d["receiver"]):
                    if not (e.get("enpcBaseId") and 1000000 <= e["enpcBaseId"] < 2000000 and e.get("territoryId")):
                        P("%d draft issuer/receiver is not a placed ENpc" % qid)
                if not any(st["seq"] == 255 for st in d["steps"]) or not q["stepListComplete"]:
                    P("%d draft without step 255 or with stepListComplete false" % qid)
                if any(st["type"] == "unknown" or st["kills"] for st in d["steps"]):
                    P("%d draft has an untyped or kill step" % qid)
                smd = jl(sm)
                if smd["questId"] != qid or not smd["readiness"]["mappedForPlay"]:
                    P("%d draft scene map is not mappedForPlay" % qid)
        for st in q["steps"]:
            for k in st.get("kills") or []:
                if k.get("displayName") != "OPEN":
                    P("%d seq %s: kill display name must stay OPEN (BNpcBase/Level ids are not BNpcName ids)" % (qid, st["seq"]))
    for f in lane.glob("[0-9]*.json"):
        if int(f.stem) in regq:
            continue
        if not any(x.get("definitionFile") == f.name for x in reg["notRegistered"]):
            P("definition file %s is neither registered nor listed as a draft" % f.name)
    # overlap with playable.json and other lanes
    pl = jl(root / "data/original-client/quests/playable.json")
    pids = {x["questId"] for x in (pl["quests"] if isinstance(pl, dict) else pl)}
    for dn in ("definitions-e25c.json", "definitions-e25d.json"):
        dd = jl(root / "data/original-client/quests" / dn)
        pids |= {x["questId"] for x in (dd["quests"] if isinstance(dd, dict) else dd)}
    if pids & set(order):
        P("quests already in playable.json: %s" % sorted(pids & set(order)))
    for f in glob.glob(str(root / "work/e27/lanes/*/register.json")) + glob.glob(str(root / "data/original-client/quests/e27-*/register.json")):
        if Path(f).resolve().parent == lane.resolve() or FOLDER in f.replace("\\", "/"):
            continue
        try:
            o = jl(f)
        except Exception:
            continue
        other = {x.get("questId") for x in (o.get("quests") or []) if isinstance(x, dict)}
        if other & set(regq):
            P("registered quests also registered by %s: %s" % (f, sorted(other & set(regq))))
    for f in glob.glob(str(root / "src/**/*.cs"), recursive=True) + glob.glob(str(root / "work/original-client-run/*.py")):
        if FOLDER in open(f, encoding="utf-8", errors="replace").read():
            P("%s names %s (the folder must stay inert until merged)" % (f, FOLDER))
    for pr in reg["proposals"]:
        if pr["questId"] in nr and nr[pr["questId"]].get("definitionFile") or pr["questId"] in regq:
            P("proposal %d is also a draft or registered quest" % pr["questId"])
    ext = jl(lane / "quest-exp-61-70.json")
    for k in ("expToNext", "scaledQuestXp", "questExpModifier"):
        if len(ext[k]) != 10:
            P("quest-exp-61-70.json %s has %d rows, expected 10" % (k, len(ext[k])))
    if any(b <= a for a, b in zip(ext["expToNext"], ext["expToNext"][1:])):
        P("quest-exp-61-70.json expToNext is not strictly increasing")
    if sheets:
        sys.path.insert(0, str(root / "work/quest-data"))
        import common as C
        C.EXD = exd_path()
        qs = C.rd("Quest", want={"Name", "ClassJobLevel[0]", "JournalGenre", "PreviousQuest[0]", "PreviousQuest[1]", "PreviousQuest[2]", "Expansion"})
        miss = [i for i in order if i not in qs or qs[i]["Expansion"] != 2 or qs[i]["JournalGenre"] in (6, 7) or not qs[i]["Name"]]
        if miss:
            P("scope ids that are not named Expansion-2 non-main rows of the Quest sheet: %s" % miss[:10])
        en = C.rd("ENpcResident", want={"Singular"})
        eo = C.rd("EObjName", schema=False, want={"Column0"})
        tt = C.rd("TerritoryType", want={"Name", "Bg", "PlaceName"})
        pn = C.rd("PlaceName", schema=False, want={"Column0"})
        qb = C.rd("QuestBattle")
        qx = C.rd("Quest", want={"BeastTribe", "SatisfactionNpc", "IsRepeatable"})
        sat_unlock = {v["Column1"] for v in C.rd("SatisfactionNpc", schema=False).values() if v["Column1"]}
        pg = C.rd("ParamGrow", schema=False)
        qe = jl(root / "data/original-client/quests/quest-exp.json")
        for lv in range(1, 61):
            if (qe["expToNext"][lv - 1], qe["scaledQuestXp"][lv - 1], qe["questExpModifier"][lv - 1]) != (pg[lv]["Column0"], pg[lv]["Column3"], pg[lv]["Column7"]):
                P("quest-exp.json level %d is not ParamGrow Column0/3/7" % lv)
        for j, lv in enumerate(range(61, 71)):
            if (ext["expToNext"][j], ext["scaledQuestXp"][j], ext["questExpModifier"][j]) != (pg[lv]["Column0"], pg[lv]["Column3"], pg[lv]["Column7"]):
                P("quest-exp-61-70.json level %d differs from ParamGrow" % lv)
        for qid, q in invq.items():
            r = qs[qid]
            if q["sheetName"] != r["Name"] or q["name"] != r["Name"]:
                P("%d name != Quest sheet %r" % (qid, r["Name"]))
            x = qx[qid]
            if (q["beastTribe"] or {}).get("id", 0) != x["BeastTribe"] or q["satisfactionNpc"] != x["SatisfactionNpc"] or bool(x["IsRepeatable"]) != q["isRepeatable"]:
                P("%d beast tribe / satisfaction / repeatable fields differ from the Quest sheet" % qid)
            if ("custom-delivery-unlock" in q["tags"]) != (qid in sat_unlock):
                P("%d custom-delivery-unlock tag differs from the SatisfactionNpc sheet" % qid)
            if q["genreId"] != r["JournalGenre"]:
                P("%d genreId != Quest sheet" % qid)
            if q["level"] != r["ClassJobLevel[0]"]:
                P("%d level != Quest sheet" % qid)
            if sorted(q["previous"]) != sorted(p for p in (r["PreviousQuest[0]"], r["PreviousQuest[1]"], r["PreviousQuest[2]"]) if p):
                P("%d previous != Quest sheet" % qid)
            acts = [q["issuer"], q["receiver"]] + [a for st in q["steps"] for a in st["targets"]]
            for a in acts:
                if not a or not a.get("id"):
                    continue
                if a["kind"] == "ENpcResident" and (en.get(a["id"]) or {}).get("Singular") != a["name"]:
                    P("%d ENpc %s name %r != sheet %r" % (qid, a["id"], a["name"], (en.get(a["id"]) or {}).get("Singular")))
                if a["kind"] == "EObj" and (eo.get(a["id"]) or {}).get("Column0", "") != (a["name"] or ""):
                    P("%d EObj %s name %r != EObjName %r" % (qid, a["id"], a["name"], (eo.get(a["id"]) or {}).get("Column0")))
            for b in q["questBattles"]:
                if b["sheetRow"] != (b["questBattleId"] in qb):
                    P("%d QuestBattle %d sheetRow flag wrong" % (qid, b["questBattleId"]))
        lv = C.rd("Level")
        cfc = C.rd("ContentFinderCondition")
        for x in reg["notRegistered"]:
            if not x.get("definitionFile"):
                continue
            d = jl(lane / x["definitionFile"])
            refs = [d["issuer"], d["receiver"]] + [a for st in d["steps"] for a in st["targetEnpc"]]
            for a in refs:
                if not a.get("levelRow"):
                    continue
                L = lv.get(a["levelRow"])
                if not L or L["Object"] != a["enpcBaseId"] or L["Territory"] != a["territoryId"] or \
                        any(abs(u - v) > 0.01 for u, v in zip((L["X"], L["Y"], L["Z"]), a["position"])):
                    P("%d Level row %s does not place ENpc %s at territory %s %s" % (d["questId"], a["levelRow"], a["enpcBaseId"], a["territoryId"], a["position"]))
                if (en.get(a["enpcBaseId"]) or {}).get("Singular") != a["name"]:
                    P("%d draft ENpc %s name differs from the sheet" % (d["questId"], a["enpcBaseId"]))
        for qid, q in invq.items():
            for i in q["instances"]:
                c = cfc.get(i["cfcId"]) or {}
                if c.get("Name") != i["name"] or c.get("TerritoryType") != i["territoryId"] or c.get("Content") != i["instanceContentId"]:
                    P("%d CFC %s row differs (name/territory/content)" % (qid, i["cfcId"]))
        for t, x in unserved_rows.items():
            r = tt[t]
            if x["name"] != r["Name"] or x["bg"] != r["Bg"] or x["placeNameId"] != r["PlaceName"] or x["placeName"] != pn[r["PlaceName"]]["Column0"]:
                P("TerritoryType %d row differs from the sheet" % t)
    return probs


def main(argv):
    root = HERE.parents[3]
    lane = HERE
    sheets = "--sheets" in argv
    if "--root" in argv:
        root = Path(argv[argv.index("--root") + 1]).resolve()
    if "--lane" in argv:
        lane = Path(argv[argv.index("--lane") + 1]).resolve()
    if not (lane / "register.json").exists() or not (root / "data/story/quests/quests").exists():
        print("input missing (lane %s, root %s)" % (lane, root))
        return 2
    probs = check(root, lane, sheets)
    for p in probs:
        print("FAIL", p)
    print("c5-sb-optional check:", "PASS" if not probs else "%d problem(s)" % len(probs), "(sheets)" if sheets else "")
    return 1 if probs else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
