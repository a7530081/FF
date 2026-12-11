"""Shared-dungeon checks for the three newly promoted owners in verify_job_quest_http."""
import json
import math
import time


def exercise_party(prepared, api, command, evidence):
    owners = {job: (token, cid) for token, cid, _, job, _ in prepared}
    catalog = api("/api/catalog", token=owners["WAR"][0])
    builds = {job: next(b["id"] for b in catalog["builds"] if job in b["jobIds"]) for job in owners}

    def act(job, kind, args):
        response = command(*owners[job], kind, args)
        assert response["accepted"], (job, kind, response["reason"])
        return response["state"]

    def state(job="WAR"):
        token, cid = owners[job]
        return api("/api/state?characterId=" + cid, token=token)

    tank = owners["WAR"][1]
    def tank_actor(view):
        return next(a for a in view["combat"]["actors"] if a["id"] == tank)

    entered = act("WAR", "enter", {"routeId":"windcut.quarry", "buildId":builds["WAR"]})
    act("WAR", "autocast", {"enabled":False})
    for job in ("WHM", "BLM"):
        joined = act(job, "party-join", {"partyId":entered["partyId"], "buildId":builds[job]})
        assert joined["character"]["run"]["jobId"] == job
        act(job, "autocast", {"enabled":False})
    view = state()
    assert view["partyId"] == entered["partyId"]
    members = view["members"]
    assert {m["jobId"] for m in members if not m["isAi"]} == set(owners)
    # CompanionPlanner (2026-12-05): companions are level-synced to the leader, so the missing light-party
    # role (one damage slot beside WAR/WHM/BLM) is now filled by an AI companion that qualifies for the quarry.
    assert len(members) == 4 and sum(m["isAi"] for m in members) == 1, members
    classes = {j["id"]:j["partyRole"] for j in catalog["jobs"]}
    roles = [{"job":m["jobId"],"role":classes[m["jobId"]],"ai":m["isAi"]} for m in members]
    assert sorted(m["role"] for m in roles) == ["damage","damage","healer","tank"], roles
    actor = tank_actor(view)
    assert actor["tankStanceActive"] and "mrd.overpower" in actor["abilities"] and actor["jobWeaponReady"]

    # Walk between the western scorpion and forewatch while keeping the eastern scorpion selected.
    east = "quarry-scrambler-east"
    act("WAR", "target", {"targetId":east})
    end = time.monotonic()+6
    while time.monotonic() < end:
        p = tank_actor(state())["position"]
        dx, dz = -2.9-p["x"], -1.7-p["z"]
        length = math.hypot(dx,dz)
        if length < .6: break
        act("WAR","move",{"x":dx/length,"z":dz/length})
        time.sleep(.08)
    else:
        raise AssertionError(("tank failed to approach the group",p))
    before = act("WAR","move",{"x":0,"z":0})
    previous_threat = {e["id"]:e["enmityByActor"].get(tank,0) for e in before["combat"]["enemies"]}
    end = time.monotonic()+5
    while True:
        response = command(*owners["WAR"], "ability", {"abilityId":"mrd.overpower"})
        if response["accepted"]: break
        assert response["reason"]=="actor-busy" and time.monotonic()<end, response["reason"]
        time.sleep(.1)
    hit_state = response["state"]
    hits = [e for e in hit_state["combat"]["events"] if e["abilityId"]=="mrd.overpower" and e["kind"]=="damage" and e["actorId"]==tank]
    assert {e["targetId"] for e in hits} == {"quarry-scrambler-west","quarry-forewatch"}, hits
    assert all(e["sourceActionId"]==41 and e["amount"]>0 for e in hits)
    assert tank_actor(hit_state)["targetId"]==east
    by_enemy = {e["id"]:e for e in hit_state["combat"]["enemies"]}
    threat = {e["targetId"]:by_enemy[e["targetId"]]["enmityByActor"][tank] for e in hits}
    increases = {target:total-previous_threat[target] for target,total in threat.items()}
    assert all(by_enemy[e["targetId"]]["enmityTargetId"]==tank and increases[e["targetId"]]==e["amount"]*50 for e in hits)
    instance = hits[0]["instanceId"]
    events = [e for e in hit_state["combat"]["events"] if e["instanceId"]==instance]
    evidence.mkdir(parents=True,exist_ok=True)
    (evidence/"overpower-events.json").write_text(json.dumps({
        "route":"windcut.quarry", "encounter":hit_state["combat"]["encounterId"], "source":"Release HTTP combat snapshot",
        "actors":[{k:a[k] for k in ("id","jobId","position","targetId")} for a in hit_state["combat"]["actors"]],
        "enemies":[{k:e[k] for k in ("id","position","enmityTargetId","enmityByActor")} for e in by_enemy.values()],
        "events":events},ensure_ascii=False,indent=2),encoding="utf-8")

    end = time.monotonic()+16
    while time.monotonic()<end:
        actor = tank_actor(state())
        if 0 < actor["health"] < actor["maxHealth"]: break
        time.sleep(.15)
    else:
        raise AssertionError("Tank did not take a hit before Cure II.")
    act("WHM","ability",{"abilityId":"whm.cure2","targetId":tank})
    end = time.monotonic()+5
    while time.monotonic() < end:
        healed = next((e for e in state()["combat"]["events"] if e["kind"]=="healed" and e["abilityId"]=="whm.cure2"
                       and e["targetId"]==tank and e["amount"]>0),None)
        if healed: break
        time.sleep(.12)
    else:
        raise AssertionError("No effective Cure II received by WAR.")
    for job in owners:
        act(job,"autocast",{"enabled":True})
    end = time.monotonic()+145
    dps = None
    while time.monotonic()<end:
        view = state()
        if dps is None:
            dps = next((e for e in view["combat"]["events"] if e["kind"]=="damage"
                        and e["actorId"]==owners["BLM"][1] and e["amount"]>0),None)
        if view["character"]["run"]["phase"]!="active": break
        time.sleep(.25)
    assert view["character"]["run"]["phase"]=="completed" and dps, (view["character"]["run"]["phase"],dps)
    settlements = {}
    for job in owners:
        run = state(job)["character"]["run"]
        assert run["phase"]=="completed" and run["jobId"]==job
        result = act(job,"settle",{"runId":run["id"]})
        assert result["location"]=="town" and result["character"]["run"] is None
        settlements[job]=run["permanentLevelAtEntry"]
    return {"route":"windcut.quarry","members":roles,"tankSelectedEnemy":east,
            "overpower":{"sourceActionId":41,"position":tank_actor(hit_state)["position"],"hits":[
                {"target":e["targetId"],"tick":e["tick"],"damage":e["amount"],"tankThreat":threat[e["targetId"]],
                 "addedTankThreat":increases[e["targetId"]]} for e in hits]},
            "cure2":{"sourceActionId":healed["sourceActionId"],"targetJob":"WAR","restored":healed["amount"],"tick":healed["tick"]},
            "blackMage":{"sourceActionId":dps["sourceActionId"],"damage":dps["amount"],"target":dps["targetId"]},
            "settledPermanentLevels":settlements}
