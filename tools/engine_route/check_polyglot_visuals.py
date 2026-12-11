"""Use a real earned quarry draft, native HUD button, authority and GPU for each Polyglot action."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

import check_field_play as host
from check_aetherial_step import edit_fixture

sys.path.insert(0, str(host.PROJECT/"tests"))
from verify_polyglot_http import Character, EAST, FOUL, FOREWATCH, XENO


def play(skill, render, diagnostics, hardcast=False):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url=f"http://127.0.0.1:{sock.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=host.PROJECT/"state/test-work",prefix="polyglot-gpu-") as tmp:
        directory=Path(tmp)
        with host.serve(url,tmp):
            player=Character(url,"hotbar-"+skill)
        def promote(state):
            career=state["careers"][player.id]
            career.update(selectedJobId="BLM",autoBattle=False)
            career["unlockedJobs"].append("BLM")
            career["qualifiedJobs"].append("BLM")
            career["unlockFlags"].append("jobquest.66609")
            career["progress"]["THM"]["level"]=70 if hardcast else 86
        edit_fixture(directory,promote)
        with host.serve(url,tmp):
            run=player.command("enter",routeId="windcut.quarry",buildId="blm.thunder_weaver")["character"]["run"]["id"]
        def draft(state):
            state["runs"][run]["randomState"]=19 if skill==FOUL else 4
            if hardcast:state["runs"][run]["abilities"][FOUL]=1
        edit_fixture(directory,draft)
        with host.serve(url,tmp):
            player.state()
            player.command("ability",abilityId="thm.manaward")
            if hardcast:
                player.command("ability",abilityId="thm.blizzard",targetId=EAST)
                until=time.monotonic()+42
                while time.monotonic()<until:
                    caster=player.state()["combat"]["actors"][0]
                    if caster["polyglot"]>0:break
                    assert caster["health"]>0
                    time.sleep(.2)
                assert caster["polyglot"]>0
            else:
                player.command("ability",abilityId="blm.triplecast")
                player.lower(EAST,0)
                player.select(skill)
            player.command("target",targetId=FOREWATCH)
            if not hardcast:player.command("ability",abilityId="blm.amplifier")
            settings=directory/"setup.json"
            settings.write_text(json.dumps({"url":url,"id":player.id,"token":player.token,
                "skill":skill,"target":FOREWATCH,"draft":player.draws,"layerDiagnostics":diagnostics,"hardcast":hardcast}),"utf-8")
            display=["--position","-1750,-980"] if render else ["--headless"]
            proc=subprocess.run([host.ENGINE/"godot/Godot_v4.7.2-stable_win64_console.exe",*display,
                "--path",host.PROJECT/"src/Reimagined.Client","--audio-driver","Dummy","--script",
                Path(__file__).with_suffix(".gd"),"--",settings],env={**os.environ,"APPDATA":str(host.WORK/"client-user")},
                creationflags=subprocess.CREATE_NO_WINDOW,capture_output=True,timeout=60)
            message=(proc.stdout+proc.stderr).decode("utf-8","replace")
            print(message.strip(),flush=True)
            if proc.returncode or "SCRIPT ERROR:" in message: raise RuntimeError(skill)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render",action="store_true")
    parser.add_argument("--skill",choices=(FOUL,XENO))
    parser.add_argument("--layers",action="store_true",help="Isolate individual original-layer renders in the local test-work cache.")
    parser.add_argument("--hardcast",action="store_true",help="Verify level-70 Foul with no free instant-cast charges.")
    options=parser.parse_args()
    for skill in ([FOUL] if options.hardcast else [options.skill] if options.skill else [FOUL,XENO]):
        play(skill,options.render,options.layers,options.hardcast)
