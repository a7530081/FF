"""Enter a real town route and compare the three BLM selections to their resulting authority loadouts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
from urllib.error import HTTPError
from urllib.request import Request,urlopen

import check_field_play as host
from check_aetherial_step import edit_fixture
sys.path.insert(0,str(host.PROJECT/"tests"))
from verify_polyglot_http import Character


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server",type=Path)
    parser.add_argument("--render",action="store_true")
    args=parser.parse_args()
    if args.server:host.DLL=args.server.resolve()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        url=f"http://127.0.0.1:{sock.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=host.PROJECT/"state/test-work",prefix="builds-town-") as tmp:
        directory=Path(tmp)
        with host.serve(url,tmp):
            players=[Character(url,name) for name in ("astral","umbral","thunder")]
        settings=[]
        for player,level,build in zip(players,[30,58,100],["blm.astral_artillery","blm.umbral_tempest","blm.thunder_weaver"]):
            settings.append(dict(id=player.id,token=player.token,level=level,build=build))
        def promote(state):
            for row in settings:
                career=state["careers"][row["id"]]
                career.update(selectedJobId="BLM",autoBattle=False)
                career["unlockedJobs"].append("BLM")
                career["qualifiedJobs"].append("BLM")
                career["unlockFlags"].append("jobquest.66609")
                career["progress"]["THM"]["level"]=row["level"]
        edit_fixture(directory,promote)
        with host.serve(url,tmp):
            def checksum():return hashlib.sha256((directory/"careers.json").read_bytes()).hexdigest()
            before=checksum()
            for row in settings:
                query="/api/build-previews?routeId=windcut.quarry&characterId="+row["id"]
                data=host.req(url,query,token=row["token"])
                assert len(data)==3 and "thm.blizzard" in data[row["build"]]
            target=url+"/api/build-previews?routeId=windcut.quarry&characterId="+players[0].id
            for token,expected in [(None,401),(players[1].token,403)]:
                try:
                    with urlopen(Request(target,headers={"Authorization":"Bearer "+token} if token else {})):
                        raise AssertionError("Preview accepted incorrect owner")
                except HTTPError as err:assert err.code==expected,err
            assert checksum()==before,"Opening previews modified the character save"
            fixture=directory/"check.json"
            fixture.write_text(json.dumps(dict(url=url,players=settings)),encoding="utf8")
            display=["--position","-1750,-980"] if args.render else ["--headless"]
            work=host.PROJECT/"state/test-work/build-preview"
            work.mkdir(parents=True,exist_ok=True)
            result=subprocess.run([host.ENGINE/"godot/Godot_v4.7.2-stable_win64_console.exe",*display,
                "--path",host.PROJECT/"src/Reimagined.Client","--audio-driver","Dummy","--log-file",work/"godot.log",
                "--script",Path(__file__).with_suffix(".gd"),"--",fixture],capture_output=True,timeout=140,
                env={**os.environ,"APPDATA":str(host.WORK/"client-user")},creationflags=subprocess.CREATE_NO_WINDOW)
            msg=(result.stdout+result.stderr).decode("utf8","replace")
            print(msg)
            if result.returncode or "SCRIPT ERROR" in msg:raise SystemExit(1)
            evidence=host.PROJECT/"evidence/client/builds/check.json"
            data=json.loads(evidence.read_text("utf8"))
            data["authorityAccess"]={"sameOwner":"accepted","otherOwner":403,"missingBearer":401,"previewKeptSaveHash":True}
            evidence.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding="utf8")


if __name__=="__main__":
    main()
