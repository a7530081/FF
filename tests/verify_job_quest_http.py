"""Exercise the three playable promotion quests on an isolated, real HTTP server."""
import argparse
import concurrent.futures
import json
from pathlib import Path
import subprocess
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4
from verify_promoted_party import exercise_party


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--dotnet", type=Path, required=True)
    parser.add_argument("--server", type=Path, required=True)
    parser.add_argument("--port", type=int, default=17866)
    parser.add_argument("--party-ui", action="store_true", help="Have two full Godot clients copy and join the dungeon party.")
    args = parser.parse_args()
    base = f"http://127.0.0.1:{args.port}"
    def api(path, body=None, token=None):
        headers = {"Content-Type": "application/json"}
        if token: headers["Authorization"] = "Bearer " + token
        req = Request(base + path, None if body is None else json.dumps(body).encode(), headers)
        try:
            with urlopen(req, timeout=10) as res:
                return json.load(res)
        except HTTPError as ex:
            return json.load(ex)
    def command(token, cid, kind, payload):
        return api("/api/command", {"requestId":uuid4().hex,"characterId":cid,"kind":kind,"args":payload}, token)
    project = args.project.resolve()
    seed = project / "tests/Reimagined.JobQuests.Checks/bin/Release/net8.0/Reimagined.JobQuests.Checks.dll"
    prepared = []
    with tempfile.TemporaryDirectory("job-quest-http") as directory, tempfile.TemporaryFile() as log:
        def start_host():
            process = subprocess.Popen([str(args.dotnet),str(args.server),"--project-root",str(project),"--data-directory",directory,"--listen",base],
                                    stdout=log, stderr=subprocess.STDOUT)
            for _ in range(100):
                if process.poll() is not None: raise RuntimeError("Host exited before becoming healthy")
                try:
                    if api("/health")["status"] == "ok": return process
                except URLError: time.sleep(0.2)
            raise TimeoutError("Host did not become healthy")
        host = start_host()
        try:
            seeds = []
            for job, target in (("CNJ","WHM"),("MRD","WAR"),("THM","BLM")):
                session = api("/api/session", {})
                token = session["token"]
                cid = api("/api/characters", {"requestId":uuid4().hex,"name":"Trial verification","jobId":job},token)["career"]["characterId"]
                catalog = api("/api/catalog", token=token)
                quest = next(q for q in catalog["jobQuests"] if q["targetJobId"] == target and q["kind"] == "promotion")
                build = next(b["id"] for b in catalog["builds"] if job in b["jobIds"])
                route = {"routeId":quest["requiredRouteId"], "buildId":build}
                assert command(token,cid,"enter",route)["reason"] == "job-trial-unavailable"
                assert command(token,cid,"job-unlock",{"jobId":target})["reason"] == "job-quest-required"
                if job=="THM":
                    assert command(token,cid,"job-quest-accept",{"questId":65718,"npcId":1000323})["reason"]=="armoury-not-unlocked"
                seeds.append((session["ownerId"],cid,target))
                prepared.append((token,cid,quest,target,route))
            # The running authority owns its save (lifetime lock, state in memory); seed it while stopped.
            host.terminate(); host.wait(timeout=15)
            for owner,cid,target in seeds:
                subprocess.run([str(args.dotnet),str(seed),str(project),"seed",str(Path(directory)/"careers.json"),owner,cid,target],check=True)
            host = start_host()
            def journey(entry):
                token,cid,quest,target,route = entry
                start = {"questId":quest["questId"],"npcId":quest["issuer"]["id"]}
                end = {"questId":quest["questId"],"npcId":quest["receiver"]["id"]}
                assert command(token,cid,"job-quest-accept",start)["accepted"]
                assert command(token,cid,"job-quest-turn-in",end)["reason"] == "job-quest-not-ready"
                entered = command(token,cid,"enter",route)["state"]
                assert entered["character"]["run"]["mode"] == "fixedChallenge" and len(entered["members"]) == 1
                combat = entered["combat"]
                assert combat["encounterId"] == "job-trial." + str(quest["questId"])
                if target=="WHM":
                    enemy=combat["enemies"][0]
                    assert (enemy["name"],enemy["nativeModelPath"],enemy["nativeMaterialVariant"],enemy["modelScale"])==(
                        "禍蛛蠍","chara/monster/m0001/obj/body/b0003/model/m0001b0003.mdl",1,2.5), enemy
                command(token,cid,"autocast",{"enabled":True})
                for _ in range(180):
                    state = api("/api/state?characterId="+cid,token=token)
                    if state["character"]["run"]["phase"] != "active": break
                    time.sleep(.4)
                assert state["character"]["run"]["phase"] == "completed", state["character"]["run"]
                settled = command(token,cid,"settle",{"runId":entered["character"]["run"]["id"]})
                assert settled["state"]["character"]["career"]["jobQuests"][str(quest["questId"])]["status"] == "ready"
                final = command(token,cid,"job-quest-turn-in",end)["state"]["character"]["career"]
                assert final["selectedJobId"] == target and target in final["qualifiedJobs"]
                assert final["equipment"]["soul"] == "soul."+str(quest["soulCrystalItemId"])
                gear_check={}
                if target=="BLM":
                    assert final["inventory"]["item.2106"]==1 and 65883 in final["pendingRewardChoices"]
                    claimed=command(token,cid,"quest-reward-choose",{"questId":65883,"itemId":"item.2655.d5"})["state"]["character"]["career"]
                    assert claimed["inventory"]["item.2655.d5"]==1 and 65883 not in claimed["pendingRewardChoices"]
                    assert command(token,cid,"quest-reward-choose",{"questId":65883,"itemId":"item.3007"})["reason"]=="quest-reward-unavailable"
                    assert command(token,cid,"equip",{"slot":"weapon","itemId":"item.2106"})["accepted"]
                    assert command(token,cid,"wardrobe",{"slot":"head","itemId":"item.2655.d5"})["accepted"]
                    campaign=api("/api/adventure",token=token)["mainScenario"]
                    rows={q["id"]:q for c in campaign["chapters"] for q in c["quests"]}
                    for id in [66130,66064]:
                        q=rows[id]
                        assert command(token,cid,"msq-accept",{"questId":id,"npcId":(q["issuer"] or {}).get("baseId")})["accepted"]
                        done=command(token,cid,"msq-complete",{"questId":id,"npcId":(q["target"] or {}).get("baseId")})["state"]["character"]["career"]
                    assert done["inventory"]["item.6213"]==1 and done["gil"]==claimed["gil"]+103+286
                    catalog=api("/api/catalog",token=token)
                    lessons={q["questId"]:q for q in catalog["jobQuests"]}
                    for id in [65718,65669,65747]:
                        q=lessons[id]
                        assert command(token,cid,"job-quest-accept",{"questId":id,"npcId":q["issuer"]["id"]})["accepted"]
                        cnj=command(token,cid,"job-quest-turn-in",{"questId":id,"npcId":q["receiver"]["id"]})["state"]["character"]["career"]
                    assert cnj["selectedJobId"]=="CNJ" and cnj["equipment"]["weapon"]=="item.1995" and cnj["originTownId"]=="uldah"
                    switched=command(token,cid,"job-select",{"jobId":"BLM"})["state"]["character"]["career"]
                    assert switched["equipment"]["weapon"]=="item.2106" and switched["equipment"]["soul"]=="soul.4548"
                    gear_check={"fixedWeapon":"item.2106","exclusiveReward":"item.2655.d5","storyReward":"item.6213",
                        "storyGil":389,"secondaryGuild":"CNJ","secondaryGuildWeapon":"item.1995"}
                return {"job":target,"questId":quest["questId"],"issuer":start["npcId"],"receiver":end["npcId"],
                        "route":route["routeId"],"mode":"fixedChallenge","humanPlayers":1,"soulCrystal":quest["soulCrystalItemId"],"additionalChecks":gear_check}
            with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
                results = list(pool.map(journey,prepared))
            party = exercise_party(prepared, api, command, project/"evidence/combat")
            (project/"evidence/job-quests-http.json").write_text(json.dumps({"passed":len(results),"journeys":results,
                "promotedParty":party,
                "preconditions":"Dedicated disposable careers seeded to class level 30, required class courses and MSQ flag. Acceptance, real combat, settlement and delivery use the HTTP authority."}, ensure_ascii=False, indent=2),"utf-8")
            if args.party_ui:
                from verify_party_invitation import run_clients
                run_clients(project, base, prepared)
            print("PASS", [r["job"] for r in results])
        finally:
            host.terminate()
            host.wait(timeout=15)


if __name__ == "__main__":
    main()
