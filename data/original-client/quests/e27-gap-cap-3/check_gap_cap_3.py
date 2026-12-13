#!/usr/bin/env python
"""gap-cap-3 checker: validates every file under data/original-client/quests/e27-gap-cap-3/ against the local TC sheets and project data.

  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 check_gap_cap_3.py [--repo <project root>] [--lane-data <folder with register.json>] [--selftest]

Defaults: --lane-data = the folder of this script, --repo = four levels above it (data/original-client/quests/e27-gap-cap-3 -> repo root).
Reads sheets (tools/job_audit/local_excel.py, work/quest-data/common.py), writes nothing, starts nothing.
Exit 0 = no error. Warnings (WARN) are information: for example a capability token that has since been served.
"""
import argparse
import copy
import json
import re
import subprocess
import sys
from pathlib import Path

TC = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SCHEMA_DIR = "tools/engine_route/town_schemas"
Q = "data/original-client/quests"
VOCAB = {"event-enemies", "eobj-interact", "quest-battle", "instance-duty", "hand-over", "attune", "cutscene", "scene-zone-move", "guild-join", "emote",
         "use-action", "event-npc", "hand-over-multi"}
EXPECT_IDS = [65621, 65659, 65691, 65905, 65923, 65958, 66087, 66106, 66292, 66346, 66425, 69389, 69410]
EXPECT_COVERED = [65591, 65850, 65995, 66588, 66595, 66620, 66626, 66635]


def jload(p):
    return json.loads(Path(p).read_text("utf-8"))


class Sheets:
    def __init__(self, repo):
        self.repo = Path(repo)
        sys.path.insert(0, str(self.repo / "tools/job_audit"))
        sys.path.insert(0, str(self.repo / "work/quest-data"))
        self._c = {}
        self._eidx = None

    def raw(self, name, **kw):
        from local_excel import read_sheet
        key = (name, tuple(sorted(kw)))
        if key not in self._c:
            self._c[key] = read_sheet(TC, name, **kw)
        return self._c[key]

    def level(self, row):
        return self.raw("Level", schema_root=self.repo / SCHEMA_DIR).rows.get(row)

    def eobj_levels(self, eid):
        if self._eidx is None:
            self._eidx = {}
            for k, r in self.raw("Level", schema_root=self.repo / SCHEMA_DIR).rows.items():
                if r["Type"] == 45:
                    self._eidx.setdefault(r["Object"], []).append(k)
        return sorted(self._eidx.get(eid, []))

    def enpc(self, eid):
        return self.raw("ENpcResident", schema_root=self.repo / SCHEMA_DIR).rows.get(eid, {}).get("Singular")

    def bnpc(self, nid):
        return self.raw("BNpcName", source_columns={0}).rows.get(nid, {}).get("Column0")

    def eobj(self, eid):
        return self.raw("EObjName", source_columns={0}).rows.get(eid, {}).get("Column0")

    def item(self, iid):
        return self.raw("Item", source_columns={0}).rows.get(iid, {}).get("Column0")

    def event_item(self, iid):
        return self.raw("EventItem", source_columns={0}).rows.get(iid, {}).get("Column0")

    def named(self, name, rows=None):
        import common as C
        return C.S.read(C.EXD, name, C.SCHEMAS[name], rows=None if rows is None else set(rows))


def served(repo):
    ef = (Path(repo) / "work/original-client-run/event_flow.py").read_text("utf-8")
    m = re.search(r"^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", ef, re.M)
    front = set(re.findall(r"['\"]([a-z0-9-]+)['\"]", m.group(1))) if m else set()
    cs = (Path(repo) / "src/Reimagined.Runs/ClientQuests.cs").read_text("utf-8-sig")
    m = re.search(r"FrontServedCapabilities\s*=\s*new\s+HashSet<string>\s*\([^)]*\)\s*\{([^}]*)\}", cs)
    host = set(re.findall(r"['\"]([a-z0-9-]+)['\"]", m.group(1))) if m else set()
    return front, host


