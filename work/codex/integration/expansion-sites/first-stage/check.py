"""67120 only. Read published JSON, never import the front end or run R10 code."""
import argparse
import gzip
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
R10 = ROOT.parent / "FFXIV_TW73_R10_2026-12-10/modules"
QDIR = "data/original-client/quests/e28-xdef-hw-1"
Q = 67120
ISSUER, NPC, PLACEMENT, MARKER = 1011231, 1011236, 5787491, 5856609


def need(ok, label):
    if not ok:
        raise ValueError(label)


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8-sig"))


def local():
    main = read("data/story/msq/quests/67120.json")
    story = read("data/story/scenes/67120.json")
    task = read(f"{QDIR}/67120.json")
    scenes = read(f"{QDIR}/scenes/67120.json")
    zone = read("data/original-client/npcs/397.json")
    indexed, = (q for q in read(HERE.parent / "sites.json")["quests"] if q["quest"] == Q)
    need(zone["territory"] == indexed["territory"] == 397 and main["id"] == Q and
         all(t["questId"] == Q for t in (task, scenes, story)), "identity")
    need(task["requirements"]["previous"] == [67119] and scenes["sequences"] == [0, 1, 2, 255],
         "quest order")
    todos = [(t["completesSeq"], t["qty"], t["levels"]) for t in main["objectives"]["todos"]]
    need(todos == [(1, 1, [MARKER]), (2, 3, [5856578, 5856579, 5856580]), (255, 1, [PLACEMENT])],
         "objectives")
    first = task["steps"][1]
    target, = first["targetEnpc"]
    area, = first["areaRows"]
    actor, = (a for a in main["scriptActors"] if a["id"] == NPC)
    spot, = actor["placementCandidates"]
    npc, = (r for r in zone["npcs"] if r["enpcBaseId"] == NPC)
    need((first["seq"], first["type"], target["enpcBaseId"], target["levelRow"]) ==
         (1, "talk", NPC, PLACEMENT) and target["areaRows"] == [MARKER], "first target")
    need((area["levelType"], area["levelRow"], area["territoryId"]) == (51, MARKER, 397) and
         (spot["levelType"], spot["levelId"], spot["object"], spot["territoryId"]) ==
         (8, PLACEMENT, NPC, 397) and npc["instanceId"] == PLACEMENT and
         npc["spawn"]["policy"] == "standing" and
         math.dist(spot["position"], npc["position"]) < 0.002 and
         math.dist(spot["position"], area["position"]) < area["radius"], "search area vs NPC")
    links = [(h["questId"], h["handlerId"], h["role"], h["level"]) for h in npc["handlers"]
             if h["kind"] == "Quest" and h.get("questId") in (Q, Q+1)]
    need(sorted(links) == [(Q, Q, "target", 50), (Q+1, Q+1, "issuer", 50)], "shared NPC roles")
    need([story["defines"][k]["value"] for k in ("ACTOR1", "ACTOR0")] == [NPC, ISSUER], "actor IDs")
    seq = "p1:GetQuestSequence(p0:GetQuestId()) == SEQ_1 and "
    rules = [seq+"p3 == ACTOR1 and 1 <= p1:GetQuestUI8AL(p0:GetQuestId())",
             seq+"p3 == ACTOR1", seq+"not (p3 == ACTOR1) and p3 == ACTOR0"]
    for event in ("IsAcceptEvent", "IsAnnounce"):
        calls = story["hooks"][event]["steps"][:3]
        need([c["condition"] for c in calls] == rules and
             [c["args"] for c in calls] == [[False], [True], [event == "IsAcceptEvent"]], event)
    need([(a["actorId"], a["trigger"], a["scenes"], a["pinned"]) for a in first["interactions"]] ==
         [(NPC, "talk", [2], True), (ISSUER, "talk", [3], True)], "speaker matches")
    need(all(a["completesStep"] is False and a["nextSequenceOnComplete"] is None
             for a in first["interactions"]) and indexed["talkToSecondStage"] == 0 and
         scenes["readiness"]["stepsWithoutMapping"] == [1], "review new scene completion evidence")
    talk, = (x for x in scenes["interactions"] if x["sequence"] == 1 and x["actor"]["id"] == NPC)
    scene, = talk["scenes"]
    need(scene["scene"] == 2 and scene["speakers"] == ["ROTHE"] and scene["talkLines"] == 4 and
         scene["returns"] == [dict(cond=None, args="[]")] and talk["completesStep"] is False and
         talk["nextSequenceOnComplete"] is None, "dialogue return vs transition")
    sites = indexed["sites"]
    need([(s["object"], s["instance"], s["scene"], s["counter"], s["limit"], len(s["enemies"]))
          for s in sites] == [(2005403, 5856575, 0, 3, 2, 2), (2005404, 5856576, 0, 1, 3, 3),
                              (2005405, 5856577, 0, 4, 2, 2)], "site counts")
    objects = [a for a in task["steps"][2]["interactions"] if a["trigger"] == "interact-eobj"]
    need([(a["actorId"], a["headScene"], a["confidence"], a["pinned"]) for a in objects] ==
         [(s["object"], s["candidateScene"], "order-dp", False) for s in sites], "scene candidates")
    actions = scenes["interactions"][1:]
    need([a["headScene"] for a in actions[-2:]] == [24, 25] and
         [a["completesStep"] for a in actions[-2:]] == [False, True], "reminder vs report")
    listeners = [(a["actor"]["listenerRow"], a["sequence"], a["actor"]["id"],
                  *a["actor"]["condition"]) for a in actions]
    need(listeners[:2] == [(0, 1, NPC, 0, 0), (1, 1, ISSUER, 0, 0)] and
         listeners[-2:] == [(12, 2, NPC, 0, 0), (13, 255, NPC, 0, 0)], "other conversations")
    for s in sites:
        i = s["slot"]
        need(listeners[i] == (i, 2, s["object"], 0, 0) and
             all(listeners[e["slot"]] == (e["slot"], 2, 4376, 3, e["instance"]) for e in s["enemies"]),
             "enemy listener ownership")
    issuer, = (r for r in zone["npcs"] if r["instanceId"] == 5787359 and r["enpcBaseId"] == ISSUER)
    points = {ISSUER: issuer["position"], NPC: npc["position"], **{s["object"]: s["position"] for s in sites}}
    print("67120 local: NPC 1011236@5787491, scene 2 pinned, automatic transition OPEN, sites 2/3/2")
    return points, listeners, todos


