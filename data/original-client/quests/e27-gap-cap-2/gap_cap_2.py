#!/usr/bin/env python3
"""E27 lane gap-cap-2: capability-closed quest registration data (generator and checker).

Usage (from anywhere; -I -B -X utf8 recommended):
  gap_cap_2.py build --root <repo> --out <dir>      writes <id>.json and register.json to <dir>
  gap_cap_2.py check --root <repo> [--dir <dir>]    validates every entry against the local TC sheets
  gap_cap_2.py check --root <repo> --selftest       corrupts copies of an entry in memory; each must fail

Read-only: the tool never writes anywhere except --out. Sheets: the installed TC named_tables exd, validated against the
R10 schema header hashes (same check as tools/job_audit/build_job_trials style readers).
"""
import argparse
import copy
import glob
import hashlib
import json
import re
import sys
from pathlib import Path

ASSETS = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SCHEMA = Path("D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema")
LANE = "gap-cap-2"
SCHEMA_ID = "e27-gap-cap-2-quest/1"
# slice: unresolved entries whose reason names a missing capability, sorted by id, index % 4 == 1 (84 entries -> 21)
SLICE_IDS = [65584, 65620, 65646, 65681, 65781, 65899, 65917, 65956, 65983, 66079, 66105, 66274, 66345, 66386,
             66538, 66594, 66616, 66624, 66633, 66897, 69409]
# covered by a definition file in another lane's patch (checked 2026-12-12): not duplicated here
COVERED = {
    65584: "class-CNJ: data/original-client/quests/e27-class-CNJ/65584.json (status held, corrected capabilities)",
    66594: "job-PLD: data/original-client/quests/e27-job-PLD/66594.json",
    66616: "job-WHM: data/original-client/quests/e27-job-WHM/66616.json",
    66624: "job-BRD: data/original-client/quests/e27-job-BRD/66624.json",
    66633: "job-SCH: data/original-client/quests/e27-job-SCH/66633.json (also already in playable.json)",
}
# already listed in playable.json (closed there by capability): a second definition would collide, findings only
IN_PLAYABLE = {66079, 66105, 66633}
SERVED_FALLBACK = {"guild-join", "scene-zone-move", "hand-over", "cutscene"}
TOKENS = ["attune", "emote", "event-enemies", "eobj-interact", "hand-over-multi", "instance-duty", "quest-battle"]
EOBJ_STEP_TYPES = {"interact-eobj", "wait-at-location", "investigate", "enter-area"}
POS_TOL = 0.01


def repo_default():
    return Path(__file__).resolve().parents[4]


# ---------------------------------------------------------------- sheets
class Sheets:
    def __init__(self, root):
        sys.path.insert(0, str(Path(root) / "tools/job_audit"))
        from local_excel import read_sheet
        self.read_sheet = read_sheet
        self.cache = {}
        self.headers = {}

    def table(self, name, keys, ids=None):
        layout = json.loads((SCHEMA / (name + ".json")).read_bytes())
        h = hashlib.sha256((ASSETS / (name + ".exh")).read_bytes()).hexdigest()
        if h != layout["header_sha256"]:
            raise ValueError("EXH differs from the R10 schema header: " + name)
        fields = {f["name"]: f for f in layout["fields"] if f["name"] in keys}
        if fields.keys() != set(keys):
            raise ValueError((name, sorted(set(keys) - fields.keys())))
        sheet = self.read_sheet(ASSETS, name, row_ids=None if ids is None else set(ids),
                                source_columns={f["original_index"] for f in fields.values()})
        phys = {c["sourceColumn"]: c for c in sheet.columns}
        mp = {}
        for k, f in fields.items():
            c = phys[f["original_index"]]
            if (c["offset"], c["type"]) != (f["original_offset"], f["original_type_code"]):
                raise ValueError(("column layout", name, k))
            mp[k] = c["name"]
        self.headers[name] = h
        return {i: {k: d[v] for k, v in mp.items()} for i, d in sheet.rows.items()}

    def level(self):
        if "Level" not in self.cache:
            self.cache["Level"] = self.table("Level", ["X", "Y", "Z", "Yaw", "Radius", "Object", "EventId", "Map",
                                                       "Territory", "Type"])
        return self.cache["Level"]

    def one(self, name, col, row):
        key = (name, col)
        if key not in self.cache:
            self.cache[key] = self.table(name, [col])
        r = self.cache[key].get(row)
        return None if r is None else r[col]

    def quest(self, qid):
        key = ("Quest", qid)
        if key in self.cache:
            return self.cache[key]
        keys = ["Name", "Id", "IssuerStart", "TargetEnd", "InstanceContentJoin", "PreviousQuestJoin", "ClassJobLevel[0]"]
        keys += ["PreviousQuest[%d]" % i for i in range(3)] + ["InstanceContent[%d]" % i for i in range(3)]
        for i in range(50):
            keys += ["QuestParams[%d].ScriptInstruction" % i, "QuestParams[%d].ScriptArg" % i]
        lf = ["Listener", "ConditionValue", "Behavior", "ActorSpawnSeq", "ActorDespawnSeq", "QuestUInt8A", "ConditionType"]
        for i in range(64):
            keys += ["QuestListenerParams[%d].%s" % (i, f) for f in lf]
        r = self.table("Quest", keys, [qid]).get(qid)
        if r is None:
            self.cache[key] = None
            return None
        out = {"name": r["Name"], "id": r["Id"], "issuer": r["IssuerStart"], "target": r["TargetEnd"],
               "previous": sorted(r["PreviousQuest[%d]" % i] for i in range(3) if r["PreviousQuest[%d]" % i]),
               "previousJoin": r["PreviousQuestJoin"], "instanceContent": [r["InstanceContent[%d]" % i] for i in range(3)
                                                                          if r["InstanceContent[%d]" % i]],
               "instanceContentJoin": r["InstanceContentJoin"], "classJobLevel0": r["ClassJobLevel[0]"],
               "params": [(r["QuestParams[%d].ScriptInstruction" % i], r["QuestParams[%d].ScriptArg" % i])
                          for i in range(50) if r["QuestParams[%d].ScriptInstruction" % i]],
               "listeners": []}
        for i in range(64):
            if r["QuestListenerParams[%d].Listener" % i]:
                out["listeners"].append(dict(index=i, **{f: r["QuestListenerParams[%d].%s" % (i, f)] for f in lf}))
        self.cache[key] = out
        return out

    def quest_battles(self):
        if "QB" not in self.cache:
            t = self.table("QuestBattle", ["Quest"])
            by = {}
            for k, v in t.items():
                if v["Quest"]:
                    by.setdefault(v["Quest"], []).append(k)
            self.cache["QB"] = by
        return self.cache["QB"]