def near(a, b, tol=0.01):
    return a is not None and b is not None and len(a) == 3 and len(b) == 3 and all(abs(x - y) <= tol for x, y in zip(a, b))


def check(repo, reg, quests, sh, defs, playable_ids, trial_exists, scenes_for):
    err, warn = [], []
    E = lambda q, m: err.append("%s: %s" % (q, m))
    W = lambda q, m: warn.append("%s: %s" % (q, m))
    front, host = served(repo)
    served_all = front | host
    # ---- register ----
    ids = sorted(b["questId"] for b in reg["blocked"]) + sorted(r["questId"] if isinstance(r, dict) else r for r in reg["registered"])
    if sorted(ids) != EXPECT_IDS:
        E("register", "blocked+registered ids %s != expected slice-3 own ids %s" % (sorted(ids), EXPECT_IDS))
    if sorted(c["questId"] for c in reg["covered"]) != EXPECT_COVERED:
        E("register", "covered ids differ from the expected list")
    if reg["selection"]["sliceIds"] != sorted(EXPECT_IDS + EXPECT_COVERED):
        E("register", "selection.sliceIds differ")
    if set(quests) != set(EXPECT_IDS):
        E("register", "quest files %s != %s" % (sorted(quests), EXPECT_IDS))
    if reg.get("enabled") is not False:
        E("register", "enabled must be false")
    for b in reg["blocked"]:
        d = quests.get(b["questId"])
        if d is None:
            continue
        if b["requiredTokens"] != sorted(d["capabilitiesRequired"]):
            E(b["questId"], "register requiredTokens differ from file")
        if b["gateIds"] != sorted({g["id"] for g in d["gates"] if g.get("blocking", True)}):
            E(b["questId"], "register gateIds differ from file")
    for qid, d in sorted(quests.items()):
        if d.get("enabled") is not False or d.get("registered") is not False or d.get("live") is not False:
            E(qid, "enabled/registered/live must all be false")
        if d["questId"] != qid:
            E(qid, "file id mismatch")
        # definition == existing entry
        if qid not in defs:
            E(qid, "not in definitions-e25d.json")
            continue
        if d["definition"] != defs[qid]:
            E(qid, "embedded definition differs from definitions-e25d.json entry")
        # ---- Quest sheet ----
        qs = sh.named("Quest", [qid]).get(qid)
        if qs is None:
            E(qid, "no Quest sheet row")
        else:
            qd = d["questSheet"]
            if qs["Name"] != d["name"] or qs["Name"] != qd["name"]:
                E(qid, "Quest sheet name %r != %r" % (qs["Name"], d["name"]))
            if qs["Id"] != d["nativeId"]:
                E(qid, "Quest sheet Id %r != nativeId %r" % (qs["Id"], d["nativeId"]))
            if qs["ClassJobLevel[0]"] != d["level"]:
                E(qid, "Quest sheet level %s != %s" % (qs["ClassJobLevel[0]"], d["level"]))
            prev = [qs["PreviousQuest[%d]" % i] for i in range(3) if qs.get("PreviousQuest[%d]" % i)]
            if prev != d["requirements"]["previous"] or prev != qd["previous"]:
                E(qid, "previous quests %s differ from file %s" % (prev, d["requirements"]["previous"]))
            if qs["ExpFactor"] != d["rewards"]["definition"]["expFactor"] or qs["GilReward"] != d["rewards"]["definition"]["gil"]:
                E(qid, "reward exp factor / gil differ from Quest sheet")
        for it in d["rewards"]["itemNames"]:
            if sh.item(it["itemId"]) != it["name"] or it["sheetName"] != it["name"]:
                E(qid, "reward item %s name %r != Item sheet %r" % (it["itemId"], it["name"], sh.item(it["itemId"])))
        # ---- NPCs ----
        for who in ("issuer", "receiver"):
            n = d[who]
            if sh.enpc(n["enpcBaseId"]) != n["name"]:
                E(qid, "%s %s name %r != ENpcResident %r" % (who, n["enpcBaseId"], n["name"], sh.enpc(n["enpcBaseId"])))
        gate_ids = {(g["id"], g["seq"]) for g in d["gates"]}
        gate_any = {g["id"] for g in d["gates"]}
        for s in d["steps"]:
            seq = s["seq"]
            for n in s["npcs"]:
                if sh.enpc(n["enpcBaseId"]) != n["name"] or n["sheetName"] != n["name"]:
                    E(qid, "seq %s NPC %s name %r != ENpcResident %r" % (seq, n["enpcBaseId"], n["name"], sh.enpc(n["enpcBaseId"])))
                lv = sh.level(n["levelRow"]) if n["levelRow"] else None
                if lv is None:
                    E(qid, "seq %s NPC %s Level row %s missing" % (seq, n["enpcBaseId"], n["levelRow"]))
                elif lv["Type"] != 8 or lv["Object"] != n["enpcBaseId"] or lv["Territory"] != n["territoryId"] or not near([lv["X"], lv["Y"], lv["Z"]], n["position"]):
                    E(qid, "seq %s NPC %s Level row %s disagrees (type %s object %s territory %s)" % (seq, n["enpcBaseId"], n["levelRow"], lv["Type"], lv["Object"], lv["Territory"]))
            for e in s["eobjs"]:
                nm = sh.eobj(e["eobjId"])
                if nm != e["sheetName"] or (e["name"] is not None and nm != e["name"]):
                    E(qid, "seq %s EObj %s name %r / %r != EObjName %r" % (seq, e["eobjId"], e["name"], e["sheetName"], nm))
                rows = sh.eobj_levels(e["eobjId"])
                if rows != sorted(r["levelRow"] for r in e["levelRows"]):
                    E(qid, "seq %s EObj %s Level rows %s != sheet scan %s" % (seq, e["eobjId"], sorted(r["levelRow"] for r in e["levelRows"]), rows))
                for r in e["levelRows"]:
                    lv = sh.level(r["levelRow"])
                    if lv is None or lv["Type"] != 45 or lv["Object"] != e["eobjId"] or lv["Territory"] != r["territoryId"] or not near([lv["X"], lv["Y"], lv["Z"]], r["position"]):
                        E(qid, "seq %s EObj %s Level row %s disagrees" % (seq, e["eobjId"], r["levelRow"]))
                if e["definitionLevelRow"] is not None and e["definitionLevelRow"] not in rows:
                    E(qid, "seq %s EObj %s definition Level row %s is not a Type 45 row of this object" % (seq, e["eobjId"], e["definitionLevelRow"]))
                if not rows and ("eobj-placement", seq) not in gate_ids:
                    E(qid, "seq %s EObj %s has no Level row but no eobj-placement gate" % (seq, e["eobjId"]))
            for ev in s["eventEnemies"]:
                lv = sh.level(ev["levelRow"])
                if lv is None or lv["Type"] != 9 or lv["Object"] != ev["bnpcBaseId"]:
                    E(qid, "seq %s event enemy Level row %s is not a BNpc row of base %s" % (seq, ev["levelRow"], ev["bnpcBaseId"]))
                if ev["bnpcNameId"] is not None and sh.bnpc(ev["bnpcNameId"]) != ev["name"]:
                    E(qid, "seq %s event enemy name %r != BNpcName %r" % (seq, ev["name"], sh.bnpc(ev["bnpcNameId"])))
                if not any(l["conditionType"] == 3 and l["conditionValue"] == ev["levelRow"] and l["listener"] == ev["bnpcBaseId"] for l in d["listenersRaw"]):
                    E(qid, "seq %s event enemy row %s has no raw listener row" % (seq, ev["levelRow"]))
            for o in s["otherLevelListeners"]:
                if sh.level(o["levelRow"]) is None:
                    E(qid, "seq %s listener Level row %s missing" % (seq, o["levelRow"]))
            for k in s["kills"]:
                if sh.bnpc(k["bnpcNameId"]) != k["name"] or k["sheetName"] != k["name"]:
                    E(qid, "seq %s kill name %r != BNpcName %r" % (seq, k["name"], sh.bnpc(k["bnpcNameId"])))
                if k["qty"] in (0, None) and ("kill-count", seq) not in gate_ids:
                    E(qid, "seq %s kill count unknown but no kill-count gate" % seq)
                if k["nameEvidence"] not in ("client-sheet", None) and ("name-binding", seq) not in gate_ids:
                    E(qid, "seq %s inferred name binding but no name-binding gate" % seq)
            for i in s["interactions"]:
                if i["confidence"] == "order-dp" and ("scene-order", seq) not in gate_ids:
                    E(qid, "seq %s order-dp interaction without scene-order gate" % seq)
        # ---- scenes ----
        sc = scenes_for(qid)
        if sc is None:
            E(qid, "scenes file missing")
        else:
            heads = {(i["sequence"], i["headScene"]) for i in sc["interactions"]}
            for s in d["steps"]:
                for i in s["interactions"]:
                    if (s["seq"], i["headScene"]) not in heads:
                        E(qid, "seq %s headScene %s not in scenes/%d.json" % (s["seq"], i["headScene"], qid))
            for ev in d["eventItems"]:
                for it in ev["items"]:
                    if sh.event_item(it["eventItemId"]) != it["sheetName"]:
                        E(qid, "event item %s name differs from EventItem sheet" % it["eventItemId"])
        # ---- quest battles / instances ----
        for b in d["questBattles"]:
            row = sh.named("QuestBattle", [b["questBattleId"]]).get(b["questBattleId"])
            if row is None:
                E(qid, "QuestBattle %s sheet row missing" % b["questBattleId"])
            tall = sh.named("TerritoryType")
            terr = sorted(k for k, v in tall.items() if v.get("QuestBattle") == b["questBattleId"])
            if terr != b["territoryIds"]:
                E(qid, "QuestBattle %s territories %s != sheet %s" % (b["questBattleId"], b["territoryIds"], terr))
            if not any(g["id"] == "qb-battle" for g in d["gates"]):
                E(qid, "quest battle without qb-battle gate")
        for ins in d["instances"]:
            cfc = sh.named("ContentFinderCondition", [ins["cfcId"]]).get(ins["cfcId"])
            tt = sh.named("TerritoryType", [cfc["TerritoryType"]]).get(cfc["TerritoryType"]) if cfc else None
            if not cfc or cfc["Name"] != ins["name"] or cfc["TerritoryType"] != ins["territoryId"] or cfc["ClassJobLevelRequired"] != ins["levelRequired"] or not tt or tt.get("ContentFinderCondition") != ins["cfcId"]:
                E(qid, "instance CFC %s disagrees with sheets" % ins["cfcId"])
        if d["introTour"]:
            r = d["introTour"]["row"]
            lv = sh.level(r["aetheryte"]["instanceId"])
            if not lv or lv["Type"] != 12 or lv["Object"] != r["aetheryte"]["aetheryteId"] or lv["Territory"] != r["aetheryte"]["territoryId"]:
                E(qid, "intro aetheryte Level row is not that aetheryte")
            for k in ("guild", "merchant"):
                if sh.enpc(r[k]["enpcBaseId"]) != r[k]["name"]:
                    E(qid, "intro %s NPC name differs from ENpcResident" % k)
            if sh.event_item(r["item"]["eventItemId"]) != d["introTour"]["itemName"]:
                E(qid, "intro item name differs from EventItem sheet")
            if r["issuer"]["enpcBaseId"] != d["issuer"]["enpcBaseId"] or r["receiver"]["enpcBaseId"] != d["receiver"]["enpcBaseId"]:
                E(qid, "intro-tour issuer/receiver differ from the definition")
            if "attune-carrier" not in gate_any:
                E(qid, "intro quest without attune-carrier gate")
        # ---- already listed flags ----
        al = d["alreadyListed"]
        if al["playableJson"] != (qid in playable_ids) or bool(al["trialFile"]) != trial_exists(qid):
            E(qid, "alreadyListed flags differ from playable.json / trial folder")
        # ---- tokens / gates ----
        req = set(d["capabilitiesRequired"])
        if not req or not req <= VOCAB:
            E(qid, "capabilitiesRequired empty or outside the vocabulary: %s" % sorted(req))
        closed = sorted(req - served_all)
        if closed != d["closedTokens"]:
            W(qid, "closedTokens in file %s but served lists now give %s (re-run the builder; gates below still keep the quest closed)" % (d["closedTokens"], closed))
        blocking = [g for g in d["gates"] if g.get("blocking", True)]
        if not closed and not blocking:
            W(qid, "no closed token and no blocking gate: eligible for registration")
        for g in blocking:
            if not g.get("shortestLiveMeasurement"):
                E(qid, "gate %s without shortestLiveMeasurement" % g["id"])
        if not closed and blocking:
            W(qid, "tokens all served now; %d data gate(s) keep it closed" % len(blocking))
        if "hand-over" in req and not any(i["tradeItems"] or i["handsOverItems"] or any(c["role"] == "item-hand-over" for c in i["scenes"]) or s["type"] == "deliver-item"
                                          for s in d["steps"] for i in s["interactions"] + [{"tradeItems": [], "handsOverItems": False, "scenes": []}]):
            E(qid, "hand-over token without a hand-over interaction")
    return err, warn


