"""Quest range triggers (E26-ranges part A, switch OF_QUEST_RANGE, default off).

Output: data/original-client/quests/range-triggers.json, read by work/original-client-run/range_flow.py (front) and
src/Reimagined.Runs/RunService.QuestRange.cs (rules host).

One record per quest listener row with listener 5000000 and conditionType 3 (the range listener). Everything is read from local
project data; nothing is measured in the client.

MEASURED-static parts (file data only):
  * the listener row itself (quest, sequence, event type 10 = within range / 11 = outside range, Level row):
    data/original-client/quests/msq-arr.json and class-*.json, `listenerParamsRaw`
  * the Level row (territory, centre, radius, type 49, Object 5000000, EventId = quest): local TC sheet Level
  * the layout shape (cylinder / box and its matrix): state/conversion-cache/territories/<bg>/scene/markers.json `eventRanges`
    (InstanceId = Level row). Rows missing there are `level-only` (the Level radius is used; the true shape is unknown)
  * the client's own accept gate: `luaBindings.isAcceptEvent` rows whose condition has a positive `p4 == <EVENTRANGEn>` term. A row with
    a counter and `returns: false` means "the client stops accepting this range once <counter> >= <threshold>" (class counter-gated)
  * the step type, ToDo counters and kill counters at the listener's sequence: data/original-client/quests/definitions-e25d.json

INFERRED parts (labelled in the output):
  * that the client sends C2S 434 / 364 for these ranges and that the packet `arg` is the Level row
  * that the server's effect of a counter-gated range is "<counter> = <threshold>". This is a TRIAL (serverEffect "set-counter"), not a
    known rule: the range may also have to play a scene or change the sequence (OPEN)
  * ranges without a counter gate get serverEffect "none" (kill steps: probably the event-enemy spawn trigger, OPEN)

Safety: a counter-gated record is NOT given the set-counter effect when its gate counter is a kill counter of that step or the step's
ToDo counter with a quantity above 1 (QuestRules.Credit / K1Done read those); the generator records `counterInUse` instead.

Run: work/original-client-study/venv/Scripts/python.exe -B tools/original-client/quests/build_range_triggers.py [--check]
"""
from __future__ import annotations

import glob
import json
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[3]
sys.dont_write_bytecode = True
sys.path.insert(0, str(PROJECT / "tools" / "job_audit"))
from local_excel import read_sheet  # noqa: E402

OUT = PROJECT / "data/original-client/quests/range-triggers.json"
QUESTS = PROJECT / "data/original-client/quests"
DEFINITIONS = QUESTS / "definitions-e25d.json"
PLAYABLE = QUESTS / "playable.json"
MARKERS = PROJECT / "state/conversion-cache/territories"
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")      # read-only
LEVEL_SCHEMA = PROJECT / "tools/territory/npcs/schemas_expanded"

RANGE_LISTENER = 5000000
RANGE_CONDITION = 3
EVENT_TYPES = (10, 11)        # questUInt8A of the listener row = EventStart type (MEASURED-static, work/e26/ref/eobj-area.md section 1)
LEVEL_ONLY_HALF_HEIGHT = 3.0  # implementation_choice for level-only rows: |dy| <= 3 m around the Level row's Y


def raw_quests() -> dict[int, dict]:
    out: dict[int, dict] = {}
    for path in [QUESTS / "msq-arr.json"] + sorted(QUESTS.glob("class-*.json")):
        doc = json.loads(path.read_text("utf-8"))
        for q in doc.get("quests", []):
            if q.get("listenerParamsRaw") is not None:
                out.setdefault(int(q["questId"]), dict(q, _file=path.name))
    return out


def positive_term(condition: str, define: str) -> bool:
    """True when `condition` has the term `p4 == <define>` outside a `not ( ... )`."""
    for m in re.finditer(r"p4 == %s\b" % re.escape(define), condition):
        if condition[max(0, m.start() - 5):m.start()] != "not (":
            return True
    return False


def gate_of(q: dict, level_row: int):
    """(class, counter, threshold, define) from the client's isAcceptEvent rows for this range."""
    names = [k for k, v in (q.get("defines") or {}).items() if v == level_row]
    rows = [(n, r) for n in names for r in ((q.get("luaBindings") or {}).get("isAcceptEvent") or [])
            if positive_term(r.get("condition") or "", n)]
    gated = [(n, r) for n, r in rows if r.get("counterVar") and r.get("returns") is False]
    if gated:
        n, r = gated[0]
        return "counter-gated", r["counterVar"], int(r.get("thresholdAtLeast") or 1), n
    if any(r.get("returns") is True for _, r in rows):
        return "accept-no-counter", None, None, rows[0][0]
    return "no-accept-branch", None, None, (names[0] if names else None)


