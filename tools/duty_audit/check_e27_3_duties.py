"""Check data/original-client/duties/e27-3/cfc-*.json against the installed TC sheets.

Names are taken verbatim from BNpcName (same reader and rule as tools/job_audit/check_enemy_names.py).
Read-only; writes nothing. Usage: python tools/duty_audit/check_e27_3_duties.py [--selftest]
"""
import copy
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

# Read-only TC sheets. E27_EXD takes precedence over the installation root.
TC_ROOT = Path(os.environ.get("E27_TC") or ROOT.parent / "FINAL FANTASY XIV TC")
TABLES = Path(os.environ.get("E27_EXD") or TC_ROOT / "素材提取/named_tables/exd")
DUTIES = ROOT / "data/original-client/duties"
CFCS = (79, 59, 60, 61, 84)
HELPER_MODEL = 480
CONFIRMED_NAME = {84}  # only these may carry nameVerdict == confirmed


def load_sheets():
    return (read_sheet(TABLES, "BNpcName", source_columns={0}), read_sheet(TABLES, "BNpcBase"), read_sheet(TABLES, "ModelChara"))


_TEXT = {}


def text_sheets():
    """ContentFinderCondition and Quest; Column0 = TC display name in local_excel column order."""
    if not _TEXT:
        _TEXT["cfc"] = read_sheet(TABLES, "ContentFinderCondition")
        _TEXT["quest"] = read_sheet(TABLES, "Quest")
    return _TEXT["cfc"], _TEXT["quest"]


def check_names(issues, tag, data, cfc):
    cfcs, quests = text_sheets()
    if cfcs.rows.get(cfc, {}).get("Column0") != data["duty"]["tcName"]:
        issues.append((tag, "duty name not verbatim", data["duty"]["tcName"], cfcs.rows.get(cfc, {}).get("Column0")))
    unlock = data["entry"]["unlock"]
    pairs = [(unlock["quest"], unlock["tcName"])] + [(q["id"], q["name"]) for q in unlock.get("previousQuests", [])]
    for qid, name in pairs:
        if quests.rows.get(qid, {}).get("Column0") != name:
            issues.append((tag, "quest name not verbatim", qid, name, quests.rows.get(qid, {}).get("Column0")))


def read(path):
    return json.loads(Path(path).read_text("utf-8"))


def model_path(models, mid):
    m = models.rows.get(mid)
    if m is None:
        return None
    mc, bd = f"m{m['Column3']:04}", f"b{m['Column6']:04}"
    return f"chara/monster/{mc}/obj/body/{bd}/model/{mc}{bd}.mdl"


def check_base(issues, tag, entry, bases, models):
    b = bases.rows.get(entry.get("bnpcBase"))
    if b is None:
        issues.append((tag, "missing BNpcBase", entry.get("bnpcBase")))
        return
    if entry.get("modelChara") != b["Column3"]:
        issues.append((tag, "modelChara", entry.get("modelChara"), b["Column3"]))
    if entry.get("rank") != b["Column10"]:
        issues.append((tag, "rank", entry.get("rank"), b["Column10"]))
    if entry.get("modelPath") != model_path(models, b["Column3"]):
        issues.append((tag, "modelPath", entry.get("modelPath")))


