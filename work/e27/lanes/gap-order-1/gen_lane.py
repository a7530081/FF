"""Builds the lane patch (not part of the patch).  Usage: python gen_lane.py <stage-dir>   (stage dir outside the repo)
Writes <stage>/data/original-client/quests/e27-gap-order-1/{register.json,check_gap_order_1.py,test_check_gap_order_1.py,<id>.json}
and ../gap-order-1.patch (git diff --no-index, read-only)."""
import json, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_gap_order_1 as C

ROOT = Path("D:/Download/remake")
stage = Path(sys.argv[1])
out = stage / "data/original-client/quests/e27-gap-order-1"
if out.parent.parent.parent.exists():
    shutil.rmtree(stage / "data")
out.mkdir(parents=True)
cx = C.Ctx(ROOT)
reg = C.build_register(cx)
(out / "register.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
shutil.copyfile(HERE / "check_gap_order_1.py", out / "check_gap_order_1.py")
shutil.copyfile(HERE / "test_check_gap_order_1.py", out / "test_check_gap_order_1.py")

GATES = {
    66236: ["grand company requirement: Quest sheet GrandCompany = 2 (雙蛇黨), questLock [66237, 66238] (the other two chocobo quests; unlocks.json requirements) - no grand-company state in the front",
            "scene 4 runs NameMyChocobo (a text-input prompt for the chocobo name): no served capability and no front handler (OPEN)",
            "seq 1 hand-over of event item RITEM0 6018 (Item sheet row 6018 = 雙蛇黨陸行鳥券, MEASURED) needs OF_QUEST_ALLOW_HANDOVER=1",
            "reward 陸行鳥笛 6001 / QuestRewardOther 17 and HOW_TO_CHOCOBO 85 on completion (mount system), not part of this lane",
            "group unlock:mounts: not an MSQ/class/job quest, outside the first playable list"],
    65965: ["capability eobj-interact (seq 1 EObj 2005045 指定地點) is closed (OF_QUEST_EOBJ)",
            "capabilities scene-zone-move and cutscene are served, but scene 6 fades out and scene 7 plays cutscene N_01; the continuation 6 -> 7 is INFERRED"],
}
CONT = {66236: [{"after": 1, "scene": 2, "when": "NpcTrade returned 1", "label": "INFERRED: bare cutscene NCUT0 with no listener row"}],
        65965: [{"after": 6, "scene": 7, "when": "after scene 6 ends", "label": "INFERRED: bare cutscene N_01 with no listener row"}]}
sys.path.insert(0, str(ROOT / "tools/job_audit"))
for a in reg["analysed"]:
    if a["status"] != "closed-pinned":
        continue
    qid = a["questId"]
    e27 = dict(questName=cx.dec(qid)["name"], role="held record: every order-dp row of the quest is pinned by static evidence; the quest still has the gates below",
               labels="MEASURED = decoded script data/story/scenes/<id>.json / sheet row; INFERRED = rule over those facts; OPEN = needs a live observation",
               gates=GATES[qid], pinnedRows=a["rows"], continuations=CONT[qid],
               sheetFacts={}, liveCheckOnceHeld="play the quest once; confirm the scene ids above and the continuation(s)")
    if qid == 66236:
        from local_excel import read_sheet
        items = read_sheet(C.TABLES, "Item", None, row_ids={6018, 6001}).rows
        e27["sheetFacts"] = {"Item 6018": items[6018]["Column0"], "Item 6001": items[6001]["Column0"],
                             "source": "named_tables Item sheet, schema-less column 0 (name); RITEM0 6018 from decoded script defines"}
    d = dict(schema="e27-gap-order-1-definition/1", enabled=False, status="held", questId=qid, e27=e27, definition=cx.definition(qid))
    (out / f"{qid}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
chunks = []
for f in sorted(out.iterdir()):
    rel = f.relative_to(stage).as_posix()
    r = subprocess.run(["git", "diff", "--no-index", "--binary", "--", "/dev/null", rel], cwd=stage, capture_output=True)
    chunks.append(r.stdout.replace(b"\r\n", b"\n"))   # exit code 1 = differences, expected
patch = b"".join(chunks)
(HERE / "gap-order-1.patch").write_bytes(patch)
print("patch bytes", len(patch), "files", sorted(p.name for p in out.iterdir()))
