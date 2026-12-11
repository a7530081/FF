"""Check TC enemy labels through nine real quest acceptances and battle entries."""
import argparse
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
from uuid import uuid4

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "tools/engine_route"))
sys.path.insert(0, str(PROJECT / "tools/job_audit"))
import check_field_play as host
from build_job_trials import TABLES
from local_excel import read_sheet


def verify(server, seed):
    host.DLL = server
    jobs = {66609:("THM","BLM"), 66585:("MRD","WAR"), 66615:("CNJ","WHM")}
    name_rows = {66609:[2038],66585:[1937],66615:[11,461],67193:[3761],
                 68068:[6385],69190:[8352],70000:[10448],70495:[13029],70907:[14093]}
    native = read_sheet(TABLES, "BNpcName", row_ids={i for rows in name_rows.values() for i in rows})
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=PROJECT/"state/test-work",prefix="trial-enemy-names-") as tmp:
        save = Path(tmp)
        people = {}
        def command(quest, kind, args):
            token, cid, _ = people[quest]
            return host.req(url,"/api/command",{"characterId":cid,"kind":kind,"args":args,"requestId":uuid4().hex},token)
        with host.serve(url,save):
            for quest in name_rows:
                session = host.req(url,"/api/session",{})
                token = session["token"]
                job = jobs.get(quest, ("THM",None))[0]
                char = host.req(url,"/api/characters",{"jobId":job,"name":"任務冒險者","requestId":uuid4().hex},token)["career"]
                people[quest] = token, char["characterId"], session["ownerId"]
            catalog = host.req(url,"/api/catalog",token=token)
            campaign = host.req(url,"/api/adventure",token=token)["mainScenario"]
            story = [q for ch in campaign["chapters"] for q in ch["quests"] if q.get("cityId") in (None,"uldah")]
            lessons = {q["questId"]:q for q in catalog["jobQuests"]}
            for quest in name_rows:
                job = jobs.get(quest,("THM",None))[0]
                build = next(b["id"] for b in catalog["builds"] if job in b["jobIds"])
                route = "job-quest." if quest in jobs else "story-battle."
                reply = command(quest,"enter",{"routeId":route+str(quest),"buildId":build})
                assert reply["reason"] == ("job-trial-unavailable" if quest in jobs else "msq-battle-unavailable"), reply
        db = save/"careers.json"
        for quest, (_,target) in jobs.items():
            _, cid, owner = people[quest]
            subprocess.run([host.DOTNET,seed,PROJECT,"seed",db,owner,cid,target],check=True)
        envelope = json.loads(db.read_text("utf-8"))
        data = json.loads(envelope["payload"])
        for index, q in enumerate(story):
            if q["id"] in name_rows and q["id"] not in jobs:
                career = data["careers"][people[q["id"]][1]]
                career["mainScenario"]["completedQuestIds"] = [p["id"] for p in story[:index]]
        payload = json.dumps(data,ensure_ascii=False,separators=(",",":"))
        envelope.update(payload=payload,sha256=hashlib.sha256(payload.encode()).hexdigest().upper())
        db.write_text(json.dumps(envelope),"utf-8")
        observed = []
        with host.serve(url,save):
            for quest, rows in name_rows.items():
                if quest in jobs:
                    job = jobs[quest][0]
                    q = lessons[quest]
                    npc, route, accept = q["issuer"]["id"],q["requiredRouteId"],"job-quest-accept"
                else:
                    job = "THM"
                    q = next(q for q in story if q["id"] == quest)
                    npc, route, accept = q["issuer"]["baseId"],q["requiredRouteId"],"msq-accept"
                assert command(quest,accept,{"questId":quest,"npcId":npc})["accepted"]
                build = next(b["id"] for b in catalog["builds"] if job in b["jobIds"])
                entered = command(quest,"enter",{"routeId":route,"buildId":build})
                assert entered["accepted"],(quest,entered.get("reason"))
                combat = entered["state"]["combat"]
                enemy, = combat["enemies"]
                assert {native.rows[i]["Column0"] for i in rows} == {enemy["name"]}, (quest,rows,enemy)
                observed.append({"quest":quest,"route":route,"encounter":combat["encounterId"],
                                 "nameRows":rows,"display":enemy["name"],"model":enemy["nativeModelPath"]})
        report = {"passed":len(observed),"scenarios":observed,
                  "setup":"Nine distinct new characters; only the earlier quest/level requirements were seeded while offline. Normal HTTP refused premature entry, then accepted each quest and returned the live combat snapshot."}
        (PROJECT/"evidence/enemies/quest-name-http.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n","utf-8")
        print("PASS",len(observed),"live quest encounters")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server",type=Path,default=host.DLL)
    parser.add_argument("--seed",type=Path,default=PROJECT/"tests/Reimagined.JobQuests.Checks/bin/Release/net8.0/Reimagined.JobQuests.Checks.dll")
    opt = parser.parse_args()
    verify(opt.server.resolve(),opt.seed.resolve())
