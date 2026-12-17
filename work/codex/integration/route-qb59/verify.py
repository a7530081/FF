"""Check only user-supplied local inputs and offer logic. No server or game entrypoint."""
from __future__ import annotations
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
CLIENT = ROOT / "data/original-client"
BATTLE = CLIENT / "quest-battles"
ROWS = {
    4295469: ("INIT_POP_1_KAI_01", 1769, 2073, 4),
    4295470: ("INIT_POP_1_ROC_01", 1770, 2074, 4),
    4295472: ("INIT_POP_1_ROC_02", 1771, 2075, 5),
    4295473: ("INIT_POP_2_BOM_01", 1772, 1385, 4),
}
PROBE = dict(OF_QUEST_BATTLE="instance", OF_QB_PROMPT="1", OF_SCENES_NEW="1",
             OF_QUEST_VARS="1", OF_QUEST_ALLOW_HANDOVER="1", OF_DUTY="1")


def load(path):
    return json.loads(path.read_bytes())


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def one(rows, **keys):
    found = [r for r in rows if all(r[k] == v for k, v in keys.items())]
    require(len(found) == 1, "non-unique key " + str(keys))
    return found[0]


def verify_positions(battle, plan, encounter, rows):
    # Digits that happen to match another layout, actor, or battle never suffice.
    require(len(rows) == 4 and set(r["levelRow"] for r in rows) == ROWS.keys(), "layout membership")
    require(len(encounter["ambient"]) == len(battle["enemies"]["layout"]) == len(plan["enemies"]) == 4, "layout count")
    for lid, (kind, base, name, side) in ROWS.items():
        src = one(battle["enemies"]["layout"], levelRow=lid)
        meta = one(plan["enemies"], levelRow=lid)
        row = one(rows, levelRow=lid, questBattleId=59, role="enemy")
        candidate = one(encounter["ambient"], groupKey=f"307.qb59.{name}.{base}")
        where = one(candidate["points"], instanceId=lid)
        require(row["param"] == src["param"] == meta["param"] == where["param"] == kind, "actor parameter")
        require(row["bnpcBaseId"] == src["bnpcBaseId"] == meta["base"]["bnpcBaseId"] ==
                candidate["bnpcBase"]["value"] == base, "base identity")
        require(row["bnpcNameId"] == src["nameCandidate"]["bnpcNameId"] == meta["bnpcNameId"] ==
                candidate["bnpcName"]["id"]["value"] == name, "name identity")
        require(row["name"] == meta["displayNameTC"] == candidate["bnpcName"]["tcName"]["value"] and
                row["name"] and row["matchLevel"] == "position" and row["status"] == "bound" and
                row["nameplateCheck"] == "OPEN", "electronic placement only")
        require(row["levelTerritory"] == row["battleTerritoryTypeId"] == src["territoryTypeId"] ==
                meta["levelTerritory"] == encounter["territory"]["territoryType"] == 307, "territory identity")
        require(row["position"] == src["position"] == meta["position"] == where["position"], "placement mismatch")
        require(meta["base"]["battalion"] == side, "battalion mismatch")


def check_front(plan):
    sys.path.insert(0, str(ROOT / "work/original-client-run"))
    with patch.dict(os.environ, PROBE, clear=True):
        import event_flow
        import qb_prompt
        import station_flow
        require(qb_prompt.capability_on() and len(station_flow.instance_quests()) > 0, "inactive battle fixture")
        selected = event_flow.QuestPlans({"quests": [deepcopy(plan)]})
        vanilla = selected.get(66347)
        require([s["scene"] for s in one(vanilla["steps"], seq=1)["scenes"]] == [2], "prompt scene plan")
        for extra in ({}, {"OF_QB59": "1"}, {"OF_QB_BIND": "strict"}, {"OF_QB_WIRE": "names=candidate"}):
            with patch.dict(os.environ, extra):
                require(66347 not in station_flow.instance_quests() and not qb_prompt.quest_served(66347),
                        "new battle binding, review contest before enabling")
                require(event_flow.unsupported_capabilities(vanilla) == ["quest-battle"], "unexpected capability")
                for job in (3, 26):
                    role = SimpleNamespace(job_id=job, level=30, completed={66346}, active={})
                    require(not event_flow._available(selected, role, 66347), "quest unexpectedly offered")
        # A modified capability list cannot stand in for the reviewed scene mapping.
        control = deepcopy(plan)
        control["capabilities"].remove("quest-battle")
        altered = event_flow.QuestPlans({"quests": [control]})
        require(not event_flow._available(altered, role, 66347), "missing capability bypass")
        with patch.dict(os.environ, {"OF_QB59_CONTEST": "1"}):
            require(not event_flow._available(selected, role, 66347), "missing scene docs bypass")
            selected.scene_docs = event_flow.sf.SceneDocs(CLIENT / "quests/scenes")
            require(qb_prompt.quest_served(66347), "contest binding unavailable")
            for job in (3, 26):
                role = SimpleNamespace(job_id=job, level=30, completed={66346}, active={})
                require(event_flow._available(selected, role, 66347), "verified offer missing")
                for role.level, role.completed in ((29, {66346}), (30, set())):
                    require(not event_flow._available(selected, role, 66347), "missing regular prerequisites")


