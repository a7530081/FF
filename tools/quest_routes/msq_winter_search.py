"""70208, Garlemald. Four surveys, two ambushes and a filmed return.

The user-supplied TC Level and quest layer give exact placements. The
encounter order and sizes agree with the Kindled Spirit walkthrough
(https://ffxiv.consolegameswiki.com/wiki/Kindled_Spirit). The names were
checked in TC BNpcName rows 12276/12277, not inferred from ambient spawns.
"""
from collections import Counter
import json
import math

from msq_area_evidence import _check, _one
from msq_hunt import _bindings
from msq_landing import _digest, review_pops
from msq_object_hunt import _enemy
from msq_sites import _zone_file, make_offer, make_report, validate_site


_ERRORS = (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError, OverflowError)
_SEAL = "2dbe930a87172e179cd665a78940f90192a5e88bc30093a6106006e0e0531d38"
# Listener order determines the group index. Type 51 row 9553297 is only
# a shared map hint. Never use it for a spawn or a completed survey.
_POINTS = (
    (2013051, 9553296, 5, ""),
    (2013226, 9720935, 9, ""),
    (2013307, 9720939, 21, "UI8AL"),
    (2013308, 9720940, 23, "UI8BH"),
)
_BASES = {
    16030: (3659, 1, 12277, "來訪陷阱手"),
    16028: (53, 1, 12276, "來訪巨蠅"),
    16029: (53, 2, 12276, "來訪巨蠅"),
}


def _survey(ctx, objects, records, actions):
    from msq_steps import _qualification

    _qualification(ctx, 2)
    step = ctx["definition"]["steps"][2]
    raw, story = ctx["raw"], ctx["story"]
    hooks, scenes = raw["hooks"], raw["scenes"]
    todo = _one(t for t in story["objectives"]["todos"] if t["completesSeq"] == 2)
    listeners = _one(s["listeners"] for s in story["objectives"]["sequences"] if s["seq"] == 2)
    _check(step["type"] == "kill" and step["seq"] == 2 and todo["qty"] == len(objects) == 4
           and _one(step["counters"]) == dict(todoIndex=1, var="UI8AH", max=4, label="client-lua-static")
           and hooks["GetTodoArgs"]["steps"][2]["args"] == [dict(expr="p1:GetQuestUI8AH(p0:GetQuestId())"), 4])
    # EVENTACTION0 immediately follows EOBJECT0 and its TC label is the
    # shared ToDo verb. EVENTACTION1 follows ENEMY0 and is not a survey.
    action = raw["defines"]["EVENTACTION0"]["value"]
    _check(action == 50 and actions[1]["Name"] == "張望" and actions[1]["CastTime"] == 5
           and actions[1]["Name"] in todo["text"])
    popup = hooks["OnPopEnemy"]["steps"][0]
    _check(popup["condition"] == "p0:IsContainEnemy(ENEMY4, p3, p4, p5, p6) == true"
           and popup["method"] == "ScenarioMessage" and popup["textKey"].endswith("_042"))
    triggers, sites = [], []
    for i, (actor, row, head, field) in enumerate(_POINTS):
        symbol = f"EOBJECT{i}"
        obj = _one(v for v in objects if v["eobjBaseId"] == actor)
        _check(obj["layer"] == "QST_AktKmj103" and obj["instanceId"] == row
               and raw["defines"][symbol]["value"] == listeners[(0, 2, 8, 9)[i]]["id"] == actor)
        trigger = validate_site(ctx, "eobj", actor, row, 958, obj["position"], [head, head+1])
        trigger["eventAction"] = action
        calls = scenes[head+1]["steps"]
        if field:
            _check(calls[1]["method"] == "SystemTalk" and calls[1]["textKey"].endswith("_040"))
            for hook in ("IsAcceptEvent", "IsAnnounce"):
                deny = hooks[hook]["steps"][8+2*i]
                _check(deny["args"] == [False] and deny["condition"].endswith(
                    f"p3 == {symbol} and 1 <= p1:GetQuest{field}(p0:GetQuestId())"))
            trigger.update(searchOnly=True, searchCounter=field)
        else:
            _check(calls[0]["method"] == "ScenarioMessage" and calls[0]["textKey"].endswith("_041"))
        triggers.append(trigger)

    # The XDEF deduplicates bases. Resolve every ENEMY symbol to its own
    # Level instead. ENEMY4 starts the second wave of doubled-size gnats.
    enemies = [v for v in listeners if v["role"] == "enemy"]
    for i, (listener, base) in enumerate(zip(enemies, (16030, 16028, 16028, 16028, 16029, 16029), strict=True)):
        key = f"ENEMY{i}"
        row = raw["defines"][key]["value"]
        record, trigger = records[key], triggers[int(i > 0)]
        model, scale, name_id, name = _BASES[base]
        _check(record["instruction"] == key and listener["layoutInstanceId"] == row and listener["id"] == base
               and math.dist(record["position"], trigger["position"]) < 12)
        site = _enemy(record, todo, base, row, trigger, "", name_id, name)
        _check((site["enemy"]["model"], site["enemy"]["scale"]) == (model, scale))
        site["enemy"]["wave"] = 2 if i >= 4 else 1
        sites.append(site)
    return dict(seq=2, op="kill", block="", triggers=triggers, sites=sites, huntGroupCounter="UI8AH")


