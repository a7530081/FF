"""Walk one player out of Graffias's pod while three party members remain within the blast."""
import argparse
import json
import math
import socket
import tempfile
import time
from pathlib import Path

import check_field_play as host
from check_field_contact import Traveler


def check_fight(group):
    owner, runner = group[0], group[-1]
    run = owner.cmd("enter", {"routeId": "totorak.study", "buildId": owner.build})
    for player in group[1:]:
        player.cmd("party-join", {"partyId": run["partyId"], "buildId": player.build})
    assert not any(member["isAi"] for member in owner.state()["members"])

    evidence = {"normalRoute": "totorak.study", "controlledCharacters": len(group), "stages": []}
    observing_finale = False
    pod_id = None
    for _ in range(700):
        state = owner.state()
        combat = state["combat"]
        stage = combat["encounterId"]
        if stage not in evidence["stages"]:
            evidence["stages"].append(stage)
        if stage == "totorak.graffias" and not observing_finale:
            # A fast party can skip the cast entirely, so hold damage until the first detonation.
            for player in group:
                player.cmd("autocast", {"enabled": False})
            observing_finale = True

        pod = next((e for e in combat["enemies"] if not e["targetable"] and e["health"] > 0), None)
        if pod and not pod_id:
            pod_id = pod["id"]
            assert pod["name"] == "小食腐獸苞" and pod["parentEnemyId"] == "graffias"
            owner.cmd("target", {"targetId": pod_id}, "invalid-living-target")
            assert pod["nativeModelPath"].endswith("/f1r1_k1_ochu2.mdl") and pod["modelScale"] == .7
            keys = ("id", "name", "targetable", "nativeModelPath", "modelScale", "position")
            evidence["pod"] = {key: pod[key] for key in keys}
            evidence["manualTargetRejected"] = True

        if pod and pod.get("telegraph") and "warning" not in evidence:
            cue = pod["telegraph"]
            assert cue["radius"] == 7.05 and cue["resolvesAt"] - cue["startedAt"] == 180
            evidence["warning"] = cue
        if pod and pod.get("telegraph"):
            runner_pos = next(a["position"] for a in combat["actors"] if a["id"] == runner.id)
            offset = runner_pos["x"] - pod["position"]["x"]
            # The live server expires movement inputs after 18 ticks, just as it does for a held key.
            direction = (1 if offset >= 0 else -1) if abs(offset) < 8 else 0
            runner.cmd("move", {"x": direction, "z": 0})

        if pod_id and any(e["kind"] == "enemy-despawned" and e["targetId"] == pod_id for e in combat["events"]):
            events = [event for event in combat["events"] if event["actorId"] == pod_id]
            releases = [e["tick"] for e in events if e["kind"] == "enemy-attack-resolved"]
            hits = [e["targetId"] for e in events if e["kind"] == "enemy-hit"]
            assert releases == [evidence["warning"]["resolvesAt"]]
            assert set(hits) == {player.id for player in group if player.id != runner.id}, (hits, runner.id, combat["actors"])
            for actor in combat["actors"]:
                poisoned = any(s["sourceId"] == pod_id and s["id"] == "poison" for s in actor["statuses"])
                assert poisoned == (actor["id"] in hits)
            pos = next(a["position"] for a in combat["actors"] if a["id"] == runner.id)
            origin = evidence["warning"]["origin"]
            distance = math.hypot(pos["x"] - origin["x"], pos["z"] - origin["z"])
            assert distance > evidence["warning"]["radius"]
            evidence.update(explodedAt=releases[0], hits=hits, escaped=runner.id, escapeDistanceMeters=distance)
            runner.cmd("move", {"x": 0, "z": 0})
            break
        time.sleep(.17)
    else:
        raise AssertionError(("Timed out waiting for the pod", evidence, state["character"]["run"]["phase"]))

    for player in group:
        player.cmd("autocast", {"enabled": True})
    for _ in range(350):
        state = owner.state()
        if state["character"]["run"]["phase"] == "completed":
            break
        time.sleep(.18)
    else:
        raise AssertionError(("Run did not complete", state["character"]["run"]["phase"]))
    settled = owner.cmd("settle", {"runId": state["character"]["run"]["id"]})
    assert settled["location"] == "town" and len(evidence["stages"]) == 3
    evidence["settled"] = True
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-dll", type=Path, default=host.DLL)
    host.DLL = parser.parse_args().server_dll.resolve()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = "http://127.0.0.1:" + str(sock.getsockname()[1])
    with tempfile.TemporaryDirectory(dir=host.PROJECT / "state/test-work", prefix="pod-") as save, host.serve(url, save):
        group = [Traveler(url, 140, job) for job in ("THM", "CNJ", "MRD", "THM")]
        evidence = check_fight(group)
    report = host.PROJECT / "evidence/server-totorak-pod-live.json"
    report.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", "utf-8")
    print("PASS: live three-boss route, native pod, target rejection, one escape, three poison hits, settlement")


if __name__ == "__main__":
    main()
