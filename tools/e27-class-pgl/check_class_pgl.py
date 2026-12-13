"""Checker for data/original-client/quests/e27-class-PGL (E27 lane class-PGL).

Validates names (verbatim vs the installed TC sheets), NPC / EObj placements (vs class-PGL-MNK.json client-sheet rows), kill targets'
BNpcName (and the (BNpcName, BNpcBase) pair vs spawns/<terr>.json), event-enemy Level rows vs legacyQuest instanceIds, and the register
(nothing registrable while a needed capability is not in event_flow.SUPPORTED_CAPABILITIES).
Spawn availability is legacy_layout_candidate data (runtime_ready=false), never a measurement of the installed 7.3 client.
Usage: py check_class_pgl.py [--repo ROOT] [--defs DIR] [--tables DIR] [--no-sheets]   (exit 0 = no issues)
"""
from __future__ import annotations
import argparse, json, math, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_class_pgl as B


def served_from_repo(repo: Path):
    t = (repo / "work/original-client-run/event_flow.py").read_text("utf-8")
    m = re.search(r"^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", t, re.M)
    front = set(re.findall(r"'([^']+)'", m.group(1))) if m else set()
    source = (repo / 'src/Reimagined.Runs/ClientQuests.cs').read_text('utf-8')
    rules = re.search(r'FrontServedCapabilities\s*=[^{]*\{([^}]*)\}', source)
    if not front or not rules or front != set(re.findall(r'"([^"]+)"', rules.group(1))):
        raise ValueError('Front and rules capability lists missing or different')
    return front


class Ctx:
    def __init__(self, repo: Path, tables: Path | None):
        self.repo = repo
        self.cls = {q["questId"]: q for q in B.jload(repo / "data/original-client/quests/class-PGL-MNK.json")["quests"]}
        self.spawns = B.spawn_index(repo)
        self.sheets = B.sheet_names(repo, tables) if tables else None
        self.served = served_from_repo(repo)


def dist_xz(a, b):
    return math.hypot(a[0] - b[0], a[2] - b[2])


