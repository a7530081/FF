"""Run three level-30 BLM builds through the real quarry with Blizzard and the same Thunder draft."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time
import uuid
import check_field_play as service
from check_aetherial_step import edit_fixture


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server",type=Path)
    parser.add_argument("--before",action="store_true",help="Verify the former missing refresh on a pre-fix binary.")
    parser.add_argument("--render",action="store_true")
    args=parser.parse_args()
    if args.server:service.DLL=args.server.resolve()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        url=f"http://127.0.0.1:{sock.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=service.PROJECT/"state/test-work",prefix="thunder-rotation-") as tmp:
        directory=Path(tmp)
        with service.serve(url,tmp):
            token=service.req(url,"/api/session",{})["token"]
            chars={}
            careers=[("blm.astral_artillery","星夜"),("blm.umbral_tempest","冰雨"),("blm.thunder_weaver","雷音")]
            if args.render:careers.append(("blm.thunder_weaver:client","雲影"))
            for build,name in careers:
                chars[build]=service.req(url,"/api/characters",{"requestId":uuid.uuid4().hex,"jobId":"THM","name":name},token)["career"]["characterId"]
        def promote(state):
            for id in chars.values():
                career=state["careers"][id]
                career.update(selectedJobId="BLM",autoBattle=False)
                career["qualifiedJobs"].append("BLM")
                career["unlockedJobs"].append("BLM")
                career["unlockFlags"].append("jobquest.66609")
                career["progress"]["THM"]["level"]=30
        edit_fixture(directory,promote)
        def command(id,kind,**fields):
            response=service.req(url,"/api/command",{"requestId":uuid.uuid4().hex,"characterId":id,"kind":kind,"args":fields},token)
            assert response.get("accepted"), (kind,response.get("reason",response.get("error")))
            return response["state"]
        with service.serve(url,tmp):
            runs={id:command(id,"enter",buildId=build.split(":")[0],routeId="windcut.quarry")["character"]["run"]["id"] for build,id in chars.items()}
        def offer(state):
            for run_id in runs.values():
                run=state["runs"][run_id]
                run.update(level=2,pendingChoices=1,offers={"id":"thunder-test-offer","runLevel":2,
                    "options":[{"abilityId":"thm.thunder","replacementRequired":False,"replaceableAbilityIds":[]}]})
        edit_fixture(directory,offer)
        profiles={}
        with service.serve(url,tmp):
            for build,id in chars.items():
                if build.endswith(":client"):continue
                state=service.req(url,f"/api/state?characterId={id}",token=token)
                state=command(id,"select",offerId="thunder-test-offer",abilityId="thm.thunder")
                abilities=state["character"]["run"]["abilities"]
                assert "thm.fire" not in abilities and "blm.fire_shift" not in abilities and "thm.transpose" in abilities
                assert len(state["combat"]["actors"])==1
                command(id,"autocast",enabled=True)
            child=None
            if args.render:
                fixture=directory/"ui.json"
                fixture.write_text(json.dumps({"url":url,"token":token,"id":chars["blm.thunder_weaver:client"]}),encoding="utf-8")
                child=subprocess.Popen([next((service.ENGINE/"godot").glob("*console.exe")),"--position","-1750,-960","--resolution","1440x900",
                    "--audio-driver","Dummy","--path",service.PROJECT/"src/Reimagined.Client","--script",Path(__file__).with_suffix(".gd"),"--",fixture],
                    cwd=service.PROJECT,env={**os.environ,"APPDATA":str(service.PROJECT/"state/test-work/thunder-hud-user")},stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                    creationflags=subprocess.CREATE_NO_WINDOW)
            try:
                deadline=time.monotonic()+(55 if child else 27)
                while time.monotonic()<deadline:
                    for build,id in chars.items():
                        if build in profiles or build.endswith(":client"):continue
                        state=service.req(url,f"/api/state?characterId={id}",token=token)
                        events=state["combat"]["events"]
                        relevant=[e for e in events if e.get("actorId")==id and e["kind"] in ("utility-used","cast-completed") and e.get("sourceActionId") in (142,144,149)]
                        if not relevant or state["combat"]["tick"]-relevant[0]["tick"]<615:continue
                        end=relevant[0]["tick"]+615
                        profiles[build]=[{k:e.get(k) for k in ("tick","sourceActionId","targetId","kind","amount")} for e in relevant if e["tick"]<=end]
                    if len(profiles)==3:break
                    time.sleep(.18)
                if child:
                    log=child.communicate(timeout=50)[0].decode("utf-8",errors="replace")
                    if child.returncode or "SCRIPT ERROR" in log:raise RuntimeError(log[-1400:])
            finally:
                if child and child.poll() is None:child.terminate();child.wait(timeout=5)
        assert len(profiles)==3,profiles
        for build,events in profiles.items():
            lightning=[e["targetId"] for e in events if e["sourceActionId"]==144]
            shifts=[e for e in events if e["sourceActionId"]==149]
            if build=="blm.thunder_weaver" and not args.before:assert len(set(lightning))>=2 and shifts,profiles
            else:assert len(lightning)==1 and not shifts,profiles
        path=service.PROJECT/("evidence/combat/thunder-rotation-before.json" if args.before else "evidence/combat/thunder-rotation.json")
        path.write_text(json.dumps({"passed":True,"fixture":"Isolated promoted level-30 careers with an eligible pending Thunder offer. Each selected it through the authority. Native unmodified windcut.quarry, solo, no manual spell commands.",
            "windowTicksAfterFirstCast":615,"builds":profiles},ensure_ascii=False,indent=2),encoding="utf-8")
        print(path.name,{k:[e["sourceActionId"] for e in v] for k,v in profiles.items()})


if __name__=="__main__":main()
