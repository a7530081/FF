"""Map each main-scenario quest's accept, step interactions and turn-in to client scene numbers (OnSceneNNNNN).

Inputs (local, derived from the installed TC data): data/story/scenes/<questId>.json (decoded client quest scripts,
docs/quest-scenes.md) and data/story/msq/quests/<questId>.json (ToDo listeners, the same source the server step runtime
compiles). Output: data/story/msq/scene-map.json, read by the server (StoryBook) and exposed in state.quests.

The client scripts do not say which scene the server plays when; that dispatch is server logic that is not available
locally. Rules, strongest first; every entry records the rule that produced it:

  accept   "structure": the scene that calls QuestOffer, then the scene that calls QuestAccepted when it is another one.
  turn-in  "structure": the scene that calls QuestReward.
  step     "structure": a content scene whose talk/spawn receiver is a define (ACTORn / EOBJECTn) whose value is the
           ToDo target id, or whose speaker token was joined to the target's name by a define receiver (R1).
           "speaker-join": the target's name equals the name the decoder joined to a speaker token through the offer or
           reward scene (speakers basis R2/R3).
           A matched speaker's other unclaimed content scenes (follow-up and repeat talk) join the same interaction.
           "inferred-order": the remaining content scenes, grouped by speaker token in order of first appearance
           (issuer/turn-in tokens R2/R3 excluded; a scene without a speaker is its own unit), assigned to the remaining
           distinct interaction targets in ToDo order, only when the counts are equal; if not, ENpc targets against
           speaker units and EObj/Aetheryte targets against speakerless units, each only when its counts are equal.
           Otherwise the target stays unmapped. Speaker tokens drop a numeric suffix (PAPASHAN_000 -> PAPASHAN);
           prompt keys (Q1) and placeholder rows (TALK_SCENE00002) are not speakers.
Content scene = a scene, other than the accept/turn-in scenes, with at least one dialogue, cutscene, prompt or trade call.
Interaction targets = ToDo targets of kind ENpcResident, EObj or Aetheryte before the report sequence (255), in ToDo order;
kill listeners have no interaction scene. The report step (sequence 255) plays the turn-in scene.
"""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCENES = ROOT / "data/story/scenes"
QUESTS = ROOT / "data/story/msq/quests"
OUT = ROOT / "data/story/msq/scene-map.json"
CONTENT = {"talk", "system_talk", "cutscene", "yes_no", "menu", "trade"}
DEFINE = re.compile(r"\b(ACTOR\d+|EOBJECT\d+)\b")
TOKEN = re.compile(r"_\d+$")  # PAPASHAN_000 -> PAPASHAN
NOT_SPEAKER = re.compile(r"Q\d+|TALK_SCENE\d+")  # prompt keys and placeholder rows are not speakers


def steps_of(scene):
    for step in scene.get("steps", []):
        yield step
        for key in ("body", "then", "else", "steps"):
            inner = step.get(key)
            if isinstance(inner, list):
                yield from steps_of({"steps": inner})