def run(repo, lane, selftest=False):
    repo, lane = Path(repo), Path(lane)
    reg = jload(lane / "register.json")
    quests = {int(p.stem): jload(p) for p in lane.glob("*.json") if p.stem.isdigit()}
    sh = Sheets(repo)
    defs = {q["questId"]: q for q in jload(repo / Q / "definitions-e25d.json")["quests"]}
    pj = jload(repo / Q / "playable.json")
    pid = {x["questId"] for x in pj["quests"]}

    def trial_exists(qid):
        return (repo / Q / "trial" / ("%d.json" % qid)).exists()

    def scenes_for(qid):
        p = repo / Q / "scenes" / ("%d.json" % qid)
        return jload(p) if p.exists() else None
    err, warn = check(repo, reg, quests, sh, defs, pid, trial_exists, scenes_for)
    if not selftest:
        return err, warn, len(quests)
    # mutations must each be detected
    muts = []

    def m1(r, q):
        q[65923]["steps"][0]["npcs"][0]["name"] = "阿梅勒X"
    def m2(r, q):
        q[65923]["steps"][1]["eventEnemies"][0]["bnpcBaseId"] = 27
    def m3(r, q):
        q[66292]["gates"] = [g for g in q[66292]["gates"] if g["id"] != "kill-count"]
    def m4(r, q):
        q[65905]["instances"][0]["territoryId"] = 427
    def m5(r, q):
        q[65691]["questBattles"][0]["territoryIds"] = [408]
    def m6(r, q):
        q[69410]["definition"]["level"] = 49
    def m7(r, q):
        q[66087]["steps"][1]["eobjs"] = q[66087]["steps"][1]["eobjs"] or [{"eobjId": 2001427, "name": "指定地點", "sheetName": "指定地點", "definitionTerritoryId": 141, "definitionLevelRow": 1, "levelRows": []}]
    for fn in (m1, m2, m3, m4, m5, m6, m7):
        r2, q2 = copy.deepcopy(reg), copy.deepcopy(quests)
        fn(r2, q2)
        e2, _ = check(repo, r2, q2, sh, defs, pid, trial_exists, scenes_for)
        muts.append((fn.__name__, len(e2) > len(err)))
    return err, warn, muts


def main(argv=None):
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(here.parents[3]))
    ap.add_argument("--lane-data", default=str(here))
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    out = run(a.repo, a.lane_data, a.selftest)
    err, warn = out[0], out[1]
    for w in warn:
        print("WARN", w)
    for e in err:
        print("ERROR", e)
    if a.selftest:
        for name, ok in out[2]:
            print("selftest", name, "detected" if ok else "NOT DETECTED")
        if not all(ok for _, ok in out[2]):
            return 1
    else:
        print("quests checked:", out[2])
    print("errors: %d, warnings: %d" % (len(err), len(warn)))
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main())
