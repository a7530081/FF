"""Run the fire-phase finisher through the regular single-player quarry HTTP authority."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import socket
import tempfile

from verify_polyglot_http import Character, EAST, FOREWATCH, PROJECT, edit_fixture, host


CASES = {"only-flare-isolated": ("blm.flare", EAST, 1, ["blm.flare"]),
         "both-isolated": ("blm.despair", EAST, 1, ["blm.flare","blm.despair"]),
         "both-two": ("blm.flare", FOREWATCH, 2, ["blm.flare","blm.despair"])}


def exercise(player):
    expected,target,count,draws = CASES[player.case]
    player.state()
    player.command("target",targetId=target)
    player.command("ability",abilityId="caster.swiftcast")
    ready = player.command("ability",abilityId="blm.fire_shift",targetId=FOREWATCH)
    actor = ready["combat"]["actors"][0]
    assert actor["astralFire"]==3,(player.case,actor,ready["combat"]["events"][-4:])
    alive = [e for e in ready["combat"]["enemies"] if e["health"]>0 and e["targetable"]]
    primary = next(e for e in alive if e["id"]==target)["position"]
    nearby = [e["id"] for e in alive if math.hypot(e["position"]["x"]-primary["x"],e["position"]["z"]-primary["z"])<=5]
    assert len(nearby)==count,nearby
    previous=max(e["sequence"] for e in ready["combat"]["events"])
    player.command("autocast",enabled=True)
    def finisher(s):
        return next((e for e in s["combat"]["events"] if e["actorId"]==player.id and e["sequence"]>previous and
                     e["kind"]=="cast-completed" and e["abilityId"] in draws),None)
    finished=player.wait(finisher,"AUTO finisher")
    cast=finisher(finished)
    hits=[e for e in finished["combat"]["events"] if e["instanceId"]==cast["instanceId"] and e["kind"]=="damage"]
    assert cast["abilityId"]==expected and cast["targetId"]==target,cast
    assert {e["targetId"] for e in hits}==(set(nearby) if expected=="blm.flare" else {target}),hits
    assert cast["amount"]==actor["mana"] and finished["combat"]["actors"][0]["mana"]==0,cast
    return {"encounter":ready["combat"]["encounterId"],"acquiredFinishers":draws,"target":target,"nearby":nearby,
            "manaBefore":actor["mana"],"manaAfter":finished["combat"]["actors"][0]["mana"],"cast":cast,"damage":hits}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server",type=Path)
    args=parser.parse_args()
    if args.server: host.DLL=args.server.resolve()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        url=f"http://127.0.0.1:{sock.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=PROJECT/"state/test-work",prefix="fire-finish-") as tmp:
        with host.serve(url,tmp):
            players=[Character(url,case) for case in CASES]
        def unlock(save):
            for player in players:
                career=save["careers"][player.id]
                career.update(selectedJobId="BLM",autoBattle=False)
                career["unlockedJobs"].append("BLM")
                career["qualifiedJobs"].append("BLM")
                career["unlockFlags"].extend(f"jobquest.{q}" for q in (66609,65886,65889,66610,66611,66612,66614,67215,67218,67219,68128))  # promoted BLM has done its job quests (sheet gates)
                career["progress"]["THM"]["level"]=100
        edit_fixture(Path(tmp),unlock)
        with host.serve(url,tmp):
            runs={p.id:p.command("enter",routeId="windcut.quarry",buildId="blm.astral_artillery")["character"]["run"]["id"] for p in players}
        def loadout(save):
            for p in players:
                save["runs"][runs[p.id]]["abilities"].update({key:1 for key in CASES[p.case][3]})
                save["runs"][runs[p.id]]["abilities"]["caster.swiftcast"]=1
        edit_fixture(Path(tmp),loadout)
        with host.serve(url,tmp),ThreadPoolExecutor(max_workers=len(players)) as pool:
            results=dict(zip(CASES,pool.map(exercise,players)))
    out={"passed":True,"fixture":"Three independent owners, level 100 BLM and declared run skills prepared in isolated saves. "
         "Target, Fire III, AUTO, damage and MP came through the ordinary live local quarry service.","scenarios":results}
    (PROJECT/"evidence/combat/astral-finisher-quarry.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),"utf-8")
    print({k:v["cast"]["abilityId"] for k,v in results.items()})


if __name__=="__main__": main()
