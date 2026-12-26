"""Audit one supplied ACN chain. No changes outside the isolated audit directory."""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from math import dist
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = HERE / ".artifacts"
DATA = ROOT / "data/original-client"
Q = DATA / "quests"
QB = DATA / "quest-battles"
STORY = ROOT / "data/story/scenes"
IDS = (65991, 65992, 65993, 66639)
ROWS = (4260926, 4260927)
SOURCES = {}


def check(ok, what):
    if not ok:
        raise ValueError(what)


def read(path):
    raw = path.read_bytes()
    # Hash the same input on CRLF and LF checkouts.
    SOURCES[path.relative_to(ROOT).as_posix()] = sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
    return json.loads(raw)


def only(values, what):
    values = list(values)
    check(len(values) == 1, f"Expected one {what}, found {len(values)}")
    return values[0]


def pick(rows, key, value):
    return only((row for row in rows if row[key] == value), f"{key}={value}")


def step(quest, seq):
    return pick(quest["steps"], "seq", seq)


def reject(fn, label):
    try:
        fn()
    except ValueError:
        return
    raise ValueError("Invalid variant accepted: " + label)


def placement_patch(index, orig, chart, candidate, spawned, raw_scene):
    check(orig["questId"] == chart["questId"] == candidate["questId"] == 65991, "quest mismatch")
    check(orig["nativeId"] == chart["nativeId"] == candidate["nativeId"] == "ClsAcn050_00455", "wrong quest variant")
    check(spawned["territory"]["territoryType"] == 134, "wrong spawn territory")
    source = spawned["separate"]
    group = pick(source["legacyQuest"], "layer", "QST_ClsAcn050_000")
    listeners = [(r["listener"], r["conditionValue"]) for r in chart["listenerParamsRaw"]
                 if r["actorSpawnSeq"] == 3 and r["conditionType"] == 3]
    check(listeners == [(39, row) for row in ROWS], "different listener identity")
    check([chart["defines"][key] for key in ("ENEMY2", "ENEMY3")] == list(ROWS), "wrong enemy definitions")
    accepts = raw_scene["hooks"]["IsAcceptEvent"]["steps"]
    for key in ("ENEMY2", "ENEMY3"):
        check(any(r["args"] == [True] and "== SEQ_3" in r.get("condition", "") and
                  r["condition"].endswith("p4 == " + key) for r in accepts), "missing scripted trigger " + key)
    check(group["bnpcBase"]["value"] == 39 and group["count"] == len(group["points"]) == 2, "changed spawn group")
    check(group["bnpcName"]["id"]["value"] == 39 and
          group["bnpcName"]["id"]["tier"] == "legacy_layout_candidate", "legacy evidence changed")
    old = step(orig, 3)["kills"]
    new = step(candidate, 3)["kills"]
    check(orig["steps"][3]["seq"] == 3 and len(old) == len(new) == 2 and old[0] == old[1], "duplicate no longer present")
    check(old[0]["eventEnemy"]["levelRow"] == ROWS[0] and old[0]["bnpcNameId"] is None,
          "original definition changed")
    for row, kill in zip(ROWS, new):
        point = pick(group["points"], "instanceId", row)
        level = pick(source["levelSheet"], "levelRowId", row)
        twin = level["legacyTwin"]
        check(level["bnpcName"]["id"] is None and level["bnpcBase"]["value"] == 39 and
              level["bnpcBase"]["source"] == "tc_sheet:Level", "sheet source changed")
        check(twin["instanceId"] == row and twin["baseEqual"] and twin["groupKey"] == group["layer"]
              and twin["bnpcNameId"] == 39, "unmatched spawn witness")
        check(kill["bnpcBaseId"] == 39 and kill["counter"] is None and kill["bnpcNameId"] == 962
              and "INFERRED" in kill["nameEvidence"], "regional name is only a candidate")
        event = kill["eventEnemy"]
        p = event["placement"]
        check(event["levelRow"] == p["levelId"] == row and p["object"] == 39 and p["levelType"] == 9
              and p["territoryId"] == 134 and p["mapId"] == level["mapId"] == 15
              and p["radius"] == level["radius"] and p["eventId"] == level["eventIdRaw"] == 0, "misbound placement")
        check(dist(p["position"],level["position"]) < .001 and dist(point["position"],level["position"]) < .001
              and abs(p["yaw"] - level["yaw"]) < .0001, "position mismatch")
    check(dist(new[0]["eventEnemy"]["placement"]["position"], new[1]["eventEnemy"]["placement"]["position"]) > 2,
          "placements unexpectedly coincide")

    # RFC 6902. Refuse stale array offsets and preserve both original name gates.
    prefix = f"/quests/{index}"
    slot = prefix + "/steps/3/kills"
    path = slot + "/1/eventEnemy"
    return [
        {"op": "test", "path": prefix + "/questId", "value": 65991},
        {"op": "test", "path": prefix + "/steps/3/seq", "value": 3},
        {"op": "test", "path": slot, "value": old},
        {"op": "replace", "path": path + "/levelRow", "value": ROWS[1]},
        {"op": "replace", "path": path + "/placement", "value": new[1]["eventEnemy"]["placement"]},
    ]