# ---------------------------------------------------------------- helpers
def load(root, rel):
    return json.loads((Path(root) / rel).read_text("utf-8"))


def served_sets(root):
    py, cs = None, None
    try:
        t = (Path(root) / "work/original-client-run/event_flow.py").read_text("utf-8")
        m = re.search(r"^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", t, re.M)
        py = set(re.findall(r"'([a-z-]+)'", m.group(1))) if m else None
    except OSError:
        pass
    try:
        t = (Path(root) / "src/Reimagined.Runs/ClientQuests.cs").read_text("utf-8")
        m = re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>[^{]*\{([^}]*)\}", t)
        cs = set(re.findall(r'"([a-z-]+)"', m.group(1))) if m else None
    except OSError:
        pass
    return py, cs


def close(a, b):
    return abs(a - b) <= POS_TOL


def pos_ok(lv, pos):
    return pos is not None and close(lv["X"], pos[0]) and close(lv["Y"], pos[1]) and close(lv["Z"], pos[2])


def derive_tokens(entry, qs, qbs, base):
    """capability tokens from step content, the Quest sheet listeners and the QuestBattle sheet. Returns {token: [why]}"""
    why = {}

    def add(t, w):
        why.setdefault(t, [])
        if w not in why[t]:
            why[t].append(w)

    for t in base:
        add(t, "definitions-e25d capabilities (kept; a definition token is never dropped)")
    for s in entry["steps"]:
        sq, ty = s["seq"], s["type"]
        if ty in EOBJ_STEP_TYPES or s.get("targetEobj") or s.get("areaRows"):
            add("eobj-interact", "seq %s: step type %s / targetEobj %s (E24 rule: object and location steps)" %
                (sq, ty, [e.get("eobjId", e.get("eobjBaseId")) for e in s.get("targetEobj", [])]))
        for it in s.get("interactions", []):
            if it.get("trigger") == "interact-eobj":
                add("eobj-interact", "seq %s: scene interaction trigger interact-eobj" % sq)
        if ty == "quest-battle" or any(it.get("startsQuestBattle") for it in s.get("interactions", [])):
            add("quest-battle", "seq %s: step type quest-battle / interaction starts a quest battle" % sq)
        if ty == "instance-entry":
            add("instance-duty", "seq %s: step type instance-entry" % sq)
        if ty == "deliver-item":
            add("hand-over", "seq %s: deliver-item" % sq)
        if ty == "attune-aetheryte":
            add("attune", "seq %s: attune-aetheryte" % sq)
        if ty == "use-emote":
            add("emote", "seq %s: use-emote" % sq)
        for k in s.get("kills", []):
            if k.get("eventEnemy") or (k.get("counter") is None and k.get("qty") == 0):
                add("event-enemies", "seq %s: kill of %s is an event enemy (Level-row listener, ToDo 255)" % (sq, k.get("name")))
    if entry.get("questBattles"):
        add("quest-battle", "definitions questBattles %s" % [b.get("questBattleId") for b in entry["questBattles"]])
    if qbs.get(entry["questId"]):
        add("quest-battle", "QuestBattle sheet rows %s link to this quest (MEASURED)" % qbs[entry["questId"]])
    if entry.get("instances"):
        add("instance-duty", "instances %s (Quest.INSTANCEDUNGEON / InstanceContent); a duty entry step is %s" %
            ([i["cfcId"] for i in entry["instances"]],
             "present" if any(s["type"] == "instance-entry" for s in entry["steps"]) else "ABSENT (token kept conservatively, INFERRED)"))
    # listeners: an EObj listener (base id 2000000..2999999, ConditionType 0) that spawns at a step needs the click path;
    # a ConditionType 3 listener is an event enemy placed by a Level row.
    for l in qs["listeners"]:
        if l["ConditionType"] == 3 and l["Listener"] < 5000000 and l["QuestUInt8A"] in (5, 9, 10):
            add("event-enemies", "Quest listener %d: BNpcBase %d, Level row %d, spawn seq %d (MEASURED)" %
                (l["index"], l["Listener"], l["ConditionValue"], l["ActorSpawnSeq"]))
        if l["ConditionType"] == 0 and 2000000 <= l["Listener"] < 3000000:
            add("eobj-interact", "Quest listener %d: EObj %d spawns at seq %d (MEASURED)" %
                (l["index"], l["Listener"], l["ActorSpawnSeq"]))
    return why