def _bind(ctx, route):
    from msq_batch import context, read, unbound_content, validate_stage

    _check([s["block"] for s in route] == ["", "", "kill", ""])
    root = ctx["root"]
    binding = _bindings(root)["70208"]
    table = json.loads(_zone_file(ctx, 958)[0].read_bytes())
    actors = {p[0] for p in _POINTS}
    objects = [v for v in table["eobjs"] if v["eobjBaseId"] in actors]
    lookup = read(root, "work/codex/lookups/05-event-actions.json")
    actions = [v["row"] for v in lookup["declared_parameter_ids"] if v["id"] in (1, 50)]
    pop = _one(review_pops(ctx).values())
    following = context(root, 70209)
    offer, requirements = make_offer(following), following["story"]["requirements"]
    sources = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
    _check(table["territory"] == 958 and _digest([*sources, binding, objects, route, actions,
           pop["pin"], pop["terrain"], offer, requirements]) == _SEAL)
    stage = _survey(ctx, objects, binding["enemies"], actions)
    # Scene 25 precedes the reward and warp in 26. The only quest-layer
    # landing is beside the next issuer, whose prerequisite is this quest.
    zone, row, layer, position, yaw = pop["pin"]
    target = _one(offer["sites"])
    _check(_one(requirements["previousQuests"])["id"] == 70208 and target["territory"] == zone == 958
           and row == 9553332 and layer == "QST_AktKmj103" and math.dist(position, target["position"]) < 4)
    original = _one(route[-1]["sites"])
    site = validate_site(ctx, "npc", original["actor"], original["instance"], zone, original["position"], [25, 26])
    _check(site["clips"] == [25] and site["fade"])
    site.update(rewardScene=26, move=dict(territory=zone, pop=row, position=list(position), yaw=yaw))
    report = dict(route[-1], sites=[site])
    result = [*route[:2], stage, report]
    script = Counter(s["scene"] for s in ctx["raw"]["scenes"])
    validate_stage(ctx["definition"]["steps"][-1], report, script, verified_contact=report)
    _check(not unbound_content(ctx, result))
    return result


def bind(ctx, route):
    """Only enable the entire reviewed survey and handoff together."""
    try:
        if ctx["id"] == 70208:
            return _bind(ctx, route)
    except _ERRORS:
        return None
    return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        if ctx["id"] != 70208 or type(stage["seq"]) is not int or stage["seq"] not in (2, 255):
            return False
        result = bind(ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)])
        return result is not None and _digest(result[2 if stage["seq"] == 2 else -1]) == _digest(stage)
    except _ERRORS:
        return False
