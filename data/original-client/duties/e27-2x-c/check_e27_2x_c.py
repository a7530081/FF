"""Checker for data/original-client/duties/e27-2x-c (lane duty2x-c). Read-only.

Rules: names verbatim from the installed TC sheets (same rule as tools/job_audit/check_enemy_names.py),
duty facts equal the ContentFinderCondition / ContentMemberType rows, helper bases (ModelChara 480) never
get death credit, every quest link exists in the local quest projection, everything stays default-off.
Usage: python check_e27_2x_c.py [--selftest]
"""
import copy, glob, json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("E27_REPO") or HERE.parents[3])
sys.path.insert(0, str(REPO / "tools" / "job_audit"))
from local_excel import read_sheet  # noqa: E402

TC = Path(os.environ.get("E27_TC") or REPO.parent / "FINAL FANTASY XIV TC")
TABLES = Path(os.environ.get("E27_EXD") or os.environ.get("TC_EXD") or TC / "素材提取/named_tables/exd").resolve()
TRIALS = [63, 64, 65, 67, 68, 73, 74, 75, 76, 78, 80, 81, 82, 85]
RAIDS = list(range(92, 112))
TAKEN = {1, 2, 3, 4, 6, 8, 11, 15, 16, 27, 32, 56, 57, 58, 59, 60, 61, 66, 72, 77, 79, 84, 830}


class Ctx:
    def __init__(self):
        ids = set(TRIALS + RAIDS)
        self.cfc = read_sheet(TABLES, "ContentFinderCondition", row_ids=ids)
        self.mem = read_sheet(TABLES, "ContentMemberType")
        self.names = read_sheet(TABLES, "BNpcName", source_columns={0})
        self.bases = read_sheet(TABLES, "BNpcBase")
        self.quests = {}
        for pat in ("data/story/quests/quests/*.json", "data/story/msq/quests/*.json"):
            for f in glob.glob(str(REPO / pat)):
                d = json.load(open(f, encoding="utf8"))
                self.quests[d["id"]] = d


def load(name):
    return json.load(open(HERE / name, encoding="utf8"))


def check_duty(ctx, du, entry, clear, issues, tag):
    d = du["cfc"]
    if d in TAKEN: issues.append((tag, "cfc already defined by another lane or existing file", d))
    s = ctx.cfc.rows.get(d)
    if s is None:
        issues.append((tag, "no CFC row", d)); return
    for key, col in (("tcName", "Column0"), ("territoryType", "Column53"), ("instanceContentRow", "Column54"),
                     ("itemLevelRequired", "Column55"), ("contentMemberTypeId", "Column61"), ("levelRequired", "Column66")):
        if du[key] != s[col]: issues.append((tag, "duty." + key, du[key], s[col]))
    m = ctx.mem.rows[du["contentMemberTypeId"]]
    if (du["totalPlayers"], du["membersPerParty"], du["parties"]) != (m["Column3"], m["Column4"], m["Column5"]):
        issues.append((tag, "party size vs ContentMemberType"))
    if list(du["rolesPerPartySheet"].values()) != [m["Column8"], m["Column9"], m["Column10"], m["Column11"]]:
        issues.append((tag, "roles vs ContentMemberType"))
    if sum(du["rolesPerPartySheet"].values()) != du["membersPerParty"]:
        issues.append((tag, "roles do not sum to party"))
    if du["totalPlayers"] != du["membersPerParty"] * du["parties"]:
        issues.append((tag, "party arithmetic"))
    for l in entry["questLinks"]:
        q = ctx.quests.get(l["quest"])
        if q is None:
            issues.append((tag, "quest missing", l["quest"])); continue
        if q["name"] != l["tcName"]: issues.append((tag, "quest name", l["quest"]))
        if l["instruction"] == "rewards.instanceContentUnlock":
            u = (q.get("rewards") or {}).get("instanceContentUnlock") or {}
            if u.get("cfcId") != d: issues.append((tag, "unlock reward cfc", l["quest"], u.get("cfcId")))
        elif not any(i.get("cfcId") == d and i.get("instruction") == l["instruction"]
                     for i in (q.get("content") or {}).get("instanceContent", [])):
            issues.append((tag, "quest content link", l["quest"], l["instruction"]))
    # clear sequence recomputed from the quest todos
    want = []
    for l in entry["questLinks"]:
        q = ctx.quests.get(l["quest"])
        if not q: continue
        for t in (q.get("objectives") or {}).get("todos", []):
            if any(x.get("role") == "content-result" and x.get("id") == 5010000 for x in t.get("targets", [])) and \
                    any(x2.get("territoryId") == du["territoryType"] for x2 in t.get("levelDetails", [])) and \
                    l["instruction"] != "rewards.instanceContentUnlock":
                want.append((l["quest"], t["completesSeq"]))
    got = [(a["quest"], a["completesSeq"]) for a in clear["questAdvance"]]
    if sorted(want) != sorted(got): issues.append((tag, "questAdvance", got, want))
    if clear.get("finalDeathBinding") is not None or clear.get("trigger") != "OPEN":
        issues.append((tag, "clear trigger must stay OPEN / finalDeathBinding null"))


def name_ok(ctx, nm, issues, tag):
    row = ctx.names.rows.get(nm["bnpcName"])
    if row is None or row["Column0"] != nm["tcName"]:
        issues.append((tag, "BNpcName text not verbatim", nm["bnpcName"], nm["tcName"])); return
    same = sorted(r for r, v in ctx.names.rows.items() if v["Column0"] == nm["tcName"] and r != nm["bnpcName"])
    if sorted(nm["sameTextRows"]) != same: issues.append((tag, "sameTextRows", nm["bnpcName"]))