# ---------------------------------------------------------------- verification (shared by build and check)
def verify(entry, sh):
    """Re-derive every checkable fact from the sheets. Returns (checks, fails). check = {id,result,label,detail}"""
    checks = []

    def rec(cid, ok, label, detail):
        checks.append({"id": cid, "result": "PASS" if ok else "FAIL", "label": label, "detail": detail})

    qid = entry["questId"]
    qs = sh.quest(qid)
    if qs is None:
        rec("quest-row", False, "MEASURED", "Quest sheet has no row %d" % qid)
        return checks
    rec("quest-name", qs["name"] == entry["name"], "MEASURED Quest[%d].Name" % qid, "%r" % qs["name"])
    rec("quest-native-id", qs["id"] == entry["nativeId"], "MEASURED Quest.Id", qs["id"])
    rec("quest-issuer", qs["issuer"] == entry["issuer"]["enpcBaseId"], "MEASURED Quest.IssuerStart", qs["issuer"])
    rec("quest-receiver", qs["target"] == entry["receiver"]["enpcBaseId"], "MEASURED Quest.TargetEnd", qs["target"])
    rec("quest-previous", qs["previous"] == sorted(entry["requirements"]["previous"]), "MEASURED Quest.PreviousQuest",
        qs["previous"])
    rec("quest-level", qs["classJobLevel0"] == entry["level"], "MEASURED Quest.ClassJobLevel[0]", qs["classJobLevel0"])
    lv = sh.level()
    # NPC targets
    refs = [("issuer", entry["issuer"]), ("receiver", entry["receiver"])]
    for s in entry["steps"]:
        for i, t in enumerate(s["targetEnpc"]):
            refs.append(("seq%s.targetEnpc[%d]" % (s["seq"], i), t))
    for extra in entry.get("e27", {}).get("resolvedPlacements", []):
        if extra["kind"] == "enpc":
            refs.append(("resolved:%s" % extra["id"], {"enpcBaseId": extra["id"], "name": extra["name"],
                                                       "territoryId": extra["territoryId"], "levelRow": extra["levelRow"],
                                                       "position": extra["position"]}))
    for where, t in refs:
        nm = sh.one("ENpcResident", "Singular", t["enpcBaseId"])
        rec("enpc-name:%s" % where, nm == t["name"], "MEASURED ENpcResident[%d].Singular" % t["enpcBaseId"], "%r" % nm)
        if t.get("levelRow") is not None:
            r = lv.get(t["levelRow"])
            ok = bool(r) and r["Type"] == 8 and r["Object"] == t["enpcBaseId"] and r["Territory"] == t["territoryId"] \
                and pos_ok(r, t["position"])
            rec("enpc-level:%s" % where, ok, "MEASURED Level[%d]" % t["levelRow"],
                "type %s object %s territory %s" % (r and r["Type"], r and r["Object"], r and r["Territory"]))
    # kills / event enemies
    for s in entry["steps"]:
        for i, k in enumerate(s["kills"]):
            w = "seq%s.kill[%d]" % (s["seq"], i)
            nm = sh.one("BNpcName", "Singular", k["bnpcNameId"])
            rec("bnpcname:%s" % w, nm == k["name"], "MEASURED BNpcName[%d].Singular" % k["bnpcNameId"], "%r" % nm)
            ee = k.get("eventEnemy")
            if ee:
                r = lv.get(ee["levelRow"])
                p = ee["placement"]
                ok = bool(r) and r["Type"] == 9 and r["Object"] == k["bnpcBaseId"] and r["Territory"] == p["territoryId"] \
                    and pos_ok(r, p["position"])
                rec("event-enemy-level:%s" % w, ok, "MEASURED Level[%d] (Type 9, Object = BNpcBase)" % ee["levelRow"],
                    "type %s object %s" % (r and r["Type"], r and r["Object"]))
                hit = [l for l in qs["listeners"] if l["ConditionType"] == 3 and l["ConditionValue"] == ee["levelRow"]
                       and l["Listener"] == k["bnpcBaseId"]]
                rec("event-enemy-listener:%s" % w, bool(hit), "MEASURED Quest.QuestListenerParams",
                    "spawn %s despawn %s" % (hit and hit[0]["ActorSpawnSeq"], hit and hit[0]["ActorDespawnSeq"]))
        for i, e in enumerate(s["targetEobj"]):
            base = e.get("eobjId", e.get("eobjBaseId"))
            w = "seq%s.eobj[%d]" % (s["seq"], i)
            if e.get("name"):
                nm = sh.one("EObjName", "Singular", base)
                rec("eobjname:%s" % w, nm == e["name"], "MEASURED EObjName[%d].Singular" % base, "%r" % nm)
            if e.get("levelRow") is not None:
                r = lv.get(e["levelRow"])
                ok = bool(r) and r["Type"] == 45 and r["Object"] == base and (e.get("territoryId") in (None, r["Territory"]))
                rec("eobj-level:%s" % w, ok, "MEASURED Level[%d] (Type 45, Object = EObj base)" % e["levelRow"],
                    "type %s object %s" % (r and r["Type"], r and r["Object"]))
    for extra in entry.get("e27", {}).get("resolvedPlacements", []):
        if extra["kind"] == "eobj":
            r = lv.get(extra["levelRow"])
            ok = bool(r) and r["Type"] == 45 and r["Object"] == extra["id"] and r["Territory"] == extra["territoryId"] \
                and pos_ok(r, extra["position"])
            rec("resolved-eobj-level:%s" % extra["id"], ok, "MEASURED Level[%d]" % extra["levelRow"],
                "type %s object %s" % (r and r["Type"], r and r["Object"]))
            if extra.get("name"):
                nm = sh.one("EObjName", "Singular", extra["id"])
                rec("resolved-eobjname:%s" % extra["id"], nm == extra["name"], "MEASURED EObjName", "%r" % nm)
    # instances
    for inst in entry.get("instances", []):
        nm = sh.one("ContentFinderCondition", "Name", inst["cfcId"])
        rec("cfc-name:%s" % inst["cfcId"], nm == inst["name"], "MEASURED ContentFinderCondition.Name", "%r" % nm)
        tt = sh.one("ContentFinderCondition", "TerritoryType", inst["cfcId"])
        rec("cfc-territory:%s" % inst["cfcId"], tt == inst["territoryId"], "MEASURED ContentFinderCondition.TerritoryType", tt)
    # quest-battle links
    for b in entry.get("questBattles", []):
        rows = sh.quest_battles()
        rec("qb-link:%s" % b["questBattleId"], qid in rows and b["questBattleId"] in rows[qid], "MEASURED QuestBattle.Quest",
            rows.get(qid))
    # capability derivation must reproduce the stored token list
    cap = entry.get("e27", {}).get("capabilities", {})
    why = derive_tokens(entry, qs, sh.quest_battles(), cap.get("definition", []))
    rec("capability-derivation", cap.get("derived") == sorted(why) and entry["capabilities"] == sorted(why),
        "re-derived from steps, listeners, QuestBattle sheet",
        "stored %s entry %s derived %s" % (cap.get("derived"), entry["capabilities"], sorted(why)))
    # event-enemy members from the Quest listeners (MEASURED) against Level rows and the project spawn groups
    for m in entry.get("e27", {}).get("killMembers", []):
        r = lv.get(m["levelRow"])
        ok = bool(r) and r["Type"] == 9 and r["Object"] == m["bnpcBaseId"] and r["Territory"] == m["territoryId"] \
            and pos_ok(r, m["position"])
        hit = [l for l in qs["listeners"] if l["ConditionType"] == 3 and l["ConditionValue"] == m["levelRow"]
               and l["Listener"] == m["bnpcBaseId"] and l["ActorSpawnSeq"] == m["spawnSeq"] and l["ActorDespawnSeq"] == m["despawnSeq"]]
        rec("kill-member:%d" % m["levelRow"], ok and bool(hit), "MEASURED Level + Quest listener",
            "type %s object %s listener %s" % (r and r["Type"], r and r["Object"], bool(hit)))
    for m in entry.get("e27", {}).get("rangeListeners", []):
        r = lv.get(m["levelRow"])
        ok = bool(r) and r["Type"] == m["levelType"] and r["Territory"] == m["territoryId"] and pos_ok(r, m["position"])
        rec("range-listener:%d" % m["levelRow"], ok, "MEASURED Level + Quest listener", "type %s" % (r and r["Type"]))
    for row in entry.get("e27", {}).get("questBattleSheetRows", []):
        qb = sh.quest_battles()
        rec("qb-sheet:%d" % row["questBattle"], row["questBattle"] in qb.get(qid, []), "MEASURED QuestBattle.Quest", qb.get(qid))
    for link in entry.get("e27", {}).get("instanceLinks", []):
        ids = {i["cfcId"] for i in entry.get("instances", [])}
        c = sh.one("InstanceContent", "ContentFinderCondition", link["arg"]) if link["arg"] >= 20000 else link["arg"]
        rec("instance-link:%d" % link["arg"], c == link["contentFinderCondition"] and c in ids,
            "MEASURED Quest script %s -> InstanceContent/ContentFinderCondition" % link["instruction"], c)
    for ic in entry.get("e27", {}).get("questInstanceContentLinks", []):
        ids = {i["cfcId"] for i in entry.get("instances", [])}
        c = sh.one("InstanceContent", "ContentFinderCondition", ic["instanceContent"])
        rec("quest-instance-content:%d" % ic["instanceContent"], c == ic["contentFinderCondition"] and c in ids,
            "MEASURED Quest.InstanceContent -> InstanceContent.ContentFinderCondition", c)
    return checks


