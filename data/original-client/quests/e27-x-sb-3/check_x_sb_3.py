"""Lane x-sb-3 checker (E27). Read-only. Run:
  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 check_x_sb_3.py [--selftest]
Env: E27_ROOT = repo root (default: derived from this file's place in the repo), E27_DIR = folder that holds register.json (default: this file's folder).

Checks (each failure prints FAIL <kind> <detail>; exit 1 if any):
  1. register.json: 41 slice ids; order recomputed from the installed TC Quest sheet equals scope.ids (topological on PreviousQuest, ScenarioTree key);
     every quest in the slice is either in quests[] (definition) or notRegistered[] (never both, never neither); every notRegistered has blockers;
     every register quest is enabled=false and carries blockedBy; none of the 41 ids is in data/original-client/quests/playable.json.
  2. Names verbatim from the sheets: Quest.Name, ClassJobLevel[0], PreviousQuest[0..2]; ENpcResident.Singular for issuer/receiver/targets;
     Level row: Object == ENpc id, Territory == territoryId, X/Y/Z equal the stored position (3 decimals); TerritoryType.Name/PlaceName for the unserved list.
  3. Capabilities of every definition are a subset of ClientQuests.FrontServedCapabilities == event_flow.SUPPORTED_CAPABILITIES; every step type is allowed;
     no step is mapped by order alone (order-dp) or unmapped; every played scene number exists in data/story/scenes/<id>.json; scene map file exists.
  4. Served-territory claim: a territory is listed served iff data/original-client/npcs/<T>.json exists; every territory a definition needs that is
     not served is in its blockedBy; definitions with level > 50 carry a level blocker.
"""
import copy, glob, json, os, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'work/codex/takeover3/sb-audit'))
from sb_profile import STATIC, OPT_IN, defaults, exd_path


HERE = Path(os.environ.get("E27_DIR") or Path(__file__).resolve().parent)
ROOT = Path(os.environ.get("E27_ROOT") or Path(__file__).resolve().parents[4]).resolve()
sys.path.insert(0, str(ROOT / "work/quest-data"))
import common as C  # noqa: E402
C.EXD = exd_path()

ALLOWED_STEPS = {"accept", "talk", "report", "kill", "deliver-item", "accept-and-complete", "interact-eobj", "wait-at-location", "investigate", "enter-area",
                 "use-emote", "attune-aetheryte", "quest-battle", "instance-entry", "use-action-at-location", "guild-join-dialogue"}


