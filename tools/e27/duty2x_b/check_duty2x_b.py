"""Checker for data/original-client/duties/e27-2x-b (lane duty2x-b).

python -I -B -X utf8 tools/e27/duty2x_b/check_duty2x_b.py [--dir DIR] [--no-sheets]
Exit 0 = no issue. With sheets: names verbatim from the installed TC BNpcName sheet (same rule as
tools/job_audit/check_enemy_names.py, which does not read this folder), CFC/IC facts re-read.
Without sheets (--no-sheets or the sheet folder is absent): structure and default-off invariants only.
"""
from __future__ import annotations
import argparse, json, os, re, sys
from pathlib import Path

ROOT = Path(os.environ.get("REMAKE_ROOT") or Path(__file__).resolve().parents[3])
TC = Path(os.environ.get("E27_TC") or ROOT.parent / "FINAL FANTASY XIV TC")
TABLES = Path(os.environ.get("E27_EXD") or os.environ.get("TC_EXD") or TC / "素材提取/named_tables/exd").resolve()
DEFAULT_DIR = Path(__file__).resolve().parents[3] / "data/original-client/duties/e27-2x-b"
EXPECT_DUNGEONS = {26, 28, 29, 30}
EXPECT_SOLO = {865, 867, 885}


def norm(t: str) -> str:
    return re.sub(r"\s+", "", t)


