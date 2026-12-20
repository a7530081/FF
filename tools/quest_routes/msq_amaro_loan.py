"""TC 68840. Borrow at the gate, fly to two named cylinders, return at the second."""
import hashlib
import json
import math

import msq_batch as batch
import msq_sites as sites
from msq_area_evidence import _check, _one
from msq_landing import _digest, _terrain
from msq_reviewed_contacts import _ERRORS


# Raw script, Quest sheet, XDEF, dispatch and the original offer-to-report route.
_SOURCE = "afebd14fe4cd331b695294b9ce5793b23bd3bcff405362d83fed1d1625c1d042"
_OFF = "p1:IsMount(MOUNT0) == false"
_ON = f"not ({_OFF})"


def _markers(ctx):
    # The two type-51 Level circles (radius 103) are journal hints only.
    bg, path, kind, table, checksum, cache = _terrain(ctx["root"], 813)
    _check((bg, kind, table, cache) == ("n4f1", "field", "msq-packs", "expansion"))
    file = ctx["root"] / "work/codex/cache/territories/n4f1/scene/markers.json"
    _check(file.resolve(strict=True) == file and 0 < file.stat().st_size <= 32 << 20)
    data = file.read_bytes()
    _check(hashlib.sha256(data).hexdigest() == checksum)
    doc = json.loads(data)
    _check(doc["bg"] == path and 813 in doc["territoryTypes"])
    return doc["markers"]["eventRanges"]


def _guards(ctx, seq, name, lender):
    hooks = ctx["raw"]["hooks"]
    guard = f"== SEQ_{seq} and p4 == {name}"
    skip, allow = [v for v in hooks["IsAcceptEvent"]["steps"] if guard in v.get("condition", "")]
    mode = hooks["GetConditionId"]["steps"][seq - 2]
    denied = hooks["IsQualified"]["steps"][seq - 2]
    _check([v for v in hooks["IsAnnounce"]["steps"] if guard in v.get("condition", "")] == [skip, allow]
           and skip["args"] == [False] and allow["args"] == [True]
           and skip["condition"] == allow["condition"] + " and 1 <= p1:GetQuestUI8AL(p0:GetQuestId())"
           and denied["condition"].endswith(guard + " and " + _OFF)
           and denied["args"] == [False, {"define": "QUALIFICATION_MOUNT"}]
           and mode["condition"] == allow["condition"]
           and mode["args"] == [{"define": "EVENT_STATE_MOUNT_NORMAL"}])
    # Out of the trigger, the lender is an optional contact at this same sequence.
    retry = f"== SEQ_{seq} and not (p4 == {name}) and p3 == {lender}"
    for hook, args in (("IsAcceptEvent", [True]), ("IsAnnounce", [True, True])):
        _check(_one(v for v in hooks[hook]["steps"] if v.get("condition", "").endswith(retry))["args"] == args)