def main():
    quest = load(ROOT / "data/story/msq/quests/66347.json")
    scenes = load(ROOT / "data/story/scenes/66347.json")
    scene_map = load(CLIENT / "quests/scenes/66347.json")
    plan = one(load(CLIENT / "quests/playable.json")["quests"], questId=66347)
    battle = load(BATTLE / "59.json")
    e27 = load(BATTLE / "e27-3/qb-59.json")
    encounter = load(CLIENT / "encounters/e28-arr-qb/qb-59.json")
    overlay = [r for r in load(BATTLE / "blk-qb-enemies/enemy-bindings.json")["rows"]
               if r["questBattleId"] == 59 and r["role"] == "enemy"]
    fixture = load(ROOT / "tests/fixtures/e28-replay/msq-2/66347.json")
    require(quest["id"] == scenes["questId"] == plan["questId"] == scene_map["questId"] ==
            battle["quest"]["id"] == fixture["questId"] == 66347, "quest mismatch")
    require(battle["questBattleId"] == e27["questBattleId"] == encounter["x_encounter"]["questBattleId"] == 59,
            "battle mismatch")
    require(plan["level"] == 30 and plan["requirements"]["previous"] == [66346] and
            [(s["seq"], s["type"]) for s in plan["steps"]] == [(0, "accept"), (1, "talk"), (255, "report")],
            "quest definition drift")
    src = one(quest["content"]["questBattles"], instruction="QUESTBATTLE0")
    require((src["linkedQuest"], src["questBattleId"], src["territoryIds"]) == (66347, 59, [307]) and
            battle["territory"]["survey"]["servedTerritoryId"] == 135 and battle["sheet"]["levelSync"] == 34,
            "quest to battlefield link")
    target = one(quest["objectives"]["todos"], completesSeq=1)
    require(one(target["levelDetails"], levelId=4259892, territoryId=135)["object"] == 1006265,
            "NPC area or identity")
    expected = {0: "quest_offer", 2: "yes_no_battle", 5: "quest_reward", 90: "quest_accepted"}
    for scene, step in expected.items():
        one(one(scenes["scenes"], scene=scene)["steps"], kind=step)
    require(one(one(scenes["scenes"], scene=2)["steps"], kind="yes_no_battle")["args"] ==
            [{"define": "QUESTBATTLE0"}], "wrong battle prompt")
    interaction = one(scene_map["interactions"], sequence=1, headScene=2)
    require(interaction["actor"]["id"] == 1006265 and interaction["startsQuestBattle"]["questBattleId"] == 59
            and interaction["nextSequenceOnComplete"] == 255, "prompt alignment")
    require(one(scene_map["interactions"], sequence=1, headScene=90)["completesStep"] is False,
            "unproven object advancement")
    require(battle["dutyListenerRows"] == [] and battle["resultSequence"] is None and
            e27["status"] == "closed" and encounter["x_encounter"]["winCondition"]["original"] == "OPEN",
            "new battle outcome evidence, reassess")
    step = one(fixture["steps"], seq=1)
    require(one(step["actions"], op="quest-battle", questBattleId=59)["completesStep"] is False and
            one(step["actions"], op="talk", npcId=1006265)["completesStep"] is True and step["seqAfter"] == 255,
            "review changed fixture")
    require(not any(r["questId"] == 66347 or r["questBattleId"] == 59
                    for r in load(BATTLE / "instance-bindings.json")["battles"]), "binding changed")
    text = {row["row"]: row["text"] for row in quest["text"]["other"]}
    for row, token in ((91, "巨石"), (92, "誰先"), (93, "輸"), (94, "差別"), (97, "炸彈"), (99, "輸")):
        require(token in text.get(row, ""), "contest evidence " + str(row))
    require({actor for wave in battle["adaptedProposal"]["waves"] for actor in wave["members"]} ==
            {v[0] for v in ROWS.values()}, "reassess generic wave assumptions")
    verify_positions(battle, e27, encounter, overlay)
    rejected = 0
    for bad in ({"bnpcBaseId": 1771}, {"levelRow": 4295473}, {"bnpcNameId": 2075},
                {"battleTerritoryTypeId": 135}, {"param": "INIT_POP_1_ROC_02"}, {"status": "candidate"},
                {"position": [0, 0, 0]}, {"questBattleId": 60}):
        changed = deepcopy(overlay)
        one(changed, levelRow=4295470).update(bad)
        try:
            verify_positions(battle, e27, encounter, changed)
        except ValueError:
            rejected += 1
        else:
            raise AssertionError("bad fixture accepted")
    check_front(plan)
    print(f"QB59 CONTEST positions=4/4 mutations={rejected}/8 default=0/8 enabled=2/2 battle=0 award=0")


if __name__ == "__main__":
    main()