def apply(patch, doc):
    for action in patch:
        target = doc
        *parts, key = action["path"][1:].split("/")
        for part in parts:
            target = target[int(part) if isinstance(target, list) else part]
        if action["op"] == "test":
            check(target[key] == action["value"], "source does not match " + action["path"])
        else:
            check(action["op"] == "replace" and key in target, "invalid replacement")
            target[key] = deepcopy(action["value"])


def fixtures(chart, original, donor, spawned, scenes, other, alt, index):
    before = deepcopy(original)
    patch = placement_patch(index, original, chart, donor, spawned, scenes)
    corrected = deepcopy(original)
    apply(patch, {"quests": [None] * index + [corrected]})
    check(original == before and corrected["gates"] == original["gates"], "must preserve gates")
    check([k["eventEnemy"]["levelRow"] for k in step(corrected,3)["kills"]] == list(ROWS),
          "unfixed row")
    check(all(k["bnpcNameId"] is None and k["name"] is None for k in step(corrected,3)["kills"]),
          "must not select a display name")
    check(set(corrected.keys()) == set(original.keys()), "no new fields")
    for key in original.keys() - {"steps"}:
        check(corrected[key] == original[key], "unexpected change to " + key)
    for prev, after in zip(original["steps"], corrected["steps"]):
        if prev["seq"] != 3:
            check(prev == after, "non-target step changed")
    group = pick(spawned["separate"]["legacyQuest"], "layer", "QST_ClsAcn050_000")
    legacy = group["bnpcName"]["tcName"]["value"]

    def put(tag, *rows):
        (OUT / f"{tag}.json").write_text(json.dumps({"quests": rows}, ensure_ascii=False), encoding="utf-8")

    def trial(row, ident=39, quantity=1):
        clone = deepcopy(row)
        for k in step(clone,3)["kills"]:
            k["bnpcNameId"] = ident
            k["name"] = legacy if ident == 39 else step(donor,3)["kills"][0]["name"]
        for k in step(clone,1)["kills"]:
            k["qty"] = quantity
        return clone

    put("position-only", corrected)
    put("repeat", trial(original))
    put("legacy-name", trial(corrected), other, alt)
    put("area-name", trial(corrected,962))
    put("counter-max", trial(corrected,quantity=3))
    tests = []
    for label, field, wrong in (("same row", "levelRow", ROWS[0]), ("same coordinates", "position", [1.185,24.5,195.275]),
                                ("wrong zone", "territoryId", 129), ("wrong base", "object", 38),
                                ("wrong yaw", "yaw", 0.0), ("wrong level", "levelId", ROWS[0])):
        bad = deepcopy(donor)
        ev = step(bad,3)["kills"][1]["eventEnemy"]
        (ev if field == "levelRow" else ev["placement"])[field] = wrong
        reject(lambda: placement_patch(index, original, chart, bad, spawned, scenes), label)
        tests.append(label)
    altered = deepcopy(original)
    step(altered,3)["kills"][0]["bnpcNameId"] = 39
    reject(lambda: apply(patch, {"quests":[None]*index+[altered]}), "changed name")
    reject(lambda: apply(patch, {"quests":[None]*index+[corrected]}), "already patched")
    return patch, tests + ["changed name", "already patched"]


