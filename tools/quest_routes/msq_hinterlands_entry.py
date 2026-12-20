"""67191. Both listeners are zone entries, not clicks on the departure hints.

The TC Level 5923499 (scene 4 player position, type 5) and 5923497
(quest arrival, type 40) coincide in 399. Scene 4 asks how to cross the
river, matching journal SEQ_02. The only other film precedes Slowfix.
https://www.thonky.com/final-fantasy-xiv/quests/a-great-new-nation
corroborates the two zone changes and optional roadside conversations.
"""
import math

from msq_area_evidence import _check, _one
from msq_landing import _digest, review_pops
from msq_sites import _check_clip, _script, make_offer, make_report


_ERRORS = (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError, OverflowError)
_SEAL = "24e2fdc0fbcf1e2e01336ade3291a847cb21b897cda9405a30c2304ee5ae117e"
# Source zone, map hint, exit, destination, ordinary landing, quest landing, handlers, movie.
_EDGES = (
    (398, 5917835, 5865546, 399, 5865590, 5923497, (3, 4), 880),
    (399, 5862605, 5865600, 478, 5865666, 5863783, (5,), 881),
)


def _evidence(ctx, route):
    from msq_batch import context, read

    root = ctx["root"]
    pops = review_pops(ctx)
    _check(set(pops) == {5923497, 5863783})
    maps = read(root, "data/original-client/e27-xter-hw/territories.json")["territories"]
    links = []
    for source, _, gate, dest, _, pop, *_ in _EDGES:
        origin = _one(t for t in maps if t["territory"] == source)
        region = _one(t for t in maps if t["territory"] == dest)
        exit_row = _one(v for v in origin["exits"]["items"] if v["exitInstanceId"] == gate)
        landing = _one(v for v in region["popPoints"]["markerPopRanges"] if v["instanceId"] == pop)
        player = (_one(v for v in region["popPoints"]["levelRows"] if v["levelRow"] == 5923499)
                  if dest == 399 else None)
        links.append((exit_row, landing, pops[pop]["pin"], pops[pop]["terrain"], player))
    following = context(root, 67192)
    next_offer = _one(make_offer(following)["sites"])
    prior = following["story"]["requirements"]["previousQuests"]
    docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
    return _digest([*docs, route, links, next_offer, prior]), links, next_offer, prior

def _entry(ctx, seq, link, calls):
    from msq_steps import _qualification

    _qualification(ctx, seq)
    raw, story = ctx["raw"], ctx["story"]
    source, hint, gate, dest, ordinary, pop, scenes, film = _EDGES[seq-1]
    step = ctx["definition"]["steps"][seq]
    todo = _one(t for t in story["objectives"]["todos"] if t["completesSeq"] == seq)
    listeners = _one(v["listeners"] for v in story["objectives"]["sequences"] if v["seq"] == seq)
    listener = _one(v for v in listeners if v["role"] != "present")
    area = _one(step["areaRows"])
    _check(step["type"] == "enter-area" and area["levelType"] == 51 and area["territoryId"] == source
           and area["levelRow"] == _one(todo["levels"]) == hint and not todo["standingBy"]
           and listener["id"] == _one(todo["targets"])["id"] == _one(step["special"])["id"] == 5020000
           and listener["uint8A"] == 15 and listener["todoIndex"] == todo["index"] == seq-1)
    guard = f"== SEQ_{seq} and p3 == BASE_ID_TERRITORY_TYPE"
    for hook in ("IsAcceptEvent", "IsAnnounce"):
        branch = _one(v for v in raw["hooks"][hook]["steps"] if v.get("condition", "").endswith(guard))
        _check(branch["method"] == "return" and branch["args"] == [True])

    exit_row, landing, pin, terrain, player = link
    zone, row, layer, position, _ = pin
    _check(exit_row["paired"] and exit_row["exitInstanceId"] == gate and exit_row["destInstanceId"] == ordinary
           and exit_row["destTerritory"] == zone == raw["defines"][f"TERRITORYTYPE{seq-1}"]["value"] == dest
           and landing["instanceId"] == row == raw["defines"][f"POPRANGE{seq-1}"]["value"] == pop
           and landing["layer"] == layer == "QST_HeaVna606" and math.dist(position, landing["position"]) < .001
           and terrain[0] == ("d2f2" if seq == 1 else "d2t1"))
    clip = _one(v for v in calls[scenes[0]] if v["method"] == "PlayCutScene")
    _check_clip(ctx, scenes[0], clip)
    _check(clip["cutsceneIds"] == [film] and all(calls[n][-1]["method"] == "return" for n in scenes))
    if seq == 1:
        pos = _one(v for v in calls[4] if v["method"] == "Position")
        _check(pos["args"] == [dict(define="LOC_POS_ACTOR0")]
               and raw["defines"]["LOC_POS_ACTOR0"]["value"] == player["levelRow"] == 5923499
               and player["position"] == list(position) and any(v["method"] == "FadeOut" for v in calls[4]))
    site = dict(kind="arrival", actor=5020000, instance=row, territory=zone, position=list(position),
                scenes=list(scenes), clips=[scenes[0]], fade=seq == 1)
    return dict(seq=seq, op="arrival", block="", sites=[site])


def bind(ctx, route):
    from msq_batch import movie_scenes, unbound_content

    try:
        if ctx["id"] != 67191:
            return None
        seal, links, following, prior = _evidence(ctx, route)
        calls, content = _script(ctx), ctx["story"]["content"]
        _check(seal == _SEAL and not content["questBattles"] and not content["instanceContent"]
               and not any(k.startswith("EVENTRANGE") for k in ctx["raw"]["defines"]))
        start, end = _one(route[0]["sites"]), _one(route[-1]["sites"])
        _check(start["territory"] == 398 and _one(prior)["id"] == 67191
               and (end["actor"], end["instance"], end["territory"], end["scenes"]) == (1012097, 5864082, 478, [8])
               and all(following[k] == end[k] for k in ("actor", "instance", "territory", "position"))
               and [n for n, ops in calls.items() for op in ops if op["method"] == "QuestReward"] == [8])
        result = list(route)
        for seq, link in enumerate(links, 1):
            result[seq] = _entry(ctx, seq, link, calls)
        _check(movie_scenes(ctx) == {3, 5} and not unbound_content(ctx, result) and not any(s["block"] for s in result))
        return result
    except _ERRORS:
        return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        seq = stage["seq"]
        if ctx["id"] != 67191 or type(seq) is not int or seq not in (1, 2):
            return False
        result = bind(ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)])
        return result is not None and result[seq] == stage and _digest(stage) == _digest(result[seq])
    except _ERRORS:
        return False
