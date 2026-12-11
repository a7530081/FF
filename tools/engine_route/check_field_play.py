"""Exercise the normal local HTTP authority using independent owners and a disposable save."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import uuid

PROJECT=Path(__file__).resolve().parents[2]
WORK=PROJECT/"work"
ENGINE=WORK/"engine_route"
DOTNET=ENGINE/"dotnet/dotnet.exe"
DLL=PROJECT/"src/Reimagined.Server/bin/Release/net8.0/Reimagined.Server.dll"


def req(url,path,body=None,token=None):
    headers={"Content-Type":"application/json"}
    if token:headers["Authorization"]="Bearer "+token
    r=Request(url+path,headers=headers,data=json.dumps(body).encode() if body is not None else None)
    try:
        with urlopen(r,timeout=12) as f:return json.load(f)
    except HTTPError as e:
        return json.loads(e.read())


@contextlib.contextmanager
def serve(url,save):
    with (Path(save)/"service.log").open("ab") as log:
        proc=subprocess.Popen([DOTNET,DLL,"--project-root",PROJECT,"--state",save,"--listen",url],
            stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            for _ in range(140):
                if proc.poll() is not None: raise RuntimeError((Path(save)/"service.log").read_text("utf-8",errors="replace")[-1800:])
                try:
                    if req(url,"/health").get("status")=="ok":break
                except (OSError,URLError):time.sleep(.06)
            else:raise TimeoutError("Local authority did not listen")
            yield
        finally:
            proc.terminate();proc.wait(timeout=10)


def wait_mounted(read_state, character, mount_id):
    deadline=time.monotonic()+5
    while time.monotonic()<deadline:
        state=read_state()
        if any(p["id"]==character and p["mountId"]==mount_id for p in state["field"]["people"]):
            return state
        time.sleep(.05)
    raise AssertionError(f"Summoning mount {mount_id} did not finish")


def main():
    global DLL
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render",action="store_true")
    parser.add_argument("--horde-client",action="store_true",help="Play the three waves through the Godot field entry.")
    parser.add_argument("--server",type=Path)
    args=parser.parse_args()
    if args.server: DLL=args.server.resolve()
    evidence=PROJECT/"evidence/client/field"
    evidence.mkdir(parents=True,exist_ok=True)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
    url=f"http://127.0.0.1:{port}"
    with tempfile.TemporaryDirectory(dir=PROJECT/"state/test-work",prefix="field-") as temp:
        if args.horde_client:
            display=["--position","-1750,-960"] if args.render else ["--headless"]
            with serve(url,temp):
                result=subprocess.run([ENGINE/"godot/Godot_v4.7.2-stable_win64.exe",*display,"--audio-driver","Dummy",
                    "--path",PROJECT/"src/Reimagined.Client","--script",Path(__file__).with_name("check_horde_client.gd").resolve(),
                    "--",url],capture_output=True,timeout=245,env={**os.environ,"APPDATA":str(WORK/"client-user")},
                    creationflags=subprocess.CREATE_NO_WINDOW)
                if result.returncode or b"SCRIPT ERROR" in result.stderr:
                    raise RuntimeError((result.stdout+result.stderr).decode("utf-8",errors="replace")[-1800:])
            return
        people=[]
        def command(i,kind,body=None,expected=True):
            pid,token=people[i]
            reply=req(url,"/api/command",{"characterId":pid,"requestId":uuid.uuid4().hex,"kind":kind,"args":body or {}},token)
            assert reply.get("accepted")==expected,(kind,reply.get("reason"),reply.get("detail"))
            if expected and kind=="field-mount":
                return wait_mounted(lambda:state(i),pid,body["mountId"])
            return reply.get("state",{})
        def state(i):
            pid,token=people[i]
            return req(url,"/api/state?characterId="+pid,token=token)
        def actor(i):
            return next(p for p in state(i)["field"]["people"] if p["id"]==people[i][0])
        def capture(name,player=0,expected_riders=0):
            if not args.render:return
            fixture=Path(temp)/"capture.json"
            fixture.write_text(json.dumps({"baseUrl":url,"characterId":people[player][0],"token":people[player][1],
                "name":name,"expectedRiders":expected_riders}),"utf-8")
            env={**os.environ,"APPDATA":str(WORK/"client-user")}
            cmd=[ENGINE/"godot/Godot_v4.7.2-stable_win64_console.exe","--path",PROJECT/"src/Reimagined.Client",
                 "--position","-1780,-960","--script",PROJECT/"tools/engine_route/check_field_capture.gd","--",fixture]
            run=subprocess.run(cmd,env=env,creationflags=subprocess.CREATE_NO_WINDOW,capture_output=True,timeout=100)
            if run.returncode or b"SCRIPT ERROR" in run.stdout+run.stderr:raise RuntimeError((run.stdout+run.stderr).decode("utf-8",errors="replace")[-2400:])
        with serve(url,temp):
            for i in range(5):
                session=req(url,"/api/session",{})
                reply=req(url,"/api/characters",{"requestId":uuid.uuid4().hex,"name":["領航員","月舟","青鳴","蜜柑","遠星"][i],
                    "jobId":["THM","CNJ","MRD","THM","CNJ"][i]},session["token"])
                people.append((reply["career"]["characterId"],session["token"]))
            command(0,"field-enter",{"zoneId":148},False)
            for player,region,name in [(1,148,"central-shroud"),(2,134,"middle-la-noscea")]:
                command(player,"field-enter",{"zoneId":region})
                capture(name,player)
                command(player,"field-leave")
            command(0,"field-enter",{"zoneId":140})
            command(0,"field-mount",{"mountId":318},False)
            command(0,"field-hunt",{"index":2,"buildId":"unused"},False)
            if args.render:capture("western-thanalan")
            builds=req(url,"/api/catalog",token=people[0][1])["builds"]
            build=next(b["id"] for b in builds if "THM" in b["jobIds"])
            cmd=command(0,"field-hunt",{"index":0,"buildId":build})
            assert cmd["location"]=="dungeon" and cmd["combat"]["enemies"][0]["name"]=="花甲蟲"
            command(0,"target",{"targetId":cmd["combat"]["enemies"][0]["id"]})
            command(0,"autocast",{"enabled":True})
            for _ in range(160):
                s=state(0)
                if s["character"]["run"]["phase"].lower()=="completed":break
                time.sleep(.15)
            else:raise AssertionError("Wild target did not complete")
            back=command(0,"settle")
            assert back["location"]=="field" and not back["field"]["targets"][0]["available"]
            reward=back["lastSettlement"]["careerExperienceAwarded"]
            assert reward>=95
            command(0,"field-leave")
            adventure=req(url,"/api/adventure",token=people[0][1])
            q=next(q for q in adventure["mainScenario"]["chapters"][0]["quests"] if q.get("cityId")=="uldah")
            command(0,"msq-accept",{"questId":q["id"],"npcId":1},False)
            command(0,"msq-accept",{"questId":q["id"],"npcId":q["issuer"]["baseId"]})
            command(0,"msq-complete",{"questId":q["id"],"npcId":q["target"]["baseId"]})
        # Isolate high-level riding prerequisites from testing the full campaign.
        # Only test careers in this TemporaryDirectory are seeded.
        save=Path(temp)/"careers.json";envelope=json.loads(save.read_text("utf-8-sig"))
        assert hashlib.sha256(envelope["payload"].encode()).hexdigest().upper()==envelope["sha256"]
        data=json.loads(envelope["payload"])
        for c in data["careers"].values():c["mainScenario"]["completedQuestIds"]=[66049,65781,67205,67895,70058]
        envelope["payload"]=json.dumps(data,ensure_ascii=False)
        envelope["sha256"]=hashlib.sha256(envelope["payload"].encode()).hexdigest().upper()
        save.write_text(json.dumps(envelope,ensure_ascii=False),"utf-8")
        with serve(url,temp):
            for i in range(5):command(i,"field-enter",{"zoneId":140})
            capture("mount-audio")
            command(0,"field-mount",{"mountId":15})
            command(0,"field-boarding",{"open":True},False)
            def advance(i,y=0):
                command(i,"field-move",{"x":0 if y else 1,"z":0,"y":y})
                time.sleep(.2)
                command(i,"field-move",{"x":0,"z":0,"y":0})
                return actor(i)
            start=actor(0)["x"]; ordinary=advance(0)["x"]-start
            command(0,"field-mount",{"mountId":318})
            command(1,"field-board",{"driverId":people[0][0]},False)
            command(0,"field-boarding",{"open":True})
            command(1,"field-board",{"driverId":people[0][0]})
            command(2,"field-board",{"driverId":people[0][0]},False)
            command(1,"field-move",{"x":1},False)
            start=actor(0)["x"]; boosted=advance(0)["x"]-start
            assert boosted>ordinary,(ordinary,boosted)
            command(0,"jump",{"automaticTakeoff":True})
            up=advance(0,1)
            assert actor(1)["altitude"]==up["altitude"]>0 and actor(1)["x"]==up["x"]
            command(1,"field-dismount",expected=False)
            capture("gl-is-two-riders",expected_riders=2)
            capture("gl-is-passenger",player=1,expected_riders=2)
            for _ in range(5):
                if advance(0,-1)["altitude"]==0:break
            command(1,"field-dismount")
            command(0,"field-mount",{"mountId":222})
            command(0,"field-boarding",{"open":True})
            for i in (1,2,3):command(i,"field-board",{"driverId":people[0][0]})
            command(4,"field-board",{"driverId":people[0][0]},False)
            seats=[actor(i)["seat"] for i in range(4)]
            assert seats==[0,1,2,3]
            capture("chocobo-wagon-four-riders",expected_riders=4)
            command(0,"field-leave")
            assert all(actor(i)["driver"] is None and actor(i)["mountId"]==0 for i in (1,2,3))
        (evidence/"authority.json").write_text(json.dumps({"passed":True,"authenticatedCharacters":5,"naturalFieldClearXP":reward,
            "ordinaryDistance":ordinary,"boostedDistance":boosted,"twoRiderFlightAltitude":up["altitude"],"wagonSeats":seats,
            "normalQuestCompleted":q["id"],"screenshots":args.render,"fixture":"Mount eligibility seeded only after fresh-character gates and real field combat."},indent=2),"utf-8")
        print("PASS: field combat / return / source NPC / speed / shared flight / four distinct seats",flush=True)


if __name__=="__main__":main()