def run_probe():
    exe = ROOT / "work/engine_route/dotnet/dotnet.exe"
    local = ROOT / "work/engine_route/nuget"
    # No other OF_* options inherited. Never print the environment.
    env = {k:v for k,v in os.environ.items() if k.upper() in {
        "PATH","SYSTEMROOT","WINDIR","COMSPEC","PATHEXT","PROCESSOR_ARCHITECTURE","NUMBER_OF_PROCESSORS",
        "PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMDATA", "ALLUSERSPROFILE", "PROGRAMW6432"}}
    env.update(DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(OUT / "cli"),
               DOTNET_NOLOGO="1", DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="true", NUGET_PACKAGES=str(OUT/"packages"),
               NUGET_HTTP_CACHE_PATH=str(OUT/"cache"), TEMP=str(OUT/"tmp"), TMP=str(OUT/"tmp"),
               APPDATA=str(OUT/"appdata"), LOCALAPPDATA=str(OUT/"local"), USERPROFILE=str(OUT/"cli"),
               OF_QUEST_LOCK_INTERIM="0", OF_QUEST_ALLOW_HANDOVER="1", OF_QUEST_VARS="1",
               OF_QB_PROMPT="1", OF_DUTY="1", OF_QUEST_BATTLE="instance", OF_SCENES_NEW="1",
               OF_QUEST_EVENT_ENEMIES="1", OF_QUEST_EOBJ="1", OF_QUEST_EOBJ_SPAWN="1")
    (OUT/"tmp").mkdir(exist_ok=True)
    for command in (["build", HERE/"AcnEvidence.csproj", "--artifacts-path", OUT,
                     "--configuration","Release","--source",local,"--configfile",HERE/"NuGet.Config","--disable-build-servers",
                     "-p:NuGetAudit=false","-p:UseSharedCompilation=false","-m:1","--verbosity","quiet"],
                    [OUT/"bin/AcnEvidence/release/AcnEvidence.dll"]):
        result = subprocess.run([exe,*command], cwd=OUT, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300)
        lines = result.stdout.decode("utf-8", errors="replace").splitlines()
        if result.returncode:
            raise RuntimeError("\n".join(lines[:10]))
    return json.loads(only((line[11:] for line in lines if line.startswith("ACN_RESULT ")), "ACN result"))

