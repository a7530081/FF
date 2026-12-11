"""Exercise ten duty music assignments through the ordinary local game client."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
from tempfile import TemporaryDirectory
from uuid import uuid4

import check_field_play as host


def run(server):
    project=host.PROJECT
    if server: host.DLL=server.resolve()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        url=f"http://127.0.0.1:{sock.getsockname()[1]}"
    with TemporaryDirectory(dir=project/"state/test-work",prefix="duty-audio-") as folder, host.serve(url,folder):
        directory=Path(folder)
        entries=[]
        def create(route,job="THM"):
            session=host.req(url,"/api/session",{})
            profile=host.req(url,"/api/characters",{"jobId":job,"requestId":uuid4().hex,"name":"樂聲驗證"},session["token"])
            entry={"route":route,"build":job.lower()+".foundation","id":profile["career"]["characterId"],
                   "owner":session["ownerId"],"token":session["token"]}
            entries.append(entry)
            return entry
        campaign=json.loads((project/"config/story/campaign.json").read_text("utf8"))
        story=[q for ch in campaign["chapters"] for q in ch["quests"] if q.get("cityId") in (None,"uldah")]
        gates={}
        for index,q in enumerate(story):
            route=q.get("requiredRouteId") or ""
            if not route.startswith("story-battle."): continue
            entry=create(route)
            entry["accept"]={"kind":"msq-accept","args":{"questId":q["id"],"npcId":q["issuer"]["baseId"]}}
            gates[entry["id"]]=[prev["id"] for prev in story[:index]]
        for quest_id,job,promotion in ((66609,"THM","BLM"),(66585,"MRD","WAR"),(66615,"CNJ","WHM")):
            entry=create("job-quest."+str(quest_id),job)
            helper=project/"tests/Reimagined.JobQuests.Checks/bin/Release/net8.0/Reimagined.JobQuests.Checks.dll"
            subprocess.run([host.DOTNET,helper,project,"seed",directory/"careers.json",entry["owner"],entry["id"],promotion],
                           check=True,stdout=subprocess.DEVNULL)
            quests=host.req(url,"/api/catalog",token=entry["token"])["jobQuests"]
            issuer=next(q["issuer"]["id"] for q in quests if q["questId"]==quest_id)
            entry["accept"]={"kind":"job-quest-accept","args":{"questId":quest_id,"npcId":issuer}}
        quarry=create("windcut.quarry","MRD")
        quarry_party=[create("windcut.quarry",job) for job in ("THM","CNJ","THM")]
        for peer in quarry_party: entries.remove(peer)
        quarry["peers"]=quarry_party
        save=directory/"careers.json"
        envelope=json.loads(save.read_text("utf8"))
        payload=json.loads(envelope["payload"])
        for cid,required in gates.items():
            payload["careers"][cid]["mainScenario"]["completedQuestIds"]=required
        for member in [quarry,*quarry_party]:
            job=member["build"].split(".")[0].upper()
            payload["careers"][member["id"]]["progress"][job]["level"]=8
        encoded=json.dumps(payload,ensure_ascii=False,separators=(",",":"))
        envelope.update(payload=encoded,sha256=hashlib.sha256(encoded.encode()).hexdigest().upper())
        save.write_text(json.dumps(envelope),"utf8")
        for kind,args in [("field-enter",{"zoneId":134}),("field-auto",{"enabled":False}),("field-leave",{})]:
            reply=host.req(url,"/api/command",{"kind":kind,"requestId":uuid4().hex,"characterId":quarry["id"],"args":args},quarry["token"])
            assert reply.get("accepted"), reply.get("reason")
        fixture=directory/"clients.json"
        fixture.write_text(json.dumps({"url":url,"entries":entries}),"utf8")
        godot=next((host.ENGINE/"godot").glob("*console.exe"))
        command=[godot,"--headless","--audio-driver","Dummy","--path",project/"src/Reimagined.Client","--log-file",
                 project/"state/test-work/duty-audio-check.log","--script",Path(__file__).with_suffix(".gd").resolve(),"--",fixture]
        subprocess.run(command,check=True,timeout=250,env={**os.environ,"APPDATA":str(host.WORK/"client-user")})


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server",type=Path)
    run(parser.parse_args().server)
