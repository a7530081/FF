"""Bind reviewed MSQ films displaced by listener alignment or area reporting."""
import json
import math

import msq_landing
import msq_sites as sites
from msq_area_evidence import _check, _npc, _one


# Pin the four decoded sources together. These corrections deliberately differ
# from the generated listener alignment, so re-review even a dispatch-only edit.
_SOURCES = {
    67172: "c44e6dd13e209c9eb278f68ece6d4d5d4bf2696a25227d928e32e19e8f08940c",
    69302: "3fd4a81ddad4f53ddeeca73815c09c05170eb75aa85381548b9d8ac92d78b4be",
    70064: "130d839a781f0b7e44994fdafd55c3929a0922fa5335893c3ac2a243759d4807",
    69213: "1161da5c1debd122179a244407bc9e1a60d6f2d835c84e28898a7d25a872072c",
}

# One quest-specific Level row each, checked against the live scene marker.
_LANDINGS = {
    67172: (418, 5861454, "QST_HeaVna335", (-160.975, 27.979, -111.687), -2.36802146),
    69302: (817, 8260018, "QST_LucKmh106", (-238.94, -3.22, 329.62), -1.29154373),
    70064: (962, 9284314, "QST_AktKmh103", (-305.587, 18.485, 11.655), 2.2855876),
}


def _landing(ctx):
    record = _one(msq_landing.review_pops(ctx).values())
    _check(record["pin"] == _LANDINGS[ctx["id"]])
    zone, pop, _, position, yaw = record["pin"]
    return dict(territory=zone, pop=pop, position=list(position), yaw=yaw)


def _search_report(ctx):
    # No SEQ_FINISH branch is emitted for the lone area listener. The only
    # Quest target on this layer owns the lone reward and completion handler.
    actor = 1031739
    story, raw = ctx["story"], ctx["raw"]
    step = ctx["definition"]["steps"][-1]
    node = story["target"]
    source = _one(step["targetEnpc"])
    point = _one(node["placementCandidates"])
    area = _one(node["finalTodoLevels"])
    todo = _one(v for v in story["objectives"]["todos"] if v["completesSeq"] == 255)
    listener = _one(story["objectives"]["sequences"][-1]["listeners"])
    _check(step["type"] == "report" and step["kinds"] == ["talk"]
           and source["enpcBaseId"] == listener["id"] == node["id"] == point["object"] == actor
           and source["role"] == listener["role"] == "area-target"
           and source["levelRowCandidates"] == [point["levelId"]] == [8132235]
           and area["levelType"] == 51 and source["areaRows"] == todo["levels"] == [8132231]
           and todo["levelDetails"] == [area] and area["territoryId"] == point["territoryId"] == 820
           and math.dist(area["position"], point["position"]) < area["radius"]
           and all("SEQ_FINISH" not in str(h) for h in raw["hooks"].values()))
    rows = json.loads(sites._zone_file(ctx, 820)[0].read_bytes())["npcs"]
    npc = _one(row for row in rows if row["enpcBaseId"] == actor)
    _npc(ctx, source, npc, "QST_LucKmg105", 820)
    _check(_one(npc["handlers"])["role"] == "target")
    owner = _one(i for i in ctx["dispatch"]["interactions"] if i["sequence"] == 255)
    scene = _one(owner["scenes"])
    _check(owner["trigger"] == "talk" and owner["actor"]["id"] == actor
           and owner["actor"]["condition"] == [0, 0] and owner["confidence"] == "structure"
           and scene["scene"] == 7 and scene["reward"] and scene["completed"]
           and scene["cutscenes"] == [{"define": "CUTSCENE0", "id": 2190}])
    handlers = sites._script(ctx)
    reward_scene, reward = sites._calls(handlers, "QuestReward")
    done_scene, done = sites._calls(handlers, "QuestCompleted")
    _check(reward_scene == done_scene == 7 and reward["id"] == 17 and done["condition"] == "ret#17"
           and sites._returns(handlers, 7) == [([{"result": 17}, {"expr": "ret#17[1]"}], None), ([], None)])
    site = sites._location(ctx, False, [7], area=point)
    return dict(seq=255, op="complete", sites=[site], block="")


