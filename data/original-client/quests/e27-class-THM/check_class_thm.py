"""E27 lane class-THM: static checker for the THM class quests Lv5-30 (65883 .. 65889) and their register.

Read-only. Never starts a game or server, never writes. Run:
    work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/quests/e27-class-THM/check_class_thm.py [--root DIR] [--no-sheets] [--json]

What it validates (labels: MEASURED = read from a project data file or an installed TC sheet row by this script):
  1. data: every register quest exists in class-THM-BLM.json and definitions-e25d.json with the same name, level, previous quests,
     issuer/receiver NPC ids.
  2. names and placements: every NPC / EObj / event-enemy placement of every step equals its Level row (territory, position, object id)
     and every NPC name equals the ENpcResident sheet row (sheets optional: --no-sheets, or missing install -> reported as SKIPPED).
  3. kill targets: BNpcName id -> name equals the BNpcName sheet row; spawn availability = which data/original-client/spawns/<territory>.json
     ambient groups carry that BNpcName id; a kill without a BNpcName (event enemy of BNpcBase only) is reported, never guessed.
  4. blockers: the blockers derived from the data (unserved capability, step type, unresolved kill name, event-only enemy, quest battle,
     emote) must equal the blocker kinds written in register.json; a quest is 'servable' only if it has none. A stale register fails.
Exit code 0 = register and data agree (that does NOT mean any quest is playable; client behaviour is never claimed).
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = HERE.parents[3]
TC_ROOT = Path(os.environ.get("E27_TC") or DEFAULT_ROOT.parent / "FINAL FANTASY XIV TC")
TABLES = Path(os.environ.get("E27_TABLES") or TC_ROOT / '素材提取/named_tables/exd')
QDIR = "data/original-client/quests"

# step types the original-client front cannot drive without a closed capability (event_flow.py / station-trial.json capabilitySwitch)
UNSERVED_STEP_TYPES = {"interact-eobj": "eobj-interact", "wait-at-location": "eobj-interact", "investigate": "eobj-interact"}
CAPABILITY_SWITCH = {"eobj-interact": "OF_QUEST_EOBJ", "quest-battle": "OF_QUEST_BATTLE",
                     "event-enemies": "OF_QUEST_EVENT_ENEMIES", "emote": "OF_QUEST_EMOTE", "event-npc": None}


def jload(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def served_capabilities(root):
    """The closed list the front serves, parsed from the working tree (event_flow.py SUPPORTED_CAPABILITIES)."""
    text = (root / "work/original-client-run/event_flow.py").read_text("utf-8")
    m = re.search(r"^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", text, re.M)
    if not m:
        raise SystemExit("SUPPORTED_CAPABILITIES not found in event_flow.py")
    front = set(re.findall(r"'([^']+)'", m.group(1)))
    cs = (root / "src/Reimagined.Runs/ClientQuests.cs").read_text("utf-8")
    rules = re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>[^{]*\{([^}]*)\}", cs)
    if not front or not rules or set(re.findall(r'"([^"]+)"', rules.group(1))) != front:
        raise SystemExit("FrontServedCapabilities missing or different from SUPPORTED_CAPABILITIES")
    return front


class Sheets:
    def __init__(self, root, enabled=True):
        self.ok = False
        self.reason = "disabled (--no-sheets)"
        if not enabled:
            return
        if not TABLES.exists():
            self.reason = "install tables not found"
            return
        sys.path.insert(0, str(root / "tools/job_audit"))
        try:
            from local_excel import read_sheet
        except ImportError as e:
            self.reason = "local_excel import failed: %s" % e
            return
        self._read = read_sheet
        self.schema = root / "tools/engine_route/town_schemas"
        self.ok, self.reason = True, ""
        self._cache = {}

    def rows(self, sheet, ids, schema=False, column0=False):
        key = (sheet, schema, column0)
        have = self._cache.setdefault(key, {})
        need = {i for i in ids if i not in have}
        if need:
            kw = {"row_ids": need}
            if column0:
                kw["source_columns"] = {0}
            got = self._read(TABLES, sheet, self.schema if schema else None, **kw).rows
            for i in need:
                have[i] = got.get(i)
        return {i: have[i] for i in ids}


def load_spawns(root):
    """territory -> {'ambient': {BNpcName ids}, 'quest': {Level row id: (BNpcName id, group key)}} from spawns/<territory>.json (candidate data)."""
    out = {}
    for p in sorted((root / "data/original-client/spawns").glob("[0-9]*.json")):
        d = jload(p)
        quest = {}
        for g in d.get("separate", {}).get("legacyQuest", []):
            for pt in g.get("points", []):
                quest[pt["instanceId"]] = (g["bnpcName"]["id"]["value"], g["groupKey"])
        out[int(p.stem)] = {"ambient": {a["bnpcName"]["id"]["value"] for a in d.get("ambient", [])}, "quest": quest,
                            "questByName": {}}
        for lid, (nid, gk) in quest.items():
            out[int(p.stem)]["questByName"].setdefault(nid, set()).add(gk)
    return out


def spawn_sources(spawns, name_id, level_row):
    """Where our spawn datasets can place this kill target: '<territory>:ambient' (by BNpcName id) or 'legacyQuest:<territory>:<group key>' (by Level row id)."""
    got = []
    for t, s in spawns.items():
        if name_id is not None and name_id in s["ambient"]:
            got.append("%d:ambient" % t)
        if level_row in s["quest"] and (name_id is None or s["quest"][level_row][0] == name_id):
            got.append("legacyQuest:%d:%s:name%d" % (t, s["quest"][level_row][1], s["quest"][level_row][0]))
        elif level_row is None and name_id in s["questByName"]:   # kill row without an event placement: match the quest-layer group by BNpcName id
            got += ["legacyQuest:%d:%s:name%d" % (t, gk, name_id) for gk in sorted(s["questByName"][name_id])]
    return sorted(got)


def derive(q, spawns, served):
    """Facts and blockers computed from one definitions-e25d quest object. Returns (blockers: {kind: [detail]}, facts)."""
    b = {}

    def add(kind, detail):
        b.setdefault(kind, []).append(detail)

    for cap in q.get("capabilities") or []:
        if cap not in served:
            add("capability:" + cap, "closed capability %s (switch %s)" % (cap, CAPABILITY_SWITCH.get(cap)))
    kills = []
    for s in q["steps"]:
        t = s["type"]
        if t in UNSERVED_STEP_TYPES:
            add("step-type:" + t, "seq %s" % s.get("seq"))
        if t == "quest-battle" or s.get("seq") is None:
            add("quest-battle", "step without seq (quest battle row)")
        for k in s.get("kills") or []:
            lvl = ((k.get("eventEnemy") or {}).get("placement") or {}).get("levelId")
            row = {"seq": s["seq"], "bnpcNameId": k.get("bnpcNameId"), "bnpcBaseId": k.get("bnpcBaseId"), "event": bool(k.get("eventEnemy")),
                   "spawn": spawn_sources(spawns, k.get("bnpcNameId"), lvl)}
            kills.append(row)
            twin = [x for x in row["spawn"] if x.startswith("legacyQuest:")]
            if row["bnpcNameId"] is None:
                add("kill-no-bnpcname", "seq %s BNpcBase %s Level row %s; legacy-twin candidates %s (INFERRED, Level rows carry no BNpcName)"
                    % (s["seq"], row["bnpcBaseId"], lvl, twin))
            elif not [x for x in row["spawn"] if x.endswith(":ambient")]:
                add("kill-quest-layer-only", "seq %s BNpcName %s has no ambient spawn group; sources %s" % (s["seq"], row["bnpcNameId"], row["spawn"]))
        for i in s.get("interactions") or []:
            if i.get("startsQuestBattle"):
                add("quest-battle", "seq %s prompt QB %s" % (s["seq"], i["startsQuestBattle"].get("questBattleId")))
        for td in s["todos"]:
            if t == "talk" and td["qty"] and td["counterMax"] and td["qty"] != td["counterMax"]:
                add("emote-or-multi-talk", "seq %s ToDo qty %s counterMax %s '%s'" % (s["seq"], td["qty"], td["counterMax"], td["text"]))
    for qb in q.get("questBattles") or []:
        add("quest-battle", "QuestBattle %s" % qb.get("questBattleId"))
    # A generic handler does not verify the entry and completion of any individual battle.
    if "quest-battle" in (q.get("capabilities") or []) and "quest-battle" not in b:
        add("quest-battle", "OPEN: no verified battle entry")
    for g in q.get("gates") or []:
        if "order alone" in g:
            add("order-dp", g)
        if "no scene mapping" in g:
            add("no-scene-map", g)
    return b, {"kills": kills}


def check(root, use_sheets=True, register=None):
    root = Path(root)
    errors, notes = [], []
    reg = register if register is not None else jload(HERE / "register.json")
    cls = {x["questId"]: x for x in jload(root / QDIR / "class-THM-BLM.json")["quests"]}
    defs = {x["questId"]: x for x in jload(root / QDIR / "definitions-e25d.json")["quests"]}
    spawns = load_spawns(root)
    served = served_capabilities(root)
    sh = Sheets(root, use_sheets)
    if not sh.ok:
        notes.append("sheet checks SKIPPED: " + sh.reason)
    if sorted(reg["servedCapabilities"]) != sorted(served):
        errors.append("servedCapabilities in register %s != front %s" % (sorted(reg["servedCapabilities"]), sorted(served)))
    if reg.get("register") != []:
        errors.append("class-THM register must stay empty until the held quests are verified")
    if sorted(r["questId"] for r in reg["quests"]) != list(range(65883, 65890)):
        errors.append("missing or repeated THM quest")
    servable = []
    for r in reg["quests"]:
        qid = r["questId"]
        tag = "[%s]" % qid
        c, d = cls.get(qid), defs.get(qid)
        if c is None or d is None:
            errors.append("%s missing in class-THM-BLM.json or definitions-e25d.json" % tag)
            continue
        if not (5 <= d["level"] <= 30):
            errors.append("%s level %s outside 5..30" % (tag, d["level"]))
        for field in ("name", "level"):
            if r[field] != d[field] or c[field] != d[field]:
                errors.append("%s %s differs: register %r class %r defs %r" % (tag, field, r[field], c[field], d[field]))
        if sorted(r["previous"]["ids"]) != sorted(d["requirements"]["previous"]) or r["previous"]["join"] != d["requirements"]["previousJoin"]:
            errors.append("%s previous differs from definitions %s" % (tag, d["requirements"]))
        for who in ("issuer", "receiver"):
            if c[who]["id"] != d[who]["enpcBaseId"]:
                errors.append("%s %s id class %s != defs %s" % (tag, who, c[who]["id"], d[who]["enpcBaseId"]))
        # derived blockers vs register
        derived, facts = derive(d, spawns, served)
        want = sorted(derived)
        have = sorted(b["kind"] for b in r["blockers"])
        if want != have:
            errors.append("%s blocker kinds differ: derived %s register %s" % (tag, want, have))
        if not derived:
            servable.append(qid)
        if (r["status"] == "servable") != (not derived):
            errors.append("%s status %r but derived blockers %s" % (tag, r["status"], want))
        if r["status"] == "servable" and not r.get("definitionFile"):
            errors.append("%s servable but no definitionFile" % tag)
        if r["status"] == "blocked" and r.get("definitionFile"):
            errors.append("%s blocked but has definitionFile" % tag)
        # kill facts vs register
        reg_kills = {(k["seq"], k["bnpcNameId"], k["bnpcBaseId"]): k for k in r.get("kills", [])}
        for k in facts["kills"]:
            rk = reg_kills.get((k["seq"], k["bnpcNameId"], k["bnpcBaseId"]))
            if rk is None:
                errors.append("%s kill %s not in register.kills" % (tag, k))
            elif sorted(rk["spawn"]) != k["spawn"]:
                errors.append("%s kill seq %s spawn register %s data %s" % (tag, k["seq"], rk["spawn"], k["spawn"]))
        if len(reg_kills) != len(facts["kills"]):
            errors.append("%s register.kills count %d != data %d" % (tag, len(reg_kills), len(facts["kills"])))
        # names / placements against sheets
        if sh.ok:
            errors += sheet_checks(sh, tag, d)
    for f in sorted(HERE.glob("[0-9]*.json")):
        qid = int(f.stem)
        if qid not in servable:
            errors.append("%s definition file present but quest is not servable by the derived rules" % f.name)
    if reg.get("servable") != servable:
        errors.append("register.servable %s != derived %s" % (reg.get("servable"), servable))
    return errors, notes, servable


def sheet_checks(sh, tag, d):
    errs = []
    npc_ids, levels, names = set(), {}, {}
    for s in d["steps"]:
        for n in s.get("targetEnpc") or []:
            npc_ids.add(n["enpcBaseId"])
            names[n["enpcBaseId"]] = n["name"]
            if n.get("levelRow"):
                levels[n["levelRow"]] = (n["enpcBaseId"], n["territoryId"], n["position"])
        for e in s.get("targetEobj") or []:
            if e.get("levelRow"):
                levels[e["levelRow"]] = (e["eobjId"], e["territoryId"], e["position"])
        for k in s.get("kills") or []:
            ev = k.get("eventEnemy")
            if ev and ev.get("placement"):
                p = ev["placement"]
                levels[p["levelId"]] = (p["object"], p["territoryId"], p["position"])
    for qn in ("issuer", "receiver"):
        npc_ids.add(d[qn]["enpcBaseId"])
        names[d[qn]["enpcBaseId"]] = d[qn]["name"]
    got = sh.rows("ENpcResident", sorted(npc_ids), schema=True)
    for i, nm in names.items():
        row = got.get(i)
        if row is None or row["Singular"] != nm:
            errs.append("%s ENpcResident %s: sheet %r data %r" % (tag, i, row and row["Singular"], nm))
    lv = sh.rows("Level", sorted(levels), schema=True)
    for rid, (obj, terr, pos) in levels.items():
        row = lv.get(rid)
        if row is None:
            errs.append("%s Level row %s missing" % (tag, rid))
            continue
        if row["Object"] != obj or row["Territory"] != terr or any(abs(a - b) > 0.01 for a, b in zip((row["X"], row["Y"], row["Z"]), pos)):
            errs.append("%s Level row %s: sheet obj %s terr %s pos %s; data obj %s terr %s pos %s" % (
                tag, rid, row["Object"], row["Territory"], [round(row[k], 3) for k in "XYZ"], obj, terr, pos))
    kill_names = {k["bnpcNameId"]: k["name"] for s in d["steps"] for k in s.get("kills") or [] if k.get("bnpcNameId")}
    bn = sh.rows("BNpcName", sorted(kill_names), column0=True)
    for i, nm in kill_names.items():
        if bn[i] is None or bn[i]["Column0"] != nm:
            errs.append("%s BNpcName %s: sheet %r data %r" % (tag, i, bn[i] and bn[i]["Column0"], nm))
    return errs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=str(DEFAULT_ROOT))
    ap.add_argument("--no-sheets", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    errors, notes, servable = check(a.root, not a.no_sheets)
    if a.json:
        print(json.dumps({"errors": errors, "notes": notes, "servable": servable}, ensure_ascii=False, indent=1))
    else:
        for n in notes:
            print("NOTE", n)
        for e in errors:
            print("ERROR", e)
        print("servable quests: %s; errors: %d" % (servable or "none", len(errors)))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
