"""e27 lane side-lanoscea builder (read-only on the repo; writes ONLY under the scratch dir given as argv[1]).
Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 build_side_lanoscea.py <scratch_dir>
Pipeline (reused, not rewritten):
  1. inventory from data/story/quests-index.json (Quest sheet derived) with the lane predicate
  2. records = work/quest-data/build_quest_steps.build_record (same code that made records.json for the 521 MSQ/class quests)
  3. scene maps = work/lane-scenes/build_scenes.build_one (same mapper that made data/original-client/quests/scenes)
  4. gates/capabilities/plan = work/e25d/tools/build_playable_e25d.py source, truncated before its R0 list merge, with ONE patch:
     the 'MSQ or class/job only' membership gate is switched off (side quests); records/index/scenes point to the scratch copies.
Output: <scratch>/stage.json (everything the patch builder needs)."""
import sys, os, json, re, collections, importlib
from pathlib import Path

ROOT = Path("D:/Download/remake")
SCR = Path(sys.argv[1]).resolve()
SCR.mkdir(parents=True, exist_ok=True)
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8")

# ---------------------------------------------------------------- 1. inventory
TERR = {128: "利姆薩・羅敏薩上層甲板", 129: "利姆薩・羅敏薩下層甲板", 181: "利姆薩・羅敏薩", 134: "中拉諾西亞", 135: "拉諾西亞低地",
        137: "東拉諾西亞", 138: "西拉諾西亞", 139: "拉諾西亞高地", 180: "拉諾西亞外地"}
idx = json.load(open(ROOT / "data/story/quests-index.json", encoding="utf8"))["quests"]
defs_e25d = {x["questId"] for x in json.load(open(ROOT / "data/original-client/quests/definitions-e25d.json", encoding="utf8"))["quests"]}
playable = {x["questId"] for x in json.load(open(ROOT / "data/original-client/quests/playable.json", encoding="utf8"))["quests"]}
sel = [q for q in idx if q["issuer"]["territoryId"] in TERR and q["level"] <= 50 and not q["inMsq"] and q["section"] != "職業任務"
       and q["id"] not in defs_e25d and q["id"] not in playable]
sel.sort(key=lambda q: q["id"])


def kind_of(q):
    g, s = q["genre"], q["section"]
    if g == "支線任務：拉諾西亞": return "side"
    if g in ("非著名調查員", "第七靈災回憶錄", "來訪者任務"): return "side-feature"
    if g == "郵差莫古利": return "moogle-delivery"
    if g == "日常任務": return "beast-tribe-daily"
    if g in ("劇情任務", "各族盟友"): return "beast-tribe-story"
    if g == "黑渦團任務": return "grand-company"
    if s == "其他": return "seasonal-event"
    if q["name"].startswith("如何加入"): return "guild-join"
    return "other"


kinds = {q["id"]: kind_of(q) for q in sel}

# ---------------------------------------------------------------- 2. records
sys.path.insert(0, str(ROOT / "work/quest-data"))
import build_quest_steps as B
ctx = B.load_ctx()
records, errors = {}, {}
for q in sel:
    try:
        records[str(q["id"])] = B.build_record(ctx, q["id"], [{"group": "side", "name": kinds[q["id"]]}], None)
    except Exception as e:  # noqa: BLE001
        errors[q["id"]] = repr(e)[:300]
json.dump(records, open(SCR / "records.json", "w", encoding="utf8"), ensure_ascii=False)
print("records", len(records), "errors", len(errors))

# ---------------------------------------------------------------- 3. scene maps
sys.path.insert(0, str(ROOT / "work/lane-scenes"))
import scene_mapper as M
import sapphire_ref as SR
import build_scenes as BS
SC = SCR / "scenes"; SC.mkdir(exist_ok=True)
by = SR.load_methods()
nosc = []
for q, rec in sorted(records.items(), key=lambda kv: int(kv[0])):
    scene = M.load_scene(q)
    if not scene:
        nosc.append(int(q)); continue
    try:
        doc = BS.build_one(q, rec, scene, by, None)
        json.dump(doc, open(SC / f"{q}.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    except Exception as e:  # noqa: BLE001
        errors[int(q)] = "scene-map " + repr(e)[:300]
print("scene maps", len(list(SC.glob('*.json'))), "no decoded scene", len(nosc))

# ---------------------------------------------------------------- 4. gates / plan
src = (ROOT / "work/e25d/tools/build_playable_e25d.py").read_text(encoding="utf8")
cut = src.index("# E25-C R0: keep every previously listed quest")
src = src[:cut]
reps = [
    ('records = json.load(open(ROOT / "work/quest-data/cache/records.json", encoding="utf8"))', 'records = json.load(open(SCR_RECORDS, encoding="utf8"))'),
    ('index = {q["questId"]: q for q in json.load(open(ROOT / "data/original-client/quests/index-quests.json", encoding="utf8"))["quests"]}',
     'index = {int(k): dict(sceneDispatch=v["completeness"].get("sceneDispatch"), clientEvidenceComplete=v["completeness"].get("clientEvidenceComplete")) for k, v in records.items()}'),
    ('COUNTER_HOLDS = held_counter_reasons()', 'COUNTER_HOLDS = {}   # e27 side-lanoscea: the counter-hold policy validates MSQ/class quests only'),
    ('if not any(g.startswith(("msq:", "class:")) for g in groups):', 'if False:   # e27 side-lanoscea: side quests are not MSQ/class'),
]
for a, b in reps:
    assert src.count(a) == 1, a
    src = src.replace(a, b)
ns = {"__file__": str(ROOT / "work/e25d/tools/build_playable_e25d.py"), "__name__": "side_gen", "SCR_RECORDS": str(SCR / "records.json")}
os.environ["E25C_SCENES"] = str(SC)
sys.argv = ["x", str(SCR / "gen")]
exec(compile(src, "build_playable_e25d(side-lanoscea patched)", "exec"), ns)
stage = dict(
    inventory=[dict(id=q["id"], name=q["name"], level=q["level"], genre=q["genre"], section=q["section"], category=q["category"], kind=kinds[q["id"]],
                    territoryId=q["issuer"]["territoryId"], territoryName=q["issuer"]["territoryName"], issuer=q["issuer"],
                    previousQuests=q["previousQuests"], previousQuestJoin=q["previousQuestJoin"], reward=q["reward"], classJob=q["classJob"]) for q in sel],
    defs=ns["DEFS"], blocked=ns["blocked"], playable=[q["questId"] for q in ns["playable"]], errors=errors, noScene=nosc,
    frontServed=sorted(ns["FRONT_SERVED"]), ordered=[q["questId"] for q in ns["ordered"]] if "ordered" in ns else [])
json.dump(stage, open(SCR / "stage.json", "w", encoding="utf8"), ensure_ascii=False)
print("defs", len(stage["defs"]), "blocked", len(stage["blocked"]), "passing", len(stage["playable"]), "served", stage["frontServed"])
