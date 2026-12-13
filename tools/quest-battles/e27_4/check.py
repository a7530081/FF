"""Checker for lane qb-4 data (data/original-client/quest-battles/e27-4). Read only; exit 1 on any issue.

Structural checks always; with the installed TC sheets present (default) it re-reads them and checks
every value the files claim as MEASURED:
  - the part split recomputed from the plan equals register.json and the file set
  - each battle is closed, has a reason list, and no enemy/ally is 'bound' (no bnpcNameId set) unless the
    binding carries placement evidence separate from BNpcBase (none does today)
  - candidate BNpcName text equals the TC BNpcName.Singular of that id, verbatim; no candidate text without an id
  - enemy Level rows exist, are BNpc placements (Type 9) in the battle territory and their Object is the BNpcBase
  - TerritoryType.QuestBattle -> qb, TerritoryType.ContentFinderCondition -> CFC row -> TerritoryType back,
    QuestBattle.LevelSync == CFC.ClassJobLevelSync, PopRange start rows are Level Type 40 in that territory
  - register bindings == the union of the file bindings
Usage: python -I -B -X utf8 tools/quest-battles/e27_4/check.py [--dir DIR] [--project ROOT] [--no-sheets]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT = Path(sys.argv[sys.argv.index("--project") + 1]) if "--project" in sys.argv else Path(__file__).resolve().parents[3]
DIR = Path(sys.argv[sys.argv.index("--dir") + 1]) if "--dir" in sys.argv else PROJECT / "data/original-client/quest-battles/e27-4"
NO_SHEETS = "--no-sheets" in sys.argv
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv = [sys.argv[0], "--project", str(PROJECT)]  # build.py reads --project from argv at import
import build as B  # noqa: E402

issues = []


def bad(msg):
    issues.append(msg)


def main():
    reg = json.loads((DIR / "register.json").read_text("utf-8"))
    order = B.plan_order()
    mine, _ = B.split_part(order)
    if reg.get("questBattleIds") != mine:
        bad(f"register questBattleIds {reg.get('questBattleIds')} != plan part {mine}")
    files = sorted(p.name for p in DIR.glob("qb-*.json"))
    if files != sorted(f"qb-{q}.json" for q in mine):
        bad(f"file set {files} does not match the part")
    if reg.get("playable"):
        bad("register.playable must stay empty (no battle is open)")

    sheets = None
    if not NO_SHEETS:
        sheets = {
            "qb": B.C.rd("QuestBattle", want={"LevelSync", "TimeLimit"}),
            "tt": B.C.rd("TerritoryType", want={"QuestBattle", "ContentFinderCondition"}),
            "cfc": B.C.rd("ContentFinderCondition", want={"TerritoryType", "ClassJobLevelSync"}),
            "lv": B.C.rd("Level"),
            "bn": B.rd_story("BNpcName", {"Singular"}),
        }
    union = []
    counts = {"battles": 0, "enemies": 0, "candidate": 0, "open": 0, "bound": 0}
    for q in mine:
        p = DIR / f"qb-{q}.json"
        if not p.exists():
            continue
        d = json.loads(p.read_text("utf-8"))
        counts["battles"] += 1
        tag = f"QB{q}"
        if d.get("schema") != B.SCHEMA or d.get("questBattleId") != q:
            bad(f"{tag}: schema/id")
        if d.get("status") != "closed" or not d.get("closedReasons"):
            bad(f"{tag}: must be closed with reasons")
        if (d.get("instanceMode") or {}).get("enemiesSpawn") is not False:
            bad(f"{tag}: instanceMode.enemiesSpawn must be false")
        if not d.get("quests"):
            bad(f"{tag}: no quest")
        terr = d.get("territory") or {}
        tid = terr.get("territoryTypeId")
        for role in ("enemies", "allies", "otherActors"):
            for x in d.get(role, []):
                bnd = x.get("binding") or {}
                union.append(bnd)
                nm = x.get("name") or {}
                st = bnd.get("status")
                if role == "enemies":
                    counts["enemies"] += 1
                    counts[st if st in counts else "open"] += 1
                if st not in ("candidate", "open", "bound"):
                    bad(f"{tag} {x.get('param')}: status {st}")
                if st == "bound" or bnd.get("bnpcNameId") is not None or nm.get("bnpcNameId") is not None:
                    bad(f"{tag} {x.get('param')}: bound without placement-name evidence")
                cid, ctext = nm.get("candidateBnpcNameId"), nm.get("candidateTextTC")
                if ctext and not cid:
                    bad(f"{tag} {x.get('param')}: candidate text without id")
                if st == "candidate" and not (cid and ctext):
                    bad(f"{tag} {x.get('param')}: candidate without TC text")
                if sheets and cid:
                    tc = sheets["bn"].get(cid, {}).get("Singular") or None
                    if tc != ctext:
                        bad(f"{tag} {x.get('param')}: BNpcName {cid} TC '{tc}' != file '{ctext}'")
                if sheets and role == "enemies":
                    L = sheets["lv"].get(x["placement"]["levelRow"])
                    if L is None:
                        bad(f"{tag} {x.get('param')}: Level row missing")
                    elif L.get("Type") != 9 or L.get("Territory") != tid or L.get("Object") != x["base"]["bnpcBaseId"]:
                        bad(f"{tag} {x.get('param')}: Level {x['placement']['levelRow']} type {L.get('Type')} terr {L.get('Territory')} obj {L.get('Object')} vs {tid}/{x['base']['bnpcBaseId']}")
        if sheets:
            T = sheets["tt"].get(tid, {})
            if T.get("QuestBattle") != q:
                bad(f"{tag}: TerritoryType {tid}.QuestBattle = {T.get('QuestBattle')}")
            c = T.get("ContentFinderCondition")
            if c != terr.get("cfc") or sheets["cfc"].get(c, {}).get("TerritoryType") != tid:
                bad(f"{tag}: CFC cross-reference {c} / {terr.get('cfc')}")
            if sheets["qb"].get(q, {}).get("LevelSync") != (d.get("levelSync") or {}).get("questBattle"):
                bad(f"{tag}: LevelSync")
            for pr in terr.get("popRange", []):
                L = sheets["lv"].get(pr["levelRow"], {})
                if L.get("Type") != 40 or L.get("Territory") != tid:
                    bad(f"{tag}: PopRange row {pr['levelRow']}")
    key = lambda b: (b.get("questBattleId"), b.get("param"), b.get("levelRow"), b.get("role"))
    if sorted(map(key, union)) != sorted(map(key, reg.get("bindingsForInstanceBindingsJson", []))):
        bad("register bindings differ from the file bindings")
    print(json.dumps({"ok": not issues, "sheets": not NO_SHEETS, **counts, "issues": issues[:40]}, ensure_ascii=False))
    return 0 if not issues else 1


if __name__ == "__main__":
    sys.exit(main())
