"""Reviewed counted conversations in the TC quest compiler.

Only the primary conversation earns credit. Match repeated dialogue to
FINISH listeners and prove the post-reward movie independently, before
changing the provisional order assigned by the dispatch table.
"""
import json
from typing import NamedTuple

from msq_area_evidence import _check, _one
from msq_landing import _digest
from msq_multi import _counter, _npc_location
import msq_sites as sites


class Interview(NamedTuple):
    actor: int
    first: int
    speaker: str
    later: int | None
    flag: str = ""
    layer: str = ""


# TC inputs in order: script, Quest projection, XDEF, dispatch. Surface
# changes to the reviewed correlations rather than silently reassigning them.
_PROOFS = {
    68035: ("94cfdca1cd136f273ffd02ec986e2e80fde7fc75a2250ac189c421efb497362d", "sb-2", "UI8AL", (
        Interview(1020063, 20, "YUGIRI", 33),
        Interview(1020064, 22, "GOSETSU", 34),
        Interview(1020065, 24, "LYSE", 35),
        Interview(1020066, 26, "ALISAIE", 36))),
    68059: ("427889d28897e008a09f6d207fc6a6ae3b369a6015ac4fdea61549bc3facb3f7", "sb-3", "UI8AH", (
        Interview(1020523, 10, "YUGIRI", 26, "UI8BL", "QST_StmBda501"),
        Interview(1020521, 12, "LYSE", None, "UI8AL", "QST_StmBda501"),
        Interview(1020240, 13, "GOSETSU", 25, "UI8BH"))),
}


def _guards(ctx, step, todo, counter, group):
    """Confirm the exact per-NPC announcement and event conditions."""
    raw, story = ctx["raw"], ctx["story"]
    names = [e["actorDefine"] for e in ctx["dispatch"]["e28"]["crossCheck"]["listenerOrder"]
             if e["sequence"] == step["seq"]]
    listeners = _one(s["listeners"] for s in story["objectives"]["sequences"] if s["seq"] == 2)
    _check(len(names) == len(set(names)) == len(listeners)
           and len(group) == len(todo["targets"]) == todo["qty"]
           and [a["id"] for a in listeners if a["role"] == "target"] == [x.actor for x in group])
    getter = "p1:GetQuestSequence(p0:GetQuestId()) == SEQ_"
    prefix = [f"not ({getter}0)", f"not ({getter}1)", getter + "2"]
    accept, announce = [], []
    for i, (name, listener) in enumerate(zip(names, listeners, strict=True)):
        define = raw["defines"][name]
        _check(define["value"] == listener["id"] and define["kind"] == listener["kind"] == "ENpcResident")
        test = " and ".join([*prefix, f"p3 == {name}"])
        prefix.append(f"not (p3 == {name})")
        if i < len(group):
            peer = group[i]
            _check(listener["id"] == peer.actor and listener["todoIndex"] == todo["index"]
                   and listener["uint8A"] == 1 and all(listener[k] == todo["targets"][i][k]
                                                         for k in ("kind", "role", "name", "id")))
            field, limit = (peer.flag, 1) if peer.flag else (counter, len(group))
            reached = f"{test} and {limit} <= p1:GetQuest{field}(p0:GetQuestId())"
            announce.extend([(reached, False), (test, True)])
            if peer.later is None:
                accept.append((reached, False))
        else:
            _check(listener["role"] == "present" and listener["todoIndex"] == 255)
            announce.append((test, False))
        accept.append((test, True))
    for hook, expected in (("IsAcceptEvent", accept), ("IsAnnounce", announce)):
        rows = [v for v in raw["hooks"][hook]["steps"] if getter + "2 and " in v.get("condition", "")]
        _check(all(v["method"] == "return" and type(_one(v["args"])) is bool for v in rows)
               and [(v["condition"], v["args"][0]) for v in rows] == expected)


