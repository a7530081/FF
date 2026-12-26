"""Click earned rerolls and exclusions in a full and a narrow legal THM draft pool."""
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import uuid

import check_field_play as host
from check_field_flight import setup_career


def main():
    output = host.PROJECT / "state/test-work/draft-reroll-server"
    subprocess.run([host.DOTNET, "build", host.PROJECT / "src/Reimagined.Server/Reimagined.Server.csproj",
                    "--no-restore", "-c", "Release", "-o", output], check=True,
                   env={**os.environ, "DOTNET_ADD_GLOBAL_TOOLS_TO_PATH": "false", "DOTNET_CLI_HOME": str(host.ENGINE / "dotnet-home")})
    host.DLL = output / "Reimagined.Server.dll"
    runs_hash = hashlib.sha256((output / "Reimagined.Runs.dll").read_bytes()).hexdigest()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=host.PROJECT / "state/test-work", prefix="reroll-play-") as tmp:
        directory = Path(tmp)
        profiles = []
        with host.serve(url, directory):
            for level in (1, 17):
                token = host.req(url, "/api/session", {})["token"]
                career = host.req(url, "/api/characters", {"requestId": uuid.uuid4().hex, "jobId": "THM",
                                  "name": "重抽實測"}, token)["career"]
                profiles.append(dict(id=career["characterId"], token=token, level=level))
        setup_career(directory, profiles[1]["id"], lambda c: c["progress"]["THM"].update(level=17))
        with host.serve(url, directory):
            for profile in profiles:
                config = directory / "setup.json"
                config.write_text(json.dumps(dict(profile, url=url, runsSha256=runs_hash)), "utf-8")
                result = subprocess.run([next((host.ENGINE / "godot").glob("*console.exe")),
                                         "--windowed", "--position", "-1750,-960", "--resolution", "1440x900",
                                         "--audio-driver", "Dummy", "--path", host.PROJECT / "src/Reimagined.Client",
                                         "--log-file", host.PROJECT / f"state/test-work/draft-reroll-{profile['level']}.log",
                                         "--script", Path(__file__).with_suffix(".gd").resolve(), "--", config],
                                        timeout=100, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW,
                                        env={**os.environ, "APPDATA": str(host.WORK / "client-user")})
                log = (result.stdout + result.stderr).decode("utf-8", "replace")
                print(log.strip(), flush=True)
                assert result.returncode == 0 and "SCRIPT ERROR:" not in log, (profile["level"], log)


if __name__ == "__main__":
    main()
