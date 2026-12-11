"""Render the first Toto-Rak flower boss's first native Acid Mist in an actual run."""
import os
import argparse
from pathlib import Path
import socket
import subprocess
from tempfile import TemporaryDirectory

import check_field_play as local


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pod",action="store_true",help="Follow normal progression to the final encounter and verify its pod.")
    parser.add_argument("--server",type=Path)
    args=parser.parse_args()
    if args.server: local.DLL=args.server.resolve()
    script=Path(__file__).with_name("check_fleshy_pod.gd") if args.pod else Path(__file__).with_suffix(".gd")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    with TemporaryDirectory(dir=local.PROJECT/"state/test-work",prefix="acid-mist-") as folder, local.serve(url,folder):
        run=subprocess.run([next((local.ENGINE/"godot").glob("*console.exe")),"--audio-driver","Dummy","--position","-1750,-940",
            "--resolution","1440x900","--path",local.PROJECT/"src/Reimagined.Client",
            "--log-file",local.PROJECT/"state/test-work"/(script.stem+".log"),"--script",script.resolve(),"--",url],
            env={**os.environ,"APPDATA":str(local.WORK/"client-user")},creationflags=subprocess.CREATE_NO_WINDOW,capture_output=True,timeout=125)
        output=(run.stdout+run.stderr).decode("utf-8",errors="replace")
        if run.returncode or "SCRIPT ERROR" in output: raise RuntimeError(output[-3000:])


if __name__=="__main__": main()
