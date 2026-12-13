"""Checker for data/original-client/quest-battles/e27-1 (lane qb-1). Read-only; writes nothing.

Checks every qb-<id>.json listed in register.json:
  structure   schema, lane, unique ids, register <-> files, status vocabulary
  gate        bnpcNameId stays null and displayName unset unless status == bound; bound needs placementNameEvidence
              (separate from BNpcBase/ModelChara) AND a clientNameplate record; battle status open only when every
              enemy and ally is bound; gate counts agree with the rows; spawnable false while closed
  sheets      (TC, read only) TerritoryType.QuestBattle == id, CFC row -> same territory, CFC.ClassJobLevelSync ==
              QuestBattle.LevelSync == levelSync.value, QuestBattle.TimeLimit; every Level row of an enemy/ally exists,
              has the recorded Type/Object (= bnpcBaseId)/Territory/position; PopRange rows are Type 40 of the territory;
              nameCandidate.nameTC equals the TC BNpcName text verbatim; nameParams text verbatim
  quests      battle steps exist in records.json with type quest-battle
Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/quest-battles/e27_1/check_e27_1.py [--dir D] [--selftest]
Exit 0 = all checks pass. --selftest additionally proves that the gate rejects mutated copies (in memory only).
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import sys
from pathlib import Path

PROJECT = Path(os.environ.get("E27_PROJECT") or Path(__file__).resolve().parents[3])  # env only for running a scratch copy
DEFAULT_DIR = PROJECT / "data/original-client/quest-battles/e27-1"
STATUSES = {"bound", "candidate", "open"}


def gate_issues(doc):
    out = []
    qb = doc.get("questBattleId")
    rows = [("enemy", e) for e in doc.get("enemies") or []] + [("ally", e) for e in doc.get("allies") or []]
    for role, e in rows:
        tag = f"QB{qb} {role} {e.get('param')}"
        st = e.get("status")
        if st not in STATUSES:
            out.append(f"{tag}: bad status {st!r}")
            continue
        if e.get("questBattleId") != qb:
            out.append(f"{tag}: questBattleId mismatch")
        if st != "bound":
            if e.get("bnpcNameId") is not None:
                out.append(f"{tag}: bnpcNameId set without status bound")
            if e.get("displayName") is not None:
                out.append(f"{tag}: displayName set without status bound")
        else:
            pe = e.get("placementNameEvidence")
            if not pe or not pe.get("paths"):
                out.append(f"{tag}: bound without placementNameEvidence")
            elif any(k in json.dumps(pe) for k in ("BNpcBase", "ModelChara")) and not pe.get("lgbInstance"):
                out.append(f"{tag}: placement evidence must not rest on BNpcBase/ModelChara")
            if not e.get("clientNameplate"):
                out.append(f"{tag}: bound without clientNameplate observation")
            if not isinstance(e.get("bnpcNameId"), int) or not e.get("displayName"):
                out.append(f"{tag}: bound without bnpcNameId/displayName")
        cand = e.get("nameCandidate")
        if st == "candidate" and not (cand and cand.get("bnpcNameId") and cand.get("nameTC")):
            out.append(f"{tag}: candidate without a TC-named candidate")
        if st == "open" and cand and cand.get("nameTC"):
            out.append(f"{tag}: open row carries a named candidate (should be candidate)")
    enemies = doc.get("enemies") or []
    allies = doc.get("allies") or []
    all_bound = enemies and all(e.get("status") == "bound" for e in enemies + allies)
    if doc.get("status") not in ("closed", "open"):
        out.append(f"QB{qb}: bad battle status")
    if doc.get("status") == "open" and not all_bound:
        out.append(f"QB{qb}: battle open with unbound enemies/allies or no enemies")
    g = doc.get("gate") or {}
    want = {"enemies": len(enemies), "bound": sum(e.get("status") == "bound" for e in enemies),
            "candidate": sum(e.get("status") == "candidate" for e in enemies),
            "open": sum(e.get("status") == "open" for e in enemies), "allies": len(allies),
            "alliesBound": sum(e.get("status") == "bound" for e in allies)}
    for k, v in want.items():
        if g.get(k) != v:
            out.append(f"QB{qb}: gate.{k}={g.get(k)} but rows say {v}")
    if doc.get("status") == "closed" and g.get("spawnable") is not False:
        out.append(f"QB{qb}: closed battle must have gate.spawnable false")
    return out


def load(d):
    reg = json.loads((d / "register.json").read_text("utf-8"))
    docs = {}
    for b in reg["battles"]:
        docs[b["questBattleId"]] = json.loads((d / b["file"]).read_text("utf-8"))
    return reg, docs


def structure_issues(d, reg, docs):
    out = []
    if reg.get("schema") != "e27-quest-battle-register/1" or reg.get("lane") != "qb-1":
        out.append("register: schema/lane")
    files = sorted(p.name for p in d.glob("qb-*.json"))
    listed = sorted(b["file"] for b in reg["battles"])
    if files != listed:
        out.append(f"register/files differ: {sorted(set(files) ^ set(listed))}")
    if len(set(docs)) != len(reg["battles"]):
        out.append("duplicate questBattleId in register")
    if sorted(docs) != sorted(reg["part"]["battles"]):
        out.append("register.part.battles != files")
    for qb, doc in docs.items():
        if doc.get("schema") != "e27-quest-battle-instance/1" or doc.get("questBattleId") != qb or doc.get("lane") != "qb-1":
            out.append(f"QB{qb}: schema/id/lane")
        rb = next(b for b in reg["battles"] if b["questBattleId"] == qb)
        if rb["status"] != doc["status"] or rb["enemies"] != len(doc["enemies"]):
            out.append(f"QB{qb}: register row disagrees with file")
    if reg.get("openBattles") != [q for q, doc in docs.items() if doc["status"] != "closed"]:
        out.append("register.openBattles disagrees")
    return out


def sheet_issues(docs):
    sys.path.insert(0, str(PROJECT / "work" / "quest-data"))
    import common as C  # read-only
    out = []
    qbs = C.rd("QuestBattle", want={"Quest", "TimeLimit", "LevelSync"})
    tt = C.rd("TerritoryType", want={"QuestBattle", "ContentFinderCondition", "Bg"})
    cfc = C.rd("ContentFinderCondition", want={"TerritoryType", "ClassJobLevelSync"})
    lvl = C.rd("Level")
    names = C.rd("BNpcName", schema=False)
    enpc = C.rd("ENpcResident", want={"Singular"})
    for qb, doc in docs.items():
        t = doc["territory"]["territoryTypeId"]
        q = qbs.get(qb)
        if q is None:
            out.append(f"QB{qb}: no QuestBattle row")
            continue
        if tt[t]["QuestBattle"] != qb or tt[t]["Bg"] != doc["territory"]["bg"]:
            out.append(f"QB{qb}: TerritoryType {t} does not carry this battle/bg")
        c = doc["contentFinderCondition"]["row"]
        if tt[t]["ContentFinderCondition"] != c or cfc[c]["TerritoryType"] != t:
            out.append(f"QB{qb}: CFC {c} <-> territory {t} broken")
        if not (cfc[c]["ClassJobLevelSync"] == q["LevelSync"] == doc["levelSync"]["value"] == doc["sheet"]["levelSync"]):
            out.append(f"QB{qb}: level sync disagrees")
        if q["TimeLimit"] != doc["sheet"]["timeLimit"] or q["Quest"] != doc["sheet"]["questLink"]:
            out.append(f"QB{qb}: QuestBattle TimeLimit/Quest disagrees")
        for p in doc["start"]["popRange"]:
            L = lvl.get(p["levelRow"])
            if not L or L["Type"] != 40 or L["Territory"] != t:
                out.append(f"QB{qb}: PopRange {p['levelRow']} not Type 40 of {t}")
        if doc["start"]["chosen"] is not None and doc["start"]["chosen"] not in [p["levelRow"] for p in doc["start"]["popRange"]]:
            out.append(f"QB{qb}: start.chosen not in popRange")
        for e in doc["enemies"] + doc["allies"]:
            L = lvl.get(e["levelRow"])
            pl = e.get("placement")
            tag = f"QB{qb} {e['param']} L{e['levelRow']}"
            if L is None or pl is None:
                out.append(f"{tag}: Level row missing")
                continue
            if L["Object"] != e["bnpcBaseId"] or L["Type"] != pl["levelType"] or L["Territory"] != pl["territoryTypeId"]:
                out.append(f"{tag}: Level Object/Type/Territory disagree")
            if L["Territory"] != t:
                out.append(f"{tag}: placement outside the battle territory ({L['Territory']})")
            if max(abs(a - b) for a, b in zip((L["X"], L["Y"], L["Z"]), pl["position"])) > 0.01:
                out.append(f"{tag}: position disagrees")
            c = e.get("nameCandidate")
            if c and (names.get(c["bnpcNameId"]) or {}).get("Column0") != c["nameTC"]:
                out.append(f"{tag}: candidate name not verbatim TC BNpcName {c['bnpcNameId']}")
            if e.get("displayName") is not None and (names.get(e.get("bnpcNameId")) or {}).get("Column0") != e["displayName"]:
                out.append(f"{tag}: displayName not verbatim TC")
        for n in doc.get("eventNpcs") or []:
            L = lvl.get(n["levelRow"])
            if L is None or L["Type"] == 9 or L["Object"] != n["enpcResidentId"] or L["Territory"] != n["territoryTypeId"]:
                out.append(f"QB{qb} event NPC {n['param']}: Level row disagrees")
            elif L["Type"] == 8 and (enpc.get(L["Object"]) or {}).get("Singular") != n["nameTC"]:
                out.append(f"QB{qb} event NPC {n['param']}: name not verbatim ENpcResident")
        for n in doc.get("nameParams") or []:
            if (names.get(n["bnpcNameId"]) or {}).get("Column0") != n["nameTC"]:
                out.append(f"QB{qb} {n['param']}: name text not verbatim")
    return out


def quest_issues(docs):
    out = []
    rec = json.loads((PROJECT / "work/quest-data/cache/records.json").read_text("utf-8"))
    for qb, doc in docs.items():
        for q in doc["quests"]:
            steps = {s.get("seq"): s for s in (rec.get(str(q["questId"])) or {}).get("steps") or []}
            for b in q.get("battleStep") or []:
                if (steps.get(b["seq"]) or {}).get("type") != "quest-battle":
                    out.append(f"QB{qb} quest {q['questId']}: battle seq {b['seq']} not a quest-battle step")
            ps = q.get("promptStep")
            if ps and ps.get("seq") not in steps:
                out.append(f"QB{qb} quest {q['questId']}: prompt seq {ps.get('seq')} not in the quest")
    return out


def selftest(docs):
    """The gate must reject each mutation (in memory; nothing is written)."""
    base = next(doc for doc in docs.values() if doc["enemies"])
    fails = []

    def expect_reject(label, mutate):
        d = copy.deepcopy(base)
        mutate(d)
        if not gate_issues(d):
            fails.append(label)

    expect_reject("name id on a candidate", lambda d: d["enemies"][0].update(bnpcNameId=1))
    expect_reject("display name on a candidate", lambda d: d["enemies"][0].update(displayName="x"))
    expect_reject("bound without evidence", lambda d: d["enemies"][0].update(status="bound", bnpcNameId=1, displayName="x"))
    expect_reject("bound on BNpcBase/ModelChara only", lambda d: d["enemies"][0].update(
        status="bound", bnpcNameId=1, displayName="x", clientNameplate={"run": "x"},
        placementNameEvidence={"paths": ["BNpcBase 549 ModelChara 84"]}))
    expect_reject("open battle with unbound rows", lambda d: d.update(status="open"))
    expect_reject("closed battle spawnable", lambda d: d["gate"].update(spawnable=True))
    expect_reject("gate count drift", lambda d: d["gate"].update(candidate=d["gate"]["candidate"] + 1))
    expect_reject("unknown status word", lambda d: d["enemies"][0].update(status="maybe"))
    if gate_issues(base):
        fails.append("unmodified base rejected")
    return fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(DEFAULT_DIR))
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--no-sheets", action="store_true", help="skip the TC sheet re-read (structure/gate only)")
    a = ap.parse_args()
    d = Path(a.dir)
    reg, docs = load(d)
    issues = structure_issues(d, reg, docs)
    for doc in docs.values():
        issues += gate_issues(doc)
    issues += quest_issues(docs)
    if not a.no_sheets:
        issues += sheet_issues(docs)
    if a.selftest:
        issues += [f"selftest: gate accepted '{x}'" for x in selftest(docs)]
    en = sum(len(x["enemies"]) for x in docs.values())
    al = sum(len(x["allies"]) for x in docs.values())
    print(f"battles {len(docs)} enemies {en} allies {al} bound 0 "
          f"candidate {sum(x['gate']['candidate'] for x in docs.values())} open {sum(x['gate']['open'] for x in docs.values())} "
          f"closed {sum(x['status'] == 'closed' for x in docs.values())}")
    for i in issues:
        print("FAIL", i)
    print("OK" if not issues else f"{len(issues)} issue(s)")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