# ---------------------------------------------------------------- build
MEASURE = {
    "event-enemies": "quest %(q)s seq %(s)s: stand at the listed Level-row position(s), watch (1) whether the client spawns the enemy at all "
                     "(name tag text must equal %(names)s), (2) the packet that follows its death, (3) the despawn at seq 255.",
    "eobj-interact": "quest %(q)s seq %(s)s: with the quest active walk to the EObj position(s) and click; capture the raw IPC line from the click to "
                     "the next server packet and the SCENEPROBE start line (procedure work/e26/live/eobj-install.md, OF_SCENE_PROBE=1).",
    "quest-battle": "quest %(q)s seq %(s)s: reach the quest-battle prompt; watch the answer after Yes and the director packets (0x8006) "
                    "(procedure work/e26/specs/wp-quest-battle.md).",
    "instance-duty": "quest %(q)s seq %(s)s: enter the duty from the quest NPC or Duty Finder; watch the duty entry packet and what ends the "
                     "fight (duty lane contract data/original-client/duties/result-contracts/<cfc>.json).",
    "attune": "quest %(q)s seq %(s)s: touch the aetheryte named in the ToDo; watch whether the client sends the attune event and whether "
              "the step advances.",
    "hand-over": "quest %(q)s seq %(s)s: trade window answer ([] cancel / [1] confirm) and the event item shown (OF_QUEST_ALLOW_HANDOVER=1).",
}


