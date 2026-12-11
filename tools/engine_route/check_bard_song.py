"""Render the native Bard promotion journal and song gauge in a mixed two-owner duty."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
from uuid import uuid4
import check_field_play as host

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server",type=Path,default=host.DLL)
    parser.add_argument("--seed",type=Path,default=host.PROJECT/"tests/Reimagined.JobQuests.Checks/bin/Release/net8.0/Reimagined.JobQuests.Checks.dll")
    parser.add_argument("--render",action="store_true")
    args=parser.parse_args()
    host.DLL=args.server.resolve()
    with socket.socket() as socket_:
        socket_.bind(("127.0.0.1",0));url=f"http://127.0.0.1:{socket_.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=host.PROJECT/"state/test-work",prefix="brd-journal-") as tmp:
        save=Path(tmp)
        with host.serve(url,save):
            people=[]
            for job,name in [("ARC","林間弦歌"),("CNJ","青葉")]:
                session=host.req(url,"/api/session",{})
                character=host.req(url,"/api/characters",dict(jobId=job,name=name,requestId=uuid4().hex),session["token"])
                people.append(dict(id=character["career"]["characterId"],token=session["token"],owner=session["ownerId"]))
        subprocess.run([host.DOTNET,args.seed.resolve(),host.PROJECT,"seed",save/"careers.json",people[0]["owner"],people[0]["id"],"BRD"],check=True)
        private=save/"local-test.json"
        private.write_text(json.dumps(dict(url=url,people=people)),encoding="utf-8")
        out=host.PROJECT/"evidence/client/bard"
        out.mkdir(parents=True,exist_ok=True)
        log=host.PROJECT/"state/test-work/bard-song/client.log"
        log.parent.mkdir(parents=True,exist_ok=True)
        with host.serve(url,save):
            display=["--windowed","--resolution","1440x900"] if args.render else ["--headless"]
            with log.open("w",encoding="utf-8") as file:
                result=subprocess.run([next((host.ENGINE/"godot").glob("*console.exe")),*display,"--audio-driver","Dummy",
                    "--path",host.PROJECT/"src/Reimagined.Client","--script",Path(__file__).with_suffix(".gd").resolve(),
                    "--",private],stdout=file,stderr=subprocess.STDOUT,timeout=110,
                    env={**os.environ,"APPDATA":str(host.WORK/"client-user")},creationflags=subprocess.CREATE_NO_WINDOW)
        logtext=log.read_text("utf-8",errors="replace")
        if result.returncode or "SCRIPT ERROR" in logtext:raise RuntimeError(logtext[-3500:])
        print("Bard journal and mixed-party song passed.")

if __name__=="__main__": main()