def check_def(d: dict, cx: Ctx) -> list[str]:
    qid = d.get("questId")
    out = []
    bad = lambda m: out.append(f"{qid}: {m}")
    src = cx.cls.get(qid)
    if src is None:
        return [f"{qid}: not in class-PGL-MNK.json"]
    if d.get("schema") != B.SCHEMA:
        bad("schema")
    if d.get("name") != src["name"] or d.get("level") != src["level"] or d.get("nativeId") != src["nativeId"]:
        bad(f"name/level/nativeId differ from client-sheet row ({src['name']}, {src['level']}, {src['nativeId']})")
    if d.get("registrable") is not False:
        bad("registrable must be false in this lane")
    # capabilities: re-derived from the steps, and missing = needed - served
    derived = set()
    for s in d["steps"]:
        derived |= B.step_capabilities({**s, "kills": [{"conditionType": k["conditionType"]} for k in s["kills"]]})
    if d["questBattles"]:
        derived.add("quest-battle")
    if set(d["capabilitiesNeeded"]) != derived or sorted(derived) != d["capabilitiesDerived"]:
        bad(f"capabilitiesNeeded {d['capabilitiesNeeded']} != derived from steps {sorted(derived)}")
    served = cx.served if cx.served is not None else B.SERVED
    if set(d["capabilitiesMissing"]) != derived - served:
        bad(f"capabilitiesMissing {d['capabilitiesMissing']} != needed - served {sorted(derived - served)}")
    # steps vs source rows
    src_steps = [(s["seq"], s["type"]) for s in src["steps"]]
    if [(s["seq"], s["type"]) for s in d["steps"]] != src_steps:
        bad("step list differs from client-sheet steps")
    for ds, ss in zip(d["steps"], src["steps"]):
        sact = {(a["id"], a["kind"]): a for a in ss.get("actors", [])}
        for t in ds["targets"]:
            a = sact.get((t["id"], t["kind"]))
            if a is None:
                bad(f"seq {ds['seq']}: target {t['kind']} {t['id']} not an actor of the source step")
                continue
            if t["name"] != a.get("name"):
                bad(f"seq {ds['seq']}: {t['kind']} {t['id']} name {t['name']!r} != source {a.get('name')!r}")
            if cx.sheets is not None and t["kind"] in ("ENpcResident", "EObj"):
                sh = cx.sheets["ENpcResident" if t["kind"] == "ENpcResident" else "EObjName"]
                got = (sh.rows.get(t["id"]) or {}).get("Column0") or None
                if got != t["name"] or got != t["sheetName"]:
                    bad(f"seq {ds['seq']}: {t['kind']} {t['id']} name {t['name']!r} / sheetName {t['sheetName']!r} != TC sheet {got!r}")
            if t["position"] != a.get("position") or t["territoryId"] != a.get("territoryId"):
                bad(f"seq {ds['seq']}: {t['kind']} {t['id']} placement differs from client-sheet Level row")
            if t["kind"] == "ENpcResident" and t["position"] is None and t["placementLabel"] == "client-sheet":
                bad(f"seq {ds['seq']}: ENpc {t['id']} claims client-sheet placement without a position")
        raw = {}
        for k in ss.get("kill", []):
            raw.setdefault(k["bnpcBaseId"], set()).update((r["conditionType"], r["conditionValue"]) for r in k["rawListenerRows"])
        if {k["bnpcBaseId"] for k in ds["kills"]} != set(raw):
            bad(f"seq {ds['seq']}: kill bases differ from source listener rows")
        for k in ds["kills"]:
            kill_issues(d, ds, k, raw.get(k["bnpcBaseId"], set()), cx, bad)
    for qb in d["questBattles"]:
        if qb["bnpcNameBound"] is not False:
            bad(f"quest battle {qb['questBattleId']}: pop bases have no BNpcName evidence; must stay unbound")
    if [b["questBattleId"] for b in d["questBattles"]] != [b["questBattleId"] for b in src.get("questBattles", [])]:
        bad("quest battle identity changed")
    if not d.get("blockers") or d["blockers"] != B.BLOCKERS[qid]["blockers"]:
        bad("missing or changed blockers")
    return out


def kill_issues(d, ds, k, rawrows, cx, bad):
    seq, base, ct = ds["seq"], k["bnpcBaseId"], k["conditionType"]
    if {(ct, v) for v in k["conditionValues"]} != rawrows:
        bad(f"seq {seq}: base {base} listener rows differ from client-sheet ({sorted(rawrows)})")
    if ct == 0:
        if k["bnpcNameId"] is not None or k["name"] is not None:
            bad(f"seq {seq}: base {base} ConditionType 0 carries no BNpcName; a name was selected")
        return
    nid, name = k["bnpcNameId"], k["name"]
    if nid is None or not name:
        bad(f"seq {seq}: base {base} unbound but ConditionType {ct}")
        return
    if cx.sheets is not None and (cx.sheets["BNpcName"].rows.get(nid) or {}).get("Column0") != name:
        bad(f"seq {seq}: BNpcName {nid} is {(cx.sheets['BNpcName'].rows.get(nid) or {}).get('Column0')!r} in the TC sheet, definition says {name!r}")
    if ct == 1 and nid != k["conditionValues"][0]:
        bad(f"seq {seq}: BNpcName {nid} != listener ConditionValue {k['conditionValues'][0]}")
    text = " ".join([ds.get("journalText") or ""] + [t["text"] for t in ds["todos"]])
    if name not in text and ct == 1:
        bad(f"seq {seq}: BNpcName {name!r} not in this step's ToDo / journal text")
    sp = k.get("spawn") or []
    if not sp:
        bad(f"seq {seq}: no spawn dataset entry for ({nid}, base {base})")
        return
    for s in sp:
        t = s["territoryId"]
        pool = cx.spawns.get(t, {"ambient": [], "quest": []})
        grp = [g for g in pool["ambient"] + pool["quest"] if g["groupKey"] == s["groupKey"]]
        if not grp or grp[0]["bnpcBase"]["value"] != base or grp[0]["bnpcName"]["id"]["value"] != nid:
            bad(f"seq {seq}: spawn group {s['groupKey']} missing or not ({nid}, {base}) in spawns/{t}.json")
            continue
        ids = {p["instanceId"] for p in grp[0]["points"]}
        if ct == 3 and (set(s.get("matchedInstanceIds", [])) != set(k["conditionValues"]) or not set(k["conditionValues"]) <= ids):
            bad(f"seq {seq}: listener Level rows {k['conditionValues']} are not all instanceIds of {s['groupKey']}")
        if s["pointCount"] != len(grp[0]["points"]):
            bad(f"seq {seq}: pointCount {s['pointCount']} != spawns file {len(grp[0]['points'])}")
        if s.get("tier") != "legacy_layout_candidate" or s.get("runtimeReady") is not False:
            bad(f"seq {seq}: spawn evidence must be labelled legacy_layout_candidate / runtimeReady false")
        # spawn availability against the ToDo area circle(s) of the same territory
        areas = [a for t_ in ds["todos"] for a in t_["area"] if a["territoryId"] == t]
        if areas and not any(dist_xz(p["position"], a["position"]) <= a["radius"] for p in grp[0]["points"] for a in areas):
            bad(f"seq {seq}: no spawn point of {s['groupKey']} lies inside the ToDo area circle in terr {t}")


