"""Run a real Godot hotbar against a disposable high-level BLM quarry save."""
import argparse
import json
import os
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import check_field_play as host
from check_aetherial_step import edit_fixture

sys.path.insert(0, str(host.PROJECT / "tests"))
from verify_polyglot_http import Character


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", type=Path)
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()
    if args.server:
        host.DLL = args.server.resolve()
    with socket.socket() as port:
        port.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{port.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=host.PROJECT / "state/test-work", prefix="hotbar-mp-") as tmp:
        directory = Path(tmp)
        with host.serve(url, tmp):
            player = Character(url,"mp-hotbar")
        def promote(state):
            career = state["careers"][player.id]
            career.update(selectedJobId="BLM", autoBattle=False)
            career["unlockedJobs"].append("BLM")
            career["qualifiedJobs"].append("BLM")
            career["unlockFlags"].append("jobquest.66609")
            career["progress"]["THM"]["level"] = 100
        edit_fixture(directory, promote)
        with host.serve(url,tmp):
            entered = player.command("enter",routeId="windcut.quarry",buildId="blm.thunder_weaver")
            run = entered["character"]["run"]["id"]
        def loadout(state):
            state["runs"][run]["abilities"].update({"thm.fire":1,"blm.freeze":1,"blm.flare":1,"blm.despair":1})
        edit_fixture(directory,loadout)
        with host.serve(url,tmp):
            assert player.state()["combat"]["actors"][0]["skillManaCosts"]["thm.fire"]==800
            cfg = directory / "test.json"
            cfg.write_text(json.dumps(dict(url=url,id=player.id,token=player.token)),encoding="utf-8")
            display = ["--position","-1750,-980"] if args.render else ["--headless"]
            log_path=host.PROJECT / "state/test-work/hotbar-mp" / "godot.log"
            log_path.parent.mkdir(parents=True,exist_ok=True)
            result = subprocess.run([host.ENGINE / "godot/Godot_v4.7.2-stable_win64_console.exe",*display,
                "--path",host.PROJECT / "src/Reimagined.Client","--audio-driver","Dummy","--log-file",log_path,"--script",
                Path(__file__).with_suffix(".gd"),"--",cfg],env={**os.environ,"APPDATA":str(host.WORK / "client-user")},
                creationflags=subprocess.CREATE_NO_WINDOW,capture_output=True,timeout=100)
            log = (result.stdout+result.stderr).decode("utf-8","replace")
            print(log)
            if result.returncode or "SCRIPT ERROR" in log:
                raise SystemExit(1)


if __name__ == "__main__":
    main()
