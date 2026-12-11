"""Play the Taiwanese Bard unlock by its native quest objectives and reopen the save midway."""
import argparse
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
from uuid import uuid4

PROJECT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PROJECT/"tools/engine_route"))
import check_field_play as host


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server",type=Path,default=host.DLL)
    parser.add_argument("--seed",type=Path,default=PROJECT/"tests/Reimagined.JobQuests.Checks/bin/Release/net8.0/Reimagined.JobQuests.Checks.dll")
    args=parser.parse_args()
    host.DLL=args.server.resolve()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        url=f"http://127.0.0.1:{sock.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=PROJECT/"state/test-work",prefix="bard-promotion-") as tmp:
        save=Path(tmp)
        with host.serve(url,save):
            session=host.req(url,"/api/session",{})
            token=session["token"]
            outsider=host.req(url,"/api/session",{})["token"]
            cid=host.req(url,"/api/characters",{"requestId":uuid4().hex,"name":"林間弦歌","jobId":"ARC"},token)["career"]["characterId"]
            def op(kind,args,request=None,owner=None):
                return host.req(url,"/api/command",{"requestId":request or uuid4().hex,"characterId":cid,"kind":kind,"args":args},owner or token)
            def act(kind,args,request=None):
                result=op(kind,args,request)
                assert result.get("accepted"),(kind,result.get("reason"))
                return result["state"]
            def get():
                return host.req(url,"/api/state?characterId="+cid,token=token)
            quest=next(q for q in host.req(url,"/api/catalog",token=token)["jobQuests"] if q["questId"]==66621)
            issue={"questId":66621,"npcId":quest["issuer"]["id"]}
            turn_in={"questId":66621,"npcId":quest["receiver"]["id"]}
            assert op("job-quest-accept",issue)["reason"]=="job-quest-level-or-class"
            assert op("job-unlock",{"jobId":"BRD"})["reason"]=="job-quest-required"
        subprocess.run([host.DOTNET,args.seed.resolve(),PROJECT,"seed",save/"careers.json",session["ownerId"],cid,"BRD"],check=True)
        steps=quest["objectiveSteps"]
        assert [s["objectId"] for s in steps]==[1006750,1007834,2002364,1007834]
        def input_for(step):
            return {"questId":66621,"stepId":step["id"],"objectId":step["objectId"]}
        def progress(view):
            return view["character"]["career"]["jobQuests"]["66621"]
        history=[]
        def advance(index):
            step=steps[index]
            args=input_for(step)
            request=uuid4().hex
            first=progress(act("job-quest-step",args,request))
            assert progress(act("job-quest-step",args,request))==first
            assert first["stepIndex"]==index+1 and first["heldEventItemId"]==(2000813 if index>=2 else 0)
            history.append({"step":step["id"],"object":step["objectId"],"name":step["objectName"],
                           "levelRow":step["levelRow"],"index":first["stepIndex"],"heldItem":first["heldEventItemId"],"status":first["status"]})
        with host.serve(url,save):
            assert progress(act("job-quest-accept",issue))["status"]=="active"
            assert op("job-quest-turn-in",turn_in)["reason"]=="job-quest-not-ready"
            assert op("job-quest-step",input_for(steps[2]))["reason"]=="wrong-job-quest-step"
            assert op("job-quest-step",input_for(steps[0]),owner=outsider)["reason"]=="character-owner-mismatch"
            for i in range(3): advance(i)
        with host.serve(url,save):
            recovered=progress(get())
            assert recovered["stepIndex"]==3 and recovered["heldEventItemId"]==2000813
            assert op("job-quest-step",input_for(steps[2]))["reason"]=="wrong-job-quest-step"
            advance(3)
            assert op("job-quest-turn-in",issue)["reason"]=="wrong-job-quest-npc"
            assert get()["character"]["career"]["selectedJobId"]=="ARC"
            turn_id=uuid4().hex
            final=act("job-quest-turn-in",turn_in,turn_id)["character"]["career"]
            assert act("job-quest-turn-in",turn_in,turn_id)["character"]["career"]["selectedJobId"]=="BRD"
            assert final["jobQuests"]["66621"]["heldEventItemId"]==0 and final["selectedJobId"]=="BRD"
            assert final["equipment"]["weapon"]=="item.1889" and final["equipment"]["soul"]=="soul.4546"
        with host.serve(url,save):
            restored=get()["character"]["career"]
            assert "BRD" in restored["unlockedJobs"] and "BRD" in restored["qualifiedJobs"] and restored["selectedJobId"]=="BRD"
            assert "soul" not in act("job-select",{"jobId":"ARC"})["character"]["career"]["equipment"]
            assert act("job-select",{"jobId":"BRD"})["character"]["career"]["equipment"]["weapon"]=="item.1889"
            entered=act("enter",{"routeId":"windcut.quarry","buildId":"brd.foundation"})
            loadout=entered["character"]["run"]
            actor=next(a for a in entered["combat"]["actors"] if a["id"]==cid)
            assert actor["jobId"]=="BRD" and actor["jobWeaponReady"] and loadout["permanentLevelAtEntry"]==30
            assert all(id in actor["abilities"] for id in ("arc.heavy_shot","arc.straight_shot","brd.mages_ballad"))
        evidence={"questId":66621,"name":quest["name"],"sourceClassJob":23,
            "fixture":"A fresh native ARC character. Only ARC coursework/level and the prerequisite MSQ flag were seeded.",
            "issuer":issue["npcId"],"steps":history,"restartedAfterSearch":True,"foreignOwnerRejected":True,
            "receiver":turn_in["npcId"],"restartedAfterDelivery":True,"weapon":final["equipment"]["weapon"],
            "soulCrystal":final["equipment"]["soul"],"permanentLevelAtEntry":loadout["permanentLevelAtEntry"],
            "route":loadout["dungeonId"],"build":loadout["buildId"],"granted":list(actor["abilities"]),
            "jobWeaponReady":actor["jobWeaponReady"],"passed":True}
        out=PROJECT/"evidence/jobs/bard-promotion-http.json"
        out.write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding="utf-8")
        print("PASS",quest["name"],list(actor["abilities"]))


if __name__=="__main__":
    main()