def check_register(reg: dict, defs: dict, cx: Ctx) -> list[str]:
    out = []
    if reg.get("enabled") is not False:
        out.append("register.json: enabled must be false")
    served = cx.served if cx.served is not None else B.SERVED
    if [r["questId"] for r in reg.get("blocked", [])] != B.QUESTS:
        out.append("blocked list differs from PGL quest order")
    for r in reg.get("register", []):
        d = defs.get(r)
        if d is None or d["capabilitiesMissing"] or not d.get("registrable"):
            out.append(f"register.json: {r} is registered but needs {d and d['capabilitiesMissing']}")
    for b in reg.get("blocked", []):
        d = defs.get(b["questId"])
        if d is None or b["capabilitiesMissing"] != d["capabilitiesMissing"]:
            out.append(f"register.json: blocked entry {b['questId']} differs from its definition")
    if cx.served is not None and cx.served != B.SERVED:
        out.append(f"drift: event_flow.SUPPORTED_CAPABILITIES is {sorted(cx.served)}, definitions were built for {sorted(B.SERVED)}")
    pj = B.jload(cx.repo / "data/original-client/quests/playable.json")
    listed = {q["questId"] for q in pj["quests"]}
    for qid, d in defs.items():
        if d.get("inPlayableJson") != (qid in listed):
            out.append(f"{qid}: inPlayableJson={d.get('inPlayableJson')} but playable.json lists it: {qid in listed}")
    return out


def run(repo: Path, defs_dir: Path, tables: Path | None) -> list[str]:
    cx = Ctx(repo, tables)
    defs = {int(p.stem): B.jload(p) for p in sorted(defs_dir.glob("[0-9]*.json"))}
    issues = []
    if set(defs) != set(B.QUESTS):
        issues.append(f"definition files {sorted(defs)} != expected {sorted(B.QUESTS)}")
    for qid, d in defs.items():
        if d.get("questId") != qid:
            issues.append(f"{qid}.json: questId {d.get('questId')}")
        issues += check_def(d, cx)
    issues += check_register(B.jload(defs_dir / "register.json"), defs, cx)
    return issues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument("--defs", default=None)
    ap.add_argument("--tables", default=str(B.TABLES))
    ap.add_argument("--no-sheets", action="store_true")
    a = ap.parse_args()
    repo = Path(a.repo)
    defs_dir = Path(a.defs) if a.defs else repo / "data/original-client/quests/e27-class-PGL"
    tables = None if a.no_sheets else Path(a.tables)
    if tables is None:
        print("SKIPPED: TC sheet name checks (--no-sheets)")
    issues = run(repo, defs_dir, tables)
    for i in issues:
        print("ISSUE", i)
    print(f"{len(issues)} issue(s); {len(list(defs_dir.glob('[0-9]*.json')))} definitions")
    sys.exit(1 if issues else 0)


if __name__ == "__main__":
    main()