def _contacts(ctx, step, group, handlers):
    from msq_steps import _hw_speaks, _qualification, _script

    _qualification(ctx, 2)
    story, raw = ctx["story"], ctx["raw"]
    todo = _one(t for t in story["objectives"]["todos"] if t["completesSeq"] == 2)
    counter = _counter(ctx, step, todo)
    _check(step["type"] == "talk" and not step["areaRows"] and not step["targetEobj"]
           and not step["alsoTypes"] and not step["kills"] and not story["itemsUsed"]
           and counter == _PROOFS[ctx["id"]][2])
    _guards(ctx, step, todo, counter, group)
    table = json.loads(sites._zone_file(ctx, 614)[0].read_bytes())
    _check(table["territory"] == 614)
    result = []
    for peer, target, point in zip(group, step["targetEnpc"], todo["levelDetails"], strict=True):
        actor, n = peer.actor, peer.first
        row = _one(v for v in table["npcs"] if v["enpcBaseId"] == actor)
        layer = peer.layer or "QST_" + story["nativeId"].split("_")[0]
        _check(point["territoryId"] == 614 and point["levelType"] == 8
               and target["enpcBaseId"] == point["object"] == actor and row["instanceId"] == point["levelId"])
        _npc_location(ctx, target, row, 614, layer)
        scene = _one(v for v in raw["scenes"] if v["scene"] == n)
        _script(ctx, [n])
        _check(_hw_speaks(raw, scene, target["name"]) and not any(t.get("condition") for t in handlers[n])
               and {t["speakerKey"] for t in handlers[n] if t["method"] == "Talk" and t["actor"] == "target"}
               == {peer.speaker})
        later = [x for x in ctx["dispatch"]["interactions"] if x["sequence"] == 255 and x["actor"]["id"] == actor]
        if peer.later is None:
            # Lyse leaves after the first interview. The script disables her
            # event on UI8AL == 1 and has no matching FINISH listener.
            _check(ctx["id"] == 68059 and actor == 1020521 and not later and
                   [v["method"] for v in handlers[n][-5:]] ==
                   ["WalkOut", "Wait", "Transparency", "WaitForTransparency", "return"])
        else:
            witness = _one(later)
            _check(witness["headScene"] == peer.later and witness["basis"] == ["join:speaker-name"]
                   and not witness["completesStep"] and handlers[n+1] == handlers[peer.later]
                   and [v["speakerKey"] for v in handlers[n+1] if v["method"] == "Talk"] == [peer.speaker])
        site = sites.validate_site(ctx, "npc", actor, point["levelId"], 614, point["position"], [n])
        _check(site["scenes"] == [n] and not site["clips"] and not site["fade"])
        if peer.flag:
            site["flag"] = peer.flag
        result.append(site)
    return dict(seq=2, op="talk", sites=result, block="", counter=counter)