def check_trial(ctx, d, data, issues):
    tag = f"cfc-{d}"
    if data["registered"] is not False or data["enabled"] is not False: issues.append((tag, "must be default-off"))
    if data["duty"]["cfc"] != d or data["duty"]["dutyClass"] != "trial": issues.append((tag, "duty identity"))
    check_duty(ctx, data["duty"], data["entry"], data["clear"], issues, tag)
    b = data["bosses"]
    ids = [c["bnpcName"] for c in b["candidates"]]
    for c in b["candidates"]:
        name_ok(ctx, c, issues, tag)
        non_helper_r2 = []
        for e in c["bases"]:
            row = ctx.bases.rows.get(e["bnpcBase"])
            if row is None: issues.append((tag, "BNpcBase missing", e["bnpcBase"])); continue
            if (e["modelChara"], e["rank"], e["helper"]) != (row["Column3"], row["Column10"], row["Column3"] == 480):
                issues.append((tag, "base fields", e["bnpcBase"]))
            if not e["helper"] and e["rank"] == 2: non_helper_r2.append(e["bnpcBase"])
        want = "candidate" if len(non_helper_r2) == 1 else ("ambiguous" if non_helper_r2 else "open")
        if c["baseVerdict"] != want: issues.append((tag, "baseVerdict", c["bnpcName"], c["baseVerdict"], want))
        bc = c["baseCandidate"]
        if bc is not None and (bc not in non_helper_r2):
            issues.append((tag, "baseCandidate is helper/not rank 2", bc))
        if want != "candidate" and bc is not None: issues.append((tag, "baseCandidate without unique base", bc))
    if b["finalBoss"] is not None:
        if b["finalBoss"] not in ids: issues.append((tag, "finalBoss not a candidate"))
        else:
            c = b["candidates"][ids.index(b["finalBoss"])]
            if len(c["sources"]) < 2 or len(ids) != 1 or len(b["lodestoneBossListEn"]) != 1:
                issues.append((tag, "finalBoss lacks corroboration"))
        if not b["finalBossVerdict"].startswith("name-candidate-corroborated"): issues.append((tag, "verdict text"))
    elif b["finalBossVerdict"] != "OPEN": issues.append((tag, "verdict must be OPEN without finalBoss"))


def check_raids(ctx, data, issues):
    if data["registered"] is not False or data["enabled"] is not False: issues.append(("raids", "must be default-off"))
    got = [e["duty"]["cfc"] for e in data["entries"]]
    if got != RAIDS: issues.append(("raids", "entry list", got))
    for e in data["entries"]:
        tag = f"raid-{e['duty']['cfc']}"
        if e["duty"]["dutyClass"] != "raid": issues.append((tag, "class"))
        check_duty(ctx, e["duty"], e["entry"], e["clear"], issues, tag)
        if e["finalBoss"] is not None: issues.append((tag, "raid finalBoss must stay OPEN"))
        for grp in ("bossmod", "aggro"):
            for nm in e["bossNameCandidates"][grp]: name_ok(ctx, nm, issues, tag)


def run(ctx, files=None):
    issues = []
    files = files or {f"cfc-{d}.json": load(f"cfc-{d}.json") for d in TRIALS}
    for d in TRIALS: check_trial(ctx, d, files[f"cfc-{d}.json"], issues)
    check_raids(ctx, files.get("raid-entries.json") or load("raid-entries.json"), issues)
    reg = load("register.json")
    listed = sorted(reg["files"]); disk = sorted(p.name for p in HERE.glob("*.json") if p.name != "register.json")
    if reg["trialCfc"] != TRIALS or reg["raidCfc"] != RAIDS:
        issues.append(("register", "trial/raid IDs differ"))
    if listed != disk: issues.append(("register", "file list != disk", listed, disk))
    if reg["registered"] is not False or reg["enabled"] is not False: issues.append(("register", "must be default-off"))
    return issues


def selftest(ctx):
    base = {f"cfc-{d}.json": load(f"cfc-{d}.json") for d in TRIALS}
    cases = {}
    def mut(name, fn):
        f = copy.deepcopy(base); fn(f); cases[name] = f
    mut("registered true", lambda f: f["cfc-63.json"].__setitem__("registered", True))
    mut("wrong boss text", lambda f: f["cfc-63.json"]["bosses"]["candidates"][0].__setitem__("tcName", "伊弗利特X"))
    mut("helper as base candidate", lambda f: f["cfc-63.json"]["bosses"]["candidates"][0].__setitem__("baseCandidate", 434))
    mut("death binding set", lambda f: f["cfc-64.json"]["clear"].__setitem__("finalDeathBinding", 1801))
    mut("taken cfc", lambda f: f["cfc-65.json"]["duty"].__setitem__("cfc", 72))
    mut("bogus quest link", lambda f: f["cfc-64.json"]["entry"]["questLinks"][0].__setitem__("quest", 1))
    mut("final without corroboration", lambda f: f["cfc-80.json"]["bosses"].__setitem__("finalBoss", 2994))
    mut("wrong party size", lambda f: f["cfc-67.json"]["duty"].__setitem__("totalPlayers", 4))
    ok = 0
    for name, f in cases.items():
        found = run(ctx, f)
        print(("DETECTED " if found else "MISSED   ") + name); ok += bool(found)
    return ok, len(cases)


if __name__ == "__main__":
    ctx = Ctx()
    if "--selftest" in sys.argv:
        ok, n = selftest(ctx); print(f"selftest {ok}/{n}"); sys.exit(0 if ok == n else 1)
    issues = run(ctx)
    for i in issues: print("ISSUE", i)
    print(f"checked {len(TRIALS)} trials + {len(RAIDS)} raid entries, {len(issues)} issues")
    sys.exit(1 if issues else 0)
