"""Check the field link group against the live wave and exercise normal Godot targeting."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile

import check_field_play as host
from check_field_contact import Traveler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", type=Path)
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()
    if args.server:
        host.DLL = args.server.resolve()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=host.PROJECT / "state/test-work", prefix="field-links-") as temp, host.serve(url, temp):
        membership = []
        for zone, job in ((134, "MRD"), (140, "THM"), (148, "CNJ")):
            traveler = Traveler(url, zone, job)
            view = traveler.enter()["field"]
            preview = view["group"]
            members = preview["members"]
            assert len(members) == 3 and len([t for t in view["targets"] if not t["manualOnly"]]) == 3
            assert len({member["id"] for member in members}) == 3
            actual = traveler.cmd("field-horde", {"buildId": traveler.build})["combat"]
            assert actual["encounterId"] == preview["encounterId"]
            keys = ("id", "name", "nativeModelPath", "nativeMaterialVariant", "modelScale", "maxHealth")
            assert [[row[key] for key in keys] for row in members] == [[row[key] for key in keys] for row in actual["enemies"]]
            assert all(row["health"] == row["maxHealth"] for row in members)
            singles = []
            for index in (0, 1):
                solo = Traveler(url, zone, job)
                normal = solo.enter()["field"]["targets"][index]
                if index == 1:
                    solo.walk(4, 4)
                independent = solo.cmd("field-hunt", {"buildId": solo.build, "index": index})["combat"]["enemies"]
                assert len(independent) == 1 and independent[0]["id"] not in {m["id"] for m in members}
                details = normal["preview"]
                assert all(details[k] == independent[0][k] for k in ("id", "name", "maxHealth"))
                assert details["health"] == details["maxHealth"]
                singles.append(details)
            membership.append({"territoryId": zone, "encounterId": actual["encounterId"],
                               "groupMembers": [{k:m[k] for k in ("id","name","maxHealth")} for m in members], "wildEnemies": singles})
        traveler = Traveler(url, 140, "THM")
        traveler.enter()
        traveler.walk(-4.6, 5.2)
        fixture = Path(temp) / "client.json"
        fixture.write_text(json.dumps({"baseUrl": url, "token": traveler.token, "characterId": traveler.id}), "utf-8")
        display = ["--position", "-1750,-960"] if args.render else ["--headless"]
        app = host.ENGINE / "godot/Godot_v4.7.2-stable_win64_console.exe"
        script = Path(__file__).with_name("check_field_links.gd")
        game = subprocess.run([app, *display, "--audio-driver", "Dummy", "--path", host.PROJECT / "src/Reimagined.Client",
                               "--script", script, "--", fixture], capture_output=True, timeout=85,
                              env={**os.environ, "APPDATA": str(host.WORK / "client-user")}, creationflags=subprocess.CREATE_NO_WINDOW)
        log = (game.stdout + game.stderr).decode("utf-8", errors="replace")
        print(log[-3500:])
        if game.returncode or "SCRIPT ERROR" in log:
            raise RuntimeError("Field link interaction failed")
        evidence = host.PROJECT / "evidence/client/field/aggro-groups.json"
        evidence.write_text(json.dumps({"passed": True, "regions": membership}, ensure_ascii=False, indent=2) + "\n", "utf-8")


if __name__ == "__main__":
    main()
