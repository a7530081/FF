"""Exercise the town armoury and field mount collection on an isolated character."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import uuid

import check_field_play as field


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mount-notebook", action="store_true", help="Exercise the native mount collection and favorites.")
    parser.add_argument("--mount-transitions", action="store_true", help="Record the field mount call, boarding and passenger poses.")
    args = parser.parse_args()
    ui_check = Path(__file__).with_name("check_mount_notebook.gd") if args.mount_notebook else Path(__file__).with_suffix(".gd")
    if args.mount_transitions: ui_check = Path(__file__).with_name("check_mount_transitions.gd")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=field.PROJECT/"state/test-work") as temp:
        with field.serve(url, temp):
            token = field.req(url, "/api/session", {})["token"]
            career = field.req(url, "/api/characters", {"requestId": uuid.uuid4().hex,
                "name": "收藏測試員", "jobId": "THM"}, token)["career"]
        save = Path(temp)/"careers.json"
        envelope = json.loads(save.read_text("utf-8-sig"))
        assert hashlib.sha256(envelope["payload"].encode()).hexdigest().upper() == envelope["sha256"]
        profiles = json.loads(envelope["payload"])
        character = career["characterId"]
        profile = profiles["careers"][character]
        profile["ownedEquipment"].append("item.2655.d5")
        mounts = json.loads((field.PROJECT/"config/travel/mounts.json").read_text("utf-8"))["mounts"]
        profile["mainScenario"]["completedQuestIds"] = [m["unlockQuestId"] for m in mounts]
        envelope["payload"] = json.dumps(profiles, ensure_ascii=False)
        envelope["sha256"] = hashlib.sha256(envelope["payload"].encode()).hexdigest().upper()
        save.write_text(json.dumps(envelope, ensure_ascii=False), "utf-8")
        fixture = Path(temp)/"client.json"
        fixture.write_text(json.dumps(dict(url=url, token=token, character=character, frames=temp)), "utf-8")
        with field.serve(url, temp):
            subprocess.run([field.ENGINE/"godot/Godot_v4.7.2-stable_win64_console.exe",
                "--position", "-1780,-960", "--audio-driver", "Dummy", "--path", field.PROJECT/"src/Reimagined.Client",
                "--script", ui_check, "--", fixture], check=True, timeout=180,
                env={**os.environ,"APPDATA":str(field.WORK/"client-user")}, creationflags=subprocess.CREATE_NO_WINDOW)
        if args.mount_transitions:
            from PIL import Image
            report = field.PROJECT/"evidence/client/travel/mount-transitions"
            records = json.loads((report/"check.json").read_text("utf-8"))
            for name in records["films"]:
                record = records["scenarios"][name]
                photos = [Image.open(Path(temp)/f'{name}-{i:03}.png').convert("RGB") for i in range(len(record))]
                gaps = [max(20,b["ms"]-a["ms"]) for a,b in zip(record,record[1:])] + [350]
                photos[0].save(report/(name+".webp"), save_all=True, append_images=photos[1:], duration=gaps,
                               loop=0, quality=86, method=4)


if __name__ == "__main__":
    main()