def scene_gate(qid, seq, level_row, define):
    """Recover missing summary entries only from matching direct IsAcceptEvent returns."""
    if not define or not re.fullmatch(r"EVENTRANGE\d+", define):
        return None
    path = PROJECT / "data/story/scenes" / ("%d.json" % qid)
    if not path.is_file():
        return None
    doc = json.loads(path.read_text("utf-8"))
    if doc.get("questId") != qid or doc.get("defines", {}).get(define, {}).get("value") != level_row:
        return None
    steps = doc.get("hooks", {}).get("IsAcceptEvent", {}).get("steps", [])
    hits = [s for s in steps if positive_term(s.get("condition") or "", define)]
    if len(hits) not in (1, 2) or any(s.get("kind") != "return" for s in hits):
        return None
    accept = hits[-1]["condition"]
    terms = accept.split(" and ")
    stage = "p1:GetQuestSequence(p0:GetQuestId()) == SEQ_%d" % seq
    if (hits[-1].get("args") != [True] or stage not in terms or terms[-1] != "p4 == " + define or
            any(t != stage and not re.fullmatch(r"not \((?:p[34] == [A-Z0-9_]+|p1:GetQuestSequence\(p0:GetQuestId\(\)\) == SEQ_\w+)\)", t)
                for t in terms[:-1])):
        return None
    if len(hits) == 1:
        return "accept-no-counter", None, None, define
    gate = re.fullmatch(re.escape(accept) + r" and 1 <= p1:GetQuest(UI8[A-H][LH])\(p0:GetQuestId\(\)\)", hits[0]["condition"])
    if gate and hits[0].get("args") == [False]:
        return "counter-gated", gate[1], 1, define
    return None


def marker_shapes() -> dict[int, dict]:
    out: dict[int, dict] = {}
    for f in sorted(glob.glob(str(MARKERS / "*" / "scene" / "markers.json"))):
        doc = json.loads(Path(f).read_text("utf-8"))
        for e in doc.get("markers", {}).get("eventRanges", []):
            if e.get("type") == "EventRange" and e.get("InstanceId") is not None:
                out.setdefault(int(e["InstanceId"]), dict(e, _bg=doc.get("bg") or Path(f).parents[1].name))
    return out


