"""Drive a real quarry entry and click the native Overpower button on a disposable level-10 Marauder."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import uuid

import check_field_play as host
from check_aetherial_step import edit_fixture


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--server", type=Path)
    args = parser.parse_args()
    if args.server:
        host.DLL = args.server.resolve()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = "http://127.0.0.1:" + str(sock.getsockname()[1])
    with tempfile.TemporaryDirectory(dir=host.PROJECT / "state/test-work", prefix="overpower-client-") as tmp:
        folder = Path(tmp)
        with host.serve(url, folder):
            token = host.req(url, "/api/session", {})["token"]
            cid = host.req(url, "/api/characters", {"requestId": uuid.uuid4().hex, "jobId": "MRD", "name": "斧影"}, token)["career"]["characterId"]

        def unlock(state):
            career = state["careers"][cid]
            career["progress"]["MRD"]["level"] = 10
            career["autoBattle"] = False

        edit_fixture(folder, unlock)

        def command(kind, **inputs):
            response = host.req(url, "/api/command", {"kind": kind, "requestId": uuid.uuid4().hex, "args": inputs, "characterId": cid}, token)
            assert response["accepted"], (kind, response.get("reason"))
            return response["state"]

        with host.serve(url, folder):
            command("enter", routeId="windcut.quarry", buildId="mrd.foundation")
            command("autocast", enabled=False)
            command("target", targetId="quarry-scrambler-east")
            settings = folder / "local.json"
            settings.write_text(json.dumps({"url": url, "id": cid, "token": token, "frames": str(folder)}), "utf-8")
            display = ["--position", "-1750,-980"] if args.render else ["--headless"]
            proc = subprocess.run([host.ENGINE / "godot/Godot_v4.7.2-stable_win64_console.exe", *display,
                                   "--path", host.PROJECT / "src/Reimagined.Client", "--audio-driver", "Dummy",
                                   "--script", Path(__file__).with_suffix(".gd"), "--", settings, "--weapon-check"],
                                  env={**os.environ, "APPDATA": str(host.WORK / "client-user")}, timeout=65,
                                  creationflags=subprocess.CREATE_NO_WINDOW, capture_output=True)
            output = (proc.stdout + proc.stderr).decode("utf-8", "replace")
            print(output.strip())
            if proc.returncode or "SCRIPT ERROR:" in output:
                raise RuntimeError("Overpower client check failed.")
            if args.render:
                from PIL import Image
                snapshots = sorted(folder.glob("swing-*.png"))
                assert len(snapshots) >= 8, len(snapshots)
                times = [int(p.stem.split("-")[1]) for p in snapshots]
                images = []
                for path in snapshots:
                    with Image.open(path) as frame:
                        images.append(frame.convert("RGB"))
                duration = [later - earlier for earlier, later in zip(times, times[1:])] + [180]
                images[0].save(host.PROJECT / "evidence/client/overpower/cast.webp", save_all=True,
                               append_images=images[1:], duration=duration, loop=0, quality=83, method=4)


if __name__ == "__main__":
    main()
