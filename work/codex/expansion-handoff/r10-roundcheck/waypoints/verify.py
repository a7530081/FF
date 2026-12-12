"""Cross-check author-route waypoints against native TC listener and placement rows."""
from pathlib import Path
from collections import defaultdict, Counter
import gzip
import hashlib
import json
import math
import sys

HERE = Path(__file__).resolve().parent
CODEX = HERE.parents[2]
ROOT = CODEX.parents[1]
R10 = ROOT.parent / "FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10"
sys.path.insert(0, str(CODEX / "arr-base/quest-battle-coverage"))
from audit import native
sys.path.insert(0, str(ROOT / "tools/store"))
from exdio import Exh, load_page, read_col

def records(relative):
    with gzip.open(R10 / relative, "rt", encoding="utf8") as file:
        yield from map(json.loads, file)

bindings = json.loads((CODEX / "expansion-handoff/director-families/bindings.json").read_bytes())
by_stage = {(b["quest"],b["sequence"]): b for b in bindings}
route_source = "modules/quests/data/route_steps.jsonl.gz"
route = []
steps = []
for row in records(route_source):
    q, seq, step = row["quest_id"], row["sequence_value"], row["step"]
    if q == 70058:
        steps.append({"sequence": seq, "action":step["InteractionType"], "actor":step.get("DataId"),
                      "cfc":step.get("DutyOptions",{}).get("ContentFinderConditionId")})
    if (q,seq) in by_stage and step["InteractionType"] == "SinglePlayerDuty":
        route.append(row)
refs = {(r["step"].get("TerritoryId"),r["step"].get("DataId")) for r in route}
quests = native("Quest", {b["quest"] for b in bindings})
level = Exh("Level")
schema = json.loads((R10/"legacy/r6/catalog/schema/Level.json").read_bytes())
fields = {f["name"]:f["original_index"] for f in schema["fields"]}
assert hashlib.sha256((Path(__import__("exdio").EXD)/"Level.exh").read_bytes()).hexdigest() == schema["header_sha256"]
placed = defaultdict(list)
for page, _ in level.pages:
    for idx, _, _, _, body in load_page("Level",page)[3]:
        kind = read_col(level,body,fields["Type"])
        actor = read_col(level,body,fields["Object"])
        territory = read_col(level,body,fields["Territory"])
        if (territory,actor) in refs:
            placed[territory,actor].append((idx, [read_col(level,body,fields[k]) for k in "XYZ"], kind))
rows = []
for r in route:
    q,seq = r["quest_id"],r["sequence_value"]
    b = by_stage[q,seq]
    s = r["step"]
    actor, zone, pos = s.get("DataId"), s.get("TerritoryId"), s.get("Position")
    xyz = [pos[k] for k in "XYZ"] if pos else None
    spots = sorted((round(math.dist(xyz,p),5),idx,p,kind) for idx,p,kind in placed[zone,actor]) if xyz else []
    listeners = []
    for i in range(64):
        key = f"QuestListenerParams[{i}]."
        if actor and quests[q].get(key+"Listener")==actor:
            listeners.append([i,quests[q][key+"ActorSpawnSeq"]])
    rows.append(dict(**b,routeSource=r["source_path"],routePointer=r["source_pointer"],
                     actor=actor,zone=zone,routePosition=xyz,nearestNative=spots[:2],
                     nativeListeners=listeners,listenerAtSequence=any(x[1]==seq for x in listeners)))
q70058 = next(r for r in rows if r["quest"]==70058)
assert q70058["nearestNative"][0][1]==9164247 and q70058["listenerAtSequence"]
archive = next(r for r in records("modules/quest_execution/data/quest_progress_execution.jsonl.gz") if r["quest_id"]==70058)
native_hash = json.loads((CODEX/"arr-post/ultima/evidence.json").read_bytes())["bytecodeSha256"]
assert archive["callback_source_hashes"]==[native_hash] and archive["official_server_progression_verified"] is False
duty_rows = {r["cfc_id"]: [r["route_steps"],r["live_clears"]] for r in records("modules/duties/data/required_cfc_evidence.jsonl.gz")}
summary = dict(bindings=len(bindings), withWaypoint=len({r["quest"] for r in rows}), waypoints=len(rows),
               sameStageListener=sum(r["listenerAtSequence"] for r in rows),
               nativePlacement=sum(bool(r["nearestNative"]) for r in rows),
               corroborated=sum(bool(r["nearestNative"]) and r["listenerAtSequence"] for r in rows))
out = dict(summary=summary, routeSource=route_source, steps70058=steps, callbacks70058=archive["callback_count"],
           callbackSha256=native_hash, rawDutyRouteStepsAndLiveClears={k:duty_rows.get(k) for k in (16,58,61,830,867)},
           missing=[b for b in bindings if not any(b["quest"]==r["quest"] and b["sequence"]==r["sequence"] for r in rows)], rows=rows)
(HERE/"verified.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(summary, q70058["nearestNative"][:1])

# The tolerance is only for comparing two exported positions, not a trigger radius.
from tempfile import TemporaryDirectory
import subprocess
import importlib.util
import os

entries = []
for r in rows:
    nearest = r["nearestNative"]
    assert r["listenerAtSequence"] and nearest and nearest[0][0] <= 0.05
    assert len(nearest) == 1 or nearest[1][0] > 0.05
    distance, level_id, coordinates, kind = nearest[0]
    assert kind in (8, 45)
    entries.append(dict(quest=r["quest"], sequence=r["sequence"], actor=r["actor"], territory=r["zone"],
                        level=level_id, levelType=kind, cfc=r["cfc"]))
assert len(entries) == len({e["quest"] for e in entries}) == 33
patch = []
inputs = {"entrance_observation.py": (HERE/"rule.py").read_text(encoding="utf8"),
          "entrances.json": json.dumps(entries, ensure_ascii=False, indent=2)}
for name, value in inputs.items():
    target = "tools/solo-entrance-observation/" + name
    lines = value.splitlines()
    patch.extend([f"diff --git a/{target} b/{target}", "new file mode 100644", "--- /dev/null", "+++ b/"+target,
                  f"@@ -0,0 +1,{len(lines)} @@"] + ["+"+line for line in lines])
proposal = HERE/"entrances.patch"
proposal.write_text("\n".join(patch)+"\n",encoding="utf8",newline="\n")
with TemporaryDirectory(dir=HERE) as tmp:
    subprocess.run(["git","apply","--no-index",str(proposal)],cwd=tmp,check=True,
                   env=os.environ | {"GIT_CEILING_DIRECTORIES":str(HERE)})
    path = Path(tmp)/"tools/solo-entrance-observation/entrance_observation.py"
    spec = importlib.util.spec_from_file_location("entrance_observation",path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for r in entries:
        args = [r[k] for k in ("quest","sequence","territory","actor","level")]
        assert module.match_entrance(*args, enabled=True) == r["cfc"]
        assert module.match_entrance(*args) is None
        for i in range(len(args)):
            wrong = list(args)
            wrong[i] = -1
            assert module.match_entrance(*wrong,enabled=True) is None
print("source interactions 33 accepted, 198 refused")