def _leg(ctx, calls, markers, seq):
    # The order-only dispatch assigns scenes 4/11 to background actors. Their
    # BindCharacter and mount branches identify the actual recipients instead.
    first = seq == 2
    scene, key, lender, instance, recipient = ((4, 7943934, "ACTOR1", 7921382, 7921384) if first else
                                              (11, 7943955, "ACTOR5", 7921384, 7791282))
    name, bound = f"EVENTRANGE{seq-2}", f"BIND_ACTOR{seq-2}"
    defines = ctx["raw"]["defines"]
    _guards(ctx, seq, name, lender)
    step = ctx["definition"]["steps"][seq]
    actor, target = _one(step["targetEnpc"]), _one(ctx["definition"]["steps"][seq + 1]["targetEnpc"])
    _check(defines[name]["value"] == key and defines[bound]["value"] == target["levelRow"] == recipient
           and defines[lender]["value"] == actor["enpcBaseId"] and actor["levelRow"] == instance
           and actor["territoryId"] == target["territoryId"] == 813)
    body = calls[scene]
    bind, hint = body[:2]
    _check(bind["method"] == "BindCharacter" and bind["args"] == [{"define": bound}] and bind["id"] == 0
           and hint["method"] == "SystemTalk" and hint["condition"] == _OFF and actor["name"] in hint["text"]
           and all(v["condition"] == _ON for v in body[2:-1])
           and [v["actor"] for v in body if v["method"] == "Talk"] == ["$0"] * (3 if first else 1)
           and [v["method"] for v in body if v["kind"] == "move"] == ([] if first else ["Dismount"]))
    retry = _one(v for v in calls[scene + 1] if v["method"] == "Talk")
    _check(retry["actor"] == "target" and "阿馬羅" in retry["text"] and "回" in retry["text"])
    site = sites.validate_site(ctx, "npc", actor["enpcBaseId"], instance, 813, actor["position"], [scene + 1])
    _check(site["scenes"] == [scene + 1] and not site["fade"] and not site["clips"])

    event = _one(row for row in markers if row["InstanceId"] == key)
    center, transform = event["position"], event["transform"]
    radius, height, zscale = transform["scale"]
    x, y, z = target["position"]
    _check(event["type"] == "EventRange" and event["layer"] == "QST_LucKmb103"
           and event["trigger"]["shape"] == "TriggerBoxShapeCylinder" and event["trigger"]["enabled"] is False
           and transform["rotation"] == [0, 0, 0] and transform["translation"] == center
           and radius == zscale and math.hypot(x - center[0], z - center[2]) < radius and abs(y - center[1]) < height
           and (center, radius, height) == (([-163.4014, 7.447375, -84.8719], 7.284936, 2.206862) if first else
                                            ([-621.7007, 58.40327, -151.4481], 6.215533, 2.449314)))
    arrival = dict(kind="arrival", actor=5000000, instance=key, territory=813, position=center,
                   radius=radius, halfHeight=height, scenes=[scene], clips=[], fade=False)
    return dict(seq=seq, op="arrival", sites=[arrival], block=""), site


def _review(ctx, route):
    _check(type(ctx["id"]) is int and ctx["id"] == 68840 and ctx["root"] == batch.ROOT
           and ctx["lane"] == "shb-1" and type(route) is list)
    docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
    _check(_digest(docs + [route]) == _SOURCE)
    calls, result, reloan = sites._script(ctx), list(route), {}
    borrow = _one(route[1]["sites"])
    _check(ctx["raw"]["defines"]["MOUNT0"]["value"] == 198 and borrow["scenes"] == [2]
           and "阿馬羅會自己回到這裡" in calls[2][8]["text"])
    markers = _markers(ctx)
    for seq in (2, 3):
        result[seq], reloan[seq] = _leg(ctx, calls, markers, seq)
    _check(dict(reloan[2], scenes=[2]) == borrow and not batch.unbound_content(ctx, result))
    return result, dict(mount=198, borrow=borrow, reloan=reloan, dismount=11)


def bind(ctx, route):
    """Project only the two qualified arrivals. A fade alone cannot prove a transfer."""
    try:
        if ctx.get("id") != 68840:
            return None
        return _review(ctx, route)[0]
    except _ERRORS:
        return None


def loan(ctx, route):
    """Verify the entire original or projected route before exposing optional re-loans."""
    try:
        if ctx["id"] != 68840 or type(route) is not list:
            return None
        original = list(route)
        for seq in (2, 3):
            original[seq] = batch.blocked(seq, "qualification-mount")
        result, contract = _review(ctx, original)
        if any(route == candidate and _digest(route) == _digest(candidate) for candidate in (original, result)):
            return contract
    except _ERRORS:
        pass
    return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        seq = stage["seq"]
        if ctx["id"] == 68840 and type(seq) is int and seq in (2, 3):
            original = [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]
            result = bind(ctx, original)
            return result is not None and result[seq] == stage and _digest(result[seq]) == _digest(stage)
    except _ERRORS:
        pass
    return False