def _report(ctx, step, handlers):
    """An inferred extra listener got the reward movie. Verify its actual
    ambient handler, then let the standard report validator bind the movie.
    """
    dispatch = ctx["dispatch"]
    cross = dispatch["e28"]["crossCheck"]
    reward, actor, repeats, movies = (
        (31, 1023081, [(29, 37), (30, 38)], [1433, 1434]) if ctx["id"] == 68035 else
        (22, 1019288, [(18, 28), (19, 29), (20, 30), (21, 31)], [1451]))
    film = reward + 1
    owner = _one(e for e in dispatch["interactions"] if any(v["scene"] == film for v in e["scenes"]))
    binding = _one(v for v in step["interactions"] if v["actorId"] == actor)
    _check(cross["readable"] and not cross.get("conflicts") and not dispatch.get("override")
           and not dispatch.get("previousBuildDisagreements") and cross["violations"] ==
           [dict(scene=film, sequence=2, actorDefine=owner["actor"]["define"], confidence="order-dp")])
    _check(owner["actor"]["id"] == actor and owner["sequence"] == 2
           and owner["confidence"] == binding["confidence"] == "order-dp"
           and owner["headScene"] == binding["headScene"] == film and binding["scenes"] == [film]
           and not binding["pinned"] and not binding["completesStep"] and not owner["completesStep"]
           and all(handlers[first] == handlers[later] for first, later in repeats)
           and [v["cutsceneIds"][0] for v in handlers[film] if v["method"] == "PlayCutScene"] == movies)
    if ctx["id"] == 68035:
        _check(all(handlers[n] == [dict(kind="return", method="return", args=[], i=0)] for n in (29, 30))
               and ctx["raw"]["defines"]["BIND_ACTOR_0"]["value"] == ctx["story"]["target"]["placement"]["levelId"])
    else:
        _check(_one(e["headScene"] for e in dispatch["interactions"]
                    if e["actor"]["id"] == actor and e["sequence"] == 255) == 31
               and _one(v for v in handlers[22] if v["method"] == "CancelEventScene")["condition"] == "not (ret#8 == 1)")
    projected = dict(dispatch, interactions=[v for v in dispatch["interactions"] if v is not owner])
    report = sites.make_report(dict(ctx, dispatch=projected))
    bound = _one(report["sites"])
    _check(report["op"] == "complete" and bound["scenes"] == [reward, film] and bound["clips"] == [film])
    return report


def _bind(ctx, stages):
    import msq_batch as batch
    from msq_steps import make_steps

    digest, lane, _, group = _PROOFS[ctx["id"]]
    _check(ctx["lane"] == lane and ctx["root"] == batch.ROOT and ctx["id"] == ctx["story"]["id"]
           and _digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")]) == digest
           and stages == [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]
           and [v["block"] for v in stages] == ["", "", "objective-quantity", "site-report-clip-owner"])
    step = ctx["definition"]["steps"][2]
    handlers = sites._script(ctx)
    result = list(stages)
    result[2] = _contacts(ctx, step, group, handlers)
    result[3] = _report(ctx, step, handlers)
    if ctx["id"] == 68059:
        # The conversation with Alphinaud immediately precedes scene 6.
        # POPRANGE0 is a location declaration without a move call; do not
        # use it to invent a warp at either of the two movies.
        before = _one(stages[1]["sites"])
        _check(before["actor"] == 1020519 and before["scenes"] == [5]
               and dict(scene=6, role="cutscene") in ctx["dispatch"]["unusedScenes"]
               and [v["cutsceneIds"] for v in handlers[6] if v["method"] == "PlayCutScene"] == [[1450]]
               and all(not v.get("condition") and v["method"] in sites._CINEMATIC for v in handlers[6]))
        talk = sites.validate_site(ctx, "npc", before["actor"], before["instance"], 614, before["position"], [5, 6])
        _check(talk["clips"] == [6])
        result[1] = dict(stages[1], sites=[talk])
    _check(not batch.unbound_content(ctx, result))
    return result


