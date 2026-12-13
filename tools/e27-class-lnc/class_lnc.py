"""E27 class-LNC (槍術士) Lv5-30 class-quest definitions: builder and checker.

DATA ONLY. Nothing here is registered with the front, nothing is run in the client. The definition files under
data/original-client/quests/e27-class-LNC/ carry enabled=false/registered=false; the front does not read this folder.

  build:  python class_lnc.py build [--root REPO] [--out DIR]   (reads repo data and the TC sheets read-only)
  check:  python class_lnc.py check [--root REPO] [--defs DIR] [--no-sheets]

Evidence labels used in the files: MEASURED (sheet row / data-file key, read here), INFERRED, OPEN.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

CLASS_ID_ORDER = [65583, 65571, 65679, 65591, 65592, 65974, 65975]   # Lv5, 10, 10 (join variant), 15, 20, 25, 30
TC_ROOT = Path(os.environ.get('E27_TC') or Path(__file__).resolve().parents[3] / 'FINAL FANTASY XIV TC')
TC_TABLES = Path(os.environ.get('E27_TC_EXD') or TC_ROOT / '素材提取/named_tables/exd')
SCHEMA_DIR = "tools/engine_route/town_schemas"
Q = "data/original-client/quests"
OUT = Q + "/e27-class-LNC"
CODEX_NOTES = [   # work/codex/arr-base/round2-fixes/jobs (starter verified.json, advance/verified.json) vs local data; checked 2026-12-12
    {"scope": "starter LNC (65716/65668/65559/65754)", "result": "no correction",
     "detail": "issuer 1000251, mentor/receiver 1000254, prior chain, hunts 37/49/47 (base, UI8AL/BH/BL counters, 3 each, zones) all equal definitions-e25d / playable.json; scene first ids 0,1,2 = accept/talk/report scenes",
     "label": "MEASURED"},
    {"scope": "advance 65583 seq 1", "result": "incomplete target set",
     "detail": "Codex Targets [3776272]; Quest listener rows (cond 3, spawnSeq 1) are 3776272..3776279 (8 Level rows, base 42, BNpcName 603). Four nest eobj 2000908-2000911 (Level 3777620/22/23/24) while the journal text says 2 nests: how many rows/nests count is OPEN",
     "label": "MEASURED rows / OPEN count"},
    {"scope": "advance 65583 seq 3", "result": "missing target",
     "detail": "Codex Targets [3777647, 3777654]; listener rows are 3777647 (base 41), 3777652 (base 41), 3777654 (base 26): 3777652 is missing",
     "label": "MEASURED"},
    {"scope": "advance 65571 / 65679 seq 1, 2", "result": "possible under-count",
     "detail": "Codex has one event-death target per step (3785539 / 3785703, Count 1); listener has two Level rows per step with the same base (3785539+3785540 base 142; 3785703+3785704 base 21). Sheet ToDo qty is 0 (script counter), so one-vs-two kills is OPEN",
     "label": "MEASURED rows / OPEN count"},
    {"scope": "advance 65571 vs 65679 SystemRewards", "result": "matches sheet, variant asymmetry",
     "detail": "Codex SystemRewards [6] for 65571 and [] for 65679. Quest sheet systemRewards: 65571 has questRewardOtherId 6 (妖怪大辭典), 65679 has none. Equal to the data; whether the variant really omits it is OPEN",
     "label": "MEASURED / OPEN"},
    {"scope": "advance 65591", "result": "no correction",
     "detail": "prior [65571, 65679] any; skill 90 (貫穿尖) = Quest sheet reward action; QB 7 entry scene 98 (client-lua-static, dispatch order-dp INFERRED); wait-at-location target 2000920 = Level row 3792999 territory 148 (267.584, -0.583, -253.827), which definitions-e25d leaves unplaced",
     "label": "MEASURED / INFERRED (entry)"},
]
EXTRA_CAPS_BY_STEP = {"wait-at-location": "wait-at-location", "interact-eobj": "eobj-interact"}


def jload(path):
    return json.loads(Path(path).read_text("utf-8"))


def served_capabilities(root):
    """The front's SUPPORTED_CAPABILITIES literal (work/original-client-run/event_flow.py), read as text."""
    text = (Path(root) / "work/original-client-run/event_flow.py").read_text("utf-8")
    m = re.search(r"^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", text, re.M)
    if not m:
        raise SystemExit("SUPPORTED_CAPABILITIES literal not found in event_flow.py")
    return sorted(a or b for a, b in re.findall(r"'([^']+)'|\"([^\"]+)\"", m.group(1)))


