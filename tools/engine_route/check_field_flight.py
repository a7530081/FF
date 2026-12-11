"""Exercise Taiwanese flight permissions through a loopback authority and an isolated career."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import socket
import tempfile
import time

import check_field_play as host
from check_field_contact import Traveler


PROJECT = host.PROJECT


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")


def setup_career(save, character, change):
    path = save / "careers.json"
    envelope = read(path)
    assert hashlib.sha256(envelope["payload"].encode()).hexdigest().upper() == envelope["sha256"]
    state = json.loads(envelope["payload"])
    change(state["careers"][character])
    envelope["payload"] = json.dumps(state, ensure_ascii=False)
    envelope["sha256"] = hashlib.sha256(envelope["payload"].encode()).hexdigest().upper()
    write(path, envelope)


def fly(player, mount):
    player.mount(mount)
    player.cmd("jump", {"automaticTakeoff": True})
    player.cmd("field-move", {"y": 1})
    time.sleep(.14)
    height = player.person(player.cmd("field-move", {"y": 0}))["altitude"]
    assert height > 0
    player.cmd("field-move", {"y": -1})
    time.sleep(.3)
    assert player.person(player.cmd("field-move", {"y": 0}))["altitude"] == 0
    player.cmd("field-dismount")
    return height


def expansion_fixture(root, groups):
    # Only the disposable HTTP rig exposes these zones. The positions are native
    # Level rows, with a small flat navigation fixture to isolate interaction authority.
    shutil.copytree(PROJECT / "config", root / "config")
    shutil.copytree(PROJECT / "data/jobs", root / "data/jobs")
    path = root / "config/travel/fields.json"
    fields = read(path)
    for zone in (397, 398, 402, 1187, 132):
        group = groups.get(zone)
        ground = next((c for c in group["currents"] if "position" in c), None) if group else None
        native = ground["position"] if ground else [0, 0, 0]
        directory = root / "state/conversion-cache/field-hunts" / str(zone)
        directory.mkdir(parents=True)
        write(directory / "navigation.json", {"halfWidth": 8, "walkable": [True]*289, "heights": [0]*289})
        # Spawn (0, 3) coincides with the first native current.
        write(directory / "region.json", {"center": [native[0], native[1], native[2]-3]})
        fields.append(dict(fields[0], id=zone, halfWidth=8, cityId=f"test.{zone}"))
    write(path, fields)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-dll", type=Path, default=host.DLL)
    args = parser.parse_args()
    host.DLL = args.server_dll.resolve()
    rulebook = read(PROJECT / "config/travel/flight.json")
    groups = {zone["id"]: group for group in rulebook["groups"] for zone in group["territories"]}
    mounts = read(PROJECT / "config/travel/mounts.json")
    quest_id = mounts["flightQuest"]
    route = [q for chapter in read(PROJECT / "config/story/campaign.json")["chapters"] for q in chapter["quests"]]
    arr = next(q for q in route if q["id"] == quest_id)
    assert groups[134] == groups[140] == groups[148] and [c["questId"] for c in groups[134]["currents"]] == [quest_id]
    assert len(groups[134]["territories"]) == 17 and len(groups) == 47
    assert 132 not in groups and len(groups[1187]["currents"]) == 15 and len(groups[402]["currents"]) == 5
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        base = "http://127.0.0.1:" + str(sock.getsockname()[1])
    result = {"source": {"flightGroups": len(rulebook["groups"]), "territories": len(groups),
        "arrShared": len(groups[134]["territories"]), "nativeGroundPositions": sum("levelId" in c for g in rulebook["groups"] for c in g["currents"]),
        "officialArr": rulebook["arrPatchNotes"], "officialPerZone": rulebook["expansionPatchNotes"]}}
    with tempfile.TemporaryDirectory(dir=PROJECT/"state/test-work", prefix="flight-") as tmp:
        save = Path(tmp)
        with host.serve(base, save):
            player = Traveler(base, 140, "THM")
            assert not player.enter()["field"]["flightUnlocked"]
            player.cmd("field-mount", {"mountId": 15}, "field-unavailable")
            player.cmd("field-enter", {"zoneId": 132}, "field-unavailable")
        previous = [q["id"] for q in route[:route.index(arr)] if q.get("cityId") in (None,"uldah")]
        setup_career(save, player.id, lambda c: c["mainScenario"].update(completedQuestIds=previous))
        with host.serve(base, save):
            before = {}
            for zone in (134,140,148):
                field = player.cmd("field-enter", {"zoneId": zone})["field"]
                assert not field["flightUnlocked"] and field["flightProgress"]["attuned"] == 0
                player.mount(15)
                player.cmd("field-move", {"y": 1}, "field-unavailable")
                before[zone] = field["flightProgress"]
            player.cmd("field-leave")
            player.cmd("msq-accept", {"questId":quest_id,"npcId":arr["issuer"]["baseId"]})
            player.cmd("msq-complete", {"questId":quest_id,"npcId":arr["target"]["baseId"]})
            assert player.enter()["field"]["flightUnlocked"]
            result["arr"] = {"quest": quest_id, "title": arr["title"], "before": before, "productionQuestTurnIn": True}
        required = {m["unlockQuestId"] for m in mounts["mounts"]}
        def unlock_test_mounts(career):
            done=career["mainScenario"]["completedQuestIds"]
            done.extend(sorted(required.difference(done)))
        setup_career(save, player.id, unlock_test_mounts)
        with host.serve(base, save):
            flights = {}
            for zone in (134,140,148):
                field = player.cmd("field-enter", {"zoneId": zone})["field"]
                assert field["flightUnlocked"] and field["flightProgress"]["groupId"] == 19
                flights[zone] = {m["id"]: fly(player,m["id"]) for m in mounts["mounts"]}
                player.cmd("field-attune", {"currentId":groups[397]["currents"][-1]["id"]}, "field-unavailable")
            result["arr"]["takeoffAltitudeByTerritoryAndMount"] = flights
        rig = save/"fixture"
        expansion_fixture(rig, groups)
        host.PROJECT = rig
        group = groups[397]
        ground = [c for c in group["currents"] if "position" in c]
        quests = [c["questId"] for c in group["currents"] if "questId" in c]
        def prep(career):
            career["mainScenario"]["completedQuestIds"].extend(quests)
            career["attunedAetherCurrentIds"] = [c["id"] for c in ground[1:]]
        setup_career(save, player.id, prep)
        with host.serve(base, save):
            flight = player.cmd("field-enter", {"zoneId":397})["field"]["flightProgress"]
            assert (flight["attuned"],flight["required"],flight["unlocked"]) == (8,9,False)
            player.mount(15)
            player.cmd("field-move", {"y":1}, "field-unavailable")
            player.cmd("field-attune", {"currentId":ground[0]["id"]}, "field-unavailable")
            player.cmd("field-dismount")
            player.cmd("field-attune", {"currentId":group["currents"][0]["id"]}, "field-unavailable")
            player.cmd("field-attune", {"currentId":groups[398]["currents"][-1]["id"]}, "field-unavailable")
            player.cmd("field-attune", {"currentId":ground[-1]["id"]}, "field-unavailable")
            complete = player.cmd("field-attune", {"currentId":ground[0]["id"]})["field"]["flightProgress"]
            assert complete["unlocked"] and complete["attuned"] == 9
            assert player.cmd("field-attune", {"currentId":ground[0]["id"]})["field"]["flightProgress"] == complete
            fly(player,15)
            states = {}
            for zone in (398,402,1187,132):
                states[zone] = player.cmd("field-enter", {"zoneId":zone})["field"]["flightProgress"]
                assert not states[zone]["unlocked"] and states[zone]["attuned"] == 0
                player.mount(15)
                player.cmd("field-move", {"y":1}, "field-unavailable")
            assert [s["required"] for s in states.values()] == [9,5,15,0]
        with host.serve(base, save):
            assert player.cmd("field-enter", {"zoneId":397})["field"]["flightProgress"] == complete
        result["isolatedExpansionAuthority"] = {"testNavigationOnly": True, "before": flight, "after": complete,
            "groundCurrentId": ground[0]["id"], "nativeLevelId": ground[0]["levelId"], "others": states,
            "persistedAcrossRestart": True, "wrongZoneQuestMountedAndDistantInteractionsRejected": True}
        host.PROJECT=PROJECT
    write(PROJECT / "evidence/client/field/flight-progression.json", result)
    print("PASS: ARR quest turn-in, three real fields, independent expansion currents and persistence")


if __name__ == "__main__":
    main()
