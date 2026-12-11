"""Accept, fight and deliver the real Lv35 Bard lesson using an isolated career."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from uuid import uuid4

PROJECT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PROJECT/"tools/engine_route"))
import check_field_play as host


def verify(server,seed,render):
    host.DLL=server
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        url=f"http://127.0.0.1:{sock.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=PROJECT/"state/test-work",prefix="bard35-") as tmp:
        save=Path(tmp)
        with host.serve(url,save):
            session=host.req(url,"/api/session",{})
            token=session["token"]
            cid=host.req(url,"/api/characters",{"jobId":"ARC","name":"聆歌弓手","requestId":uuid4().hex},token)["career"]["characterId"]
        store=save/"careers.json"
        subprocess.run([host.DOTNET,seed,PROJECT,"seed",store,session["ownerId"],cid,"BRD"],check=True)
        def op(kind,args,key=None):
            return host.req(url,"/api/command",dict(characterId=cid,requestId=key or uuid4().hex,kind=kind,args=args),token)
        def act(kind,args,key=None):
            reply=op(kind,args,key)
            assert reply.get("accepted"),(kind,reply.get("reason"),reply.get("detail"))
            return reply["state"]
        def state():
            return host.req(url,"/api/state?characterId="+cid,token=token)
        def career(s):
            return s["character"]["career"]
        with host.serve(url,save):
            catalog=host.req(url,"/api/catalog",token=token)
            quests={q["questId"]:q for q in catalog["jobQuests"]}
            q=quests[66621]
            act("job-quest-accept",dict(questId=66621,npcId=q["issuer"]["id"]))
            for step in q["objectiveSteps"]:
                act("job-quest-step",dict(questId=66621,stepId=step["id"],objectId=step["objectId"]))
            promoted=career(act("job-quest-turn-in",dict(questId=66621,npcId=q["receiver"]["id"])))
            assert promoted["selectedJobId"]=="BRD" and promoted["progress"]["ARC"]["level"]==30
            claim={"questId":66622,"npcId":1006750}
            assert op("job-quest-accept",claim)["reason"]=="job-quest-level-or-class"
        # Only the five intervening permanent levels are seeded; no 35 quest flags or rewards.
        disk=json.loads(store.read_text("utf-8"))
        body=json.loads(disk["payload"])
        body["careers"][cid]["progress"]["ARC"]["level"]=35
        payload=json.dumps(body,ensure_ascii=False,separators=(",",":"))
        disk.update(payload=payload,sha256=hashlib.sha256(payload.encode()).hexdigest().upper())
        store.write_text(json.dumps(disk),"utf-8")
        trial={"routeId":"job-quest.66622","buildId":"brd.foundation"}
        wait={"questId":66622,"stepId":"wait-at-raincatcher-gully","objectId":2002366}
        ability="brd.wardens_paean"
        with host.serve(url,save):
            q=quests[66622]
            assert q["requiredLevel"]==35 and q["requiredClassQuestId"]==66621 and q["rewardActionId"]==3561
            assert op("enter",trial)["reason"]=="job-trial-unavailable"
            act("job-select",{"jobId":"ARC"})
            assert op("job-quest-accept",claim)["reason"]=="job-quest-level-or-class"
            act("job-select",{"jobId":"BRD"})
            assert op("job-quest-accept",{**claim,"npcId":1000200})["reason"]=="wrong-job-quest-npc"
            act("job-quest-accept",claim)
            assert op("enter",trial)["reason"]=="job-trial-unavailable"
            assert op("job-quest-step",{**wait,"objectId":2002364})["reason"]=="wrong-job-quest-step"
            assert op("job-quest-turn-in",claim)["reason"]=="job-quest-not-ready"
            if render:
                private=save/"view.json"
                private.write_text(json.dumps({"url":url,"id":cid,"token":token}),"utf-8")
                log=save/"client.log"
                with log.open("wb") as out:
                    client=subprocess.Popen([host.ENGINE/"godot/Godot_v4.7.2-stable_win64_console.exe","--path",
                        PROJECT/"src/Reimagined.Client","--position","-1780,-960","--script",
                        PROJECT/"tools/engine_route/check_bard_lesson.gd","--",private],stdout=out,stderr=subprocess.STDOUT,
                        env={**os.environ,"APPDATA":str(host.WORK/"client-user")},creationflags=subprocess.CREATE_NO_WINDOW)
                    try:
                        limit=time.monotonic()+130
                        while client.poll() is None and time.monotonic()<limit:
                            if (state()["character"].get("run") or {}).get("dungeonId")==trial["routeId"]:
                                act("autocast",{"enabled":False})
                                break
                            time.sleep(.15)
                        client.wait(timeout=110)
                    finally:
                        if client.poll() is None: client.kill(); client.wait()
                logtext=log.read_text("utf-8",errors="replace")
                if client.returncode or "SCRIPT ERROR" in logtext:raise RuntimeError(logtext[-2400:])
                entered=state()
            else:
                key=uuid4().hex
                act("job-quest-step",wait,key)
                assert career(act("job-quest-step",wait,key))["jobQuests"]["66622"]["stepIndex"]==1
                entered=act("enter",trial)
            before=entered["character"]["run"]
            assert before["mode"]=="fixedChallenge" and before["permanentLevelAtEntry"]==35 and ability not in before["abilities"]
            assert ability not in entered["combat"]["actors"][0]["abilities"] and len(entered["members"])==1
            seen={}
            def observe(view):
                c=view["combat"]
                for e in c["enemies"]:
                    assert not e["isBoss"] and e["name"]=="徘徊之魂" and e["nativeMaterialVariant"]==2
                    assert "m0080b0001" in e["nativeModelPath"]
                    seen[e["id"]]=dict(id=e["id"],name=e["name"],model=e["nativeModelPath"],scale=e["modelScale"])
            observe(entered)
            act("autocast",{"enabled":True})
            deadline=time.monotonic()+115
            while time.monotonic()<deadline:
                s=state()
                observe(s)
                if s["character"]["run"]["phase"]=="completed":break
                time.sleep(.15)
            assert s["character"]["run"]["phase"]=="completed",s["character"]["run"]
            assert [v["scale"] for k,v in sorted(seen.items())]==[1.5,2.0,2.5],seen
            settled=act("settle",{"runId":before["id"]})
            assert career(settled)["jobQuests"]["66622"]["status"]=="ready"
            assert "jobquest.66622" not in career(settled)["unlockFlags"]
        with host.serve(url,save):
            assert career(state())["jobQuests"]["66622"]["status"]=="ready"
            key=uuid4().hex
            done=career(act("job-quest-turn-in",claim,key))
            assert "jobquest.66622" in done["unlockFlags"] and done["jobQuests"]["66622"]["status"]=="completed"
            assert career(act("job-quest-turn-in",claim,key))["gil"]==done["gil"]
            assert op("job-quest-turn-in",claim)["reason"]=="job-quest-not-ready"
        with host.serve(url,save):
            after=act("enter",{"routeId":"windcut.quarry","buildId":"brd.foundation"})
            actor=next(a for a in after["combat"]["actors"] if a["id"]==cid)
            assert 66622 in after["character"]["run"]["abilityQuestsAtEntry"] and ability in actor["abilities"]
            assert not any(a["id"] in actor["abilities"] and 117 in a.get("sourceActionIds",[]) for a in catalog["abilities"])
        report={"passed":True,"quest":66622,"requiredLevel":35,"issuerAndReceiver":claim["npcId"],"waitObject":wait["objectId"],
                "route":trial["routeId"],"enemies":list(seen.values()),"beforeDelivery":list(before["abilities"]),
                "afterDelivery":list(actor["abilities"]),"completedQuestAtEntry":after["character"]["run"]["abilityQuestsAtEntry"],
                "deliveredOnce":True,"retainedAcrossRestart":True,"ranAsBard":True,"noEarlyAccess":True,
                "fixture":"New archer completed Quest 66621 by normal commands. Prerequisites for that promotion and the five permanent levels to 35 were set offline. All Lv35 quest and battle transitions used the game service."}
        (PROJECT/"evidence/jobs/bard-35-http.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n","utf-8")
        print("PASS",q["name"],list(seen),ability,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server",type=Path,default=host.DLL)
    parser.add_argument("--seed",type=Path,default=PROJECT/"tests/Reimagined.JobQuests.Checks/bin/Release/net8.0/Reimagined.JobQuests.Checks.dll")
    parser.add_argument("--render",action="store_true")
    args=parser.parse_args()
    verify(args.server.resolve(),args.seed.resolve(),args.render)