def build() -> dict:
    raw = raw_quests()
    if "--supplemental" in sys.argv:
        from arr_definitions import read_definitions
        defs = read_definitions(DEFINITIONS, supplemental=True)
    else:
        defs = {int(q["questId"]): q for q in json.loads(DEFINITIONS.read_text("utf-8"))["quests"]}
    playable = {int(q["questId"]) for q in json.loads(PLAYABLE.read_text("utf-8"))["quests"]}
    listeners = []
    for qid, q in sorted(raw.items()):
        for r in q["listenerParamsRaw"]:
            if r["listener"] == RANGE_LISTENER and r["conditionType"] == RANGE_CONDITION:
                listeners.append((qid, q, r))
    level = read_sheet(EXD, "Level", LEVEL_SCHEMA, row_ids={int(r["conditionValue"]) for _, _, r in listeners}).rows
    shapes = marker_shapes()
    rows = []
    for qid, q, r in listeners:
        row = int(r["conditionValue"])
        lv = level.get(row)
        if lv is None:
            raise SystemExit("Level row %d of quest %d is missing in the local sheet" % (row, qid))
        if int(lv["Object"]) != RANGE_LISTENER or int(lv["EventId"]) != qid or int(lv["Type"]) != 49:
            raise SystemExit("Level row %d of quest %d is not a type-49 range of that quest: %s" % (row, qid, lv))
        ev = int(r["questUInt8A"])
        if ev not in EVENT_TYPES:
            raise SystemExit("quest %d row %d: unexpected range event type %d" % (qid, row, ev))
        seq = int(r["actorSpawnSeq"])
        klass, counter, threshold, define = gate_of(q, row)
        recovered = scene_gate(qid, seq, row, define) if klass == "no-accept-branch" else None
        if recovered:
            klass, counter, threshold, define = recovered
        step = next((s for s in (defs.get(qid) or {}).get("steps", []) if int(s.get("seq", -1)) == seq), None)
        todo = [(t.get("counter"), int(t.get("qty") or 0)) for t in (step or {}).get("todos", []) if t.get("counter")]
        kills = sorted({k.get("counter") for k in (step or {}).get("kills", []) if k.get("counter")})
        in_use = None
        if counter is not None:
            if counter in kills:
                in_use = "kill counter of the step"
            elif any(c == counter and qty > 1 for c, qty in todo):
                in_use = "ToDo counter of the step with quantity > 1"
        m = shapes.get(row)
        if m is not None:
            cyl = (m.get("trigger") or {}).get("shape") == "TriggerBoxShapeCylinder"
            shape = "cylinder" if cyl else "box"
            matrix = [round(float(v), 6) for v in m["matrix"]]
        else:
            shape, matrix = "level-only", None
        effect = "set-counter" if (klass == "counter-gated" and ev == 10 and in_use is None) else "none"
        rows.append({
            "questId": qid, "seq": seq, "despawnSeq": int(r["actorDespawnSeq"]), "eventType": ev, "levelRow": row,
            "territory": int(lv["Territory"]),
            "centre": [round(float(lv["X"]), 3), round(float(lv["Y"]), 3), round(float(lv["Z"]), 3)],
            "levelRadius": round(float(lv["Radius"]), 3),
            "shape": shape, "matrix": matrix, "halfHeight": None if matrix is not None else LEVEL_ONLY_HALF_HEIGHT,
            "layer": None if m is None else m.get("layer"), "bg": None if m is None else m["_bg"],
            **({"gateSource": "data/story/scenes/%d.json" % qid} if recovered else {}),
            "define": define, "gateClass": klass, "counter": counter, "threshold": threshold,
            "stepType": None if step is None else step.get("type"),
            "stepTodoCounters": [c for c, _ in todo], "stepKillCounters": kills, "counterInUse": in_use,
            "serverEffect": effect, "inPlayable": qid in playable, "source": q["_file"],
        })
    rows.sort(key=lambda x: (x["questId"], x["seq"], x["levelRow"], x["eventType"]))
    steps = {(x["questId"], x["seq"]) for x in rows}
    gated = [x for x in rows if x["gateClass"] == "counter-gated"]
    by_type: dict[str, set] = {}
    for x in rows:
        by_type.setdefault(str(x["stepType"]), set()).add((x["questId"], x["seq"]))
    by_counter: dict[str, int] = {}
    for x in gated:
        by_counter[x["counter"]] = by_counter.get(x["counter"], 0) + 1
    return {
        "schema": 1,
        "generatedBy": "tools/original-client/quests/build_range_triggers.py",
        "status": "E26-ranges part A, switch OF_QUEST_RANGE (default off). Engineering data only; nothing here was seen in the client.",
        "labels": {
            "listener row / Level row / shape / accept gate / step type": "MEASURED-static (project data and the local TC sheet Level)",
            "C2S 434 / 364 carry arg = Level row": "INFERRED (packet layouts are unmeasured)",
            "serverEffect set-counter": "INFERRED TRIAL: the client's accept gate stops at <counter> >= <threshold>; what the server must do is OPEN",
            "serverEffect none": "no server effect is modelled (kill-step ranges are probably event-enemy spawn triggers: OPEN)",
            "level-only halfHeight": "implementation_choice",
        },
        "containment": "cylinder / box: unit volume in the matrix's local space (|y| <= 1 and x^2 + z^2 <= 1, or |x| <= 1 and |z| <= 1), "
                       "the convention of TerritoryExit.Contains (src/Reimagined.Server/Territories.cs); "
                       "level-only: horizontal distance <= levelRadius and |dy| <= halfHeight",
        "counts": {
            "rows": len(rows), "type10": sum(1 for x in rows if x["eventType"] == 10), "type11": sum(1 for x in rows if x["eventType"] == 11),
            "steps": len(steps), "quests": len({x["questId"] for x in rows}),
            "counterGated": len(gated), "counterGatedSteps": len({(x["questId"], x["seq"]) for x in gated}),
            "counterGatedByCounter": dict(sorted(by_counter.items())),
            "acceptNoCounter": sum(1 for x in rows if x["gateClass"] == "accept-no-counter"),
            "noAcceptBranch": sum(1 for x in rows if x["gateClass"] == "no-accept-branch"),
            "setCounter": sum(1 for x in rows if x["serverEffect"] == "set-counter"),
            "counterInUse": sum(1 for x in rows if x["counterInUse"]),
            "cylinder": sum(1 for x in rows if x["shape"] == "cylinder"), "box": sum(1 for x in rows if x["shape"] == "box"),
            "levelOnly": sum(1 for x in rows if x["shape"] == "level-only"),
            "stepsByType": {k: len(v) for k, v in sorted(by_type.items())},
            "questsByType": {k: len({q for q, _ in v}) for k, v in sorted(by_type.items())},
            "inPlayable": sorted({x["questId"] for x in rows if x["inPlayable"]}),
            "questsWithRawListeners": len(raw), "definitions": len(defs),
            "definitionsWithoutRawListeners": len(set(defs) - set(raw)),
        },
        "rows": rows,
    }


def dump(doc: dict) -> str:
    head = {k: v for k, v in doc.items() if k != "rows"}
    text = json.dumps(head, ensure_ascii=False, indent=1)[:-2]
    lines = ",\n ".join(json.dumps(r, ensure_ascii=False) for r in doc["rows"])
    return text + ',\n "rows": [\n ' + lines + "\n ]\n}\n"


def main() -> int:
    if "--supplemental" in sys.argv:
        # Audit the extended catalog without overwriting the live trigger file.
        print(json.dumps(build()["counts"], ensure_ascii=False))
        return 0
    text = dump(build()).replace("\n", "\r\n")
    if "--check" in sys.argv:
        if not OUT.is_file() or OUT.read_bytes().decode("utf-8") != text:
            print("range-triggers.json is NOT up to date (run tools/original-client/quests/build_range_triggers.py)")
            return 1
        print("range-triggers.json up to date")
        return 0
    OUT.write_bytes(text.encode("utf-8"))
    print("wrote %s: %s" % (OUT.relative_to(PROJECT), json.dumps(json.loads(text)["counts"], ensure_ascii=False)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
