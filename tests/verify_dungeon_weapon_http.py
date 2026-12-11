"""Clear both dungeon routes through isolated game authorities and equip their native loot."""
import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4
from verify_polyglot_http import edit_fixture


def loot_roll(character, request_id, enemy, item):
    key = f"loot/{character}:{request_id}/{enemy}/item.{item}"
    return int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "little") % 1000


def run(args,filename,port,targets):
    project=args.project.resolve()
    route=json.loads((project/"config/dungeons"/filename).read_text("utf-8"))
    enemy=route["dungeon"]["requiredBossIds"][-1]
    base=f"http://127.0.0.1:{port}"
    def api(path,body=None,token=None):
        headers={"Content-Type":"application/json"}
        if token: headers["Authorization"]="Bearer "+token
        req=Request(base+path,None if body is None else json.dumps(body).encode(),headers)
        try:
            with urlopen(req,timeout=20) as response: return json.load(response)
        except HTTPError as e: raise RuntimeError(f"{path}: {e.read().decode()}") from e
    def command(person,kind,data,rid=None):
        res=api("/api/command",{"requestId":rid or uuid4().hex,"characterId":person["id"],"kind":kind,"args":data},person["token"])
        if not res["accepted"]: raise ValueError(res["reason"])
        return res["state"]
    with tempfile.TemporaryDirectory("native-weapon-drop") as state,tempfile.TemporaryFile() as log:
        def start_host():
            host=subprocess.Popen([str(args.dotnet),str(args.server),"--project-root",str(project),"--data-directory",state,"--listen",base],stdout=log,stderr=subprocess.STDOUT)
            for _ in range(100):
                if host.poll() is not None: raise RuntimeError("Authority exited during startup")
                try:
                    if api("/health")["status"]=="ok": return host
                except URLError: time.sleep(.1)
            host.terminate()
            host.wait(timeout=15)
            raise TimeoutError("Isolated dungeon authority did not start")
        host=start_host()
        try:
            people=[]
            for (job,target),item in zip((("THM","BLM"),("CNJ","WHM"),("MRD","WAR"),("ARC","BRD")),targets):
                session=api("/api/session",{})
                cid=api("/api/characters",{"requestId":uuid4().hex,"jobId":job,"name":"Dungeon loot QA"},session["token"])["career"]["characterId"]
                # Isolated careers at level 30. Contents, enemy HP, damage and reward settings use the two normal route files.
                fixture=project/"tests/Reimagined.JobQuests.Checks/bin/Release/net8.0/Reimagined.JobQuests.Checks.dll"
                # The running authority owns its save (lifetime lock, state in memory); seed it while stopped.
                host.terminate(); host.wait(timeout=15)
                subprocess.run([str(args.dotnet),str(fixture),str(project),"seed",str(Path(state)/"careers.json"),session["ownerId"],cid,target],check=True,stdout=subprocess.DEVNULL)
                host=start_host()
                catalog=api("/api/catalog",token=session["token"])
                build=next(b["id"] for b in catalog["builds"] if job in b["jobIds"])
                # Exercise the win branch of the unchanged 35% deterministic roll.
                body = {"THM":3095,"CNJ":3095,"MRD":3093,"ARC":3094}[job] if filename=="totorak-study.json" else None
                for _ in range(500):
                    rid=uuid4().hex
                    roll=loot_roll(cid,rid,enemy,item)
                    if body:
                        if loot_roll(cid,rid,"coeurl-nine-tails-2",body)>=350: continue
                    elif (loot_roll(cid,rid,"quarry-forewatch",4206)<500)!=(job in ("THM","ARC")):
                        continue
                    if roll<350: break
                else: raise AssertionError("No request ID matched the required reward branches")
                people.append({"job":job,"id":cid,"token":session["token"],"build":build,"requestId":rid,"roll":roll,"itemId":item,"body":body})
            leader=people[0]
            entered=command(leader,"enter",{"buildId":leader["build"],"routeId":route["dungeon"]["id"]},leader["requestId"])
            for p in people[1:]:
                command(p,"party-join",{"buildId":p["build"],"partyId":entered["partyId"]},p["requestId"])
            for p in people: command(p,"autocast",{"enabled":True})
            stages=set()
            expires=time.monotonic()+175
            while time.monotonic()<expires:
                snapshot=api("/api/state?characterId="+leader["id"],token=leader["token"])
                if snapshot["combat"]: stages.add(snapshot["combat"]["encounterId"])
                if snapshot["character"]["run"]["phase"]!="active": break
                for p in people:
                    profile=snapshot if p is leader else api("/api/state?characterId="+p["id"],token=p["token"])
                    offer=profile["character"]["run"].get("offers")
                    if offer:
                        choice=next((o for o in offer["options"] if not o["replacementRequired"]),None)
                        if choice: command(p,"select",{"offerId":offer["id"],"abilityId":choice["abilityId"]})
                time.sleep(.4)
            assert snapshot["character"]["run"]["phase"]=="completed", (route["dungeon"]["id"],stages,snapshot["character"]["run"]["phase"])
            retained=[]
            for p in people:
                id="item."+str(p["itemId"])
                settled=command(p,"settle",{"runId":p["id"]+":"+p["requestId"]})
                career=settled["character"]["career"]
                assert settled["lastSettlement"]["loot"][id]==1 and career["inventory"][id]==1 and id in career["wardrobe"]
                assert not any("item."+str(other) in career["ownedEquipment"] for other in targets if other!=p["itemId"])
                worn=command(p,"equip",{"slot":"weapon","itemId":id})["character"]["career"]
                assert worn["equipment"]["weapon"]==id
                retained.append({"job":p["job"],"sourceItemId":p["itemId"],"rollPerThousand":p["roll"],"owned":True,"equipped":True,"collected":True})
                if p["body"]:
                    key="item."+str(p["body"])
                    assert settled["lastSettlement"]["loot"][key]==1 and key in career["wardrobe"]
                    armor=command(p,"equip",{"slot":"body","itemId":key})["character"]["career"]
                    assert armor["equipment"]["body"]==key
                    retained[-1]["equippedBodyDrop"]=p["body"]
                else:
                    loot=settled["lastSettlement"]["loot"]
                    boots=3787 if p["job"] in ("THM","CNJ") else 3786
                    other=3786 if boots==3787 else 3787
                    key=f"item.{boots}"
                    assert loot[key]==1 and f"item.{other}" not in loot and key in career["wardrobe"]
                    assert not {"field.quarry-guardcoat","field.ironridge-band"} & loot.keys()
                    assert command(p,"equip",{"slot":"boots","itemId":key})["character"]["career"]["equipment"]["boots"]==key
                    ear_roll=loot_roll(p["id"],p["requestId"],"quarry-forewatch",4206)
                    assert loot.get("item.4206",0)==int(ear_roll<500)
                    if ear_roll<500:
                        assert "item.4206" in career["wardrobe"]
                        assert command(p,"equip",{"slot":"ears","itemId":"item.4206"})["character"]["career"]["equipment"]["ears"]=="item.4206"
                    retained[-1].update(equippedFeetDrop=boots,earRoll=ear_roll,equippedEarDrop=4206 if ear_roll<500 else None)
            result={"route":route["dungeon"]["id"],"enemy":enemy,"stagesCleared":len(stages),"players":retained}
            if filename=="windcut-quarry.json":
                # Reopen a copy of an old career that already owns the retired identifiers.
                host.terminate()
                host.wait(timeout=15)
                old_equipment={"body":"field.quarry-guardcoat","accessory":"field.ironridge-band"}
                def restore_old_inventory(data):
                    data["careers"][leader["id"]]["ownedEquipment"].extend(old_equipment.values())
                edit_fixture(Path(state),restore_old_inventory)
                host=start_host()
                for slot,old_id in old_equipment.items():
                    recovered=command(leader,"equip",{"slot":slot,"itemId":old_id})["character"]["career"]
                    assert recovered["equipment"][slot]==old_id
                result["legacyOwnedItemsReloadedAndEquipped"]=list(old_equipment.values())
            return result
        except Exception:
            log.seek(0)
            print(log.read().decode("utf-8", errors="replace")[-2000:], flush=True)
            raise
        finally:
            host.terminate()
            host.wait(timeout=15)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for field in ("project","server","dotnet"): parser.add_argument("--"+field,required=True,type=Path)
    args=parser.parse_args()
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        runs=[pool.submit(run,args,*config) for config in [
            ("totorak-study.json",17894,[2117,2013,1768,1907]),("windcut-quarry.json",17895,[31427,31426,31422,31424])]]
        evidence=[job.result() for job in runs]
    (args.project/"evidence/native-dungeon-weapon-http.json").write_text(json.dumps({"checks":evidence,
        "conditions":"Eight isolated level-30 careers. Two four-human parties cleared the ordinary routes. Test request IDs exercise the 35% weapon and body drops and both sides of the 50% quarry ear drop. Each quarry player only received the eligible pair of boots."},ensure_ascii=False,indent=2),"utf-8")
    print("PASS",len(evidence),"dungeons, eight native weapons equipped")
