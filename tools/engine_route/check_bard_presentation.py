"""Use two independently authenticated quarry clients to observe the same Ballad and Bloodletter."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time
import uuid

import check_field_play as host
from check_aetherial_step import edit_fixture


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render",action="store_true")
    parser.add_argument("--server",type=Path)
    parser.add_argument("--paean",action="store_true",help="Test the Lv35 single-ally presentation instead")
    args=parser.parse_args()
    if args.server: host.DLL=args.server.resolve()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        url="http://127.0.0.1:"+str(sock.getsockname()[1])
    with tempfile.TemporaryDirectory(dir=host.PROJECT/"state/test-work",prefix="bard-party-") as temp:
        folder=Path(temp)
        users={}
        with host.serve(url,folder):
            for role,job,name in [("bard","ARC","詩弦"),("peer","CNJ","聽泉")]:
                token=host.req(url,"/api/session",{})["token"]
                view=host.req(url,"/api/characters",{"requestId":uuid.uuid4().hex,"jobId":job,"name":name},token)
                users[role]={"id":view["career"]["characterId"],"token":token}
        def prepare(save):
            for role,base in [("bard","ARC"),("peer","CNJ")]:
                career=save["careers"][users[role]["id"]]
                career["progress"][base]["level"]=35 if args.paean else 30
                career["autoBattle"]=False
                if role=="bard":
                    career.update(selectedJobId="BRD")
                    career["qualifiedJobs"].append("BRD")
                    career["unlockedJobs"].append("BRD")
                    career["unlockFlags"].append("jobquest.66621")
                    if args.paean: career["unlockFlags"].append("jobquest.66622")
        edit_fixture(folder,prepare)

        def command(role,kind,**inputs):
            user=users[role]
            res=host.req(url,"/api/command",{"requestId":uuid.uuid4().hex,"characterId":user["id"],"kind":kind,"args":inputs},user["token"])
            assert res["accepted"],(role,kind,res.get("reason"))
            return res["state"]

        with host.serve(url,folder):
            leader=command("bard","enter",routeId="windcut.quarry",buildId="brd.foundation")
            command("peer","party-join",partyId=leader["partyId"],buildId="cnj.foundation")
            for role in users: command(role,"autocast",enabled=False)
            if args.paean:
                command("peer","move",x=1,z=0)
                time.sleep(.85)
                command("peer","move",x=0,z=0)
            state=command("bard","target",targetId="quarry-forewatch")
            bard=next(a for a in state["combat"]["actors"] if a["id"]==users["bard"]["id"])
            assert bard["jobWeaponReady"] and {"brd.mages_ballad","arc.bloodletter"} <= set(bard["abilities"]),bard
            if args.paean: assert "brd.wardens_paean" in bard["abilities"],bard
            entrance_script=Path(__file__).with_name("check_paean_presentation.gd") if args.paean else Path(__file__).with_suffix(".gd")
            def run(role):
                user=users[role]
                setup=folder/(role+".json")
                setup.write_text(json.dumps({"url":url,"view":role,**user,"bard":users["bard"]["id"],"peer":users["peer"]["id"],
                    "ready":str(folder/"peer-ready"),"frames":str(folder)}),"utf-8")
                display=["--position","-1750,-980"] if args.render else ["--headless"]
                command=[host.ENGINE/"godot/Godot_v4.7.2-stable_win64_console.exe",*display,"--path",host.PROJECT/"src/Reimagined.Client",
                    "--audio-driver","Dummy","--log-file",folder/(role+".log"),"--script",entrance_script,"--",setup,"--weapon-check"]
                proc=subprocess.run(command,env={**os.environ,"APPDATA":str(host.WORK/"client-user")},capture_output=True,
                                   creationflags=subprocess.CREATE_NO_WINDOW,timeout=100)
                log=(proc.stdout+proc.stderr).decode("utf-8","replace")
                print(role,log.strip(),flush=True)
                return proc.returncode==0 and "SCRIPT ERROR:" not in log
            with ThreadPoolExecutor(max_workers=2) as pool:
                results=list(pool.map(run,["peer","bard"]))
            assert all(results),results
            if args.render and not args.paean:
                from PIL import Image
                frames=sorted(folder.glob("performance-*.png"))
                assert len(frames)>=14,len(frames)
                times=[int(f.stem.split("-")[1]) for f in frames]
                pictures=[]
                for frame in frames:
                    with Image.open(frame) as image:pictures.append(image.convert("RGB"))
                pictures[0].save(host.PROJECT/"evidence/client/bard/performance.webp",save_all=True,append_images=pictures[1:],
                                 duration=[b-a for a,b in zip(times,times[1:])]+[170],loop=0,quality=82,method=4)
    out=host.PROJECT/"evidence/client/bard"
    if args.paean: out=out/"paean"
    self_view=json.loads((out/"bard.json").read_text("utf-8"))
    peer_view=json.loads((out/"peer.json").read_text("utf-8"))
    assert self_view["instances"]==peer_view["instances"] and len(self_view["instances"])==(1 if args.paean else 2)
    print("Both clients saw the same authoritative action instances.")


if __name__=="__main__":
    main()
