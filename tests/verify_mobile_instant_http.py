"""Exercise moving AUTO and one held Polyglot through the actual quarry command endpoint."""
import json
import socket
import tempfile
from pathlib import Path

from verify_polyglot_http import Character, EAST, XENO, edit_fixture, host


def main():
    with socket.socket() as port:
        port.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{port.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=host.PROJECT / "state/test-work", prefix="moving-auto-") as tmp:
        directory = Path(tmp)
        with host.serve(url, tmp):
            player = Character(url, "mobile-auto")

        def promote(state):
            career = state["careers"][player.id]
            career.update(selectedJobId="BLM", autoBattle=False)
            career["unlockedJobs"].append("BLM")
            career["qualifiedJobs"].append("BLM")
            career["unlockFlags"].extend(f"jobquest.{q}" for q in (66609,65886,65889,66610,66611,66612,66614,67215,67218,67219,68128))  # promoted BLM has done its job quests (sheet gates)
            career["progress"]["THM"]["level"] = 86

        edit_fixture(directory, promote)
        with host.serve(url, tmp):
            entered = player.command("enter", routeId="windcut.quarry", buildId="blm.thunder_weaver")
            run = entered["character"]["run"]["id"]
        edit_fixture(directory, lambda state: state["runs"][run]["abilities"].update({XENO: 1}))
        with host.serve(url, tmp):
            player.state()
            player.command("target", targetId=EAST)
            player.command("ability", abilityId="thm.blizzard", targetId=EAST)
            player.wait(lambda s: s["combat"]["actors"][0]["umbralIce"] > 0, "enter ice aspect")
            before = player.command("ability", abilityId="blm.amplifier")["combat"]
            actor = before["actors"][0]
            assert actor["polyglot"] == 1 and actor["instantCharges"] == 0
            boundary = max(e["sequence"] for e in before["events"])
            player.command("move", x=1, z=0)
            player.command("autocast", enabled=True)

            def spent(state):
                player.command("move", x=1, z=0)
                return any(e["sequence"] > boundary and e["kind"] == "cast-completed" and
                           e["abilityId"] == XENO for e in state["combat"]["events"])

            after = player.wait(spent, "moving Xenoglossy")["combat"]
            player.command("move", x=0, z=0)
            player.command("autocast", enabled=False)
            events = [e for e in after["events"] if e["sequence"] > boundary and e["actorId"] == player.id]
            action = next(e for e in events if e["kind"] == "cast-completed" and e["abilityId"] == XENO)
            blocked = {"caster.swiftcast", "blm.triplecast"}
            assert not any(e["kind"] == "utility-used" and e["abilityId"] in blocked for e in events)
            assert all(after["actors"][0]["abilityCooldowns"].get(k, 0) == actor["abilityCooldowns"].get(k, 0)
                       for k in blocked)
            assert after["actors"][0]["polyglot"] == 0 and after["actors"][0]["position"] != actor["position"]
            assert action["castStartedAt"] == action["resolvesAt"] and action["targetId"] == EAST
            evidence = dict(passed=True, route="windcut.quarry", fixture="Isolated level 86 BLM with Xenoglossy in the loadout",
                            encounter=after["encounterId"], positionBefore=actor["position"],
                            positionAfter=after["actors"][0]["position"], start=action["castStartedAt"],
                            end=action["resolvesAt"], sourceAction=action["sourceActionId"], target=action["targetId"],
                            polyglotBefore=1, polyglotAfter=0, swiftcastUsed=False, triplecastUsed=False)
            output = host.PROJECT / "evidence/combat/mobile-instant-quarry.json"
            output.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
            print(json.dumps(evidence))


if __name__ == "__main__":
    main()