def build(quest_id):
    scene_file, quest_file = SCENES / f"{quest_id}.json", QUESTS / f"{quest_id}.json"
    if not scene_file.exists() or not quest_file.exists():
        return {"complete": False, "missing": "no decoded scene script" if not scene_file.exists() else "no quest file"}
    script = json.loads(scene_file.read_text("utf8"))
    quest = json.loads(quest_file.read_text("utf8"))
    defines = {k: v.get("value") for k, v in script.get("defines", {}).items() if isinstance(v, dict)}
    r1 = {token: info["name"] for token, info in script.get("speakers", {}).items()
          if info.get("name") and str(info.get("basis", "")).startswith("R1")}
    scenes = {}
    for scene in script["scenes"]:
        steps = list(steps_of(scene))
        kinds = {s.get("kind") for s in steps}
        receivers = set()
        for s in steps:
            for name in DEFINE.findall(str(s.get("actor", ""))):
                if defines.get(name):
                    receivers.add(defines[name])
        tokens = tuple(sorted({TOKEN.sub("", s["speakerKey"]) for s in steps if s.get("speakerKey")} - {"SYSTEM", ""}
                              - {t for t in {TOKEN.sub("", s.get("speakerKey") or "") for s in steps} if NOT_SPEAKER.fullmatch(t)}))
        scenes[scene["scene"]] = dict(kinds=kinds, receivers=receivers, tokens=tokens,
                                      names={r1[t] for t in tokens if t in r1}, content=bool(kinds & CONTENT))
    offer = [n for n, s in sorted(scenes.items()) if "quest_offer" in s["kinds"]]
    accepted = [n for n, s in sorted(scenes.items()) if "quest_accepted" in s["kinds"]]
    reward = [n for n, s in sorted(scenes.items()) if "quest_reward" in s["kinds"]]
    accept = offer[:1] + [n for n in accepted[:1] if n not in offer[:1]]
    used = set(accept) | set(reward[:1])
    targets = []
    for todo in quest.get("objectives", {}).get("todos", []):
        if todo.get("completesSeq") == 255:
            continue
        for t in todo.get("targets", []):
            if t.get("kind") in ("ENpcResident", "EObj", "Aetheryte"):
                targets.append(dict(todoIndex=todo["index"], kind=t["kind"], id=t["id"], name=t.get("name", "")))
    content = [n for n, s in sorted(scenes.items()) if s["content"] and n not in used]
    joined = {token: (info["name"], str(info.get("basis", ""))[:2]) for token, info in script.get("speakers", {}).items() if info.get("name")}
    steps = [dict(t, scenes=[], basis=None) for t in targets]

    def key(step):  # one character can have several ENpc rows (placements); the name identifies the speaker
        return step["name"] or step["id"]
    claimed = set()

    def claim(step, hit, basis):
        tokens = {tok for n in hit for tok in scenes[n]["tokens"]}
        # the same speaker's other content scenes (follow-up / repeat talk) belong to the same interaction
        hit = sorted(set(hit) | {n for n in content if n not in claimed and tokens and scenes[n]["tokens"] and set(scenes[n]["tokens"]) <= tokens})
        claimed.update(hit)
        for other in steps:
            if key(other) == key(step) and not other["scenes"]:
                other["scenes"], other["basis"] = hit, basis

    single = {token: info["candidates"][0] for token, info in script.get("speakers", {}).items()
              if not info.get("name") and len(info.get("candidates") or []) == 1}
    for rule in ("structure", "speaker-join", "inferred-name"):
        for s in steps:
            if s["scenes"]:
                continue
            if rule == "structure":
                hit = [n for n in content if n not in claimed and (s["id"] in scenes[n]["receivers"] or (s["name"] and s["name"] in scenes[n]["names"]))]
            elif rule == "speaker-join":
                hit = [n for n in content if n not in claimed and s["name"] and any(joined.get(t, ("", ""))[0] == s["name"] for t in scenes[n]["tokens"])]
            else:
                hit = [n for n in content if n not in claimed and s["name"] and any(single.get(t) == s["name"] for t in scenes[n]["tokens"])]
            if hit:
                claim(s, hit, rule)
    # Order units: unclaimed content scenes grouped by speaker token (first appearance), tokenless scenes one unit each.
    # Tokens of the issuer/turn-in speakers (offer/reward scene joins R2/R3) are not step speakers.
    framing = {t for t, (_, b) in joined.items() if b in ("R2", "R3")}
    units = []
    for n in content:
        if n in claimed:
            continue
        toks = tuple(t for t in scenes[n]["tokens"] if t not in framing)
        if scenes[n]["tokens"] and not toks:
            continue
        unit = next((u for u in units if toks and u[0] == toks), None)
        if unit:
            unit[1].append(n)
        else:
            units.append((toks, [n]))

    def assign(kinds, pool):
        # distinct targets by ENpc/EObj id first, then by name (one character placed as several ENpc rows)
        for by in (lambda s: s["id"], key):
            seen, order = set(), []
            for s in steps:
                if not s["scenes"] and s["kind"] in kinds and by(s) not in seen:
                    seen.add(by(s))
                    order.append(s)
            if order and len(order) == len(pool):
                for s, (_, hit) in zip(order, pool):
                    claimed.update(hit)
                    for other in steps:
                        if by(other) == by(s) and not other["scenes"]:
                            other["scenes"], other["basis"] = list(hit), "inferred-order"
                return True
        return False

    if not assign({"ENpcResident", "EObj", "Aetheryte"}, units):
        assign({"ENpcResident"}, [u for u in units if u[0]])
        assign({"EObj", "Aetheryte"}, [u for u in units if not u[0]])
    groups = [[n for n in content if n not in claimed]]
    complete = bool(accept) and bool(reward) and all(s["scenes"] for s in steps)
    basis = None
    if complete:
        found = {s["basis"] for s in steps}
        basis = next(b for b in ("inferred-order", "inferred-name", "speaker-join", "structure") if b in found or b == "structure")
    return dict(complete=complete, basis=basis,
                accept=dict(scenes=accept, basis="structure: QuestOffer/QuestAccepted calls") if accept else None,
                turnIn=dict(scene=reward[0], basis="structure: QuestReward call") if reward else None,
                steps=steps, unassignedScenes=[n for g in groups for n in g])


