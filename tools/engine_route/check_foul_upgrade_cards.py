"""Earn Foul in the quarry at two permanent levels and verify the rendered draft cards."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile

import check_field_play as host
from check_aetherial_step import edit_fixture

sys.path.insert(0, str(host.PROJECT / "tests"))
from verify_polyglot_http import Character, EAST, FOUL


def observe(level, seed):
    audit_path = "data/jobs/blackmage-source-audit.json"
    audit = json.loads((host.PROJECT / audit_path).read_text("utf-8"))
    action = next(a for a in audit["actions"] if a["sourceActionId"] == 7422)
    trait = next(t for t in audit["traits"] if t["sourceTraitId"] == 461)
    assert action["timing"]["cast100ms"] == 20 and trait["sourceUnlockLevel"] == 80
    timing = dict(source=audit_path, action=7422, learnsAt=action["sourceUnlockLevel"],
                  cast100ms=action["timing"]["cast100ms"], trait=461, instantAt=trait["sourceUnlockLevel"],
                  traitName=trait["nameTc"])
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=host.PROJECT / "state/test-work", prefix=f"foul-card-{level}-") as tmp:
        directory = Path(tmp)
        with host.serve(url, tmp):
            player = Character(url, f"foul-card-{level}")

        def promote(state):
            career = state["careers"][player.id]
            career.update(selectedJobId="BLM", autoBattle=False)
            career["unlockedJobs"].append("BLM")
            career["qualifiedJobs"].append("BLM")
            career["unlockFlags"].append("jobquest.66609")
            career["progress"]["THM"]["level"] = level

        edit_fixture(directory, promote)
        with host.serve(url, tmp):
            run = player.command("enter", routeId="windcut.quarry", buildId="blm.thunder_weaver")["character"]["run"]
            assert run["permanentLevelAtEntry"] == level and run["level"] == 1 and not run["offers"]
            assert FOUL not in run["abilities"]
        edit_fixture(directory, lambda state: state["runs"][run["id"]].update(randomState=seed))
        with host.serve(url, tmp):
            player.state()
            player.command("ability", abilityId="thm.manaward")
            player.command("ability", abilityId="blm.triplecast")
            player.lower(EAST, 0)
            state = player.state()
            run = state["character"]["run"]
            defeats = [dict(enemy=e["targetId"], xp=e["amount"], tick=e["tick"]) for e in state["combat"]["events"]
                       if e["kind"] == "enemy-defeated"]
            assert sum(e["xp"] for e in defeats) >= 20 and run["pendingChoices"] > 0
            options = [o["abilityId"] for o in run["offers"]["options"]]
            assert FOUL in options, (level, seed, options)
            setup = directory / "fixture.json"
            setup.write_text(json.dumps(dict(url=url, id=player.id, token=player.token, level=level, seed=seed,
                                             earned=defeats, offerId=run["offers"]["id"], timing=timing)), encoding="utf-8")
            proc = subprocess.run([next((host.ENGINE / "godot").glob("*console.exe")), "--position", "-1750,-960",
                                   "--windowed", "--resolution", "1440x900", "--path",
                                   host.PROJECT / "src/Reimagined.Client", "--audio-driver", "Dummy",
                                   "--script", Path(__file__).with_suffix(".gd").resolve(), "--", setup],
                                  creationflags=subprocess.CREATE_NO_WINDOW, capture_output=True, timeout=80,
                                  env={**os.environ, "APPDATA": str(host.WORK / "client-user")})
            message = (proc.stdout + proc.stderr).decode("utf-8", "replace")
            print(message.strip(), flush=True)
            assert proc.returncode == 0 and "SCRIPT ERROR:" not in message, (level, message)


if __name__ == "__main__":
    observe(70, 19)
    observe(86, 19)
