"""Checker for data/original-client/quest-battles/e27-2 (lane qb-2). Read-only; engineering check only, not client behaviour.

Checks every qb-<id>.json against the installed TC sheets (TerritoryType, ContentFinderCondition, QuestBattle, Level,
BNpcBase, BNpcName) and the spec gates of work/e26/specs/wp-quest-battle.md section 5:
- territory / CFC / level sync / time limit cross-references (TerritoryType.QuestBattle == id, CFC solo);
- every PopRange start row is a Level row of type 40 in the battle territory;
- every enemy / scripted ally: Level row exists, Level.Object == bnpcBaseId, BNpcBase.ModelChara recorded as read;
  displayed name == TC BNpcName text verbatim (never invented); `open` rows carry no name;
  `bound` requires placement name evidence AND a client nameplate record (separate from base/model);
- a battle is closed (open=true, enterInstance.enemies='none') unless every enemy and ally is bound and the prompt
  actor is confirmed;
- register.json matches the files and the split of the plan order.
--selftest additionally mutates in-memory copies and expects each gate to fail.

Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/original-client/qb_e27_2/check_qb_e27_2.py [--root <repo>] [--selftest]
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import sys
from pathlib import Path

SCRIPT_PROJECT = Path(os.environ.get("QB_E27_PROJECT") or Path(__file__).resolve().parents[3])
sys.path.insert(0, str(SCRIPT_PROJECT / "work" / "quest-data"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import build_qb_e27_2 as B  # noqa: E402  (split rule only)

STATUSES = {"bound", "candidate", "open"}


class Sheets:
    def __init__(self):
        self.tt = C.rd("TerritoryType")
        self.cfc = C.rd("ContentFinderCondition", want={"TerritoryType", "ContentMemberType", "ClassJobLevelSync"})
        self.qb = C.rd("QuestBattle", want={"Quest", "TimeLimit", "LevelSync"})
        self.lv = C.rd("Level")
        self.names = C.rd("BNpcName", schema=False)
        self.bases = C.rd("BNpcBase", schema=False)


def check_battle(d, S, issues):
    qb = d.get("questBattleId")
    if qb == 29:
        matches = [q for q in d["quests"] if q["questId"] == 66005]
        if len(matches) != 1 or matches[0].get("projectEntry") != B.qb29_entry():
            issues.append("QB29 superseded or inconsistent prompt")
    tag = f"QB{qb}"

    def bad(msg):
        issues.append(f"{tag}: {msg}")

    if d.get("schema") != "e27-quest-battle-instance/1":
        bad("schema")
    terr = d["territory"]["territoryTypeId"]
    trow = S.tt.get(terr) or {}
    if trow.get("QuestBattle") != qb:
        bad(f"TerritoryType {terr}.QuestBattle = {trow.get('QuestBattle')}")
    cfc = d["territory"]["cfc"]
    if trow.get("ContentFinderCondition") != cfc:
        bad("TerritoryType.ContentFinderCondition != cfc")
    crow = S.cfc.get(cfc) or {}
    if crow.get("TerritoryType") != terr:
        bad("CFC.TerritoryType != territory")
    if crow.get("ContentMemberType") != 1:
        bad("CFC not solo (ContentMemberType != 1)")
    qrow = S.qb.get(qb) or {}
    ei = d["enterInstance"]
    if ei["levelSync"] != qrow.get("LevelSync") or d["sheet"]["levelSync"] != qrow.get("LevelSync"):
        bad("levelSync != QuestBattle.LevelSync")
    if ei["timeLimitS"] != (qrow.get("TimeLimit") or 0) * 60:
        bad("timeLimitS != TimeLimit*60")
    if ei["territory"] != terr or ei["cfc"] != cfc:
        bad("enterInstance territory/cfc")
    if ei["handlerKind"] != 0x8006 or ei["handler"] != (0x8006 << 16 | qb):
        bad("handler")
    if qrow.get("Quest") != d["sheet"]["quest"]:
        bad("sheet.quest")
    for p in ei["popRangeAll"]:
        lr = S.lv.get(p["levelRow"]) or {}
        if lr.get("Type") != 40 or lr.get("Territory") != terr:
            bad(f"PopRange row {p['levelRow']} not type 40 in {terr}")
    if ei["start"] and ei["start"]["levelRow"] != ei["popRangeAll"][0]["levelRow"]:
        bad("start is not the first PopRange row")
    rows = d["enemies"] + d["scriptedAllies"]
    if not d["enemies"]:
        bad("no enemy rows")
    for e in rows:
        where = f"{e['role']} {e['param']} ({e['levelRow']})"
        lr = S.lv.get(e["levelRow"])
        if lr is None:
            bad(f"{where}: Level row missing")
            continue
        if lr.get("Object") != e["bnpcBaseId"] or not e["placement"]["objectMatchesBase"]:
            bad(f"{where}: Level.Object {lr.get('Object')} != bnpcBaseId {e['bnpcBaseId']}")
        if lr.get("Type") != 9:
            bad(f"{where}: Level.Type {lr.get('Type')} != 9 (BNpc)")
        base = S.bases.get(e["bnpcBaseId"]) or {}
        if base.get("Column5") != e["identity"]["modelChara"]:
            bad(f"{where}: ModelChara mismatch")
        st = e["status"]
        if st not in STATUSES:
            bad(f"{where}: status {st}")
        if st == "open" and (e["bnpcNameId"] is not None or e["displayNameTC"] is not None):
            bad(f"{where}: open row carries a name")
        if e["bnpcNameId"] is not None:
            tc = (S.names.get(e["bnpcNameId"]) or {}).get("Column0")
            if not tc or tc != e["displayNameTC"]:
                bad(f"{where}: displayNameTC {e['displayNameTC']!r} != TC BNpcName {e['bnpcNameId']} {tc!r}")
        if st == "bound":
            pe = e["placement"].get("nameBindingEvidence")
            if not pe or not e.get("clientNameplate"):
                bad(f"{where}: bound without placement name evidence and client nameplate")
        if st != "open" and e["bnpcNameId"] is None:
            bad(f"{where}: {st} row without bnpcNameId")
    for p in d.get("scriptNameParams") or []:
        if "NOT used" not in p.get("use", ""):
            bad(f"script name param {p['param']} used as a name")
    all_bound = all(e["status"] == "bound" for e in rows)
    confirmed = d["promptActor"]["confirmed"] and (d["promptActor"]["promptNpc"] or d["promptActor"]["promptEobj"])
    if not (all_bound and confirmed):
        if d["open"] is not True or ei["enemies"] != "none":
            bad("battle not closed although enemies are unbound or the prompt actor is unconfirmed")
    if not d["quests"]:
        bad("no quest")
    return all_bound and confirmed


def load_all(folder):
    reg = json.loads((folder / "register.json").read_text("utf-8"))
    docs = {}
    for b in reg["battles"]:
        docs[b["questBattleId"]] = json.loads((folder / b["file"]).read_text("utf-8"))
    return reg, docs


def check_all(reg, docs, folder, S):
    issues = []
    core, boundary, span = B.split_part(B.battle_order())
    if reg["split"]["core"] != core or reg["split"]["boundary"] != boundary or reg["split"]["positions"] != list(span):
        issues.append("register: split differs from the plan order")
    listed = {b["questBattleId"] for b in reg["battles"]}
    if listed != set(core) | set(boundary):
        issues.append("register: battle set differs from core+boundary")
    on_disk = {int(p.stem[3:]) for p in folder.glob("qb-*.json")} if folder else listed
    if on_disk != listed:
        issues.append(f"register: files on disk {sorted(on_disk ^ listed)} not matching")
    opened = 0
    for b in reg["battles"]:
        d = docs[b["questBattleId"]]
        if check_battle(d, S, issues):
            opened += 1
        for k in ("candidate", "open", "bound"):
            if b[k] != sum(e["status"] == k for e in d["enemies"]):
                issues.append(f"register QB{b['questBattleId']}: count {k}")
        if b["closed"] != d["open"]:
            issues.append(f"register QB{b['questBattleId']}: closed flag")
    return issues, opened


def selftest(reg, docs, S):
    qb = reg["split"]["core"][0]
    cases = []

    def run(name, mutate):
        d2 = copy.deepcopy(docs)
        mutate(d2[qb])
        iss = []
        check_battle(d2[qb], S, iss)
        cases.append((name, bool(iss)))

    run("bound-without-evidence", lambda d: d["enemies"][0].update(status="bound"))
    run("invented-name", lambda d: d["enemies"][0].update(displayNameTC=d["enemies"][0]["displayNameTC"] + "X"))
    run("open-with-name", lambda d: d["enemies"][0].update(status="open"))
    run("opened-while-unbound", lambda d: d["enterInstance"].update(enemies="bound"))
    run("wrong-base", lambda d: d["enemies"][0].update(bnpcBaseId=-1))
    run("wrong-sync", lambda d: d["enterInstance"].update(levelSync=99))
    run("wrong-territory", lambda d: d["territory"].update(territoryTypeId=128))
    clean = []
    check_battle(copy.deepcopy(docs[qb]), S, clean)
    cases.append(("clean-copy-passes", not clean))
    stale = copy.deepcopy(docs[29])
    next(q for q in stale["quests"] if q["questId"] == 66005)["projectEntry"]["questSequence"] = 3
    issues = []
    check_battle(stale, S, issues)
    cases.append(("QB29 old prompt", "QB29 superseded or inconsistent prompt" in issues))
    return cases


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(SCRIPT_PROJECT), help="tree holding data/original-client/quest-battles/e27-2")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    folder = Path(args.root) / "data/original-client/quest-battles/e27-2"
    reg, docs = load_all(folder)
    S = Sheets()
    issues, opened = check_all(reg, docs, folder, S)
    enemies = sum(len(d["enemies"]) for d in docs.values())
    status = {k: sum(e["status"] == k for d in docs.values() for e in d["enemies"]) for k in sorted(STATUSES)}
    print(json.dumps({"battles": len(docs), "core": len(reg["split"]["core"]), "boundary": len(reg["split"]["boundary"]),
                      "enemies": enemies, "status": status, "openedBattles": opened, "issues": len(issues)},
                     ensure_ascii=False))
    for i in issues:
        print("ISSUE", i)
    ok = not issues
    if args.selftest:
        for name, passed in selftest(reg, docs, S):
            print(("PASS" if passed else "FAIL"), "selftest", name)
            ok = ok and passed
    print("RESULT", "OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
