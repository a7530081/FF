"""Capture original TC enemy names in the actual quarry and outdoor duty UI."""
import argparse
import json
import os
import socket
import subprocess
import tempfile
import time
from pathlib import Path
from uuid import uuid4
import check_field_play as host
from check_aetherial_step import edit_fixture

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server",type=Path,default=host.DLL)
    parser.add_argument("--render",action="store_true")
    args=parser.parse_args();host.DLL=args.server.resolve()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0));url=f"http://127.0.0.1:{sock.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=host.PROJECT/"state/test-work",prefix="tc-enemy-names-") as tmp:
        save=Path(tmp)
        with host.serve(url,save):
            session=host.req(url,"/api/session",{})
            char=host.req(url,"/api/characters",{"name":"石場訪客","requestId":uuid4().hex,"jobId":"THM"},session["token"])["career"]["characterId"]
            def cmd(kind,arguments=None):
                r=host.req(url,"/api/command",dict(characterId=char,requestId=uuid4().hex,kind=kind,args=arguments or {}),session["token"])
                assert r.get("accepted"),r.get("reason")
                return r["state"]
            state=cmd("field-horde-teleport",{"buildId":"thm.foundation"})
            deadline=time.monotonic()+125
            while state["character"]["run"]["phase"]=="active" and time.monotonic()<deadline:
                time.sleep(.3)
                state=host.req(url,"/api/state?characterId="+char,token=session["token"])
            assert state["character"]["run"]["phase"]=="completed"
            cmd("settle")
        def eligible(store):
            for c in store["careers"].values():
                c["progress"][c["selectedJobId"]]["level"]=10
            store["careers"][char]["autoBattle"]=False
        edit_fixture(save,eligible)
        private=save/"local-test.json"
        private.write_text(json.dumps(dict(url=url,id=char,token=session["token"])),encoding="utf-8")
        out=host.PROJECT/"evidence/client/enemy-names";out.mkdir(parents=True,exist_ok=True)
        log=host.PROJECT/"state/test-work/enemy-names-client.log"
        with host.serve(url,save),log.open("w",encoding="utf-8") as logs:
            display=["--windowed","--resolution","1440x900"] if args.render else ["--headless"]
            result=subprocess.run([next((host.ENGINE/"godot").glob("*console.exe")),*display,"--audio-driver","Dummy","--path",host.PROJECT/"src/Reimagined.Client",
                "--script",Path(__file__).with_suffix(".gd").resolve(),"--",private],stdout=logs,stderr=subprocess.STDOUT,timeout=230,
                env={**os.environ,"APPDATA":str(host.WORK/"client-user")},creationflags=subprocess.CREATE_NO_WINDOW)
        content=log.read_text("utf-8",errors="replace")
        if result.returncode or "SCRIPT ERROR" in content:raise RuntimeError(content[-2600:])
        print("TC enemy names verified on the target, focus, list and nameplates.")

if __name__=="__main__":main()
