"""Checker for hunting-log.json (E27 open-hunting-log). Offline; reads the JSON, and the TC sheets when present.
Run: python -I -B -X utf8 check_hunting_log.py   (REPO_ROOT / EXD_ROOT as for the builder)"""
import json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("REPO_ROOT") or HERE.parents[2])
EXD = Path(os.environ.get("EXD_ROOT") or "D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
d = json.load(open(HERE / "hunting-log.json", encoding="utf8"))
fails, n = [], 0


def check(ok, msg):
    global n
    n += 1
    if not ok:
        fails.append(msg)


groups = d["groups"]
classes = [g for g in groups if "classJobId" in g]
check(len(groups) == 12 and len(classes) == 9, "expected 9 class logs + 3 grand company logs")
for g in groups:
    pages = g["pages"]
    check([p["page"] for p in pages] == list(range(1, 51)), f"{g['groupName']}: pages are not 1..50")
    check(all(p["rowId"] == g["rowBase"] + p["page"] for p in pages), f"{g['groupName']}: row id pattern")
    check(all(p["name"] == "%s%02d" % (g["groupName"], p["page"]) for p in pages), f"{g['groupName']}: page names")
    if "classJobId" not in g:   # Grand Company logs: populated pages must be a prefix, trailing pages are empty rows
        k = sum(1 for p in pages if p["targets"])
        check(all(bool(p["targets"]) == (i < k) for i, p in enumerate(pages)), f"{g['groupName']}: populated pages not a prefix")
        print(g["groupName"], "populated pages", k)
        pages = pages[:k]
    exps = [p["expInferred"] for p in pages]
    check("classJobId" not in g or exps == sorted(exps), f"{g['groupName']}: exp not monotonic")
    check(all(p["targets"] and all(t["kills"] > 0 and t["bnpcNameTc"] for t in p["targets"]) for p in pages), f"{g['groupName']}: empty target/kills/name")
for g in classes:
    check(g["groupName"] == g["classJobNameTc"], f"{g['groupName']}: name differs from ClassJob sheet {g['classJobNameTc']}")
    check(g["rowBase"] == g["classJobId"] * 10000, f"{g['groupName']}: id pattern")
cls_abbr = {g["abbr"] for g in classes}
unl = d["unlockQuests"]
check({u["classAbbrFromNativeId"] for u in unl} == cls_abbr, "unlock quests do not cover exactly the 9 classes")
check(all(u["luaLogMessageMonsterNotePageUnlock"] for u in unl), "unlock quest without lua page-unlock value")
check(sum(u["hasUnlockParams"] for u in unl) == 8, "expected 8 quests with UNLOCK_IMAGE_MONSTER_NOTE")
tids = {t["monsterNoteTargetId"] for t in d["targets"]}
check(all(t["monsterNoteTargetId"] in tids for g in groups for p in g["pages"] for t in p["targets"]), "dangling target id")
if EXD.exists():   # re-derive names straight from the sheets (independent of the builder's join code)
    sys.path.insert(0, str(REPO / "tools" / "job_audit"))
    from local_excel import read_sheet
    bn = read_sheet(EXD, "BNpcName")
    check(all(bn.rows[t["bnpcNameId"]]["Column0"] == t["bnpcNameTc"] for t in d["targets"]), "BNpcName text differs from sheet")
else:
    print("note: EXD_ROOT missing, sheet re-check skipped")
print("checks", n, "failures", len(fails))
for f in fails:
    print("FAIL", f)
sys.exit(1 if fails else 0)