class Sheets:
    """Lazy read-only TC sheet access through tools/job_audit/local_excel.py. Absent folder -> available False."""

    def __init__(self, root, tables=TC_TABLES):
        self.root, self.tables, self._c = Path(root), Path(tables), {}
        self.available = self.tables.is_dir()
        if self.available:
            sys.path.insert(0, str(self.root / "tools/job_audit"))

    def _sheet(self, name, **kw):
        if name not in self._c:
            from local_excel import read_sheet
            self._c[name] = read_sheet(self.tables, name, **kw)
        return self._c[name]

    def bnpc_name(self, nid):
        return self._sheet("BNpcName", source_columns={0}).rows.get(nid, {}).get("Column0")

    def level(self, row):
        return self._sheet("Level", schema_root=self.root / SCHEMA_DIR).rows.get(row)

    def enpc_name(self, eid):
        s = self._sheet("ENpcResident", schema_root=self.root / SCHEMA_DIR)
        return s.rows.get(eid, {}).get("Singular")


def _pos(r):
    return [round(r["X"], 3), round(r["Y"], 3), round(r["Z"], 3)]


def level_snapshot(sh, row):
    r = sh.level(row)
    if r is None:
        return None
    return {"levelRow": row, "type": r["Type"], "object": r["Object"], "territoryId": r["Territory"],
            "position": _pos(r), "radius": round(r["Radius"], 3), "label": "MEASURED Level sheet row %d" % row}


def eobj_rows(sh, eid, cache={}):
    """All Level rows (Type 45) whose Object is the event object id (Level sheet scan, once per id set)."""
    if "idx" not in cache:
        cache["idx"] = {}
        for k, r in sh._sheet("Level", schema_root=sh.root / SCHEMA_DIR).rows.items():
            if r["Type"] == 45:
                cache["idx"].setdefault(r["Object"], []).append(k)
    return cache["idx"].get(eid, [])


