#!/usr/bin/env python
"""gap-cap-3 builder: writes NEW data files for quests that wait for a front/rules capability.

Run (read-only on the repo; writes only into --out, which must be outside the repo or a scratch tree):
  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 build_gap_cap_3.py --repo D:/Download/remake --out <scratch>/data/original-client/quests/e27-gap-cap-3

Nothing here starts a game, a server or a listener. Sheet access = tools/job_audit/local_excel.py and work/quest-data/common.py (readers only).
Labels: MEASURED = read from an installed TC sheet or a project data file in this run; INFERRED = rule written next to it; OPEN = no local source.
"""
import argparse
import json
import re
import subprocess
import sys
from collections import OrderedDict
from pathlib import Path

TC = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SCHEMA_DIR = "tools/engine_route/town_schemas"
Q = "data/original-client/quests"
LANE = "gap-cap-3"
DATA_DIR = Q + "/e27-gap-cap-3"

SELECT_PREDICATE = "status == 'OPEN' and reason contains '等待前端能力' or '前端及規則能力清單缺'; sorted by quest id; keep index % 4 == 2"
COVERED = {   # quest id -> lane whose patch holds a definition file for it (checked: grep '+++ b/.*<id>.json' in work/e27/lanes/*/*.patch)
    65591: "class-LNC", 65850: "class-MRD", 65995: "job-SCH (also job-SMN)", 66588: "job-WAR",
    66595: "job-PLD", 66620: "job-WHM", 66626: "job-BRD", 66635: "job-SCH",
}
EOBJ_STEP_TYPES = {"interact-eobj", "wait-at-location", "investigate", "enter-area"}


def jload(p):
    return json.loads(Path(p).read_text("utf-8"))


def tracked(repo, rel):
    """True when the path is tracked at HEAD (read-only git)."""
    r = subprocess.run(["git", "-C", str(repo), "ls-files", "--error-unmatch", rel], capture_output=True, text=True)
    return r.returncode == 0


def served_tokens(repo):
    ef = (Path(repo) / "work/original-client-run/event_flow.py").read_text("utf-8")
    m = re.search(r"^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", ef, re.M)
    front = sorted(set(re.findall(r"['\"]([a-z0-9-]+)['\"]", m.group(1)))) if m else []
    cs = (Path(repo) / "src/Reimagined.Runs/ClientQuests.cs").read_text("utf-8-sig")
    m = re.search(r"FrontServedCapabilities\s*=\s*new\s+HashSet<string>\s*\([^)]*\)\s*\{([^}]*)\}", cs)
    host = sorted(set(re.findall(r"['\"]([a-z0-9-]+)['\"]", m.group(1)))) if m else []
    return front, host


class Sheets:
    def __init__(self, repo):
        self.repo = Path(repo)
        sys.path.insert(0, str(self.repo / "tools/job_audit"))
        sys.path.insert(0, str(self.repo / "work/quest-data"))
        self._c = {}

    def raw(self, name, **kw):
        from local_excel import read_sheet
        key = (name, tuple(sorted(kw)))
        if key not in self._c:
            self._c[key] = read_sheet(TC, name, **kw)
        return self._c[key]

    def level_rows(self):
        return self.raw("Level", schema_root=self.repo / SCHEMA_DIR).rows

    def level(self, row):
        return self.level_rows().get(row)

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

    def named(self, name, rows):
        import common as C
        return C.S.read(C.EXD, name, C.SCHEMAS[name], rows=set(rows))

    def eobj_levels(self, eid):
        return [k for k, r in self.level_rows().items() if r["Type"] == 45 and r["Object"] == eid]


def snap(sh, row):
    r = sh.level(row)
    if r is None:
        return None
    return {"levelRow": row, "type": r["Type"], "object": r["Object"], "territoryId": r["Territory"],
            "position": [round(r["X"], 3), round(r["Y"], 3), round(r["Z"], 3)], "radius": round(r["Radius"], 3),
            "label": "MEASURED Level sheet row %d" % row}