def jl(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def load():
    reg = jl(HERE / "register.json")
    inv = jl(HERE / "inventory.json")
    defs = {q["questId"]: jl(HERE / Path(q["file"]).name) for q in reg["quests"]}
    smaps = {q["questId"]: jl(HERE / "scenes" / Path(q["sceneMapFile"]).name) for q in reg["quests"]}
    return reg, inv, defs, smaps


SHEETS = {}


def sheets():
    if not SHEETS:
        SHEETS["Q"] = C.rd("Quest", want={"Id", "Name", "ClassJobLevel[0]", "JournalGenre", "PreviousQuest[0]", "PreviousQuest[1]", "PreviousQuest[2]", "Expansion"})
        SHEETS["L"] = C.rd("Level")
        SHEETS["E"] = C.rd("ENpcResident", want={"Singular"})
        SHEETS["T"] = C.rd("TerritoryType", want={"Name", "PlaceName"})
        SHEETS["P"] = C.rd("PlaceName", schema=False, want={"Column0"})
    return SHEETS


def served_state():
    terr = sorted(int(Path(f).stem) for f in glob.glob(str(ROOT / "data/original-client/npcs/*.json")) if Path(f).stem.isdigit())
    cs = (ROOT / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf-8")
    caps = set(re.findall(r'"([a-z-]+)"', re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}", cs).group(1)))
    ef = (ROOT / "work/original-client-run/event_flow.py").read_text(encoding="utf-8")
    front = set(re.findall(r"'([a-z-]+)'", re.search(r"^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", ef, re.M).group(1)))
    return sorted(defaults(ROOT)), caps, front


def recompute_order():
    Q = sheets()["Q"]
    story = {}
    for f in glob.glob(str(ROOT / "data/story/quests/quests/*.json")):
        d = jl(f); story[d["id"]] = d
    msq = {k: v for k, v in Q.items() if v["JournalGenre"] in (6, 7) and v["Expansion"] == 2 and v["Name"]}
    prev = {k: [p for p in (v["PreviousQuest[0]"], v["PreviousQuest[1]"], v["PreviousQuest[2]"]) if p] for k, v in msq.items()}
    join = {k: story[k]["requirements"]["previousQuestJoinMeaning"] for k in msq}
    okey = {k: story[k]["scenarioTree"]["orderKey"] for k in msq}
    order, placed, pend = [], set(), sorted(msq, key=lambda k: okey[k])
    while pend:
        for k in pend:
            ps = [p for p in prev[k] if p in msq]
            if all(p in placed for p in ps) or (join[k] == "any" and any(p in placed for p in ps)):
                order.append(k); placed.add(k); pend.remove(k); break
        else:
            raise SystemExit("order cycle")
    return order


def check(reg, inv, defs, smaps, order=None):
    fails = []

    def bad(kind, detail):
        fails.append((kind, detail))

    sh = sheets(); Q, L, E, T, P = sh["Q"], sh["L"], sh["E"], sh["T"], sh["P"]
    terr_served, caps_served, caps_front = served_state()
    if set(reg['served']['capabilities']) != STATIC or any(reg.get(k) is not False for k in ('enabled','registered','live')):
        bad('static-snapshot', 'expected seven capabilities and no activation')
    if caps_served != caps_front:
        bad("served-caps-mismatch", "%s vs %s" % (sorted(caps_served), sorted(caps_front)))
    ids = reg["scope"]["ids"]
    if order is not None:
        n = -(-len(order) // 4)
        if order[2 * n:3 * n] != ids:
            bad("order", "slice ids differ from the order recomputed from the Quest sheet")
        if reg["scope"]["total"] != len(order) or reg["scope"]["range"] != [2 * n + 1, min(3 * n, len(order))]:
            bad("order-scope", "total/range differ")
    playable = {q["questId"] for q in jl(ROOT / "data/original-client/quests/playable.json")["quests"]}
    inv_ids = [q["questId"] for q in inv["quests"]]
    if inv_ids != ids:
        bad("inventory-ids", "inventory ids differ from scope.ids")
    reg_ids = [q["questId"] for q in reg["quests"]]
    open_ids = [q["questId"] for q in reg["notRegistered"]]
    if sorted(reg_ids + open_ids) != sorted(ids) or set(reg_ids) & set(open_ids):
        bad("partition", "definitions + notRegistered must partition the slice")
    for q in ids:
        if q in playable:
            bad("playable", "%d is in playable.json (this lane must stay inert)" % q)
        s = Q.get(q)
        iv = next(x for x in inv["quests"] if x["questId"] == q)
        if not s or s["Name"] != iv["sheetName"] or iv["name"] != s["Name"]:
            bad("quest-name", "%d %r vs sheet %r" % (q, iv["name"], s and s["Name"]))
        elif s["ClassJobLevel[0]"] != iv["level"]:
            bad("quest-level", "%d %s vs sheet %s" % (q, iv["level"], s["ClassJobLevel[0]"]))
        sp = sorted(p for p in (s["PreviousQuest[0]"], s["PreviousQuest[1]"], s["PreviousQuest[2]"]) if p)
        if sp != sorted(iv["previous"]):
            bad("previous", "%d %s vs sheet %s" % (q, iv["previous"], sp))
    for n in reg["notRegistered"]:
        if not n["blockers"]:
            bad("open-without-blocker", n["questId"])
    for t in reg["unservedTerritories"]:
        if t["territoryId"] in terr_served:
            bad("territory-served", "%d listed unserved but npcs/%d.json exists" % (t["territoryId"], t["territoryId"]))
        row = T.get(t["territoryId"])
        if not row or row["Name"] != t["name"] or P.get(row["PlaceName"], {}).get("Column0") != t["placeName"]:
            bad("territory-row", t["territoryId"])
    for t in reg["servedTerritoriesUsed"]:
        if t["territoryId"] not in terr_served:
            bad("territory-served", "%d listed served but npcs/%d.json is absent" % (t["territoryId"], t["territoryId"]))

    def check_npc(q, a, where):
        if not a:
            bad("npc-missing", "%d %s" % (q, where)); return
        e = E.get(a["enpcBaseId"])
        if not e or e["Singular"] != a["name"]:
            bad("enpc-name", "%d %s %s %r vs %r" % (q, where, a["enpcBaseId"], a["name"], e and e["Singular"]))
        lv = L.get(a["levelRow"]) if a.get("levelRow") else None
        if not lv:
            bad("level-row", "%d %s Level %s absent" % (q, where, a.get("levelRow"))); return
        if lv["Object"] != a["enpcBaseId"] or lv["Territory"] != a["territoryId"] or [round(lv["X"], 3), round(lv["Y"], 3), round(lv["Z"], 3)] != [round(x, 3) for x in a["position"]]:
            bad("level-placement", "%d %s Level %d: object/territory/position differ" % (q, where, a["levelRow"]))

    for q, d in defs.items():
        s = Q[q]
        iv = next(x for x in inv["quests"] if x["questId"] == q)
        if d["name"] != s["Name"] or d["level"] != s["ClassJobLevel[0]"] or d["nativeId"] != s["Id"]:
            bad("def-quest-row", q)
        if sorted(d["requirements"]["previous"]) != sorted(iv["previous"]):
            bad("def-previous", q)
        extra = sorted(set(d["capabilities"]) - (caps_served - OPT_IN))
        if extra:
            bad("capability-unserved", "%d %s" % (q, extra))
        check_npc(q, d["issuer"], "issuer"); check_npc(q, d["receiver"], "receiver")
        need_t = {d["issuer"]["territoryId"], d["receiver"]["territoryId"]}
        for st in d["steps"]:
            if st["type"] not in ALLOWED_STEPS:
                bad("step-type", "%d seq %s %s" % (q, st["seq"], st["type"]))
            if st["kills"] or st.get("targetEobj"):
                bad("step-kill-or-eobj", "%d seq %s: needs kill/EObj binding, not a served-only quest" % (q, st["seq"]))
            for a in st["targetEnpc"]:
                check_npc(q, a, "seq %s target" % st["seq"]); need_t.add(a["territoryId"])
            for it in st["interactions"]:
                if it["completesStep"] and it["confidence"] == "order-dp":
                    bad("order-dp", "%d seq %s" % (q, st["seq"]))
        rq = next((x for x in reg["quests"] if x["questId"] == q), None)
        if rq is None:
            bad("register-entry", "%d has a definition but no register entry" % q); continue
        if rq.get("enabled") is not False or not rq.get("blockedBy"):
            bad("register-entry", "%d must be enabled=false with blockedBy" % q)
        bt = {b["territoryId"] for b in rq["blockedBy"] if b["kind"] == "territory"}
        if bt != {t for t in need_t if t not in terr_served}:
            bad("blockedBy-territory", "%d %s vs needed unserved %s" % (q, sorted(bt), sorted(t for t in need_t if t not in terr_served)))
        if d["level"] > 50 and not any(b["kind"] == "level" for b in rq["blockedBy"]):
            bad("blockedBy-level", q)
        sm = smaps[q]
        if sm["readiness"]["stepsWithoutMapping"] or sm["readiness"]["stepsWithOrderDpOnly"]:
            bad("scene-map-readiness", q)
        lua = jl(ROOT / "data/story/scenes" / ("%d.json" % q))
        have = {sc["scene"] for sc in lua["scenes"]}
        for st in d["steps"]:
            for it in st["interactions"]:
                for p in it["playPlan"]:
                    if p["scene"] not in have:
                        bad("scene-id", "%d plays scene %s not in the decoded script" % (q, p["scene"]))
    return fails


def selftest(reg, inv, defs, smaps, order):
    """plant one mistake at a time; each must be reported"""
    q = next(iter(defs))
    muts = {
        "quest-name": lambda r, i, d, s: i["quests"][0].__setitem__("name", "x"),
        "enpc-name": lambda r, i, d, s: d[q]["issuer"].__setitem__("name", "x"),
        "level-placement": lambda r, i, d, s: d[q]["issuer"].__setitem__("position", [0, 0, 0]),
        "capability-unserved": lambda r, i, d, s: d[q].__setitem__("capabilities", ["eobj-interact"]),
        "partition": lambda r, i, d, s: r["quests"].pop(),
        "register-entry": lambda r, i, d, s: r["quests"][0].__setitem__("enabled", True),
        "blockedBy-territory": lambda r, i, d, s: r["quests"][0].__setitem__("blockedBy", [b for b in r["quests"][0]["blockedBy"] if b["kind"] != "territory"]),
        "order": lambda r, i, d, s: r["scope"]["ids"].reverse(),
        "previous": lambda r, i, d, s: i["quests"][3].__setitem__("previous", [1]),
    }
    ok = True
    for kind, fn in muts.items():
        r2, i2, d2, s2 = (copy.deepcopy(x) for x in (reg, inv, defs, smaps))
        fn(r2, i2, d2, s2)
        got = {k for k, _ in check(r2, i2, d2, s2, order)}
        flag = kind in got or (kind == "order" and "inventory-ids" in got)
        print("selftest %-22s %s" % (kind, "caught" if flag else "MISSED"))
        ok &= flag
    return ok


if __name__ == "__main__":
    reg, inv, defs, smaps = load()
    order = recompute_order()
    fails = check(reg, inv, defs, smaps, order)
    for k, d in fails:
        print("FAIL", k, d)
    print("checked: slice %d quests, %d definitions, %d open, %d unserved territories; failures %d" % (len(reg["scope"]["ids"]), len(reg["quests"]), len(reg["notRegistered"]), len(reg["unservedTerritories"]), len(fails)))
    ok = not fails
    if "--selftest" in sys.argv:
        ok = selftest(reg, inv, defs, smaps, order) and ok
    sys.exit(0 if ok else 1)
