"""Checker for lane qb-3 quest-battle instance data (data/original-client/quest-battles/e27-3/).

Engineering check only: it proves the files agree with the installed TC sheets and keep the naming gate;
it says nothing about client behaviour.

Run from the repo root:
  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/quest-battles-e27/check_qb_e27_3.py
Options: --project <repo root>, --dir <folder> (default data/original-client/quest-battles/e27-3), --offline (skip TC sheet checks),
         --selftest (mutates copies in memory and requires each mutation to be caught).
Read-only: never writes a file. Exit 0 = no issues.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
DEFAULT_DIR = PROJECT / "data/original-client/quest-battles/e27-3"
STATUSES = {"bound", "candidate", "open", "enpc-level"}


def load(dirpath: Path):
    reg = json.loads((dirpath / "register.json").read_text("utf-8"))
    battles = {}
    for p in sorted(dirpath.glob("qb-*.json")):
        battles[p.name] = json.loads(p.read_text("utf-8"))
    return reg, battles


def structural(reg, battles):
    issues = []
    if reg.get("schema") != "e27-quest-battle-register/1":
        issues.append("register schema")
    listed = {Path(b["file"]).name: b for b in reg.get("battles", [])}
    if set(listed) != set(battles):
        issues.append(f"register/file mismatch: {sorted(set(listed) ^ set(battles))}")
    ids = [b["questBattleId"] for b in reg.get("battles", [])]
    if len(ids) != len(set(ids)) or ids != reg.get("part", {}).get("questBattleIds"):
        issues.append("register questBattleIds not unique or differ from part list")
    for name, d in battles.items():
        qb = d.get("questBattleId")
        tag = f"QB{qb}"
        if d.get("schema") != "e27-quest-battle-instance/1":
            issues.append(f"{tag}: schema")
        if name != f"qb-{qb}.json":
            issues.append(f"{tag}: file name {name}")
        r = listed.get(name)
        if r and (r.get("status") != d.get("status") or r.get("enemies") != len(d.get("enemies", []))):
            issues.append(f"{tag}: register row differs from file")
        en = d.get("enemies") or []
        everything = en + (d.get("allies") or [])
        for e in everything:
            st = e.get("status")
            if st not in STATUSES:
                issues.append(f"{tag} {e.get('param')}: status {st}")
            if st == "bound" and not e.get("placementEvidence"):
                issues.append(f"{tag} {e.get('param')}: bound without placementEvidence")
            if st == "candidate" and (not e.get("bnpcNameId") or not e.get("displayNameTC")):
                issues.append(f"{tag} {e.get('param')}: candidate without bnpcNameId/displayNameTC")
            if st == "open" and e.get("side") == "enemy" and e.get("bnpcNameId") and e.get("tcLevelRow"):
                issues.append(f"{tag} {e.get('param')}: open row carries a name id")
            if st == "enpc-level" and not e.get("enpcResidentId"):
                issues.append(f"{tag} {e.get('param')}: enpc row without ENpcResident id")
        all_bound = bool(en) and all(e.get("status") == "bound" for e in en) and \
            all(e.get("status") in ("bound", "enpc-level") for e in d.get("allies") or []) and \
            (d.get("prompt") or {}).get("status") != "OPEN"
        if d.get("status") not in ("closed", "open-for-entry"):
            issues.append(f"{tag}: battle status {d.get('status')}")
        if d.get("status") != "closed" and not all_bound:
            issues.append(f"{tag}: battle not closed although an enemy/ally/prompt is unbound")
        if d.get("status") == "closed" and not d.get("closedReasons"):
            issues.append(f"{tag}: closed without reasons")
        sh = d.get("sheet") or {}
        if d.get("levelSync") != sh.get("levelSync"):
            issues.append(f"{tag}: levelSync differs from sheet copy")
        tl = d.get("timeLimit") or {}
        if tl.get("value") != sh.get("timeLimit") or (tl.get("value") and tl.get("timeLimitS") != tl["value"] * 60):
            issues.append(f"{tag}: timeLimit")
        if not d.get("territories"):
            issues.append(f"{tag}: no territory")
        if not d.get("quests"):
            issues.append(f"{tag}: no quest")
        for q in d.get("quests") or []:
            if not q.get("battleSteps"):
                issues.append(f"{tag} quest {q.get('questId')}: no battle step record")
    return issues


def tc_checks(battles, project=PROJECT):
    sys.path.insert(0, str(project / "work" / "quest-data"))
    import common as C  # read-only sheet reader

    def sheet(name, rows=None, schema=True):
        d = C.S.read(C.EXD, name, C.SCHEMAS.get(name) if schema else None, rows=rows)
        return {k: (v[0] if isinstance(v, list) else v) for k, v in d.items()}

    issues = []
    ids = {d["questBattleId"] for d in battles.values()}
    qbs = sheet("QuestBattle", rows=ids)
    tts = sheet("TerritoryType")
    cfcs = sheet("ContentFinderCondition")
    level = C.rd("Level")
    names = sheet("BNpcName", schema=False)
    places = sheet("PlaceName", schema=False)
    enpc = sheet("ENpcResident")
    for d in battles.values():
        qb = d["questBattleId"]
        tag = f"QB{qb}"
        row = qbs.get(qb) or {}
        sh = d["sheet"]
        for k_file, k_sheet in (("quest", "Quest"), ("timeLimit", "TimeLimit"), ("levelSync", "LevelSync"),
                                ("questBattleScene", "QuestBattleScene")):
            if sh.get(k_file) != row.get(k_sheet):
                issues.append(f"{tag}: QuestBattle.{k_sheet} {row.get(k_sheet)} != {sh.get(k_file)}")
        params = {}
        for i in range(1000):
            ins = row.get(f"QuestBattleParams[{i}].ScriptInstruction")
            if ins is None:
                break
            if ins:
                params[ins] = row.get(f"QuestBattleParams[{i}].ScriptValue")
        want_tt = sorted(k for k, v in tts.items() if v.get("QuestBattle") == qb)
        got_tt = [t["territoryTypeId"] for t in d["territories"]]
        if want_tt != got_tt:
            issues.append(f"{tag}: territories {got_tt} != sheet {want_tt}")
        terr_ids = set(got_tt)
        for t in d["territories"]:
            v = tts.get(t["territoryTypeId"]) or {}
            if t.get("name") != v.get("Name") or t.get("bg") != v.get("Bg"):
                issues.append(f"{tag}: TerritoryType {t['territoryTypeId']} name/bg")
            pn = t.get("placeName") or {}
            if pn.get("id") != v.get("PlaceName") or pn.get("text") != (places.get(v.get("PlaceName")) or {}).get("Column0"):
                issues.append(f"{tag}: PlaceName text not verbatim")
            c = t.get("cfc") or {}
            crow = cfcs.get(v.get("ContentFinderCondition")) or {}
            if c.get("id") != v.get("ContentFinderCondition") or crow.get("TerritoryType") != t["territoryTypeId"] \
                    or crow.get("Content") != qb or crow.get("ClassJobLevelSync") != d["levelSync"]:
                issues.append(f"{tag}: CFC cross-reference (TT->CFC->QB, sync)")
            for s in t.get("startCandidates") or []:
                lv = level.get(s["levelRow"])
                if not lv or lv.get("Type") != 40 or lv.get("Territory") != t["territoryTypeId"]:
                    issues.append(f"{tag}: start candidate {s['levelRow']} not a PopRange row of the territory")
        for e in (d.get("enemies") or []) + (d.get("allies") or []):
            p = e.get("param")
            if params.get(p) != e.get("levelRow"):
                issues.append(f"{tag} {p}: param value {params.get(p)} != levelRow {e.get('levelRow')}")
            lv = level.get(e.get("levelRow"))
            if not e.get("tcLevelRow"):
                if lv is not None:
                    issues.append(f"{tag} {p}: marked not-a-Level-row but the row exists")
                rn = e.get("referenceName")
                if rn and rn.get("bnpcNameId") and rn.get("displayNameTC") != (names.get(rn["bnpcNameId"]) or {}).get("Column0"):
                    issues.append(f"{tag} {p}: referenceName text not verbatim")
                continue
            if lv is None:
                issues.append(f"{tag} {p}: Level row {e.get('levelRow')} missing")
                continue
            if lv.get("Territory") not in terr_ids or lv.get("Territory") != e.get("levelTerritory"):
                issues.append(f"{tag} {p}: Level.Territory {lv.get('Territory')} not the battle territory")
            if lv.get("Type") != e.get("levelType"):
                issues.append(f"{tag} {p}: Level.Type")
            pos = e.get("position") or [None] * 3
            if any(abs(a - b) > 0.01 for a, b in zip(pos, (lv["X"], lv["Y"], lv["Z"]))):
                issues.append(f"{tag} {p}: position differs from Level row")
            if e.get("status") == "enpc-level":
                if lv.get("Object") != e.get("enpcResidentId") or \
                        e.get("enpcName") != (enpc.get(e["enpcResidentId"]) or {}).get("Singular"):
                    issues.append(f"{tag} {p}: ENpcResident id/name")
                continue
            if lv.get("Object") != (e.get("base") or {}).get("bnpcBaseId"):
                issues.append(f"{tag} {p}: Level.Object {lv.get('Object')} != bnpcBaseId")
            nid = e.get("bnpcNameId")
            if nid:
                tc = (names.get(nid) or {}).get("Column0")
                if not tc or tc != e.get("displayNameTC"):
                    issues.append(f"{tag} {p}: displayNameTC {e.get('displayNameTC')!r} != BNpcName {nid} {tc!r}")
            elif e.get("displayNameTC"):
                issues.append(f"{tag} {p}: display name without BNpcName id")
    return issues


def selftest(reg, battles):
    """Each mutation must produce at least one structural issue; the untouched data must produce none."""
    base = structural(reg, battles)
    failures = []
    name = next(iter(battles))

    def mutated(fn):
        b = copy.deepcopy(battles)
        r = copy.deepcopy(reg)
        fn(b[name], r)
        return structural(r, b)

    cases = {
        "bound-without-evidence": lambda d, r: d["enemies"][0].update(status="bound", placementEvidence=None),
        "open-battle-with-unbound": lambda d, r: (d.update(status="open-for-entry"),
                                                   [x.update(status="candidate") for x in d["enemies"]]),
        "candidate-without-name": lambda d, r: d["enemies"][0].update(status="candidate", displayNameTC=None),
        "unknown-status": lambda d, r: d["enemies"][0].update(status="maybe"),
        "levelsync-drift": lambda d, r: d.update(levelSync=(d["levelSync"] or 0) + 1),
        "register-drift": lambda d, r: r["battles"].pop(),
    }
    for label, fn in cases.items():
        if not mutated(fn):
            failures.append(label)
    return base, failures


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(DEFAULT_DIR))
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--project", default=str(PROJECT), help="repo root holding work/quest-data (sheet reader)")
    a = ap.parse_args()
    reg, battles = load(Path(a.dir))
    if a.selftest:
        base, failures = selftest(reg, battles)
        print(json.dumps({"selftest": "fail" if failures or base else "ok", "uncaught": failures, "baseIssues": base[:20]},
                         ensure_ascii=False))
        return 1 if failures or base else 0
    issues = structural(reg, battles)
    tc = "skipped (--offline)"
    if not a.offline:
        issues += tc_checks(battles, Path(a.project))
        tc = "checked"
    counts = {}
    for d in battles.values():
        for e in d.get("enemies") or []:
            counts[e["status"]] = counts.get(e["status"], 0) + 1
    print(json.dumps({"battles": len(battles), "closed": sum(d["status"] == "closed" for d in battles.values()),
                      "enemyStatus": counts, "tcSheets": tc, "issues": len(issues), "first": issues[:30]},
                     ensure_ascii=False))
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