def audit_scene(charts, defs, scenes, alt):
    tables = {i: read(Q/f"scenes/{i}.json") for i in IDS}
    npcs = {i:read(DATA/f"npcs/{i}.json") for i in (129,134)}
    live = read(Q/"playable.json")["quests"]
    for qid in IDS:
        original = charts[qid]
        client = scenes[qid]
        check(client["questId"] == qid and client["nativeId"] == original["nativeId"] == defs[qid]["nativeId"],
              "wrong story version")
        req = original["requirements"]
        definition = defs[qid]["requirements"]
        check([v["id"] for v in req["previousQuests"]] == definition["previous"] and
              req["previousQuestJoin"] == definition["previousJoin"] and req["classJobRequiredId"] == 26,
              "quest prerequisite or job changed")
        check(tables[qid]["nativeId"] == original["nativeId"], "wrong dialogue table")
    for i, prev in ((65987,[]),(65988,[65987]),(65989,[]),(65990,[65988]),(66639,[65992,65993])):
        check(pick(live,"questId",i)["requirements"]["previous"] == prev, "earlier job branch changed")
    check(pick(live,"questId",65989)["requirements"]["startClassJobId"] == 26, "starting class restriction")

    def actor(t, npc, instance, relevant):
        row = pick(npcs[t]["npcs"],"instanceId",instance)
        check(row["enpcBaseId"] == npc and row["levelRow"]["row"] == instance and
              row["levelRow"]["territory"] == t, "actor placement mismatch")
        check(all(any(h["handlerId"] == h.get("questId") == k for h in row["handlers"]) for k in relevant),
              "missing actor handler")
        if row["spawn"]["policy"] == "quest-gated":
            check(set(relevant) <= set(row["spawn"]["questIds"]), "invisible actor")
        else:
            check(row["spawn"]["policy"] == "standing", "non-standing actor")

    actor(129,1000909,2470123,IDS)
    actor(129,1005199,4260826,[65992,65993,66639])
    actor(134,1005200,4260871,[65992,65993])
    actor(134,1005201,4260872,[65992,65993])
    intro = scenes[65991]
    first = step(defs[65991],1)
    check([k["qty"] for k in first["kills"]] == [1,1] and
          [t["qty"] for t in first["todos"]] == [1,1] and
          [t["counterMax"] for t in first["todos"]] == [3,3] and
          step(charts[65991],1)["killCountPerTarget"] == 1, "first objective conflict changed")
    hooks = intro["hooks"]
    accepts = hooks["IsAcceptEvent"]["steps"]
    for n, (counter, species) in enumerate((("UI8AL",393),("UI8BH",405))):
        row = first["kills"][n]
        check(row["counter"] == counter and row["bnpcNameId"] == species, "species differs")
        expr = f"p1:GetQuest{counter}(p0:GetQuestId())"
        check(any(v["args"] == [{"expr":expr},3] and v["condition"].endswith(f"p2 == {n}")
                  for v in hooks["GetTodoArgs"]["steps"]), "counter max")
        check(any(v["args"] == [False] and v["condition"].endswith(f"p3 == ENEMY{n} and 3 <= {expr}")
                  for v in accepts), "counter rejection threshold")
    check(any(v["args"] == [False] and v["condition"].endswith("== SEQ_3 and p2:GetBaseId() == EOBJECT1")
              for v in hooks["IsTargetingPossible"]["steps"]), "inactive object has changed")
    trigger = hooks["GetGimmickState"]["steps"][0]["args"][0]["expr"]
    check("IsBattleNpcTriggerOwner" in trigger, "ownership guard absent")
    for seq, key, eobj, level in [(3,"EOBJECT0",2002266,4269210),(4,"EOBJECT2",2002476,4314044)]:
        obj = pick(npcs[134]["eobjs"],"instanceId",level)
        check(obj["eobjBaseId"] == intro["defines"][key]["value"] == eobj and
              obj["layer"] == "QST_ClsAcn050_000" and
              {"questId":65991,"seq":seq,"role":"target"} in obj["questUses"], "object usage")
        check(pick(step(defs[65991],seq)["targetEobj"],"eobjId",eobj)["levelRow"] == level,
              "definition object placement")
        check(any(v["args"] == [True] and v["condition"].endswith(f"== SEQ_{seq} and p3 == {key}")
                  for v in accepts), "object stage")
    check(pick(npcs[134]["eobjs"],"instanceId",4260848)["eobjBaseId"] ==
          intro["defines"]["EOBJECT1"]["value"] == 2001889, "alternate object")
    check(any(r["sequence"] == 4 and r["actor"]["id"] == 2002476 and r["headScene"] == 9 and
              r["confidence"] == "order-dp" for r in tables[65991]["interactions"]),
          "object scene order changed")

    def methods(i, number):
        return {r["method"] for r in pick(scenes[i]["scenes"],"scene",number)["steps"]}

    check("NpcTrade" in methods(65991,12) and "PlayCutScene" in methods(65991,9), "recheck trade/scene")
    trade = pick(tables[65991]["interactions"],"headScene",12)
    check(trade["sequence"] == 255 and trade["handsOverItems"] and
          [item["eventItemId"] for item in trade["tradeItems"]] == [2000796] and
          intro["defines"]["ITEM0"]["value"] == 2000796 and
          [s["scene"] for s in trade["scenes"]] == [12,13], "trade item or report order")

    for i, number in ((65991,13),(65993,18),(66639,3)):
        check({"QuestReward","QuestCompleted"} <= methods(i,number), "reward script changed")
    for i in (65992,65993):
        chart = charts[i]
        evidence = chart["questBattles"]
        check(len(evidence) == 1 and evidence[0]["questBattleId"] == 50 and
              evidence[0]["entryScenes"]["scenes"] == [4] and charts[i]["defines"]["QUESTBATTLE0"] == 50 and
              charts[i]["defines"]["ACTOR2"] == 1005200 and scenes[i]["defines"]["ACTOR2"]["value"] == 1005200,
              "battle linkage")
        potential = [r for r in chart["steps"] if r["type"] == "quest-battle"]
        check(len(potential) == 1 and potential[0]["seq"] is None, "battle sequence data changed")
        check(any(v["actorSpawnSeq"] == 4 and v["listener"] == 1005200 for v in chart["listenerParamsRaw"]),
              "actor sequence")
        offer = pick(scenes[i]["scenes"],"scene",4)["steps"]
        check(any(v["method"] == "YesNoQuestBattle" and v["args"] == [{"define":"QUESTBATTLE0"}] for v in offer),
              "prompt is not a result")
        guards = scenes[i]["hooks"]["IsAcceptEvent"]["steps"]
        check(any(v["args"] == [True] and v["condition"].endswith("== SEQ_4 and p3 == ACTOR2")
                  for v in guards) and any(v["args"] == [False] and
                  "== SEQ_4 and p3 == ACTOR2 and 1 <= p1:GetQuestUI8AL" in v["condition"] for v in guards),
              "prompt counter guard")
        check(any(v["startsQuestBattle"] and v["startsQuestBattle"]["questBattleId"] == 50 and
                  v["sequence"] == 4 and v["actor"]["id"] == 1005200 and v["confidence"] == "order-dp"
                  for v in tables[i]["interactions"]), "inferred scene mapping")
    for seq, npc, scene in ((3,1005199,3),(4,1005200,4),(5,1005201,12)):
        row = pick(step(alt,seq)["interactions"],"actorId",npc)
        check((row["headScene"],row["confidence"]) == (scene,"order-dp"), "alternate order changed")
    base = pick(step(defs[65993],4)["interactions"],"actorId",1005200)
    check(base["headScene"] == 3 and step(alt,4)["type"] == "talk" and
          pick(step(defs[65993],4)["interactions"],"actorId",1005202)["headScene"] == 12,
          "original scene disagreement changed")
    return {
        "firstStep": {"definitionQuantities":[1,1], "counterThresholds":[3,3], "status":"OPEN"},
        "objectCandidates": [{"sequence":3,"object":2002266,"instance":4269210},
                             {"sequence":4,"object":2002476,"instance":4314044}],
        "stage3Untargetable": {"object":2001889,"instance":4260848},
        "promptCandidate": {"quest":65993,"sequence":4,"actor":1005200,"instance":4260871,
                            "territory":134,"promptScene":4,"counter":"UI8AL","maxExclusive":1},
        "sceneConflicts": [3,4,12],
        "resultSequence":None,
        "reportTradeScene":12, "eventItem":2000796, "reportRewardScene":13,
    }


