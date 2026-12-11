"""Render four playable job scenes and check every native face and hair binding per identity."""
import argparse
import os
import subprocess
from prepare_mounts import PROJECT, ENGINE


def verify(row):
    tmp=PROJECT/"state/test-work"
    home=tmp/f"race-gpu-{row}"
    home.mkdir(parents=True,exist_ok=True)
    args=[next((ENGINE/"godot").glob("*console.exe")),"--audio-driver","Dummy","--position","-1800,-940",
          "--resolution","900x700","--log-file",tmp/f"race-{row}-render.log","--path",PROJECT/"src/Reimagined.Client",
          "--script",PROJECT/"tools/engine_route/NativeActor/check_player_race.gd","--",str(row)]
    result=subprocess.run(args,env={**os.environ,"APPDATA":str(home)},creationflags=subprocess.CREATE_NO_WINDOW,
        capture_output=True,timeout=100)
    if result.returncode or b"SCRIPT ERROR" in result.stdout+result.stderr:
        raise RuntimeError(f"Creation menu {row}: "+(result.stdout+result.stderr).decode("utf-8",errors="replace")[-1400:])
    print(f"Menu {row} four job renders passed",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rows",nargs="+",type=int)
    for row in parser.parse_args().rows:verify(row)
