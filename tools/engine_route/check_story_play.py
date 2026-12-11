"""Run the Godot journal, quest hand-in and excerpt checks with an isolated local save."""
import argparse
import os
import socket
import subprocess
import tempfile
from pathlib import Path

import check_field_play as service
from check_field_play import ENGINE, PROJECT, WORK, serve


def run_client_check(prefix, script, description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--render", action="store_true", help="Capture the live game viewport.")
    parser.add_argument("--server", type=Path, help="Use a separate local server build.")
    args = parser.parse_args()
    if args.server: service.DLL=args.server.resolve()
    godot = next((ENGINE / "godot").glob("*console.exe"))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    directory = PROJECT / "state/test-work"
    directory.mkdir(parents=True, exist_ok=True)
    output_log = directory / (prefix + ("-gpu.log" if args.render else "-check.log"))
    display = ["--windowed", "--resolution", "1440x900", "--audio-driver", "Dummy"] if args.render else ["--headless"]
    with tempfile.TemporaryDirectory(dir=directory, prefix=prefix+"-") as save, serve(url, save):
        subprocess.run(
            [godot, *display, "--log-file", output_log, "--path", PROJECT / "src/Reimagined.Client",
             "--script", script, "--", "--authority=" + url],
            check=True, env={**os.environ, "APPDATA": str(WORK / "client-user")},
        )


if __name__ == "__main__":
    run_client_check("story-client", Path(__file__).with_name("check_story_client.gd").resolve(), __doc__)
