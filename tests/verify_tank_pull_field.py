"""Observe the real companion tank in a three-wave Central Thanalan horde."""
import argparse
import json
import math
from pathlib import Path
import socket
import tempfile
import time
from verify_polyglot_http import Character,edit_fixture,host


def choose(player,state):
    offer=state["character"]["run"].get("offers")
    if offer:
        option=next((o for o in offer["options"] if not o["replacementRequired"]),None)
        if option:
            player.command("select",offerId=offer["id"],abilityId=option["abilityId"])


def position(item):
    return [round(item["position"][axis],3) for axis in ("x","z")]


def record(player,initial):
    members=initial["members"]
    actors=initial["combat"]["actors"]
    tank=next(a["id"] for a in actors if a["jobId"]=="MRD")
    healer=next(a["id"] for a in actors if a["jobId"]=="CNJ")
    assert all(next(a for a in actors if a["id"]==id)["autoPilot"] for id in (tank,healer))
    assert not next(a for a in actors if a["id"]==player.id)["autoPilot"]
    assert "mrd.overpower" in next(a for a in actors if a["id"]==tank)["abilities"]
    frames=[]
    seen={}
    waves=[]
    state=initial
    until=time.monotonic()+150
    while time.monotonic()<until:
        combat=state["combat"]
        wave=combat["encounterId"]
        if wave not in waves:waves.append(wave)
        tank_actor=next(a for a in combat["actors"] if a["id"]==tank)
        healer_actor=next(a for a in combat["actors"] if a["id"]==healer)
        sample={"tick":combat["tick"],"wave":wave,"tank":position(tank_actor),"tankHp":tank_actor["health"],
                "healer":position(healer_actor),"healerHp":healer_actor["health"],"healerMp":healer_actor["mana"],
                "enemies":[dict(id=e["id"],at=position(e),hp=e["health"],target=e.get("enmityTargetId"),
                    tankEnmity=(e.get("enmityByActor") or {}).get(tank,0)) for e in combat["enemies"]]}
        if not frames or sample["tick"]!=frames[-1]["tick"]:frames.append(sample)
        for e in combat["events"]:
            if e["actorId"]==tank and (e["kind"].startswith("tank-pull-") or
                    e["kind"]=="damage" and e.get("sourceActionId")==41):
                seen[e["sequence"]]={k:e[k] for k in ("sequence","tick","kind","targetId","sourceActionId","amount",
                    "instanceId","origin","targetPosition")}
        if state["character"]["run"]["phase"]!="active":break
        choose(player,state)
        time.sleep(.075)
        state=player.state()
    assert state["character"]["run"]["phase"]=="completed" and len(waves)==3,"Horde completion"
    events=list(seen.values())
    pulls=[]
    for event in (e for e in events if e["kind"]=="tank-pull-started"):
        end=next((e for e in events if e["tick"]>=event["tick"] and e["sequence"]>event["sequence"] and
            e["kind"]=="tank-pull-stopped" and e["targetId"]==event["targetId"]),None)
        if not end:continue
        at_start=event["origin"]
        at_end=end["origin"]
        distance=math.hypot(at_end["x"]-at_start["x"],at_end["z"]-at_start["z"])
        context=[s for s in frames if event["tick"]-8<=s["tick"]<=end["tick"]+150]
        pulls.append(dict(target=event["targetId"],start=event,end=end,tankTravel=round(distance,3),samples=context[::3]))
    aoes={}
    for e in events:
        if e["kind"]=="damage":aoes.setdefault(e["instanceId"],[]).append(e)
    hits=[dict(tick=group[0]["tick"],hits=group) for group in aoes.values() if len(group)>=2]
    peaks=[sum(e["hp"]>0 and e["target"]==tank and e["tankEnmity"]>0 for e in f["enemies"]) for f in frames]
    result={
        "fixture":"The level-one party cleared and settled a warm-up horde. Only permanent levels were raised before the second real horde. Player positions, threat, enemy HP and tank AI were not edited.",
        "route":state["character"]["run"]["dungeonId"],"humanLeader":player.id,"tank":tank,"healer":healer,
        "members":[dict(id=m["actorId"],job=m["jobId"],ai=m["isAi"]) for m in members],"waves":waves,"highestSimultaneousTankTargets":max(peaks),
        "startCount":sum(e["kind"]=="tank-pull-started" for e in events),"stopCount":sum(e["kind"]=="tank-pull-stopped" for e in events),
        "pulls":pulls,"overpowerMultiHits":hits}
    verify_pull_outcomes(result)
    return result


def verify_pull_outcomes(result):
    tank=result["tank"]
    for pull in result["pulls"]:
        pull["overpowerOnDestination"]=[g["tick"] for g in result["overpowerMultiHits"]
            if pull["start"]["tick"]<=g["tick"]<=pull["end"]["tick"]+150
            and any(hit["targetId"]==pull["target"] for hit in g["hits"])]
        pull["peakEnmityWhileDestinationAliveAndTargetingTank"]=max((enemy["tankEnmity"]
            for frame in pull["samples"] for enemy in frame["enemies"]
            if enemy["id"]==pull["target"] and enemy["target"]==tank and enemy["hp"]>0),default=0)
    result["passed"]=result["highestSimultaneousTankTargets"]>=2 and any(
        p["tankTravel"]>.2 and p["overpowerOnDestination"] and p["peakEnmityWhileDestinationAliveAndTargetingTank"]>0
        for p in result["pulls"])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server",type=Path)
    args=parser.parse_args()
    if args.server:host.DLL=args.server.resolve()
    with socket.socket() as port:
        port.bind(("127.0.0.1",0))
        url=f"http://127.0.0.1:{port.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=host.PROJECT/"state/test-work",prefix="horde-tank-") as tmp:
        directory=Path(tmp)
        with host.serve(url,tmp):
            player=Character(url,"tank-horde")
            state=player.command("field-horde-teleport",buildId="thm.foundation")
            until=time.monotonic()+150
            while time.monotonic()<until and state["character"]["run"]["phase"]=="active":
                choose(player,state)
                time.sleep(.2)
                state=player.state()
            assert state["character"]["run"]["phase"]=="completed","Warm-up did not clear"
            player.command("settle")
            print("Warm-up cleared and settled",flush=True)
        def raise_levels(state):
            for career in state["careers"].values():
                career["progress"][career["selectedJobId"]]["level"]=10
                if career["characterId"]==player.id:career["autoBattle"]=False
        edit_fixture(directory,raise_levels)
        with host.serve(url,tmp):
            entry="field-horde" if player.state()["location"]=="field" else "field-horde-teleport"
            measured=player.command(entry,buildId="thm.foundation")
            result=record(player,measured)
        output=host.PROJECT/"evidence/combat/tank-pull-field.json"
        output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
        print({k:result[k] for k in ("passed","route","startCount","stopCount","highestSimultaneousTankTargets")},flush=True)
        assert result["passed"],"No measurable tank pull or AoE enmity"


if __name__=="__main__":
    main()
