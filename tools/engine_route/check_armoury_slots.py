"""Exercise each gear tab and a machinist weapon through the rendered town chest."""
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import uuid

import check_field_play as field
from check_field_flight import setup_career


def main():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    catalog = json.loads((field.PROJECT / "data/jobs/quest-rewards.json").read_text("utf-8"))
    examples = {}
    for item in catalog["nativeItems"]:
        slot = item.get("slot")
        if slot and slot != "soul":
            examples.setdefault(slot, item["id"])
    examples.update(head="item.2655.d5", weapon="item.10462", accessory="field.nightwatch-band")
    with tempfile.TemporaryDirectory(dir=field.PROJECT / "state/test-work", prefix="armoury-") as temp:
        directory = Path(temp)
        with field.serve(url, directory):
            token = field.req(url, "/api/session", {})["token"]
            character = field.req(url, "/api/characters", {"requestId": uuid.uuid4().hex,
                                  "name": "兵裝庫試用員", "jobId": "THM"}, token)["career"]["characterId"]

        def add_fixture_gear(profile):
            for key in ("ownedEquipment", "wardrobe"):
                profile[key] = sorted(set(profile[key]) | set(examples.values()))

        setup_career(directory, character, add_fixture_gear)
        fixture = directory / "fixture.json"
        fixture.write_text(json.dumps(dict(url=url, token=token, character=character, items=examples)), "utf-8")
        with field.serve(url, directory):
            subprocess.run([next((field.ENGINE / "godot").glob("*console.exe")), "--windowed",
                            "--position", "-1780,-960", "--resolution", "1440x900", "--audio-driver", "Dummy",
                            "--path", field.PROJECT / "src/Reimagined.Client",
                            "--script", Path(__file__).with_suffix(".gd").resolve(), "--", fixture],
                           check=True, timeout=120, creationflags=subprocess.CREATE_NO_WINDOW,
                           env={**os.environ, "APPDATA": str(field.WORK / "client-user")})


if __name__ == "__main__":
    main()