def check(directory: Path, use_sheets: bool = True) -> list[str]:
    issues: list[str] = []
    reg_path = directory / "register.json"
    if not reg_path.exists():
        return ["register.json missing"]
    reg = json.loads(reg_path.read_text("utf-8"))
    if reg.get("registered") is not False:
        issues.append("register.json registered must be false")
    listed = {d["cfc"] for d in reg["duties"]}
    if len(listed) != len(reg["duties"]) or listed != EXPECT_DUNGEONS | EXPECT_SOLO:
        issues.append(f"register duties {sorted(listed)} != expected")
    sheets = None
    if use_sheets and TABLES.exists():
        sys.path.insert(0, str(ROOT / "tools" / "job_audit"))
        from local_excel import read_sheet
        sheets = {"cfc": read_sheet(TABLES, "ContentFinderCondition").rows, "ic": read_sheet(TABLES, "InstanceContent").rows,
                  "mem": read_sheet(TABLES, "ContentMemberType").rows, "name": read_sheet(TABLES, "BNpcName").rows,
                  "text": read_sheet(TABLES, "InstanceContentTextData").rows, "base": read_sheet(TABLES, "BNpcBase").rows}
    qpath = ROOT / "data/story/quests-index.json"
    quests = {q["id"]: q for q in json.loads(qpath.read_text("utf-8"))["quests"]} if qpath.exists() else None
    for entry in reg["duties"]:
        cid = entry["cfc"]
        if entry.get("registered") is not False:
            issues.append("register entry must stay unregistered")
        path = directory / entry["file"]
        if (type(cid) is not int or cid not in EXPECT_DUNGEONS | EXPECT_SOLO
                or entry["file"] != f"{cid}.json" or path.resolve().parent != directory.resolve()):
            issues.append("unexpected CFC or path")
            continue
        if not path.is_file():
            issues.append(f"{cid}: file missing")
            continue
        d = json.loads(path.read_text("utf-8"))
        tag = f"cfc {cid}"
        if d["cfc"] != cid:
            issues.append(f"{tag}: cfc field {d['cfc']}")
        if d.get("registered") is not False:
            issues.append(f"{tag}: registered must be false")
        comp = d["completion"]
        if comp.get("finalDeathBinding") is not None or comp.get("registrable") is not False or comp.get("status") != "OPEN":
            issues.append(f"{tag}: completion must stay OPEN / finalDeathBinding null / registrable false")
        if not d.get("open"):
            issues.append(f"{tag}: open list empty")
        duty = d["duty"]
        if cid in EXPECT_DUNGEONS:
            if duty["party"]["totalPlayers"] != 4:
                issues.append(f"{tag}: dungeon party size {duty['party']['totalPlayers']}")
            finals = [b for b in d["bosses"] if b["role"] == "final"]
            if len(finals) != 1 or d["bosses"][-1]["role"] != "final":
                issues.append(f"{tag}: exactly one final boss, last in order required")
            if [b["order"] for b in d["bosses"]] != list(range(1, len(d["bosses"]) + 1)):
                issues.append(f"{tag}: boss order not 1..n")
            if comp["sequence"] != [b["objectiveText"] for b in d["bosses"]]:
                issues.append(f"{tag}: clear sequence differs from boss objective order")
            for b in d["bosses"]:
                if b["bnpcName"] is not None:
                    if [c["row"] for c in b["bnpcNameCandidates"]] != [b["bnpcName"]]:
                        issues.append(f"{tag}: bound boss {b['bnpcName']} has several candidates")
                elif len(b["bnpcNameCandidates"]) < 2 and not b["nameTier"].startswith("OPEN"):
                    issues.append(f"{tag}: unbound boss without ambiguity or OPEN note")
                if b["bnpcName"] is not None and b["objectiveText"][2:].replace(" ", "") != norm(b["displayName"]):
                    issues.append(f"{tag}: displayName vs objective text mismatch {b['displayName']}")
                if b.get("bnpcBaseCandidate") and "REFERENCE" not in b["bnpcBaseCandidate"]["tier"]:
                    issues.append(f"{tag}: base candidate must be labelled REFERENCE")
            if quests is not None:
                q = quests.get(d["entryRequirements"]["unlockQuest"]["id"])
                if q is None:
                    issues.append(f"{tag}: unlock quest not in quests-index")
                else:
                    if q["name"] != d["entryRequirements"]["unlockQuest"]["tcName"]:
                        issues.append(f"{tag}: unlock quest name differs")
                    if duty["instanceContentRow"] not in [i["instanceContentId"] for i in q["instances"]]:
                        issues.append(f"{tag}: quest instances param does not name IC {duty['instanceContentRow']}")
        else:
            if d["bosses"]:
                issues.append(f"{tag}: solo duty must not bind bosses (no evidence)")
            if duty["party"]["totalPlayers"] != 1:
                issues.append(f"{tag}: solo party size {duty['party']['totalPlayers']}")
        if sheets:
            row = sheets["cfc"][cid]
            ic = sheets["ic"][row["Column54"]]
            if duty["tcName"] != row["Column0"] or duty["territoryType"] != row["Column53"]:
                issues.append(f"{tag}: name/territory differs from CFC sheet")
            if ic["Column47"] != cid:
                issues.append(f"{tag}: InstanceContent {row['Column54']} does not link back")
            if (duty["levelRequired"], duty["levelSync"]) != (row["Column66"], row["Column67"]):
                issues.append(f"{tag}: level differs from CFC sheet")
            if duty.get("timeLimitMin") != ic["Column44"]:
                issues.append(f"{tag}: time limit differs")
            m = sheets["mem"][row["Column61"]]
            if duty["party"]["totalPlayers"] != m["Column3"]:
                issues.append(f"{tag}: party size differs from ContentMemberType")
            for b in d["bosses"]:
                if sheets["text"][b["objectiveTextId"]]["Column0"] != b["objectiveText"]:
                    issues.append(f"{tag}: objective text id {b['objectiveTextId']} differs")
                rows = [r for r, v in sheets["name"].items() if norm(v["Column0"]) == norm(b["objectiveText"][2:])]
                if rows != [c["row"] for c in b["bnpcNameCandidates"]]:
                    issues.append(f"{tag}: BNpcName candidates differ from sheet {rows}")
                for c in b["bnpcNameCandidates"]:
                    if sheets["name"][c["row"]]["Column0"] != c["displayName"]:
                        issues.append(f"{tag}: displayName not verbatim for row {c['row']}")
            for mod in d.get("communityModules", []):
                if mod["nameId"] in sheets["name"] and sheets["name"][mod["nameId"]]["Column0"] != mod["nameText"]:
                    issues.append(f"{tag}: module name text differs")
                if mod["baseId"] not in sheets["base"]:
                    issues.append(f"{tag}: module base {mod['baseId']} not in BNpcBase")
    return issues


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(DEFAULT_DIR))
    ap.add_argument("--no-sheets", action="store_true")
    a = ap.parse_args()
    if not a.no_sheets and not TABLES.exists():
        print(f"TC tables not found at {TABLES}; set TC_EXD to the read-only named_tables/exd folder or pass --no-sheets")
        return 2
    qpath = ROOT / "data/story/quests-index.json"
    issues = check(Path(a.dir), not a.no_sheets)
    print(f"sources: sheets={'checked' if not a.no_sheets else 'skipped (--no-sheets)'}, "
          f"quests-index={'checked' if qpath.exists() else 'absent, skipped'}")
    print(f"checked {a.dir}: {len(issues)} issue(s)")
    for i in issues:
        print(" -", i)
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
