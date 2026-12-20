"""A question with a local cancellation branch, then a separate movie return.

The two successful return signatures differ. A script that cancels on No
can return *no* Lua arguments on Yes. Never read a quest tail as a choice.
"""
import hashlib
import json

from msq_sites import validate_site
from msq_landing import landing

# (quest, seq): gate NPC, instance, prompt, speaker, film, positive result,
# destination (None = return to the same street), digest of both handler bodies.
_PAIRS = {
    (67155, 2): (1000460, 3854439, 4, "DOORMANLOTUS", 821, False, None,
                 "bfc27749972241cbe8b1aa1fa577d4e5bbe6f499860ed54322dcc82b70b2c3f2"),
    (67169, 3): (1011223, 5820725, 12, "TEMPLEKIGHTGATE", 836, False, 418,
                 "2ebd6d2f2e455a758b841929a8b22d62beab51c494162120e7c13b5f7ded1bde"),
    (67769, 1): (1011223, 5820725, 2, "TEMPLEKIGHTGATE", 1144, False, 418,
                 "bf9b1430938921d53414c577006438c05d7feaae96e93d590516e19c1d128f03"),
    (68717, 1): (1026261, 7592853, 14, "HIEN", 1881, True, 744,
                 "983f347c096db284bbd8a418bc12a0c566154a58cc9f917e73b241655b002d50"),
    (68826, 1): (1027549, 7796144, 2, "CHADDEN", 1968, True, 820,
                 "9863c39ae177877310af8c5f681954e5bcd23e3dafce642e2778db4a62446f4e"),
    (70214, 1): (1039649, 9228722, 2, "OFFICIAL04535", 2986, False, 963,
                 "13612824b7aa2b09702aa87d109b135be0a491b59982f35d0a9079d8d6af371a"),
}


def _pair(ctx, stages, i):
    import msq_steps as st

    seq = stages[i]["seq"]
    actor, instance, head, speaker, movie, choice, zone, digest = _PAIRS[ctx["id"], seq]
    raw, dispatch = ctx["raw"], ctx["dispatch"]
    s = ctx["definition"]["steps"][i]
    reason = stages[i]["block"]
    expected = "scene-reply" if choice and head != 2 else "scene-gap" if head == 2 else "scene-unbound"
    st._need(reason == expected and s["seq"] == seq and s["type"] == "talk" and s["kinds"] == ["talk"]
             and not any(s.get(k) for k in ("tradeItems", "eventActionId", "kills", "eventItem", "special",
                         "areaRows", "attunes", "emotes", "questBattleId", "dutyClearCfcId"))
             and not dispatch.get("override") and not dispatch.get("previousBuildDisagreements"), reason)
    st._qualification(ctx, seq)
    target = st._target(ctx, s, "npc")
    group, = (g for g in ctx["story"]["objectives"]["sequences"] if g["seq"] == seq)
    listeners = [a["id"] for a in group["listeners"] if a["role"] != "present"]
    entries = [v for v in dispatch["interactions"] if v["sequence"] == seq]
    owner, = (v for v in entries if v["completesStep"])
    pinned, = (v for v in s["interactions"] if v["completesStep"])
    symbol = owner["actor"]["define"]
    assigned = head + int(reason == "scene-gap")
    st._need(target[:2] == (actor, instance) and listeners == [actor] and entries[0] is owner and
             raw["defines"][symbol]["value"] == owner["actor"]["id"] == pinned["actorId"] == actor
             and owner["headScene"] == pinned["headScene"] == assigned
             and owner["actor"]["condition"] == [0, 0] and owner["trigger"] == pinned["trigger"] == "talk"
             and owner.get("nextSequenceOnComplete", stages[i+1]["seq"]) == stages[i+1]["seq"]
             and not any(e.get("handsOverItems") or e.get("startsQuestBattle")
                         for e in entries + s["interactions"]), reason)
    # The unique positive listener, after the completed-objective guard.
    key = f"p1:GetQuestSequence(p0:GetQuestId()) == SEQ_{seq} and p3 == {symbol}"
    terms = [(" and ".join(filter(None, st._NEGATED.sub("", v.get("condition") or "").split(" and "))), v["args"])
             for v in raw["hooks"]["IsAcceptEvent"]["steps"] if v["method"] == "return"]
    st._need([pair for pair in terms if pair[0] == key or pair[0].startswith(key + " and ")] ==
             [(key+" and 1 <= p1:GetQuestUI8AL(p0:GetQuestId())", [False]), (key, [True])], reason)

    handlers = [v for v in raw["scenes"] if v["scene"] in (head, head+1)]
    question, film = bodies = [v["steps"] for v in handlers]
    st._need([v["handler"] for v in handlers] == [f"OnScene{j:05d}" for j in (head,head+1)]
             and hashlib.sha256(json.dumps(bodies, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest() == digest
             and {a["speakerKey"] for a in question if a["method"] == "Talk"} == {speaker}, reason)
    prompt, = (a for a in question if a["method"] == "YesNo")
    cancel, = (a for a in question if a["method"] == "CancelEventScene")
    flag = f"ret#{prompt['id']}"
    play, = (a for a in film if a["method"] == "PlayCutScene")
    st._need(cancel["condition"] in (flag+" == false", "not ("+flag+" == true)")
             and bool([v for v in question if v["method"] == "return" and v["args"]]) == choice
             and raw["defines"][play["args"][0]["define"]]["value"] == movie
             and play["cutsceneIds"] == [movie] and play["cutsceneFiles"] == [f"data/story/cutscenes/{movie}.json"]
             and film[-1]["method"] == "return" and not film[-1]["args"], reason)
    # No other step may own either scene. In the Hien case the auto-alignment
    # gave the movie to the next *present-only* actor without a speaker join.
    owners = [e for e in dispatch["interactions"] if any(a["scene"] in (head, head+1) for a in e["scenes"])]
    st._need(owners[0] is owner and (len(owners) == 1 or (
        ctx["id"] == 68717 and len(owners) == 2 and entries[1] is owners[1] and
        owners[1]["actor"]["id"] == 1026803 and owners[1]["headScene"] == 15 and
        owners[1]["confidence"] == "order-dp" and not owners[1]["basis"] and not owners[1]["completesStep"]
        and s["interactions"][1]["pinned"] is False)), reason)
    site = validate_site(ctx, "npc", *target, [head, head+1])
    st._need(site["clips"] == [head+1] and site["scenes"] == [head,head+1], reason)
    site["prompt"] = "flag" if choice else "normal"
    if zone:
        nxt, = stages[i+1]["sites"]
        dest = nxt["position"] if nxt["territory"] == zone else None
        site["move"] = landing(ctx, zone, target=dest)
    return dict(seq=seq, op="talk", sites=[site], block="")


def resolve(ctx, stages, i):
    if (ctx["id"], stages[i]["seq"]) not in _PAIRS:
        return None
    try:
        return _pair(ctx, stages, i)
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError, OverflowError):
        return None