def build_quest(root, sh, qid, cdata, ddata, served):
    cq = next(q for q in cdata["quests"] if q["questId"] == qid)
    dq = next(q for q in ddata["quests"] if q["questId"] == qid)
    spawn_cache = {}

    def ambient(terr, nid):
        if terr not in spawn_cache:
            p = Path(root) / "data/original-client/spawns" / ("%d.json" % terr)
            spawn_cache[terr] = jload(p) if p.exists() else {"ambient": []}
        hits = []
        for g in spawn_cache[terr].get("ambient", []):
            n = g["bnpcName"]["id"]
            if (n["value"] if isinstance(n, dict) else n) == nid:
                hits.append({"territoryId": terr, "groupKey": g["groupKey"], "count": g.get("count"),
                             "bnpcBase": g["bnpcBase"]["value"], "tier": g["bnpcBase"].get("tier"),
                             "levelRange": (g.get("levelRange") or {}).get("value"),
                             "label": "reference tier (legacy_layout_candidate), not TC 7.3 truth"})
        return hits

    listeners = cq["listenerParamsRaw"]
    steps, blockers, caps = [], [], set(dq.get("capabilities", []))
    for s in dq["steps"]:
        seq = s["seq"]
        ent = {"seq": seq, "type": s["type"], "journalText": s.get("journalText", ""),
               "enpc": [{"enpcBaseId": e["enpcBaseId"], "name": e["name"], "territoryId": e["territoryId"],
                         "levelRow": e["levelRow"], "position": e["position"]} for e in s["targetEnpc"]],
               "scenes": [c["scene"] for c in s["scenes"]]}
        eobjs = []
        for e in s["targetEobj"]:
            rows = eobj_rows(sh, e["eobjId"]) if sh.available else []
            eobjs.append({"eobjId": e["eobjId"], "name": e["name"],
                          "levelRows": [level_snapshot(sh, r) for r in rows] if sh.available else None,
                          "definitionsE25dLevelRow": e["levelRow"],
                          "label": "MEASURED Level sheet (Type 45, Object=eobj id)" if rows else "OPEN no Level row with this Object"})
        seen = set()
        ent["eobjs"] = [x for x in eobjs if not (x["eobjId"] in seen or seen.add(x["eobjId"]))]
        enemy_rows = [l for l in listeners if l["conditionType"] == 3 and l["questUInt8A"] == 5 and l["actorSpawnSeq"] == seq]
        events, ev_count = [], {}
        for l in enemy_rows:
            ev_count[l["conditionValue"]] = ev_count.get(l["conditionValue"], 0) + 1
        for l in enemy_rows:
            if any(e["levelRow"] == l["conditionValue"] for e in events):
                continue
            snap = level_snapshot(sh, l["conditionValue"]) if sh.available else None
            nm = next((k for k in s["kills"] if k.get("bnpcBaseId") == l["listener"]), None)
            events.append({"levelRow": l["conditionValue"], "bnpcBaseId": l["listener"],
                           "bnpcNameId": nm["bnpcNameId"] if nm else None, "name": nm["name"] if nm else None,
                           "listenerRowCount": ev_count[l["conditionValue"]], "spawnAtSeq": l["actorSpawnSeq"], "despawnAtSeq": l["actorDespawnSeq"],
                           "levelSheet": snap, "label": "MEASURED Quest listener row (cond 3) + Level row"})
        ent["eventEnemies"] = events
        kills, kseen = [], set()
        for k in s["kills"]:
            key = (k["bnpcNameId"], k.get("bnpcBaseId"), k.get("counter"), k.get("todoIndex"))
            if key in kseen:
                continue
            kseen.add(key)
            kills.append({"bnpcNameId": k["bnpcNameId"], "name": k["name"], "qty": k["qty"], "qtySource": k.get("qtySource"),
                          "counter": k.get("counter"), "bnpcBaseId": k.get("bnpcBaseId"),
                          "nameEvidence": k.get("nameEvidence"),
                          "nameLabel": "name string MEASURED (BNpcName sheet); placement->name binding INFERRED (step text + external pairing / legacy layout)",
                          "ambientSpawns": [h for t in k.get("spawnTerritories", []) for h in ambient(t, k["bnpcNameId"])]
                          if not any(e["bnpcBaseId"] == k.get("bnpcBaseId") for e in events) else []})
        ent["kills"] = kills
        steps.append(ent)
        if s["type"] in EXTRA_CAPS_BY_STEP:
            caps.add(EXTRA_CAPS_BY_STEP[s["type"]])
        if events or (s["type"] == "kill" and ent["eobjs"]):
            caps.add("event-enemies")
        if s["type"] == "kill" and ent["eobjs"]:
            caps.add("eobj-interact")
        if s["type"] == "quest-battle":
            caps.add("quest-battle")
    for qb in cq["questBattles"]:
        caps.add("quest-battle")
    missing = sorted(c for c in caps if c not in served)
    bl = []
    for st in steps:
        if st["type"] == "wait-at-location":
            bl.append({"id": "wait-at-location", "seq": st["seq"], "kind": "wait-at-location",
                       "detail": "no front capability; location trigger rows listed under eobjs", "rows": st["eobjs"]})
        if st["type"] == "interact-eobj":
            bl.append({"id": "eobj-interact", "seq": st["seq"], "kind": "event object placement + interaction",
                       "detail": "interaction with an event object, no front capability", "rows": st["eobjs"]})
        if st["type"] == "kill" and (st["eventEnemies"] or st["eobjs"]):
            bl.append({"id": "event-enemies", "seq": st["seq"], "kind": "event enemies (spawned by an event object / item)",
                       "detail": "enemies come from Quest listener Level rows, not from ambient spawn groups",
                       "rows": [{"levelRow": e["levelRow"], "bnpcBaseId": e["bnpcBaseId"], "bnpcNameId": e["bnpcNameId"],
                                 "name": e["name"]} for e in st["eventEnemies"]]})
    for qb in cq["questBattles"]:
        bl.append({"id": "quest-battle", "seq": None, "kind": "quest battle id %d" % qb["questBattleId"],
                   "detail": "territory %s; entry scenes %s" % (qb["territoryIds"], (qb.get("entryScenes") or {}).get("scenes")),
                   "rows": [{"questBattleId": qb["questBattleId"], "territoryIds": qb["territoryIds"],
                             "entryScenes": qb.get("entryScenes"), "entryDispatch": "order-dp (INFERRED)"}]})
    for g in dq.get("gates", []):
        bl.append({"id": "gate", "seq": None, "kind": "definitions-e25d gate", "detail": g, "rows": []})
    qbd = []
    for qb in cq["questBattles"]:
        p = Path(root) / "data/original-client/quest-battles" / ("%d.json" % qb["questBattleId"])
        d = jload(p) if p.exists() else {}
        qbd.append({"questBattleId": qb["questBattleId"], "territoryIds": qb["territoryIds"],
                    "entry": (d.get("entry") or {}), "enemyCount": (d.get("enemies") or {}).get("count"),
                    "enemyNames": "OPEN: BNpcName not bound by any local source for these placements",
                    "file": "data/original-client/quest-battles/%d.json" % qb["questBattleId"]})
    rw = cq["rewards"]
    out = {
        "schema": "e27-class-lnc-definition/1", "enabled": False, "registered": False, "live": False,
        "questId": qid, "name": cq["name"], "nativeId": cq["nativeId"], "level": cq["level"], "job": "LNC",
        "requirements": {"previous": dq["requirements"]["previous"], "previousJoin": dq["requirements"]["previousJoin"],
                         "classJobRequiredId": cq["requirements"]["classJobRequiredId"], "evidence": "MEASURED Quest sheet"},
        "issuer": dq["issuer"], "receiver": dq["receiver"],
        "rewards": {"expFactor": rw["expFactor"], "action": rw.get("action"),
                    "items": [{"itemId": i["itemId"], "name": i["name"], "count": i["count"]} for i in rw.get("items", [])],
                    "optionalItems": [{"itemId": i["itemId"], "name": i["name"], "count": i["count"]} for i in rw.get("optionalItems", [])],
                    "expAmount": "OPEN (ParamGrow formula not recovered)", "label": "MEASURED Quest sheet"},
        "steps": steps, "questBattles": qbd,
        "eventItems": json.loads((Path(root) / Q / "scenes" / ("%d.json" % qid)).read_text("utf-8")).get("eventItemVars"),
        "capabilitiesNeeded": sorted(caps), "capabilitiesServed": list(served), "missingCapabilities": missing,
        "gates": dq.get("gates", []), "blockers": bl,
        "eligible": not missing and not dq.get("gates"),
        "source": ["%s/class-LNC-DRG.json" % Q, "%s/definitions-e25d.json" % Q, "%s/scenes/%d.json" % (Q, qid),
                   "data/original-client/spawns/<territory>.json", "TC Level / BNpcName / ENpcResident sheets"],
    }
    return out