def records(module, dataset):
    file = R10 / module / "data" / (dataset + ".jsonl.gz")
    need(file.is_file() and not file.is_symlink() and file.stat().st_size < 6_000_000, dataset)
    with gzip.open(file, "rb") as lines:
        return [row for line in lines if b"67120" in line and (row := json.loads(line)).get("quest_id") == Q]


def reference(points, listeners, todos):
    gate, = records("quest_execution", "objective_gates")
    progress, = records("quest_execution", "quest_progress_execution")
    routes = records("quests", "route_steps")
    need((gate["sequence"], gate["kind"], gate["territory_id"], gate["actor_id"],
          gate["remaining_conditions"], gate["server_transition_proven"]) ==
         (1, "conversation_complete", 397, NPC, [], False), "conversation gate")
    need(progress["official_server_progression_verified"] is False and
         [(t["source_sequence"], t["next_observed_route_sequence"], t["next_observed_is_not_automatic_increment"])
          for t in progress["transition_requirements"]] ==
         [(0, 1, True), (1, 2, True), (2, 255, True), (255, None, True)], "unproven server steps")
    need([(x["slot"], x["actor_spawn_seq"], x["listener_raw"], x["condition_type"], x["condition_value"])
          for x in progress["raw_listeners"]] == listeners, "R10 listeners")
    need([(x["completion_seq_raw"], x["qty_raw"], [int(v) for _, v in json.loads(x["world_location_slots_json"])])
          for x in progress["raw_todos"]] == todos, "R10 objectives")
    expected = [(0, 0, ISSUER, "AcceptQuest"), (1, 0, NPC, "Interact"), (2, 0, 2005403, "Combat"),
                (2, 1, 2005404, "Combat"), (2, 2, 2005405, "Combat"), (255, 0, NPC, "CompleteQuest")]
    need([(r["sequence_value"], r["step_index"], r["step"]["DataId"], r["step"]["InteractionType"])
          for r in routes] == expected, "R10 route")
    need(progress["steps"][1]["gate_ids"] == [gate["gate_id"]] and
         [r["step_id"] for r in routes] == [a["step_id"] for a in progress["steps"]], "route source")
    for r in routes:
        step = r["step"]
        need(r["source_sha256"] == gate["source"]["source_sha256"] and r["runtime_verified"] is False and
             step["TerritoryId"] == 397 and
             math.dist(points[step["DataId"]], [step["Position"][k] for k in "XYZ"]) < 0.05, "route position")
        if r["sequence_value"] == 2:
            need(step["EnemySpawnType"] == "AfterInteraction" and step["KillEnemyDataIds"] == [4376] and
                 step["CompletionQuestVariablesFlags"] == [None]*5 + [128 >> r["step_index"]], "site condition")
    print("67120 R10: one conversation gate, 6 route entries, 14 listeners, 3 objectives, server policy OPEN")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--r10", action="store_true", help="Also check three local R10 static tables")
    args = parser.parse_args()
    try:
        data = local()
        if args.r10:
            reference(*data)
    except (ValueError, KeyError, IndexError, TypeError, OSError) as exc:
        raise SystemExit(f"67120 check failed: {exc}")
