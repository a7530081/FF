"""Reconstruct the opt-in trial overlay. No server, client or save access.

A stage-to-scene join in this file is a review hypothesis. An NPC listener and
a cutscene call prove different things. Neither establishes a live dispatch.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DATA = ROOT / "data"
LANE = "e28-xdef-shb-4"
MANIFEST = HERE.parent / "expansion-quest" / "plans.json"
OUTPUT = HERE / "clips.json"
OVERLAY_SHA = "c644cc1c8cb3503f550fe174daab74201701d0d27b6abb55d5834f3a2814a404"


class Stage(NamedTuple):
    seq: int
    npc: int
    instance: int
    zone: int
    actor: str
    slot: int
    original: int
    trial: tuple[int, ...]


ROUTES = {
    69546: (
        Stage(1, 1035364, 8538283, 128, "ACTOR2", 1, 3, (3, 4)),
        Stage(255, 1035366, 8538286, 128, "ACTOR6", 5, 9, (8, 9)),
    ),
    69550: (
        Stage(1, 1002694, 4087076, 198, "ACTOR3", 2, 4, (4, 5)),
        Stage(255, 1002694, 4087076, 198, "ACTOR3", 8, 11, (11,)),
    ),
}
CALLS = {69546: {4: 2430, 9: 2431}, 69550: {5: 2436}}
SEALS = {
    69546: ("581174fc9b85456aaacab241979f95a8f78e2b637432f0b070729616a6f5d21d",
            "95617c0c38ac5a73f3cc27e975f5591607fcd096bebe22337cccbb0f7a7b4289"),
    69550: ("3f420c514a8976fb49a5b9e777ab6fff9d4ebfb5b473affce566c50eb237d8f7",
            "3f28f7c7aa69499875e6f7985814384c13b45e91a387e657817fd0e8e399be65"),
}


def require(value, detail):
    if not value:
        raise ValueError(detail)


def one(rows):
    row, = rows
    return row


def text(path):
    return path.read_bytes().decode("utf-8-sig").replace("\r\n", "\n")


def digest(*parts):
    return hashlib.sha256("\0".join(parts).encode("utf-8")).hexdigest()


def read_quest(q):
    directory = DATA / "original-client/quests" / LANE
    source = [text(folder / f"{q}.json") for folder in (
        directory, directory / "scenes", DATA / "story/msq/quests", DATA / "story/scenes")]
    seals = digest(*source[:3]), digest(source[3])
    require(seals == SEALS[q], f"Unreviewed quest or scene source for {q}")
    plan = one(p for p in json.loads(text(MANIFEST))["quests"] if p["questId"] == q)
    secondary = json.loads(text(DATA / "story/msq/scene-map.json"))["quests"][str(q)]
    tables = {z: json.loads(text(DATA / f"original-client/npcs/{z}.json"))["npcs"]
              for z in ((128,) if q == 69546 else (135, 198, 129))}
    return (*map(json.loads, source), plan, secondary, tables)


def site(tables, zone, npc, instance, q, role):
    row = one(t for t in tables[zone] if t["instanceId"] == instance)
    handler = one(h for h in row["handlers"] if h.get("questId") == q)
    require((row["enpcBaseId"], row["levelRow"]["row"], row["levelRow"]["territory"]) ==
            (npc, instance, zone), f"{q} placement {instance}")
    require((handler["handlerId"], handler["kind"], handler["level"], handler["role"]) ==
            (q, "Quest", 80, role), f"{q} NPC handler {npc}")
    return row


def methods(steps):
    return [call["method"] for call in steps]


def speakers(steps):
    return {a["speakerKey"] for a in steps if a["method"] == "Talk" and a["actor"] == "target"}


def check_clip_calls(q, x, book, native, script):
    calls = [(n, op) for n, steps in script.items() for op in steps if op["method"] == "PlayCutScene"]
    require([(n, op["cutsceneIds"]) for n, op in calls] == [(n, [i]) for n, i in CALLS[q].items()],
            f"{q} clip count, scene or order")
    for n, op in calls:
        name = one(op["args"])["define"]
        cid = CALLS[q][n]
        require(op.get("condition") is None and native["defines"][name]["value"] == cid,
                f"{q} conditional or mismatched clip {n}")
        for record in (x, book):
            row = one(c for c in record["cutscenes"] if c["instruction"] == name)
            require(row["cutsceneId"] == cid, f"{q} unbound clip {cid}")
        order = methods(script[n])
        require(order.index("BeginCutScene") < order.index("PlayCutScene") < order.index("EndCutScene"),
                f"{q} clip boundaries {n}")
    final = ROUTES[q][1].original
    reward = one(a for a in script[final] if a["method"] == "QuestReward")
    complete = one(a for a in script[final] if a["method"] == "QuestCompleted")
    require(complete["condition"] == f"ret#{reward['id']}", f"{q} reward confirmation")
    for stage in ROUTES[q]:
        for n in stage.trial:
            returns = [a["args"] for a in script[n] if a["method"] == "return"]
            expected = [[{"result": reward["id"]}, {"expr": f"ret#{reward['id']}[1]"}], []] if n == final else [[]]
            require(returns == expected and not {"Menu", "YesNo"}.intersection(methods(script[n])),
                    f"{q} unexpected prompt or return in {n}")


def check_context(q, native, mapped, script, tables):
    # Avoid importing unrelated prompts or optional speech into a progression route.
    interactions = mapped["interactions"]
    questions = [(n, a) for n, steps in script.items() for a in steps if a["method"] in ("Menu", "YesNo")]
    if q == 69546:
        require([(n, a["method"]) for n, a in questions] == [(1, "Menu")], "69546 offer menu")
        require(speakers(script[3]) == {"ALISAIE"} and speakers(script[8]) == {"ALPHINAUD"},
                "69546 dialogue speakers")
        require(methods(script[4]) == ["BeginCutScene", "PlayCutScene", "EndCutScene", "Skip", "return"],
                "69546 standalone clip")
        require(methods(script[9]).index("EndCutScene") < methods(script[9]).index("QuestReward"),
                "69546 reward precedes clip end")
        bound = one(a for a in script[8] if a["method"] == "BindCharacter")
        require(native["defines"][one(bound["args"])["define"]]["value"] == 8538287,
                "69546 report companion")
        site(tables, 128, 1035367, 8538287, q, "involved")
        return
    require(speakers(script[4]) == speakers(script[11]) == {"MERLWYB"}, "69550 dialogue speakers")
    require(methods(script[5]) == ["BeginCutScene", "PlayCutScene", "DisableSceneSkip",
                                    "PlayBGM", "EnableSceneSkip", "Wait", "EndCutScene", "return"],
            "69550 standalone clip")
    require(speakers(script[3]) == {"GRAHATIA"}, "69550 offer companion")
    site(tables, 135, 1035393, 8537334, q, "involved")
    site(tables, 129, 1001029, 4054953, q, "involved")
    require([(n, a["method"]) for n, a in questions] == [(10, "YesNo"), (16, "YesNo")], "69550 travel choices")
    for n, actor, slot in ((3, 1035393, 1), (10, 1001029, 7), (16, 1001029, 13)):
        other = one(i for i in interactions if i["headScene"] == n)
        require((other["actor"]["id"], other["actor"]["listenerRow"], other["completesStep"]) ==
                (actor, slot, False), f"69550 unrelated scene {n}")
    for n, prompt in questions:
        require(speakers(script[n]) == {"ZANTHAEL"} and prompt["textKey"].endswith("_SYSTEM_100_010"),
                f"69550 prompt owner {n}")
        fade = one(a for a in script[n] if a["method"] == "FadeOut")
        require(fade["condition"] == f"ret#{prompt['id']} == true", f"69550 conditional fade {n}")


def check_stage(q, stage, x, mapped, book, native, plan, tables):
    seq, npc, instance, zone, actor, slot, original, trial = stage
    step = one(s for s in x["steps"] if s["seq"] == seq)
    site_row = one(step["targetEnpc"])
    op = "talk" if seq == 1 else "complete"
    role = "involved" if q == 69546 and seq == 1 else "target"
    current = one(s for s in plan["steps"] if s["seq"] == seq)
    position = site_row["position"]
    require((site_row["enpcBaseId"], site_row["levelRow"], site_row["territoryId"]) ==
            (npc, instance, zone), f"{q} XDEF location {seq}")
    require((current["op"], current["npc"], current["instance"], current["territory"], current["position"],
             current["scenes"], current["cutscenes"]) ==
            (op, npc, instance, zone, position, [original], [original] if original in CALLS[q] else []),
            f"{q} active route changed at {seq}")
    require(current["playPlan"] == [dict(scene=original, playAfter=None, when=None)], f"{q} active scene gate {seq}")
    row = site(tables, zone, npc, instance, q, role)
    require(math.dist(row["position"], position) < .02, f"{q} position drift")
    objective = one(t for t in book["objectives"]["todos"] if t["completesSeq"] == seq)
    level = one(objective["levelDetails"])
    require((level["object"], level["levelId"], level["territoryId"], level["position"]) ==
            (npc, instance, zone, position), f"{q} objective placement {seq}")
    listeners = [(s["seq"], a) for s in book["objectives"]["sequences"] for a in s["listeners"]]
    t, listener = listeners[slot]
    require((t, listener["id"], listener["role"], listener["todoIndex"]) ==
            (seq, npc, "target", objective["index"]), f"{q} actor listener {slot}")
    action = one(a for a in step["interactions"] if a["completesStep"])
    assigned = one(i for i in mapped["interactions"] if i["sequence"] == seq and i["completesStep"])
    require((assigned["actor"]["id"], assigned["actor"]["define"], assigned["actor"]["listenerRow"],
             assigned["headScene"], assigned["playPlan"]) == (npc, actor, slot, original, current["playPlan"]),
            f"{q} dispatch mapping {seq}")
    require(action["actorId"] == native["defines"][actor]["value"] == npc and action["scenes"] == [original]
            and action["playPlan"] == current["playPlan"] and not action["isAcceptPin"], f"{q} inconsistent XDEF join")
    gate = "SEQ_1" if seq == 1 else "SEQ_FINISH"
    require(any(a["args"] == [True] and a.get("condition", "").endswith(f" == {gate} and p3 == {actor}")
                for a in native["hooks"]["IsAcceptEvent"]["steps"]), f"{q} stage gate {seq}")
    selected = [n for n in trial if n in CALLS[q]]
    return dict(seq=seq, op=op, npc=npc, instance=instance, territory=zone, position=position,
                scenes=list(trial), playPlan=[dict(scene=n, playAfter=trial[i-1] if i else None, when=None)
                                              for i, n in enumerate(trial)],
                cutscenes=selected, clipIds=[CALLS[q][n] for n in selected])


def build(q, x, mapped, book, native, plan, secondary, tables):
    require(q == x["questId"] == mapped["questId"] == book["id"] == native["questId"] == plan["questId"],
            "Quest ID mismatch")
    require(plan["lane"] == LANE and x["nativeId"] == mapped["nativeId"] == book["nativeId"] == native["nativeId"],
            f"{q} source ID mismatch")
    require([s["seq"] for s in plan["steps"]] == [0,1,255] and plan["steps"][0]["scenes"] == [0,1],
            f"{q} offer or route changed")
    missing = [(4,"cutscene"),(8,"talk")] if q == 69546 else [(5,"cutscene")]
    require([(s["scene"],s["role"]) for s in mapped["unusedScenes"]] == missing
            and x["sceneDispatch"]["unusedScenes"] == mapped["unusedScenes"], f"{q} unused scene list")
    require(not secondary["noUnassignedContent"] and all(n in secondary["unassignedScenes"] for n,_ in missing),
            f"{q} alternative scene index changed")
    require(mapped["sapphireReferenceChain"] is None and x["sceneDispatch"]["isAcceptPins"] == 0,
            f"{q} re-review new dispatch evidence")
    script = {s["scene"]: s["steps"] for s in native["scenes"]}
    require(len(script) == len(native["scenes"]), f"{q} duplicate scene")
    check_clip_calls(q, x, book, native, script)
    check_context(q, native, mapped, script, tables)
    steps = [check_stage(q, stage, x, mapped, book, native, plan, tables) for stage in ROUTES[q]]
    return dict(questId=q, lane=LANE, sourceSha256=SEALS[q][0], storySceneSha256=SEALS[q][1], steps=steps)


def render():
    model = dict(schema=1, quests=[build(q, *read_quest(q)) for q in ROUTES])
    output = json.dumps(model, indent=2, ensure_ascii=False) + "\n"
    require(digest(output) == OVERLAY_SHA, "Candidate differs from the reviewed overlay")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild", action="store_true", help="rewrite only this directory's clips.json")
    options = parser.parse_args()
    candidate = render()
    if options.rebuild:
        require(not OUTPUT.is_symlink(), "Refusing a linked output")
        OUTPUT.write_bytes(candidate.encode("utf-8"))
    require(text(OUTPUT) == candidate, "clips.json differs from verified sources")
    print("2 trials, 4 stages, 7 scene returns and 3 clip calls verified offline")
    print("Dispatch order and live skip/cancel behaviour remain OPEN")
    print(OVERLAY_SHA)


if __name__ == "__main__":
    main()