def check_one(data, cfc, names, bases, models, duties=DUTIES):
    issues = []
    tag = f"cfc-{cfc}"
    check_names(issues, tag, data, cfc)
    boss = data["boss"]
    nid = boss["bnpcNameId"]
    native = names.rows.get(nid, {}).get("Column0")
    if not native or native != boss["tcName"]:
        issues.append((tag, "boss name not verbatim", boss["tcName"], native))
    for row in boss.get("sameTextRows", []):
        if names.rows.get(row["bnpcName"], {}).get("Column0") != boss["tcName"] or row["tcName"] != boss["tcName"]:
            issues.append((tag, "sameTextRows text differs", row))
    check_base(issues, tag + " boss", boss, bases, models)
    if boss["modelChara"] == HELPER_MODEL:
        issues.append((tag, "final boss bound to helper ModelChara 480"))
    if not boss["rejectedHelpers"]:
        issues.append((tag, "no helper rejection list"))
    for h in boss["rejectedHelpers"]:
        check_base(issues, tag + " helper", h, bases, models)
        if h["bnpcBase"] == boss["bnpcBase"] or h["modelChara"] != HELPER_MODEL:
            issues.append((tag, "rejected helper is not a ModelChara 480 helper", h["bnpcBase"]))
        if h["bnpcName"] != nid:
            issues.append((tag, "helper name differs", h["bnpcName"]))
    for o in boss["otherObserved"]:
        if names.rows.get(o["bnpcName"], {}).get("Column0") != o["tcName"]:
            issues.append((tag, "observed name not verbatim", o["bnpcName"], o["tcName"]))
        check_base(issues, tag + " observed", o, bases, models)
    if boss["placement"]["nativePlacement"] is not False or boss["placement"]["tier"] != "observation_cluster":
        issues.append((tag, "placement tier must stay observation_cluster/nativePlacement false"))
    if (cfc in CONFIRMED_NAME) != (boss["nameVerdict"] == "confirmed") or boss["nameVerdict"] not in ("confirmed", "candidate"):
        issues.append((tag, "nameVerdict", boss["nameVerdict"]))
    # cross-check with the source duty file and the result contract
    src = read(duties / f"cfc-{cfc}.json")
    if src["duty"]["tcName"] != data["duty"]["tcName"]:
        issues.append((tag, "duty name differs from cfc file", data["duty"]["tcName"], src["duty"]["tcName"]))
    for key_src, key_out in (("totalPlayers", "partySize"), ("levelRequired", "levelRequired"), ("levelSync", "levelSync"), ("territoryType", "territoryType"), ("timeLimitMin", "timeLimitMin")):
        if src["duty"][key_src] != data["duty"][key_out]:
            issues.append((tag, "duty field differs", key_out))
    seen = {(o["bnpcNameId"], o["bnpcBase"]) for o in src["observedOnlyNames"]}
    for pair in [(nid, boss["bnpcBase"])] + [(h["bnpcName"], h["bnpcBase"]) for h in boss["rejectedHelpers"]]:
        if pair not in seen:
            issues.append((tag, "binding not in observed set of the cfc file", pair))
    contract = read(duties / f"result-contracts/{cfc}.json")
    clear = data["clear"]
    if clear["sequence"] != contract["clearSequence"]:
        issues.append((tag, "clear sequence differs from result contract", clear["sequence"], contract["clearSequence"]))
    if cfc in (59, 60, 61) and clear["sequence"] != []:
        issues.append((tag, "59/60/61 sequence must stay empty (OPEN)"))
    if clear["finalDeathBinding"] is not None or clear["trigger"] != "OPEN" or clear["registered"] is not False:
        issues.append((tag, "death binding/registration must stay inert"))
    if "registered=false" not in data["status"]:
        issues.append((tag, "status must say default-off"))
    return issues


def run(duty_dir=None, duties=DUTIES):
    names, bases, models = load_sheets()
    out = []
    folder = Path(duty_dir) if duty_dir else duties / "e27-3"
    for cfc in CFCS:
        out += check_one(read(folder / f"cfc-{cfc}.json"), cfc, names, bases, models, duties)
    return out


def selftest():
    names, bases, models = load_sheets()
    good = read(DUTIES / "e27-3/cfc-84.json")
    assert check_one(good, 84, names, bases, models) == [], "baseline must pass"
    def mutated(fn):
        d = copy.deepcopy(good)
        fn(d)
        return check_one(d, 84, names, bases, models)
    cases = {
        "wrong name": lambda d: d["boss"].update(tcName="那布里亞勒司"),
        "helper as final": lambda d: d["boss"].update(bnpcBase=434, modelChara=480),
        "registered": lambda d: d["clear"].update(registered=True),
        "death binding": lambda d: d["clear"].update(finalDeathBinding={"base": 3649}),
        "native placement": lambda d: d["boss"]["placement"].update(nativePlacement=True),
        "sequence drift": lambda d: d["clear"].update(sequence=[2]),
        "wrong quest name": lambda d: d["entry"]["unlock"].update(tcName="迎戰尊嚴王X"),
    }
    for label, fn in cases.items():
        assert mutated(fn), f"negative control not detected: {label}"
    return len(cases)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        print("negative controls detected:", selftest())
    problems = run()
    for p in problems:
        print("ISSUE", p)
    print("checked", len(CFCS), "files; issues:", len(problems))
    sys.exit(1 if problems else 0)