def validate_actors(rows, chart, arena):
    check(len(rows) == len({r["levelRow"] for r in rows}) == 11, "duplicate or missing cast")
    check(arena["territory"]["territoryType"] == 285 and arena["territory"]["bg"] == "s1f1", "battle territory")
    points = [(grp, point) for grp in arena["ambient"] for point in grp["points"]]
    allies = arena["separate"]["allies"]
    check((len(points), len(allies)) == (9,2), "unexpected encounter count")
    for row in rows:
        level = row["levelRow"]
        place = pick(chart["questBattles"][0]["layoutRows"],"levelRowId",level)
        check(row["status"] == "bound" and row["matchLevel"] == "position" and row["nameplateCheck"] == "OPEN",
              "position or nameplate evidence changed")
        check(row["questBattleId"] == 50 and row["battleTerritoryTypeId"] == row["levelTerritory"] ==
              place["territoryTypeId"] == 285 and place["levelType"] == 9 and row["bnpcBaseId"] ==
              place["bnpcBaseOrObject"] and row["param"] == place["param"] and
              dist(row["position"], place["position"]) < .001, "battle actor mismatch")
        if row["role"] == "enemy":
            grp, point = only(((g,p) for g,p in points if p["instanceId"] == level), "encounter placement")
            check((grp["bnpcBase"]["value"], grp["bnpcName"]["id"]["value"], point["param"], point["wave"]) ==
                  (row["bnpcBaseId"],row["bnpcNameId"],row["param"],row["wave"]) and
                  dist(point["position"],row["position"]) < .001, "encounter placement mismatch")
        else:
            ally = pick(allies, "levelRow", level)
            check(row["role"] == ally["role"] == "ally" and ally["status"] == row["status"]
                  and all(ally[k] == row[k] for k in ["param","bnpcBaseId","bnpcNameId"])
                  and dist(ally["position"],row["position"]) < .001, "ally mismatch")