def build_entry(root, qid, D, scenes, ready, spawn, killb, sh, served):
    d = copy.deepcopy(D[qid])
    qs = sh.quest(qid)
    qbs = sh.quest_battles()
    lv = sh.level()
    original_caps = list(d["capabilities"])
    why = derive_tokens(d, qs, qbs, original_caps)
    derived = sorted(why)
    unserved = sorted(set(derived) - served)
    d["capabilities"] = derived
    e = {
        "lane": LANE, "schema": SCHEMA_ID, "status": "closed", "registrable": False,
        "note": "engineering data, nothing was played in the client; closed until every token in requiresCapabilities is served "
                "(event_flow.SUPPORTED_CAPABILITIES and QuestCatalog.FrontServedCapabilities)",
        "source": "data/original-client/quests/definitions-e25d.json quest object (steps, ids, names unchanged); "
                  "capabilities re-derived by this lane",
        "requiresCapabilities": unserved,
        "capabilities": {"definition": original_caps, "derived": derived,
                         "added": sorted(set(derived) - set(original_caps)),
                         "removedFromDefinition": sorted(set(original_caps) - set(derived)),
                         "why": {k: why[k] for k in derived}},
        "inPlayable": qid in IN_PLAYABLE,
    }
    # --- placements for targets the definition left unplaced
    resolved, open_items = [], []
    wanted_enpc = {}
    wanted_eobj = {}
    for s in d["steps"]:
        for t in s["targetEnpc"]:
            if t.get("levelRow") is None:
                wanted_enpc[t["enpcBaseId"]] = (s["seq"], t.get("name"))
        for x in s["targetEobj"]:
            base = x.get("eobjId", x.get("eobjBaseId"))
            if x.get("levelRow") is None:
                wanted_eobj[base] = s["seq"]
    script_args = {a for _, a in qs["params"]}
    for base, (sq, nm) in sorted(wanted_enpc.items()):
        rows = [(k, v) for k, v in lv.items() if v["Object"] == base and v["Type"] == 8]
        sheet_name = sh.one("ENpcResident", "Singular", base)
        if len(rows) == 1:
            k, v = rows[0]
            resolved.append({"kind": "enpc", "id": base, "name": sheet_name, "seq": sq, "levelRow": k,
                             "territoryId": v["Territory"], "position": [round(v["X"], 3), round(v["Y"], 3), round(v["Z"], 3)],
                             "evidence": "MEASURED Level row with Object == ENpcBase (the only one in the sheet)",
                             "binding": "MEASURED Quest script ACTOR argument names this ENpcBase" if base in script_args
                             else "INFERRED"})
        else:
            open_items.append({"id": "enpc-unplaced:%d" % base, "text": "ENpc %d %r seq %s: %d Level rows" % (base, sheet_name, sq, len(rows)),
                               "measure": "find where the NPC stands while seq %s is active" % sq})
    for base, sq in sorted(wanted_eobj.items()):
        rows = [(k, v) for k, v in lv.items() if v["Object"] == base and v["Type"] == 45]
        nm = sh.one("EObjName", "Singular", base) or None
        if len(rows) == 1:
            k, v = rows[0]
            resolved.append({"kind": "eobj", "id": base, "name": nm, "seq": sq, "levelRow": k, "territoryId": v["Territory"],
                             "position": [round(v["X"], 3), round(v["Y"], 3), round(v["Z"], 3)],
                             "radius": v["Radius"],
                             "evidence": "MEASURED Level row with Object == EObj base (the only one in the sheet)",
                             "binding": "MEASURED Quest script argument names this Level row" if k in script_args else
                             "MEASURED Quest listener names this EObj" if any(l["Listener"] == base for l in qs["listeners"])
                             else "INFERRED"})
        else:
            open_items.append({"id": "eobj-unplaced:%d" % base, "text": "EObj %d seq %s: %d Level rows (type 45)" % (base, sq, len(rows)),
                               "measure": "locate the object while seq %s is active" % sq})
    e["resolvedPlacements"] = resolved
    # --- listeners (MEASURED)
    e["questListeners"] = qs["listeners"]
    e["questScriptParams"] = [{"instruction": a, "arg": b} for a, b in qs["params"]]
    # --- event enemies as the Quest sheet lists them (one row per Level-row member; the definition repeats the same name per member)
    members, ranges = [], []
    spawn_rows = {}
    for g in spawn["groups"]:
        if g["questId"] == qid:
            for p_ in g["placements"]:
                spawn_rows.setdefault(p_["levelRow"], p_)
    for l in qs["listeners"]:
        if l["ConditionType"] == 3 and l["Listener"] < 5000000:
            r = lv.get(l["ConditionValue"])
            if r is None:
                continue
            sp = spawn_rows.get(l["ConditionValue"])
            members.append({"levelRow": l["ConditionValue"], "bnpcBaseId": l["Listener"], "territoryId": r["Territory"],
                            "position": [round(r["X"], 3), round(r["Y"], 3), round(r["Z"], 3)], "radius": r["Radius"],
                            "spawnSeq": l["ActorSpawnSeq"], "despawnSeq": l["ActorDespawnSeq"],
                            "inProjectSpawnGroups": bool(sp),
                            "projectSpawnGroupPositionMatches": bool(sp) and pos_ok(r, sp["position"]),
                            "evidence": "MEASURED Quest listener (ConditionType 3) + Level row (Type 9, Object = BNpcBase)"})
        elif l["ConditionType"] == 3:
            r = lv.get(l["ConditionValue"])
            if r is not None:
                ranges.append({"levelRow": l["ConditionValue"], "listener": l["Listener"], "levelType": r["Type"],
                               "territoryId": r["Territory"], "position": [round(r["X"], 3), round(r["Y"], 3), round(r["Z"], 3)],
                               "radius": r["Radius"], "spawnSeq": l["ActorSpawnSeq"], "despawnSeq": l["ActorDespawnSeq"],
                               "evidence": "MEASURED Quest listener row with Listener 5000000 + Level row (meaning of the type INFERRED: an area trigger)"})
    e["killMembers"] = members
    e["rangeListeners"] = ranges
    e["questBattleSheetRows"] = [{"questBattle": b, "evidence": "MEASURED QuestBattle[%d].Quest == %d" % (b, qid)}
                                 for b in qbs.get(qid, [])]
    e["questInstanceContentLinks"] = [{"instanceContent": ic, "contentFinderCondition": sh.one("InstanceContent", "ContentFinderCondition", ic)}
                                      for ic in qs["instanceContent"]]
    # --- spawn groups / kill bindings / ready queue cross-references
    e["crossReferences"] = {
        "spawnGroups": [g for g in spawn["groups"] if g["questId"] == qid],
        "killBindings": [b for b in killb["bindings"] if b["questId"] == qid],
        "dataReady": ready.get(qid),
    }
    # --- instances: verify the INSTANCEDUNGEON link
    inst_links = []
    for ins, arg in [(a, b) for a, b in qs["params"] if a.startswith("INSTANCEDUNGEON")]:
        if arg >= 20000:
            cfc = sh.one("InstanceContent", "ContentFinderCondition", arg)
            inst_links.append({"instruction": ins, "arg": arg, "kind": "InstanceContent row", "contentFinderCondition": cfc})
        else:
            inst_links.append({"instruction": ins, "arg": arg, "kind": "value equals a ContentFinderCondition row number (INFERRED)",
                               "contentFinderCondition": arg})
    e["instanceLinks"] = inst_links
    e["questInstanceContent"] = qs["instanceContent"]
    for m in members:
        if not m["inProjectSpawnGroups"]:
            open_items.append({"id": "spawn-group-missing:%d" % m["levelRow"],
                               "text": "event-enemy member Level row %d (BNpcBase %d, spawn seq %d) is in the Quest sheet but missing from "
                                       "spawn-groups-e25d.json" % (m["levelRow"], m["bnpcBaseId"], m["spawnSeq"]),
                               "measure": "data fix: add the member to the spawn-group generator input before opening event-enemies"})
    # --- open items from the data itself
    for s in d["steps"]:
        for it in s.get("interactions", []):
            if it.get("confidence") in ("order-dp", "reference") or it.get("confidence") is None:
                who = "%s (%s)" % (it.get("actorName") or "unnamed actor", it.get("actorId"))
                open_items.append({"id": "scene-order:seq%s:%s" % (s["seq"], it.get("actorId")),
                                   "text": "seq %s %s: scene binding confidence %s (order alone)" % (s["seq"], who, it.get("confidence")),
                                   "measure": "play seq %s once and record which scene the client opens for %s" % (s["seq"], who)})
        if not s.get("interactions"):
            open_items.append({"id": "no-scene:seq%s" % s["seq"], "text": "seq %s has no scene mapping" % s["seq"],
                               "measure": "play seq %s and record the scene" % s["seq"]})
        for k in s["kills"]:
            ev = k.get("nameEvidence", "")
            strong = ev.startswith("step text") and "pairing" in ev
            if not strong:
                open_items.append({"id": "kill-name:seq%s:%s" % (s["seq"], k["bnpcNameId"]),
                                   "text": "seq %s kill %r: BNpcName %d paired with BNpcBase %s by '%s' (INFERRED; the Level row names only the BNpcBase)" %
                                           (s["seq"], k["name"], k["bnpcNameId"], k.get("bnpcBaseId"), ev[:60]),
                                   "measure": "read the name tag of the spawned enemy in the client (seq %s) and compare with %r" % (s["seq"], k["name"])})
            if k.get("qty") == 0 and not k.get("eventEnemy"):
                open_items.append({"id": "kill-qty:seq%s" % s["seq"], "text": "seq %s kill has no counter" % s["seq"],
                                   "measure": "see seq %s" % s["seq"]})
        if s["type"] == "kill" and any(k.get("eventEnemy") is None and k.get("counter") is None for k in s["kills"]):
            pass
    # ready queue field observations without Level rows
    r = ready.get(qid) or {}
    for g in r.get("eventEnemyGroups", []):
        if g.get("kind", "").startswith("quest-gated field observations"):
            open_items.append({"id": "field-observation:seq%s" % g["seq"],
                               "text": "seq %s: the enemy is placed only by a field observation (no Level row): members %d, observations %d" %
                                       (g["seq"], len(g.get("members", [])), len(g.get("fieldObservations", []))),
                               "measure": "kill the quest target in the field and record the actor that carries the kill credit"})
    if qid in IN_PLAYABLE:
        open_items.append({"id": "in-playable", "text": "already in playable.json; this file is findings only, do NOT merge",
                           "measure": "n/a"})
    if "instance-duty" in why and not any(s["type"] == "instance-entry" for s in d["steps"]):
        open_items.append({"id": "duty-without-entry-step",
                           "text": "instances are listed in the definition but no step is instance-entry; the quest may complete without entering a duty",
                           "measure": "play seq %s and the report; record whether any duty entry is offered" % d["steps"][-2]["seq"]})
    # one measurement line per unserved token
    measure = []
    for t in unserved:
        seqs = sorted({int(w.split()[1].rstrip(":")) for w in why[t] if w.startswith("seq ")}) or ["(no step; see the duty-without-entry-step item)"]
        names = sorted({k["name"] for s in d["steps"] for k in s["kills"]}) or ["n/a"]
        measure.append({"token": t, "what": MEASURE.get(t, "see the capability spec") %
                        {"q": qid, "s": "/".join(str(x) for x in seqs), "names": ", ".join(names)}})
    e["shortestMeasurement"] = measure
    seen_ids, uniq = set(), []
    for o in open_items:
        if o["id"] not in seen_ids:
            seen_ids.add(o["id"])
            uniq.append(o)
    open_items = uniq
    e["open"] = open_items
    e["sources"] = ["data/original-client/quests/definitions-e25d.json", "data/original-client/quests/scenes/%d.json" % qid,
                    "data/original-client/quests/spawn-groups-e25d.json", "data/original-client/quests/kill-bindings-e25d.json",
                    "data/original-client/quests/data-ready-e25d.json", "D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd (Quest, Level, ENpcResident, BNpcName, EObjName, ContentFinderCondition, InstanceContent, QuestBattle)"]
    d["e27"] = e
    checks = verify(d, sh)
    e["verification"] = {"checks": checks, "pass": sum(c["result"] == "PASS" for c in checks),
                         "fail": sum(c["result"] == "FAIL" for c in checks)}
    e["verdict"] = "VERIFIED-DATA, CAPABILITY-CLOSED" if e["verification"]["fail"] == 0 and not any(
        o["id"] != "in-playable" for o in open_items) else \
        ("DATA-FAIL" if e["verification"]["fail"] else "OPEN (%d items)" % len(open_items))
    return d