def main():
    global QUESTS, OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true",
                    help="map every quest of data/story/quests (build_msq.py --all-quests) that has a decoded scene script; "
                         "hints are read from scene-hints.json and scene-hints-nonmsq.json; default output data/story/quests/scene-map.json")
    ap.add_argument("--quests-dir", help="quest record directory (default data/story/msq/quests)")
    ap.add_argument("--out", help="output file (default data/story/msq/scene-map.json)")
    args = ap.parse_args()
    if args.all:
        QUESTS = ROOT / "data/story/quests/quests"
        OUT = ROOT / "data/story/quests/scene-map.json"
    if args.quests_dir:
        QUESTS = Path(args.quests_dir)
    if args.out:
        OUT = Path(args.out)
    ids = sorted(int(p.stem) for p in QUESTS.glob("*.json"))
    if args.all:
        ids = [i for i in ids if (SCENES / f"{i}.json").exists()]
    result = {str(i): build(i) for i in ids}
    # Cross-check with the decoded IsAcceptEvent hook (scene-hints.json): is each mapped step target an actor the quest
    # script accepts events from (any sequence)? This confirms the target is interactable, not which scene plays.
    hints = {}
    for name in (("scene-hints.json", "scene-hints-nonmsq.json") if args.all else ("scene-hints.json",)):
        if (SCENES / name).exists():
            hints.update({q["id"]: q for q in json.loads((SCENES / name).read_text("utf8"))["quests"]})
    for qid, r in result.items():
        q = hints.get(int(qid))
        if not q or not r.get("steps"):
            continue
        script = json.loads((SCENES / f"{qid}.json").read_text("utf8"))
        accepted = {a for names in q.get("hooks", {}).get("IsAcceptEvent", {}).get("true", {}).values() for a in names}
        value = {k: v.get("value") for k, v in script.get("defines", {}).items() if isinstance(v, dict)}
        for s in r["steps"]:
            s["acceptEvent"] = any(value.get(a) == s["id"] for a in accepted)
        r["noUnassignedContent"] = r["complete"] and not r["unassignedScenes"]
    for r in result.values():
        r.setdefault("noUnassignedContent", r.get("complete", False) and not r.get("unassignedScenes"))
    summary = dict(quests=len(result), complete=sum(r["complete"] for r in result.values()),
                   structure=sum(r.get("basis") == "structure" for r in result.values()),
                   speakerJoin=sum(r.get("basis") == "speaker-join" for r in result.values()),
                   inferredName=sum(r.get("basis") == "inferred-name" for r in result.values()),
                   inferredOrder=sum(r.get("basis") == "inferred-order" for r in result.values()))
    if not args.all:
        chain = json.loads((ROOT / "data/story/msq/chain.json").read_text("utf8"))
        route = chain["routes"]["uldah"][:60]
        first = [result.get(str(i), {"complete": False}) for i in route]
        summary["uldahFirst60"] = dict(complete=sum(r["complete"] for r in first),
                                       structure=sum(r.get("basis") == "structure" for r in first),
                                       structureNoInteractionSteps=sum(r.get("basis") == "structure" and not r["steps"] for r in first),
                                       speakerJoin=sum(r.get("basis") == "speaker-join" for r in first),
                                       inferredName=sum(r.get("basis") == "inferred-name" for r in first),
                                       inferredOrder=sum(r.get("basis") == "inferred-order" for r in first),
                                       completeWithNoUnassignedContentScene=sum(r.get("noUnassignedContent", False) for r in first),
                                       mappedStepsWithAcceptEventActor=sum(1 for r in first for s in r.get("steps", []) if s.get("scenes") and s.get("acceptEvent")),
                                       mappedSteps=sum(1 for r in first for s in r.get("steps", []) if s.get("scenes")),
                                       incomplete=[i for i, r in zip(route, first) if not r["complete"]])
    summary["completeWithNoUnassignedContentScene"] = sum(r.get("noUnassignedContent", False) for r in result.values())
    OUT.write_text(json.dumps(dict(schemaVersion=1, generatedBy="tools/story/build_scene_map.py" + (" --all" if args.all else ""),
                                   rules=__doc__.split("\n\n", 2)[2].strip(), summary=summary, quests=result), ensure_ascii=False, indent=1), "utf8")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
