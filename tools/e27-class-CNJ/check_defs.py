"""E27 lane class-CNJ checker: names, placements, kill targets and spawn availability of the closed CNJ Lv5-30 records.

Reads only (writes nothing unless --report is given):
  data/original-client/quests/e27-class-CNJ/{register.json, sheet-snapshot.json, <id>.json}
  data/original-client/quests/class-CNJ-WHM.json            (Lua listener rows: which Level row spawns at which sequence)
  data/original-client/spawns/<territory>.json              (levelSheet rows and their legacy twins; ambient groups)
  work/original-client-run/event_flow.py, src/Reimagined.Runs/ClientQuests.cs   (served capability literals)
With --live-tables <exd dir> the snapshot rows are also compared with the installed TC sheets (needs tools/job_audit/local_excel.py).

Labels: names verbatim from the sheet snapshot = MEASURED; Level row -> BNpcName binding = INFERRED (the TC Level sheet has no BNpcName,
the twin comes from the Sapphire 3.3 layer + the ToDo text); an event enemy is never counted as ambient spawn availability.

python -I -B -X utf8 tools/e27-class-CNJ/check_defs.py --repo <root> [--live-tables <dir>] [--report <file>]
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

DIR = "data/original-client/quests/e27-class-CNJ"
PROXIMITY_M = 5.0


def jload(p):
    return json.loads(Path(p).read_text("utf-8"))


def served_caps(repo):
    src = (repo / "work/original-client-run/event_flow.py").read_text("utf-8")
    m = re.search(r"SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", src)
    py = set(re.findall(r"'([^']+)'", m.group(1)))
    cs = (repo / "src/Reimagined.Runs/ClientQuests.cs").read_text("utf-8")
    m2 = re.search(r"FrontServedCapabilities\s*=[^{]*\{([^}]*)\}", cs)
    net = set(re.findall(r'"([^"]+)"', m2.group(1)))
    return py, net


def dist(a, b):
    return math.dist(a, b)


def near(a, b, tol=0.002):
    return len(a) == len(b) and all(abs(x - y) <= tol for x, y in zip(a, b))


def step_listener_rows(cls_quest):
    """{(listener, conditionValue, conditionType): [actorSpawnSeq...]} from the raw Lua listener rows."""
    out = {}
    for r in cls_quest.get("listenerParamsRaw", []):
        out.setdefault((r["listener"], r["conditionValue"], r["conditionType"]), []).append(r["actorSpawnSeq"])
    return out


def check(repo, live_tables=None, tools_dir=None):
    repo = Path(repo)
    base = repo / DIR
    issues, rows = [], []

    def bad(q, msg):
        issues.append({"quest": q, "issue": msg})

    reg = jload(base / "register.json")
    snap = jload(base / "sheet-snapshot.json")
    cls = {}
    for q in jload(repo / "data/original-client/quests/class-CNJ-WHM.json")["quests"]:
        cls.setdefault(q["questId"], q)
    py, net = served_caps(repo)
    if py != net:
        bad(0, f"served capability literals differ: event_flow.py {sorted(py)} vs ClientQuests.cs {sorted(net)}")
    served = py & net
    if sorted(reg.get("frontServedCapabilities", [])) != sorted(served):
        bad(0, f"register.json frontServedCapabilities {reg.get('frontServedCapabilities')} != current {sorted(served)}")
    spawns = {}

    def spawn_file(t):
        if t not in spawns:
            p = repo / f"data/original-client/spawns/{t}.json"
            spawns[t] = jload(p) if p.exists() else None
        return spawns[t]

    listed = {h["questId"] for h in reg.get("held", [])} | {h["questId"] for h in reg.get("register", [])}
    files = {int(p.stem): p for p in base.glob("*.json") if p.stem.isdigit()}
    if set(files) != listed:
        bad(0, f"files {sorted(files)} != register.json entries {sorted(listed)}")
    for h in reg.get("register", []):
        if h.get("gates"):
            bad(h["questId"], f"listed under 'register' with open gates {h['gates']}")
        if h.get("missingCapabilities"):
            bad(h["questId"], f"open entry has unserved capability {h['missingCapabilities']}")
    for qid, p in sorted(files.items()):
        d = jload(p)
        if d.get("questId") != qid:
            bad(qid, f"file {p.name} carries questId {d.get('questId')}")
        caps = set(d.get("capabilities", []))
        missing = sorted(caps - served)
        if sorted(d.get("missingCapabilities", [])) != missing:
            bad(qid, f"missingCapabilities {d.get('missingCapabilities')} != capabilities minus served {missing}")
        if (d.get("registrable") or d.get("status") != "held") and missing:
            bad(qid, f"record is open (status {d.get('status')}, registrable {d.get('registrable')}) with unserved capability {missing}")
        if d["name"] != snap["quest"].get(str(qid)):
            bad(qid, f"quest name {d['name']!r} != sheet {snap['quest'].get(str(qid))!r}")
        need = set()
        lis = step_listener_rows(cls[qid]) if qid in cls else {}
        for t in [d["issuer"], d["receiver"]]:
            _npc(d, qid, t, snap, bad)
        for step in d["steps"]:
            seq = step["seq"]
            for t in step.get("targetEnpc", []):
                _npc(d, qid, t, snap, bad)
            eobj_pos = []
            for t in step.get("targetEobj", []):
                need.add("eobj-interact")
                lv = snap["level"].get(str(t.get("levelRow")))
                if not lv:
                    bad(qid, f"seq {seq}: EObj {t.get('eobjId')} has no Level row in the snapshot")
                    continue
                if lv["object"] != t["eobjId"] or lv["levelType"] != 45 or lv["territoryId"] != t.get("territoryId") or not near(lv["position"], t["position"]):
                    bad(qid, f"seq {seq}: EObj {t['eobjId']} placement differs from Level row {t['levelRow']}")
                eobj_pos.append((t["eobjId"], lv))
                spawn_seqs = lis.get((t["eobjId"], 0, 0))
                if spawn_seqs is not None and seq not in spawn_seqs and step.get("kills"):
                    bad(qid, f"seq {seq}: EObj {t['eobjId']} listener spawns at sequence(s) {spawn_seqs}, not this step")
            for k in step.get("kills", []):
                need.add("event-enemies")
                name = snap["bnpcName"].get(str(k["bnpcNameId"]))
                if k["name"] != name:
                    bad(qid, f"seq {seq}: kill name {k['name']!r} != BNpcName {k['bnpcNameId']} sheet {name!r}")
                ev = k.get("eventEnemy")
                if not ev:
                    bad(qid, f"seq {seq}: kill {k['name']} has no eventEnemy placement")
                    continue
                lv = snap["level"].get(str(ev["levelRow"]))
                if not lv:
                    bad(qid, f"seq {seq}: kill Level row {ev['levelRow']} not in the snapshot")
                    continue
                pl = ev["placement"]
                if pl["levelId"] != ev["levelRow"] or pl["levelType"] != 9 or lv["object"] != k["bnpcBaseId"] or pl["territoryId"] != lv["territoryId"] \
                        or not near(pl["position"], lv["position"]):
                    bad(qid, f"seq {seq}: event enemy placement differs from Level row {ev['levelRow']} (or BNpcBase {k['bnpcBaseId']})")
                # the Lua listener must spawn this row at this sequence for this BNpcBase
                sp = lis.get((k["bnpcBaseId"], ev["levelRow"], 3))
                if sp is None or seq not in sp:
                    bad(qid, f"seq {seq}: Lua listener rows do not spawn Level row {ev['levelRow']} (BNpcBase {k['bnpcBaseId']}) at sequence {seq}: {sp}")
                # proximity to this step's EObj
                if eobj_pos:
                    dmin = min(dist(pl["position"], l["position"]) for _, l in eobj_pos)
                    if dmin > PROXIMITY_M:
                        bad(qid, f"seq {seq}: kill row {ev['levelRow']} is {dmin:.1f} m from the nearest EObj of the step (> {PROXIMITY_M} m)")
                    if any(l["territoryId"] != pl["territoryId"] for _, l in eobj_pos):
                        bad(qid, f"seq {seq}: kill and EObj territories differ")
                # spawn availability (event enemy: never ambient)
                sf = spawn_file(pl["territoryId"])
                status = {"quest": qid, "seq": seq, "name": k["name"], "bnpcNameId": k["bnpcNameId"], "bnpcBaseId": k["bnpcBaseId"], "levelRow": ev["levelRow"],
                          "territory": pl["territoryId"], "availability": "event-spawn-required"}
                if sf is None:
                    bad(qid, f"seq {seq}: no spawn dataset for territory {pl['territoryId']}")
                else:
                    ls = [r for r in sf["separate"]["levelSheet"] if r["levelRowId"] == ev["levelRow"]]
                    if len(ls) != 1:
                        bad(qid, f"seq {seq}: spawns/{pl['territoryId']}.json has {len(ls)} levelSheet rows for {ev['levelRow']}")
                    else:
                        r = ls[0]
                        twin = r.get("legacyTwin") or {}
                        status["levelSheetBaseOk"] = r["bnpcBase"]["value"] == k["bnpcBaseId"]
                        status["legacyTwinNameOk"] = twin.get("bnpcNameId") == k["bnpcNameId"] and twin.get("tcName") == k["name"]
                        status["legacyTwinGroup"] = twin.get("groupKey")
                        if not status["levelSheetBaseOk"]:
                            bad(qid, f"seq {seq}: levelSheet BNpcBase {r['bnpcBase']['value']} != {k['bnpcBaseId']} for row {ev['levelRow']}")
                        if not status["legacyTwinNameOk"]:
                            bad(qid, f"seq {seq}: legacy twin of row {ev['levelRow']} is {twin.get('bnpcNameId')}/{twin.get('tcName')}, expected {k['bnpcNameId']}/{k['name']}")
                        if not any(p["instanceId"] == ev["levelRow"] for g in sf["separate"]["legacyQuest"] for p in g["points"]):
                            bad(qid, f"seq {seq}: no legacyQuest point with instanceId {ev['levelRow']}")
                    amb = [g for g in sf["ambient"] if g["bnpcName"]["id"]["value"] == k["bnpcNameId"]]
                    status["ambientGroupsSameName"] = len(amb)   # informational only; an ambient mob does not satisfy an event enemy
                    status["label"] = "name sheet MEASURED; Level row -> name binding INFERRED (legacy twin)"
                rows.append(status)
            for it in step.get("eventItems", []):
                if snap["eventItem"].get(str(it["eventItemId"])) != it["name"]:
                    bad(qid, f"seq {seq}: event item {it['eventItemId']} name {it['name']!r} != sheet {snap['eventItem'].get(str(it['eventItemId']))!r}")
            for a in step.get("actionIds", []):
                need.add("use-action")
                if str(a) not in snap["action"]:
                    bad(qid, f"seq {seq}: action {a} not in snapshot")
        if d.get("questBattles"):
            need.add("quest-battle")
        if not need <= caps:
            bad(qid, f"capabilities {sorted(caps)} lack {sorted(need - caps)} required by the steps")
    if live_tables:
        _live(Path(tools_dir) if tools_dir else repo / "tools/job_audit", Path(live_tables), snap, bad)
    return issues, rows


def _npc(d, qid, t, snap, bad):
    eid = t["enpcBaseId"]
    if t.get("name") != snap["enpc"].get(str(eid)):
        bad(qid, f"NPC {eid} name {t.get('name')!r} != sheet {snap['enpc'].get(str(eid))!r}")
    lv = snap["level"].get(str(t.get("levelRow")))
    if not lv or lv["object"] != eid or lv["territoryId"] != t.get("territoryId") or not near(lv["position"], t.get("position", [])):
        bad(qid, f"NPC {eid} placement differs from Level row {t.get('levelRow')}")


def _live(tools_dir, tables, snap, bad):
    sys.path.insert(0, str(tools_dir))
    from local_excel import read_sheet  # noqa: PLC0415
    L = read_sheet(tables, "Level").rows
    for rid, lv in snap["level"].items():
        r = L.get(int(rid))
        if r is None or (r["Column5"], r["Column8"], r["Column9"]) != (lv["object"], lv["territoryId"], lv["levelType"]) \
                or not near([r["Column0"], r["Column1"], r["Column2"]], lv["position"], 0.001):
            bad(0, f"snapshot Level row {rid} differs from the installed sheet")
    for sheet, key in (("BNpcName", "bnpcName"), ("ENpcResident", "enpc"), ("Quest", "quest"), ("EventItem", "eventItem"), ("Action", "action")):
        rws = read_sheet(tables, sheet, source_columns={0}).rows
        for i, name in snap[key].items():
            if rws.get(int(i), {}).get("Column0") != name:
                bad(0, f"snapshot {sheet} {i} {name!r} differs from the installed sheet")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument("--live-tables", default=None)
    ap.add_argument("--tools-dir", default=None, help="folder holding local_excel.py (default <repo>/tools/job_audit)")
    ap.add_argument("--report", default=None)
    a = ap.parse_args()
    issues, rows = check(a.repo, a.live_tables, a.tools_dir)
    rep = {"issues": issues, "eventEnemyAvailability": rows}
    if a.report:
        Path(a.report).write_text(json.dumps(rep, ensure_ascii=False, indent=1) + "\n", "utf-8")
    for r in rows:
        print("event-enemy", r["quest"], f"seq {r['seq']}", r["name"], f"row {r['levelRow']} t{r['territory']}", r["availability"], "twin-name-ok" if r.get("legacyTwinNameOk") else "TWIN-NAME-MISMATCH")
    for i in issues:
        print("ISSUE", i["quest"], i["issue"])
    print(f"{len(rows)} event-enemy kills checked, {len(issues)} issues")
    sys.exit(1 if issues else 0)


if __name__ == "__main__":
    main()