def cmd_build(a):
    root = Path(a.root)
    sh = Sheets(root)
    py, cs = served_sets(root)
    served = (py or SERVED_FALLBACK) | (cs or SERVED_FALLBACK)
    D = {q["questId"]: q for q in load(root, "data/original-client/quests/definitions-e25d.json")["quests"]}
    ready = {q["questId"]: q for q in load(root, "data/original-client/quests/data-ready-e25d.json")["quests"]}
    spawn = load(root, "data/original-client/quests/spawn-groups-e25d.json")
    killb = load(root, "data/original-client/quests/kill-bindings-e25d.json")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    reg = {"schema": "e27-gap-cap-2-register/1", "lane": LANE,
           "slice": {"source": "work/codex/arr-base/quest-status.json",
                     "filter": "status == 'OPEN' and ('等待前端能力' in reason or '能力清單缺' in reason)",
                     "order": "ascending quest id", "take": "index % 4 == 1", "filteredCount": 84, "ids": SLICE_IDS},
           "servedCapabilitiesAtBuild": {"event_flow.SUPPORTED_CAPABILITIES": sorted(py or []),
                                         "QuestCatalog.FrontServedCapabilities": sorted(cs or [])},
           "inputs": {}, "covered": [], "findingsOnly": [], "entries": []}
    for rel in ["data/original-client/quests/definitions-e25d.json", "data/original-client/quests/data-ready-e25d.json",
                "data/original-client/quests/spawn-groups-e25d.json", "data/original-client/quests/kill-bindings-e25d.json"]:
        reg["inputs"][rel] = hashlib.sha256((root / rel).read_bytes()).hexdigest()
    reg["inputs"]["sheetHeaders"] = "see check output (EXH sha256 equals the R10 schema header hash for every sheet read)"
    for qid in SLICE_IDS:
        if qid in COVERED:
            reg["covered"].append({"questId": qid, "name": D[qid]["name"], "coveredBy": COVERED[qid]})
            continue
        scenes = None
        d = build_entry(root, qid, D, scenes, ready, spawn, killb, sh, served)
        e = d["e27"]
        if qid in IN_PLAYABLE:
            fp = "%d.findings.json" % qid
            reg["findingsOnly"].append({"questId": qid, "name": d["name"], "file": fp,
                                        "requiresCapabilities": e["requiresCapabilities"],
                                        "capabilityCorrection": e["capabilities"]["added"], "verdict": e["verdict"]})
        else:
            fp = "%d.json" % qid
            reg["entries"].append({"questId": qid, "name": d["name"], "file": fp, "status": "closed",
                                   "requiresCapabilities": e["requiresCapabilities"], "verdict": e["verdict"],
                                   "checksPass": e["verification"]["pass"], "checksFail": e["verification"]["fail"],
                                   "openItems": len(e["open"])})
        (out / fp).write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
    reg["sheetHeaders"] = sh.headers
    (out / "register.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
    print("built", len(reg["entries"]), "entries,", len(reg["findingsOnly"]), "findings-only,", len(reg["covered"]), "covered")


# ---------------------------------------------------------------- check
def cmd_check(a):
    root = Path(a.root)
    sh = Sheets(root)
    py, cs = served_sets(root)
    served = (py or SERVED_FALLBACK) | (cs or SERVED_FALLBACK)
    dirp = Path(a.dir) if a.dir else root / "data/original-client/quests/e27-gap-cap-2"
    files = sorted(p for p in dirp.glob("[0-9]*.json") if not p.name.endswith(".findings.json"))
    problems = []
    if a.selftest:
        base = json.loads(files[0].read_text("utf-8"))
        mutants = []
        m = copy.deepcopy(base); m["name"] = m["name"] + "X"; mutants.append(("quest name", m))
        m = copy.deepcopy(base); m["issuer"]["name"] = m["issuer"]["name"] + "X"; mutants.append(("issuer name", m))
        m = copy.deepcopy(base); m["issuer"]["position"] = [m["issuer"]["position"][0] + 5] + m["issuer"]["position"][1:]
        mutants.append(("issuer position", m))
        m = copy.deepcopy(base); m["e27"]["capabilities"]["derived"] = m["e27"]["capabilities"]["derived"] + ["emote"]
        mutants.append(("capability list", m))
        for f in files:
            b = json.loads(f.read_text("utf-8"))
            for s in b["steps"]:
                for k in s["kills"]:
                    m = copy.deepcopy(b)
                    for s2 in m["steps"]:
                        for k2 in s2["kills"]:
                            k2["name"] = k2["name"] + "X"
                    mutants.append(("kill name (%s)" % f.name, m)); break
                else:
                    continue
                break
            else:
                continue
            break
        for label, m in mutants:
            fails = [c for c in verify(m, sh) if c["result"] == "FAIL"]
            print("selftest %-28s %s" % (label, "detected (%d fail)" % len(fails) if fails else "NOT DETECTED"))
            if not fails:
                problems.append("selftest: %s not detected" % label)
        print("selftest", "FAILED" if problems else "ok")
        return 1 if problems else 0
    reg = json.loads((dirp / "register.json").read_text("utf-8"))
    assert reg["lane"] == LANE
    listed = {e["file"] for e in reg["entries"]} | {e["file"] for e in reg["findingsOnly"]}
    names = {p.name for p in files} | {p.name for p in dirp.glob("[0-9]*.findings.json")}
    if listed != names:
        problems.append("register files differ from folder: %s" % sorted(listed ^ names))
    for rel, h in reg["inputs"].items():
        if rel.endswith(".json") and (root / rel).exists() and hashlib.sha256((root / rel).read_bytes()).hexdigest() != h:
            print("note: input changed since build (not an error): " + rel)
    total_pass = total_fail = 0
    play = set()
    try:
        pj = load(root, "data/original-client/quests/playable.json")
        play = {q["questId"] for q in pj["quests"]}
    except Exception:
        pass
    for f in sorted(dirp.glob("[0-9]*.json")):
        d = json.loads(f.read_text("utf-8"))
        qid = d["questId"]
        e = d["e27"]
        if qid in play and not f.name.endswith(".findings.json"):
            problems.append("%d is already in playable.json (collision)" % qid)
        if e["status"] != "closed" or e["registrable"] is not False:
            problems.append("%d is not closed" % qid)
        req = set(e["requiresCapabilities"])
        if not req:
            problems.append("%d has no capability token outside the served set" % qid)
        if req & served:
            problems.append("%d: required tokens %s include served ones" % (qid, sorted(req & served)))
        if not req <= set(d["capabilities"]):
            problems.append("%d: requiresCapabilities not a subset of capabilities" % qid)
        if (set(d["capabilities"]) - served) != req:
            problems.append("%d: requiresCapabilities != capabilities - served" % qid)
        checks = verify(d, sh)
        fails = [c for c in checks if c["result"] == "FAIL"]
        total_pass += len(checks) - len(fails)
        total_fail += len(fails)
        if [c["id"] for c in checks] != [c["id"] for c in e["verification"]["checks"]]:
            problems.append("%d: stored check list differs from recomputed" % qid)
        for c in fails:
            problems.append("%d: %s FAIL %s" % (qid, c["id"], c["detail"]))
        print("%d %-12s %s pass %d fail %d open %d requires %s" % (qid, d["name"][:12], e["verdict"], len(checks) - len(fails),
                                                                  len(fails), len(e["open"]), sorted(req)))
    for f in sorted(dirp.glob("[0-9]*.findings.json")):
        pass
    print("TOTAL pass %d fail %d" % (total_pass, total_fail))
    for p in problems:
        print("PROBLEM", p)
    return 1 if problems else 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--root", required=True)
    b.add_argument("--out", required=True)
    c = sub.add_parser("check")
    c.add_argument("--root", required=True)
    c.add_argument("--dir")
    c.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "build":
        return cmd_build(a) or 0
    return cmd_check(a)


if __name__ == "__main__":
    sys.exit(main())
