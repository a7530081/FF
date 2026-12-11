"""Exercise a new archer through its guild, its first field battle and a server restart."""
import argparse
import json
from pathlib import Path
import socket
import tempfile
import time

import check_field_play as host
from check_field_contact import Traveler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-dll", type=Path, default=host.DLL)
    host.DLL = parser.parse_args().server_dll.resolve()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        base = "http://127.0.0.1:" + str(sock.getsockname()[1])
    with tempfile.TemporaryDirectory(dir=host.PROJECT / "state/test-work", prefix="archer-") as save:
        with host.serve(base, save):
            look = {"modelRaceCode":"c0101","raceId":1,"tribeId":1,"gender":0,"faceId":2,"hairId":3,"height":.73,
                    "skinTone":"#ac836a","hairColor":"#513c32","eyeColor":"#879b67"}
            archer = Traveler(base, 148, "ARC", look)
            witness = Traveler(base, 148, "CNJ")
            career = archer.state()["character"]["career"]
            assert career["appearance"] == look
            palette=json.loads((host.PROJECT/"state/conversion-cache/creation/appearance/colors/highlights.json").read_text("utf-8"))["swatches"]
            assert len(palette)==192
            archer.cmd("appearance", {"name":"林野弓手","appearance":dict(look,hairHighlightColor="wrong")},"invalid-appearance-color")
            archer.cmd("appearance", {"name":"林野弓手","appearance":dict(look,hairHighlightColor="#010203")},"invalid-appearance-color")
            archer.cmd("appearance", {"name":"林野弓手","appearance":dict(look,hairHighlightColor=palette[75]["color"])})
            archer.cmd("appearance", {"name":"林野弓手","appearance":dict(look,hairHighlightColor=None)})
            assert archer.state()["character"]["career"]["appearance"].get("hairHighlightColor") is None
            parts = json.loads((host.PROJECT / "config/characters/appearance.json").read_text("utf-8"))["models"]["c0101"]
            for face in parts["faceIds"]:
                for hair in parts["hairIds"]:
                    look.update(faceId=face, hairId=hair)
                    archer.cmd("appearance", {"name":"林野弓手", "appearance":look})
            for invalid in (dict(look,faceId=0),dict(look,faceId=max(parts["faceIds"])+1),
                            dict(look,hairId=0),dict(look,hairId=max(parts["hairIds"])+1),dict(look,modelRaceCode="c0201"),
                            dict(look,raceId=2),dict(look,tribeId=2),dict(look,gender=1)):
                archer.cmd("appearance", {"name":"林野弓手", "appearance":invalid}, "appearance-asset-unavailable")
            archer.cmd("appearance", {"name":"林野弓手", "appearance":dict(look,eyeColor="invalid")}, "invalid-appearance-color")
            assert career["originTownId"] == "gridania" and career["originalClass"] == "ARC"
            assert career["equipment"]["weapon"] == "item.1889" and "BRD" not in career["unlockedJobs"]
            quest = {"questId": 65557, "npcId": 1000197}
            archer.cmd("job-quest-accept", quest)
            definition = next(q for q in host.req(base, "/api/catalog", token=archer.token)["jobQuests"] if q["questId"] == 65557)
            archer.cmd("job-quest-turn-in", {"questId": 65557, "npcId": definition["receiver"]["id"]})
            archer.enter()
            people = witness.enter()["field"]["people"]
            visitor = next(p for p in people if p["id"]==archer.id)
            assert visitor["appearance"] == look and visitor["job"]=="ARC" and visitor["weapon"]=="item.1889"
            assert visitor["equipment"]==career["equipment"] and visitor["wornAppearances"]==career["wornAppearances"]
            look.update(hairColor="#816a58",eyeColor="#3c5655",hairHighlightColor=palette[157]["color"])
            archer.cmd("appearance", {"name":"林野弓手", "appearance":look})
            remote = next(p for p in witness.state()["field"]["people"] if p["id"]==archer.id)
            assert remote["appearance"] == look and remote["height"] == .73
            assert archer.walk(0, .08)["field"]["contact"] == 0
            fight = archer.engage()
            assert fight["character"]["run"]["jobId"] == "ARC"
            actor = next(a for a in fight["combat"]["actors"] if a["id"] == archer.id)
            assert next(m for m in fight["members"] if m["actorId"]==archer.id)["appearance"] == look
            assert "arc.heavy_shot" in actor["abilities"] and not actor["unsupportedAbilities"]
            shot = None
            for _ in range(250):
                state = archer.state()
                for event in state["combat"]["events"]:
                    if event["kind"] == "damage" and event["sourceActionId"] == 97 and event["actorId"] == archer.id:
                        shot = event
                if state["character"]["run"]["phase"] == "completed":
                    break
                time.sleep(.15)
            assert shot and state["character"]["run"]["phase"] == "completed"
            archer.cmd("settle", {"runId": state["character"]["run"]["id"]})
        with host.serve(base, save):
            restored = archer.state()["character"]["career"]
            assert restored["selectedJobId"] == "ARC" and restored["equipment"]["weapon"] == "item.1889"
            assert restored["jobQuests"]["65557"]["status"] == "completed"
            listed = host.req(base, "/api/characters", token=archer.token)["characters"]
            assert restored["appearance"] == next(c for c in listed if c["characterId"]==archer.id)["appearance"] == look
            run = archer.cmd("enter", {"routeId":"totorak.study","buildId":archer.build})
            joined = witness.cmd("party-join", {"partyId":run["partyId"],"buildId":witness.build})
            assert next(m for m in joined["members"] if m["actorId"]==archer.id)["appearance"] == look
    evidence = {"passed":True, "startingClass":"ARC", "birthTown":"gridania", "itemId":1889, "classQuest":65557,
                "field":148, "normalEntryRoute":fight["character"]["run"]["dungeonId"], "shot":shot,
                "restoredWeaponAndQuest":True, "bardPlayable":False, "verifiedFaceHairCombinations":len(parts["faceIds"])*len(parts["hairIds"]),
                "fieldPeerAndPartyPeerAppearance":look, "reloadedCharacterListLook":True,
                "highlightCanDisableAndRejectsNonNativeColors":True}
    path = host.PROJECT / "evidence/jobs/archer-opening.json"
    path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", "utf-8")
    print("PASS: Gridania archer with original shortbow, guild quest, field battle and restarted save")


if __name__ == "__main__":
    main()