def _review(ctx, stages):
    from msq_steps import make_steps

    q = ctx["id"]
    _check(msq_landing._digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")]) == _SOURCES[q])
    _check(stages == [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)])
    _check([(s["seq"], s["block"]) for s in stages if s["block"]] ==
           ([(255, "site-report-condition")] if q == 69213 else []))
    result = list(stages)
    if q == 69213:
        result[-1] = _search_report(ctx)
        return result

    move = _landing(ctx)
    handlers = sites._script(ctx)

    def attach(index, actor, instance, before, after, **fields):
        stage = stages[index]
        old = _one(stage["sites"])
        _check((old["actor"], old["instance"], old["scenes"]) == (actor, instance, before))
        new = sites.validate_site(ctx, "npc", actor, instance, old["territory"], old["position"], after)
        _check(new["scenes"] == after)
        result[index] = dict(stage, sites=[dict(old, **new, **fields)])

    def speakers(n):
        return {op["speakerKey"] for op in handlers[n] if op["method"] == "Talk"}

    if q == 67172:
        # Estinien fades out after acceptance. The displaced Ysayle line
        # is 3. Handler 2 plays four clips (848 is defined but never called).
        report = _one(stages[-1]["sites"])
        _check(speakers(1) == {"ESTINIEN"} and speakers(3) == {"ICEHEART"}
               and [v["cutsceneIds"] for v in handlers[2] if v["method"] == "PlayCutScene"] ==
                   [[846], [847], [849], [850]]
               and report["territory"] == move["territory"] and report["actor"] == 1012750
               and math.dist(move["position"], report["position"]) < 6)
        attach(0, 1014110, 5899672, [0, 1], [0, 1, 2], move=move)
    elif q == 69302:
        # Preserve the inventory exchange and its response. Asgeir's actual
        # ambient line is 18, immediately after Y'shtola's broom sequence.
        delivery = _one(stages[3]["sites"])
        _check(stages[3]["op"] == "deliver" and delivery["eventItem"] == 2002970
               and speakers(15) == speakers(16) == {"YSHTOLA"} and speakers(18) == {"ASGEIR"}
               and _one(stages[-1]["sites"])["clips"] == [22])
        attach(3, 1032513, 8260011, [15, 16], [15, 16, 17], move=move)
    else:
        # Friends for the Road: the Annex audience has the Eureka branch
        # and the first two Codex notices (G'raha and Krile). The next four
        # follow Y'shtola. EOBJECT0 is present but unannounced, never a ToDo.
        listeners = _one(v["listeners"] for v in ctx["story"]["objectives"]["sequences"] if v["seq"] == 2)
        _check([(v["id"], v["role"]) for v in listeners] ==
               [(1039581, "target"), (2012835, "present"), (1039650, "present")]
               and speakers(3) == {"OJIKATSUNJIKA"} and speakers(7) == {"GRAHATIA"}
               and ctx["raw"]["defines"]["QST_COMP_CHK_00"]["value"] == 68614
               and [[op["args"][1]["define"] for op in handlers[n] if op["method"] == "LogMessage"]
                    for n in (4, 5, 8)] == [["LOG_MESSAGE0", "LOG_MESSAGE1"],
                    ["LOG_MESSAGE2", "LOG_MESSAGE3", "LOG_MESSAGE4", "LOG_MESSAGE5"], ["LOG_MESSAGE6"]])
        attach(1, 1038588, 8929174, [3], [3, 4], move=move)
        attach(2, 1039581, 9159078, [4], [5])
    return result


def bind(ctx, stages):
    """Return a full reviewed route or decline without changing the caller's inputs."""
    try:
        if ctx["id"] not in _SOURCES:
            return None
        result = _review(ctx, stages)
        films = [n for stage in result for site in stage["sites"] for n in site["clips"]]
        _check(films == [v["scene"] for v in ctx["raw"]["scenes"]
                         if any(op["method"] == "PlayCutScene" for op in v["steps"])])
        return result
    except (ValueError, KeyError, TypeError, AttributeError, OSError, IndexError, OverflowError):
        return None
