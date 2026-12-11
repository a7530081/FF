"""Open a duty at its normal town NPC in a disposable local save, then record the client."""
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
    parser.add_argument("route")
    parser.add_argument("--server", type=Path, required=True)
    parser.add_argument("--seconds", type=int, default=55)
    parser.add_argument("--level", type=int, default=15)
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()
    host.DLL = args.server.resolve()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=host.PROJECT/"state/test-work", prefix="encounter-entry-") as tmp:
        folder = Path(tmp)
        with host.serve(url,tmp):
            token = host.req(url,"/api/session",{})["token"]
            character = host.req(url,"/api/characters",{"requestId":uuid.uuid4().hex,
                "jobId":"THM","name":"星河"}, token)["career"]["characterId"]
        def level(state):
            state["careers"][character]["progress"]["THM"]["level"] = args.level
        edit_fixture(folder, level)
        settings = folder/"entry.json"
        settings.write_text(json.dumps(dict(url=url,token=token,id=character,route=args.route,
            seconds=args.seconds)),encoding="utf8")
        display = ["--position","-1750,-980"] if args.render else ["--headless"]
        with host.serve(url,tmp):
            cmd = [host.ENGINE/"godot/Godot_v4.7.2-stable_win64_console.exe",*display,
                "--path",host.PROJECT/"src/Reimagined.Client","--audio-driver","Dummy",
                "--script",Path(__file__).with_suffix(".gd"),"--",settings]
            result = subprocess.run(cmd,capture_output=True,timeout=args.seconds+90,
                env={**os.environ,"APPDATA":str(host.WORK/"client-user")},creationflags=subprocess.CREATE_NO_WINDOW)
            log = (result.stdout+result.stderr).decode("utf8",errors="replace")
            print(log[-3000:])
            if result.returncode or "SCRIPT ERROR" in log:
                raise SystemExit(1)


if __name__ == "__main__":
    main()