def build_one(repo, sh, qid, dq, mq, scenes, playable, status_row, served_all):
    steps_out, gates, tokens = [], [], OrderedDict()
    listeners = mq.get("listenerParamsRaw", [])

    def need(tok, why):
        tokens.setdefault(tok, []).append(why)

    def gate(gid, seq, kind, detail, label, measure):
        if any(g["id"] == gid and g["seq"] == seq and g["detail"] == detail for g in gates):
            return
        gates.append({"id": gid, "seq": seq, "kind": kind, "detail": detail, "label": label, "shortestLiveMeasurement": measure})

    sc_inter = {}
    for it in scenes.get("interactions", []):
        sc_inter.setdefault(it["sequence"], []).append(it)
    for s in dq["steps"]:
        seq, typ = s["seq"], s["type"]
        ent = {"seq": seq, "type": typ, "journalText": s.get("journalText", ""), "todos": s.get("todos", [])}
        npcs = []
        for e in s["targetEnpc"]:
            lv = snap(sh, e["levelRow"]) if e.get("levelRow") else None
            npcs.append({"enpcBaseId": e["enpcBaseId"], "name": e["name"], "territoryId": e["territoryId"], "levelRow": e["levelRow"],
                         "position": e["position"], "sheetName": sh.enpc(e["enpcBaseId"]), "levelSheet": lv,
                         "label": "MEASURED ENpcResident + Level sheet" if lv else "OPEN no Level row"})
        ent["npcs"] = npcs
        eobjs, seen = [], set()
        for e in s["targetEobj"]:
            if e["eobjId"] in seen:
                continue
            seen.add(e["eobjId"])
            rows = sh.eobj_levels(e["eobjId"])
            eobjs.append({"eobjId": e["eobjId"], "name": e["name"], "sheetName": sh.eobj(e["eobjId"]),
                          "definitionTerritoryId": e["territoryId"], "definitionLevelRow": e["levelRow"],
                          "levelRows": [snap(sh, r) for r in rows],
                          "label": "MEASURED Level sheet (Type 45, Object = eobj id)" if rows else "OPEN no Type 45 Level row with this Object"})
        ent["eobjs"] = eobjs
        evs = [l for l in listeners if l["conditionType"] == 3 and l["listener"] < 1000000 and l["actorSpawnSeq"] == seq]
        events, cnt = [], {}
        for l in evs:
            cnt[l["conditionValue"]] = cnt.get(l["conditionValue"], 0) + 1
        for l in evs:
            if any(x["levelRow"] == l["conditionValue"] for x in events):
                continue
            k = next((k for k in s["kills"] if k.get("bnpcBaseId") == l["listener"]), None)
            events.append({"levelRow": l["conditionValue"], "bnpcBaseId": l["listener"],
                           "bnpcNameId": k["bnpcNameId"] if k else None, "name": k["name"] if k else None,
                           "sheetName": sh.bnpc(k["bnpcNameId"]) if k else None, "listenerRowCount": cnt[l["conditionValue"]],
                           "spawnAtSeq": l["actorSpawnSeq"], "despawnAtSeq": l["actorDespawnSeq"], "listenerUInt8A": l["questUInt8A"],
                           "levelSheet": snap(sh, l["conditionValue"]),
                           "label": "MEASURED Quest listener row (cond 3, listener = BNpcBase id < 1000000) + Level row; UInt8A role code meaning OPEN"})
        ent["eventEnemies"] = events
        ranges = [{"levelRow": l["conditionValue"], "listener": l["listener"], "spawnAtSeq": l["actorSpawnSeq"], "despawnAtSeq": l["actorDespawnSeq"],
                   "levelSheet": snap(sh, l["conditionValue"]), "label": "MEASURED Quest listener row (cond 3, UInt8A %d) + Level row" % l["questUInt8A"]}
                  for l in listeners if l["conditionType"] == 3 and l["listener"] >= 1000000 and l["actorSpawnSeq"] == seq]
        ent["otherLevelListeners"] = ranges
        kills, kseen = [], set()
        for k in s["kills"]:
            key = (k["bnpcNameId"], k.get("bnpcBaseId"))
            if key in kseen:
                continue
            kseen.add(key)
            kills.append({"bnpcNameId": k["bnpcNameId"], "name": k["name"], "sheetName": sh.bnpc(k["bnpcNameId"]), "qty": k["qty"],
                          "qtySource": k.get("qtySource"), "bnpcBaseId": k.get("bnpcBaseId"), "nameEvidence": k.get("nameEvidence"),
                          "nameLabel": "name string MEASURED (BNpcName sheet); BNpcBase -> BNpcName pairing INFERRED unless client-sheet"})
        ent["kills"] = kills
        ia = []
        for it in sc_inter.get(seq, []):
            ia.append({"actorId": it["actor"].get("id"), "actor": it["actor"].get("name"), "listenerKind": it["actor"].get("listenerKind"),
                       "trigger": it["trigger"], "headScene": it["headScene"], "confidence": it["confidence"],
                       "scenes": [{"scene": c["scene"], "role": c["role"]} for c in it["scenes"]],
                       "tradeItems": it.get("tradeItems", []), "handsOverItems": it.get("handsOverItems", False),
                       "startsQuestBattle": it.get("startsQuestBattle"), "hasCutscene": it.get("hasCutscene", False)})
        ent["interactions"] = ia
        steps_out.append(ent)

        # ---- tokens (exact spellings of the capability lists; derived from the data, not copied from definition.capabilities) ----
        if typ == "kill" and (events or kills):
            need("event-enemies", "seq %d kill step with %d listener Level rows / %d kill targets" % (seq, len(events), len(kills)))
        if typ in EOBJ_STEP_TYPES:
            need("eobj-interact", "seq %d step type %s" % (seq, typ))
        if eobjs and any(i["trigger"] == "interact-eobj" for i in ia):
            need("eobj-interact", "seq %d interaction with event object(s) %s" % (seq, [e["eobjId"] for e in eobjs]))
        if typ == "deliver-item" or any(i["tradeItems"] or i["handsOverItems"] or any(c["role"] == "item-hand-over" for c in i["scenes"]) for i in ia):
            need("hand-over", "seq %d item hand-over (%s)" % (seq, [t.get("name") for i in ia for t in i["tradeItems"]]))
        if typ == "quest-battle" or any(i["startsQuestBattle"] for i in ia) or s.get("questBattleId"):
            need("quest-battle", "seq %d quest battle entry" % seq)
        if typ == "instance-entry":
            need("instance-duty", "seq %d instance-entry step" % seq)
        if typ == "attune-aetheryte":
            need("attune", "seq %d attune-aetheryte step" % seq)
        if any(i["hasCutscene"] for i in ia):
            need("cutscene", "seq %d interaction plays a cutscene scene" % seq)

        # ---- data gates (separate from capability tokens; each keeps the quest closed) ----
        dp = [i for i in ia if i["confidence"] == "order-dp"]
        if dp:
            gate("scene-order", seq, "scene mapping by order alone",
                 "%d interaction(s) mapped by order (order-dp): %s" % (len(dp), [(i["actor"] or i["actorId"], i["headScene"]) for i in dp]),
                 "INFERRED (scene_mapper order alignment; scenes/%d.json)" % qid,
                 "At quest %d seq %d click each listed actor once and log the EventPlay scene id the client asks for; compare with headScene" % (qid, seq))
        for e in eobjs:
            if not e["levelRows"]:
                gate("eobj-placement", seq, "event object without a Level row",
                     "EObj %d (%s) has no Type 45 Level row in the TC Level sheet%s" % (
                         e["eobjId"], e["name"], "" if e["definitionLevelRow"] is None else "; definitions-e25d gives row %s" % e["definitionLevelRow"]),
                     "OPEN (no local placement source)",
                     "At quest %d seq %d look for EObj %d (%s) in the area (ObjectSpawn log line); note territory and position" % (qid, seq, e["eobjId"], e["name"]))
            elif len(e["levelRows"]) > 1:
                gate("eobj-placement", seq, "event object with several Level rows",
                     "EObj %d (%s) has %d Type 45 rows %s; which one is this quest's is OPEN" % (e["eobjId"], e["name"], len(e["levelRows"]), [r["levelRow"] for r in e["levelRows"]]),
                     "OPEN", "Stand at the objective of quest %d seq %d; log which row's position the EObj spawns at" % (qid, seq))
        for k in kills:
            if k["qty"] in (0, None):
                gate("kill-count", seq, "kill count not in a sheet",
                     "ToDo qty 0 for %s (BNpcName %d); counter max comes from the script (%s) and the number to kill is OPEN" % (k["name"], k["bnpcNameId"], k["qtySource"]),
                     "OPEN", "Run quest %d seq %d and count the %s kills until the client's ToDo advances" % (qid, seq, k["name"]))
            if k["nameEvidence"] not in ("client-sheet", None):
                gate("name-binding", seq, "enemy name bound by pairing",
                     "BNpcBase %s -> BNpcName %d %s: evidence '%s' (not a TC client row)" % (k["bnpcBaseId"], k["bnpcNameId"], k["name"], str(k["nameEvidence"])[:120]),
                     "INFERRED (name string MEASURED in BNpcName sheet; the pairing is not)",
                     "Spawn the event enemy of quest %d seq %d and read its displayed name in the client; it must equal %s" % (qid, seq, k["name"]))
        if len(events) >= 2 and len({e["bnpcBaseId"] for e in events}) >= 1:
            gate("listener-rows", seq, "several event-enemy Level rows",
                 "%d distinct listener Level rows %s (bases %s); which spawn together and which must die is OPEN" % (
                     len(events), [e["levelRow"] for e in events], sorted({e["bnpcBaseId"] for e in events})),
                 "OPEN", "Walk quest %d seq %d and log which Level rows spawn at the objective and which kill advances the step" % (qid, seq))
        if typ == "kill" and eobjs and not events:
            gate("event-enemy-rows", seq, "kill step without a listener enemy row",
                 "kill step has event objects and %d named target(s) but the Quest listener has no UInt8A 5 Level row for this sequence" % len(kills),
                 "OPEN", "Run quest %d seq %d and log what spawns when the event object is used" % (qid, seq))
    rd = scenes.get("readiness", {})
    if rd.get("stepsWithoutMapping"):
        gate("scene-unmapped", None, "steps without scene mapping", "steps %s have no scene mapping" % rd["stepsWithoutMapping"], "OPEN",
             "At quest %d steps %s record which scene the client requests" % (qid, rd["stepsWithoutMapping"]))
    for n in scenes.get("noScene", []) or []:
        gate("scene-unmapped", n.get("sequence"), "actor without scene", "%s: %s" % (n.get("stepType"), n.get("reason")), "OPEN",
             "At quest %d seq %s record the scene the client requests for the actor" % (qid, n.get("sequence")))
    qbs = [b["questBattleId"] if isinstance(b, dict) else b for b in (mq.get("questBattles") or [])]
    qbs = sorted({x for x in qbs} | set(scenes.get("questBattleIds") or []))
    for b in qbs:
        need("quest-battle", "QuestBattle id %d" % b)
    for ins in dq.get("instances", []):
        need("instance-duty", "instance %s" % ins.get("name"))
    # previous quests
    pid = {x["questId"] for x in playable}
    prev = dq["requirements"]["previous"]
    return steps_out, gates, tokens, qbs, prev, pid


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    repo = Path(a.repo)
    out = Path(a.out)
    if str(out.resolve()).startswith(str((repo / "data").resolve())) or str(out.resolve()).startswith(str(repo.resolve())):
        raise SystemExit("--out must be outside the repo tree (scratch)")
    out.mkdir(parents=True, exist_ok=True)
    sh = Sheets(repo)
    status = jload(repo / "work/codex/arr-base/quest-status.json")
    sel = sorted((x for x in status if re.search("等待前端能力|前端及規則能力清單缺", x.get("reason") or "")), key=lambda x: x["id"])
    chosen = [x for i, x in enumerate(sel) if i % 4 == 2]
    defs = {q["questId"]: q for q in jload(repo / Q / "definitions-e25d.json")["quests"]}
    mq_all = {}
    for f in ("msq-arr.json", "class-ROG-NIN.json"):
        for q in jload(repo / Q / f)["quests"]:
            mq_all.setdefault(q["questId"], q)
    pj = jload(repo / Q / "playable.json")
    playable = {x["questId"]: x for x in pj["quests"]}
    front, host = served_tokens(repo)
    served_all = sorted(set(front) | set(host))
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    intro = {q["questId"]: q for q in jload(repo / Q / "intro-tour.json")["quests"]}
    reg = OrderedDict([("schema", "e27-gap-cap-3-register/1"), ("lane", LANE), ("enabled", False), ("baseHead", head),
                       ("note", "Inert: nothing here is read by any loader. registered = quests with no required token outside the served lists AND no OPEN data gate (none expected). "
                                "blocked = everything else; each file lists exact tokens and gates. Nothing is client-verified."),
                       ("selection", {"source": "work/codex/arr-base/quest-status.json", "predicate": SELECT_PREDICATE,
                                      "matchedCount": len(sel), "slice": "index % 4 == 2", "sliceIds": [x["id"] for x in chosen]}),
                       ("servedFront", front), ("servedHost", host), ("covered", []), ("registered", []), ("blocked", []), ("alreadyListed", [])])
    for x in chosen:
        qid = x["id"]
        if qid in COVERED:
            reg["covered"].append({"questId": qid, "name": x["name"], "lane": COVERED[qid]})
            continue
        dq, mq = defs[qid], mq_all[qid]
        scenes = jload(repo / Q / "scenes" / ("%d.json" % qid))
        steps, gates, tokens, qbs, prev, pid = build_one(repo, sh, qid, dq, mq, scenes, pj["quests"], x, served_all)
        qrow = sh.named("Quest", [qid])[qid]
        trial_p = repo / Q / "trial" / ("%d.json" % qid)
        listed = {"playableJson": qid in playable, "playableCapabilities": (playable.get(qid) or {}).get("capabilities"),
                  "trialFile": (Q + "/trial/%d.json" % qid) if trial_p.exists() else None,
                  "trialFileTrackedAtHead": tracked(repo, Q + "/trial/%d.json" % qid) if trial_p.exists() else None,
                  "trialCapabilities": jload(trial_p).get("capabilities") if trial_p.exists() else None}
        # quest battles
        qbd = []
        if qbs:
            tt = sh.named("TerritoryType", range(0, 1500)) if False else None
            import common as C
            tall = C.S.read(C.EXD, "TerritoryType", C.SCHEMAS["TerritoryType"])
            for b in qbs:
                qb = sh.named("QuestBattle", [b]).get(b)
                terr = sorted(k for k, v in tall.items() if v.get("QuestBattle") == b)
                qbd.append({"questBattleId": b, "sheetRow": qb is not None, "territoryIds": terr,
                            "territoryNames": [tall[k].get("Name") for k in terr],
                            "dataFile": (("data/original-client/quest-battles/%d.json" % b) if (repo / "data/original-client/quest-battles" / ("%d.json" % b)).exists() else None),
                            "dataFileTrackedAtHead": tracked(repo, "data/original-client/quest-battles/%d.json" % b),
                            "e27Lane": "qb-4 holds qb-%d.json in its patch (not at HEAD)" % b if b in (95,) else None,
                            "enemyNames": "OPEN: no local source binds BNpcName to the battle placements (see quest-battles/%d.json)" % b,
                            "label": "MEASURED QuestBattle + TerritoryType sheets"})
        for b in qbd:
            gates.append({"id": "qb-battle", "seq": None, "kind": "quest battle %d" % b["questBattleId"],
                          "detail": "QuestBattle %d territories %s: entry/leave/result path (wp-quest-battle.md) and enemy BNpcName bindings are not served; %s" % (
                              b["questBattleId"], b["territoryIds"], b["enemyNames"]),
                          "label": "OPEN", "shortestLiveMeasurement": "Say Yes at the quest-battle prompt of quest %d, log the zone-in packets, fight, and the return and step advance (OF_QUEST_BATTLE=instance live list)" % qid})
        insd = []
        for ins in dq.get("instances", []):
            cid = ins.get("cfcId")
            cfc = sh.named("ContentFinderCondition", [cid]).get(cid)
            insd.append({"cfcId": cid, "name": ins.get("name"), "sheetName": cfc and cfc["Name"], "territoryId": cfc and cfc["TerritoryType"],
                         "levelRequired": cfc and cfc["ClassJobLevelRequired"],
                         "dutyFile": "data/original-client/duties/cfc-%d.json" % cid,
                         "dutyFileTrackedAtHead": tracked(repo, "data/original-client/duties/cfc-%d.json" % cid),
                         "dutyFileOnDisk": (repo / "data/original-client/duties" / ("cfc-%d.json" % cid)).exists(),
                         "label": "MEASURED ContentFinderCondition sheet"})
        # attune cross-check against the intro tour table
        introd = None
        if qid in intro:
            r = intro[qid]
            av = sh.level(r["aetheryte"]["instanceId"])
            introd = {"row": r, "aetheryteLevelRow": snap(sh, r["aetheryte"]["instanceId"]),
                      "aetheryteLevelIsAetheryte": bool(av and av["Type"] == 12 and av["Object"] == r["aetheryte"]["aetheryteId"] and av["Territory"] == r["aetheryte"]["territoryId"]),
                      "guildName": sh.enpc(r["guild"]["enpcBaseId"]), "merchantName": sh.enpc(r["merchant"]["enpcBaseId"]),
                      "itemName": sh.event_item(r["item"]["eventItemId"]), "servedBy": "work/original-client-run/intro_tour.py behind OF_QUEST_INTRO=1 (default off)",
                      "label": "MEASURED sheets; scene numbers per intro-tour.json labels"}
            gate_msg = "aetheryte handler the client sends at seq 1, NpcTrade answer carrier and FadeOut flags are OPEN (intro-tour.json labels)"
            gates.append({"id": "attune-carrier", "seq": 1, "kind": "attune / trade carrier", "detail": gate_msg, "label": "OPEN",
                          "shortestLiveMeasurement": "Accept quest %d, touch the aetheryte, then the guild NPC, then trade at the merchant; log handler ids, the NpcTrade return and the screen after scene %s (work/e26/live/intro.md)" % (qid, r["scenes"]["tradeOk"])})
        steps_ids = [s["seq"] for s in steps]
        if qid == 65905:
            gates.append({"id": "step-type", "seq": 2, "kind": "instance-entry typing suspect",
                          "detail": "seq 2 '前往石之家' (todo 'Go to the Rising Stones') is typed instance-entry by the generator, but its interaction is a talk with 穆恩布瑞達 (scene 4); seq 3/4 are the duty entries. The type is not confirmed",
                          "label": "INFERRED", "shortestLiveMeasurement": "At quest 65905 seq 2 note whether the objective is a walk/zone to the Rising Stones or a duty entry, and what the client sends"})
            gates.append({"id": "duty-entry", "seq": 3, "kind": "duty entry and result", "detail": "CFC 84 entry, final-boss result binding and return are owned by lane duty-3 (cfc-84.json, result-contracts/84.json); not served for quest steps 3/4",
                          "label": "OPEN", "shortestLiveMeasurement": "Enter 那布里亞勒斯討伐戰 from quest 65905 seq 3, kill the boss, log the quest step advance and the zone back (E27 duty live list)"})
        chain = [p for p in prev if p not in pid]
        if chain:
            gates.append({"id": "prerequisite", "seq": None, "kind": "previous quest not playable", "detail": "previous %s not in playable.json: reachable only with /say questgrant (test aid)" % chain,
                          "label": "MEASURED (playable.json)", "blocking": False, "shortestLiveMeasurement": "none: use questgrant %s then offer %d" % (chain, qid)})
        toks = OrderedDict((k, tokens[k]) for k in sorted(tokens))
        closed = [t for t in toks if t not in served_all]
        d = OrderedDict()
        d["schema"] = "e27-gap-cap-3-quest/1"
        d["enabled"] = False
        d["registered"] = False
        d["live"] = False
        d["questId"] = qid
        d["name"] = dq["name"]
        d["nativeId"] = dq["nativeId"]
        d["level"] = dq["level"]
        d["kind"] = x["kind"]
        d["selectionReason"] = x["reason"]
        d["alreadyListed"] = listed
        d["questSheet"] = {"name": qrow["Name"], "id": qrow["Id"], "gil": qrow["GilReward"], "expFactor": qrow["ExpFactor"],
                           "previous": [qrow["PreviousQuest[%d]" % i] for i in range(3) if qrow.get("PreviousQuest[%d]" % i)],
                           "classJobLevel0": qrow["ClassJobLevel[0]"], "classJobCategory0": qrow["ClassJobCategory0"],
                           "label": "MEASURED Quest sheet"}
        d["requirements"] = dq["requirements"]
        d["issuer"] = dq["issuer"]
        d["receiver"] = dq["receiver"]
        d["rewards"] = {"definition": dq["rewards"],
                        "itemNames": [{"itemId": i["itemId"], "name": i["name"], "sheetName": sh.item(i["itemId"])} for i in dq["rewards"].get("items", []) + dq["rewards"].get("optionalItems", [])],
                        "label": "MEASURED Quest + Item sheets"}
        d["steps"] = steps
        d["eventItems"] = [{"sequence": e["sequence"], "items": [dict(i, sheetName=sh.event_item(i["eventItemId"])) for i in e["items"]]} for e in scenes.get("eventItemVars", [])]
        d["questBattles"] = qbd
        d["instances"] = insd
        d["introTour"] = introd
        d["sceneSource"] = {"file": Q + "/scenes/%d.json" % qid, "readiness": scenes.get("readiness"), "unusedScenes": scenes.get("unusedScenes"),
                            "noScene": scenes.get("noScene"), "label": "client-lua-static (scenes) + INFERRED (alignment)"}
        d["listenersRaw"] = mq.get("listenerParamsRaw")
        d["capabilitiesInDefinition"] = list(dq.get("capabilities", []))
        d["capabilitiesRequired"] = toks
        d["capabilitiesUnderTaggedInDefinition"] = sorted(set(toks) - set(dq.get("capabilities", [])))
        d["servedTokensNow"] = served_all
        d["closedTokens"] = closed
        d["gates"] = gates
        d["definition"] = dq
        (out / ("%d.json" % qid)).write_bytes((json.dumps(d, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        reg["blocked"].append({"questId": qid, "name": dq["name"], "level": dq["level"], "file": "e27-gap-cap-3/%d.json" % qid,
                               "requiredTokens": sorted(toks), "closedTokens": closed, "gateIds": sorted({g["id"] for g in gates if g.get("blocking", True)}),
                               "dataGateCount": len([g for g in gates if g.get("blocking", True)])})
        if listed["playableJson"] or listed["trialFile"]:
            reg["alreadyListed"].append({"questId": qid, "playableJson": listed["playableJson"], "playableCapabilities": listed["playableCapabilities"],
                                         "trialFile": listed["trialFile"], "trialCapabilities": listed["trialCapabilities"],
                                         "installWith": "capabilities = capabilitiesRequired of this file (the existing list may under-tag)"})
    (out / "register.json").write_bytes((json.dumps(reg, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    print("wrote", len(reg["blocked"]), "quests,", len(reg["covered"]), "covered ->", out)


if __name__ == "__main__":
    main()