def _injured(ctx, stages):
    """The three repeat handlers precede the gate guard's line. The order
    projection shifted those by one and associated the guard with a patient.
    Compare all repeats and the event hooks, not that provisional assignment.
    """
    import msq_batch as batch
    from msq_hw_entry import _interaction
    from msq_multi import _branches, _dialogue, _sites
    from msq_steps import _objective_listeners, _qualification, _target, _verify_hook, make_steps

    raw, story, definition = ctx["raw"], ctx["story"], ctx["definition"]
    _check(ctx["root"] == batch.ROOT and ctx["lane"] == "dt-1" and story["id"] == 70428
           and _digest([raw, story, definition, ctx["dispatch"]]) ==
           "c7d480bc4abe5a444891a7fbc46c4492d1797931a8c2b93869afd4fe2414dddb"
           and stages == [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]
           and [s["block"] for s in stages] == ["", "objective-quantity", "wait-at-location", "", ""])
    cross = ctx["dispatch"]["e28"]["crossCheck"]
    _check(cross["readable"] and cross["orderConsistent"] and not cross["violations"] and not cross["conflicts"])
    handlers = sites._script(ctx)
    step, wait = definition["steps"][1:3]
    _qualification(ctx, 1)
    _qualification(ctx, 2)
    todo = _one(t for t in story["objectives"]["todos"] if t["completesSeq"] == 1)
    counter = _counter(ctx, step, todo)
    names = [r["actorDefine"] for r in cross["listenerOrder"] if r["sequence"] == 1]
    _check(counter == "UI8AL" and todo["qty"] == 3 and _branches(raw, 1, names, 3, counter) == 0
           and [t["id"] for t in todo["targets"]] == [1046872, 1046873, 1046874]
           == [raw["defines"][k]["value"] for k in names[:3]])
    for n, later, speaker in ((9, 33, "YORGERWOR"), (11, 34, "ZURFERLAR"), (13, 35, "ZERBORLOR")):
        first = _dialogue(ctx, n)
        repeat = _dialogue(ctx, n + 1)
        _check(first[0] == repeat[0] == speaker and len(first[1]) == 2 and len(repeat[1]) == 1
               and handlers[n+1] == handlers[later])
    _check(all(handlers[n] == handlers[n+10] for n in range(15, 23))
           and handlers[23] == [dict(kind="return", method="return", args=[], i=0)])
    result = list(stages)
    result[1] = dict(seq=1, op="talk", counter=counter, sites=_sites(ctx, step, todo, [9, 11, 13]), block="")

    # EObjName 2013644 in the text macro has the same display name but
    # belongs to 70408. The sole level, listener and EOBJECT0 pick 2013636.
    actor, instance, zone, point = _target(ctx, wait, "eobj")
    _check((actor, instance, zone) == (2013636, 10284581, 1187)
           and _one(_one(wait["todos"])["textMacros"])["id"] == 2013644
           and _one(story["scriptEventObjects"])["id"] == actor
           and raw["defines"]["EOBJECT0"]["value"] == actor and raw["defines"]["EVENTACTION0"]["value"] == 12
           and [(v["instruction"], v["value"]) for v in story["questParams"]
                if v["instruction"].startswith(("EOBJECT", "EVENTACTION"))] == [("EOBJECT0", actor), ("EVENTACTION0", 12)])
    binding = _interaction(ctx, 2, actor, 24, "interact-eobj")
    listeners = _objective_listeners(ctx, 2, binding)
    names = [r["actorDefine"] for r in cross["listenerOrder"] if r["sequence"] == 2]
    _check([raw["defines"][k]["value"] for k in names] == [v["id"] for v in listeners]
           and names[0] == "EOBJECT0" and names[-3:] == ["ACTOR8", "ACTOR9", "ACTOR10"])
    _verify_hook(raw, 2, names)
    _check(sites._returns(handlers, 24) == [([], None)] and not any(v.get("condition") for v in handlers[24])
           and not any(v["method"] in ("LoadMovePosition", "ContinueEventBGMUntilWarp")
                       or "POPRANGE0" in str(v["args"]) for calls in handlers.values() for v in calls)
           and [v["cutsceneIds"] for v in handlers[37] if v["method"] == "PlayCutScene"] == [[3302]])
    site = sites.validate_site(ctx, "eobj", actor, instance, zone, point, [24])
    _check(site["scenes"] == [24] and site["fade"] and not site["clips"])
    result[2] = dict(seq=2, op="wait", sites=[dict(site, eventAction=12)], block="")
    _check(not batch.unbound_content(ctx, result))
    return result


def bind(ctx, stages):
    if not isinstance(ctx, dict) or type(ctx.get("id")) is not int:
        return None
    try:
        if ctx["id"] == 70428:
            return _injured(ctx, stages)
        return _bind(ctx, stages) if ctx["id"] in _PROOFS else None
    except (ValueError, TypeError, KeyError, AttributeError, IndexError, OSError, OverflowError):
        return None
