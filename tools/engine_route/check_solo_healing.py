"""Verify solo autocasting against the actual White Mage promotion enemy over HTTP."""
from contextlib import ExitStack
from pathlib import Path
import argparse
import json
import os
import socket
import subprocess
import tempfile
import time
import uuid
import check_field_play as service


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server",type=Path)
    parser.add_argument("--render",action="store_true")
    args=parser.parse_args()
    if args.server: service.DLL=args.server.resolve()
    project=service.PROJECT
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        url=f"http://127.0.0.1:{sock.getsockname()[1]}"
    with tempfile.TemporaryDirectory(prefix="solo-healing-",dir=project/"state/test-work") as temp:
        with service.serve(url,temp):
            owner=service.req(url,"/api/session",{})
            token=owner["token"]
            career=service.req(url,"/api/characters",{"jobId":"CNJ","name":"獨行幻術士","requestId":uuid.uuid4().hex},token)["career"]
            character=career["characterId"]
        seed=project/"tests/Reimagined.JobQuests.Checks/bin/Release/net8.0/Reimagined.JobQuests.Checks.dll"
        subprocess.run([service.DOTNET,seed,project,"seed",Path(temp)/"careers.json",owner["ownerId"],character,"WHM"],check=True)
        def cmd(kind,params):
            reply=service.req(url,"/api/command",{"requestId":uuid.uuid4().hex,"characterId":character,"kind":kind,"args":params},token)
            if not reply.get("accepted"):raise ValueError((kind,reply.get("reason"),reply.get("detail")))
            return reply["state"]
        def state():return service.req(url,"/api/state?characterId="+character,token=token)
        with service.serve(url,temp), ExitStack() as resources:
            cmd("job-quest-accept",{"questId":66615,"npcId":1000692})
            if args.render:
                settings=Path(temp)/"client.json"
                settings.write_text(json.dumps({"url":url,"id":character,"token":token}),"utf-8")
                client_log=Path(temp)/"godot.log"
                output=resources.enter_context(client_log.open("wb"))
                client=resources.enter_context(subprocess.Popen([service.ENGINE/"godot/Godot_v4.7.2-stable_win64.exe",
                    "--path",project/"src/Reimagined.Client","--position","-1750,-960","--script",
                    project/"tools/engine_route/check_autoheal_client.gd","--",settings.as_posix()],stdout=output,stderr=subprocess.STDOUT,
                    env={**os.environ,"APPDATA":str(service.WORK/"client-user")},creationflags=subprocess.CREATE_NO_WINDOW))
                resources.callback(lambda: client.kill() if client.poll() is None else None)
                for _ in range(900):
                    if Path(temp,"client-ready").is_file(): break
                    if client.poll() is not None: raise RuntimeError(client_log.read_text("utf-8",errors="replace"))
                    time.sleep(.1)
                else: raise TimeoutError("Godot did not finish loading the client. "+client_log.read_text("utf-8",errors="replace")[-2000:])
            s=cmd("enter",{"routeId":"job-quest.66615","buildId":"cnj.foundation"})
            assert len(s["combat"]["actors"])==1
            target=s["combat"]["enemies"][0]["id"]
            cmd("target",{"targetId":target})
            cmd("autocast",{"enabled":False})
            # Keep the original low-HP enemy alive long enough to wound the
            # player. Do not issue an ability command or alter health or MP.
            if args.render:
                client.wait(timeout=120)
                log=client_log.read_bytes()
                if client.returncode or b"SCRIPT ERROR" in log:
                    raise RuntimeError(f"Godot exited {client.returncode}: "+log.decode("utf-8",errors="replace")[-2200:])
                before=int(Path(temp,"health-before").read_text("utf-8"))
            else:
                for _ in range(400):
                    s=state()
                    if s["combat"]["actors"][0]["health"]<650:break
                    time.sleep(.14)
                before=s["combat"]["actors"][0]["health"]
                cmd("autocast",{"enabled":True})
            assert 0<before<650,before
            for _ in range(150):
                s=state()
                events=s["combat"]["events"]
                heals=[e for e in events if e["kind"]=="healed" and e["targetId"]==character and e["sourceActionId"]==120]
                if heals and any(e["kind"]=="damage" and e["actorId"]==character and e["tick"]>heals[0]["tick"] for e in events):break
                time.sleep(.12)
            else:raise AssertionError("The solo healer failed to heal and resume damage.")
            heal=heals[0]
            assert heal["amount"]>0 and s["combat"]["actors"][0]["targetId"]==target
            out=project/"evidence/combat/solo-autocure.json"
            out.parent.mkdir(parents=True,exist_ok=True)
            out.write_text(json.dumps({"passed":True,"job":"CNJ","route":"job-quest.66615","combatantsInParty":1,
                "healthBefore":before,"amountRestored":heal["amount"],"enemyTargetPreserved":True,
                "resumedStone":True,"manualHealRequests":0,"rendered":args.render,"castStartedAt":heal["castStartedAt"],"castResolvedAt":heal["tick"],
                "scope":"Isolated level-30 prerequisite fixture. All damage, healing and attack selection were resolved by the running authority."},indent=2),"utf-8")
            print(out,flush=True)


if __name__=="__main__":main()
