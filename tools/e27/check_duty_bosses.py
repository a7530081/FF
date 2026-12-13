"""Check data/original-client/duties/e27-1/*.json against the installed TC sheets (names verbatim, same rule as
tools/job_audit/check_enemy_names.py: displayed name must equal BNpcName Column0 of the bound row).

Read-only. Usage: python tools/e27/check_duty_bosses.py [--tables DIR] [--root DIR]
Exit code 1 on any issue.
"""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "job_audit"))
from local_excel import read_sheet  # noqa: E402

# Read-only TC sheets. E27_EXD takes precedence over the installation root.
TC_ROOT = Path(os.environ.get("E27_TC") or ROOT.parent / "FINAL FANTASY XIV TC")
TABLES = Path(os.environ.get("E27_EXD") or TC_ROOT / "素材提取/named_tables/exd")
HELPER_MODEL = 480  # ModelChara 480 helper actors (duty-bosses.md section 2.3, MEASURED)


def check(root, tables):
    names = read_sheet(tables, "BNpcName", source_columns={0})
    bases = read_sheet(tables, "BNpcBase")
    cfcs = read_sheet(tables, "ContentFinderCondition")  # Column0 = TC display name (local_excel column order)
    quests = read_sheet(tables, "Quest")  # Column0 = TC quest name
    issues, checked = [], []
    for path in sorted((root / "data/original-client/duties/e27-1").glob("*.json")):
        d = json.loads(path.read_text("utf-8"))
        cfc = d["cfc"]
        where = f"cfc-{cfc}"
        boss = d["finalBoss"]
        native = names.rows.get(boss["bnpcName"], {}).get("Column0")
        if not native or native != boss["displayName"]:
            issues.append(dict(route=where, field="displayName", bnpcName=boss["bnpcName"], expected=native))
        checked.append(dict(route=where, bnpcName=boss["bnpcName"], display=boss["displayName"]))
        # duty and entry-quest names verbatim from the TC sheets
        if cfcs.rows.get(cfc, {}).get("Column0") != d["duty"]["tcName"]:
            issues.append(dict(route=where, field="duty.tcName", expected=cfcs.rows.get(cfc, {}).get("Column0")))
        for key in ("msqQuest", "cfcUnlockQuest"):
            q = d["entryRequirements"].get(key)
            if q and quests.rows.get(q["id"], {}).get("Column0") != q["tcName"]:
                issues.append(dict(route=where, field=f"entryRequirements.{key}.tcName", quest=q["id"],
                                   expected=quests.rows.get(q["id"], {}).get("Column0")))
        if d.get("registered") is not False or d["completion"].get("registrable") is not False:
            issues.append(dict(route=where, field="registered", expected="false until a live session proves the clear trigger"))
        if d["completion"].get("finalDeathBinding") is not None:
            issues.append(dict(route=where, field="finalDeathBinding", expected=None))
        base = boss.get("bnpcBase")
        if base is not None:
            row = bases.rows.get(base)
            if row is None:
                issues.append(dict(route=where, field="bnpcBase", missing=base))
            else:
                if row["Column3"] == HELPER_MODEL:
                    issues.append(dict(route=where, field="bnpcBase", helperModel=base))
                if row["Column10"] != 2:
                    issues.append(dict(route=where, field="bnpcBase rank", base=base, rank=row["Column10"], expected=2))
        for helper in boss["helperBasesRejectedForDeathCredit"]:
            if helper == base or helper in (boss.get("bnpcBaseCandidates") or []):
                issues.append(dict(route=where, field="helper listed as boss", base=helper))
            if helper not in bases.rows:
                issues.append(dict(route=where, field="helper base", missing=helper))
        for candidate in boss.get("bnpcBaseCandidates") or []:
            if candidate not in bases.rows:
                issues.append(dict(route=where, field="bnpcBaseCandidates", missing=candidate))
        # placement instance ids must exist in the repo encounter file (placement evidence kept apart from the base)
        place = boss["placement"]
        enc = root / place["file"]
        text = enc.read_text("utf-8") if enc.exists() else None
        if text is None:
            issues.append(dict(route=where, field="placement.file", missing=place["file"]))
        else:
            for iid in ([place["instanceId"]] if place.get("instanceId") else place.get("candidates", [])):
                if str(iid) not in text:
                    issues.append(dict(route=where, field="placement instance", missing=iid))
        # internal consistency with the Codex contract
        contract = root / f"data/original-client/duties/result-contracts/{cfc}.json"
        if contract.exists():
            c = json.loads(contract.read_text("utf-8"))
            q = d["completion"]["questStep"]
            if q["quest"] != c["quest"] or q["clearSequence"] != c["clearSequence"] or d["duty"]["partySize"] != c["partySize"]:
                issues.append(dict(route=where, field="result-contract mismatch"))
        if d["completion"]["status"] == "BOUND-CANDIDATE" and (base is None or boss["nameVerdict"] != "confirmed"):
            issues.append(dict(route=where, field="status", expected="BOUND-CANDIDATE needs a confirmed name and one base"))
    return checked, issues


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tables", type=Path, default=TABLES)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    checked, issues = check(args.root, args.tables)
    print(json.dumps(dict(checked=len(checked), issues=issues), ensure_ascii=False, indent=1))
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
