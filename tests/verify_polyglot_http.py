"""Earn and select Polyglot drafts from the original quarry encounters, then let AUTO spend the gauge."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import hashlib
import json
import math
from pathlib import Path
import socket
import sys
import tempfile
import time
import uuid

PROJECT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PROJECT/"tools/engine_route"))
from check_aetherial_step import edit_fixture
import check_field_play as host

FOUL="blm.foul"
XENO="blm.xenoglossy"
FOREWATCH="quarry-forewatch"
RIDGEBACK="quarry-ridgeback"
WEST="quarry-scrambler-west"
EAST="quarry-scrambler-east"


class Character:
    def __init__(self,url,case,name="星湧"):
        self.url=url
        self.case=case
        self.token=host.req(url,"/api/session",{})["token"]
        self.id=host.req(url,"/api/characters",{"requestId":uuid.uuid4().hex,"jobId":"THM","name":name},self.token)["career"]["characterId"]
        self.draws=[]

    def command(self,kind,**args):
        response=host.req(self.url,"/api/command",{"requestId":uuid.uuid4().hex,"characterId":self.id,"kind":kind,"args":args},self.token)
        assert response.get("accepted"),(self.case,kind,args,response.get("reason"))
        return response["state"]

    def state(self):
        return host.req(self.url,"/api/state?characterId="+self.id,token=self.token)

    def wait(self,predicate,what):
        limit=time.monotonic()+16
        while time.monotonic()<limit:
            state=self.state()
            if predicate(state):return state
            if state["combat"]["actors"][0]["health"]<=0:break
            time.sleep(.09)
        raise AssertionError((self.case,what,state["combat"]["tick"],[(e["id"],e["health"]) for e in state["combat"]["enemies"]]))

    def select(self,skill):
        state=self.state()
        run=state["character"]["run"]
        offer=run["offers"]
        assert skill in [o["abilityId"] for o in offer["options"]],(self.case,skill,offer)
        result=self.command("select",offerId=offer["id"],abilityId=skill)
        assert skill in result["character"]["run"]["abilities"]
        defeats=[{"enemy":e["targetId"],"xp":e["amount"],"tick":e["tick"]} for e in state["combat"]["events"] if e["kind"]=="enemy-defeated"]
        assert defeats and sum(e["xp"] for e in defeats)>=20
        self.draws.append({"runLevel":run["level"],"earnedChoices":run["pendingChoices"],"defeatsBeforeSelection":defeats,
            "options":[o["abilityId"] for o in offer["options"]],"chose":skill})

    def lower(self,enemy,until_health):
        while True:
            s=self.wait(lambda s:not s["combat"]["actors"][0]["cast"] and s["combat"]["actors"][0]["nextCastAt"]<=s["combat"]["tick"],"shared recast")
            target=next(e for e in s["combat"]["enemies"] if e["id"]==enemy)
            if target["health"]<=until_health:return
            spell="blm.fire_shift" if s["combat"]["actors"][0]["umbralIce"] else "blm.ice_shift"
            self.command("ability",abilityId=spell,targetId=enemy)

    def spend(self,target,skill,count):
        before=self.state()
        alive={e["id"]:(e["health"],e["targetable"]) for e in before["combat"]["enemies"]}
        assert target in alive and alive[target][0]>0,(self.case,"spend target not alive",before["combat"]["encounterId"],alive)
        s=self.command("target",targetId=target)
        caster=s["combat"]["actors"][0]
        if caster["polyglot"]<caster["polyglotMaximum"] and caster["abilityCooldowns"].get("blm.amplifier",0)<=s["combat"]["tick"]:
            s=self.command("ability",abilityId="blm.amplifier")
        caster=s["combat"]["actors"][0]
        assert caster["polyglot"]>0 and not caster["autoCast"]
        aim=next(e for e in s["combat"]["enemies"] if e["id"]==target)
        neighbors=[e["id"] for e in s["combat"]["enemies"] if e["health"]>0 and e["targetable"] and
            math.hypot(e["position"]["x"]-aim["position"]["x"],e["position"]["z"]-aim["position"]["z"])<=5]
        assert len(neighbors)==count,(self.case,neighbors,count)
        previous=max(e["sequence"] for e in s["combat"]["events"])
        self.command("autocast",enabled=True)
        def completed(s):
            return next((e for e in s["combat"]["events"] if e["sequence"]>previous and e["actorId"]==self.id and
                e["kind"]=="cast-completed" and e["abilityId"] in (FOUL,XENO)),None)
        finished=self.wait(completed,"AUTO Polyglot spender")
        action=completed(finished)
        assert action["abilityId"]==skill and action["targetId"]==target,(self.case,action)
        events=[e for e in finished["combat"]["events"] if e["kind"]=="damage" and e["instanceId"]==action["instanceId"]]
        damage={e["targetId"]:e["amount"] for e in events}
        assert set(damage)==(set(neighbors) if skill==FOUL else {target})
        assert all(abs(n-.75*damage[target])<=1 for id,n in damage.items() if id!=target),damage
        expected=caster["polyglot"]
        gains=[]
        for event in finished["combat"]["events"]:
            if event["sequence"]<=previous or event["actorId"]!=self.id:continue
            if (event["kind"],event["abilityId"]) in (("resource-gained","blm.polyglot"),("utility-used","blm.amplifier")):
                expected=min(caster["polyglotMaximum"],expected+1)
                gains.append({"tick":event["tick"],"ability":event["abilityId"]})
            if event["kind"]=="cast-completed" and event["abilityId"] in (FOUL,XENO):expected-=1
        assert finished["combat"]["actors"][0]["polyglot"]==expected,(self.case,caster["polyglot"],expected,gains)
        self.command("autocast",enabled=False)
        return {"stage":s["combat"]["encounterId"],"ability":skill,"sourceActionId":action["sourceActionId"],"castTick":action["tick"],
            "selectedTarget":target,"withinFiveMetres":neighbors,"damage":damage,"gaugeBefore":caster["polyglot"],
            "gaugeAfter":finished["combat"]["actors"][0]["polyglot"],"gaugeGainsDuringCast":gains,
            "equippedActions":[a for a in caster["abilities"] if a in (FOUL,XENO)]}


def exercise(player):
    player.state()
    # Use the real defensives and instant-cast charges during the setup pulls.
    player.command("ability",abilityId="thm.manaward")
    player.command("ability",abilityId="blm.triplecast")
    player.lower(EAST,0)
    first=XENO if player.case=="xeno-group" else FOUL
    player.select(first)
    if player.case=="foul-splash":
        result=player.spend(FOREWATCH,FOUL,2)
    elif player.case=="foul-single":
        player.lower(WEST,0)
        result=player.spend(FOREWATCH,FOUL,1)
    else:
        player.lower(WEST,0)
        player.lower(FOREWATCH,0)
        if player.case.startswith("both-"):
            player.select(XENO)
        player.wait(lambda s:s["combat"]["encounterId"]=="windcut.ridge","enter final room")
        if player.case in ("xeno-group","both-group","both-two"):
            player.lower(RIDGEBACK,int(3920*.56))
            if player.case=="both-two":player.lower("quarry-shardling-east",0)
            result=player.spend(RIDGEBACK,XENO if player.case=="xeno-group" else FOUL,2 if player.case=="both-two" else 3)
        else:
            result=player.spend(RIDGEBACK,XENO,1)
    print(player.case,result["damage"],flush=True)
    return {"draws":player.draws,"result":result}


def main():
    cases=("foul-single","foul-splash","xeno-group","both-single","both-two","both-group")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        url=f"http://127.0.0.1:{sock.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=PROJECT/"state/test-work",prefix="polyglot-") as tmp:
        with host.serve(url,tmp):players=[Character(url,c) for c in cases]
        def progress(state):
            for player in players:
                career=state["careers"][player.id]
                # Solo Polyglot targeting: companions are level-synced since 2026-12-05 and would join the quarry,
                # so the remembered companion setting (territory-companions) is off for these careers.
                career.update(selectedJobId="BLM",autoBattle=False,fieldCompanions=False)
                career["qualifiedJobs"].append("BLM")
                career["unlockedJobs"].append("BLM")
                # A level-86 promoted Black Mage has done its job quests (sheet gates, evidence/jobs/quest-gates-applied.json).
                career["unlockFlags"].extend(f"jobquest.{q}" for q in (66609,65886,65889,66610,66611,66612,66614,67215,67218,67219,68128))
                career["progress"]["THM"]["level"]=86
        edit_fixture(Path(tmp),progress)
        with host.serve(url,tmp):
            ids={p.case:p.command("enter",routeId="windcut.quarry",buildId="blm.thunder_weaver")["character"]["run"]["id"] for p in players}
        def choose_draft_seed(state):
            for case,run_id in ids.items():
                run=state["runs"][run_id]
                assert run["level"]==1 and not run["pendingChoices"] and not run.get("offers")
                assert FOUL not in run["abilities"] and XENO not in run["abilities"]
                run["randomState"]=4 if case=="xeno-group" else 19
        edit_fixture(Path(tmp),choose_draft_seed)
        with host.serve(url,tmp),ThreadPoolExecutor(max_workers=len(players)) as pool:
            results=dict(zip(cases,pool.map(exercise,players)))
    out={"passed":True,"route":"windcut.quarry","build":"blm.thunder_weaver","verifiedUtc":datetime.now(timezone.utc).isoformat(),
        "releaseCombatSha256":hashlib.sha256((host.DLL.parent/"Reimagined.Combat.dll").read_bytes()).hexdigest(),
        "fixture":"Independent level-86 promoted careers and deterministic draft seeds. Every offer was generated by the normal authority from actual enemy defeat XP. Manual attacks prepared the encounter; only AUTO selected and cast the Polyglot spender.","cases":results}
    (PROJECT/"evidence/combat/polyglot-quarry.json").write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf-8")
    print({k:v["result"]["damage"] for k,v in results.items()})


if __name__=="__main__":main()