def build(root, outdir):
    root = Path(root)
    sh = Sheets(root)
    if not sh.available:
        raise SystemExit("TC sheet folder not found; build needs it")
    served = served_capabilities(root)
    cdata, ddata = jload(root / Q / "class-LNC-DRG.json"), jload(root / Q / "definitions-e25d.json")
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    reg = {"schema": "e27-class-lnc-register/1", "job": "LNC", "enabled": False,
           "note": "Inert until a writer merges it. registered = quests the front can serve with its served capabilities now; "
                   "blocked = everything else with its exact blockers (see each file). Nothing here is client-verified.",
           "servedCapabilities": served, "registered": [], "blocked": [], "codexNotes": CODEX_NOTES, "eobjLevelRowsMissingInDefinitionsE25d": []}
    for qid in CLASS_ID_ORDER:
        d = build_quest(root, sh, qid, cdata, ddata, served)
        (outdir / ("%d.json" % qid)).write_bytes((json.dumps(d, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        entry = {"questId": qid, "name": d["name"], "level": d["level"], "file": "%s/%d.json" % ("e27-class-LNC", qid),
                 "missingCapabilities": d["missingCapabilities"], "blockerIds": sorted({b["id"] for b in d["blockers"]})}
        for st in d["steps"]:
            for ob in st["eobjs"]:
                if ob["definitionsE25dLevelRow"] is None and ob["levelRows"]:
                    reg["eobjLevelRowsMissingInDefinitionsE25d"].append(
                        {"questId": qid, "seq": st["seq"], "eobjId": ob["eobjId"], "levelRows": [r["levelRow"] for r in ob["levelRows"]],
                         "territoryId": ob["levelRows"][0]["territoryId"], "position": ob["levelRows"][0]["position"],
                         "label": "MEASURED Level sheet (Type 45, Object = eobj id)"})
        (reg["registered"] if d["eligible"] else reg["blocked"]).append(
            {"questId": qid, "name": d["name"], "level": d["level"], "file": entry["file"]} if d["eligible"] else entry)
    return reg


# ----------------------------------------------------------------------------------------------------------------- check
def check(root, defs, use_sheets=True):
    root, defs = Path(root), Path(defs)
    errs, info = [], []
    reg = jload(defs / "register.json")
    served = served_capabilities(root)
    if sorted(reg["servedCapabilities"]) != sorted(served):
        errs.append("register.servedCapabilities %s != event_flow.SUPPORTED_CAPABILITIES %s" % (reg["servedCapabilities"], served))
    cdata = jload(root / Q / "class-LNC-DRG.json")
    cq = {q["questId"]: q for q in cdata["quests"]}
    spawn_groups = jload(root / Q / "spawn-groups-e25d.json")
    covered = {(g["questId"], p["levelRow"]) for g in spawn_groups["groups"] for p in g["placements"]}
    sh = Sheets(root) if use_sheets else None
    use_sheets = bool(sh and sh.available)
    if not use_sheets:
        info.append("SKIPPED sheet comparisons (no TC sheet access); snapshot-only checks ran")
    files = {}
    for qid in CLASS_ID_ORDER:
        p = defs / ("%d.json" % qid)
        if not p.exists():
            errs.append("missing definition file %s" % p.name)
            continue
        files[qid] = jload(p)
    listed = {e["questId"] for e in reg["registered"]} | {e["questId"] for e in reg["blocked"]}
    if listed != set(files):
        errs.append("register lists %s but files are %s" % (sorted(listed), sorted(files)))
    for qid, d in files.items():
        tag = "%d" % qid
        if d.get("enabled") or d.get("registered") or d.get("live"):
            errs.append("%s: enabled/registered/live must be false in a definition file" % tag)
        c = cq.get(qid)
        if c is None:
            errs.append("%s: not in class-LNC-DRG.json" % tag)
            continue
        if d["name"] != c["name"] or d["level"] != c["level"]:
            errs.append("%s: name/level differ from class file (%r %r)" % (tag, d["name"], c["name"]))
        if not 5 <= d["level"] <= 30:
            errs.append("%s: level %s outside 5-30" % (tag, d["level"]))
        prev = [x["id"] for x in c["requirements"]["previousQuests"]]
        if sorted(prev) != sorted(d["requirements"]["previous"]):
            errs.append("%s: previous %s != class file %s" % (tag, d["requirements"]["previous"], prev))
        for role in ("issuer", "receiver"):
            if d[role]["name"] != c[role]["name"]:
                errs.append("%s: %s name %r != class file %r" % (tag, role, d[role]["name"], c[role]["name"]))
        for st in d["steps"]:
            for e in st["enpc"]:
                if use_sheets and sh.enpc_name(e["enpcBaseId"]) != e["name"]:
                    errs.append("%s seq %s: ENpc %s name %r != ENpcResident %r" % (tag, st["seq"], e["enpcBaseId"], e["name"], sh.enpc_name(e["enpcBaseId"])))
            for k in st["kills"]:
                if use_sheets and sh.bnpc_name(k["bnpcNameId"]) != k["name"]:
                    errs.append("%s seq %s: BNpcName %s %r != sheet %r" % (tag, st["seq"], k["bnpcNameId"], k["name"], sh.bnpc_name(k["bnpcNameId"])))
                if k["qty"] and not st["journalText"]:
                    info.append("%s seq %s: kill with qty has no journal text" % (tag, st["seq"]))
                if not k["ambientSpawns"] and not st["eventEnemies"]:
                    info.append("%s seq %s: kill %s %s has NO ambient spawn group and no event enemy row (OPEN)" % (tag, st["seq"], k["bnpcNameId"], k["name"]))
            for ev in st["eventEnemies"]:
                if ev["name"] is None:
                    info.append("%s seq %s: event enemy Level row %s base %s has no BNpcName binding (OPEN)" % (tag, st["seq"], ev["levelRow"], ev["bnpcBaseId"]))
                if (qid, ev["levelRow"]) not in covered:
                    info.append("%s seq %s: Level row %s not in spawn-groups-e25d placements (dataset gap)" % (tag, st["seq"], ev["levelRow"]))
                snap = ev["levelSheet"]
                if use_sheets:
                    live = level_snapshot(sh, ev["levelRow"])
                    if live is None or live["type"] != 9 or live["object"] != ev["bnpcBaseId"]:
                        errs.append("%s seq %s: Level row %s is not a Type 9 row for base %s (%s)" % (tag, st["seq"], ev["levelRow"], ev["bnpcBaseId"], live))
                    elif snap and snap != live:
                        errs.append("%s seq %s: snapshot of Level row %s differs from sheet" % (tag, st["seq"], ev["levelRow"]))
                elif snap is None:
                    errs.append("%s seq %s: Level row %s has no snapshot" % (tag, st["seq"], ev["levelRow"]))
            for ob in st["eobjs"]:
                rows = ob["levelRows"] or []
                if not rows:
                    info.append("%s seq %s: eobj %s has no Level row (OPEN)" % (tag, st["seq"], ob["eobjId"]))
                for r in rows:
                    if r["type"] != 45 or r["object"] != ob["eobjId"]:
                        errs.append("%s seq %s: eobj %s snapshot row %s is not Type 45 / same Object" % (tag, st["seq"], ob["eobjId"], r["levelRow"]))
                    if use_sheets and level_snapshot(sh, r["levelRow"]) != r:
                        errs.append("%s seq %s: eobj snapshot row %s differs from sheet" % (tag, st["seq"], r["levelRow"]))
        miss = sorted(c_ for c_ in d["capabilitiesNeeded"] if c_ not in served)
        if miss != d["missingCapabilities"]:
            errs.append("%s: missingCapabilities %s != recomputed %s" % (tag, d["missingCapabilities"], miss))
        elig = not miss and not d["gates"]
        if elig != d["eligible"]:
            errs.append("%s: eligible flag inconsistent" % tag)
        in_reg = qid in {e["questId"] for e in reg["registered"]}
        if in_reg != d["eligible"]:
            errs.append("%s: register placement (registered=%s) disagrees with eligible=%s" % (tag, in_reg, d["eligible"]))
        if not d["eligible"] and not d["blockers"]:
            errs.append("%s: blocked without a listed blocker" % tag)
    return errs, info


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "check"])
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument("--defs")
    ap.add_argument("--out")
    ap.add_argument("--no-sheets", action="store_true")
    a = ap.parse_args(argv)
    root = Path(a.root)
    if a.cmd == "build":
        out = Path(a.out or root / OUT)
        reg = build(root, out)
        (out / "register.json").write_bytes((json.dumps(reg, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        print("built", len(reg["registered"]), "registered,", len(reg["blocked"]), "blocked ->", out)
        return 0
    errs, info = check(root, Path(a.defs or root / OUT), not a.no_sheets)
    for i in info:
        print("INFO", i)
    for e in errs:
        print("FAIL", e)
    print("class-LNC check: %d failures, %d info" % (len(errs), len(info)))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
