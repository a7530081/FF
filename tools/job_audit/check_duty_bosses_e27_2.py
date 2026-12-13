"""Check the e27-2 duty registration files against the installed TC sheets.

Names are compared verbatim with BNpcName Column0 (same rule as check_enemy_names.py).
Bases are checked against BNpcBase (ModelChara = Column3, rank = Column10) and ModelChara.
Read-only; prints a JSON report and exits 1 on any issue.
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from local_excel import read_sheet  # noqa: E402

PROJECT = HERE.parents[1]
# Read-only TC sheets. E27_EXD takes precedence over the installation root.
TC_ROOT = Path(os.environ.get("E27_TC") or PROJECT.parent / "FINAL FANTASY XIV TC")
TABLES = Path(os.environ.get("E27_EXD") or TC_ROOT / "素材提取/named_tables/exd")

DATA = PROJECT / "data/original-client/duties/e27-2"
HELPER_MODEL = 480  # invisible helper actors (docs: work/e26/plan/duty-bosses.md section 2.3)
STATES = {"registered-inert", "held"}


def load_sheets():
    return (read_sheet(TABLES, "BNpcName", source_columns={0}), read_sheet(TABLES, "BNpcBase"),
            read_sheet(TABLES, "ModelChara"), read_sheet(TABLES, "ContentFinderCondition"), read_sheet(TABLES, "Quest"))


def check_doc(doc, sheets, cfc_doc=None):
    names, bases, models, cfcs, quests = sheets
    issues = []
    cfc = doc.get("cfc")

    def bad(msg, **extra):
        issues.append(dict(cfc=cfc, issue=msg, **extra))

    # duty and unlock-quest names verbatim from the TC sheets (Column0 = TC display name)
    if cfcs.rows.get(cfc, {}).get("Column0") != doc["tcName"]:
        bad("tcName differs from ContentFinderCondition", expected=cfcs.rows.get(cfc, {}).get("Column0"))
    unlock = doc.get("entry", {}).get("unlockQuest")
    if unlock and quests.rows.get(unlock["id"], {}).get("Column0") != unlock["tcName"]:
        bad("unlock quest name differs from Quest", quest=unlock["id"], expected=quests.rows.get(unlock["id"], {}).get("Column0"))

    def base_row(base):
        row = bases.rows.get(base)
        if row is None:
            bad("base missing in BNpcBase", bnpcBase=base)
        return row

    boss = doc["boss"]
    native = names.rows.get(boss["bnpcNameId"], {}).get("Column0")
    if not native or native != boss["displayName"]:
        bad("displayName differs from BNpcName", expected=native, got=boss["displayName"])
    for row_id in boss.get("alsoNameRows", []):
        if names.rows.get(row_id, {}).get("Column0") != native:
            bad("alsoNameRows text differs", row=row_id)
    reg, comp = doc["registration"], doc["completion"]
    if reg["state"] not in STATES:
        bad("unknown registration state", state=reg["state"])
    if reg["enabled"] is not False or reg["registered"] is not False or comp["enabled"] is not False:
        bad("must stay default-off")
    if comp["finalDeathBinding"] is not None or not any(r["status"] == "OPEN" for r in comp["requires"]):
        bad("death binding must stay OPEN until a live record exists")
    final = boss["finalBody"]
    if reg["state"] == "held":
        if final is not None or not boss["heldBodies"]:
            bad("held duty must have no final body and list held bodies")
    else:
        if final is None:
            bad("registered-inert needs a final body")
        if boss["nameVerdict"].startswith("candidate-conflicting"):
            bad("conflicting name cannot be registered")
    seen = set()
    for kind, entries in (("finalBody", [final] if final else []), ("heldBodies", boss["heldBodies"])):
        for entry in entries:
            base = entry["bnpcBase"]
            row = base_row(base)
            seen.add(base)
            if row is None:
                continue
            if row["Column3"] == HELPER_MODEL:
                bad("helper model used as boss body", bnpcBase=base, kind=kind)
            if kind == "finalBody":
                if entry["modelChara"] != row["Column3"] or entry["rank"] != row["Column10"]:
                    bad("modelChara/rank differ from BNpcBase", bnpcBase=base,
                        expected=[row["Column3"], row["Column10"]])
                if row["Column10"] != 2:
                    bad("final body is not rank 2", bnpcBase=base)
                if row["Column3"] not in models.rows:
                    bad("ModelChara row missing", modelChara=row["Column3"])
    for entry in boss["rejectedBases"]:
        if entry["bnpcBase"] in seen:
            bad("base is both accepted and rejected", bnpcBase=entry["bnpcBase"])
        row = bases.rows.get(entry["bnpcBase"])
        if "helper" in entry["reason"] and row is not None and row["Column3"] != HELPER_MODEL:
            bad("rejected as helper but ModelChara is not 480", bnpcBase=entry["bnpcBase"])
    if doc["party"]["total"] != sum(doc["party"]["rolesPerParty"].values()) * doc["party"]["parties"]:
        bad("party total differs from roles x parties")
    if cfc_doc is not None:
        d = cfc_doc["duty"]
        for mine, theirs in ((doc["territoryType"], d["territoryType"]), (doc["levelSync"], d["levelSync"]),
                             (doc["party"]["total"], d["totalPlayers"]), (doc["tcName"], d["tcName"])):
            if mine != theirs:
                bad("differs from cfc file", mine=mine, theirs=theirs)
    return issues


def run(data_dir=DATA):
    sheets = load_sheets()
    issues, checked = [], []
    for path in sorted(Path(data_dir).glob("cfc-*.json"), key=lambda p: int(p.stem[4:])):
        doc = json.loads(path.read_text("utf-8"))
        cfc_path = PROJECT / "data/original-client/duties" / path.name
        cfc_doc = json.loads(cfc_path.read_text("utf-8")) if cfc_path.exists() else None
        issues += check_doc(doc, sheets, cfc_doc)
        checked.append(doc["cfc"])
    return checked, issues


if __name__ == "__main__":
    done, problems = run()
    print(json.dumps(dict(checked=done, issues=problems), ensure_ascii=False, indent=1))
    sys.exit(1 if problems or not done else 0)