def battle_review(charts):
    plan = read(QB/"50.json")
    alt = read(QB/"e27-2/qb-50.json")
    arena = read(DATA/"encounters/e28-arr-qb/qb-50.json")
    rows = [r for r in read(QB/"blk-qb-enemies/enemy-bindings.json")["rows"] if r["questBattleId"] == 50]
    registered = read(QB/"instance-bindings.json")["battles"]
    check(not any(row["questBattleId"] == 50 or row["questId"] in (65992,65993) for row in registered),
          "battle is now registered, revise this audit")
    check(plan["quest"]["id"] == arena["x_encounter"]["quest"]["id"] == 65993 and
          plan["questBattleId"] == alt["questBattleId"] == arena["x_encounter"]["questBattleId"] == 50,
          "incorrect battle identity")
    check(plan["entry"]["promptScene"] == 4 and plan["entry"]["questSequence"] == 4 and
          plan["entry"]["actor"]["id"] == 1005200 and plan["entry"]["confidence"] == "order-dp" and
          plan["resultSequence"] is None and not plan["dutyListenerRows"], "entry or result evidence changed")
    check(pick(alt["quests"],"questId",65992)["projectEntry"] is None and
          pick(alt["quests"],"questId",65993)["projectEntry"]["questSequence"] == 4, "branch linkage changed")
    check(alt["territory"]["territoryTypeId"] == alt["territory"]["cfcTerritoryType"] == 285 and
          alt["territory"]["cfc"] == 345 and alt["territory"]["cfcContent"] == 50 and
          alt["enterInstance"]["popRangeAll"] == [dict(levelRow=4255765,position=[-110.523,45.358,-245.568],yaw=2.4309)],
          "battle entry candidates")
    check(plan["sheet"]["levelSync"] == alt["sheet"]["levelSync"] == arena["x_encounter"]["levelSync"]["value"] == 14,
          "level sync")
    check(arena["x_encounter"]["winCondition"]["originalStructured"]["kind"] == "OPEN" and
          plan["winLose"]["win"]["source"] == "none", "original win status changed")
    validate_actors(rows, charts[65993], arena)
    failures = []
    for key, value in [("levelRow",rows[1]["levelRow"]),("levelTerritory",134),("bnpcNameId",39),
                       ("position",[0,0,0]),("status","unknown"),("param","unassigned")]:
        trial = deepcopy(rows)
        trial[0][key] = value
        reject(lambda: validate_actors(trial,charts[65993],arena), "bad battle " + key)
        failures.append(key)
    bad_arena = deepcopy(arena)
    bad_arena["separate"]["allies"][0]["position"] = [0,0,0]
    reject(lambda: validate_actors(rows,charts[65993],bad_arena), "wrong ally coordinates")
    failures.append("ally position")
    return {
        "id":50, "cfc":345, "territory":285, "levelSync":14, "startCandidate":4255765,
        "positionBindings":{"enemy":9,"ally":2}, "clientNamesConfirmed":0, "originalWin":"OPEN",
        "waveOrder":"adapted-only", "registered":False, "negativeTests":failures
    }


def audit(write):
    OUT.mkdir(exist_ok=True)
    full = read(Q/"definitions-e25d.json")["quests"]
    index = only((n for n,q in enumerate(full) if q["questId"] == 65991), "65991")
    defs = {i:pick(full, "questId", i) for i in IDS}
    chart = read(Q/"class-ACN-SMN-SCH.json")["quests"]
    charts = {i:pick(chart, "questId",i) for i in IDS}
    hinted = read(Q/"e27-gap-data-4/65991.json")
    alt = read(Q/"e27-gap-data-6/65993.json")["definition"]
    spawned = read(DATA/"spawns/134.json")
    scenes = {i:read(STORY/f"{i}.json") for i in IDS}
    patch, bad = fixtures(charts[65991],defs[65991],hinted,spawned,scenes[65991],defs[65992],alt,index)
    stages = audit_scene(charts,defs,scenes,alt)
    battle = battle_review(charts)
    result = run_probe()
    report = {
        "scope":"offline-only", "enabled":False, "quest":65991,
        "positions":{"old":[4260926,4260926],"proposed":list(ROWS),"base":39,"territory":134,
                     "legacyCandidate":39,"areaCandidate":962,"selectedName":None,"negativeTests":bad},
        "stages":stages,"battle":battle,"rules":result,"sourcesLfSha256":dict(sorted(SOURCES.items()))
    }
    for f, body in (("65991-position.patch.json",patch),("verified.json",report)):
        text = json.dumps(body,ensure_ascii=False,indent=2)+"\n"
        file = HERE / f
        if write:
            file.write_text(text,encoding="utf-8",newline="\n")
        else:
            check(file.read_text(encoding="utf-8")==text,"Evidence changed: " + f)
    print(f"PASS {result['checks']} rules checks, {len(bad)+len(battle['negativeTests'])} bad inputs rejected, "
          f"2 distinct placements, 9 enemy and 2 ally rows. Gate disabled.")
    print("Generic talk can skip the battle:",result["genericTalkWouldAdvanceWithoutBattle"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true",help="Update the proposal and evidence inside acn-chain")
    args = parser.parse_args()
    audit(args.write)
