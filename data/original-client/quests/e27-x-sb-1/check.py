"""E27 lane x-sb-1 checker (Stormblood main story, slice 1 of 4). Read-only; writes nothing.

Usage (venv python -I -B -X utf8):
  check.py [--root REPO] [--lane DIR] [--sheets]
    --root    repo root (default: three folders above this file)
    --lane    folder holding register.json / inventory.json (default: this file's folder)
    --sheets  also re-read the installed TC sheets (Quest, ENpcResident, EObjName, TerritoryType, PlaceName, QuestBattle)
Exit 0 = no problem, 1 = problems (printed), 2 = input missing.

Checks:
  - slice order: re-derived from data/story/quests/quests/*.json (and from the Quest sheet with --sheets): journal genre 紅蓮解放者 /
    解放戰爭戰後, expansion 2, topological on previous quests, ties by ScenarioTree orderKey; slice 1 = first ceil(n/4)
  - served sets equal the repo now (npcs/<T>.json files; ClientQuests.FrontServedCapabilities == event_flow.SUPPORTED_CAPABILITIES)
  - every slice quest is in notRegistered with >= 1 blocker, or in quests[] with none; every territory blocker names an unserved
    territory; every quest touching an unserved territory carries that blocker; unserved capability blockers match the served set
  - registered quests (none in this lane) must have a definition file in the folder and touch served territories only
  - draft definition files (notRegistered[].definitionFile) exist, are registered:false, use served capabilities only, have no untyped or
    kill step and a mappedForPlay scene map; with --sheets their Level rows place each ENpc where the file says; CFC rows match
  - names: inventory names equal data/story records (and the TC sheets with --sheets)
  - no overlap with playable.json or with another lane's register.json quests[]; nothing under src/ or work/original-client-run names the folder
"""
import json, sys, re, glob, math
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'work/codex/takeover3/sb-audit'))
from sb_profile import STATIC, OPT_IN, defaults, exd_path


HERE = Path(__file__).resolve().parent
FOLDER = "e27-x-sb-1"
GENRES = {"紅蓮解放者", "解放戰爭戰後"}


def jl(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


from functools import lru_cache
@lru_cache(maxsize=1)
def derive_order(root):
    story = {}
    for f in glob.glob(str(root / "data/story/quests/quests/*.json")):
        d = jl(f)
        if d["expansion"]["id"] == 2 and d["journal"]["genre"] in GENRES:
            story[d["id"]] = d
    order, placed = [], set()
    pend = sorted(story, key=lambda k: story[k]["scenarioTree"]["orderKey"])
    while pend:
        for k in pend:
            ps = [p["id"] for p in story[k]["requirements"]["previousQuests"] if p["id"] in story]
            if all(p in placed for p in ps) or (story[k]["requirements"]["previousQuestJoinMeaning"] == "any" and any(p in placed for p in ps)):
                order.append(k); placed.add(k); pend.remove(k); break
        else:
            raise ValueError("cycle")
    return order, story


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
    order, story = derive_order(root)
    size = math.ceil(len(order) / 4)
    sc = reg["scope"]
    if sc["total"] != len(order):
        P("scope.total %s != derived %d" % (sc["total"], len(order)))
    if sc["ids"] != order[:size]:
        P("scope.ids differ from the derived slice 1 (first %d of %d)" % (size, len(order)))
    if sc["first"] != order[0] or sc["last"] != order[size - 1] or sc["nextSliceStarts"] != order[size]:
        P("scope first/last/nextSliceStarts disagree with the derived order")
    terr, rc, fc = served_now(root)
    if any(reg.get(k) is not False for k in ('enabled', 'live', 'registered')) or reg.get('quests') != []:
        P("registration must remain off")
    if rc != fc:
        P("served capability lists differ: rules %s front %s" % (rc, fc))
    if reg["served"]["territories"] != terr:
        P("served.territories %s != npcs/<T>.json now %s" % (reg["served"]["territories"], terr))
    if reg["served"]["capabilities"] != rc:
        P("served.capabilities %s != FrontServedCapabilities %s" % (reg["served"]["capabilities"], rc))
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
    if set(invq) != set(order[:size]):
        P("inventory ids differ from the slice")
    if set(regq) & set(nr):
        P("quests both registered and not registered: %s" % sorted(set(regq) & set(nr)))
    if set(regq) | set(nr) != set(order[:size]):
        P("register does not cover every slice quest exactly: missing %s" % sorted(set(order[:size]) - set(regq) - set(nr)))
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
    if pids & set(order[:size]):
        P("slice quests already in playable.json: %s" % sorted(pids & set(order[:size])))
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
    if sheets:
        sys.path.insert(0, str(root / "work/quest-data"))
        import common as C
        C.EXD = exd_path()
        qs = C.rd("Quest", want={"Name", "ClassJobLevel[0]", "JournalGenre", "PreviousQuest[0]", "PreviousQuest[1]", "PreviousQuest[2]", "Expansion"})
        sb = [k for k, v in qs.items() if v["JournalGenre"] in (6, 7) and v["Expansion"] == 2 and v["Name"]]
        if sorted(sb) != sorted(order):
            P("Quest sheet genre 6/7 set differs from data/story (%d vs %d)" % (len(sb), len(order)))
        en = C.rd("ENpcResident", want={"Singular"})
        eo = C.rd("EObjName", schema=False, want={"Column0"})
        tt = C.rd("TerritoryType", want={"Name", "Bg", "PlaceName"})
        pn = C.rd("PlaceName", schema=False, want={"Column0"})
        qb = C.rd("QuestBattle")
        for qid, q in invq.items():
            r = qs[qid]
            if q["sheetName"] != r["Name"] or q["name"] != r["Name"]:
                P("%d name != Quest sheet %r" % (qid, r["Name"]))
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
    print("x-sb-1 check:", "PASS" if not probs else "%d problem(s)" % len(probs), "(sheets)" if sheets else "")
    return 1 if probs else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
